"""Source-specific ICS location and timezone corrections."""
import json
import tempfile
from types import SimpleNamespace
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch

import mapsee_ingest_ics as ICS
from mapsee_ingest import make_fingerprint


class Store:
    def __init__(self):
        self.rows = []

    def upsert(self, event):
        self.rows.append(event)
        return event.source_id


FIXTURE = "\r\n".join((
    "BEGIN:VCALENDAR",
    "BEGIN:VEVENT",
    "UID:ponce-oct10",
    "SUMMARY:City Winery Tour + Tasting",
    "DTSTART;TZID=UTC:20261010T150000",
    "DTEND;TZID=UTC:20261010T170000",
    "LOCATION:City Winery",
    "END:VEVENT",
    "BEGIN:VEVENT",
    "UID:ponce-other-title",
    "SUMMARY:City Winery Happy Hour",
    "DTSTART;TZID=UTC:20261012T150000",
    "LOCATION:City Winery",
    "END:VEVENT",
    "BEGIN:VEVENT",
    "UID:ponce-other-location",
    "SUMMARY:City Winery Tour + Tasting",
    "DTSTART;TZID=UTC:20261012T150000",
    "LOCATION:Citizen Supply",
    "END:VEVENT",
    "BEGIN:VEVENT",
    "UID:ponce-utc-z",
    "SUMMARY:City Winery Tour + Tasting",
    "DTSTART:20261013T150000Z",
    "LOCATION:City Winery",
    "END:VEVENT",
    "BEGIN:VEVENT",
    "UID:ponce-all-day",
    "SUMMARY:City Winery Tour + Tasting",
    "DTSTART;VALUE=DATE:20261014",
    "LOCATION:City Winery",
    "END:VEVENT",
    "END:VCALENDAR",
    "",
))

config = json.loads((Path(__file__).parent / "ics_sources.json").read_text(encoding="utf-8"))
source = next(s for s in config if s["name"] == "Ponce City Market Events (Atlanta)")
geocode_calls = []


class AuditClock(datetime):
    @classmethod
    def now(cls, tz=None):
        fixed = datetime(2026, 10, 2, 12, tzinfo=timezone.utc)
        return fixed.astimezone(tz) if tz else fixed.replace(tzinfo=None)


def fake_geocoder(_session, _suffix):
    def geocode(location):
        geocode_calls.append(location)
        return 40.0, -80.0
    return geocode


with patch.object(ICS, "_fetch_ics", return_value=(FIXTURE, "200")), \
     patch.object(ICS, "datetime", AuditClock), \
     patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
    store = Store()
    kept = ICS.ingest_ics(store, None, source)

assert kept == 5, kept
target = next(row for row in store.rows if row.source_id == "ponce-oct10")
assert (target.start_local, target.start_utc, target.end_local, target.end_utc) == (
    "2026-10-10T15:00:00-04:00", "2026-10-10T19:00:00Z",
    "2026-10-10T17:00:00-04:00", "2026-10-10T21:00:00Z",
), (target.start_local, target.start_utc, target.end_local, target.end_utc)
assert target.source_id == "ponce-oct10"
assert target.fingerprint == make_fingerprint("City Winery Tour + Tasting", "2026-10-10", "City Winery")
assert (target.venue_name, target.address, target.city, target.region, target.postal_code,
        target.country, target.latitude, target.longitude) == (
    "City Winery Atlanta", "650 North Avenue NE", "Atlanta", "GA", "30308", "US",
    33.7716908, -84.3668292,
)
assert target.source_details == {"organizer": {
    "type": "Organization", "name": "City Winery Atlanta",
    "url": "https://citywinery.com/pages/locations/atlanta",
}}
assert geocode_calls == ["Citizen Supply"], geocode_calls

by_id = {row.source_id: row for row in store.rows}
assert by_id["ponce-other-title"].start_utc == "2026-10-12T15:00:00Z"
assert by_id["ponce-other-location"].start_utc == "2026-10-12T15:00:00Z"
assert by_id["ponce-utc-z"].start_utc == "2026-10-13T15:00:00Z"
assert by_id["ponce-all-day"].start_local == "2026-10-14"
assert by_id["ponce-all-day"].start_utc is None

