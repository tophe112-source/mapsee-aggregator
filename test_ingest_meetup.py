#!/usr/bin/env python3
"""
test_ingest_meetup.py — a row can have real coordinates and still not be a place.

Prints one line per case and exits non-zero, like the other gate scripts.

WHAT THIS IS ABOUT. Every adapter that can refuse an online event refuses it by
asking whether it has coordinates — mapsee_ingest_meetup says so in as many
words ("online / no venue -> can't map it"). That is only true while the venue
box is empty. Meetup lets a Zoom event be filed as eventType PHYSICAL with
anything at all typed into the venue, and then it HAS coordinates and sails
through every check we had.

The reported row did exactly that: "Seattle Gay Virtual Speed Dating on Zoom …
Join from home", status ACTIVE, venue and address both the Plus Code
"JP7Q+33 Mercer Island", city "Seattle" — so the map showed a street corner for
a video call, and the sync's Census pass then moved the pin several km by
geocoding the fabricated address.

Measured 2026-09-13 over 2,000 live event pages sampled from mapsee.me's own
sitemaps: 40 rows say in their own words that they happen on Zoom, 35 of them
online-only and ALL 35 from this adapter — one commercial speed-dating network
reposting the same template city by city, into groups that have nothing to do
with it (a taekwondo group, a calligraphy club, a vegan cookery crew). The other
5 are a sangha, a church and a meditation group that really do run a room as
well as a stream.

MOST OF WHAT IS PINNED HERE IS THE HYBRID SIDE, because that is the expensive
direction to get wrong: refusing a congregation that streams its service is a
working venue removed from the map, and nothing downstream would ever say so.
"""
import io
import os
import sys
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mapsee_ingest import (looks_online_only, looks_like_plus_code,
                           venue_is_only_a_plus_code)
import mapsee_ingest_meetup as MEETUP
from mapsee_ingest_meetup import to_event

FAILS = []


