#!/usr/bin/env python3
"""
mapsee_ingest.py  —  Mapsee unified event ingestor (Phase 0 + Phase 1)
=============================================================================
One command that populates the Mapsee events "database" (a JSON store by
default) from multiple COMPLIANT sources, normalizing and DEDUPING as it goes:

  1. TICKETMASTER Discovery API   — the ticketed/mid-and-up backbone
  2. VENUE iCal / .ics feeds      — indie / DIY long tail (facts are free)
  3. VENUE schema.org/Event JSON-LD embedded in public event pages

The same show appearing on Ticketmaster AND a venue's own calendar collapses
into ONE canonical record (deduped on a name+date+venue fingerprint), while
re-runs never create duplicates. This supersedes the earlier
`mapsee_ingest_ticketmaster.py` (Ticketmaster-only) file.

-----------------------------------------------------------------------------
WHY THESE SOURCES (compliance recap)
-----------------------------------------------------------------------------
Ticketmaster's ToU permit an event-discovery app (link back to buy; cache only
for "reasonable periods"; monetize via the affiliate program). Venue-owned
calendars publish facts (date/venue/time) that aren't copyrightable (Feist);
we take the facts, keep a deep link, and HOTLINK poster images rather than
re-hosting them. SeatGeek / Bandsintown / Songkick bar aggregation in their
ToS, and DICE has no public API — they are left as TODO hooks for later,
partnership-based integration.

-----------------------------------------------------------------------------
REQUIREMENTS
-----------------------------------------------------------------------------
* Python 3.9+
* pip install requests
* Ticketmaster API key (Consumer Key), free & instant:
      https://developer.ticketmaster.com/
      export TICKETMASTER_API_KEY=your_consumer_key
  (Only the Consumer Key is needed for Discovery; the Consumer Secret is for
   the OAuth Commerce/partner APIs and is NOT used here.)

-----------------------------------------------------------------------------
USAGE
-----------------------------------------------------------------------------
  # Ticketmaster only, by city:
  python mapsee_ingest.py --city "Nashville" --store mapsee_events.json

  # Ticketmaster by geo point + radius:
  python mapsee_ingest.py --latlong 36.1627,-86.7816 --radius 25 --unit miles

  # Add venue calendars (repeatable), auto-detected .ics vs HTML page:
  python mapsee_ingest.py --city "Nashville" \
      --ics-url https://thevenue.example/events.ics \
      --page-url https://anothervenue.example/calendar

  # Or list venue feeds in a file (one per line; see --venues-file):
  python mapsee_ingest.py --city "Nashville" --venues-file venues.txt

  venues.txt lines look like (label optional; ics/page auto-detected):
      ics   https://thevenue.example/events.ics
      page  https://anothervenue.example/shows
      https://thirdvenue.example/calendar.ics      # auto → ics

The store is a JSON file you can inspect directly. In production, point
write_to_mapsee() at a real DB (see the TODO near the bottom).

NOTE: needs a valid Ticketmaster key and network access to actually fetch.
=============================================================================
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import logging
import math
import os
import random
import re
import shutil
import sys
import tempfile
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple

try:
    import requests
except ImportError:  # pragma: no cover
    sys.exit("This script needs 'requests'.  Install it with:  pip install requests")

try:
    from zoneinfo import ZoneInfo          # stdlib 3.9+, used to resolve ICS TZIDs
except ImportError:                        # pragma: no cover
    ZoneInfo = None  # type: ignore

# Not optional and deliberately not guarded: EventStore refuses rows with it, so
# an ImportError here must stop the run rather than silently reopen the door.
from mapsee_spam import implausible_end, spam_reason


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
DISCOVERY_URL = "https://app.ticketmaster.com/discovery/v2/events.json"
API_KEY_ENV = "TICKETMASTER_API_KEY"

MIN_REQUEST_INTERVAL_S = 0.5     # ~2 req/sec (Ticketmaster FAQ says 2/sec)
DEFAULT_PAGE_SIZE = 100
MAX_RESULT_WINDOW = 1000         # Discovery only returns the first ~1,000 hits

MAX_RETRIES = 5
BACKOFF_BASE_S = 1.0
BACKOFF_CAP_S = 30.0

# The same agent every adapter sends (README, Conduct). This was a placeholder,
# "MapseeBot/0.2" at mapsee.example, which no operator could reach.
USER_AGENT = "MapseeAggregator/1.0 (+https://mapsee.me; events@mapsee.me)"

log = logging.getLogger("mapsee.ingest")


# --------------------------------------------------------------------------- #
# Generic helpers
# --------------------------------------------------------------------------- #
def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _to_float(value: Any) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


_WORD_RE = re.compile(r"\w+")


def normalize_text(value: Optional[str]) -> str:
    """Lower-case, de-punctuate, collapse whitespace, drop a leading 'the '."""
    if not value:
        return ""
    # Each run of punctuation or whitespace separates two Unicode words.
    # Expand '&' first so existing keys for names like A&B stay stable.
    text = " ".join(_WORD_RE.findall(value.lower().replace("&", "and")))
    if text.startswith("the "):
        text = text[4:]
    return text


_GEOHASH_BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"


def geohash_encode(lat: float, lon: float, precision: int = 9) -> str:
    """Standard geohash encoder (Ticketmaster's geoPoint param expects one)."""
    lat_lo, lat_hi = -90.0, 90.0
    lon_lo, lon_hi = -180.0, 180.0
    bits = [16, 8, 4, 2, 1]
    out: List[str] = []
    bit = ch = 0
    even = True
    while len(out) < precision:
        if even:
            mid = (lon_lo + lon_hi) / 2
            if lon > mid:
                ch |= bits[bit]; lon_lo = mid
            else:
                lon_hi = mid
        else:
            mid = (lat_lo + lat_hi) / 2
            if lat > mid:
                ch |= bits[bit]; lat_lo = mid
            else:
                lat_hi = mid
        even = not even
        if bit < 4:
            bit += 1
        else:
            out.append(_GEOHASH_BASE32[ch]); bit = ch = 0
    return "".join(out)


def make_fingerprint(name: str, local_date: Optional[str], venue_name: Optional[str],
                     city: Optional[str] = None) -> str:
    """Cross-source dedupe key: normalized(headliner) | YYYY-MM-DD | normalized(venue|city)."""
    date_key = (local_date or "")[:10]
    place = normalize_text(venue_name) or normalize_text(city)
    basis = f"{normalize_text(name)}|{date_key}|{place}"
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------- #
# "Is this a place at all?" — shared refusals for rows that have COORDINATES and
# still do not belong on a map. Both were written 2026-09-13 for one reported
# row, and both are here rather than in the adapter that hit them so the next
# adapter to need one does not re-derive it slightly differently.
# --------------------------------------------------------------------------- #

# mapsee is a map, and a Zoom call is not somewhere you can go. Adapters already
# refuse an event with no coordinates for exactly this reason
# (mapsee_ingest_meetup: "online / no venue -> can't map it"; the JSON-LD adapter
# refuses OnlineEventAttendanceMode outright) — but that check has a hole an
# organiser can walk through, by marking a virtual event PHYSICAL and typing
# something into the venue box. Then it has coordinates, it passes, and it goes
# on the map at an address nobody will ever stand at.
#
# Measured over 2,000 live event pages sampled from mapsee.me's own sitemaps: 40
# rows say in their own words that they happen on Zoom, and every one of them is
# pinned to a street. 35 of the 40 are online-only, all 35 arrived through
# Meetup, and all 35 are one commercial speed-dating network reposting the same
# template city by city ("Seattle Gay Virtual Speed Dating on Zoom — join from
# home", pinned to a Plus Code on Mercer Island).
#
# TWO PHRASES ARE DELIBERATELY NOT IN HERE, and both were in the first draft.
#   * "virtual class" and "virtual session". A Les Mills VIRTUAL class is held in
#     a real studio with the instructor on a screen, and OpenActive leisure
#     centres are the single biggest block of rows on the map (393 of the 2,000
#     sampled are book.everyoneactive.com alone, with titles like "R P M
#     Virtual"). Refusing those would quietly delete real bookable sessions to
#     remove a dating network. The other `virtual …` nouns fired 0 times across
#     the whole sample, so nothing is lost by leaving the ambiguous two out.
#   * "Zoom link". Measured 0 for 2: BOTH rows carrying it are hybrid — a sangha
#     and a meditation group that meet in a room and also stream. A listing that
#     publishes a dial-in is usually one that has somewhere to dial in FROM.
_ONLINE_ONLY_RX = re.compile(
    r"\b(on\s+zoom|via\s+zoom|over\s+zoom|zoom\s+(?:call|room|rounds?|meeting)|"
    r"join\s+(?:us\s+)?from\s+home|from\s+your\s+couch|"
    r"virtual(?:ly)?\s+(?:event|speed|meetup|gathering)|"
    r"online\s+(?:speed\s+dating|event|only)|"
    r"google\s+meet|microsoft\s+teams)\b", re.I)

# The other 5 of those 40, and they must stay: a sangha, a church service and a
# meditation group that genuinely run a room AND a stream. The phrase is the
# whole difference — "Online and In-Person" is a real event at a real address
# that also has a dial-in, and refusing it would take a working congregation off
# the map to remove a spam network. Checked against the TITLE as well as the
# blurb, because one of the five says it only in its title.
_HYBRID_RX = re.compile(
    r"\b(in[\s-]person|hybrid|on[\s-]?site|at\s+the\s+venue|in\s+the\s+room|"
    r"both\s+online\s+and|online\s*(?:&|and|/)\s*in)\b", re.I)


def looks_online_only(name: Optional[str], description: Optional[str]) -> bool:
    """Does this listing say, in its own words, that there is nowhere to turn up?

    Positive evidence only, and one clear hybrid phrase overrides it. Silence is
    NOT evidence: the overwhelming majority of event listings never mention how
    you attend, and reading that as "online" would empty the map.
    """
    text = f"{name or ''} {description or ''}"
    return bool(_ONLINE_ONLY_RX.search(text)) and not _HYBRID_RX.search(text)


# An Open Location Code ("JP7Q+33 Mercer Island"). Google Maps offers one when
# you drop a pin somewhere with no address, so it is what lands in a venue box
# that was filled in by a machine or by somebody with nothing to put there.
# Base-20 alphabet, deliberately: it excludes the vowels, so this cannot match
# an ordinary word with a plus in it.
_PLUS_CODE_RX = re.compile(r"^\s*[23456789CFGHJMPQRVWX]{4,8}\+[23456789CFGHJMPQRVWX]{2,3}\b", re.I)


def looks_like_plus_code(value: Optional[str]) -> bool:
    """Is this string a Plus Code rather than the name of a place?"""
    return bool(_PLUS_CODE_RX.match(value or ""))


def venue_is_only_a_plus_code(name: Optional[str], address: Optional[str]) -> bool:
    """The source gave a location box and put nothing human in it.

    BOTH halves must be a Plus Code, and that is the load-bearing part. Large
    parts of the world have no street addressing and a Plus Code is the honest
    ADDRESS there — but the venue is still called something. A row where the
    name and the address are the same machine string carries no venue at all,
    and would render a Plus Code to the reader as the name of a place.
    Measured over the same 2,000 pages: 6 rows carry a Plus Code anywhere, 5 of
    them in both boxes and all 5 from the speed-dating network; the sixth is a
    real hike whose venue is "2800 Torrey Pines Scenic Dr" and is untouched.
    """
    return looks_like_plus_code(name) and looks_like_plus_code(address)


# A venue box that holds only the city, or "to be announced". Meetup answers it
# with its own point for the city, which is a pin nobody is standing at. Live
# 2026-10-23 (5,880 rows near 12 metro centres), 24 Meetup rows named for their
# city or "wird noch bekannt gegeben" sat on that point: Berlin 52.52,13.405 x6,
# Paris x5, Melbourne x4 (Plenty Gorge x2 and Cathedral Ranges, hikes 40 min to
# 2 h out), Mexico City x3, London x2, New York x2, Amsterdam x2. The NAME is
# not enough: 5 rows called after their city carry a precise pin (a Coulée
# Verte walk at 48.8457,2.3648, 1.5 km from the centre, is one) and are kept.
# Nor is the address: "**Location:** Plenty Gorge (Approximately 40 minutes...)"
# is not empty. What marks the bare city is the point itself, within about 1 km
# of a centre we sweep (Meetup's Paris point is 121 m from ours). EVERY centre,
# not only the one whose sweep met the row: a row reaches the map through
# whichever sweep met it (and at the border the US leg's copy is the one
# written), and 24 of the 261 centres lie inside another's radius (Amsterdam 34 km from
# Utrecht's 25 mi sweep, Baltimore and Richmond inside DC's 100 mi one), so a
# test against the asking centre alone let a neighbour's sweep import the row
# its own sweep refused. The nearest two centres are 20 km apart, so 1 km never
# reaches the wrong one. A city that is nobody's centre is not caught: its
# point cannot be told from a pin. A name that says more than the city
# ("Melbourne CBD", "Berlino") is kept.
_TBA_VENUE_RX = re.compile(r"^(?:tba|tbc|tbd|to be (?:announced|confirmed|determined)|"
                           r"wird noch bekannt gegeben)$")
CITY_POINT_RADIUS_M = 1000.0


def _metres(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * 6371000.0 * math.asin(min(1.0, math.sqrt(h)))


def venue_is_only_a_city(name: Optional[str], city: Optional[str], lat: Any, lon: Any,
                         centres: Iterable[Tuple[float, float]]) -> bool:
    """The venue is the city (or "TBA") AND the pin is a city's own point: within
    CITY_POINT_RADIUS_M of any of `centres`, every point a sweep asks about.

    Both halves, like venue_is_only_a_plus_code. With no centre to compare
    against there is no telling a centroid from a real pin, so nothing is
    refused. The whole name, never a part: "TBD - Chicago" is a book club 703 m
    from Chicago's centre, on a pin of its own, and stays. The name is read
    first, so the distances are paid only by the rare row it matches."""
    lat, lon = _to_float(lat), _to_float(lon)
    n = normalize_text(name)
    if lat is None or lon is None or not n:
        return False
    if n != normalize_text(city) and not _TBA_VENUE_RX.match(n):
        return False
    return any(_metres((lat, lon), (float(c[0]), float(c[1]))) <= CITY_POINT_RADIUS_M
               for c in centres or ())


# A NOTICE IS NOT AN EVENT, AND ITS TITLE SAYS WHICH ONE IT IS. Calendars carry
# two kinds, both well-formed rows with real dates that nothing downstream can
# tell from an event:
#   * a CLOSURE: "Library closed for Thanksgiving", "NATURE CENTER CLOSED",
#     "Closed: Veterans Day". 293 of 87,572 rows in a 2026-09-27 sample of 837
#     feeds, almost all from libraries. The civic filter (CIVIC_TITLE_RX)
#     refuses the same notices but reads only town-hall feeds.
#   * a CANCELLATION written into the title: "CANCELLED - Tech Tips Tuesday",
#     "POSTPONED: Sunday Concert", "Chess Club CANCELLED". 37 in the same
#     sample, every one of them a cancellation when read. RFC 5545's STATUS:CANCELLED is the other way to say it, and the
#     ics adapter already skips that.
# The closure half names the place that is shut, or opens with the word:
# "Table 12 - The Dimming - CLOSED" and "Adventures of the Silly Scoundrels
# (Closed)" are FULL game sessions, "Currently Closed to New Players" is a
# group, and "Closing Reception" and "Closed Captioned Screening" are events.
# The cancelled half needs a separator, or capitals at the end, so a comedy
# called "Cancelled Plans" or "Everything Is Cancelled" stays.
# "Locations" is a library system's word for its branches: Kenton County's
# "All Library Locations Closed" and Hoboken's (NJ, Communico) "All HPL
# Locations are Closed for Thanksgiving Day" slip past the old list. Adding it newly matches 8 of
# 251,458 distinct titles across 7,298 stores and feed captures read on
# 2026-10-25, every one of them a whole-system closure.
_CLOSURE_TITLE_RX = re.compile(
    r"\b(?:library|libraries|branch(?:es)?|locations?|facility|facilities|building|pool|town\s+hall|"
    r"city\s+hall|offices?|museum|(?:community\s+|nature\s+|recreation\s+|senior\s+)?"
    r"(?:centre|center)|garden|park)\s+(?:is\s+|are\s+|will\s+be\s+)?closed\b|"
    r"^\W*closed\s*(?:$|[:\-–—|!(]|for\b|on\b|today\b)",
    re.I)
# The same word in the languages the catalog carries: 14 more titles in that
# sample ("Entfällt: Zumba mit Lorena" and five more "Entfällt:", "FÄLLT AUS:",
# "***ABGESAGT***", "Club ados - ANNULE", "(CANCELADO) Habitar la voz", and
# "**CANCELED** Chair Yoga"), all of them cancellations when read, plus
# 【開催中止】 on a Tokushima museum's tour that its feed still publishes as
# CONFIRMED.
# The separator after a leading word may also be '/' or a symbol or emoji
# block (arrows, dingbats, U+1F000-U+1FAFF): live 2026-10-23, 2 of 5,880 titles,
# "🔴 Annulé 🔴 ☀️ PROMENADE..." and "ANNULÉ // La Louuve". Not punctuation in
# general: "Cancelled, the Musical" and "Cancelled? A comedy night" are events.
# "No Meeting" is how a town board calls one meeting off: Asbury Park edited
# its Wesley Lake Commission page (calendar.aspx?EID=3496) to "Wesley Lake
# Commission (No Meeting)", all day, and the stale 7 PM row stayed on the map
# beside it (dedupe report, 2026-11-09). Like every off-word it counts only as
# a leading word with its separator or a trailing/bracketed one, so "No Meeting
# Required: Open Studio" is an event.
_OFF_WORDS = (r"cancel+ed|postponed|abgesagt|entf[äa]llt|f[äa]llt\s+aus|verschoben|"
              r"annul[ée]e?s?|cancelad[oa]s?|suspendid[oa]s?|aplazad[oa]s?|geannuleerd|"
              r"afgelast|annullat[oa]|no\s+meeting")
_CANCELLED_TITLE_RX = re.compile(
    rf"^\W*(?:{_OFF_WORDS})\s*(?:$|[:\-–—|!)\]*/]|"
    r"[\u2190-\u21ff\u2300-\u23ff\u2460-\u27bf\u2900-\u2bff\U0001F000-\U0001FAFF])|"
    rf"[\-–—:(\[|*]\s*(?:{_OFF_WORDS})\W*$|"
    r"【\s*(?:開催)?中止\s*】|^\s*中止\s*[:：]",
    re.I)
_CANCELLED_CAPS_RX = re.compile(r"\s(?:CANCELL?ED|POSTPONED)\W*$")   # case-sensitive on purpose


def notice_reason(name: Optional[str]) -> Optional[str]:
    """Why a row with this title is a notice rather than an event, or None."""
    title = (name or "").strip()
    if _CLOSURE_TITLE_RX.search(title):
        return "closure notice"
    if _CANCELLED_TITLE_RX.search(title) or _CANCELLED_CAPS_RX.search(title):
        return "cancelled in the title"
    return None


def strip_notice(name: Optional[str]) -> Optional[str]:
    """The event's own title inside a "cancelled in the title" notice, or None.

    "CANCELLED - Family Storytime" -> "Family Storytime", "Chess Club CANCELLED"
    -> "Chess Club", "***ABGESAGT***  Pflanzen-Flohmarkt   ***ABGESAGT***" ->
    "Pflanzen-Flohmarkt". None for a closure notice (a shut building names no
    event) and for a title that is nothing but the word. Edge punctuation is
    dropped freely: make_fingerprint's normalize_text ignores it anyway."""
    if notice_reason(name) != "cancelled in the title":
        return None
    text = (name or "").strip()
    for _ in range(4):                       # a word at both ends takes two passes
        cut = _CANCELLED_CAPS_RX.sub("", _CANCELLED_TITLE_RX.sub(" ", text)).strip()
        if cut == text:
            break
        text = cut
    text = re.sub(r"^[\W_]+|[\W_]+$", "", text).strip()
    return text if normalize_text(text) else None


_AGENDA_MAX = 60
_AGENDA_LENGTHS = {"id": 40, "title": 120, "place": 80, "emoji": 24, "url": 300}


def _validate_agenda_tz(value: str) -> str:
    tz = str(value).strip()
    if not tz or ZoneInfo is None:
        raise ValueError("agenda_tz must be a valid IANA timezone")
    try:
        ZoneInfo(tz)
    except Exception as exc:
        raise ValueError(f"invalid agenda_tz: {tz!r}") from exc
    return tz


def _agenda_stamp(value: Any, field: str, tz_name: Optional[str]) -> datetime:
    if not isinstance(value, str) or not value.strip() or "T" not in value.strip():
        raise ValueError(f"agenda {field} must be an ISO timestamp")
    raw = value.strip()
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"invalid agenda {field}: {value!r}") from exc
    if dt.tzinfo is None:
        if not tz_name:
            raise ValueError(f"agenda {field} is naive and agenda_tz is missing")
        zone = ZoneInfo(tz_name)
        a, b = dt.replace(tzinfo=zone, fold=0), dt.replace(tzinfo=zone, fold=1)
        if (a.utcoffset() != b.utcoffset() or
                a.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) != dt):
            raise ValueError(f"agenda {field} is ambiguous or nonexistent in {tz_name}")
        dt = a
    return dt.astimezone(timezone.utc)