# The same event outside the configured Ponce source keeps its published UTC time.
other_source = {"name": "unrelated", "url": "https://example.test/calendar.ics"}
with patch.object(ICS, "_fetch_ics", return_value=(FIXTURE.split("BEGIN:VEVENT", 2)[0] +
        "BEGIN:VEVENT\r\nUID:other-source\r\nSUMMARY:City Winery Tour + Tasting\r\n"
        "DTSTART;TZID=UTC:20261010T150000\r\nLOCATION:City Winery\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n", "200")), \
     patch.object(ICS, "datetime", AuditClock), \
     patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
    unrelated_store = Store()
    assert ICS.ingest_ics(unrelated_store, None, other_source) == 1
unrelated = unrelated_store.rows[0]
assert unrelated.start_utc == "2026-10-10T15:00:00Z"
assert unrelated.source_details is None

with patch.object(ICS, "_fetch_ics", return_value=(FIXTURE.replace("UID:ponce-oct10\r\n", ""), "200")), \
     patch.object(ICS, "datetime", AuditClock), \
     patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
    missing_uid = Store()
    ICS.ingest_ics(missing_uid, None, source)
assert missing_uid.rows[0].source_id == target.fingerprint

# utc_is_wall_clock: a feed that stamps its local wall clock as UTC (Nottingham
# Carers Hub's TZID=UTC, osmcal.org's Z) is read as floating local time, which
# the sync zones from the row's coordinates. Same date, so the same identity.
WALL = "\r\n".join((
    "BEGIN:VCALENDAR",
    "BEGIN:VEVENT", "UID:wall-tzid-utc", "SUMMARY:Quilting & Textile Group",
    "DTSTART;TZID=UTC:20261005T130000", "DTEND;TZID=UTC:20261005T150000",
    "LOCATION:Nottingham Women's Centre", "END:VEVENT",
    "BEGIN:VEVENT", "UID:wall-z", "SUMMARY:Hamburger Mappertreffen",
    "DTSTART:20261013T190000Z", "LOCATION:Variable, Karolinenstrasse 23", "END:VEVENT",
    "BEGIN:VEVENT", "UID:wall-real-zone", "SUMMARY:State of the Map Asia",
    "DTSTART;TZID=Asia/Tokyo:20261006T100000", "LOCATION:Tokyo", "END:VEVENT",
    "BEGIN:VEVENT", "UID:wall-date", "SUMMARY:Open day",
    "DTSTART;VALUE=DATE:20261007", "LOCATION:Somewhere", "END:VEVENT",
    "END:VCALENDAR", "",
))


def ingest_wall(src):
    with patch.object(ICS, "_fetch_ics", return_value=(WALL, "200")), \
         patch.object(ICS, "datetime", AuditClock), \
         patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
        s = Store()
        assert ICS.ingest_ics(s, None, src) == 4
    return {row.source_id: row for row in s.rows}


with patch.object(ICS, "_location", wraps=ICS._location) as locations, \
     patch.object(ICS, "_datetime_override", side_effect=AssertionError("no clock rules")):
    plain = ingest_wall({"name": "wall plain", "url": "https://example.test/wall.ics"})
    assert locations.call_count == 4
wall = ingest_wall({"name": "wall flagged", "url": "https://example.test/wall.ics",
                    "utc_is_wall_clock": True})
assert (plain["wall-tzid-utc"].start_utc, plain["wall-z"].start_utc) == (
    "2026-10-05T13:00:00Z", "2026-10-13T19:00:00Z")          # unflagged: unchanged
row = wall["wall-tzid-utc"]
assert (row.start_local, row.start_utc, row.end_local, row.end_utc) == (
    "2026-10-05T13:00:00", None, "2026-10-05T15:00:00", None), (
    row.start_local, row.start_utc, row.end_local, row.end_utc)
assert (wall["wall-z"].start_local, wall["wall-z"].start_utc) == ("2026-10-13T19:00:00", None)
assert wall["wall-real-zone"].start_utc == plain["wall-real-zone"].start_utc == "2026-10-06T01:00:00Z"
assert wall["wall-date"].start_local == "2026-10-07" and wall["wall-date"].start_utc is None
for uid in plain:
    assert wall[uid].fingerprint == plain[uid].fingerprint, uid  # identity does not move