def check(label, got, want):
    ok = got == want
    print(f"{'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"   got {got!r}, want {want!r}"))
    if not ok:
        FAILS.append(label)


SOON = (datetime.now(timezone.utc) + timedelta(days=9)).strftime("%Y-%m-%dT19:00:00Z")


def node(**kw):
    base = {"id": "1", "title": "Sunday Social", "status": "ACTIVE", "dateTime": SOON,
            "description": "Come along.",
            "venue": {"name": "The Royal Room", "address": "5000 Rainier Ave S",
                      "lat": 47.5589, "lon": -122.2839}}
    v = kw.pop("venue", None)
    if v:
        base["venue"] = dict(base["venue"], **v)
    base.update(kw)
    return base


print("the reported row, exactly as Meetup serves it")
check("a publisher's noon finish survives the Richmond 07:30 volunteer outing",
      to_event(node(dateTime="2026-12-05T07:30:00-05:00", endTime="2026-12-05T12:00:00-05:00")).end_local,
      "2026-12-05T12:00:00-05:00")
check("an unpublished end still uses the sync's duration fallback", to_event(node()).end_local, None)

REPORTED = node(
    title="Seattle Gay Online Speed Dating",
    description=("💕 Seattle Gay Virtual Speed Dating on Zoom Join from home and meet real "
                 "Seattle gay singles in guided one-on-one Zoom rounds. Matched by age."),
    venue={"name": "JP7Q+33 Mercer Island", "address": "JP7Q+33 Mercer Island",
           "city": "Seattle", "state": "WA", "lat": 47.612686, "lon": -122.262314})
check("it is refused", to_event(REPORTED), None)
# Each half has to stand on its own, or a listing that fixes one of them walks
# back in through the other.
check("  ...on the Zoom blurb alone, with a real venue",
      to_event(node(description="Virtual Speed Dating on Zoom. Join from home.")), None)
check("  ...and on the Plus Code alone, with an innocent blurb",
      to_event(node(venue={"name": "JP7Q+33 Mercer Island",
                           "address": "JP7Q+33 Mercer Island"})), None)
check("status ACTIVE and real coordinates are NOT enough on their own — this is "
      "the row as it passed every previous check", to_event(node()) is None, False)

print()
print("Meetup organizer opt-outs use exact group identifiers")
from mapsee_organizer_exclusions import MEETUP_EXCLUSIONS, excluded_record, excluded_stored_row
for slug in MEETUP_EXCLUSIONS:
    link = f"https://www.meetup.com/{slug}/events/123456789/"
    check(f"excluded native group {slug}",
          to_event(node(group={"name": "Any name", "urlname": slug.upper()})), None)
    check(f"excluded native event link {slug}",
          to_event(node(eventUrl=link)), None)
    check(f"excluded cached record {slug}", excluded_record({"ticket_url": link}), True)
    check(f"excluded localized event link {slug}",
          excluded_record({"ticket_url": link.replace(".com/", ".com/es-es/") + "?eventOrigin=upcoming"}), True)
    check(f"excluded serialized primary source {slug}", excluded_record({"sources": [{"source": "meetup", "url": link}]}), True)
    check(f"excluded legacy row {slug}",
          excluded_stored_row({"description": "An event\n\nTickets / info: " + link}), True)
    check(f"unrelated similar slug {slug}", to_event(node(group={"name": "Similar", "urlname": slug + "-other"})) is None, False)
    check(f"unrelated mention {slug}", excluded_stored_row({"description": "See " + link}), False)
    check(f"excluded stored source identity {slug}",
          excluded_stored_row({"catalog_source_url": link, "description": "Edited description"}), True)
    check(f"spoofed domain {slug}", excluded_record({"ticket_url": link.replace("www.meetup.com", "meetup.com.example.org")}), False)
print("Meetup groups are organizations with a validated public group URL")
GROUP_EVENT = node(group={"name": "Seattle Makers", "urlname": "Seattle-Makers"})
GROUP_NORMALIZED = to_event(GROUP_EVENT)
check("a real group name and URL are retained as organizer metadata",
      GROUP_NORMALIZED.source_details,
      {"organizer": {"type": "Organization", "name": "Seattle Makers",
                      "url": "https://www.meetup.com/Seattle-Makers/"}})
check("a missing group URL adds no organizer metadata",
      to_event(node(group={"name": "Seattle Makers"})).source_details, None)
intl_path = "cafeteria-la-xarradeta-%EF%B8%8F"
intl_url = f"https://www.meetup.com/{intl_path}/events/317819295/"
for slug in (intl_path, "cafeteria-la-xarradeta-\ufe0f"):
    group = {"name": "Cafetería La Xarradeta", "urlname": slug}
    check("international native group slug is encoded once",
          to_event(node(group=group, eventUrl=intl_url)).source_details["organizer"]["url"],
          f"https://www.meetup.com/{intl_path}/")
    for link in (None, intl_url.replace("www.meetup.com", "meetup.com.example.org"),
                 intl_url.replace(intl_path, "unrelated")):
        check("an unconfirmed international path cannot name a group",
              to_event(node(group=group, eventUrl=link)).source_details, None)
for slug in ("a%2Fb", "a%252Fb", "a%00", "a%2e%2e", "a%23", "a%3Fb", "a%FF", "a%5Cb"):
    check("no separators or unsafe bytes in group URLs",
          MEETUP._public_group_path(slug, intl_url.replace(intl_path, slug)), None)
check("a malformed group URL adds no organizer metadata",
      to_event(node(group={"name": "Seattle Makers", "urlname": "../profile"})).source_details,
      None)
check("a placeholder group name adds no organizer metadata",
      to_event(node(group={"name": "Meetup Group", "urlname": "Seattle-Makers"})).source_details,
      None)
WITHOUT_GROUP = to_event(node())
check("adding group metadata leaves source identity and fingerprint unchanged",
      (GROUP_NORMALIZED.source_id, GROUP_NORMALIZED.fingerprint),
      (WITHOUT_GROUP.source_id, WITHOUT_GROUP.fingerprint))
CONDITIONAL = to_event(node(title="Club party FREE/Lady", group={"name": "Seattle Makers", "urlname": "Seattle-Makers"}))
check("conditional free admission is retained alongside the organizer",
      (CONDITIONAL.source_details["free"], CONDITIONAL.source_details["restricted"],
       CONDITIONAL.source_details["organizer"]),
      (False, True, GROUP_NORMALIZED.source_details["organizer"]))
check("conditional admission is visible before long prose is truncated",
      CONDITIONAL.description.startswith("Not a free public admission offer."), True)

print()
print("Meetup placeholders are not postal codes")
for postal in ("meetup1", "meetup3", " MEETUP3 "):
    normalized = to_event(node(venue={"postalCode": postal}))
    check(f"{postal!r} is omitted", normalized.postal_code, None)
    check(f"{postal!r} does not change the event's identity",
          (normalized.source_id, normalized.fingerprint),
          (WITHOUT_GROUP.source_id, WITHOUT_GROUP.fingerprint))
for postal in ("542-0085", "2000", "SW1A 1AA", "H2Y 1C6", "1012 AB"):
    check(f"real international postcode {postal!r} survives",
          to_event(node(venue={"postalCode": postal})).postal_code, postal)

print()
print("a hybrid event has somewhere to turn up, and must stay on the map")
HYBRID = [
    ("Sunday Sangha Night & Community Gathering: Online and In-Person",
     "Join us in the hall or on Zoom."),
    ("SUNDAY EVENING SERVICES", "Services are held in person and on Zoom each week."),
    ("Meditation + \"Teacher's Corner\" Dharma Learning (online & in-person)",
     "A Zoom link is sent to everyone registered."),
    ("Peach Blossom Sangha Meetup", "We sit together in-person, with others joining on Zoom."),
    ("Monthly Talk", "Hybrid: come to the venue or join the Zoom call."),
]
for title, desc in HYBRID:
    check(f"  {title[:52]}", to_event(node(title=title, description=desc)) is None, False)

print()
print("...and silence is never evidence. Most listings never say how you attend")
for title, desc in [("Sunday Social", "Come along, all welcome."),
                    ("Board Game Night", ""),
                    ("Book Club", "We meet at the back of the cafe.")]:
    check(f"  {title}", to_event(node(title=title, description=desc)) is None, False)

print()
print("the two phrases kept OUT of the rule, and why")
# A Les Mills VIRTUAL class is held in a real studio with the instructor on a
# screen, and OpenActive leisure centres are the biggest block of rows on the
# map — 393 of the 2,000 sampled are book.everyoneactive.com alone.
check("a 'Virtual' gym class is a real bookable session in a real studio",
      looks_online_only("R P M Virtual", "45 minutes on the bike."), False)
check("...including when the title spells it out",
      looks_online_only("Virtual Class: Body Balance", "Studio 2, level 1."), False)
# Measured 0 for 2: both rows carrying "Zoom link" are hybrid.
check("a published Zoom link is usually a room that also streams",
      looks_online_only("Weekly Meeting", "A Zoom link goes out on Friday."), False)
check("...but an explicit 'on Zoom' still counts",
      looks_online_only("Weekly Meeting", "We meet on Zoom every Friday."), True)

print()
print("a Plus Code is a dropped pin, not the name of a place")
for s in ("JP7Q+33 Mercer Island", "87G8+QF New York", "6W8X+GQ Frayser"):
    check(f"  {s!r} is a Plus Code", looks_like_plus_code(s), True)
for s in ("2800 Torrey Pines Scenic Dr", "The Royal Room", "Cafe 8+8", "Studio A+",
          "Seattle Center", ""):
    check(f"  {s!r} is not", looks_like_plus_code(s), False)

print()
print("  BOTH boxes, and that is the load-bearing part")
check("name and address are the same machine string -> no venue at all",
      venue_is_only_a_plus_code("JP7Q+33 Mercer Island", "JP7Q+33 Mercer Island"), True)
# Large parts of the world have no street addressing, and a Plus Code is the
# honest ADDRESS there. The venue is still called something.
check("a real venue with a Plus Code address is untouched",
      venue_is_only_a_plus_code("Kigali Convention Centre", "FW5M+2R Kigali"), False)
check("a Plus Code name with a real street address is untouched too",
      venue_is_only_a_plus_code("JP7Q+33", "2800 Torrey Pines Scenic Dr"), False)
check("a venue with no address at all is not condemned by the missing half",
      venue_is_only_a_plus_code("The Royal Room", None), False)

print()
print("a venue that is only the city, on the city's own point, is not a place")
# Live 2026-10-23: 24 Meetup rows named for their city (or "wird noch bekannt
# gegeben") sat on Meetup's point for it, Berlin 52.52,13.405 x6. The point is
# what decides: 5 rows named for their city carry a pin of their own and stay.
BERLIN, PARIS, MEXICO, CHICAGO = (52.52, 13.405), (48.8566, 2.3522), (19.4326, -99.1332), \
    (41.8781, -87.6298)
DATING = node(title="Berlins großes Ü35 Speed Dating Event",
              venue={"name": "Berlin", "address": None, "city": "Berlin",
                     "lat": 52.520008, "lon": 13.404954})
check("Berlin speed dating on Berlin's own point is refused",
      to_event(DATING, centre=BERLIN), None)
check("  ...and so is 'wird noch bekannt gegeben' on it",
      to_event(node(venue={"name": "wird noch bekannt gegeben", "address": "Zentrum",
                           "city": "Berlin", "lat": 52.520008, "lon": 13.404954}),
               centre=BERLIN), None)
check("  ...and Meetup's Paris point, 121 m from the sweep's",
      to_event(node(venue={"name": "Paris", "address": "Paris, France", "city": "Paris",
                           "lat": 48.857547, "lon": 2.351376}), centre=PARIS), None)
# The address is not the test: a hike 40 minutes out still names itself there.
check("  ...and a hike whose address is prose about where it really is",
      to_event(node(title="Plenty Gorge",
                    venue={"name": "Melbourne", "city": "Melbourne",
                           "address": "**Location:** Plenty Gorge (Approximately 40 minutes from Melbourne)",
                           "lat": -37.81363, "lon": 144.96306}), centre=(-37.8136, 144.9631)), None)
check("'Paris' on a pin of its own (the Coulée Verte, 1.5 km out) is kept",
      to_event(node(venue={"name": "Paris", "address": "Paris, France", "city": "Paris",
                           "lat": 48.8457, "lon": 2.3648}), centre=PARIS) is None, False)
check("'Mexico City' on C. Río Lerma is kept",
      to_event(node(venue={"name": "Mexico City", "address": "C. Río Lerma 156, Cuauhtémoc",
                           "city": "Mexico City", "lat": 19.431648, "lon": -99.16334}),
               centre=MEXICO) is None, False)
check("'TBD - Chicago' is more than a TBA phrase, on a pin 703 m out: kept",
      to_event(node(venue={"name": "TBD - Chicago", "city": "Chicago",
                           "lat": 41.88425, "lon": -87.63245}), centre=CHICAGO) is None, False)
check("'Melbourne CBD' says more than the city: kept",
      to_event(node(venue={"name": "Melbourne CBD", "city": "Melbourne",
                           "lat": -37.81361, "lon": 144.96306}), centre=(-37.8136, 144.9631)) is None,
      False)
# Every Meetup leg writes ONE store, and 24 of the 261 centres lie inside another
# centre's sweep: the pin is tested against every centre, not only the asker's.
AMSTERDAM, UTRECHT, BALTIMORE, DC = (52.3676, 4.9041), (52.0907, 5.1214), \
    (39.2904, -76.6122), (38.9072, -77.0369)
AMS_POINT = node(title="Amsterdam Casual Coffee Club", id="ams",
                 venue={"name": "Amsterdam", "address": None, "city": "Amsterdam",
                        "lat": 52.367573, "lon": 4.904139})
check("Amsterdam's own point met by Utrecht's sweep (34 km away) is refused too",
      to_event(AMS_POINT, centre=UTRECHT), None)
check("  ...and Baltimore's met by DC's 100 mi sweep",
      to_event(node(venue={"name": "Baltimore", "address": None, "city": "Baltimore",
                           "lat": 39.2905, "lon": -76.6121}), centre=DC), None)
check("  ...and Berlin's by a caller that names no centre at all",
      to_event(DATING), None)
check("a bare city that is nobody's sweep centre cannot be told from a pin: kept",
      to_event(node(venue={"name": "Amersfoort", "address": None, "city": "Amersfoort",
                           "lat": 52.1561, "lon": 5.3878}), centre=UTRECHT) is None, False)
# This refusal is newer than the rows already stored on city points, and an
# upsert cannot delete: a cancelled one must still reach its tombstone.
_nev, _why = MEETUP.to_record(dict(DATING, status="CANCELLED"), centre=BERLIN)
check("a CANCELLED row on the city point is a tombstone under the key it was stored by",
      (_nev is not None and _nev.fingerprint == MEETUP.make_fingerprint(
          DATING["title"], DATING["dateTime"][:10], "Berlin"), _why),
      (True, "status:CANCELLED"))
_centres = MEETUP.sweep_centres()
check("the centres are both legs' files: metros_us.txt and metros_global.json",
      all(p in _centres for p in (BALTIMORE, DC, (47.6062, -122.3321), AMSTERDAM, UTRECHT, BERLIN)),
      True)
check("  ...and a missing file adds none, without stopping the import",
      MEETUP.sweep_centres("/nonexistent/metros_us.txt", "/nonexistent/metros_global.json"), ())


class _Resp:
    status_code, text = 200, ""

    def __init__(self, body):
        self.body = body

    def json(self):
        return self.body


class _Session:
    def __init__(self, body):
        self.body = body

    def post(self, *_a, **_k):
        return _Resp(self.body)


class _Store:
    def __init__(self):
        self.rows, self.tombstones = [], []

    def upsert(self, ev):
        self.rows.append(ev.source_id)

    def cancel(self, ev, why):
        self.tombstones.append(ev.source_id)
        return "cancelled"


MEETUP.time.sleep = lambda *_a, **_k: None
_store, _out = _Store(), io.StringIO()
_body = {"data": {"eventSearch": {"edges": [{"node": n} for n in (
    dict(DATING, id="city"), dict(DATING, id="city"), node(id="room"))]}}}
with redirect_stdout(_out):
    MEETUP.ingest(_store, _Session(_body), "", "52.52", "13.405", 25, 200, [("social", "community")], 90)
check("the sweep keeps the real room and not the city point", _store.rows, ["room"])
check("  ...and its log line counts the city once, however often the sweep met it",
      "; 1 with only the city for a venue" in _out.getvalue(), True)
_store, _out = _Store(), io.StringIO()
_body = {"data": {"eventSearch": {"edges": [{"node": n} for n in (AMS_POINT, node(id="room"))]}}}
with redirect_stdout(_out):
    MEETUP.ingest(_store, _Session(_body), "", "52.0907", "5.1214", 25, 200, [("social", "community")], 90)
check("Utrecht's sweep, meeting Amsterdam's city point, keeps only the room", _store.rows, ["room"])
check("  ...and counts the city point", "; 1 with only the city for a venue" in _out.getvalue(), True)
_store, _out = _Store(), io.StringIO()
_body = {"data": {"eventSearch": {"edges": [{"node": dict(AMS_POINT, status="CANCELLED")}]}}}
with redirect_stdout(_out):
    MEETUP.ingest(_store, _Session(_body), "", "52.3676", "4.9041", 25, 200, [("social", "community")], 90)
check("a cancelled city-point row is tombstoned by its own city's sweep, not counted as a city",
      (_store.rows, _store.tombstones, "; 0 with only the city for a venue" in _out.getvalue()),
      ([], ["ams"], True))


class _Overlap:
    def __init__(self):
        self.clock, self.sent, self.rows, self.cancellations = 0, [], [], []
        self.pages = iter([node(), node(), node(featuredEventPhoto={"standardUrl": "new.jpg"}),
                           node(status="CANCELLED"), node()])

    def post(self, *_a, **kw):
        self.sent.append((kw["json"]["variables"]["query"], round(self.clock, 2)))
        self.clock += .1
        return _Resp({"data": {"eventSearch": {"edges": [{"node": next(self.pages)}]}}})

    def upsert(self, ev):
        self.rows.append((ev.name, ev.category, ev.poster_image_url))
        ev.name = "store-local edit"
        self.clock += .45 if len(self.rows) == 2 else .1

    def cancel(self, ev, why):
        self.cancellations.append((ev.source_id, why))
        return "cancelled"

    def sleep(self, seconds):
        self.clock += seconds


_sim = _Overlap()
_timer = MEETUP.time
_sim.monotonic = lambda: _sim.clock
_log = io.StringIO()
try:
    MEETUP.time = _sim
    with redirect_stdout(_log):
        MEETUP.ingest(_sim, _sim, "", "47.6", "-122.3", 25, 200,
                      [(k, k) for k in ("community", "music", "food", "kids", "arts")], 90)
finally:
    MEETUP.time = _timer
check("all keywords run in order, waiting at least 300ms after each response even with slow work",
      _sim.sent, [("community", 0), ("music", .4), ("food", .95), ("kids", 1.35), ("arts", 1.75)])
check("repeated results preserve each keyword and newer poster, edits stay local to the store",
      _sim.rows, [("Sunday Social", category, poster) for category, poster in
                  [("community", None), ("music", None), ("food", "new.jpg"), ("arts", None)]])
check("a cancellation and reinstatement are both processed, only one response was identical",
      (_sim.cancellations, "1 exact repeats reused" in _log.getvalue()), ([("1", "status:CANCELLED")], True))

print()
print("the retire pass and the ingest must never disagree")
# An upsert cannot delete, so refusing these at the boundary leaves every row
# already written exactly where it is — mapsee_retire_online_events is the other
# half, and it decides with the SAME predicate over the stored row. If these two
# ever drift, the backfill either misses rows the ingest refuses or hides rows it
# would happily write.
from mapsee_retire_online_events import should_retire   # noqa: E402

STORED = [
    # (title, stored description as the sync assembled it, want_hidden)
    ("Seattle Gay Online Speed Dating",
     "💕 Seattle Gay Virtual Speed Dating on Zoom Join from home and meet real singles.\n\n"
     "📍 JP7Q+33 Mercer Island, Seattle, WA 98101\n\n"
     "Tickets / info: https://www.meetup.com/rainbow-singles-alliance/events/316277698/", True),
    ("Sunday Sangha Night & Community Gathering: Online and In-Person",
     "Join us in the hall or on Zoom.\n\n📍 1 Main St\n\nTickets / info: https://x.test/e", False),
    ("Farmers Market", "Every Saturday, rain or shine.\n\n📍 1 Main St", False),
    # OpenActive's own wording, on its own rows (the CC-BY line): Our Parks Live.
    ("RISE & SHINE LIVE YOGA",
     "Free to attend.\n\nThis live online session is only available through Our Parks Plus.\n\n"
     "Session data published by Our Parks via OpenActive, licensed CC-BY 4.0.", True),
    ("Run Club",
     "Free to attend.\n\nJoin us in person in the park, or catch the live online session from home.\n\n"
     "Session data published by Our Parks via OpenActive, licensed CC-BY 4.0.", False),
    ("Library Coding Club",
     "Bring a laptop: tonight's online class is in the library's own room, sorry, workshop.\n\n"
     "📍 1 Main St", False),
]
for title, desc, want in STORED:
    check(f"  {title[:52]}", should_retire({"title": title, "description": desc}), want)
# The generated lines the sync appends carry no Zoom vocabulary, which is why
# should_retire does not have to strip them. Pin that, or a future line that
# does would silently start hiding rows.
check("  the sync's own appended lines are not evidence of anything",
      should_retire({"title": "Book Club",
                     "description": "📍 1 Main St\n\nTickets / info: https://www.meetup.com/"
                                    "zoom-virtual-online-meetup-group/events/1\n\n"
                                    "🔎 More on this show: https://www.google.com/search?q=zoom"}),
      False)

print()
if FAILS:
    print(f"{len(FAILS)} FAILED: " + "; ".join(FAILS))
    sys.exit(1)
print("all meetup placement checks passed")
