#!/usr/bin/env python3
"""
mapsee_ingest_localist.py — import Localist (Concept3D) calendars into the Mapsee
store. Localist powers hundreds of university, city and arts-org event calendars,
and its API is READ-ONLY and PUBLIC: GET {base}/api/2/events returns JSON with
coordinates, so no geocoding is needed. Great for arts / learning / community.

Config (localist_sources.json): a list of
    { "name": "Cornell University",
      "base_url": "https://events.cornell.edu",
      "category": "learning",       # optional fixed Mapsee KEY (else derived per-event)
      "days": 90,                   # optional lookahead window
      "max_pages": 40,              # optional; DEFAULT_MAX_PAGES pages of 100 otherwise
      "crawl_delay": 1,             # optional seconds between pages; DEFAULT_CRAWL_DELAY
      "skip_title": "regex",        # optional, case-insensitive, as in ics and tribe
      "include_title": "regex",     # optional community subset of a mixed calendar
      "skip_ids": [12345],          # duplicate source records
      "daily": true,                # small public calendars in the rec manifest
      "region": "OK",               # optional guard against mislocated pins
      "_found": "civic:state ..." } # a town hall's calendar: the town-hall filter applies

A `measured_<when>` beside a max_pages is the tenant's distinct events in 90
days (distinct=true, pp=1, page.total_items): from that date, or from 2026-02-01
(spring) or 2026-06-01 (summer). max_pages is the busiest of them x 1.25, in
pages, rounded up to five; test_ingest_localist.py fails if one outgrows it.

    python mapsee_ingest_localist.py --config localist_sources.json --store mapsee_events.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlsplit

try:
    import requests
except ImportError:  # pragma: no cover
    sys.exit("This script needs 'requests'.  Install it with:  pip install requests")

from catalog_discover_osm import CIVIC_TITLE_RX, CIVIC_HOLIDAY_RX
from mapsee_ingest import (NormalizedEvent, EventStore, make_fingerprint, norm_categories,
                           notice_reason, strip_notice, LOCALIST_FINGERPRINT_PREFIX, USER_AGENT)

# Event.status values that take an event off the map. Measured 2026-10-05 on the
# first page (days=90, pp=100) of all 56 sources: 5,410 "live", 4 "soldout", 3
# "canceled" of 5,417. Sold out is still happening. "postponed" was not seen and
# is here because its date, like a cancelled one's, is not happening.
DEAD_STATUSES = frozenset({"canceled", "cancelled", "postponed"})

# The API's largest page.
PER_PAGE = 100

# PAGES ARE A BUDGET, NOT A GUESS ABOUT THE CALENDAR. This was a bare
# range(1, 11) until 2026-10-11, when one pp=1 request per configured tenant
# (page.total_items, days=90) found 18 of 56 holding more than the 1,000
# occurrence wraps ten pages could reach: 10,274 occurrences never read.
# events.in.gov had 3,099 over 31 pages and page 10 ended on 2026-10-26, so no
# Indiana state-park hike after that morning ever arrived; KU had 2,255, UT
# Austin 1,900, Stanford 1,825. Nothing said so: the loop simply ran out.
#
# A page is 100 EVENTS now (distinct=true, below), not 100 occurrences. The 57
# tenants held 25,285 distinct events on 281 pages that day, the largest KU's
# 1,752 on 18. Their busiest 90 days, one pp=1 request each over a past window
# (spring for a campus, summer for a state calendar): seven pass 2,000, Indiana
# at 3,638 the most. Twelve, those seven among them, need more than 20 pages
# once a quarter is added for growth, and carry their own `max_pages` beside
# the measurements that sized it; 20 reads the other 45 whole with that quarter
# to spare. The walk stops at page.total, so a cap costs nothing until a
# calendar really is that big, and a walk that ends on the cap says so.
DEFAULT_MAX_PAGES = 20

# Every configured tenant's robots.txt, read 2026-10-11 with the production
# User-Agent, is Localist's stock file: `Allow: /` and `Crawl-delay: 1`, 57 of
# 57. The API is a documented one and so not bound by the file, but the delay
# is the publisher saying how fast, and tribe and ics honour theirs; the pages
# of one tenant used to go back to back.
DEFAULT_CRAWL_DELAY = 1.0

# Localist event_type filter name -> Mapsee frontend category KEY.
_TYPE_MAP = {
    "concert": "music", "music": "music", "performance": "arts",
    # A campus calendar's own "Theatre" event_type is the least ambiguous signal
    # any adapter gets, and it used to land on 'arts' — so a production showed a
    # 🎨 pin labelled Arts, and nothing downstream ever corrected it:
    # _PROMOTABLE_TO_THEATER in mapsee_supabase_sync.py is {"music", "other"},
    # which does not include 'arts'. 'performance' stays 'arts' on purpose — a
    # dance or a recital is tagged that way as often as a play is.
    "theatre": "theater", "theater": "theater",
    "art": "arts", "exhibit": "arts", "exhibition": "arts",
    "dance": "arts", "film": "arts", "lecture": "learning", "workshop": "learning",
    "class": "learning", "seminar": "learning", "conference": "learning",
    "athletics": "sports", "sports": "sports", "game": "sports",
    "volunteer": "volunteer", "community": "community", "festival": "music",
    "food": "food", "market": "market", "kids": "kids", "family": "kids",
    "outdoor": "outdoors", "recreation": "outdoors",
    # movement (wegosie.com). Campus calendars carry these as their own
    # event_types, and every one of them used to land on "community".
    "fitness": "fitness", "wellness": "fitness", "exercise": "fitness",
    "yoga": "fitness", "intramural": "fitness", "run": "running",
    "walk": "fitness", "hike": "outdoors", "bike": "fitness",
    # A STATE PARKS CALENDAR'S OWN OUTDOOR TYPES. Matching is by exact name, and
    # NC DNCR (events.dncr.nc.gov) types its ranger hikes, paddles and bird walks
    # "Outdoor & Recreation", "Nature & Wildlife Programs" and "Outdoor Recreation
    # (kayak, paddle, hikes)"; UVM's walking groups are "Outdoor Recreation". On
    # the 2026-10-11 walk of all 57 tenants (25,197 events) those four names were
    # on 69 events, every one an outdoor programme read by title (Fall Colors Hike,
    # Hunter's Moon Paddle, Beginner Bird Walk, Night Hike), and all 69 landed on
    # community; of the 200 events titled a hike, paddle or guided walk, 199 did.
    # The campus "Sports & Recreation" family stays unmapped: it is varsity games
    # and gym classes (Men's Water Polo, Body HIIT).
    "outdoor & recreation": "outdoors", "outdoor recreation": "outdoors",
    "outdoor recreation (kayak, paddle, hikes)": "outdoors",
    "nature & wildlife programs": "outdoors",
    "family outing": "kids", "live concert": "music", "live theatre": "theater",
    "live music, concerts, & performances": "music", "openings & exhibits": "arts",
    "fun while learning": "learning", "classes & workshops": "learning",
    "workshop/lesson/class": "learning", "farmers markets": "market",
    "expo / market / vendor show": "market", "food trucks": "food",
    "galleries & exhibitions": "arts", "fine arts & performing arts": "arts",
}


# WHAT IT COSTS, IN WORDS ../mapsee's 0227 READS. Every Localist event carries
# `free` (a bool) and `ticket_cost` (free text), and until 2026-10-12 neither
# was read: the publisher's own "free" never reached the map, and 0227 (which
# tags offer:free from a row's TITLE and DESCRIPTION only) could not put a free
# hike or concert on /c/<city>/free unless its blurb happened to say so.
#
# Measured on the 2026-10-11 walk of all 57 tenants (25,197 distinct events,
# days=90): 3,592 carry free=true, and 133 of them say otherwise in their own
# fields, every one read by hand:
#   * 60 name a price in ticket_cost: "Admission Cost $15 Student Cost FREE"
#     (OSU, x6), "$53–68 | UCSD Student: Free tickets via SSO" (x11),
#     "Free-$390", "Adults $5, Children 8 and under are free" (DNCR);
#   * 31 say in ticket_cost who it is free FOR: "Free for students and Rec
#     Sports members" (OSU, x11), "Free for students/staff/faculty with ID"
#     (UT Dallas, x10), "Students Free", "Free with Eagle ID";
#   * 42 say it in the blurb: a fee (7: "General admission is $2.00", "a small
#     $10 dollar fee for this event", "$300 certification fee", "THB
#     250/person"), "day use fees may apply" (1), or an audience (34:
#     "available only to University of Rochester Employees", x8; "All enrolled
#     students are eligible", Stanford CAPS, x5). 2 of the 42 are this rule
#     being cautious ("Film tickets are $7" beside a free gallery;
#     "invitation-only discussions and a public keynote") and cost only the
#     free line.
# So the flag is right 3,461 times in 3,592 (96.4%). The rule below writes
# "Free to attend." on 3,459 of them, and 100 of those read at random name no
# price for getting in. The 7 unflagged events whose ticket_cost says "No cost"
# stay unflagged: the publisher did not tick it.
#
# A price in ticket_cost (1,104 events, flagged or not) is said as AMOUNTS, not
# quoted: quoting the field whole carried 13 discount and 2 pay-what-you-can
# tags into 0227 ("Members receive 20% discount", and one false: "Cornell
# discounts do not apply to this event"). "(not free)" is 0227's veto
# (FREE_NEG), so a priced row cannot be tagged free from its own prose: the
# UC San Diego basketball games ($22, $17) were, off "Admission is FREE for UC
# San Diego undergraduate students". The line goes FIRST, ahead of the sync's
# 800-character cut (mapsee_supabase_sync._cap_prose).
#
# Replayed through ingest() and the sync's to_row, the 12,547 rows those pages
# store went from 884 tagged offer:free by 0227's own predicate to 2,980: 2,135
# gained (every "Free to attend." row is tagged), 39 lost (30 priced and 9
# restricted rows whose prose had said free), and no row gained or lost any
# other tag. Fingerprints are untouched: the description is not part of one.
# The line does cost the sync's keyword scan (_DESC_SCAN_CHARS, the first 600
# characters) its last few words: 5 of the 12,547 lost a secondary door.
FREE_LINE = "🎟 Free to attend."
RESTRICTED_LINE = "🎟 Not a free public admission offer. Eligibility restrictions apply."   # mapsee_admission's words

# "$12", "$8.50", "$1,795", "$53–68", "$5 - $10", "THB 250": one listed price.
# A comma is a thousands separator only before three digits: "$12, $10" is two.
_NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+"
_NUM_RX = re.compile(_NUM)
_PRICE_RX = re.compile(
    rf"(?:US\s?)?[$€£]\s*(?:{_NUM})(?:\s*[-–]\s*[$€£]?\s*(?:{_NUM}))?"
    rf"|\b(?:USD|CAD|THB|EUR|GBP)\s?(?:{_NUM})", re.I)
# A cost field that is only a number ("10", "15.99", "0.00") is that price.
_BARE_PRICE_RX = re.compile(r"^\s*\d{1,5}(?:\.\d{1,2})?\s*$")
_ZERO_TIER_RX = re.compile(r"\bfree\b|\bno\s+(?:cost|charge)\b|\bcomplimentary\b", re.I)
# A cost field that names an audience names who it is free FOR.
_AUDIENCE_RX = re.compile(
    r"(?i:\b(?:students?|members?|membership|faculty|staff|employees?|alumni|cardholders?|pass\s*holders?|"
    r"residents?|military|veterans?|seniors?|children|kids|youth)\b)|\bID\b")
_FEES_MAY_APPLY_RX = re.compile(
    r"\b(?:day[- ]use|entrance|entry|park(?:ing)?)\s+fees?\s+(?:may\s+)?(?:appl(?:y|ies)|required|remains?)\b"
    r"|\bfees?\s+may\s+apply\b", re.I)
# A blurb sentence with a price is a fee for getting in when it says so...
_FEE_WORD_RX = re.compile(
    r"\b(?:fees?|admission|costs?|price[sd]?|tickets?|registration|charged?|"
    r"per\s+(?:person|pair|adult|child|team|family|couple|ticket))\b", re.I)
# ...and not when the money is a prize, a perk, a purchase, a donation or
# somebody else's fee (the Halloween pet parade is free to watch; "Entry fee
# for all pets participating is $10").
_NOT_ADMISSION_RX = re.compile(
    r"\b(?:prizes?|awards?|grants?|gift\s*cards?|scholarships?|funding|funds?|raised|million|billion|"
    r"parking|lunch|dinner|breakfast|meals?|books?|purchased?|optional|merch\w*|raffle|budget|salary|"
    r"tax(?:es)?|less\s+than|valued|worth|virtual|online|participa\w*|vendors?|exhibitors?|sponsors?|"
    r"booths?|teams?)\b|\bsuggested\s+(?:donation|contribution)\b"
    r"|\bdonations?\s+(?:of|are|is|will|welcome|accepted|appreciated|encouraged|support)\b", re.I)
# ...and a blurb that names who may come names who it is free for.
_ONLY_FOR_RX = re.compile(
    r"\bonly\s+(?:intended\s+)?(?:for|to|open\s+to)\s+(?:\w+\s+){0,3}(?:students?|staff|faculty|employees?|members?|majors?)\b"
    r"|\b(?:students?|staff|faculty|employees?|members?|majors?|alumni|veterans)\s+only\b"
    r"(?!\s+(?:need|needs|have|want|get|know|can|to)\b)"
    r"|\b(?:by\s+)?invitation[- ]only\b|\bopen\s+only\s+to\b"
    r"|\bexclusively\s+for\s+(?:\w+\s+){0,3}(?:students?|staff|faculty|employees?|members?)\b"
    r"|\bbenefits?[- ]eligible\b|\bfee[- ]paying\b"
    r"|\b(?:enrolled\s+students|community|employees|staff|faculty)\s+(?:is|are)\s+eligible\s+to\s+"
    r"(?:attend|receive|participate)\b"
    r"|\bfree\s+(?:only\s+)?(?:for|to)\s+(?:\w+\s+){0,3}(?:employees?|faculty|staff)\b"
    r"|\bmust\s+be\s+(?:employed|enrolled|an?\s+(?:current\s+)?(?:\w+\s+)?(?:student|member|employee))\b"
    r"|\baccompanied\s+by\s+(?:an?\s+)?(?:\w+\s+){0,3}member\b", re.I)
# Sentences, and the run-together ones Localist's description_text makes of
# "<p>Admission</p><p>General admission is $2.00</p>" ("...is $2.00Admission is").
_SENTENCE_RX = re.compile(r"(?<=[.!?;])\s+|(?<=[a-z0-9])(?=[A-Z][a-z]+ is\b)")


def _amounts(text: str) -> List[Tuple[str, List[float]]]:
    """(price as written, its numbers) for each price in `text`."""
    out = []
    found = [m.group(0) for m in _PRICE_RX.finditer(text or "")]
    if not found and _BARE_PRICE_RX.match(text or ""):
        found = [text.strip()]
    for tok in found:
        nums = [float(n.replace(",", "")) for n in _NUM_RX.findall(tok)]
        out.append((" ".join(tok.split()), nums))
    return out


def _blurb_says_otherwise(text: str) -> Optional[str]:
    """Why a blurb contradicts a free=true flag, or None."""
    for sentence in _SENTENCE_RX.split(text or ""):
        if (any(n > 0 for _, nums in _amounts(sentence) for n in nums)
                and _FEE_WORD_RX.search(sentence) and not _NOT_ADMISSION_RX.search(sentence)):
            return "a fee in the blurb"
    if _ONLY_FOR_RX.search(text or ""):
        return "an audience in the blurb"
    if _FEES_MAY_APPLY_RX.search(text or ""):
        return "fees may apply"
    return None


def cost_line(event: Dict[str, Any]) -> Tuple[Optional[str], str]:
    """(the description's leading cost line or None, what it says).

    "free" only when the publisher ticked `free` and neither ticket_cost nor
    the blurb says otherwise; "priced" when ticket_cost names a price, said as
    its amounts, "(not free)" or "(not free for everyone)" beside a free tier;
    "restricted" when the flag is ticked and ticket_cost names who it is for.
    A flag the blurb contradicts ("contradicted"), and no flag ("none"), write
    nothing: the row says what its own text says, as it did before."""
    cost = " ".join(str(event.get("ticket_cost") or "").split())
    prices = _amounts(cost)
    positive = [tok for tok, nums in prices if any(n > 0 for n in nums)]
    if positive:
        some_free = bool(_ZERO_TIER_RX.search(cost)) or any(n == 0 for _, nums in prices for n in nums)
        tail = "not free for everyone" if some_free else "not free"
        listed = ", ".join(dict.fromkeys(positive[:4]))
        return f"🎟 Price as listed: {listed} ({tail}).", "priced"
    if event.get("free") is not True:
        return None, "none"
    if _FEES_MAY_APPLY_RX.search(cost):
        return None, "contradicted"
    if _AUDIENCE_RX.search(cost):
        return RESTRICTED_LINE, "restricted"
    if _blurb_says_otherwise(" ".join((event.get("description_text") or "").split())):
        return None, "contradicted"
    return FREE_LINE, "free"


def _categories(event: Dict[str, Any], default: Optional[str]) -> tuple:
    """(primary, extras). Localist events carry a LIST of event_types — a campus
    "Wellness Walk" is tagged Recreation AND Wellness — and this used to return
    the first match and bin the rest. Keeping the others as secondaries is free
    breadth: that walk now reaches both the outdoors and the movement lens."""
    hits = []
    for t in (((event.get("filters") or {}).get("event_types")) or []):
        m = _TYPE_MAP.get((t.get("name") or "").strip().lower())
        if m and m not in hits:
            hits.append(m)
    if not hits:
        return (default or "community", [])
    return (hits[0], norm_categories(hits[0], hits[1:]))


def _instance(event: Dict[str, Any]) -> Dict[str, Any]:
    """The single occurrence Localist attached to THIS wrap.

    /api/2/events returns one wrap PER OCCURRENCE, not per event: a three-month
    exhibition comes back once for every day it is open, same event id each
    time, each wrap carrying exactly one instance on a different date. Measured
    on UT Dallas 2026-08-12: 774 wraps for 357 distinct events, one exhibition
    accounting for 59 of them on its own.
    """
    inst = event.get("event_instances") or []
    return (inst[0].get("event_instance") or {}) if (inst and isinstance(inst[0], dict)) else {}


def _instance_start(event: Dict[str, Any]) -> str:
    return str(_instance(event).get("start") or "")


def dead_status(wrap: Dict[str, Any]) -> Optional[str]:
    status = str((wrap.get("event") or {}).get("status") or "").strip().lower()
    return status if status in DEAD_STATUSES else None


def _stable_id(event, src):
    host = urlsplit(src.get("base_url") or "").hostname
    eid = str(event.get("id") or "").strip()
    if host and eid.isascii() and eid.isdecimal():
        return LOCALIST_FINGERPRINT_PREFIX + hashlib.sha1(f"{host}\n{eid}".encode()).hexdigest()
    return None


def _source(src):
    return "localist:" + src["name"].lower().replace(" ", "-")


# Visit Plano set status=live on "Family Day! Vibrant Holiday Tree - SOLD OUT!".
# Only accept a standalone notice at a title edge, never ticket-policy prose.
_SOLD_TITLE = re.compile(
    r"^(?:\[sold[ -]out\]|sold[ -]out\s*[:!–—-])|"
    r"(?:\s[-–—:]\s*|[\[(])sold[ -]out[!.)\]]*\s*$", re.I)
_SOLD_STATUSES = frozenset({"soldout", "sold-out", "sold_out", "sold out"})


def to_event(wrap: Dict[str, Any], src: Dict[str, Any], *,
             tombstone: bool = False) -> Optional[NormalizedEvent]:
    """The live row, or with tombstone=True the record of an event Localist marks
    canceled (for EventStore.cancel); None for the other kind. One builder, so
    the tombstone carries the same key as the live row. The status is the
    EVENT's, so it covers every occurrence."""
    event = wrap.get("event") or {}
    title = (event.get("title") or "").strip()
    if bool(dead_status(wrap)) != tombstone:
        return None
    stable = _stable_id(event, src)
    event_id = str(event.get("id") or "").strip()
    # "CANCELED: Ecology Seminar Series: Joseph Hoyt" (UGA, 2026-10-05) was
    # stored under the title inside the notice; "CANCELLED" alone names nothing.
    if tombstone and notice_reason(title):
        title = strip_notice(title)
    inst0 = _instance(event)
    start = inst0.get("start")
    end = inst0.get("end")
    geo = event.get("geo") or {}
    try:
        lat = float(geo.get("latitude"))
        lon = float(geo.get("longitude"))
    except (TypeError, ValueError):
        lat = lon = None
    if not (title and start and lat is not None and lon is not None
            and -90 <= lat <= 90 and -180 <= lon <= 180 and (lat or lon)):
        # A withdrawn listing can lose its location, title or schedule. Never
        # reconstruct a shared legacy key from missing data.
        if tombstone and stable:
            return NormalizedEvent(source=_source(src), source_id=event_id,
                                   name=title or "", fingerprint=stable)
        return None
    # Reproduce the old key for in-place adoption. Its date was the event's
    # first date, independent of the first occurrence in today's window.
    date_key = str(event.get("first_date") or start)[:10]
    desc = (event.get("description_text") or "").strip() or None
    if desc:
        desc = " ".join(desc.split())
    # The cost line LEADS (see FREE_LINE): the description is not part of the
    # fingerprint, so this changes no row's identity.
    line, _ = cost_line(event)
    if line:
        desc = f"{line}\n\n{desc}" if desc else line
    place = event.get("location_name") or geo.get("street")
    old_key = make_fingerprint(title, date_key, place)
    url = event.get("localist_url") or event.get("url") or None
    details = None
    if src.get("daily") and stable and not tombstone:
        status = str(event.get("status") or "").strip().lower()
        if status in _SOLD_STATUSES or _SOLD_TITLE.search(title):
            offer = {"availability": "SoldOut"}
            if url:
                offer["url"] = url
            details = {"offer": offer}
            if not _SOLD_TITLE.search(title):
                desc = "Sold out." + ("\n\n" + desc if desc else "")
        elif status == "live":
            # Under --only-new, {} refreshes the row and clears a prior sold
            # notice without claiming that tickets are currently in stock.
            details = {}
    category, categories = _categories(event, src.get("category"))
    if src.get("daily") and category == "community":
        # The visitor bureau files children's classes and markets together
        # as "Special Events". Retain community as a secondary category.
        for rx, tag in ((r"\b(?:family (?:fun )?day|kids night out|story ?time)\b", "kids"),
                        (r"\b(?:farmers'?|quest|craft) market\b", "market"),
                        (r"\bworkshops?\b", "learning")):
            if re.search(rx, title, re.I):
                category, categories = tag, ["community"]
                break
    nev = NormalizedEvent(
        source=_source(src),
        source_id=event_id or old_key,
        name=title,
        description=desc,
        start_local=start,
        end_local=end,
        venue_name=place,
        latitude=lat, longitude=lon, coords_exact=src.get("daily") is True,
        address=geo.get("street"), city=geo.get("city"),
        region=geo.get("state"), country=geo.get("country"), postal_code=geo.get("zip"),
        category=category, categories=categories,
        poster_image_url=event.get("photo_url") or None,
        ticket_url=url, source_details=details,
        legacy_fingerprints=[old_key] if stable else [],
    )
    nev.fingerprint = stable or old_key
    return nev


def ingest(store: EventStore, session, src: Dict[str, Any]) -> int:
    base = (src.get("base_url") or "").rstrip("/")
    if not base:
        return 0                                           # allow note-only config entries
    name = src.get("name", "?")
    days = src.get("days", 90)
    max_pages = max(1, int(src.get("max_pages") or DEFAULT_MAX_PAGES))
    delay = float(src.get("crawl_delay", DEFAULT_CRAWL_DELAY) or 0)
    # A STATE'S CALENDAR IS A TOWN HALL'S TOO, and reading it to the end reads
    # its meetings to the end. events.in.gov is every Indiana county and town
    # posting into one Localist: the walk past page 10 (2026-10-11) took its
    # rows from 496 to 870, and its town-hall titles from 69 to 151 against
    # hike and walk titles from 65 to 95. "Town Council Meeting" x8, "Board of
    # Commissioners - Hybrid" x8, "Board of Zoning Appeals", "Thanksgiving Day
    # Holiday" (the courthouse is shut), and every one of them on the community
    # door: Indiana's only event_type is "Events". Same phrases and same gate
    # as ics and tribe, a `_found` that starts with civic:; read title by
    # title, none of the 151 is an event. Never for a campus: across the other
    # tenants the phrases hit 45 rows and some are real ("BTV City Council
    # Meeting and Insomnia Cookies", UVM), so a campus that needs it gets a
    # skip_title instead.
    is_civic = str(src.get("_found", "")).startswith("civic:")
    # ...and for a calendar whose meetings are named some other way, or that
    # programmes its holidays: the eleven events NC DNCR types "Public Meetings"
    # include "Fall 2026 Quarterly Meeting" (the American Indian Heritage
    # Commission), which the phrases miss, while its one holiday title,
    # "Indigenous Peoples Day", is a free day of canoeing and flintknapping at
    # Hanging Rock State Park, which the holiday rule would have refused.
    skip_title = None
    include_title = re.compile(src["include_title"], re.I) if src.get("include_title") else None
    daily = src.get("daily") is True
    skip_ids = {str(i) for i in src.get("skip_ids", ())}
    if daily:
        store.complete_reads.pop(_source(src), None)
    if src.get("skip_title"):
        try:
            skip_title = re.compile(src["skip_title"], re.I)
        except (re.error, TypeError) as exc:
            raise ValueError(f"{name}: invalid skip_title regex: {exc}") from exc
    # One wrap per OCCURRENCE arrives (see _instance), and they span pages, so
    # collapse by event id across the whole fetch before anything is upserted.
    # Keeping the EARLIEST occurrence makes start_local the next upcoming date
    # rather than whichever wrap happened to land first, which is what the
    # listing should show and what _fill_missing was silently deciding before.
    #
    # Upserting each wrap also meant EventStore.upsert ran once per occurrence
    # for the same (source, source_id), popping and re-adding the record every
    # time. Sixty writes to arrive where one belongs.
    #
    # distinct=true asks the API to do that collapse itself: one wrap per event,
    # carrying its first instance in the window, which is the occurrence the
    # collapse keeps. Measured 2026-10-11 over all 57 tenants (days=90): 48,710
    # wraps became 25,285 events, and 515 pages became 281. The old walk and
    # this one, run the same evening, stored 11,246 rows in common, identical
    # field for field; the old walk's only two others were publisher edits
    # between the runs (one event deleted, its /api/2/events/<id> a 404; one
    # that lost its geo). The collapse stays, for a server that ignores the
    # parameter.
    best: Dict[Any, Dict[str, Any]] = {}
    order: List[Any] = []
    seen_wraps = 0
    pages = 0
    total_pages: Optional[int] = None
    manifest = None
    complete = daily
    last = False
    for page in range(1, max_pages + 1):
        if page > 1 and delay > 0:
            time.sleep(delay)                              # robots.txt Crawl-delay
        # A failed page ends the walk and keeps what the earlier pages brought.
        # It used to raise into main()'s per-source handler, which threw away
        # every page already read, and a longer walk is more pages to time out:
        # UGA's page 9 timed out in the 2026-10-11 measurement, and the eight
        # before it still gave 583 rows where the old code would have kept none.
        try:
            r = session.get(f"{base}/api/2/events",
                            params={"days": days, "pp": PER_PAGE, "page": page,
                                    "distinct": "true"}, timeout=25)
        except Exception as exc:                           # noqa: BLE001
            print(f"[localist] {name} p{page} failed: {type(exc).__name__}: {exc}")
            break
        if r.status_code != 200:
            print(f"[localist] {name} p{page} HTTP {r.status_code}")
            break
        try:
            data = r.json()
        except ValueError as exc:
            print(f"[localist] {name} p{page} bad JSON: {exc}")
            break
        pages += 1
        events = data.get("events") or []
        if daily:
            # Page drift, stale snapshots, duplicate IDs or a missing page
            # must never authorize absence or reopening. Still take explicit
            # cancellations and useful rows from every successful page.
            meta = data.get("page") or {}
            dates = data.get("date") or {}
            try:
                first, final = date.fromisoformat(dates["first"]), date.fromisoformat(dates["last"])
                if abs((first - datetime.now(timezone.utc).date()).days) > 1:
                    # A stale live flag could clear yesterday's sold-out notice.
                    print(f"::warning::Localist {name}: ignoring stale page dated {first}")
                    break
                snapshot = (first, final, int(meta["total"]), int(meta["total_items"]))
                if manifest is None:
                    manifest = snapshot
                complete &= (bool(events) and snapshot == manifest and int(meta["current"]) == page
                             and (final - first).days == int(days))
            except (TypeError, ValueError, KeyError):
                complete = False
        if not events:
            last = True
            break
        for wrap in events:
            seen_wraps += 1
            event = wrap.get("event") or {}
            # No id to group on -> keep the wrap on its own key rather than
            # letting every id-less event collapse into one.
            key = event.get("id")
            if key is None:
                key = ("_noid", seen_wraps)
            elif daily:
                key = str(key).strip()
            prev = best.get(key)
            if prev is None:
                best[key] = wrap
                order.append(key)
            elif daily and (dead_status(prev) or dead_status(wrap)):
                # An explicitly cancelled event is off across all instances.
                if dead_status(wrap):
                    best[key] = wrap
            elif _instance_start(event) < _instance_start(prev.get("event") or {}):
                best[key] = wrap
        # THE LAST PAGE IS THE ONE THE API NAMES. page.total is the page count
        # (page.total_items the wraps it counts); a response without the block
        # ends on its first short page instead of asking for one more empty one.
        pg = data.get("page") or {}
        try:
            total_pages = int(pg["total"]) if pg.get("total") is not None else None
            current = int(pg.get("current") or page)
        except (TypeError, ValueError):
            total_pages, current = None, page
        if total_pages is not None:
            if current >= total_pages:
                last = True
                break
        elif len(events) < PER_PAGE:
            last = True
            break
    if not last and pages == max_pages:
        left = (f"{total_pages - pages} of {total_pages} pages unread" if total_pages
                else "more pages may follow")
        print(f"[localist] {name}: stopped at max_pages={max_pages}, {left}; "
              f"raise its max_pages in the config")
    kept = cancelled = governance = title_filtered = 0
    costs: Counter = Counter()                            # what cost_line said of each kept row
    for key in order:
        dead = dead_status(best[key])
        if daily:
            event = best[key]["event"]
            identity = _stable_id(event, src)
            if not identity:
                complete = False
                continue
            # A filter change, a missing pin or an unreadable row is not a
            # deletion. Only keys missing from the publisher can be absent.
            store.mark_seen(_source(src), identity)
            if not dead:
                status = str(event.get("status") or "").strip().lower()
                if status != "live" and status not in _SOLD_STATUSES:
                    complete = False
                    continue
                if (event.get("private") or event.get("rejected")
                        or event.get("show_in_listings") is False
                        or event.get("publish_status") != "published"
                        or event.get("experience") != "inperson"):
                    continue
        nev = to_event(best[key], src, tombstone=bool(dead))
        if not nev:
            continue
        notice = notice_reason(nev.name) if nev.fingerprint.startswith(LOCALIST_FINGERPRINT_PREFIX) else None
        if notice and not dead:
            # The notice still has the event's own stable ID. The old title key
            # can be targeted too, subject to the sync's source URL guard.
            title = strip_notice(nev.name)
            if title:
                event = best[key]["event"]
                date_key = str(event.get("first_date") or nev.start_local)[:10]
                nev.legacy_fingerprints = [make_fingerprint(title, date_key, nev.venue_name)]
                nev.name = title
                if store.cancel(nev, notice, notice=True) == "cancelled":
                    cancelled += 1
            continue
        if dead:
            # Refused, it stayed on the map if an earlier run stored it. Not
            # filtered by title: a meeting stored before the filter existed is
            # still on the map, and its cancellation is what takes it off.
            if store.cancel(nev, f"status:{dead}") == "cancelled":
                cancelled += 1
            continue
        if is_civic and (CIVIC_TITLE_RX.search(nev.name)
                         or CIVIC_HOLIDAY_RX.match(nev.name.strip())):
            governance += 1
            continue
        if (str(key) in skip_ids or (skip_title and skip_title.search(nev.name))
                or (include_title and not include_title.search(nev.name))
                or (src.get("region") and nev.region != src["region"])):
            title_filtered += 1
            continue
        store.upsert(nev)
        kept += 1
        costs[cost_line((best[key].get("event") or {}))[1]] += 1
    collapsed = seen_wraps - len(order)
    if daily:
        if complete and last and manifest and not collapsed and (pages, seen_wraps) == manifest[2:]:
            store.mark_complete(_source(src), manifest[0], manifest[1])
        else:
            print(f"::warning::Localist {name}: incomplete snapshot, no absence or reopening")
    print(f"[localist] {name}: kept {kept} of {len(order)} event(s) on {pages} page(s)"
          + (f" ({collapsed} duplicate occurrence wrap(s) collapsed)" if collapsed else "")
          + (f" ({governance} town-hall row(s) refused)" if governance else "")
          + (f" ({title_filtered} title-filtered)" if title_filtered else "")
          + (f"; {cancelled} canceled (tombstoned)" if cancelled else "")
          + (f"; cost: {costs['free']} free, {costs['priced']} priced, {costs['restricted']} restricted, "
             f"{costs['contradicted']} flagged free but contradicted" if kept else ""))
    return kept


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Import Localist calendars into the Mapsee store.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--store", default="mapsee_events.json")
    ap.add_argument("--cadence", choices=("daily", "extra", "all"), default="all")
    a = ap.parse_args(argv)
    sources = json.loads(open(a.config, encoding="utf-8").read())
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    store = EventStore(a.store)
    total = 0
    for src in sources:
        if a.cadence != "all" and (src.get("daily") is True) != (a.cadence == "daily"):
            continue
        try:
            total += ingest(store, session, src)
        except Exception as exc:
            print(f"[localist] {src.get('name', '?')} FAILED: {exc}")
    store.save()
    print(f"[localist] done: +{total}; store now holds {len(store.records)} unique events.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