# wall_clock_tzids: a platform's default zone over a group's own wall clock
# (Restarters' Europe/London on Repair Café Waremme, in Belgium). Only the named
# zone is read as floating; a real zone and a Z stamp keep their meaning.
DEFAULT_ZONE = "\r\n".join((
    "BEGIN:VCALENDAR",
    "BEGIN:VEVENT", "UID:waremme", "SUMMARY:Repair Café Waremme",
    "DTSTART;TZID=Europe/London:20261024T093000", "DTEND;TZID=Europe/London:20261024T123000",
    "LOCATION:Rue de Grand-Axhe 45, 4300 Waremme, Belgique", "END:VEVENT",
    "BEGIN:VEVENT", "UID:jette", "SUMMARY:Repair Café Jette",
    "DTSTART;TZID=Europe/Brussels:20261024T140000", "LOCATION:Jette", "END:VEVENT",
    "BEGIN:VEVENT", "UID:z", "SUMMARY:Online upload day",
    "DTSTART:20261025T100000Z", "LOCATION:Namur", "END:VEVENT",
    "END:VCALENDAR", "",
))
with patch.object(ICS, "_fetch_ics", return_value=(DEFAULT_ZONE, "200")), \
     patch.object(ICS, "datetime", AuditClock), \
     patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
    s = Store()
    assert ICS.ingest_ics(s, None, {"name": "restarters be", "url": "https://example.test/be.ics",
                                    "wall_clock_tzids": ["Europe/London"]}) == 3
zoned = {row.source_id: row for row in s.rows}
assert (zoned["waremme"].start_local, zoned["waremme"].start_utc, zoned["waremme"].end_local) == (
    "2026-10-24T09:30:00", None, "2026-10-24T12:30:00"), zoned["waremme"].start_local
assert zoned["jette"].start_utc == "2026-10-24T12:00:00Z"            # a real zone is kept
assert zoned["z"].start_utc == "2026-10-25T10:00:00Z"                # Z is UTC unless utc_is_wall_clock

# Communico's exact Norman Mayer room LOCATION gets its published postal
# address and uses the known branch pin, while wall-clock times and event
# identity remain as supplied. The same rule applies across titles at this room;
# another library branch remains untouched.
NEW_ORLEANS = "\r\n".join((
    "BEGIN:VCALENDAR",
    "BEGIN:VEVENT", "UID:storytime-oct13", "SUMMARY:Storytime",
    "DTSTART;TZID=America/Chicago:20261013T103000",
    "DTEND;TZID=America/Chicago:20261013T113000",
    "LOCATION:Norman Mayer Library - Children's Area",
    "GEO:29.997569;-90.0615029", "END:VEVENT",
    "BEGIN:VEVENT", "SUMMARY:Toddler Play",
    "DTSTART;TZID=America/Chicago:20261020T103000",
    "LOCATION:Norman Mayer Library - Children's Area",
    "GEO:29.997569;-90.0615029", "END:VEVENT",
    "BEGIN:VEVENT", "UID:other-branch", "SUMMARY:Storytime",
    "DTSTART;TZID=America/Chicago:20261013T103000",
    "LOCATION:Algiers Regional Library - Children's Area",
    "GEO:29.949;-90.066", "END:VEVENT",
    "END:VCALENDAR", "",
))
new_orleans_source = next(s for s in config if s["name"].startswith("New Orleans Public Library - East ") and "Norman Mayer" in s["name"])
geocode_calls.clear()
with patch.object(ICS, "_fetch_ics", return_value=(NEW_ORLEANS, "200")), \
     patch.object(ICS, "datetime", AuditClock), \
     patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
    store = Store()
    assert ICS.ingest_ics(store, None, new_orleans_source) == 3