def _parent_stamp(value: Optional[str], tz_name: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return _agenda_stamp(str(value), "parent timestamp", tz_name)
    except ValueError:
        # Parent timestamps are legacy adapter data. If they cannot be parsed,
        # leave bounds unenforced rather than rejecting an otherwise valid event.
        return None


def normalize_agenda(items: Any, agenda_tz: Optional[str], start_utc: Optional[str],
                     end_utc: Optional[str], start_local: Optional[str],
                     end_local: Optional[str]) -> List[Dict[str, Any]]:
    """Validate and canonicalize the bounded agenda contract for one source."""
    if not isinstance(items, list) or len(items) > _AGENDA_MAX:
        raise ValueError(f"agenda must be a list of at most {_AGENDA_MAX} items")
    tz_name = _validate_agenda_tz(agenda_tz) if agenda_tz is not None else None
    lo = _parent_stamp(start_utc or start_local, tz_name)
    hi = _parent_stamp(end_utc or end_local, tz_name)
    out, seen = [], set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("each agenda item must be an object")
        if not str(item.get("title") or "").strip():
            raise ValueError("agenda title is required")
        if "at" not in item:
            raise ValueError("agenda at is required")
        # Keep the canonical JSON shape identical to jsonb rows returned by
        # PostgREST: nullable contract fields are present as null.
        row = {key: None for key in ("id", "title", "place", "emoji", "url", "until")}
        for key in ("id", "title", "place", "emoji", "url"):
            if key in item and item[key] is not None:
                val = str(item[key]).strip()
                if not val:
                    continue
                if len(val) > _AGENDA_LENGTHS[key]:
                    raise ValueError(f"agenda {key} exceeds {_AGENDA_LENGTHS[key]} characters")
                if key == "url":
                    parsed = urllib.parse.urlparse(val)
                    if (parsed.scheme not in ("http", "https") or not parsed.netloc
                            or any(ch.isspace() for ch in val)):
                        raise ValueError("agenda url must be an absolute http(s) URL")
                row[key] = val
        at = _agenda_stamp(item.get("at"), "at", tz_name)
        until = _agenda_stamp(item.get("until"), "until", tz_name) if item.get("until") else None
        if until is not None and until <= at:
            if until == at:
                until = None
                row["until"] = None
            else:
                raise ValueError("agenda until must be at or after at")
        if lo is not None and at < lo or hi is not None and at > hi:
            raise ValueError("agenda at is outside parent event bounds")
        if until is not None and (lo is not None and until < lo or hi is not None and until > hi):
            raise ValueError("agenda until is outside parent event bounds")
        if not row.get("id"):
            # Time corrections are common in festival feeds. The fallback ID
            # must remain stable when only at/until changes.
            basis = json.dumps({"title": row.get("title", ""), "place": row.get("place", ""),
                                "emoji": row.get("emoji", "")},
                               sort_keys=True, ensure_ascii=False)
            row["id"] = hashlib.sha1(basis.encode("utf-8")).hexdigest()[:40]
        if row["id"] in seen:
            raise ValueError(f"duplicate agenda id: {row['id']!r}")
        seen.add(row["id"])
        row["at"] = at.strftime("%Y-%m-%dT%H:%M:%SZ")
        if until is not None:
            row["until"] = until.strftime("%Y-%m-%dT%H:%M:%SZ")
        out.append(row)
    return sorted(out, key=lambda x: (x["at"], x["id"]))


# --------------------------------------------------------------------------- #
# Normalized event model + deduplicating store
# --------------------------------------------------------------------------- #
def clean_postal_code(value):
    """Drop the observed Meetup placeholder, without guessing a country's format.

    GSC examples carried ``meetup1`` / ``meetup3`` into both PostalAddress and
    the visible address line. Real international postcodes remain unchanged.
    """
    if isinstance(value, str) and re.fullmatch(r"meetup[0-9]+", value.strip(), re.I):
        return None
    return value


@dataclass
class NormalizedEvent:
    source: str
    source_id: str
    name: str
    fingerprint: str = ""
    description: Optional[str] = None
    start_local: Optional[str] = None
    start_utc: Optional[str] = None
    end_local: Optional[str] = None
    end_utc: Optional[str] = None
    timezone: Optional[str] = None
    venue_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    category: Optional[str] = None
    # Up to MAX_EXTRA_CATEGORIES additional keys, on top of `category`. Sources
    # that genuinely carry several labels — Localist lists every event_type, an
    # Eventbrite "Sports & Fitness" listing is both — put the rest here so one
    # row can surface on more than one lens instead of being forced to pick.
    # The sync (mapsee_supabase_sync.derive_categories) folds these in alongside
    # its own keyword rules and writes them to events.categories (migration 0108).
    categories: List[str] = field(default_factory=list)
    promoter: Optional[str] = None
    lineup: List[str] = field(default_factory=list)
    poster_image_url: Optional[str] = None
    ticket_url: Optional[str] = None
    # Exact public ticket / participant facts. None means this source did not
    # read them; {} intentionally clears a previous successful read. Projected
    # by Mapsee 0229 for Event JSON-LD; never inferred from approximate prices.
    source_details: Optional[Dict[str, Any]] = None
    # Transient: a native admission reader inspected this publisher record.
    # Enables removal of obsolete facts from the SAME reader without making
    # blank-price events force daily detail syncs or erasing other sources' facts.
    admission_checked: bool = False
    spotify_url: Optional[str] = None      # artist's Spotify page (exact, when a source provides it)
    youtube_url: Optional[str] = None      # artist's YouTube (exact, when a source provides it)
    # The source's own fine classification, as it names it ("MLS", "Alternative
    # Rock") - what the sync's broadcast rules key on. Ticketmaster's sub-genre;
    # other adapters leave it None and nothing downstream assumes it.
    genre: Optional[str] = None
    # A WEEKLY PATTERN, for sources that describe a standing arrangement rather
    # than an occasion: {"0": ["11:00","22:00"], …}, 0=Monday…6=Sunday.
    #
    # A business is open every Tuesday; it is not holding 52 Tuesday events. The
    # OSM adapter used to write one row per open day and measured 6.1 rows per
    # venue for saying so. The sync writes this to events.recurring_hours and
    # ../mapsee 0156's roller moves that single row's window forward, which also
    # gives the venue a STABLE event_id for a claim, a share link or an order to
    # point at. Empty for every adapter that ingests actual events.
    recurring_days: Optional[Dict[str, Any]] = None
    # THESE COORDINATES ARE THE TRUTH — do not geocode over them.
    #
    # The sync re-geocodes every row with a street address and OVERWRITES the
    # source coordinates, which is right for the adapters it was written for
    # (Ticketmaster is often ~0.5mi out). It is wrong for a source that hands
    # over a surveyed point. OpenStreetMap places ARE the point: the coordinate
    # is the primary fact and the address text is the derived one, which is the
    # opposite of a ticketing feed.
    #
    # Live consequence before this existed: a Renton restaurant carried its exact
    # OSM position, the ingest labelled it "Seattle" (the hub's name), and the
    # geocoder resolved "439 Rainier Avenue South, Seattle, WA" to SEATTLE's
    # Rainier Ave S — moving the pin eleven miles onto a street of the same name.
    # A Sequim diner landed sixty miles from itself the same way.
    coords_exact: bool = False
    # DRAW IT, DO NOT LIST IT, DO NOT INDEX IT, DO NOT OPEN IT.
    #
    # A row that is true and worth SEEING on a map, and that has nothing worth
    # READING. A drinking fountain is a drinking fountain: its pin already says
    # everything the row knows, so a sheet would cost a tap, take the bottom of
    # the screen, push a history entry and answer a question nobody asked.
    #
    # Set by mapsee_ingest_osm_amenities when an element carries no fact a
    # person could act on. ../mapsee 0194 stores it and is the half that makes
    # it mean anything: the client draws these as quiet, non-interactive dots
    # and keeps them out of the Nearby list, and the Worker keeps them out of
    # the sitemaps and the /c/ landing pages.
    #
    # It is NOT "hide this". A hidden row is invisible; this one is the map
    # telling you there is a playground on that corner, which is most of what
    # anybody wanted to know.
    pin_only: bool = False
    # THE GLYPH THIS ROW IS DRAWN WITH, when the row's own kind is more specific
    # than its category. Left None by every other adapter, which is right for
    # them: the product falls back to the CATEGORY's emoji (eventGlyph in
    # ../mapsee/site/js/app.js is `ev.icon || catEmoji(ev.category)`), and one
    # music event looks like another on purpose.
    #
    # It stops being right the moment one category holds several KINDS of thing.
    # mapsee_ingest_osm_amenities puts drinking fountains, public toilets and
    # bike repair stands all under `outdoors`, so all three drew the same 🚰 and
    # the map could not tell you which corner had a lavatory on it. The Kind
    # already carried the right glyph and nothing had ever read it.
    icon: Optional[str] = None
    # A source-owned programme embedded in this event.  None means the source
    # did not publish an agenda; [] is an intentional refresh that clears it.
    agenda: Optional[List[Dict[str, Any]]] = None
    agenda_tz: Optional[str] = None
    # FINGERPRINTS THIS EVENT HAD BEFORE A READER WAS FIXED, so the sync can move
    # the row it already wrote instead of writing a second one. The fingerprint
    # IS the row's identity (external_id), and it is hashed from the title and
    # the venue text, so correcting how a source is READ changes it: when the
    # ics adapter stopped reading charset-less feeds as ISO-8859-1, every
    # OpenAgenda row's title changed, and an upsert on the new key would have
    # left the garbled row beside the clean one, because an upsert cannot
    # delete. mapsee_supabase_sync.rekey_legacy consumes these. Empty for every
    # event whose reading did not change, and then left out of the store.
    legacy_fingerprints: List[str] = field(default_factory=list)
    # Transient publisher host for adapters whose source IDs are only locally
    # unique (notably Tribe). Removed as a standalone field; source refs carry
    # publisher provenance and local pricing ownership remembers the host.
    admission_publisher: Optional[str] = None

    def __post_init__(self) -> None:
        self.postal_code = clean_postal_code(self.postal_code)
        if self.agenda is not None:
            self.agenda = normalize_agenda(self.agenda, self.agenda_tz, self.start_utc,
                                           self.end_utc, self.start_local, self.end_local)
        elif self.agenda_tz is not None:
            self.agenda_tz = _validate_agenda_tz(self.agenda_tz)

    def source_ref(self) -> Dict[str, Optional[str]]:
        ref = {"source": self.source, "source_id": self.source_id, "url": self.ticket_url}
        if self.source == "tribe" and self.admission_publisher:
            ref["publisher"] = self.admission_publisher
        return ref

    def as_record(self, now: str) -> Dict[str, Any]:
        rec = dataclasses.asdict(self)
        rec.pop("admission_checked", None)
        rec.pop("admission_publisher", None)
        if self.admission_checked and self.source_details is not None:
            owner = {"source": self.source, "source_id": self.source_id}
            if self.source == "tribe" and self.admission_publisher:
                owner["publisher"] = self.admission_publisher
            rec["_admission_source"] = owner
        for k in ("source", "source_id", "ticket_url"):
            rec.pop(k, None)
        rec["sources"] = [self.source_ref()]
        rec["first_seen"] = now
        rec["last_seen"] = now
        # Key absence is meaningful to sync: an adapter that does not know
        # about agendas must not erase one supplied by another source.
        if self.agenda is None:
            rec.pop("agenda", None)
        if self.agenda_tz is None:
            rec.pop("agenda_tz", None)
        if self.source_details is None:
            rec.pop("source_details", None)
        if not self.legacy_fingerprints:
            rec.pop("legacy_fingerprints", None)
        return rec


_FILLABLE = (
    "description", "start_local", "start_utc", "end_local", "end_utc", "timezone", "venue_name",
    "latitude", "longitude", "address", "city", "region", "country",
    "postal_code", "category", "promoter", "poster_image_url",
    "spotify_url", "youtube_url", "genre",
)


def _normalized_publisher(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        parsed = urllib.parse.urlsplit(text if "://" in text else "https://" + text)
        host = parsed.hostname
    except ValueError:
        return None
    return host.lower().rstrip(".") if host else None


def _tribe_ref_publisher(ref: Dict[str, Any], rec: Optional[Dict[str, Any]] = None) -> Optional[str]:
    """Publisher provenance for a Tribe ref, preferring explicit local metadata."""
    publisher = _normalized_publisher(ref.get("publisher"))
    if publisher:
        return publisher
    owner = rec.get("_admission_source") if isinstance(rec, dict) else None
    if (isinstance(owner, dict) and owner.get("source") == "tribe"
            and str(owner.get("source_id")) == str(ref.get("source_id"))):
        publisher = _normalized_publisher(owner.get("publisher"))
        if publisher:
            return publisher
    # Before explicit provenance existed, only recognizable event-page routes
    # can recover the publisher host. A checkout URL alone is deliberately
    # left unbound; its host may belong to a ticket vendor.
    try:
        parsed = urllib.parse.urlsplit(str(ref.get("url") or ""))
    except ValueError:
        return None
    if (parsed.scheme.lower() in {"http", "https"}
            and re.search(r"(?:^|/)(?:event|events)(?:/|$)", parsed.path, re.I)):
        return (parsed.hostname or "").lower().rstrip(".") or None
    return None


def _source_lookup_key(source: Any, source_id: Any,
                       publisher: Optional[str] = None) -> Tuple[Any, ...]:
    if source == "tribe":
        return ("tribe", _normalized_publisher(publisher),
                str(source_id) if source_id is not None else None)
    return (source, source_id)
# events.categories accepts 2 extras beyond the primary (migration 0108).
MAX_EXTRA_CATEGORIES = 2
# The category vocabulary, which MUST stay in step with site/js/app.js CATEGORIES
# and mapsee_supabase_sync.MAPSEE_CATEGORY_KEYS. Adapters normalise through
# norm_categories() so a typo or a source's own vocabulary can never reach the
# database as a category nobody filters on.
VALID_CATEGORIES = frozenset({
    "running", "fitness", "sports", "music", "food", "community", "party",
    "market", "outdoors", "arts", "theater", "kids", "learning", "volunteer", "other",
})


def norm_categories(primary: Optional[str], *extras: Any) -> List[str]:
    """Clean a source's EXTRA category keys: valid ones only, de-duplicated, the
    primary dropped (it is already `category`), capped at MAX_EXTRA_CATEGORIES.
    Accepts loose input — strings, Nones, or iterables of them."""
    flat: List[str] = []
    for e in extras:
        if e is None:
            continue
        if isinstance(e, str):
            flat.append(e)
        else:
            flat.extend(str(x) for x in e if x)
    out: List[str] = []
    for c in flat:
        k = c.strip().lower()
        if k and k != (primary or "").strip().lower() and k in VALID_CATEGORIES and k not in out:
            out.append(k)
    return out[:MAX_EXTRA_CATEGORIES]


# --------------------------------------------------------------------------- #
# A CANCELLATION IS A FACT ABOUT A ROW WE ALREADY WROTE.
#
# An upsert cannot delete, so every adapter that read a cancellation could only
# REFUSE the record, and the row it wrote last week stayed on the map. The store
# now keeps that word as a TOMBSTONE, keyed by the fingerprint the live record
# had (= events.external_id), and mapsee_supabase_sync sets cancelled_at and
# hidden_at on that row. cancelled_at is what makes it reversible: only an import
# cancellation carries it on an unclaimed row (a take-down, a prune and the
# retire scripts set hidden_at alone), so the day the event is listed live again
# the sync lifts exactly what this put down and nothing else.
#
# Open-registration platforms are not trusted to cancel. The fingerprint is
# cross-source (title | day | venue), so on Mobilizon or Gancio anybody could
# publish a self-cancelled copy of a real event's title at its venue and take the
# real one off the map. mapsee_spam.OPEN_REGISTRATION_SOURCES names them.
#
# Meetup and Eventbrite are publish-anyone too, but their organisers DO cancel
# their own listings, so they cancel only what THEY wrote (OWN_ONLY_CANCEL_SOURCES):
# never a live listing from another family in this store, and in the database
# only the row whose "Tickets / info:" link is that listing's own URL (the
# mapsee_supabase_sync PATCH carries it as a filter). A group's called-off outing
# to a public concert, or an organiser who moved ticketing off Eventbrite, must
# not hide the venue's own row: Tribe-published Seattle shows already carry
# Eventbrite ticket links (docs/agents/sync-eventstore-and-paging.md).
#
# A CANCEL-AND-RELIST IS NOT A CANCELLATION. Chicago Public Library (BiblioCommons,
# 2026-10-05): 25 isCancelled rows, 6 of them one series cancelled and listed again
# under NEW ids at the same title, branch, day and clock - the fingerprint the
# live copy has. "Tombstone beats live" hid all 6 live sessions. So a status
# cancellation never beats a live listing of the SAME source under a DIFFERENT
# source_id (in either order); it still beats the same listing (an RRULE override
# shares its UID) and another source's. A NOTICE - a title that says the event
# is off ("CANCELLED - Storytime" under the notice's own id: the notice path in
# upsert, and cancel(..., notice=True) from the adapters that read a called-off
# title: Revize, Glen Echo, Drupal FullCalendar, PerfectMind, Barcelona) - is
# about another listing by construction, so it keeps winning: Revize's weekly
# row plus a one-day "CANCELLED - Toddler Drop-In" row is how a town calls off
# one occurrence (test_ingest_revize.py).
# --------------------------------------------------------------------------- #

OWN_ONLY_CANCEL_SOURCES = frozenset({"meetup", "eventbrite", "luma"})
LOCALIST_FINGERPRINT_PREFIX = "localist-v1:"

_STAMP_FMT = "%Y-%m-%dT%H:%M:%SZ"


def _window_edge(value: Any, side: str) -> str:
    """One edge of a complete read's window, as a UTC instant, rounded INWARD.

    An aware datetime (or an ISO string with Z/offset) is exact. A bare date or a
    naive local time is placed where it is LATEST (for `from`) or EARLIEST (for
    `to`) on earth: local offsets run from UTC-12 to UTC+14, so `from` 2026-10-05
    becomes 12:00Z that day and `to` 2026-10-05 (meaning through that day)
    becomes 10:00Z. Rounding inward can only shrink what absence may cancel."""
    if isinstance(value, datetime):
        dt = value
    else:
        if isinstance(value, date):
            dt, bare = datetime(value.year, value.month, value.day), True
        else:
            text = str(value or "").strip()
            bare = len(text) == 10
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if bare and side == "to":
            dt += timedelta(days=1)                            # through the end of that day
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc) + (timedelta(hours=12) if side == "from" else timedelta(hours=-14))
    return dt.astimezone(timezone.utc).strftime(_STAMP_FMT)


def _open_registration(source: Optional[str]) -> bool:
    from mapsee_spam import OPEN_REGISTRATION_SOURCES, source_family
    family = source_family(source)
    return not family or family in OPEN_REGISTRATION_SOURCES


def _family(source: Optional[str]) -> str:
    from mapsee_spam import source_family
    return source_family(source)


def _own_only(source: Optional[str]) -> bool:
    return _family(source) in OWN_ONLY_CANCEL_SOURCES


def _relist(tomb_source: Any, tomb_id: Any, source: Any, source_id: Any) -> bool:
    """Two listings of ONE source under different ids: a cancel-and-relist."""
    a, b = str(tomb_id or "").strip(), str(source_id or "").strip()
    return bool(a and b and tomb_source == source and a != b)


def _fp_basis(name: Optional[str], day: str, place: str) -> str:
    return hashlib.sha1(f"{normalize_text(name)}|{day}|{place}".encode("utf-8")).hexdigest()


def notice_fingerprint(ev: "NormalizedEvent", title: str) -> Optional[str]:
    """The fingerprint the event inside a notice had, or None when unprovable.

    The store cannot know each adapter's recipe, so it PROVES one: it finds the
    (title, day, place) that reproduces the notice's own fingerprint exactly and
    swaps in the stripped title. The day is start_local's or start_utc's, the
    place venue/city/address, and the title may carry the session's HH:MM (Toronto
    and PerfectMind add it). An adapter whose recipe is not among those gets None
    and is counted, never guessed at; it can call EventStore.cancel itself."""
    if not ev.fingerprint:
        return None
    days = {d for d in ((ev.start_local or "")[:10], (ev.start_utc or "")[:10]) if len(d) == 10}
    places = [normalize_text(ev.venue_name) or normalize_text(ev.city), normalize_text(ev.city),
              normalize_text(ev.address), ""]
    hm = (ev.start_local or "")[11:16]
    for suffix in [""] + ([f" {hm}"] if len(hm) == 5 else []):
        for day in sorted(days):
            for place in dict.fromkeys(places):
                if _fp_basis(f"{ev.name}{suffix}", day, place) == ev.fingerprint:
                    return _fp_basis(f"{title}{suffix}", day, place)
    return None


class EventStore:
    """JSON-file store that dedupes on fingerprint, then source identity.

    Most adapters use `(source, source_id)`; Tribe adds its publisher host
    because WordPress IDs are installation-local.

    It also REFUSES rows — see the note on `rejected` in __init__ and
    mapsee_spam.py. This is the only place in the pipeline every one of the 44
    adapters passes through, which is why the refusal lives here rather than in
    the adapter that happened to notice the problem first.
    """

    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.records: Dict[str, Dict[str, Any]] = {}
        self.source_to_fp: Dict[Tuple[Any, ...], str] = {}
        # "rekeyed" counts the branch in upsert() where one (source, source_id)
        # turns up carrying a DIFFERENT fingerprint than last time. The store
        # handles that fine. The DATABASE does not: mapsee_supabase_sync upserts
        # on (external_source, external_id), so a moved fingerprint writes a NEW
        # row and orphans the old one permanently, because nothing revisits it.
        #
        # That is exactly how Localist accumulated thousands of duplicates
        # unnoticed — it keyed identity on whichever occurrence the rolling
        # `days=90` window happened to surface. It stayed silent for weeks
        # because re-keying is a normal, legitimate operation in here. Counting
        # it is what makes the NEXT adapter with unstable identity announce
        # itself in the log, instead of being found by a table scan months later.
        # "rejected" counts rows that are advertisements rather than events, and
        # it is deliberately a COUNTER PER SOURCE rather than a silent drop.
        #
        # A gate nobody can see is the same shape of bug as the rekeying above:
        # it works perfectly, and the day it starts refusing something real, the
        # only symptom is a source quietly getting thinner. So every refusal
        # prints its reason at save() and the per-source tally is what tells the
        # difference between "one spam account got in" (a handful) and "this
        # instance is a spam host" (most of the feed) — which is the editorial
        # call `_not_included` in the sources files exists to record.
        # "unbounded" counts rows whose END was dropped for being years out. Not
        # a refusal and not a judgement — see implausible_end — but counted, and
        # counted SEPARATELY, because a source that produces a lot of them is
        # publishing something that is not events, and that is a different
        # conversation from a source that is being spammed.
        # "notices" counts rows whose TITLE says they are not an event: a closure
        # or a cancellation (see notice_reason). Its own counter, not "rejected",
        # because mapsee_spam_audit reads that one as a source's advertising rate.
        # "cancelled" counts tombstones (see cancel()); "cancel_over_live" the
        # live records a tombstone for the same fingerprint beat in this file;
        # "cancel_untrusted" the cancellations an open-registration source sent;
        # "notice_unproven" the notice titles whose event fingerprint could not
        # be proved (notice_fingerprint), so nothing was cancelled for them.
        # "cancel_beside_relist" the cancellations a live listing of the same
        # source under another id outvoted (a cancel-and-relist); "cancel_unowned"
        # an own-only source's cancellations that met another source's live
        # listing, or carried no URL to find its own row by.
        self.stats = {"added": 0, "merged": 0, "updated": 0, "rekeyed": 0,
                      "rejected": 0, "unbounded": 0, "notices": 0,
                      "cancelled": 0, "cancel_over_live": 0, "cancel_untrusted": 0,
                      "notice_unproven": 0, "cancel_beside_relist": 0, "cancel_unowned": 0}
        # fingerprint -> {source, source_id, reason, name, start, at[, legacy]}.
        # Saved as the store's top-level "tombstones" list; every older reader
        # reads "events" only, and a tombstoned fingerprint is never in it.
        self.tombstones: Dict[str, Dict[str, Any]] = {}
        self.cancelled_by_source: Dict[str, int] = {}
        # unit -> {source, id_prefix, from, to, at}: the reads that finished whole
        # this run (mark_complete). Saved as top-level "complete_reads".
        self.complete_reads: Dict[str, Dict[str, Any]] = {}
        # Fingerprints a source LISTED this run that its adapter could not write
        # (no point for the place, a geocoder miss): mark_seen. Saved as
        # top-level "seen"; absence never cancels one.
        self.seen: set = set()
        self.notices_by_source: Dict[str, int] = {}
        self.notice_samples: List[str] = []
        self.rekeyed_by_source: Dict[str, int] = {}
        self.rejected_by_source: Dict[str, int] = {}
        self.reject_reasons: Dict[str, int] = {}
        self.reject_samples: List[str] = []
        self.unbounded_by_source: Dict[str, int] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            log.info("No existing store at %s — starting fresh.", self.path)
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            log.warning("Could not read store (%s); starting fresh.", exc)
            return
        for rec in data.get("events", []):
            fp = rec.get("fingerprint")
            if not fp:
                continue
            self.records[fp] = rec
            for ref in rec.get("sources", []):
                if not isinstance(ref, dict):
                    continue
                source, source_id = ref.get("source"), ref.get("source_id")
                if source is None or source_id is None or not str(source_id).strip():
                    continue
                publisher = (_tribe_ref_publisher(ref, rec) if source == "tribe" else None)
                # An unbound legacy Tribe ID is unsafe as a lookup key; it can
                # still merge by fingerprint when a matching occurrence arrives.
                if source == "tribe" and publisher is None:
                    continue
                self.source_to_fp[_source_lookup_key(source, source_id, publisher)] = fp
        for tomb in data.get("tombstones") or []:
            if isinstance(tomb, dict) and tomb.get("fingerprint"):
                self.tombstones[tomb["fingerprint"]] = {k: v for k, v in tomb.items() if k != "fingerprint"}
        reads = data.get("complete_reads")
        if isinstance(reads, dict):
            self.complete_reads = {k: v for k, v in reads.items() if isinstance(v, dict)}
        self.seen = {fp for fp in data.get("seen") or [] if isinstance(fp, str) and fp}
        log.info("Loaded %d existing events from %s", len(self.records), self.path)

    def save(self) -> None:
        meta = {"version": 1, "updated": iso_now(), "count": len(self.records)}
        extra = {}
        # Preserve the original store shape when no adapter used these fields.
        if self.tombstones:
            extra["tombstones"] = [dict(fingerprint=fp, **t) for fp, t in self.tombstones.items()]
        if self.complete_reads:
            extra["complete_reads"] = self.complete_reads
        if self.seen:
            extra["seen"] = sorted(self.seen)
        # Sync can read the last complete batch even if this write runs out of
        # disk or is interrupted. Stage on the same filesystem for atomic replace.
        target = self.path.resolve()
        encoder = json.JSONEncoder(ensure_ascii=False, separators=(",", ":"))
        with tempfile.TemporaryDirectory(prefix=".event-store-", dir=target.parent) as scratch:
            staged = Path(scratch) / target.name
            with staged.open("w", encoding="utf-8") as stream:
                stream.write('{"_meta":' + encoder.encode(meta) + ',"events":[')
                # Encode a record at a time to use the accelerated JSON encoder
                # with memory bounded by a record instead of the whole snapshot.
                for index, record in enumerate(self.records.values()):
                    if index:
                        stream.write(",")
                    stream.write(encoder.encode(record))
                stream.write("]")
                for field, value in extra.items():
                    stream.write(f',"{field}":')
                    stream.writelines(encoder.iterencode(value))
                stream.write("}")
            if target.exists():
                shutil.copymode(target, staged)
            os.replace(staged, target)
        log.info("Saved %d events to %s", len(self.records), self.path)
        if self.stats["rejected"]:
            log.info("Refused %d row(s) as advertisements: %s", self.stats["rejected"],
                     ", ".join(f"{k} x{v}" for k, v in sorted(
                         self.reject_reasons.items(), key=lambda kv: -kv[1])))
            for line in self.reject_samples:
                log.info("  %s", line)
            for src, n in sorted(self.rejected_by_source.items(), key=lambda kv: -kv[1]):
                log.info("  %s: %d refused", src, n)
        if self.stats["notices"]:
            log.info("Refused %d row(s) whose title is a closure or a cancellation: %s",
                     self.stats["notices"], ", ".join(f"{k} x{v}" for k, v in sorted(
                         self.notices_by_source.items(), key=lambda kv: -kv[1])))
            for line in self.notice_samples:
                log.info("  %s", line)
        if (self.stats["cancelled"] or self.stats["cancel_untrusted"] or self.stats["notice_unproven"]
                or self.stats["cancel_beside_relist"] or self.stats["cancel_unowned"]):
            log.info("Cancelled %d event(s) the publisher called off (%d beat a live listing of the "
                     "same event; %d from open-registration sources not trusted; %d notice title(s) "
                     "whose event could not be identified; %d outvoted by the same source's relisting; "
                     "%d own-only cancellation(s) that were not that platform's row): %s",
                     self.stats["cancelled"], self.stats["cancel_over_live"], self.stats["cancel_untrusted"],
                     self.stats["notice_unproven"], self.stats["cancel_beside_relist"],
                     self.stats["cancel_unowned"], ", ".join(f"{k} x{v}" for k, v in sorted(
                         self.cancelled_by_source.items(), key=lambda kv: -kv[1])))
        if self.stats["unbounded"]:
            log.info("Dropped an implausible end date on %d row(s): %s", self.stats["unbounded"],
                     ", ".join(f"{k} x{v}" for k, v in sorted(
                         self.unbounded_by_source.items(), key=lambda kv: -kv[1])))

    def _fill_missing(self, rec: Dict[str, Any], ev: NormalizedEvent) -> None:
        if ev.admission_checked:
            owner = {"source": ev.source, "source_id": ev.source_id}
            publisher = ev.admission_publisher if ev.source == "tribe" else None
            if publisher:
                owner["publisher"] = publisher
            same_owner = self._same_admission_owner(rec, owner, publisher)
            previous = rec.get("source_details")
            previous = previous if isinstance(previous, dict) else {}
            from mapsee_admission import admission_description, normalize_admission_facts
            old_offer = normalize_admission_facts(previous.get("offer"))
            # Two publishers disagreeing about a deduplicated event must never
            # become a free claim just because the zero-price reader ran last.
            other_paid = not same_owner and (
                previous.get("free") is False or (old_offer and old_offer.get("free") is False))
            conflict = (other_paid and isinstance(ev.source_details, dict)
                        and ev.source_details.get("free") is True)
            if conflict:
                rec["source_details"] = dict(previous, free=False)
                rec["description"] = admission_description(rec.get("description"), rec["source_details"])
            elif ev.source_details is not None or (
                    same_owner and ("source_details" in rec or rec.get("description") != ev.description)):
                # Two identical reads without a price are still unknown. An
                # empty dict would queue a detail clear on every later sync.
                # Native admission fields replace only pricing facts. A thinner
                # source must not discard another reader's performer details.
                details = dict(previous)
                for key in ("free", "offer", "restricted", "deal"):
                    details.pop(key, None)
                details.update(ev.source_details or {})
                rec["source_details"] = details
                rec["_admission_source"] = owner
                rec["description"] = ev.description
        elif ev.source_details is not None:
            rec["source_details"] = ev.source_details
            rec.pop("_admission_source", None)
            # A successful detail read also refreshes the visible facts. Keeping
            # yesterday's 'available' prose beside today's SoldOut JSON is wrong.
            rec["description"] = ev.description
        for f in _FILLABLE:
            if not rec.get(f):
                val = getattr(ev, f)
                if val:
                    rec[f] = val
        if ev.lineup and not rec.get("lineup"):
            rec["lineup"] = ev.lineup
        # Categories UNION rather than fill-only: when two feeds describe the
        # same event they usually label it differently — a venue calendar calls a
        # park session "music", the city calendar calls it "community" — and
        # breadth across lenses is the entire point of the field. Capped, and the
        # merged primary is excluded so it is never repeated as a secondary.
        if ev.categories:
            rec["categories"] = norm_categories(
                rec.get("category"), rec.get("categories"), ev.categories)
        # A union too: every identity this event ever had must still be movable.
        if ev.legacy_fingerprints:
            rec["legacy_fingerprints"] = sorted(
                set(rec.get("legacy_fingerprints") or []) | set(ev.legacy_fingerprints))

    @staticmethod
    def _same_admission_owner(rec: Dict[str, Any], owner: Dict[str, Any],
                              publisher: Optional[str]) -> bool:
        previous = rec.get("_admission_source")
        if previous == owner:
            return True
        # Before publisher hosts were recorded, a Tribe owner contained only
        # source + numeric ID. Trust that legacy identity only if its stored
        # source URL proves it belongs to the incoming publisher; otherwise a
        # colliding ID from another installation must not replace paid facts.
        if not publisher:
            return False
        if isinstance(previous, dict):
            if (previous.get("source") != "tribe"
                    or str(previous.get("source_id")) != str(owner.get("source_id"))
                    or previous.get("publisher")):
                return False
        elif previous is not None:
            return False
        refs = rec.get("sources")
        matches = []
        for ref in refs if isinstance(refs, list) else []:
            if (not isinstance(ref, dict) or ref.get("source") != "tribe"
                    or ref.get("source_id") != owner.get("source_id")):
                continue
            host = _normalized_publisher(ref.get("publisher"))
            if not host:
                try:
                    parsed = urllib.parse.urlsplit(str(ref.get("url") or ""))
                    host = ((parsed.hostname or "").lower().rstrip(".")
                            if parsed.scheme.lower() in {"http", "https"} else "")
                except ValueError:
                    host = ""
            matches.append(host)
        # Every persisted ref for this legacy numeric ID must verify the same
        # publisher. This also upgrades old owner-less free details when their
        # source ref proves the publisher. An incoming ref is added only after
        # this check, so a colliding host cannot teach old data to trust it.
        return bool(matches) and all(host == publisher for host in matches)

    def _add_source_ref(self, rec: Dict[str, Any], ev: NormalizedEvent) -> None:
        ref = ev.source_ref()
        ref_publisher = (_tribe_ref_publisher(ref, rec)
                         if ev.source == "tribe" else None)
        ref_key = _source_lookup_key(ref.get("source"), ref.get("source_id"), ref_publisher)
        for existing in rec.setdefault("sources", []):
            if not isinstance(existing, dict):
                continue
            existing_publisher = (_tribe_ref_publisher(existing, rec)
                                  if existing.get("source") == "tribe" else None)
            existing_key = _source_lookup_key(existing.get("source"),
                                              existing.get("source_id"), existing_publisher)
            if existing_key == ref_key:
                existing.update(ref)
                return
        rec["sources"].append(ref)

    def _refresh_agenda(self, rec: Dict[str, Any], ev: NormalizedEvent) -> None:
        # Presence, rather than truthiness, is the contract: [] removes an
        # agenda published by this source; None leaves another source's value.
        if ev.agenda is not None:
            rec["agenda"] = ev.agenda
            if ev.agenda_tz is not None:
                rec["agenda_tz"] = ev.agenda_tz
        elif ev.agenda_tz is not None:
            rec["agenda_tz"] = ev.agenda_tz

    def upsert(self, ev: NormalizedEvent) -> str:
        now = iso_now()
        publisher = (_tribe_ref_publisher(ev.source_ref())
                     if ev.source == "tribe" else None)
        key = _source_lookup_key(ev.source, ev.source_id, publisher)
        has_source_id = ev.source_id is not None and bool(str(ev.source_id).strip())
        indexed_key = has_source_id and (ev.source != "tribe" or publisher is not None)

        # BEFORE ANY OF THE DEDUPE, because a rejected row must not be able to
        # merge into a real one. The fingerprint is (name, date, venue, city) and
        # a spam listing pinned to a real venue on a real night shares three of
        # the four — so reaching branch 2 below would fold an advertisement's
        # description and ticket_url INTO somebody's actual event, which is worse
        # than letting it in as its own row.
        # With the adapter's own source name, which decides one rule: a phone
        # number in the title counts from Mobilizon and Gancio, where anybody can
        # publish, and not from Meetup or OpenAgenda, where real sessions carry
        # an organiser's number (mapsee_spam.OPEN_REGISTRATION_SOURCES).
        reason = spam_reason(ev.name, ev.description,
                             ev.start_utc or ev.start_local, ev.end_utc or ev.end_local,
                             source=ev.source)
        if reason:
            self.stats["rejected"] += 1
            self.rejected_by_source[ev.source] = self.rejected_by_source.get(ev.source, 0) + 1
            self.reject_reasons[reason] = self.reject_reasons.get(reason, 0) + 1
            if len(self.reject_samples) < 10:
                self.reject_samples.append(f"[{ev.source}] {reason}: {(ev.name or '')[:70]}")
            return "rejected"

        # Before the dedupe for the same reason: "CANCELLED - Storytime" shares a
        # date and a venue with the storytime it cancels.
        notice = notice_reason(ev.name)
        if notice:
            self.stats["notices"] += 1
            self.notices_by_source[ev.source] = self.notices_by_source.get(ev.source, 0) + 1
            if len(self.notice_samples) < 10:
                self.notice_samples.append(f"[{ev.source}] {notice}: {(ev.name or '')[:70]}")
            # "CANCELLED - Family Storytime" is the publisher saying the
            # storytime we may already have written is off: a tombstone for the
            # storytime's own fingerprint. A closure names no event, so never.
            title = strip_notice(ev.name)
            if title:
                fp = notice_fingerprint(ev, title)
                if fp is None:
                    self.stats["notice_unproven"] += 1
                else:
                    self.cancel(dataclasses.replace(ev, name=title, fingerprint=fp,
                                                    legacy_fingerprints=[]), notice, notice=True)
            return "notice"

        # THE PUBLISHER'S LATER WORD WINS. A cancellation and a live listing of
        # one fingerprint in one run (an RRULE expanding the instance an
        # override called off, or a second source still listing it) leave the
        # event cancelled; a store is one run's read, so "later" is this run.
        # Two exceptions, both a live listing the tombstone does not speak for
        # (see the block above OWN_ONLY_CANCEL_SOURCES): the SAME source listing
        # it again under another id (a cancel-and-relist), and any other family
        # listing what an own-only platform's organiser called off.
        tomb = self.tombstones.get(ev.fingerprint) if ev.fingerprint else None
        if tomb is not None:
            if not tomb.get("notice") and _relist(tomb.get("source"), tomb.get("source_id"),
                                                  ev.source, ev.source_id):
                self._drop_tombstone(ev.fingerprint, "cancel_beside_relist")
            elif _own_only(tomb.get("source")) and _family(ev.source) != _family(tomb.get("source")):
                self._drop_tombstone(ev.fingerprint, "cancel_unowned")
            else:
                self.stats["cancel_over_live"] += 1
                return "cancelled"

        # AN END NOBODY COULD HAVE MEANT IS NOT AN END. Dropped rather than
        # clamped: a clamped date is a new claim we invented, and this is the
        # opposite — we are saying the source did not tell us when this finishes.
        # mapsee_supabase_sync then applies its default duration, which is what
        # lets mapsee_cleanup reach the row at all (its filter is `starts_at <
        # cutoff AND (ends_at IS NULL OR ends_at < cutoff)`, so an end in 2036 is
        # a permanent pin).
        #
        # BOTH SPELLINGS, because adapters differ on which they fill and a row
        # left with one of them set would keep the claim through whichever the
        # sync happens to read.
        span = implausible_end(ev.start_utc or ev.start_local, ev.end_utc or ev.end_local)
        if span is not None:
            ev.end_utc = None
            ev.end_local = None
            self.stats["unbounded"] += 1
            self.unbounded_by_source[ev.source] = self.unbounded_by_source.get(ev.source, 0) + 1

        # 1) exact source event seen before -> update in place
        if indexed_key and key in self.source_to_fp:
            old_fp = self.source_to_fp[key]
            rec = self.records.get(old_fp)
            if rec is not None:
                if old_fp != ev.fingerprint:
                    # Unstable identity — see the note on self.stats. Harmless
                    # here, permanent in the database.
                    self.stats["rekeyed"] += 1
                    self.rekeyed_by_source[ev.source] = self.rekeyed_by_source.get(ev.source, 0) + 1
                    self.records.pop(old_fp, None)
                    if ev.fingerprint in self.records:
                        rec = self.records[ev.fingerprint]
                    else:
                        rec["fingerprint"] = ev.fingerprint
                        self.records[ev.fingerprint] = rec
                    self.source_to_fp[key] = ev.fingerprint
                self._fill_missing(rec, ev)
                self._add_source_ref(rec, ev)
                self._refresh_agenda(rec, ev)
                rec["last_seen"] = now
                self.stats["updated"] += 1
                return "updated"

        # 2) same logical event from another source -> merge
        if ev.fingerprint in self.records:
            rec = self.records[ev.fingerprint]
            self._fill_missing(rec, ev)
            self._add_source_ref(rec, ev)
            self._refresh_agenda(rec, ev)
            rec["last_seen"] = now
            if indexed_key:
                self.source_to_fp[key] = ev.fingerprint
            self.stats["merged"] += 1
            return "merged"

        # 3) brand new
        self.records[ev.fingerprint] = ev.as_record(now)
        if indexed_key:
            self.source_to_fp[key] = ev.fingerprint
        self.stats["added"] += 1
        return "added"

    def _drop_tombstone(self, fp: str, why: str) -> None:
        tomb = self.tombstones.pop(fp)
        self.stats[why] += 1
        src = tomb.get("source")
        if self.cancelled_by_source.get(src, 0) > 0:      # counted by this process, not loaded
            self.cancelled_by_source[src] -= 1
            self.stats["cancelled"] = max(0, self.stats["cancelled"] - 1)

    def cancel(self, ev: NormalizedEvent, reason: str, notice: bool = False) -> str:
        """Record that the publisher called this event off. Returns "cancelled",
        or why not: "unkeyed" (no fingerprint/source), "untrusted"
        (open-registration source), "relisted" (the same source lists it live
        under another id), "unowned" (an own-only source's cancellation of
        another family's live listing, or with no URL to find its row by).
        `notice=True` when the word is a TITLE that says the event is off,
        not a status on the listing itself (see the block above
        OWN_ONLY_CANCEL_SOURCES).

        `ev` is built EXACTLY as the live row would have been — same source,
        source_id and, above all, the same fingerprint, because the fingerprint
        is events.external_id and is the only thing the sync can find the row
        by. A live record of that fingerprint already in this store is dropped:
        the tombstone wins (see upsert), except beside a relisting or another
        family's listing (the block above OWN_ONLY_CANCEL_SOURCES)."""
        fp = ev.fingerprint
        if not fp or not ev.source:
            return "unkeyed"
        if _open_registration(ev.source):
            self.stats["cancel_untrusted"] += 1
            return "untrusted"
        own_only = _own_only(ev.source)
        if own_only and not (ev.ticket_url or "").strip():
            self.stats["cancel_unowned"] += 1
            return "unowned"
        live = self.records.get(fp)
        if live is not None:
            refs = [r for r in live.get("sources") or [] if isinstance(r, dict)]
            if own_only and any(_family(r.get("source")) != _family(ev.source) for r in refs):
                self.stats["cancel_unowned"] += 1
                return "unowned"
            mine = [r for r in refs if r.get("source") == ev.source]
            if (not notice and mine
                    and all(_relist(ev.source, ev.source_id, r.get("source"), r.get("source_id")) for r in mine)):
                self.stats["cancel_beside_relist"] += 1
                return "relisted"
        rec = self.records.pop(fp, None)
        if rec is not None:
            self.stats["cancel_over_live"] += 1
            for ref in rec.get("sources") or []:
                if isinstance(ref, dict):
                    src = ref.get("source")
                    k = _source_lookup_key(src, ref.get("source_id"),
                                           _tribe_ref_publisher(ref, rec) if src == "tribe" else None)
                    if self.source_to_fp.get(k) == fp:
                        del self.source_to_fp[k]
        if fp in self.tombstones:
            return "cancelled"
        tomb = {"source": ev.source, "source_id": ev.source_id, "reason": str(reason or "cancelled")[:80],
                "name": (ev.name or "")[:120], "start": ev.start_utc or ev.start_local, "at": iso_now()}
        legacy = [x for x in (ev.legacy_fingerprints or []) if x and x != fp]
        if legacy:
            tomb["legacy"] = sorted(set(legacy))
        if notice:
            tomb["notice"] = True
        if own_only:
            tomb["url"] = ev.ticket_url.strip()          # the sync hides only the row that links here
        elif fp.startswith(LOCALIST_FINGERPRINT_PREFIX) and ev.ticket_url:
            tomb["url"] = ev.ticket_url.strip()          # proof for the old, shared fingerprint only
        self.tombstones[fp] = tomb
        self.stats["cancelled"] += 1
        self.cancelled_by_source[ev.source] = self.cancelled_by_source.get(ev.source, 0) + 1
        return "cancelled"

    def mark_seen(self, source: str, fingerprint: Optional[str]) -> None:
        """The source LISTED this event this run, and the adapter could not write
        it for a reason that is ours, not the publisher's: no point for the
        place (a second table's glitch), a geocoder miss. Absence is measured
        against what the source listed, so it never cancels a seen fingerprint.

        Measured 2026-10-05 (review): Toronto's facility point table losing two
        locations while the sessions table was unchanged made 1,236 live
        sessions read as gone, under the 10% breaker (limit 2,400 of 24,004).
        Call it with the fingerprint the live row would have had."""
        if fingerprint and source:
            self.seen.add(fingerprint)

    def mark_complete(self, source: str, window_from: Any, window_to: Any,
                      id_prefix: Optional[str] = None, absence: bool = True) -> None:
        """Record that THIS run read `source` WHOLE, for events starting in
        [window_from, window_to] (the source's own read horizon).

        Complete means: no deadline hit, no request failed, no page skipped, so
        every event the publisher lists in that window was upserted or cancelled
        here (or refused by a rule). Then an event the previous complete read
        wrote and this one did not is gone at the source, and
        `mapsee_supabase_sync --retire-absent` may cancel it. Call it after the
        read, never for a partial one. `id_prefix` narrows the unit to rows whose
        source_id starts with it, so one tenant of a shared source name
        ("perfectmind", source_id "slug:...") can be complete while another
        failed. Edges: an aware datetime is exact, a date or naive time is
        rounded inward (_window_edge).

        `absence=False` records a whole read that may LIFT a cancellation (the
        publisher lists the session again) but is never compared for absence:
        OpenActive's rows are folds that move on their own, so a fold missing
        from one read is not evidence of anything."""
        if not source:
            raise ValueError("mark_complete needs the rows' own source name")
        lo, hi = _window_edge(window_from, "from"), _window_edge(window_to, "to")
        if hi <= lo:
            raise ValueError(f"empty read window {lo} .. {hi}")
        unit = f"{source}|{id_prefix}" if id_prefix else source
        self.complete_reads[unit] = {"source": source, "id_prefix": id_prefix or "",
                                     "from": lo, "to": hi, "at": iso_now()}
        if not absence:
            self.complete_reads[unit]["absence"] = False


# --------------------------------------------------------------------------- #
# HTTP: rate limiting + retry/backoff (shared by all sources)
# --------------------------------------------------------------------------- #
class RateLimiter:
    def __init__(self, min_interval_s: float) -> None:
        self.min_interval_s = min_interval_s
        self._last = 0.0

    def wait(self) -> None:
        now = time.monotonic()
        delta = now - self._last
        if delta < self.min_interval_s:
            time.sleep(self.min_interval_s - delta)
        self._last = time.monotonic()


def _backoff_seconds(attempt: int) -> float:
    return min(BACKOFF_BASE_S * (2 ** (attempt - 1)), BACKOFF_CAP_S) + random.uniform(0, 0.5)


def http_get(session: requests.Session, url: str, limiter: RateLimiter,
             params: Optional[Dict[str, Any]] = None) -> requests.Response:
    """GET with polite spacing, 429 (Retry-After) handling, and 5xx/network retries."""
    for attempt in range(1, MAX_RETRIES + 1):
        limiter.wait()
        try:
            resp = session.get(url, params=params, timeout=30)
        except requests.RequestException as exc:
            wait = _backoff_seconds(attempt)
            log.warning("Network error (%s); retry %d/%d in %.1fs", exc, attempt, MAX_RETRIES, wait)
            time.sleep(wait)
            continue
        if resp.status_code == 200:
            return resp
        if resp.status_code == 429:
            ra = resp.headers.get("Retry-After")
            wait = float(ra) if (ra and ra.isdigit()) else _backoff_seconds(attempt)
            log.warning("Rate limited (429) on %s; backing off %.1fs", url, wait)
            time.sleep(wait)
            continue
        if 500 <= resp.status_code < 600:
            wait = _backoff_seconds(attempt)
            log.warning("Server error %d on %s; retry %d/%d in %.1fs",
                        resp.status_code, url, attempt, MAX_RETRIES, wait)
            time.sleep(wait)
            continue
        raise RuntimeError(f"HTTP {resp.status_code} for {url}: {resp.text[:300]}")
    raise RuntimeError(f"Giving up on {url} after {MAX_RETRIES} retries.")


# =========================================================================== #
# SOURCE 1 — TICKETMASTER DISCOVERY API
# =========================================================================== #
# Posters are HOTLINKED, so whatever width we store here is what every visitor
# downloads — and the app renders them as ~38x52 list thumbnails. Taking the
# largest variant meant shipping a 2426x1365 Ticketmaster SOURCE image (and, from
# other feeds, a 5760x3456 / 937KB one) to paint a postage stamp; poster images
# were ~2MB of a ~8MB mapsee.me load.
#
# So: pick the SMALLEST variant that is still wide enough to look sharp as the
# full-width poster banner on an event page and as the 1200px OG card. Anything
# narrower than the floor is upscaled mush; anything wider is waste nobody sees.
MIN_POSTER_W = 800          # comfortably covers phone poster banners at 2x
IDEAL_POSTER_W = 1200       # matches the og:image width we advertise


def pick_best_image(images: Iterable[Dict[str, Any]]) -> Optional[str]:
    """Smallest Ticketmaster variant >= MIN_POSTER_W (prefer non-fallback).

    Falls back to the widest available when every variant is small, and to the
    old max-area behaviour when the feed omits width/height entirely.
    """
    def _w(img: Dict[str, Any]) -> float:
        return _to_float(img.get("width")) or 0.0

    usable = [i for i in (images or []) if i.get("url")]
    if not usable:
        return None

    # a real poster beats a generic fallback placeholder, whatever the size
    real = [i for i in usable if not bool(i.get("fallback", False))] or usable

    sized = [i for i in real if _w(i) > 0]
    if not sized:                                   # no dimensions in the feed
        return real[0].get("url")

    big_enough = [i for i in sized if _w(i) >= MIN_POSTER_W]
    if big_enough:
        # closest to ideal from below/above, but never larger than needed
        return min(big_enough, key=lambda i: (abs(_w(i) - IDEAL_POSTER_W), _w(i))).get("url")
    return max(sized, key=_w).get("url")            # everything is small: take the widest


def _primary_classification(raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    classifications = raw.get("classifications", []) or []
    return (next((c for c in classifications if c.get("primary")), None)
            or (classifications[0] if classifications else None))


def _primary_segment(raw: Dict[str, Any]) -> Optional[str]:
    """Ticketmaster top-level segment: Music / Sports / Arts & Theatre / Film / Miscellaneous."""
    primary = _primary_classification(raw)
    return (primary.get("segment") or {}).get("name") if primary else None


# A show Ticketmaster gave no segment, in a theatre. Live 2026-10-23, 125 of
# 5,880 rows were 'other', 123 from TM Discovery (ticketmaster 84, universe 33,
# ticketweb 6); 37 sat in a theatre or on a stage: 32 shows (New York 28 -
# Broadway houses, New World Stages - and London 4) and 5 products, which
# _TM_NOT_A_TICKET_RX drops first. A venue default, so only where TM said nothing.
_TM_NO_SEGMENT = (None, "", "Undefined", "Miscellaneous")
_TM_THEATRE_VENUE_RX = re.compile(r"\b(?:theat(?:re|er)s?|playhouse|opera\s+house|stages?)\b", re.I)

# Ticketmaster's own genre for a children's show adds the kids door. Live
# 2026-10-23: 45 rows (Paris 43, Mexico City 2: Le Livre de la Jungle, Shrek Le
# Musical, Hansel y Gretel) said "Children's Theatre", all on theater and 0 on
# kids. Not "Family": 12 attractions.ticketmaster.co.uk rows carry it, Madame
# Tussauds and the London Dungeon among them. Genre or subGenre, either one.
_TM_KIDS_GENRES = frozenset({"children's theatre", "children's music"})


def _tm_for_children(raw: Dict[str, Any]) -> bool:
    primary = _primary_classification(raw) or {}
    return any(((primary.get(k) or {}).get("name") or "").replace("\u2019", "'").strip().lower()
               in _TM_KIDS_GENRES for k in ("genre", "subGenre"))


# A product, not a show: "WAMU Theater Amplified Access: MONSTA X (Not an Event
# Ticket)", "THIS IS NOT AN EVENT TICKET: PERSONALIZED SIGNED TOUR POSTER". Live
# 2026-10-23, 7 of 5,880 rows (0.12%), all Ticketmaster: WAMU Theater x3, The
# Chicago Theatre x2, Brooklyn Bowl, a RAI Theater "VIP Upgrade". The narrow half
# of mapsee_dedupe_events.NOT_AN_EVENT, plus parking, which is safe in code that
# reads only Ticketmaster (Moshtix has a band called "4 HR PARKING").
#
# WIDENED 2026-11-28, from the rows still arriving. Over the next 10 UTC days of
# live rows on a Ticketmaster link (39 products), 11 got past the rule above and
# 7 of them were made after it shipped: "<show> | Parking ticket" x4
# (ticketmaster.cz), "JUNHEE VIP-Add on" / "VVIP Add-on" / "Selfi Add-on",
# "... VIP Pre-show Tour Add-on", "Add-on For Combined ... M&G", "K_Parking
# Permit De Mega Sint Show", "Ohio State Football Single Game Parking". So:
# parking + ticket/permit wherever it sits (an underscore before it too) and
# "add-on" / "add on" as words. NOT a title that merely ends in "parking": that
# is the band "4 HR PARKING", and it costs the one "Single Game Parking" row.
# Stored rows are mapsee_retire_ticket_addons.py's.
_TM_NOT_A_TICKET_RX = re.compile(
    r"not an? (?:\w+ ){0,2}ticket|not an event|\bvip upgrade\b|^\s*parking\b|"
    r"(?<![a-z])parking\s+(?:pass|lot|garage|voucher|ticket|permit)\b|\badd[- ]on\b", re.I)


def _fmt_price(price_ranges) -> Optional[str]:
    """Approximate ticket price like '$39' or '$29-$59' from Discovery priceRanges."""
    if not price_ranges:
        return None
    pr = next((p for p in price_ranges if p.get("type") == "standard"), price_ranges[0])
    lo, hi, cur = pr.get("min"), pr.get("max"), (pr.get("currency") or "USD")
    if lo is None:
        return None
    sym = "$" if cur == "USD" else f"{cur} "
    lo_i, hi_i = round(lo), round(hi if hi is not None else lo)
    return f"{sym}{lo_i}" if lo_i == hi_i else f"{sym}{lo_i}-{sym}{hi_i}"


def _primary_genre(raw: Dict[str, Any]) -> Optional[str]:
    """Specific genre from the primary classification, e.g. 'Alternative Rock'."""
    for c in raw.get("classifications", []) or []:
        if c.get("primary"):
            for key in ("subGenre", "genre"):
                name = (c.get(key) or {}).get("name")
                if name and name not in ("Undefined", "Other"):
                    return name
    return None


def _tm_description(raw: Dict[str, Any], lineup) -> Optional[str]:
    """Rich event description: blurb + approx price + genre + lineup."""
    segs = []
    blurb = [p for p in (raw.get("info"), raw.get("pleaseNote")) if p]
    if blurb:
        segs.append("\n\n".join(blurb))
    meta = []
    price = _fmt_price(raw.get("priceRanges") or [])
    if price:
        meta.append(f"Approx. price: {price}")
    genre = _primary_genre(raw)
    if genre:
        meta.append(genre)
    if meta:
        segs.append(" · ".join(meta))
    if len(lineup) > 1:
        segs.append("Lineup: " + ", ".join(lineup[:8]))
    return "\n\n".join(segs) if segs else None


def _tm_external_links(attractions):
    """(spotify, youtube) from the headliner attraction's externalLinks — TM ships
    these for music acts, so exact 'listen' links come free with the event."""
    for a in attractions or []:
        links = a.get("externalLinks") or {}
        sp = ((links.get("spotify") or [{}])[0] or {}).get("url")
        yt = ((links.get("youtube") or [{}])[0] or {}).get("url")
        if sp or yt:
            return sp, yt
    return None, None


def parse_ticketmaster_event(raw: Dict[str, Any]) -> NormalizedEvent:
    embedded = raw.get("_embedded", {}) or {}
    attractions = embedded.get("attractions", []) or []
    lineup = [a.get("name") for a in attractions if a.get("name")]
    spotify_url, youtube_url = _tm_external_links(attractions)
    title = raw.get("name") or (lineup[0] if lineup else "Untitled event")
    headliner = lineup[0] if lineup else title

    dates = raw.get("dates", {}) or {}
    start = dates.get("start", {}) or {}
    local_date = start.get("localDate")
    local_time = start.get("localTime")
    start_local = (f"{local_date}T{local_time}" if local_time else local_date) if local_date else None

    venues = embedded.get("venues", []) or []
    v = venues[0] if venues else {}
    loc = v.get("location", {}) or {}

    segment = _primary_segment(raw)              # Ticketmaster segment -> Mapsee category
    if segment in _TM_NO_SEGMENT and _TM_THEATRE_VENUE_RX.search(v.get("name") or ""):
        segment = "Arts & Theatre"
    ev = NormalizedEvent(
        source="ticketmaster",
        source_id=str(raw.get("id")),
        name=title,
        description=_tm_description(raw, lineup),   # blurb + approx price + genre + lineup
        start_local=start_local,
        start_utc=start.get("dateTime"),
        timezone=dates.get("timezone"),
        venue_name=v.get("name"),
        latitude=_to_float(loc.get("latitude")),
        longitude=_to_float(loc.get("longitude")),
        address=(v.get("address", {}) or {}).get("line1"),
        city=(v.get("city", {}) or {}).get("name"),
        region=(v.get("state", {}) or {}).get("stateCode"),
        country=(v.get("country", {}) or {}).get("countryCode"),
        postal_code=v.get("postalCode"),
        category=segment,
        categories=["kids"] if _tm_for_children(raw) else [],
        promoter=(raw.get("promoter") or {}).get("name"),
        lineup=lineup,
        poster_image_url=pick_best_image(raw.get("images", [])),
        ticket_url=raw.get("url"),
        spotify_url=spotify_url,
        youtube_url=youtube_url,
        genre=_primary_genre(raw),           # "MLS" on a Sounders match: the sync's 📺 Watch rule reads it
    )
    ev.fingerprint = make_fingerprint(headliner, local_date, v.get("name"),
                                      (v.get("city", {}) or {}).get("name"))
    return ev


def tm_has_clock(raw: Dict[str, Any]) -> bool:
    """True only when Ticketmaster published the minute a listing starts at.

    A listing with no `localTime`, or flagged `timeTBA` / `noSpecificTime` /
    `dateTBA` / `dateTBD`, names a DAY. The sync anchors a bare day to the venue's
    local midnight for the whole day (`_anchor_all_day`), which is honest about the
    day and still read on a phone as "Today, 12:00 AM", sorted above every real
    event. Measured in Seattle's Next-24h window on 2026-09-13: Huskies Women's
    Volleyball was listed twice, SeatGeek at 2:00 PM and Ticketmaster with no
    time, and the Lumen Field and Mariners ballpark tours arrive the same way.
    The owner's call was to drop these rather than show an hour nobody published;
    a timed copy of the same event from another source is unaffected.
    """
    start = (raw.get("dates") or {}).get("start") or {}
    if not start.get("localTime"):
        return False
    return not any(start.get(k) for k in ("timeTBA", "noSpecificTime", "dateTBA", "dateTBD"))


def build_tm_params(args: argparse.Namespace, api_key: str) -> Dict[str, Any]:
    params: Dict[str, Any] = {
        "apikey": api_key,
        "sort": "date,asc",
        "locale": "*",
    }
    if args.classification:                      # omit entirely => ALL categories
        params["classificationName"] = args.classification
    if args.latlong:
        try:
            lat_s, lon_s = args.latlong.split(",")
            params["geoPoint"] = geohash_encode(float(lat_s), float(lon_s), 9)
        except ValueError:
            sys.exit("--latlong must look like  36.1627,-86.7816")
        params["radius"] = str(args.radius)
        params["unit"] = args.unit
    elif args.city:
        params["city"] = args.city
    else:
        return {}  # no location -> caller skips Ticketmaster
    if args.country:
        params["countryCode"] = args.country
    params["startDateTime"] = args.start or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if args.end:
        params["endDateTime"] = args.end
    elif getattr(args, "within_days", 0):
        end = datetime.now(timezone.utc) + timedelta(days=args.within_days)
        params["endDateTime"] = end.strftime("%Y-%m-%dT%H:%M:%SZ")
    return params


# Discovery's dates.status.code: onsale, offsale, canceled, postponed,
# rescheduled (developer.ticketmaster.com, Discovery API v2, "Event Status"). The
# code was never read, so a called-off show was imported like any other and the
# row already written stayed. "canceled" is TM's spelling; both are accepted. A
# POSTPONED show has no date: the row on the old one is wrong either way, and a
# new date arrives as a new event. "rescheduled" carries its NEW date in
# dates.start, so it is imported live (the old date's row is a different
# fingerprint, and nothing here can see it). "offsale" is still happening.
TM_OFF_STATUSES = frozenset({"canceled", "cancelled", "postponed"})


def tm_status(raw: Dict[str, Any]) -> str:
    return str((((raw.get("dates") or {}).get("status") or {}).get("code") or "")).strip().lower()


def ingest_ticketmaster(store: EventStore, session: requests.Session, limiter: RateLimiter,
                        args: argparse.Namespace, api_key: str) -> int:
    base = build_tm_params(args, api_key)
    if not base:
        log.info("No --city/--latlong given; skipping Ticketmaster.")
        return 0
    page_size = max(1, min(args.size, 199))
    processed = 0
    no_clock = 0
    cancelled = 0
    not_a_ticket = 0
    page = 0
    while True:
        data = http_get(session, DISCOVERY_URL, limiter, dict(base, size=page_size, page=page)).json()
        events = (data.get("_embedded", {}) or {}).get("events", []) or []
        if not events:
            break
        for raw in events:
            # Before the status check: a product carries its show's attraction,
            # so often the show's fingerprint, and its cancellation is not the show's.
            if _TM_NOT_A_TICKET_RX.search(raw.get("name") or ""):
                not_a_ticket += 1
                continue
            ev = parse_ticketmaster_event(raw)
            if not ev.source_id or ev.source_id == "None":
                continue
            # BEFORE the clock check: a postponed show often loses its time
            # (dateTBA) while the row we wrote last month still has one.
            status = tm_status(raw)
            if status in TM_OFF_STATUSES:
                store.cancel(ev, f"ticketmaster {status}")
                cancelled += 1
                continue
            if not tm_has_clock(raw):
                no_clock += 1            # a day with no published minute: see tm_has_clock
                continue
            store.upsert(ev)
            processed += 1
        info = data.get("page", {}) or {}
        total_pages = int(info.get("totalPages", 0) or 0)
        current = int(info.get("number", page) or 0)
        log.info("[ticketmaster] page %d/%s (%d processed, %d skipped with no start time, "
                 "%d cancelled or postponed, %d not a ticket)", current + 1, total_pages or "?",
                 processed, no_clock, cancelled, not_a_ticket)
        if current + 1 >= total_pages:
            break
        if (page + 1) * page_size >= MAX_RESULT_WINDOW:
            log.warning("[ticketmaster] hit ~%d-result cap; slice by date to fetch more.", MAX_RESULT_WINDOW)
            break
        if args.max_pages and (page + 1) >= args.max_pages:
            break
        page += 1
    return processed


# =========================================================================== #
# SOURCE 2 — VENUE iCal / .ics FEEDS
# =========================================================================== #
def _ics_unfold(text: str) -> List[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines: List[str] = []
    for line in text.split("\n"):
        if line[:1] in (" ", "\t") and lines:
            lines[-1] += line[1:]          # RFC 5545 line unfolding
        else:
            lines.append(line)
    return lines


def _ics_prop(line: str) -> Optional[Tuple[str, Dict[str, str], str]]:
    if ":" not in line:
        return None
    head, value = line.split(":", 1)
    bits = head.split(";")
    name = bits[0].upper()
    params: Dict[str, str] = {}
    for p in bits[1:]:
        if "=" in p:
            k, val = p.split("=", 1)
            params[k.upper()] = val.strip('"')
    return name, params, value


def _ics_unescape(s: str) -> str:
    return (s.replace("\\n", "\n").replace("\\N", "\n")
             .replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\"))


def parse_ics(text: str) -> List[Dict[str, Dict[str, Any]]]:
    """Return a list of VEVENTs, each a dict of PROP -> {'params':..., 'value':...}."""
    events: List[Dict[str, Dict[str, Any]]] = []
    cur: Optional[Dict[str, Dict[str, Any]]] = None
    for line in _ics_unfold(text):
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT":
            if cur is not None:
                events.append(cur)
            cur = None
        elif cur is not None:
            parsed = _ics_prop(line)
            if parsed:
                name, params, value = parsed
                cur[name] = {"params": params, "value": value}
    return events


def _parse_ics_dt(value: str, params: Dict[str, str]):
    """Return (start_local, start_utc, date_key, tz_name) from an ICS DTSTART value."""
    v = value.strip()
    if params.get("VALUE") == "DATE" or (len(v) == 8 and "T" not in v):
        d = f"{v[0:4]}-{v[4:6]}-{v[6:8]}"
        return (d, None, d, None)
    is_utc = v.endswith("Z")
    core = v[:-1] if is_utc else v
    try:
        dt = datetime.strptime(core, "%Y%m%dT%H%M%S")
    except ValueError:
        d = f"{v[0:4]}-{v[4:6]}-{v[6:8]}" if len(v) >= 8 else v
        return (None, None, d, None)
    if is_utc:
        dt = dt.replace(tzinfo=timezone.utc)
        us = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        return (None, us, dt.date().isoformat(), "UTC")
    tzid = params.get("TZID")
    if tzid and ZoneInfo is not None:
        try:
            local = dt.replace(tzinfo=ZoneInfo(tzid))
            us = local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            return (dt.isoformat(), us, dt.date().isoformat(), tzid)
        except Exception:
            pass
    return (dt.isoformat(), None, dt.date().isoformat(), tzid)   # floating / unresolved tz


def ics_vevent_to_event(v: Dict[str, Dict[str, Any]], source_label: str) -> Optional[NormalizedEvent]:
    def val(name: str) -> Optional[str]:
        node = v.get(name)
        return node["value"] if node else None

    summary = (_ics_unescape(val("SUMMARY") or "")).strip() or "Untitled event"
    location = (_ics_unescape(val("LOCATION") or "")).strip() or None
    geo = val("GEO")
    lat = lon = None
    if geo and ";" in geo:
        a, b = geo.split(";", 1)
        lat, lon = _to_float(a), _to_float(b)

    dtstart = v.get("DTSTART")
    if dtstart:
        start_local, start_utc, date_key, tz = _parse_ics_dt(dtstart["value"], dtstart["params"])
    else:
        start_local = start_utc = date_key = tz = None

    venue_name = location.split(",")[0].strip() if location else None
    ev = NormalizedEvent(
        source=source_label,
        source_id=val("UID") or "",
        name=summary,
        description=(_ics_unescape(val("DESCRIPTION") or "")).strip() or None,
        start_local=start_local, start_utc=start_utc, timezone=tz,
        venue_name=venue_name, latitude=lat, longitude=lon, address=location,
        ticket_url=val("URL"),
    )
    if not ev.source_id:
        ev.source_id = hashlib.sha1(f"{summary}|{date_key}|{location}".encode("utf-8")).hexdigest()[:16]
    ev.fingerprint = make_fingerprint(summary, date_key, venue_name)
    # TODO(geo): if lat/lon is None, geocode the venue address once and cache (see geocode_venue()).
    return ev


def ingest_ics(store: EventStore, session: requests.Session, limiter: RateLimiter,
               url: str, music_only: bool) -> int:
    label = f"venue:{urllib.parse.urlparse(url).netloc}"
    text = http_get(session, url, limiter).text
    count = 0
    for vevent in parse_ics(text):
        ev = ics_vevent_to_event(vevent, label)
        if ev is None:
            continue
        if music_only and not _looks_like_music(ev):
            continue
        store.upsert(ev)
        count += 1
    log.info("[ics] %s -> %d events", url, count)
    return count


# =========================================================================== #
# SOURCE 3 — VENUE schema.org/Event JSON-LD (embedded in event pages)
# =========================================================================== #
_JSONLD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


def _iter_jsonld_nodes(node: Any) -> Iterator[Dict[str, Any]]:
    if isinstance(node, list):
        for x in node:
            yield from _iter_jsonld_nodes(x)
    elif isinstance(node, dict):
        if "@graph" in node:
            yield from _iter_jsonld_nodes(node["@graph"])
        yield node


def _types_of(obj: Dict[str, Any]) -> List[str]:
    t = obj.get("@type")
    return [x for x in (t if isinstance(t, list) else [t]) if isinstance(x, str)]


def _is_event(obj: Dict[str, Any]) -> bool:
    return any(t.endswith("Event") for t in _types_of(obj))


def extract_jsonld_events(html: str) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    for block in _JSONLD_RE.findall(html):
        block = block.strip()
        if not block:
            continue
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        for node in _iter_jsonld_nodes(data):
            if _is_event(node):
                events.append(node)
    return events


def _extract_image(img: Any) -> Optional[str]:
    if not img:
        return None
    if isinstance(img, str):
        return img
    if isinstance(img, dict):
        return img.get("url") or img.get("contentUrl")
    if isinstance(img, list):
        for x in img:
            u = _extract_image(x)
            if u:
                return u
    return None


def _extract_location(loc: Any):
    """Return (venue_name, address, lat, lon) from a schema.org location value."""
    if isinstance(loc, list):
        loc = loc[0] if loc else None
    if isinstance(loc, str):
        return (loc, None, None, None)
    if isinstance(loc, dict):
        name = loc.get("name")
        addr = loc.get("address")
        if isinstance(addr, dict):
            addr = ", ".join(str(addr[k]) for k in
                             ("streetAddress", "addressLocality", "addressRegion", "postalCode")
                             if addr.get(k)) or None
        geo = loc.get("geo") or {}
        lat = _to_float(geo.get("latitude")) if isinstance(geo, dict) else None
        lon = _to_float(geo.get("longitude")) if isinstance(geo, dict) else None
        return (name, addr if isinstance(addr, str) else None, lat, lon)
    return (None, None, None, None)


def _extract_performers(obj: Dict[str, Any]) -> List[str]:
    perf = obj.get("performer") or obj.get("performers")
    out: List[str] = []
    if isinstance(perf, dict) and perf.get("name"):
        out.append(perf["name"])
    elif isinstance(perf, list):
        for p in perf:
            if isinstance(p, dict) and p.get("name"):
                out.append(p["name"])
            elif isinstance(p, str):
                out.append(p)
    elif isinstance(perf, str):
        out.append(perf)
    return out


def _iso_parts(s: Any):
    """Return (start_local, start_utc, date_key, tz) from a schema.org date string."""
    if not s or not isinstance(s, str):
        return (None, None, None, None)
    s = s.strip()
    if len(s) == 10 and s[4] == "-":
        return (s, None, s, None)
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return (s, None, s[:10], None)
    if dt.tzinfo is not None:
        us = dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return (dt.isoformat(), us, dt.date().isoformat(), None)
    return (dt.isoformat(), None, dt.date().isoformat(), None)


SCHEMA_TYPE_CATEGORY = {
    "MusicEvent": "Music", "SportsEvent": "Sports", "TheaterEvent": "Arts & Theatre",
    "DanceEvent": "Arts & Theatre", "ScreeningEvent": "Film", "ComedyEvent": "Comedy",
    "Festival": "Festival", "FoodEvent": "Food", "ChildrensEvent": "Family",
}


def jsonld_to_event(obj: Dict[str, Any], source_label: str, page_url: str) -> Optional[NormalizedEvent]:
    name = obj.get("name")
    if isinstance(name, list):
        name = name[0] if name else None
    if not name:
        return None
    desc = obj.get("description")
    if isinstance(desc, list):
        desc = desc[0] if desc else None

    start_local, start_utc, date_key, tz = _iso_parts(obj.get("startDate"))
    venue_name, address, lat, lon = _extract_location(obj.get("location"))
    lineup = _extract_performers(obj)
    url = obj.get("url") or page_url
    sid = obj.get("@id") or url or hashlib.sha1(f"{name}|{date_key}".encode("utf-8")).hexdigest()[:16]

    ev = NormalizedEvent(
        source=source_label, source_id=str(sid), name=str(name),
        description=str(desc) if desc else None,
        start_local=start_local, start_utc=start_utc, timezone=tz,
        venue_name=venue_name, latitude=lat, longitude=lon, address=address,
        category=next((SCHEMA_TYPE_CATEGORY[t] for t in _types_of(obj) if t in SCHEMA_TYPE_CATEGORY), None),
        lineup=lineup, poster_image_url=_extract_image(obj.get("image")), ticket_url=url,
    )
    ev.fingerprint = make_fingerprint(lineup[0] if lineup else str(name), date_key, venue_name)
    return ev


def ingest_jsonld(store: EventStore, session: requests.Session, limiter: RateLimiter,
                  url: str, music_only: bool) -> int:
    label = f"venue:{urllib.parse.urlparse(url).netloc}"
    html = http_get(session, url, limiter).text
    count = 0
    for obj in extract_jsonld_events(html):
        ev = jsonld_to_event(obj, label, url)
        if ev is None:
            continue
        # For JSON-LD we can filter precisely on the declared @type.
        if music_only and "MusicEvent" not in _types_of(obj) and not ev.lineup:
            continue
        store.upsert(ev)
        count += 1
    log.info("[jsonld] %s -> %d events", url, count)
    return count


_MUSIC_HINTS = ("concert", "live music", "band", "dj", "tour", "gig", "singer",
                "songwriter", "orchestra", "acoustic", "jazz", "hip hop", "rock")


def _looks_like_music(ev: NormalizedEvent) -> bool:
    """Cheap heuristic for ICS feeds (which lack a category field)."""
    blob = " ".join(filter(None, [ev.name, ev.description])).lower()
    return bool(ev.lineup) or any(h in blob for h in _MUSIC_HINTS)


# =========================================================================== #
# TODO hooks — future sources & production write path
# =========================================================================== #
def fetch_seatgeek_events(*_a, **_k) -> List[NormalizedEvent]:
    """TODO: SeatGeek. ToS (Mar 2025) bar 'directory'/'competitive' use — partner deal required."""
    raise NotImplementedError("SeatGeek not enabled (partner terms required).")


def fetch_bandsintown_events(*_a, **_k) -> List[NormalizedEvent]:
    """TODO: Bandsintown. §3g bars aggregation — partner deal required. (Artist API still useful
    for enrichment: it returns the MusicBrainz MBID, the join key for genres.)"""
    raise NotImplementedError("Bandsintown not enabled (partner terms required).")


def geocode_venue(address: Optional[str]):
    """NOT IMPLEMENTED, and THIS SIGNATURE IS THE WRONG ONE — do not fill it in.

    A shared geocoder is the obvious way to unblock every non-US source (the
    sync's only geocoder is US Census, so outside the US a source that brings no
    coordinates is dropped there in silence). `make_location_geocoder` in
    mapsee_ingest_ics.py is the working one: Photon, ~1.1s fair-use pacing, a
    committed cache, a per-run budget, and it caches hits only. Lifting it here
    is a small job. Taking an ADDRESS ALONE, as this stub does, is the trap.

    Measured 2026-08-30 against 43 Mapas Culturais venues in Ceará, each of
    which publishes a surveyed point AND a street address, so the true answer is
    known. Photon on the full address is good — median error 64m, 24 of 43
    inside 100m. What it never does is say "I don't know": every query is
    answered, and when the address is thin it silently degrades to a same-named
    street in another state or a centroid. SEVEN of 43 landed over 10km out,
    the worst 603km away in Maranhão, and one query that reduced to "Brazil"
    was answered with the country's centroid, 1,779km from the venue.

    Validating the ANSWER does not rescue it. Rejecting vague result types
    (place/city, place/country) caught 1 of 43. Cross-checking the returned
    city and state against the requested ones threw away 30 of 43 — 70% of the
    supply — and STILL kept a 240km error, because the addresses that produce
    bad answers are exactly the ones with no city in them to check against.

    So the defence cannot live in the geocoder, and in this repo it never has:
    it lives in the CONFIG, which supplies the locality the address is missing.
    All 319 ics_sources.json entries carry a `geocode_suffix` (", Seattle, WA")
    — 100%, not by luck — and luma_sources.json carries `expect_region` for the
    same reason one file over. Whatever replaces this must take the expected
    area as a REQUIRED argument and refuse a result outside it. A geocoder that
    answers every question is not a geocoder that knows every answer.
    """
    return (None, None)


def write_to_mapsee(records: List[Dict[str, Any]], db_path: str = "mapsee.db") -> int:
    """Upsert normalized events into Mapsee's production DB (SQLite, keyed on `fingerprint`).
    Implemented in mapsee_db.py; swap that module for Postgres + PostGIS at scale.
    Poster images stay as hotlinks unless you have a license to cache them."""
    from mapsee_db import write_to_mapsee as _write
    return _write(records, db_path)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _read_venues_file(path: str) -> List[Tuple[str, str]]:
    """Parse a venues file into (kind, url) pairs. kind in {'ics','page'}; auto-detected if omitted."""
    out: List[Tuple[str, str]] = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0].lower() in ("ics", "page"):
            kind, url = parts[0].lower(), parts[1].strip()
        else:
            url = line
            kind = "ics" if url.lower().endswith(".ics") else "page"
        out.append((kind, url))
    return out


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Mapsee unified event ingestor (Ticketmaster + venue calendars).")
    loc = p.add_argument_group("Ticketmaster location (choose one; omit both to skip Ticketmaster)")
    loc.add_argument("--city", help='City name, e.g. "Nashville".')
    loc.add_argument("--latlong", help='Geo point "lat,lon", e.g. 36.1627,-86.7816.')
    p.add_argument("--radius", type=int, default=25)
    p.add_argument("--unit", choices=["miles", "km"], default="miles")
    p.add_argument("--classification", default=None,
                   help="Discovery classificationName, e.g. 'music'. OMIT to ingest ALL public categories.")
    p.add_argument("--country", help='Optional ISO country code, e.g. "US".')
    p.add_argument("--start", help="Only events on/after this UTC ISO time (default: now).")
    p.add_argument("--end", help="Only events on/before this UTC ISO time.")
    p.add_argument("--within-days", type=int, default=0,
                   help="Only events within the next N days (0 = no end cap). e.g. 90 for ~3 months.")
    p.add_argument("--size", type=int, default=DEFAULT_PAGE_SIZE, help="Ticketmaster page size (max 199).")
    p.add_argument("--max-pages", type=int, default=0, help="Cap Ticketmaster pages (0 = no cap).")

    ven = p.add_argument_group("Venue calendars (repeatable)")
    ven.add_argument("--ics-url", action="append", default=[], help="A venue .ics/iCal feed URL.")
    ven.add_argument("--page-url", action="append", default=[], help="A venue page URL with schema.org JSON-LD.")
    ven.add_argument("--venues-file", help="File of venue feeds (lines: 'ics <url>' / 'page <url>' / auto).")
    ven.add_argument("--music-only", action="store_true",
                     help="Filter venue events to likely-music only (JSON-LD MusicEvent / ICS keyword heuristic).")

    p.add_argument("--store", default="mapsee_events.json", help="Path to the JSON event store.")
    p.add_argument("--sqlite-db", help="Also upsert results into this SQLite production DB (see mapsee_db.py).")
    p.add_argument("--verbose", action="store_true")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s  %(levelname)-7s  %(message)s", datefmt="%H:%M:%S",
    )

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    limiter = RateLimiter(MIN_REQUEST_INTERVAL_S)
    store = EventStore(args.store)

    # --- Source 1: Ticketmaster (only if a location AND a key are present) ---
    api_key = os.environ.get(API_KEY_ENV)
    if (args.city or args.latlong):
        if not api_key:
            log.warning("Location given but %s not set — skipping Ticketmaster. "
                        "Get a free key at https://developer.ticketmaster.com/", API_KEY_ENV)
        else:
            try:
                n = ingest_ticketmaster(store, session, limiter, args, api_key)
                log.info("Ticketmaster: processed %d events.", n)
            except RuntimeError as exc:
                log.error("Ticketmaster ingestion failed: %s", exc)

    # --- Sources 2 & 3: venue calendars ---
    venue_feeds: List[Tuple[str, str]] = [("ics", u) for u in args.ics_url] + \
                                         [("page", u) for u in args.page_url]
    if args.venues_file:
        venue_feeds += _read_venues_file(args.venues_file)

    for kind, url in venue_feeds:
        try:
            if kind == "ics":
                ingest_ics(store, session, limiter, url, args.music_only)
            else:
                ingest_jsonld(store, session, limiter, url, args.music_only)
        except RuntimeError as exc:
            log.error("Venue feed failed (%s): %s", url, exc)

    store.save()
    if args.sqlite_db:
        n = write_to_mapsee(list(store.records.values()), args.sqlite_db)
        log.info("Synced %d events into SQLite production DB %s", n, args.sqlite_db)
    s = store.stats
    log.info("Done. added %d, merged %d (cross-source), updated %d (re-runs). "
             "Store now holds %d unique events at %s.",
             s["added"], s["merged"], s["updated"], len(store.records), args.store)
    # Loud, and named by source, because the cost lands in the database rather
    # than here: every re-key is a row the sync will orphan. A steady non-zero
    # count for one adapter means its identity depends on something that is not
    # a property of the event.
    if s.get("rekeyed"):
        worst = sorted(store.rekeyed_by_source.items(), key=lambda kv: -kv[1])[:5]
        log.warning("UNSTABLE IDENTITY: %d event(s) changed fingerprint under an "
                    "unchanged (source, source_id). Each one orphans a database row. "
                    "Worst: %s", s["rekeyed"],
                    ", ".join(f"{src} x{n}" for src, n in worst))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