new_orleans = {row.source_id: row for row in store.rows}
storytime = new_orleans["storytime-oct13"]
storytime_location = "Norman Mayer Library - Children's Area"
assert storytime.source_id == "storytime-oct13"
assert (storytime.start_local, storytime.start_utc, storytime.end_local, storytime.end_utc) == (
    "2026-10-13T10:30:00-05:00", "2026-10-13T15:30:00Z",
    "2026-10-13T11:30:00-05:00", "2026-10-13T16:30:00Z",
), (storytime.start_local, storytime.start_utc, storytime.end_local, storytime.end_utc)
assert storytime.fingerprint == make_fingerprint("Storytime", "2026-10-13", storytime_location)
assert (storytime.venue_name, storytime.address, storytime.city, storytime.region,
        storytime.postal_code, storytime.country, storytime.latitude, storytime.longitude) == (
    storytime_location, "3001 Gentilly Boulevard", "New Orleans", "LA", "70122", "US",
    29.997569, -90.0615029,
)
assert storytime.source_details is None
toddler = new_orleans[make_fingerprint("Toddler Play", "2026-10-20", storytime_location)]
assert (toddler.address, toddler.city, toddler.region, toddler.postal_code,
        toddler.latitude, toddler.longitude) == (
    "3001 Gentilly Boulevard", "New Orleans", "LA", "70122", 29.997569, -90.0615029,
)
other_branch = new_orleans["other-branch"]
assert (other_branch.venue_name, other_branch.address, other_branch.city,
        other_branch.region, other_branch.postal_code, other_branch.latitude,
        other_branch.longitude) == (
    "Algiers Regional Library - Children's Area", None, None, None, None, 29.949, -90.066,
)
assert geocode_calls == [], geocode_calls

# Seattle City Calendar carries the city's governance sessions beside its
# programme: about 142 of 461 future VEVENTs on 2026-10-23, 7 of the 11 seen on
# the map zero-length 'Select Budget Committee' rows. skip_title plus the civic
# rules (switched on by its civic: _found) refuse them; the programme stays.
import re
seattle = [s for s in json.loads(Path("ics_sources.json").read_text(encoding="utf-8"))
           if s.get("name") == "Seattle City Calendar"]
assert len(seattle) == 1, seattle
seattle = seattle[0]
assert str(seattle.get("_found", "")).startswith("civic:"), seattle.get("_found")
seattle_skip = re.compile(seattle["skip_title"], re.I)

def seattle_refuses(title):
    return bool(seattle_skip.search(title) or ICS.CIVIC_TITLE_RX.search(title)
                or ICS.CIVIC_HOLIDAY_RX.match(title.strip()))

for title in ("Select Budget Committee", "Council Briefing", "Seattle Transit Advisory Board",
              "Construction Codes Advisory Board", "Landmarks Preservation Board"):
    assert seattle_refuses(title), title
for title in ("Waterfront Park Firepit Socials", "Green Lake Litter Patrol",
              "Dia de los Muertos Celebration", "Family Movie Night"):
    assert not seattle_refuses(title), title

# Public shopping occupies only the middle of this collection window.
def seattle_swap(start="090000", end="140000", uid="215018795", activity="93642"):
    fixture = f"""BEGIN:VCALENDAR
BEGIN:VEVENT
UID:http://uid.trumba.com/event/{uid}
SUMMARY:Tot &amp\\; Babies Clothing Swap
DTSTART;TZID=America/Los_Angeles:20270327T{start}
DTEND;TZID=America/Los_Angeles:20270327T{end}
LOCATION:Meadowbrook Community Center
GEO:47.7057159;-122.2916598
URL:https://anc.apm.activecommunities.com/seattle/activity/search/detail/{activity}?onlineSiteId=0&from_original_cui=true
END:VEVENT
END:VCALENDAR"""
    with patch.object(ICS, "_fetch_ics", return_value=(fixture, "200")), \
         patch.object(ICS, "datetime", AuditClock), \
         patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
        rows = Store()
        ICS.ingest_ics(rows, None, dict(seattle, within_days=210))
        return rows.rows[0]


swap = seattle_swap()
assert (swap.start_utc, swap.end_utc) == ("2027-03-27T18:30:00Z", "2027-03-27T20:30:00Z")
assert "before 11 am" in swap.description
assert swap.admission_checked and swap.source_details["free"]
assert swap.description.startswith("Free to attend.")  # public offer filter reads prose
assert swap.fingerprint == "30983c51baa64a5b979f22b50ddaddaf27836c83"
for other in (seattle_swap(uid="123"), seattle_swap(activity="123"), seattle_swap(end="143000")):
    assert other.start_utc == "2027-03-27T16:00:00Z"
    assert not other.description
assert seattle_swap(start="100000").start_utc == "2027-03-27T17:00:00Z"

# Capitol Heights' calendar and registration form agree on hours the ICS omits.
town = next(s for s in config if "capitolheightsmd.gov" in s["url"])
coat = """BEGIN:VCALENDAR
BEGIN:VEVENT
UID:5162
SUMMARY:5th Annual Winter Coat Giveaway
DTSTART;VALUE=DATE:20270109
DTEND;VALUE=DATE:20270109
LOCATION:Fairmount Heights Municipal Building - 6100 Jost Street  Fairmount Heights MD 20743
DESCRIPTION:Register: www.tinyurl.com/coatgiveawaych https://www.capitolheightsmd.gov/calendar.aspx?EID=5162
URL:/common/modules/iCalendar/iCalendar.aspx?feed=calendar&catID=33
END:VEVENT
END:VCALENDAR
"""


def town_event(body, src=town, cancelled=False):
    with patch.object(ICS, "_fetch_ics", return_value=(body, "200")), \
         patch.object(ICS, "datetime", AuditClock), \
         patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
        store = Store()
        store.cancel = lambda event, reason: store.rows.append(event) or "cancelled"
        count = ICS.ingest_ics(store, None, src)
        assert count == (0 if cancelled else 1)
        event, = store.rows
        return event


giveaway = town_event(coat)
plain = town_event(coat, dict(town, date_only_details={}))
assert plain.start_local == "2027-01-09" and not plain.source_details
assert giveaway.fingerprint == plain.fingerprint == "cbf4a7712f51cae43420030f54534f88f4180c84"
assert (giveaway.start_utc, giveaway.end_utc) == ("2027-01-09T19:00:00Z", "2027-01-09T21:00:00Z")
assert giveaway.source_details["free"] and giveaway.source_details["offer"]["price"] == "0"
assert giveaway.admission_checked and "January 6" in giveaway.description
for revised in (coat.replace("UID:5162", "UID:5172"), coat.replace("20270109", "20270110"),
                coat.replace("Register:", "New price:"), coat.replace("Municipal Building", "Library"),
                coat.replace("DTEND;VALUE=DATE:20270109", "DTEND;VALUE=DATE:20270111")):
    changed = town_event(revised)
    assert not changed.source_details and not changed.start_utc and "January 6" not in changed.description
timed = town_event(coat.replace(";VALUE=DATE:20270109", ":20270109T220000Z", 1)
                   .replace(";VALUE=DATE:20270109", ":20270109T230000Z"))
assert timed.start_utc == "2027-01-09T22:00:00Z" and timed.source_details == {}
off = town_event(coat.replace("UID:5162", "UID:5162\nSTATUS:CANCELLED"), cancelled=True)
assert off.fingerprint == giveaway.fingerprint and off.source_details is None

# LibCal lists every open date with an exclusive next-day DTEND. The same
# branch also publishes timed workshops. Never manufacture missing days.
branch = next(s for s in config if s["url"].endswith("cid=6524&cam=3445"))


class WinterClock(datetime):
    @classmethod
    def now(cls, tz=None):
        now = datetime(2026, 12, 24, 17, tzinfo=timezone.utc)
        return now.astimezone(tz) if tz else now.replace(tzinfo=None)


def drop_in(start="20261231", end="20270101", title="Free Jigsaw Puzzle Exchange!",
            location="John Marshall Library", timed=False, cancelled=False):
    suffix = "" if timed else ";VALUE=DATE"
    body = "\n".join(("BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:LibCal-6524-18106280",
                      "SUMMARY:" + title, "LOCATION:" + location,
                      f"DTSTART{suffix}:{start}", f"DTEND{suffix}:{end}",
                      "STATUS:CANCELLED" if cancelled else "STATUS:CONFIRMED",
                      "URL:https://librarycalendar.fairfaxcounty.gov/event/18106280",
                      "END:VEVENT", "END:VCALENDAR", ""))
    with patch.object(ICS, "_fetch_ics", return_value=(body, "200")), \
         patch.object(ICS, "datetime", WinterClock), \
         patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
        store = Store()
        store.cancel = lambda event, reason: store.rows.append(event) or "cancelled"
        assert ICS.ingest_ics(store, None, branch) == (0 if cancelled else 1)
        event, = store.rows
        return event


eve = drop_in()
assert (eve.start_utc, eve.end_utc) == ("2026-12-31T15:00:00Z", "2026-12-31T22:00:00Z")
assert eve.source_details == {"free": True} and eve.coords_exact
assert drop_in("20270104", "20270105").end_utc == "2027-01-05T02:00:00Z"
seeds = drop_in("20270102", "20270103", title="John Marshall Seed Library")
assert seeds.end_utc == "2027-01-02T23:00:00Z" and seeds.source_details is None
assert drop_in(cancelled=True).fingerprint == eve.fingerprint
assert drop_in("20261231T163000Z", "20261231T173000Z", timed=True).end_utc == "2026-12-31T17:30:00Z"
for other in (drop_in(title="Exhibition"), drop_in(location="Other Branch"),
              drop_in(end="20270102"), drop_in("20270103", "20270104")):
    assert other.start_utc is None and not other.source_details

# A branch program can be free even if the same feed advertises sales.
# Revisions still use the publisher's UID and can retract the admission claim.
kings = next(s for s in config if s["url"].endswith("cid=6524&cam=3446"))


def program(title="Chess Club", desc="Ages 7-13 with adult.", location="Kings Park Library", cancelled=False):
    body = "\n".join(("BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:LibCal-6524-17716592",
                      "SUMMARY:" + title, "DESCRIPTION:" + desc, "LOCATION:" + location,
                      "DTSTART:20270114T213000Z", "DTEND:20270114T223000Z",
                      "STATUS:CANCELLED" if cancelled else "STATUS:CONFIRMED",
                      "END:VEVENT", "END:VCALENDAR", ""))
    with patch.object(ICS, "_fetch_ics", return_value=(body, "200")), \
         patch.object(ICS, "datetime", WinterClock), \
         patch.object(ICS, "make_location_geocoder", return_value=lambda loc: (38.8, -77.3)):
        store = Store()
        store.cancel = lambda event, reason: store.rows.append(event) or "cancelled"
        assert ICS.ingest_ics(store, None, kings) == (0 if cancelled else 1)
        event, = store.rows
        return event


chess = program()
assert chess.admission_checked and chess.source_details == {"free": True}
assert program(location="Kings Park Meeting Room, Kings Park Library").source_details == {"free": True}
assert program(title="Book Sale").source_details is None
assert not program(location="Another library").source_details
for cue in ("New format.", "Ages 7-13 with adult. $5", "Ages 7-13 with adult. Members only."):
    revision = program(desc=cue)
    assert revision.admission_checked and revision.source_details is None
    assert revision.fingerprint == chess.fingerprint
    with tempfile.TemporaryDirectory() as folder:
        actual = ICS.EventStore(str(Path(folder) / "programs.json"))
        actual.upsert(chess)
        actual.upsert(revision)
        assert actual.records[chess.fingerprint]["source_details"] == {}
cancelled = program(cancelled=True)
assert cancelled.fingerprint == chess.fingerprint and not cancelled.admission_checked

# Herndon publishes some cancellations in SUMMARY alone. Only a matching
# local date can turn a live class into a tombstone, even on replay.
herndon = next(s for s in config if s["url"].endswith("cid=6524&cam=3444"))
with tempfile.TemporaryDirectory() as folder, patch.object(ICS, "datetime", WinterClock):
    actual = ICS.EventStore(str(Path(folder) / "classes.json"))
    for prefix in ("", "", "DEC 21 CLASS CANCELLED-", "DEC 28 CLASS CANCELLED-"):
        body = "\n".join(("BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:LibCal-6524-class",
                          "SUMMARY:" + prefix + "Intermediate French Conversation",
                          "LOCATION:Herndon Fortnightly Library", "DTSTART:20261228T213000Z",
                          "DTEND:20261228T223000Z", "END:VEVENT", "END:VCALENDAR", ""))
        with patch.object(ICS, "_fetch_ics", return_value=(body, "200")), \
             patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
            ICS.ingest_ics(actual, None, herndon)
        if not prefix:
            fingerprint, = actual.records
        if prefix.startswith("DEC 28"):
            assert not actual.records and fingerprint in actual.tombstones
        else:
            assert list(actual.records) == [fingerprint] and not actual.tombstones

takoma = next(s["drop_in_hours"] for s in config if "Takoma Park (Washington, DC)" in s["name"])


def puzzle(start, end, title="A Puzzling Swap!", location="Takoma Park Neighborhood Library -"):
    row = SimpleNamespace(name=title, venue_name=location, start_local=start, end_local=end,
                          start_utc=start, end_utc=end)
    ICS._apply_drop_in_hours(row, takoma)
    return row.start_utc, row.end_utc


jan = ("2027-01-05T05:00:00Z", "2027-01-06T04:59:00Z")
assert puzzle(*jan) == ("2027-01-05T14:00:00Z", "2027-01-06T01:00:00Z")
assert puzzle("2027-04-06T04:00:00Z", "2027-04-07T03:59:00Z") == (
    "2027-04-06T13:00:00Z", "2027-04-07T00:00:00Z")
assert puzzle(*jan, title="Another swap") == puzzle(*jan, location="Other branch") == jan
for other in (("2027-01-05T15:00:00Z", jan[1]), (jan[0], "2027-01-07T04:59:00Z"),
              (jan[0], None), ("2027-01-06T05:00:00Z", "2027-01-07T04:59:00Z"),
              ("2028-01-04T05:00:00Z", "2028-01-05T04:59:00Z")):
    assert puzzle(*other) == other

# A regional "In-Person" label alone is not a mappable venue. Avoid leaking
# the calendar's contact block when using its reviewed public meeting point.
miller = next(s for s in config if "millerlibrary.libcal.com" in s["url"])


def swap(uid="LibCal-21891-18187906", title="Kent Seed Swap & Garden Social",
         day="20270130", location="In-Person, Western Washington",
         desc="Free. Seed swap. helper@example.org. Held at the garden, 5311 S 237th Pl, Kent, WA.",
         cancelled=False):
    body = "\n".join(("BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:" + uid, "SUMMARY:" + title,
                      "LOCATION:" + location, "DESCRIPTION:" + desc, "DTSTART:" + day + "T180000Z",
                      "DTEND:" + day + "T210000Z", "STATUS:" + ("CANCELLED" if cancelled else "CONFIRMED"),
                      "END:VEVENT", "END:VCALENDAR", ""))
    store = Store()
    store.cancel = lambda event, reason: store.rows.append(event) or "cancelled"
    with patch.object(ICS, "_fetch_ics", return_value=(body, "200")), \
         patch.object(ICS, "datetime", WinterClock), \
         patch.object(ICS, "make_location_geocoder") as geocoder:
        ICS.ingest_ics(store, None, miller)
        geocoder.return_value.assert_not_called()
    return store.rows


kent, = swap()
assert kent.coords_exact and kent.city == "Kent" and "@" not in kent.description
assert kent.source_details == {"free": True} and kent.poster_image_url
assert not swap(uid="another-id") and not swap(location="In-Person, Oregon")
assert not swap(title="Different event") and not swap(desc="Moved to a new venue.")
assert not swap(day="20270131")[0].poster_image_url
assert not swap(desc="$5. Held at 5311 S 237th Pl, Kent, WA.")[0].source_details
assert swap(desc="", cancelled=True)[0].fingerprint == kent.fingerprint

great = next(s for s in config if s["url"].endswith("cid=6524&cam=3443"))
dcpl = next(s for s in config if s["name"].startswith("DC Public Library - Tenley"))
district = "Friends of the Library District-Wide Book Sale"


def library_sale(source, title, day="20270213", uid="18219527", geo=True, cancelled=False,
                 location=None):
    body = "\n".join(("BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:" + uid, "SUMMARY:" + title,
                      "LOCATION:" + (location if location is not None else
                                     "Tenley-Friendship Neighborhood Library - " if source == dcpl
                                     else "Great Falls Library"),
                      "GEO:38.9475805;-77.0799822" if geo else "DESCRIPTION:Used books",
                      f"DTSTART:{day}T150000Z", f"DTEND:{day}T190000Z",
                      "STATUS:CANCELLED" if cancelled else "STATUS:CONFIRMED",
                      "END:VEVENT", "END:VCALENDAR", ""))
    store = Store()
    store.cancel = lambda event, reason: store.rows.append(event) or "cancelled"
    with patch.object(ICS, "_fetch_ics", return_value=(body, "200")), \
         patch.object(ICS, "datetime", WinterClock), \
         patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
        ICS.ingest_ics(store, None, source)
    return store.rows


dc, = library_sale(dcpl, district)
assert dc.category == "market" and not dc.source_details
assert dc.ticket_url == "https://dclibrary.libnet.info/event/18219527"
assert dc.poster_image_url.endswith("Communico_Friends_Book_Sale.png")
assert library_sale(dcpl, district, cancelled=True)[0].fingerprint == dc.fingerprint
assert not library_sale(dcpl, district, uid="invalid") and not library_sale(dcpl, district, geo=False)
assert not library_sale(dcpl, "Friends Book Sale")
assert not library_sale(dcpl, district, day="20270313")[0].poster_image_url
assert not library_sale(dcpl, "Friends of Tenley Library Book Sale")[0].poster_image_url
east = next(s for s in config if s["name"].startswith("DC Public Library - Bellevue"))
room = "Northeast Neighborhood Library - Meeting Room 1 (15-100 Person Capacity)"
uid = "17819759"
book, = library_sale(east, "Used Book Sale", "20270206", uid, location=room)
assert book.poster_image_url.endswith("00book_sale_image.png") and book.category == "market"
assert not library_sale(east, "Used Book Sale", "20270206", uid, location="")
assert not library_sale(east, "Used Book Sale", "20270206", uid, location="Elsewhere")
assert not library_sale(east, "Used Book Sale", "20270206", "17819761", location=room)
assert not library_sale(east, "Used Book Sale", "20270207", uid, location=room)[0].poster_image_url
cancelled, = library_sale(east, "Used Book Sale", "20270206", uid, location=room, cancelled=True)
assert cancelled.fingerprint == book.fingerprint
assert not library_sale(east, "Friends of Southeast Library Book Sale", uid="17646238",
                        location="Southeast Neighborhood Library - Meeting Room")
pali = next(s for s in config if s["name"].startswith("DC Public Library - Palisades"))
assert not library_sale(pali, "Friends Book Sale", uid="16028357", location="Palisades Neighborhood Library")
spring = "Friends of the Great Falls Library Spring Book Sale"
assert library_sale(great, spring, day="20270430", geo=False)[0].category == "market"
assert not library_sale(great, spring, day="20270502", geo=False)
assert not library_sale(great, "Other sale", day="20270430", geo=False)
prefixes = [{"SUMMARY": (x, {})} for x in ("CANCELLED Spanish Chat", "CANCELED last week")]
ICS._fairfax_notices(prefixes, great["free_programs"])
assert [x["SUMMARY"][0] for x in prefixes] == ["CANCELLED - Spanish Chat", "CANCELED last week"]

# A CivicPlus feed carries just the hours and the event URL. Keep reviewed
# flyers and prices tied to this occurrence even if its title is reused.
everett = next(s for s in config if s["name"].startswith("Everett Public Library - Adult"))
seed = "\r\n".join((
    "BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:8540",
    "SUMMARY:Spring Seed Share (Main Library)",
    "DESCRIPTION:10:00 AM - 1:00 PM https://www.epls.org/calendar.aspx?EID=8540",
    "URL:/common/modules/iCalendar/iCalendar.aspx?feed=calendar&catID=26",
    "DTSTART;TZID=America/Los_Angeles:20270320T100000",
    "DTEND;TZID=America/Los_Angeles:20270320T130000",
    "LOCATION:Main Library - 2702 Hoyt Ave Everett WA 98201",
    "END:VEVENT", "END:VCALENDAR", "",
))
for fixture in (seed, seed.replace("8540", "8541"), seed.replace("T130000", "T140000"),
                seed.replace("20270320", "20270321"), seed.replace("10:00 AM", "Sold out"),
                seed.replace("Main Library - 2702 Hoyt Ave Everett WA 98201",
                             "Evergreen Branch - 9512 Evergreen Way Everett WA 98204")):
    with patch.object(ICS, "_fetch_ics", return_value=(fixture, "200")), \
            patch.object(ICS, "datetime", AuditClock), \
            patch.object(ICS, "make_location_geocoder", side_effect=fake_geocoder):
        store = Store()
        calls = len(geocode_calls)
        assert ICS.ingest_ics(store, None, everett) == 1
        assert len(geocode_calls) == calls
        event = store.rows[0]
        assert bool(event.poster_image_url) == (fixture == seed)
        assert bool((event.source_details or {}).get("free")) == (fixture == seed)
        assert ("seedlings" in event.description) == (fixture == seed)

print("ICS source overrides passed")
