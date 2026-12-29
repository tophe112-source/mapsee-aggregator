"""Can one malformed record still cost an entire Events Calendar site?

It could, and it did. The plugin's REST API is not consistent about the shape of
its own object fields, and the same site returns all three:

    "venue": {...}        105 of 109 on bicyclecolorado.org
    "venue": []             - when no venue is assigned
    "venue": [{...}]        4 of 109 - the dict, wrapped in a list
    "image": {...} | false  72 of 109 events answer the bare boolean

`ev.get("venue") or {}` handles the EMPTY list, because `[]` is falsy. That is
why this survived review: the guard looks right and is right for the common
absent case. A POPULATED list sails straight through it and raises
AttributeError on the first `.get`.

The cost is not one event. `ingest_site` had no per-record try, so the exception
unwound to the per-SITE handler in main() and the whole calendar was abandoned —
printing "FAILED: 'list' object has no attribute 'get'", which reads like the
host went down. Bicycle Colorado ingested 0 of its 105 placeable events on the
first run, and would have kept doing so silently every night.

Two things are pinned here: that every shape the plugin emits is read, and that
an unreadable record costs that record and nothing more.

Pure functions and literal payloads: no network, no store, no database.
"""
import io
import json
import os
import re
import sys
import tempfile
from copy import deepcopy
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# No check may write the shared, committed geocode_cache.json, nor count against
# a real run's budget: both paths are read once, when their modules load.
_GEO_DIR = tempfile.mkdtemp(prefix="tribe-geo-")
os.environ["GEOCODE_CACHE"] = os.path.join(_GEO_DIR, "geocode_cache.json")
os.environ["GEOCODE_BUDGET_FILE"] = os.path.join(_GEO_DIR, "geocode_budget.json")

import catalog_curate
import mapsee_ingest_tribe as T
from mapsee_supabase_sync import build_rows, to_row

fails = []

# Photon is asked only by a check that means to. The rows below the Calgary
# block (`VENUE` is rebound to it) are coordless Canadian rows with a street, so
# without this every main() run here would send them to the geocoder through
# whatever fake Session it patched in. The placement checks at the end put the
# real make_geocode back.
_REAL_MAKE_GEOCODE = T.make_geocode
patch.object(T, "make_geocode", lambda *a, **k: ((lambda q, s: None), (lambda: False))).start()


def check(label, cond, detail=""):
    print(f"{'ok  ' if cond else 'FAIL'} {label}{'' if cond else '   ' + str(detail)}")
    if not cond:
        fails.append(label)


check("markup, entities and Unicode whitespace collapse between words",
      T._clean("<p>Alpha&nbsp;\r\n&emsp;東京</p><p>Beta\x1f Gamma\t</p>") == "Alpha 東京 Beta Gamma")
check("empty markup remains absent", T._clean("<p>\t&nbsp;</p>") is None)

SITE = {"name": "test", "base_url": "https://example.org", "category": "fitness"}

VENUE = {"venue": "Valmont Bike Park", "address": "3160 Airport Rd",
         "city": "Boulder", "state": "CO", "zip": "80301",
         "country": "United States", "geo_lat": "40.0284", "geo_lng": "-105.2266"}


def row(**over):
    r = {"id": 4242, "title": "Wednesday Morning Velo",
         "start_date": "2026-08-19 06:30:00", "end_date": "2026-08-19 08:00:00",
         "timezone": "America/Denver", "url": "https://example.org/event/velo/",
         "description": "<p>Weekly group ride.</p>",
         "venue": dict(VENUE), "categories": [{"slug": "rides"}],
         "image": {"url": "https://example.org/velo.jpg"}}
    r.update(over)
    return r


# --------------------------------------------------------------------------- #
# every shape the plugin emits for `venue`
# --------------------------------------------------------------------------- #
ev = T.to_event(row(), SITE)
check("a dict venue is read", ev is not None and ev.city == "Boulder", ev and ev.city)
service_site = next(x for x in json.loads(Path("tribe_sources.json").read_bytes())["sites"]
                    if x["base_url"] == "https://seattlereconomy.org")
for text in ("Sharpening $6–$10/knife &amp; $15/scissor.", "There is a $10 per blade fee."):
    charged = T.to_event(row(cost="Free", description=text), service_site)
    check("free reservation for paid work drops the zero-price offer",
          charged.admission_checked and charged.source_details == {}
          and "$" in charged.description and "Free to attend" not in charged.description)
for text in ("Repairs are free. Suggested donation $10.", "No cost. $0/knife."):
    check("actual free repairs keep the offer",
          T.to_event(row(cost="Free", description=text), service_site).source_details["free"])
check("a dict venue's coordinates are read",
      ev is not None and ev.latitude == 40.0284, ev and ev.latitude)
reviewed = dict(SITE, exact_venue_points={"524": [40.0284, -105.2266]})
check("a reviewed directions point survives address interpolation",
      T.to_event(row(venue=dict(VENUE, id=524)), reviewed).coords_exact)
for label, venue in [("another venue", dict(VENUE, id=525)), ("no ID", VENUE),
                     ("revised point", dict(VENUE, id=524, geo_lat="40.029")),
                     ("no point", dict(VENUE, id=524, geo_lat=""))]:
    check(label + " cannot borrow the reviewed point", not T.to_event(row(venue=venue), reviewed).coords_exact)

# Admission is a separate exact-facts channel. Only an explicit universal zero
# adds free prose for 0227; absence stays absent, and source links remain intact.
free_ev = T.to_event(row(cost="Free"), dict(SITE, currency="USD"))
check("an explicit zero-cost Tribe event is marked free",
      free_ev is not None and free_ev.source_details is not None
      and free_ev.source_details.get("free") is True
      and free_ev.source_details.get("offer", {}).get("price") == "0"
      and free_ev.description.startswith("Free to attend."),
      free_ev and (free_ev.source_details, free_ev.description))
check("free classification preserves the event's selected ticket URL",
      free_ev is not None and free_ev.ticket_url == "https://example.org/event/velo/",
      free_ev and free_ev.ticket_url)
check("adding admission facts does not change the event fingerprint",
      free_ev is not None and free_ev.fingerprint == T.to_event(row(), SITE).fingerprint,
      free_ev and free_ev.fingerprint)
free_row = to_row(free_ev.as_record("now"), "fixture-host")
check("exact free facts survive the real adapter-to-row mapping",
      free_row.get("source_details") == free_ev.source_details,
      free_row.get("source_details"))
free_record = free_ev.as_record("now")
check("publisher host stays local to ownership and is not serialized as an event field",
      free_record.get("_admission_source") == {"source": "tribe", "source_id": "4242",
                                               "publisher": "example.org"}
      and "admission_publisher" not in free_record
      and "admission_publisher" not in free_row,
      (free_record.get("_admission_source"), free_record.get("admission_publisher"),
       free_row.get("admission_publisher")))
paid_ev = T.to_event(row(cost="12.50"), dict(SITE, currency="USD"))
check("a numeric Tribe cost needs the configured currency hint",
      paid_ev is not None and paid_ev.source_details is not None
      and paid_ev.source_details.get("free") is False
      and paid_ev.source_details.get("offer", {}).get("price") == "12.5"
      and paid_ev.source_details.get("offer", {}).get("currency") == "USD",
      paid_ev and paid_ev.source_details)
unknown_ev = T.to_event(row(), SITE)
check("a missing Tribe cost stays unknown, not an empty details object",
      unknown_ev is not None and unknown_ev.source_details is None, unknown_ev and unknown_ev.source_details)
member_free = T.to_event(row(cost="Free", description="Free for members only."), SITE)
check("member-only free text cannot become a universal free admission claim",
      member_free is not None and member_free.source_details == {"free": False, "restricted": True}
      and "Free to attend." not in (member_free.description or ""),
      member_free and (member_free.source_details, member_free.description))

ev = T.to_event(row(venue=[dict(VENUE)]), SITE)
check("a venue wrapped in a LIST is read, not fatal",
      ev is not None and ev.city == "Boulder", ev and ev.city)
check("the wrapped venue's coordinates survive",
      ev is not None and ev.latitude == 40.0284, ev and ev.latitude)
check("the wrapped venue's name survives",
      ev is not None and ev.venue_name == "Valmont Bike Park", ev and ev.venue_name)

ev = T.to_event(row(venue=[]), SITE)
check("an empty-list venue is absent, not fatal", ev is not None and ev.city is None,
      ev and ev.city)
ev = T.to_event(row(venue=None), SITE)
check("a null venue is absent, not fatal", ev is not None, ev)
ev = T.to_event(row(venue=["not-a-dict"]), SITE)
check("a list of non-dicts is absent, not fatal", ev is not None, ev)

# --------------------------------------------------------------------------- #
# `image` answers a bare boolean on two thirds of records
# --------------------------------------------------------------------------- #
check("image: false yields no poster rather than an exception",
      (T.to_event(row(image=False), SITE) or T).poster_image_url is None)
check("a dict image still yields its url",
      T.to_event(row(), SITE).poster_image_url == "https://example.org/velo.jpg")
check("a list-wrapped image is read too",
      T.to_event(row(image=[{"url": "https://example.org/x.jpg"}]),
                 SITE).poster_image_url == "https://example.org/x.jpg")

# --------------------------------------------------------------------------- #
# the site's own taxonomy must never crash the record or reach the database
# --------------------------------------------------------------------------- #
check("a malformed categories list does not raise",
      T.to_event(row(categories=["rides", None, {"slug": "outdoors"}]), SITE) is not None)
check("a non-list categories value does not raise",
      T.to_event(row(categories="rides"), SITE) is not None)
ev = T.to_event(row(categories=[{"slug": "outdoors"}, {"slug": "bike-maintenance"}]), SITE)
check("a slug outside mapsee's vocabulary is dropped",
      ev is not None and "bike-maintenance" not in (ev.categories or []), ev and ev.categories)
check("a slug inside it is kept as a secondary",
      ev is not None and "outdoors" in (ev.categories or []), ev and ev.categories)

bic = next(s for s in json.loads(Path("tribe_sources.json").read_text(encoding="utf-8"))["sites"]
           if s["base_url"] == "https://bangaloreinternationalcentre.org")
series = row(categories=[{"slug": "around-the-world-in-50-sundays"}])
check("BIC's children's library series reaches families while retaining Community",
      T.to_event(series, bic).category == "community" and T.to_event(series, bic).categories == ["kids"])
check("BIC's local series names have no meaning at another publisher",
      "kids" not in (T.to_event(series, SITE).categories or []))
mixed = row(categories=[{"slug": "film"}, {"slug": "performance-art"}, {"slug": "music"}])
check("recognized slugs survive and two BIC arts labels yield one Arts tag",
      T.to_event(mixed, bic).categories == ["music", "arts"])
full = row(categories=[{"slug": "art"}, {"slug": "food"}, {"slug": "music"}])
check("a local alias cannot displace either of two recognized source categories",
      T.to_event(full, bic).categories == ["food", "music"])

# --------------------------------------------------------------------------- #
# the config defaults only fill what the record left empty
# --------------------------------------------------------------------------- #
site = dict(SITE, default_city="Denver", default_region="CO", default_country="United States")
ev = T.to_event(row(venue=[]), site)
check("a defaulted region fills a venue-less record",
      ev is not None and ev.region == "CO", ev and ev.region)
ev = T.to_event(row(), site)
check("a default never overwrites what the record actually says",
      ev is not None and ev.city == "Boulder", ev and ev.city)

# --------------------------------------------------------------------------- #
# 0,0 is the Atlantic — the plugin writes it instead of null
# --------------------------------------------------------------------------- #
ev = T.to_event(row(venue=dict(VENUE, geo_lat="0", geo_lng="0")), SITE)
check("0,0 coordinates are treated as absent",
      ev is not None and ev.latitude is None and ev.longitude is None,
      ev and (ev.latitude, ev.longitude))

# --------------------------------------------------------------------------- #
# one bad record costs one record
# --------------------------------------------------------------------------- #
class _Resp:
    status_code = 200

    def __init__(self, rows):
        self._rows = rows

    def json(self):
        return {"events": self._rows, "total_pages": 1}


class _Session:
    def __init__(self, rows):
        self._rows = rows

    def get(self, *a, **k):
        return _Resp(self._rows)


class _Store:
    def __init__(self):
        self.seen = []

    def upsert(self, ev):
        self.seen.append(ev)


def ingest(store, session, site):
    """One site, the way main() runs it: the store is read before the site and
    written after it, never by the reader itself (it runs in a worker thread)."""
    events = T.ingest_site(session, site, T.site_admission_ids(store, site))
    for ev in events:
        store.upsert(ev)
    return len(events)


class _CalendarSession(_Session):
    def get(self, *a, **k):
        self.params = dict(k["params"])
        return super().get(*a, **k)


from datetime import datetime as RealDateTime, timezone as RealTimezone
clock = RealDateTime(2026, 10, 2, 0, 15, tzinfo=RealTimezone.utc)
for calendar_zone, expected_start, expected_end in (
        ("Pacific/Honolulu", "2026-10-01", "2026-10-15"),
        (None, "2026-10-02", "2026-10-16")):
    calendar_session = _CalendarSession([])
    calendar_site = dict(SITE, within_days=14, crawl_delay=0)
    if calendar_zone:
        calendar_site["timezone"] = calendar_zone
    with patch.object(T, "datetime") as mocked_clock, redirect_stdout(io.StringIO()):
        mocked_clock.now.return_value = clock
        ingest(_Store(), calendar_session, calendar_site)
    check("calendar window keeps the current publisher-local day" if calendar_zone else
          "unconfigured publishers retain the UTC window",
          calendar_session.params["start_date"] == expected_start and
          calendar_session.params["end_date"] == expected_end,
          calendar_session.params)


gate = "Gather at Funabori Station (Shinjuku Line) outside the only ticket gate"
station = dict(SITE, venue=dict(name="Funabori Station", meeting_text=gate,
                                lat=35.683857, lon=139.86414, coords_exact=True))
placed = T.to_event(row(venue=[], description="<p>" + gate.upper() + "</p>"), station)
check("empty venues require the described meeting point", placed and placed.coords_exact
      and placed.venue_name == "Funabori Station" and placed.latitude == 35.683857)
check("a different station, missing description or explicit venue cannot inherit the pin",
      T.to_event(row(venue=[], description=gate.replace("Funabori", "Myoden")), station) is None
      and T.to_event(row(venue=[], description=None), station) is None
      and T.to_event(row(description=gate), station) is None)

# `free_only` is opt-in and rejects unknown/paid/conditional rows before the
# converter can resolve a venue or apply any configured place fallback.
scoped_rows = [row(id=41, cost="Free"), row(id=42, cost=None),
               row(id=43, cost="12.50"),
               row(id=44, cost="0", description="Free for members only.")]
scope_store = _Store()
mapped_ids = []
real_to_event = T.to_event


def _spy_to_event(raw, site):
    mapped_ids.append(raw["id"])
    return real_to_event(raw, site)


scope_log = io.StringIO()
with patch.object(T, "to_event", side_effect=_spy_to_event), redirect_stdout(scope_log):
    scope_kept = ingest(scope_store, _Session(scoped_rows),
                        dict(SITE, crawl_delay=0, free_only=True, currency="USD"))
check("free_only keeps only the explicit universal-zero row",
      scope_kept == 1 and [e.source_id for e in scope_store.seen] == ["41"],
      [e.source_id for e in scope_store.seen])
check("unknown, paid and member-only rows never reach venue normalization",
      mapped_ids == [41], mapped_ids)
check("free_only reports its rejected supply",
      "3 outside explicit-free admission scope" in scope_log.getvalue(),
      scope_log.getvalue())


def persisted_free_site_refresh(updated_row, initial_overrides=None):
    """Exercise the opt-in refresh through the real JSON store and sync mapper."""
    with tempfile.TemporaryDirectory(prefix="tribe-free-refresh-") as tmp:
        path = os.path.join(tmp, "events.json")
        site = dict(SITE, crawl_delay=0, free_only=True, currency="USD")
        initial = row(id=541, start_date="2099-08-19 06:30:00", cost="Free",
                      **(initial_overrides or {}))
        store = T.EventStore(path)
        ingest(store, _Session([initial]), site)
        store.save()
        store = T.EventStore(path)
        initial_fp = next(iter(store.records))
        initial_record = deepcopy(store.records[initial_fp])

        mapped_ids = []
        real = T.to_event

        def spy(raw, config):
            mapped_ids.append(raw.get("id"))
            return real(raw, config)

        with patch.object(T, "to_event", side_effect=spy), redirect_stdout(io.StringIO()):
            kept = ingest(store, _Session([updated_row]), site)
        store.save()
        rows = build_rows(path, "fixture-host")
        refreshed = store.records[initial_fp]
        sync_row = next((item for item in rows if item["external_id"] == initial_fp), None)
        return initial_record, refreshed, sync_row, kept, mapped_ids


paid_refresh = row(id=541, start_date="2099-08-19 06:30:00", cost="12.50",
                   description="Updated publisher admission.")
old, refreshed, sync_row, kept, mapped_ids = persisted_free_site_refresh(paid_refresh)
check("free_only refreshes a persisted exact-site free source when it turns paid",
      old.get("_admission_source") == {"source": "tribe", "source_id": "541",
                                       "publisher": "example.org"}
      and kept == 1 and mapped_ids == [541]
      and refreshed.get("source_details", {}).get("free") is False
      and refreshed.get("source_details", {}).get("offer", {}).get("price") == "12.5"
      and sync_row is not None and sync_row.get("source_details", {}).get("free") is False
      and sync_row["description"].startswith("Some admission options are not free."),
      (old.get("_admission_source"), refreshed.get("source_details"), sync_row))

external_ticket = "https://tickets.example.test/checkout/541"
old, refreshed, sync_row, kept, mapped_ids = persisted_free_site_refresh(
    paid_refresh, {"website": external_ticket})
check("external ticket URL does not hide the Tribe publisher owner during paid refresh",
      old.get("sources", [{}])[0].get("url") == external_ticket
      and old.get("_admission_source", {}).get("publisher") == "example.org"
      and kept == 1 and mapped_ids == [541]
      and refreshed.get("source_details", {}).get("free") is False
      and sync_row is not None and sync_row.get("source_details", {}).get("free") is False,
      (old.get("sources"), old.get("_admission_source"), refreshed.get("source_details")))

unknown_refresh = row(id=541, start_date="2099-08-19 06:30:00", cost=None,
                      description="Publisher no longer lists admission.")
old, refreshed, sync_row, kept, mapped_ids = persisted_free_site_refresh(unknown_refresh)
check("free_only refreshes a persisted exact-site free source when price becomes unknown",
      kept == 1 and mapped_ids == [541]
      and refreshed.get("source_details") == {}
      and refreshed.get("description") == "Publisher no longer lists admission."
      and sync_row is not None and sync_row.get("source_details") is None
      and "Free to attend." not in sync_row["description"],
      (refreshed.get("source_details"), refreshed.get("description"), sync_row))

old, refreshed, sync_row, kept, mapped_ids = persisted_free_site_refresh(
    unknown_refresh, {"website": external_ticket})
check("external ticket URL does not hide the Tribe publisher owner during unknown refresh",
      old.get("sources", [{}])[0].get("url") == external_ticket
      and old.get("_admission_source", {}).get("publisher") == "example.org"
      and kept == 1 and mapped_ids == [541]
      and refreshed.get("source_details") == {}
      and sync_row is not None and sync_row.get("source_details") is None
      and "Free to attend." not in sync_row["description"],
      (old.get("sources"), old.get("_admission_source"), refreshed.get("source_details")))

# Some legacy rows have publisher provenance on the source ref but no separate
# admission owner. That ref is enough to refresh an external-ticket event.
with tempfile.TemporaryDirectory(prefix="tribe-ownerless-admission-refresh-") as tmp:
    path = os.path.join(tmp, "events.json")
    site = dict(SITE, crawl_delay=0, free_only=True, currency="USD")
    raw_free = row(id=547, start_date="2099-08-19 06:30:00", cost="Free",
                   website=external_ticket)
    store = T.EventStore(path)
    ingest(store, _Session([raw_free]), site)
    fp = next(iter(store.records))
    del store.records[fp]["_admission_source"]
    store.save()
    store = T.EventStore(path)
    raw_unknown = row(id=547, start_date="2099-08-19 06:30:00", cost=None,
                      website=external_ticket,
                      description="Publisher no longer lists admission.")
    mapped = []
    real = T.to_event

    def ownerless_spy(raw, config):
        mapped.append(raw.get("id"))
        return real(raw, config)

    with patch.object(T, "to_event", side_effect=ownerless_spy), redirect_stdout(io.StringIO()):
        ingest(store, _Session([raw_unknown]), site)
    ownerless_record = store.records[fp]
check("legacy source-ref publisher refreshes ownerless free facts behind external ticket URLs",
      mapped == [547]
      and ownerless_record.get("source_details") == {}
      and ownerless_record.get("description") == "Publisher no longer lists admission."
      and ownerless_record.get("_admission_source", {}).get("publisher") == "example.org",
      (mapped, ownerless_record.get("source_details"), ownerless_record.get("description"),
       ownerless_record.get("_admission_source")))

# Tribe numeric IDs collide across installations. A matching ID with another
# host's persisted source URL must not make an otherwise unknown row bypass the
# opt-in free filter.
with tempfile.TemporaryDirectory(prefix="tribe-free-host-scope-") as tmp:
    path = os.path.join(tmp, "events.json")
    store = T.EventStore(path)
    other_site = dict(SITE, base_url="https://elsewhere.example")
    other_host = T.to_event(row(id=542, cost="Free",
                                url="https://elsewhere.example/event/velo/"), other_site)
    store.upsert(other_host)
    store.save()
    store = T.EventStore(path)
    mapped = []
    real = T.to_event

    def host_spy(raw, config):
        mapped.append(raw.get("id"))
        return real(raw, config)

    with patch.object(T, "to_event", side_effect=host_spy), redirect_stdout(io.StringIO()):
        ingest(store, _Session([row(id=542, cost=None)]),
               dict(SITE, crawl_delay=0, free_only=True))
check("same Tribe ID from another publisher host cannot bypass free_only",
      mapped == [], mapped)

# A different Tribe installation can publish the same numeric ID and logical
# event fingerprint. Its free claim must not override the first host's price.
with tempfile.TemporaryDirectory(prefix="tribe-owner-host-conflict-") as tmp:
    path = os.path.join(tmp, "events.json")
    site_a = dict(SITE, base_url="https://site-a.example", currency="USD")
    site_b = dict(SITE, base_url="https://site-b.example", currency="USD",
                  free_only=True, crawl_delay=0)
    paid_from_a = row(id=543, start_date="2099-08-19 06:30:00", cost="12.50",
                      url="https://site-a.example/event/velo/")
    free_from_b = row(id=543, start_date="2099-08-19 06:30:00", cost="Free",
                      url="https://site-b.example/event/velo/")
    store = T.EventStore(path)
    store.upsert(T.to_event(paid_from_a, site_a))
    store.save()
    store = T.EventStore(path)
    old_fp = next(iter(store.records))
    with redirect_stdout(io.StringIO()):
        collision_kept = ingest(store, _Session([free_from_b]), site_b)
    store.save()
    collision_row = next((r for r in build_rows(path, "fixture-host")
                          if r["external_id"] == old_fp), None)
    collision_record = store.records[old_fp]
check("same Tribe numeric ID from another host cannot replace paid admission with free",
      collision_kept == 1
      and collision_record.get("_admission_source", {}).get("publisher") == "site-a.example"
      and collision_record.get("source_details", {}).get("free") is False
      and collision_record.get("source_details", {}).get("offer", {}).get("price") == "12.5"
      and collision_row is not None
      and collision_row.get("source_details", {}).get("free") is False
      and {ref.get("publisher") for ref in collision_record.get("sources", [])
           if ref.get("source") == "tribe"} == {"site-a.example", "site-b.example"}
      and "Free to attend." not in collision_row["description"],
      (collision_record.get("_admission_source"), collision_record.get("source_details"),
       collision_row))

# Different publishers can reuse numeric IDs for unrelated events. Persist and
# reload between reads so this covers the exact lookup keys used by production.
# The public event link can be a third-party ticket URL: its host must not be
# mistaken for the publisher used to scope Tribe's locally unique ID.
with tempfile.TemporaryDirectory(prefix="tribe-scoped-source-ids-") as tmp:
    path = os.path.join(tmp, "events.json")
    site_a = dict(SITE, base_url="https://unexpectedproductions.org", crawl_delay=0)
    site_b = dict(SITE, base_url="https://blessingtonparish.ie", crawl_delay=0)
    site_c = dict(SITE, base_url="https://lockleazent.co.uk", crawl_delay=0)
    first = row(id=544, title="Astronomy Night", start_date="2099-08-19 19:00:00",
                url="https://unexpectedproductions.org/events/astronomy-night/",
                website="https://tickets.example.test/astronomy-night")
    second = row(id=544, title="Garden Work Party", start_date="2099-08-20 10:00:00",
                 venue={**VENUE, "venue": "Blessington Community Hall", "city": "Blessington",
                        "address": "Main Street", "state": "Wicklow", "country": "Ireland",
                        "geo_lat": "53.1700", "geo_lng": "-6.5300"},
                 url="https://blessingtonparish.ie/events/garden-work-party/",
                 website="https://tickets.example.test/garden-work-party")
    third = row(id=544, title="Harbour Jazz Evening", start_date="2099-08-21 18:00:00",
                venue={**VENUE, "venue": "Lockleaze Community Centre", "city": "Bristol",
                       "address": "Barnstaple Road", "state": "Somerset", "country": "United Kingdom",
                       "geo_lat": "51.4900", "geo_lng": "-2.5600"},
                url="https://lockleazent.co.uk/events/harbour-jazz-evening/",
                website="https://tickets.example.test/harbour-jazz-evening")
    store = T.EventStore(path)
    ingest(store, _Session([first]), site_a)
    store.save()
    store = T.EventStore(path)
    ingest(store, _Session([second]), site_b)
    ingest(store, _Session([third]), site_c)
    rekeyed_total = store.stats["rekeyed"]
    store.save()
    store = T.EventStore(path)
    names = sorted(rec["name"] for rec in store.records.values())
    source_keys = set(store.source_to_fp)
    rows_by_id = {r["external_id"]: r for r in build_rows(path, "fixture-host")}
    expected = (("Astronomy Night", first, site_a),
                ("Garden Work Party", second, site_b),
                ("Harbour Jazz Evening", third, site_c))
    expected_ids = {name: T.to_event(event, site).fingerprint
                    for name, event, site in expected}
check("three Tribe hosts with the same numeric ID keep separate rows and publisher-owned ticket links",
      names == ["Astronomy Night", "Garden Work Party", "Harbour Jazz Evening"]
      and rekeyed_total == 0
      and ("tribe", "unexpectedproductions.org", "544") in source_keys
      and ("tribe", "blessingtonparish.ie", "544") in source_keys
      and ("tribe", "lockleazent.co.uk", "544") in source_keys
      and {(ref.get("publisher"), ref.get("source_id"))
           for rec in store.records.values() for ref in rec.get("sources", [])
           if ref.get("source") == "tribe"} == {
               ("unexpectedproductions.org", "544"),
               ("blessingtonparish.ie", "544"),
               ("lockleazent.co.uk", "544")}
      and set(rows_by_id) == set(expected_ids.values())
      and all(f"Tickets / info: {event['website']}" in rows_by_id[expected_ids[name]]["description"]
              for name, event, _site in expected)
      and all(next(ref for ref in store.records[expected_ids[name]]["sources"]
                  if ref.get("source") == "tribe").get("publisher") == site["base_url"].split("//", 1)[1]
              and next(ref for ref in store.records[expected_ids[name]]["sources"]
                       if ref.get("source") == "tribe").get("url") == event["website"]
              for name, event, site in expected)
      and all("admission_publisher" not in rec for rec in store.records.values()),
      (names, rekeyed_total, source_keys, rows_by_id))

# An old external checkout URL cannot prove which Tribe installation owned the
# numeric ID. Keep that ref unbound on load so a different event cannot rekey it.
with tempfile.TemporaryDirectory(prefix="tribe-legacy-unbound-id-") as tmp:
    path = os.path.join(tmp, "events.json")
    legacy_site = dict(SITE, base_url="https://legacy-calendar.example")
    legacy_raw = row(id=546, title="Legacy Ticketed Night", cost="Free",
                     website="https://tickets.example/checkout/546")
    store = T.EventStore(path)
    store.upsert(T.to_event(legacy_raw, legacy_site))
    legacy_fp = next(iter(store.records))
    del store.records[legacy_fp]["_admission_source"]["publisher"]
    del store.records[legacy_fp]["sources"][0]["publisher"]
    store.save()
    store = T.EventStore(path)
    legacy_unbound = ("tribe", None, "546") not in store.source_to_fp
    second = row(id=546, title="Unrelated Community Talk", cost=None,
                 start_date="2099-08-20 18:00:00",
                 url="https://new-calendar.example/events/community-talk/")
    with redirect_stdout(io.StringIO()):
        ingest(store, _Session([second]),
               dict(SITE, base_url="https://new-calendar.example", crawl_delay=0))
    persisted_names = sorted(rec["name"] for rec in store.records.values())
    unbound_rekeys = store.stats["rekeyed"]
check("legacy external-ticket Tribe IDs stay unbound and cannot steal unrelated events",
      legacy_unbound and len(persisted_names) == 2
      and persisted_names == ["Legacy Ticketed Night", "Unrelated Community Talk"]
      and unbound_rekeys == 0,
      (legacy_unbound, persisted_names, unbound_rekeys, store.source_to_fp))

# The publisher-scoped lookup still rekeys a moved/renamed event from that
# same installation, preserving the preexisting same-source update behavior.
with tempfile.TemporaryDirectory(prefix="tribe-same-host-rekey-") as tmp:
    path = os.path.join(tmp, "events.json")
    site = dict(SITE, base_url="https://same-calendar.example", crawl_delay=0)
    original = row(id=545, title="First Program Date", start_date="2099-08-19 19:00:00",
                   url="https://same-calendar.example/events/program/")
    moved = row(id=545, title="Updated Program Date", start_date="2099-08-26 19:00:00",
                url="https://same-calendar.example/events/program/")
    expected_moved_fp = T.to_event(moved, site).fingerprint
    store = T.EventStore(path)
    ingest(store, _Session([original]), site)
    store.save()
    store = T.EventStore(path)
    ingest(store, _Session([moved]), site)
    rekeyed_total = store.stats["rekeyed"]
    store.save()
    store = T.EventStore(path)
    final_fingerprints = list(store.records)
check("same-host Tribe ID changes still update and rekey one event",
      len(final_fingerprints) == 1 and final_fingerprints == [expected_moved_fp]
      and rekeyed_total == 1
      and store.source_to_fp.get(("tribe", "same-calendar.example", "545")) == expected_moved_fp,
      (final_fingerprints, expected_moved_fp, rekeyed_total, store.source_to_fp))


# A record whose start_date is an object rather than a string. `(x or "").strip()`
# raises on it, which is the same shape as the venue bug: a guard that reads as
# defensive, and is not.
poison = row(id=99, start_date={"date": "2026-08-19 06:30:00"})
store = _Store()
buf = io.StringIO()
with redirect_stdout(buf):
    kept = ingest(store, _Session([row(id=1), poison, row(id=2, title="Second Ride",
                                                         start_date="2026-08-26 06:30:00")]),
                  dict(SITE, crawl_delay=0))
out = buf.getvalue()
check("a poison record does not take the other events with it", kept == 2, kept)
check("the surviving events are the good ones", len(store.seen) == 2, len(store.seen))
check("the skip is REPORTED, not swallowed", "unreadable" in out, out.strip()[:120])

# --- the config's venue block, which is what places a non-US calendar ---------
# The sync's only geocoder is the US Census batch service and a coordless row is
# DROPPED there, so a site outside the US whose organiser never filled in the
# venue map fields cannot reach the map at all — "kept 43 events" and "put 0 on
# the map" read identically from the adapter. Calgary Buddhist Temple is the live
# case. catalog_discover_osm proposes every candidate with the surveyed point OSM
# holds, so the answer is already in the config.
VENUE = {"name": "Calgary Buddhist Temple", "address": "38 Ave SW",
         "city": "Calgary", "region": "AB", "country": "CA",
         "lat": 51.0535059, "lon": -114.0876}
SITE_CA = dict(SITE, venue=VENUE)

bare = {"id": 9, "title": "Seated Meditation", "start_date": "2026-09-06 09:00:00",
        "venue": {}}
ev = T.to_event(bare, SITE_CA)
check("a coordless event is placed from the config's venue block",
      (ev.latitude, ev.longitude) == (VENUE["lat"], VENUE["lon"]), (ev.latitude, ev.longitude))
check("and picks up the address the API left blank",
      (ev.city, ev.region, ev.country) == ("Calgary", "AB", "CA"), (ev.city, ev.region, ev.country))
check("without a venue block it is still coordless — nothing is invented",
      T.to_event(bare, SITE).latitude is None, T.to_event(bare, SITE).latitude)

real = {"id": 10, "title": "Golf Tournament", "start_date": "2026-08-29 14:00:00",
        "venue": {"venue": "Elbow Springs", "geo_lat": 51.02, "geo_lng": -114.28,
                  "city": "Calgary", "address": "100 Elbow Dr"}}
rev = T.to_event(real, SITE_CA)
check("the SITE's own coordinates still win — the block fills, it never overrides",
      (rev.latitude, rev.longitude) == (51.02, -114.28), (rev.latitude, rev.longitude))
check("and so does its own venue name and street",
      (rev.venue_name, rev.address) == ("Elbow Springs", "100 Elbow Dr"),
      (rev.venue_name, rev.address))

# --- a block that names itself fills only its own events ----------------------
trailhead = dict(SITE, venue={"tribe_id": 33885, "coords_exact": True,
                            "lat": 40.449717, "lon": -79.844138})
for venue, expected in [({"id": 33885}, True), ({"id": "33885"}, True),
                        ({"id": 35757}, False), ({}, False)]:
    placed = T.to_event(dict(bare, venue=venue), trailhead)
    check("place only the configured Pittsburgh venue ID " + str(venue),
          (placed.latitude, placed.coords_exact) == (40.449717 if expected else None, expected),
          (placed.latitude, placed.coords_exact))
check("a missing block keeps the existing stand-in contract",
      T._block_stands_in({}, None) and T._block_stands_in({}, {}), None)
intro = "<p>" + "We care for our greenway. " * 40 + "</p>"
rules = "<p>Volunteers under 18 must be accompanied by an adult.</p><p>Registration is required.</p>"
workday = dict(bare, categories=[{"slug": "volunteer"}], description=intro + rules)
placed = T.to_event(workday, trailhead)
check("the long volunteer listing keeps the full publisher instructions ahead of the excerpt cutoff",
      placed.description.startswith("Volunteers under 18 must be accompanied by an adult. Registration is required."), placed.description[:95])
check("the general calendar keeps the publisher's original order",
      T.to_event(dict(workday, categories=[]), trailhead).description.startswith("We care"), None)

# UMFA's off-site trips name "Rozel Point" with no address, beside rows that say
# only "UMFA"; a Tampere centre lists events in Oulu. With `names`, the block
# fills what is plainly its own and nothing else - coordinates OR street, since a
# borrowed street is geocoded straight back to the block by the Census pass.
UMFA = {"name": "Utah Museum of Fine Arts", "address": "410 Campus Center Dr",
        "city": "Salt Lake City", "region": "UT", "country": "US",
        "lat": 40.760243, "lon": -111.8431702, "names": ["UMFA", "Utah Museum of Fine Arts"]}
SITE_UMFA = dict(SITE, venue=UMFA)
own = T.to_event(dict(bare, venue={"venue": "UMFA"}), SITE_UMFA)
check("a block with names fills an event that names it by its alias",
      (own.latitude, own.address) == (UMFA["lat"], "410 Campus Center Dr"), (own.latitude, own.address))
room = T.to_event(dict(bare, venue={"venue": "Lintuaura, Kuurosokeiden Toimintakeskus"}),
                  dict(SITE, venue={"name": "Kuurosokeiden toimintakeskus", "lat": 61.45, "lon": 23.84,
                                    "names": ["Kuurosokeiden toimintakeskus"]}))
check("...and one that names a room inside it", room.latitude == 61.45, room.latitude)
none = T.to_event(dict(bare, venue={}), SITE_UMFA)
check("...and one that names no venue at all", none.latitude == UMFA["lat"], none.latitude)
away = T.to_event(dict(bare, venue={"venue": "Rozel Point"}), SITE_UMFA)
check("but not one held somewhere else: no coordinates, and not the block's street",
      (away.latitude, away.address, away.venue_name) == (None, None, "Rozel Point"),
      (away.latitude, away.address, away.venue_name))
check("'UMFA' does not match inside another word",
      T.to_event(dict(bare, venue={"venue": "Umfang Hall"}), SITE_UMFA).latitude is None)
plain = T.to_event(dict(bare, venue={"venue": "Rozel Point"}), dict(SITE, venue=dict(UMFA, names=None)))
check("a block WITHOUT names still fills every coordless event, as before",
      plain.latitude == UMFA["lat"], plain.latitude)

# --- a town hall's calendar is two calendars ----------------------------------
# Sherwood, OR and Dormont, PA carried council meetings and "CLOSED:" rows beside
# their programme. Refused only where `_found` says the source is a town hall's.
civic_rows = [row(id=1, title="City Council Meeting"), row(id=2, title="Fall Festival"),
              row(id=3, title="CLOSED: Borough Building"), row(id=4, title="Closed Captioned Movie Night")]
store = _Store()
with redirect_stdout(io.StringIO()) as buf:
    kept = ingest(store, _Session(civic_rows),
                  dict(SITE, crawl_delay=0, _found="civic:city -> tribe (hand-curated)"))
check("a civic source refuses its town-hall rows and keeps its programme",
      sorted(e.name for e in store.seen) == ["Closed Captioned Movie Night", "Fall Festival"],
      [e.name for e in store.seen])
check("...and says how many it refused", "2 town-hall row(s) refused" in buf.getvalue(), buf.getvalue())
store = _Store()
with redirect_stdout(io.StringIO()):
    kept = ingest(store, _Session(civic_rows), dict(SITE, crawl_delay=0))
check("a non-civic source keeps every row", kept == 4, kept)

# --- skip_title, as in ics and jsonld -----------------------------------------
# Haydon Wick Parish Council (2026-10-04): "Planning & Highways Meeting" beside
# its memory café, under titles CIVIC_TITLE_RX does not know.
parish_rows = [row(id=1, title="Planning & Highways Meeting"), row(id=2, title="Memory Café"),
               row(id=3, title="Finance & Policy meeting"), row(id=4, title="Meeting Point Walk")]
store = _Store()
with redirect_stdout(io.StringIO()) as buf:
    kept = ingest(store, _Session(parish_rows), dict(SITE, crawl_delay=0, skip_title=r"\bMeeting$"))
check("skip_title drops the titles it matches, case-insensitively, and only those",
      kept == 2 and sorted(e.name for e in store.seen) == ["Meeting Point Walk", "Memory Café"],
      [e.name for e in store.seen])
check("...and says how many", "2 title-filtered" in buf.getvalue(), buf.getvalue())
try:
    ingest(_Store(), _Session(parish_rows), dict(SITE, crawl_delay=0, skip_title="(unclosed"))
    refused = False
except ValueError:
    refused = True
check("an invalid skip_title fails loudly instead of filtering nothing", refused)

# --- a Zoom talk is not at the J ------------------------------------------------
# Peninsula JCC (2026-10-04): 18 of 200 rows were a Zoom discussion group that
# named no venue, so the venue block pinned each one at the centre.
zoom = "<p>Join us on Zoom for a lively conversation.</p>"
online_rows = [row(id=1, title="Virtual Discussion Group", description=zoom, venue=[]),
               row(id=2, title="Book Talk", description=zoom, venue={"venue": "Zoom"}),
               row(id=3, title="Watch Party", description=zoom),                 # has a street
               row(id=4, title="Hybrid Shabbat", venue=[],
            description="<p>In-person in the hall, or on Zoom.</p>"),
               row(id=5, title="Pickleball", venue=[])]                            # says nothing
store = _Store()
with redirect_stdout(io.StringIO()) as buf:
    kept = ingest(store, _Session(online_rows),
                  dict(SITE, crawl_delay=0, venue={"name": "The J", "lat": 37.5, "lon": -122.2}))
check("an online-only row with no place of its own, or a place called Zoom, is refused",
      sorted(e.name for e in store.seen) == ["Hybrid Shabbat", "Pickleball", "Watch Party"],
      [e.name for e in store.seen])
check("...and the run says how many", "2 online with no place refused" in buf.getvalue(), buf.getvalue())

# --- a website without a scheme is no link -------------------------------------
# BCUT Timisoara's rows said "www.bcut.ro"; the event's own page is whole.
check("a scheme-less website falls back to the event's own page",
      T.to_event(row(website="www.bcut.ro"), SITE).ticket_url == "https://example.org/event/velo/")
check("a real website still wins over the event page",
      T.to_event(row(website="https://tickets.example.com/x"), SITE).ticket_url
      == "https://tickets.example.com/x")
check("no website at all keeps the event page, as before",
      T.to_event(row(), SITE).ticket_url == "https://example.org/event/velo/")

# --- the deadline resumes where it stopped, instead of starving the tail -----
# Run 36317891716 (2026-09-27) stopped "before Autodromo Nazionale di Monza: 65
# of 673 sites not started", and every run started at site one, so it was the
# same 65 every night.
sites = [dict(SITE, name=n, base_url=f"https://{n}.example") for n in ("a", "b", "c", "d")]


class _MainStore:
    def __init__(self, _path):
        self.records = {}

    def save(self):
        pass


handed = []                              # the deadline main gives each site


def run_main(tmp, clock_steps, *extra, workers="1"):
    order, clock = [], [1000.0]

    def fake_ingest(_session, site, _ids, deadline, _stop, _placer=None):
        order.append(site["name"])
        handed.append(deadline)
        clock[0] += clock_steps
        return []

    with patch.object(T, "EventStore", _MainStore), patch.object(T, "ingest_site", fake_ingest), \
         patch.object(T.time, "time", lambda: clock[0]), patch.object(T.requests, "Session"), \
         redirect_stdout(io.StringIO()):
        T.main(["--config", os.path.join(tmp, "cfg.json"), "--store", os.path.join(tmp, "s.json"),
                "--deadline", "1015", "--cursor", os.path.join(tmp, "cursor.json"),
                "--workers", workers, *extra])
    return order


# One worker is the old loop, site for site.
with tempfile.TemporaryDirectory() as tmp:
    json.dump({"sites": sites}, open(os.path.join(tmp, "cfg.json"), "w"))
    first = run_main(tmp, 10)            # a, b; the clock passes 1015 before c
    saved = json.load(open(os.path.join(tmp, "cursor.json")))
    second = run_main(tmp, 1)            # resumes at c and walks the list round
check("a run that meets the deadline stops before the next site", first == ["a", "b"], first)
check("...and names that site in the cursor", saved == {"site": "https://c.example"}, saved)
check("the next run starts there and walks round to the front",
      second == ["c", "d", "a", "b"], second)
with tempfile.TemporaryDirectory() as tmp:
    json.dump({"sites": sites}, open(os.path.join(tmp, "cfg.json"), "w"))
    json.dump({"site": "https://gone.example"}, open(os.path.join(tmp, "cursor.json"), "w"))
    check("a cursor naming a removed site starts at the top", run_main(tmp, 1) == ["a", "b", "c", "d"])
with tempfile.TemporaryDirectory() as tmp:
    json.dump({"sites": sites}, open(os.path.join(tmp, "cfg.json"), "w"))
    check("--only reads its one site with one worker or three",
          run_main(tmp, 1, "--only", "C") == ["c"] == run_main(tmp, 1, "--only", "C", workers="3"))
# The step's deadline reaches every site's reader, or a site goes on sleeping
# toward pages past it (the 86.9-minute step of 2026-10-23).
check("every site's reader is handed the step's deadline",
      handed and set(handed) == {1015.0}, sorted(set(handed)))

# A publisher can ignore the category query. Private sessions must be rejected
# before a source's venue fallback turns them into plausible public map pins.
class _CategorySession:
    def __init__(self, pages):
        self.pages = pages
        self.params = []

    def get(self, url, *, params, **kwargs):
        self.params.append(dict(params))
        pages = self.pages
        class Response:
            status_code = 200

            def json(self):
                return {"events": pages[params["page"] - 1], "total_pages": len(pages)}
        return Response()


pages = [
    [row(id=1, title="Community Open House", venue={}, categories=[{"id": 123}]),
     row(id=2, title="Private school session", venue={}, categories=[{"id": 127}]),
     row(id=3, venue={}, categories="123")],
    [row(id=4, title="Public welcome", venue={}, categories=[None, {"slug": "community-open"}]),
     row(id=5, venue={}, categories=[]),
     row(id=6, start_date={}, venue={}, categories=[{"slug": "members-only"}])],
]
session = _CategorySession(pages)
store = _Store()
with redirect_stdout(io.StringIO()) as buf:
    kept = ingest(store, session, dict(SITE_CA, crawl_delay=0,
                                       include_categories=[123, "community-open"]))
check("an ignored category query cannot publish private or unlabelled sessions",
      kept == 2 and [e.source_id for e in store.seen] == ["1", "4"],
      [e.source_id for e in store.seen])
check("both public occurrences retain the source's usable venue pin",
      all(e.latitude == SITE_CA["venue"]["lat"] for e in store.seen))
check("category IDs and slugs are sent on every page to reduce the download",
      len(session.params) == 2 and all(p["categories"] == "123,community-open" for p in session.params),
      session.params)
check("excluded rows are counted without trying to normalize a private poison record",
      "4 outside configured categories" in buf.getvalue() and "unreadable" not in buf.getvalue(),
      buf.getvalue())

session = _CategorySession([[row(id=1), row(id=2, categories=[])]])
store = _Store()
with redirect_stdout(io.StringIO()):
    ingest(store, session, dict(SITE, crawl_delay=0))
check("existing unfiltered sources keep their events and omit the category query",
      len(store.seen) == 2 and "categories" not in session.params[0], session.params)
for invalid in ([], "123", [None], [True], [""], ["public,private"]):
    session = _CategorySession(pages)
    try:
        ingest(_Store(), session, dict(SITE, include_categories=invalid))
        refused = False
    except ValueError:
        refused = True
    check(f"invalid category scope {invalid!r} fails before any request",
          refused and not session.params)

# --- three sites at once, never two on one host (2026-10-23) ------------------
# 586 of 1,408 sites fit in the 80-minute deadline one at a time, at 8.2 s a
# site, most of it each site's own Crawl-delay; the step stopped at the deadline
# in 15 of 15 runs. Workers only read: the store is written in the main thread.
import threading
from types import SimpleNamespace
from urllib.parse import urlsplit

# The deadline is checked before every page, and a page that could not start
# before it is not slept for: Haydon Wick's 15 pages at 30 s are ~7 min, which
# is how an 80-minute deadline became an 86.9-minute step.
paged = [[row(id=n, title=f"Ride {n}")] for n in (1, 2, 3)]
for deadline, want_pages, want_sleeps in ((1005.0, [1], []), (2000.0, [1, 2, 3], [10.0, 10.0])):
    session, slept = _CategorySession(paged), []
    with patch.object(T.time, "time", lambda: 1000.0), patch.object(T.time, "sleep", slept.append), \
         redirect_stdout(io.StringIO()) as buf:
        got = T.ingest_site(session, dict(SITE, crawl_delay=10), deadline=deadline)
    asked = [p["page"] for p in session.params]
    if deadline < 2000:
        check("a deadline inside the Crawl-delay ends the site with the page it has, unslept",
              asked == want_pages and slept == want_sleeps and [e.name for e in got] == ["Ride 1"],
              (asked, slept, [e.name for e in got]))
        check("...and its line says where it stopped, as does what it hands back",
              "kept 1 events (stopped at the deadline before page 2) in " in buf.getvalue()
              and got.cut == "stopped at the deadline before page 2", (buf.getvalue(), got.cut))
    else:
        check("with time left every page is read, Crawl-delay apart, and none slept after the last",
              asked == want_pages and slept == want_sleeps and len(got) == 3 and got.cut == "",
              (asked, slept, len(got), got.cut))
stopped_early = threading.Event()
stopped_early.set()
session = _CategorySession(paged)
with redirect_stdout(io.StringIO()):
    got = T.ingest_site(session, dict(SITE, crawl_delay=0), stop=stopped_early)
check("an interrupted run's worker makes no further request", got == [] and session.params == [],
      session.params)
check("...and says it was cut, so main keeps the cursor on it", got.cut == "interrupted before page 1",
      got.cut)


def check_tribe_encoding():
    # Rockville's response declares UTF-8 but also includes a byte order mark.
    # Exercise requests' real charset handling without contacting the city.
    session = Mock()
    response = T.requests.Response()
    response.status_code = 200
    response.encoding = "UTF-8"
    session.get.return_value = response
    payload = json.dumps({"events": [row(title="Café ride")], "total_pages": 1},
                         ensure_ascii=False).encode("utf-8")
    with patch.object(catalog_curate, "_today_int", return_value=20260818):
        for label, raw, valid in (("UTF-8", payload, True),
                                  ("UTF-8 BOM", b"\xef\xbb\xbf" + payload, True),
                                  ("BOM before HTML", b"\xef\xbb\xbf<html>", False)):
            response._content = raw
            session.get.reset_mock()
            ok, note = catalog_curate.verify_tribe(session, SITE)
            with redirect_stdout(io.StringIO()):
                events = T.ingest_site(session, dict(SITE, crawl_delay=0))
            check(f"Tribe audit and import agree on {label} in one read each",
                  ok == valid and (valid or note == "not json")
                  and [e.name for e in events] == (["Café ride"] if valid else [])
                  and session.get.call_count == 2)


check_tribe_encoding()


# A page this cannot read ends the site and keeps the pages before it, as the
# rows upserted as they came did until 2026-10-23: an exception that left the
# reader would take every page with it, under main's "FAILED" line.
class _BodySession:
    def __init__(self, bodies):
        self.bodies, self.asked = bodies, []

    def get(self, url, *, params, **kwargs):
        self.asked.append(params["page"])
        body = self.bodies[params["page"] - 1]

        class Response:
            status_code = 200

            def json(self):
                return body
        return Response()


first = {"events": [row(id=1, title="Ride 1"), row(id=2, title="Ride 2")], "total_pages": 3}
for label, second, want in (
        ("a total_pages that is not a number", {"events": [row(id=3, title="Ride 3")],
                                                "total_pages": "3 pages"}, ["Ride 1", "Ride 2", "Ride 3"]),
        ("a body that is JSON null", None, ["Ride 1", "Ride 2"]),
        ("a body that is a list", [row(id=3)], ["Ride 1", "Ride 2"]),
        ("an events value that is a number", {"events": 5, "total_pages": 3},
         ["Ride 1", "Ride 2"])):
    session = _BodySession([first, second, {"events": [row(id=9, title="Ride 9")], "total_pages": 3}])
    with redirect_stdout(io.StringIO()) as buf:
        got = T.ingest_site(session, dict(SITE, crawl_delay=0))
    check(f"{label} on page 2 keeps the pages before it and asks no further",
          [e.name for e in got] == want and session.asked == [1, 2] and got.cut == ""
          and "test p2 unreadable page: " in buf.getvalue(),
          ([e.name for e in got], session.asked, got.cut, buf.getvalue()))
session = _BodySession([{"events": [["not", "a", "record"], "nor this", row(id=5, title="Ride 5")],
                         "total_pages": 1}])
with redirect_stdout(io.StringIO()) as buf:
    got = T.ingest_site(session, dict(SITE, crawl_delay=0))
check("a record that is not an object costs that record, and its line still prints",
      [e.name for e in got] == ["Ride 5"]
      and "skipping unreadable record <list> (AttributeError" in buf.getvalue()
      and "(2 unreadable record(s) skipped)" in buf.getvalue(), buf.getvalue())


def run_pool(tmp, config_sites, fake, *extra, store=None, clock=None):
    json.dump({"sites": config_sites}, open(os.path.join(tmp, "cfg.json"), "w"))
    with patch.object(T, "EventStore", store or _MainStore), patch.object(T, "ingest_site", fake), \
         patch.object(T.time, "time", (lambda: clock[0]) if clock else T.time.time), \
         patch.object(T.requests, "Session"), redirect_stdout(io.StringIO()) as buf:
        rc = T.main(["--config", os.path.join(tmp, "cfg.json"), "--store", os.path.join(tmp, "s.json"),
              "--cursor", os.path.join(tmp, "cursor.json"), *extra])
    return rc, buf.getvalue()


# Two calendars on one host are never read at once; the next site in list order
# goes instead, and the three distinct hosts ARE read at once (the barrier
# breaks if they are not).
hosted = [dict(SITE, name="a", base_url="https://one.example"),
          dict(SITE, name="b", base_url="https://ONE.example/second-calendar"),
          dict(SITE, name="c", base_url="https://two.example"),
          dict(SITE, name="d", base_url="https://three.example")]
together, guard = threading.Barrier(3, timeout=5), threading.Lock()
live, overlap, starts = {}, [], []


def host_fake(_session, site, _ids, _deadline, _stop, _placer=None):
    host = T._http_host(site["base_url"])
    with guard:
        starts.append(site["name"])
        if live.get(host):
            overlap.append(site["name"])
        live[host] = live.get(host, 0) + 1
    try:
        if site["name"] != "b":
            together.wait()
    finally:
        with guard:
            live[host] -= 1
    return []


with tempfile.TemporaryDirectory() as tmp:
    rc, out = run_pool(tmp, hosted, host_fake, "--workers", "3")
check("three hosts are read at once", not together.broken and sorted(starts[:3]) == ["a", "c", "d"],
      (together.broken, starts))
check("...and a second calendar on a busy host waits for it", starts[3:] == ["b"] and not overlap,
      (starts, overlap))
check("the done line says how many at once", "from 4 of 4 sites (3 at once," in out, out)


# Sites finish out of order. The cursor saved with the store is the first site
# in list order that has not finished, even while later ones have, and no site
# starts once the deadline has passed.
class _RecStore(_MainStore):
    last = None

    def __init__(self, path):
        super().__init__(path)
        self.names, self.saves = [], 0
        _RecStore.last = self

    def upsert(self, ev):
        self.names.append(ev.name)

    def save(self):
        self.saves += 1


letters = [dict(SITE, name=n, base_url=f"https://{n}.example") for n in "abcde"]
clock, go, saves = [1000.0], threading.Event(), []


def ooo_fake(_session, site, _ids, _deadline, _stop, _placer=None):
    if site["name"] == "b":
        clock[0] += 200                  # b finishes first, a checkpoint later
    elif site["name"] == "d":
        clock[0] += 400                  # past the deadline at 1500
        go.set()
    else:
        go.wait(5)                       # a and c are still reading
    return [SimpleNamespace(name=site["name"])]


real_save_cursor = T._save_cursor


def spy_cursor(path, base_url):
    saves.append((base_url, list(_RecStore.last.names), _RecStore.last.saves))
    real_save_cursor(path, base_url)


with tempfile.TemporaryDirectory() as tmp, patch.object(T, "_save_cursor", spy_cursor):
    rc, out = run_pool(tmp, letters, ooo_fake, "--workers", "3", "--deadline", "1500",
                store=_RecStore, clock=clock)
    final = json.load(open(os.path.join(tmp, "cursor.json")))
check("a checkpoint while a is still reading names a, though b has finished",
      saves[:1] == [("https://a.example", ["b"], 1)], saves)
check("...and every checkpoint names the first site not yet written",
      all(url == f"https://{next(n for n in 'abcde' if n not in done)}.example"
          for url, done, _ in saves), saves)
check("no site starts after the deadline", sorted(_RecStore.last.names) == ["a", "b", "c", "d"]
      and "deadline reached before e: 1 of 5 sites not started" in out, (_RecStore.last.names, out))
check("the end saves the store and names the first site never started",
      final == {"site": "https://e.example"} and saves[-1][2] == _RecStore.last.saves, (final, saves))
check("the checkpoints come no more often than SAVE_EVERY_SECONDS",
      _RecStore.last.saves == 3, _RecStore.last.saves)          # 1200, 1600 and the end


# A SITE THE DEADLINE CUT SHORT IS NOT FINISHED. Counted as finished, a cut site
# never held the cursor, so once every site started before the deadline the
# cursor stayed where the run began and the same tail lost its later pages every
# run (a stand-in server, 6 sites and 3 workers: three runs, the same three sites
# "stopped at the deadline before page 3"). The real reader, through main: the
# step's deadline reaches it, so c's page 2 is never asked for, and its page 1
# is still written. Each request moves the step's clock on 2 s.
class _HostPages:
    asked, clock = [], [1000.0]

    def __init__(self, pages):
        self.headers, self.pages = {}, pages

    def get(self, url, *, params, **kwargs):
        host, page = urlsplit(url).hostname, params["page"]
        _HostPages.asked.append((host[0], page))
        _HostPages.clock[0] += 2
        rows, total = [row(id=page, title=f"{host[0]} p{page}", start_date="2099-08-19 06:30:00")], self.pages[host]

        class Response:
            status_code = 200

            def json(self):
                return {"events": rows, "total_pages": total}
        return Response()

    def close(self):
        pass


cut_pages = {"a.example": 1, "b.example": 1, "c.example": 2, "d.example": 1}


def cut_run(tmp):
    _HostPages.asked, _HostPages.clock[0] = [], 1000.0
    cfg = [dict(SITE, name=h[0], base_url=f"https://{h}", crawl_delay=10) for h in cut_pages]
    json.dump({"sites": cfg}, open(os.path.join(tmp, "cfg.json"), "w"))
    store_path = os.path.join(tmp, "store.json")
    with patch.object(T.requests, "Session", lambda: _HostPages(cut_pages)), \
         patch.object(T.time, "time", lambda: _HostPages.clock[0]), redirect_stdout(io.StringIO()) as buf:
        T.main(["--config", os.path.join(tmp, "cfg.json"), "--store", store_path,
                "--cursor", os.path.join(tmp, "cursor.json"), "--deadline", "1005", "--workers", "1"])
    names = sorted(r["name"] for r in T.EventStore(store_path).records.values())
    return json.load(open(os.path.join(tmp, "cursor.json"))), names, buf.getvalue()


with tempfile.TemporaryDirectory() as tmp:
    # a 1002, b 1004, c starts at 1004 and its page 1 ends at 1006; d never starts.
    first = cut_run(tmp)
    first_asked = list(_HostPages.asked)
    # From c: c is cut again, but it HAD the whole step; d, a run, b never starts.
    second = cut_run(tmp)
    second_asked = list(_HostPages.asked)
check("a site the deadline cut short keeps the cursor, though a later site never started",
      first[0] == {"site": "https://c.example"}, first[0])
check("...its page 2 is never asked for, and its page 1 is written",
      first_asked == [("a", 1), ("b", 1), ("c", 1)] and first[1] == ["a p1", "b p1", "c p1"],
      (first_asked, first[1]))
check("...and the done line says the deadline stopped the step",
      "from 3 of 4 sites" in first[2] and "(stopped at the step deadline) (1 site(s) cut short)" in first[2],
      first[2])
check("the next run starts at the cut site",
      second_asked[:1] == [("c", 1)] and "resuming at c (site 3 of 4)" in second[2], (second_asked, second[2]))
check("...and a site cut short with the whole step in front of it lets the cursor go on",
      second_asked == [("c", 1), ("d", 1), ("a", 1)] and second[0] == {"site": "https://b.example"},
      (second_asked, second[0]))


# EVERY SITE STARTED, AND THE LAST ONES IN FLIGHT WERE CUT. That is the case that
# stalled: no site was refused a start, so nothing but the cut sites themselves
# could move the cursor, and the run's done line said nothing of a deadline.
def cut_fake(cut_names, seen):
    def fake(_session, site, _ids, _deadline, _stop, _placer=None):
        seen.append(site["name"])
        got = T.SiteEvents([SimpleNamespace(name=site["name"])])
        if site["name"] in cut_names:
            got.cut = "stopped at the deadline before page 3"
        return got
    return fake


six_letters = [dict(SITE, name=n, base_url=f"https://{n}.example") for n in "abcdef"]
with tempfile.TemporaryDirectory() as tmp:
    seen_cut, seen_next = [], []
    _, cut_out = run_pool(tmp, six_letters, cut_fake({"d", "e", "f"}, seen_cut), "--workers", "3",
                          "--deadline", str(T.time.time() + 3600), store=_RecStore)
    cut_cursor = json.load(open(os.path.join(tmp, "cursor.json")))
    cut_written = sorted(_RecStore.last.names)
    _, next_out = run_pool(tmp, six_letters, cut_fake(set(), seen_next), "--workers", "3",
                           "--deadline", str(T.time.time() + 3600), store=_RecStore)
    next_cursor = json.load(open(os.path.join(tmp, "cursor.json")))
check("every site started and the last three in flight were cut: the cursor names the first of them",
      sorted(seen_cut) == list("abcdef") and cut_cursor == {"site": "https://d.example"}
      and cut_written == list("abcdef"), (seen_cut, cut_cursor, cut_written))
check("...and the done line says the deadline stopped the step, though every site started",
      "from 6 of 6 sites" in cut_out and "(stopped at the step deadline) (3 site(s) cut short)" in cut_out
      and "not started" not in cut_out, cut_out)
check("the next run starts at the first cut site and skips none of them",
      "resuming at d (site 4 of 6)" in next_out and sorted(seen_next) == list("abcdef")
      and "(stopped at the step deadline)" not in next_out, (seen_next, next_out))
check("...and having read every site whole, leaves the cursor where it began",
      next_cursor == {"site": "https://d.example"}, next_cursor)


# An interrupt saves what was read; the site still reading is not finished, so
# the cursor stays on it, and its worker stops before another request.
class _InterruptedStore(_RecStore):
    def upsert(self, ev):
        if ev.name == "b":
            raise KeyboardInterrupt
        super().upsert(ev)


a_stopped, a_out = [], threading.Event()


def interrupt_fake(_session, site, _ids, _deadline, stop, _placer=None):
    if site["name"] == "a":
        a_stopped.append(stop.wait(5))
        a_out.set()
    return [SimpleNamespace(name=site["name"])]


with tempfile.TemporaryDirectory() as tmp:
    rc, out = run_pool(tmp, letters, interrupt_fake, "--workers", "2",
                "--deadline", str(T.time.time() + 3600),
                store=_InterruptedStore)
    a_out.wait(5)
    final = json.load(open(os.path.join(tmp, "cursor.json")))
check("an interrupt saves the store and keeps the cursor on the site still reading",
      rc == 130 and final == {"site": "https://a.example"} and _RecStore.last.saves == 1,
      (rc, final, _RecStore.last.saves))
check("...stops that site's worker, and starts nothing more",
      a_stopped == [True] and "from 2 of 5 sites" in out, (a_stopped, out))


# The whole path, real reader and real store: one Session per worker thread,
# every site's events written, the per-site time on every line, the store moved
# into place whole, and `free_only` still sees the rows the store holds.
class _ThreadSession:
    made = []

    def __init__(self, rows=None):
        self.headers, self.threads, self.closed, self.rows = {}, set(), False, rows
        _ThreadSession.made.append(self)

    def get(self, url, *, params, **kwargs):
        self.threads.add(threading.get_ident())
        # A venue with its own coordinates: these rows are about threads, and
        # `VENUE` is the Calgary block by now, which the placer would geocode.
        rows = self.rows or [row(id=7, title=f"Ride from {urlsplit(url).hostname}",
                          start_date="2099-08-19 06:30:00", venue=dict(RIDE_VENUE))]

        class Response:
            status_code = 200

            def json(self):
                return {"events": rows, "total_pages": 1}
        return Response()

    def close(self):
        self.closed = True


RIDE_VENUE = {"venue": "Valmont Bike Park", "address": "3160 Airport Rd", "city": "Boulder",
              "state": "CO", "country": "United States", "geo_lat": "40.0284", "geo_lng": "-105.2266"}
six = [dict(SITE, name=f"site {n}", base_url=f"https://s{n}.example", crawl_delay=0) for n in range(6)]
with tempfile.TemporaryDirectory() as tmp:
    json.dump({"sites": six}, open(os.path.join(tmp, "cfg.json"), "w"))
    store_path = os.path.join(tmp, "store.json")
    with patch.object(T.requests, "Session", _ThreadSession), redirect_stdout(io.StringIO()) as buf:
        rc = T.main(["--config", os.path.join(tmp, "cfg.json"), "--store", store_path, "--workers", "3"])
    names = sorted(r["name"] for r in T.EventStore(store_path).records.values())
    leftovers = sorted(f for f in os.listdir(tmp) if f.endswith(".tmp"))
kept_lines = [ln for ln in buf.getvalue().splitlines() if ": kept " in ln]
check("every site's events reach the store", rc == 0 and names == sorted(
      f"Ride from s{n}.example" for n in range(6)), names)
# The first Session is Photon's (main's, made before any worker's): unused here,
# since every row has its own coordinates, and closed with the rest.
photon_session, worker_sessions = _ThreadSession.made[0], _ThreadSession.made[1:]
check("each worker has its own Session, and closes it",
      0 < len(worker_sessions) <= 3 and all(len(s.threads) <= 1 and s.closed for s in worker_sessions)
      and not photon_session.threads and photon_session.closed,
      [(len(s.threads), s.closed) for s in _ThreadSession.made])
check("every site's line ends with its time",
      len(kept_lines) == 6 and all(re.search(r"kept 1 events in \d+\.\ds$", ln) for ln in kept_lines),
      kept_lines)
check("the store is written beside itself and moved into place", leftovers == [], leftovers)


# ...and a save that dies half-way leaves the last whole store, which is what the
# move is for: the store is now written every SAVE_EVERY_SECONDS, not once.
class _HalfStore:
    def __init__(self, path, dies):
        self.path, self.dies, self.wrote_to = Path(path), dies, []

    def save(self):
        self.wrote_to.append(self.path.name)
        self.path.write_text('{"events": [' if self.dies else '{"events": []}', encoding="utf-8")
        if self.dies:
            raise OSError("No space left on device")


with tempfile.TemporaryDirectory() as tmp:
    store_path = os.path.join(tmp, "feeds_events.json")
    open(store_path, "w").write('{"events": [{"name": "kept"}]}')
    half = _HalfStore(store_path, dies=True)
    try:
        T._save_store(half)
        raised = False
    except OSError:
        raised = True
    survived = open(store_path).read()
    whole = _HalfStore(store_path, dies=False)
    T._save_store(whole)
    replaced = open(store_path).read()
    leftovers = sorted(f for f in os.listdir(tmp) if f.endswith(".tmp"))
check("a save that dies half-way leaves the last whole store",
      raised and half.wrote_to == ["feeds_events.json.tmp"] and survived == '{"events": [{"name": "kept"}]}'
      and half.path == Path(store_path), (raised, half.wrote_to, survived, half.path))
check("...and the next whole save takes its place",
      whole.wrote_to == ["feeds_events.json.tmp"] and replaced == '{"events": []}' and leftovers == [],
      (whole.wrote_to, replaced, leftovers))

with tempfile.TemporaryDirectory() as tmp:
    site = dict(SITE, crawl_delay=0, free_only=True, currency="USD")
    json.dump({"sites": [site]}, open(os.path.join(tmp, "cfg.json"), "w"))
    store_path = os.path.join(tmp, "store.json")
    for cost in ("Free", "12.50"):
        rows = [row(id=541, start_date="2099-08-19 06:30:00", cost=cost)]
        with patch.object(T.requests, "Session", lambda: _ThreadSession(rows)), \
             redirect_stdout(io.StringIO()) as buf:
            T.main(["--config", os.path.join(tmp, "cfg.json"), "--store", store_path])
    details = [r.get("source_details") for r in T.EventStore(store_path).records.values()]
check("main reads a free_only site's known rows first, so a turn to paid still lands",
      len(details) == 1 and details[0].get("free") is False and "kept 1 events" in buf.getvalue(),
      (details, buf.getvalue()))

with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"TRIBE_WORKERS": "1"}):
    rc, out = run_pool(tmp, sites, lambda *a: [])
check("TRIBE_WORKERS sets the default", "(1 at once," in out, out)


# --- a street abroad, placed inside its own town (2026-10-25) -----------------
# The sync's geocoder is US Census and a coordless row is dropped there, so a
# venue outside the US with a street and a town but no geo_lat, and no block
# standing in for it, never reached the map. StreetPlacer geocodes it through
# Photon (make_geocode) and keeps the answer only inside the row's own town.
import mapsee_supabase_sync as SYNC

check("the placer's Census countries are the sync's, so it never takes a Census row",
      T.CENSUS_COUNTRIES == SYNC.CENSUS_COUNTRIES, T.CENSUS_COUNTRIES ^ SYNC.CENSUS_COUNTRIES)
attempts = {
    # Today's Family: the first part alone is the school at no. 460.
    "460 Concession Street, Entrance at side door of building off East 19th Street":
        ["460 Concession Street, Entrance at side door of building off East 19th Street",
         "460 Concession Street"],
    # The church in brackets is why Photon found nothing (105 rows).
    "18 Chapman Street West (Grace and Woodhouse United Church)": ["18 Chapman Street West"],
    # Libraries Unlimited's "Library, building, street": the last part.
    "Bideford Library, Arts Centre, The Quay": ["Bideford Library, Arts Centre, The Quay", "The Quay"],
    "Exmouth Library, 40 Exeter Rd": ["Exmouth Library, 40 Exeter Rd", "40 Exeter Rd"],
    # A bare number is no street, nor a last part with a number in it.
    "Calle Sagra, 17": ["Calle Sagra, 17"],
    "315 Dundas Street East, Waterdown, ON L0R 2H0 Parking at the back":
        ["315 Dundas Street East, Waterdown, ON L0R 2H0 Parking at the back", "315 Dundas Street East"],
    "Rue des Champs": ["Rue des Champs"],
}
got = {k: T.street_attempts(k) for k in attempts}
check("a street is asked whole, then by its numbered part or its last part, never more than three",
      got == attempts, {k: v for k, v in got.items() if v != attempts[k]})


class _Photon:
    """make_geocode's (geocode, unasked) pair, answering from a table."""

    def __init__(self, answers, unasked=False):
        self.answers, self.asked, self.spent = answers, [], unasked

    def geocode(self, query, suffix):
        self.asked.append(query + suffix)
        return self.answers.get(query + suffix)

    def placer(self, deadline=0.0):
        return T.StreetPlacer(self.geocode, lambda: self.spent, deadline)


# Photon's own answers, 2026-10-25. A Canadian postcode is one block face, and
# the school at no. 460 sits on its point: 0.01 m from it.
HAMILTON = (43.240988, -79.8562996)           # "L9A1C3 Hamilton, Canada": place=postcode
HAMILTON_NODE = (43.2560802, -79.8728583)     # "Hamilton, Canada": place=city, 2.2 km off
ARMSTRONG = (43.240988, -79.8562997)          # "460 Concession Street, L9A1C3 Hamilton, Canada"
GLA = {"venue": "G.L Armstrong", "zip": "L9A1C3", "city": "Hamilton", "province": "Ontario",
       "country": "Canada",
       "address": "460 Concession Street, Entrance at side door of building off East 19th Street"}
GLA_SUFFIX = ", L9A1C3 Hamilton, Canada"
ON = dict(SITE, name="Today's Family", category="kids")


def drop_in(n=1, **venue):
    return {"id": n, "title": "EarlyON Drop-In", "start_date": "2026-10-27 09:30:00",
            "venue": dict(GLA, **venue)}


photon = _Photon({"L9A1C3 Hamilton, Canada": HAMILTON, "Hamilton, Canada": HAMILTON_NODE,
                  "460 Concession Street" + GLA_SUFFIX: ARMSTRONG})
ev = T.to_event(drop_in(), ON)
how = photon.placer().place(ev, drop_in()["venue"])
check("a coordless Canadian row is placed at its street, found by its numbered part,"
      " though it sits on its postcode's point",
      how == T.PLACED and (ev.latitude, ev.longitude) == ARMSTRONG, (how, ev.latitude, ev.longitude))
check("...asking the town, the whole street, its numbered part and the town alone, once each",
      photon.asked == ["L9A1C3 Hamilton, Canada", GLA["address"] + GLA_SUFFIX,
                       "460 Concession Street" + GLA_SUFFIX, "Hamilton, Canada"], photon.asked)
check("the placed row keeps its fingerprint, which never read the coordinates",
      ev.fingerprint == T.to_event(drop_in(), ON).fingerprint)
record = ev.as_record("now")
check("...and the sync keeps the point: a Canadian row is not one Census may move",
      SYNC._census_parts(record) is None and to_row(record, "fixture-host").get("lat") == ARMSTRONG[0],
      (SYNC._census_parts(record), to_row(record, "fixture-host").get("lat")))

# Hamilton, New Zealand: '53 Wellington Street, Hamilton East' came back in
# Wellington (docs/agents/geocoding-and-addresses.md, 2026-10-23).
nz = _Photon({"3216 Hamilton, New Zealand": (-37.7926, 175.2950),
              "53 Wellington Street, 3216 Hamilton, New Zealand": (-41.2865, 174.7762)})
ev = T.to_event({"id": 2, "title": "Market", "start_date": "2026-11-01 09:00:00",
                 "venue": {"venue": "Hall", "address": "53 Wellington Street", "city": "Hamilton",
                           "zip": "3216", "country": "New Zealand"}}, SITE)
how = nz.placer().place(ev, T._obj({"address": "53 Wellington Street", "city": "Hamilton",
                                    "zip": "3216", "country": "New Zealand"}))
check("an answer in another city is refused, and the row stays coordless",
      how == "the geocoder answered outside the town" and ev.latitude is None, (how, ev.latitude))

# Photon, asked for a street it does not know, answers with the town: the very
# point it gives for the town alone, or for a town-wide postcode. Measured
# 2026-10-25: "Secret Harbour Blvd, 6173 Secret Harbour" is the suburb's node.
town = _Photon({"L9A1C3 Hamilton, Canada": HAMILTON, "Hamilton, Canada": HAMILTON_NODE,
                "460 Concession Street" + GLA_SUFFIX: HAMILTON_NODE})
ev = T.to_event(drop_in(), ON)
how = town.placer().place(ev, drop_in()["venue"])
check("an answer on the town's own node is the town, not the street",
      how == "the geocoder answered with the town itself" and ev.latitude is None, (how, ev.latitude))
AU = {"address": "Secret Harbour Blvd", "city": "Secret Harbour", "zip": "6173", "country": "Australia"}
SECRET_HARBOUR = (-32.4009024, 115.7529313)
au = _Photon({"6173 Secret Harbour, Australia": SECRET_HARBOUR, "Secret Harbour, Australia": SECRET_HARBOUR,
              "Secret Harbour Blvd, 6173 Secret Harbour, Australia": SECRET_HARBOUR})
ev = T.to_event({"id": 4, "title": "Pram walk", "start_date": "2026-11-02 09:00:00", "venue": AU}, SITE)
check("an answer on a town-wide postcode's point is the town too",
      au.placer().place(ev, AU) == "the geocoder answered with the town itself" and ev.latitude is None,
      ev.latitude)
# But in a village the venue is often on the main street, beside the node: 6 of
# 161 venues with their own pins sat 17 to 52 m from it, and a 50 m rule cost
# five of them. Blyth's library, 422 Queen St, is a house 26 m from the
# village's node and 2 m from the library's own pin.
BLYTH = {"address": "422 Queen St,", "city": "Blyth", "zip": "N0M1H0", "country": "Canada"}
blyth = _Photon({"N0M1H0 Blyth, Canada": (43.7365991, -81.4294024), "Blyth, Canada": (43.7365991, -81.4294024),
                 "422 Queen St, N0M1H0 Blyth, Canada": (43.7365241, -81.4290947)})
ev = T.to_event({"id": 5, "title": "Story time", "start_date": "2026-11-02 10:00:00", "venue": BLYTH}, SITE)
check("a house 26 m from its village's node is the house",
      blyth.placer().place(ev, BLYTH) == T.PLACED and ev.latitude == 43.7365241, ev.latitude)
DK = {"address": "Rådhustorvet 6", "city": "Sønderborg", "zip": "6400", "country": "Danmark"}
SONDERBORG = (54.9089186, 9.7897999)
dk = _Photon({"6400 Sønderborg, Danmark": SONDERBORG, "Sønderborg, Danmark": SONDERBORG,
              "Rådhustorvet 6, 6400 Sønderborg, Danmark": (54.909022, 9.788816)})
ev = T.to_event({"id": 3, "title": "Koncert", "start_date": "2026-11-01 19:00:00", "venue": DK}, SITE)
check("...and a house 70 m from a town-wide postcode's point is the house",
      dk.placer().place(ev, DK) == T.PLACED and ev.latitude == 54.909022, ev.latitude)
none = _Photon({})
ev = T.to_event(drop_in(), ON)
check("a town Photon cannot find places nothing, and asks no street",
      none.placer().place(ev, drop_in()["venue"]) == "town not found by the geocoder"
      and none.asked == ["L9A1C3 Hamilton, Canada"], none.asked)

# Never touched: a real geo_lat, a standing block, a US row, a row naming no
# country (both the sync's Census rows), a street with no town of its own.
untouched = _Photon({"L9A1C3 Hamilton, Canada": HAMILTON})
cases = {
    "a real geo_lat": (drop_in(geo_lat="43.25", geo_lng="-79.85"), ON),
    "a standing venue block": (drop_in(), dict(ON, venue={"name": "Centre", "lat": 43.1, "lon": -79.9})),
    "a US row": (drop_in(country="United States"), ON),
    "a row naming no country": (drop_in(country=""), ON),
    "a street whose town is only the site's default": (drop_in(city=""), dict(ON, default_city="Hamilton")),
}
for label, (raw, site) in cases.items():
    ev = T.to_event(raw, site)
    before = (ev.latitude, ev.longitude)
    how = untouched.placer().place(ev, T._obj(raw["venue"]))
    check(f"{label} is not the placer's to place", how is None and (ev.latitude, ev.longitude) == before,
          (how, ev.latitude))
check("...and none of them asked the geocoder anything", untouched.asked == [], untouched.asked)
# Today's Family's 17 rows at Mohawk College name no country; the site's
# default_country is what makes them Canadian rather than the sync's Census rows.
ev = T.to_event(drop_in(country=""), dict(ON, default_country="CA"))
coded = _Photon({})
coded.placer().place(ev, drop_in(country="")["venue"])
check("a site's default_country names the country, as written",
      coded.asked == ["L9A1C3 Hamilton, CA"], coded.asked)
umfa_like = dict(ON, venue={"name": "Central Library", "lat": 43.26, "lon": -79.87, "names": ["Central Library"]})
ev = T.to_event(drop_in(), umfa_like)
how = photon.placer().place(ev, drop_in()["venue"])
check("a block with `names` that does not stand in leaves the row to its own street",
      how == T.PLACED and (ev.latitude, ev.longitude) == ARMSTRONG, (how, ev.latitude))

# Once per venue per run: G.L. Armstrong holds 252 of the 2,454 rows.
counted = _Photon(dict(photon.answers))
placer = counted.placer()
for n in range(252):
    placer.place(T.to_event(drop_in(n), ON), drop_in(n)["venue"])
missing = _Photon({"L9A1C3 Hamilton, Canada": HAMILTON})
placer = missing.placer()
for n in range(3):
    placer.place(T.to_event(drop_in(n), ON), drop_in(n)["venue"])
check("252 rows at one centre ask its questions once",
      len(counted.asked) == 4 and len(set(counted.asked)) == 4, counted.asked)
check("...and a street Photon misses (never cached) once a run, not once a row",
      len(missing.asked) == 3, missing.asked)

# A miss that may be a question never asked: past the deadline only cached
# answers are given, and none over the budget.
for label, clock, want in (("the deadline", 2000.0, T.UNASKED_DEADLINE), ("the budget", 1000.0, T.UNASKED_BUDGET)):
    spent = _Photon({}, unasked=True)
    ev = T.to_event(drop_in(), ON)
    with patch.object(T.time, "time", lambda: clock):
        how = spent.placer(deadline=1500.0).place(ev, drop_in()["venue"])
    check(f"a miss after {label} says so", how == want, how)


class _SiteSession:
    def __init__(self, rows):
        self.rows = rows

    def get(self, url, *, params, **kwargs):
        rows = self.rows

        class Response:
            status_code = 200

            def json(self):
                return {"events": rows, "total_pages": 1}
        return Response()


wellington = {"address": "1 Far Street", "city": "Hamilton", "zip": "L9A1C3", "country": "Canada"}
site_rows = [drop_in(1), drop_in(2), drop_in(3, **wellington), drop_in(4, country="US"),
             drop_in(5, geo_lat="43.3", geo_lng="-79.8")]
far = _Photon(dict(photon.answers, **{"1 Far Street" + GLA_SUFFIX: (45.42, -75.69)}))
with redirect_stdout(io.StringIO()) as buf:
    got = T.ingest_site(_SiteSession(site_rows), dict(ON, crawl_delay=0), placer=far.placer())
check("a site's line counts its placed rows and why the others were not",
      "kept 5 events (2 placed by a geocoded street) (1 not placed: 1 the geocoder answered outside the town) in "
      in buf.getvalue() and got.cut == "", (buf.getvalue(), got.cut))
check("...and only the placed rows carry the street's point",
      [(e.latitude, e.longitude) for e in got] == [ARMSTRONG, ARMSTRONG, (None, None), (None, None), (43.3, -79.8)],
      [(e.latitude, e.longitude) for e in got])
for label, clock, cut in (("the deadline", 2000.0, "stopped at the deadline before geocoding 2 row(s)"),
                          ("the budget", 1000.0, "")):
    spent = _Photon({}, unasked=True)
    with patch.object(T.time, "time", lambda: clock), redirect_stdout(io.StringIO()) as buf:
        got = T.ingest_site(_SiteSession(site_rows[:2]), dict(ON, crawl_delay=0), deadline=1500.0,
                            placer=spent.placer(deadline=1500.0))
    check(f"rows left unplaced by {label} " + ("cut the site, so the next run starts at it" if cut
                                                else "do not cut it: the budget is the whole job's"),
          got.cut == cut and len(got) == 2, (got.cut, buf.getvalue()))


class _Exploding:
    def place(self, nev, v, site=None):
        raise RuntimeError("boom")


with redirect_stdout(io.StringIO()) as buf:
    got = T.ingest_site(_SiteSession(site_rows[:2]), dict(ON, crawl_delay=0), placer=_Exploding())
check("a placer that raises costs the placement, never the site's rows",
      len(got) == 2 and "(2 not placed: 2 geocoder failed (RuntimeError))" in buf.getvalue(), buf.getvalue())


# A whole run, with the real make_geocode (mapsee_ingest_ics's cache, budget
# and pacing) over a fake Photon: three workers, one Photon request at a time,
# the answers kept in the cache file, and nothing written when nothing is asked.
import mapsee_ingest_ics as ICS


class _World:
    """Every Session main makes: three Tribe sites and Photon, by host."""
    lock, inflight, most, photon_asked = threading.Lock(), [0], [0], []
    country = "Canada"
    points = {"L9A1C3 Hamilton, Canada": HAMILTON, "Hamilton, Canada": HAMILTON_NODE}

    def __init__(self):
        self.headers = {}

    def get(self, url, *, params, **kwargs):
        host = urlsplit(url).hostname
        if host == "photon.komoot.io":
            with _World.lock:
                _World.inflight[0] += 1
                _World.most[0] = max(_World.most[0], _World.inflight[0])
                _World.photon_asked.append(params["q"])
            threading.Event().wait(0.05)        # not time.sleep: the run patches it out
            with _World.lock:
                _World.inflight[0] -= 1
            point = _World.points.get(params["q"])
            features = [{"geometry": {"coordinates": [point[1], point[0]]}}] if point else []

            class Answer:
                status_code = 200

                def raise_for_status(self):
                    pass

                def json(self):
                    return {"features": features}
            return Answer()
        n = int(host[1])
        rows = [dict(drop_in(10 * n + k, address=f"{100 * n + 1} Main Street West", country=_World.country),
                     title=f"Drop-In {n}", start_date=f"2026-10-2{k} 09:30:00") for k in range(3)]

        class Response:
            status_code = 200

            def json(self):
                return {"events": rows, "total_pages": 1}
        return Response()

    def close(self):
        pass


for n in (1, 2, 3):
    _World.points[f"{100 * n + 1} Main Street West, L9A1C3 Hamilton, Canada"] = (43.25 - n / 100, -79.86)
abroad = [dict(ON, name=f"centre {n}", base_url=f"https://s{n}.example", crawl_delay=0) for n in (1, 2, 3)]


def world_run(tmp, config_sites, *extra):
    json.dump({"sites": config_sites}, open(os.path.join(tmp, "cfg.json"), "w"))
    store_path = os.path.join(tmp, "store.json")
    _World.photon_asked = []
    with patch.object(T, "make_geocode", _REAL_MAKE_GEOCODE), patch.object(T.requests, "Session", _World), \
         patch.object(ICS.time, "sleep", lambda s: None), redirect_stdout(io.StringIO()) as buf:
        T.main(["--config", os.path.join(tmp, "cfg.json"), "--store", store_path, "--workers", "3", *extra])
    return T.EventStore(store_path).records.values(), buf.getvalue()


cache_file = ICS.GEO_CACHE_PATH
with tempfile.TemporaryDirectory() as tmp, patch.dict(ICS._GEO_CACHE, clear=True):
    if os.path.exists(cache_file):
        os.remove(cache_file)
    records, out = world_run(tmp, abroad)
    first_asked = list(_World.photon_asked)
    kept = json.load(open(cache_file)) if os.path.exists(cache_file) else {}
    again, out2 = world_run(tmp, abroad)
check("a run places every centre's rows at its own street",
      sorted((r["name"], r["latitude"]) for r in records)
      == sorted((f"Drop-In {n}", 43.25 - n / 100) for n in (1, 2, 3) for _ in range(3))
      and out.count("(3 placed by a geocoded street)") == 3,
      ([(r.get("name"), r.get("latitude")) for r in records], out))
check("...with one Photon request in flight at a time across three workers",
      _World.most[0] == 1 and len(first_asked) == 5, (_World.most[0], first_asked))
check("...and the done line says what Photon cost", "(5 Photon lookup(s), 0 missed)" in out, out)
check("...and its answers kept in the shared cache file",
      kept.get("101 main street west|, l9a1c3 hamilton, canada") == [43.24, -79.86]
      and "l9a1c3 hamilton|, canada" in kept, sorted(kept))
check("the next run asks Photon nothing, and places the same",
      _World.photon_asked == [] and out2.count("(3 placed by a geocoded street)") == 3
      and "Photon lookup" not in out2, (_World.photon_asked, out2))
with tempfile.TemporaryDirectory() as tmp, patch.dict(ICS._GEO_CACHE, clear=True):
    os.remove(cache_file)
    _World.country = "United States"
    records, out = world_run(tmp, abroad)
    _World.country = "Canada"
check("a run with only US rows asks Photon nothing, and writes no cache file",
      _World.photon_asked == [] and not os.path.exists(cache_file)
      and all(r["latitude"] is None for r in records) and "placed" not in out, (_World.photon_asked, out))
# One writer per calendar: the ics config main is given reads centre 2's (as
# www., under the root, The Events Calendar's own export), so its rows stay as
# they were before there was a placer, and Photon is never asked their street.
with tempfile.TemporaryDirectory() as tmp, patch.dict(ICS._GEO_CACHE, clear=True):
    if os.path.exists(cache_file):
        os.remove(cache_file)
    ics_cfg = os.path.join(tmp, "ics.json")
    json.dump([{"name": "centre 2", "url": "https://www.S2.example/?post_type=tribe_events&ical=1"}],
              open(ics_cfg, "w"))
    records, out = world_run(tmp, abroad, "--ics-config", ics_cfg)
check("a run leaves the rows of a calendar the ics adapter reads where they were, and places the rest",
      sorted((r["name"], r["latitude"]) for r in records)
      == sorted([(f"Drop-In {n}", 43.25 - n / 100) for n in (1, 3) for _ in range(3)]
                + [("Drop-In 2", None)] * 3)
      and "(3 not placed: 3 not geocoded: ics_sources.json reads this calendar)" in out
      and not any("201 Main Street West" in q for q in _World.photon_asked),
      ([(r.get("name"), r.get("latitude")) for r in records], _World.photon_asked, out))


# The four leads, as their own APIs and Photon answered on 2026-10-25
# (fixtures/tribe_abroad/leads.json): every question the placement asks must be
# one recorded, and every row lands where it did in the dry run.
LEADS = json.load(open(Path(__file__).parent / "fixtures" / "tribe_abroad" / "leads.json", encoding="utf-8"))
recorded, unrecorded = LEADS["photon"], []


def replay(query, suffix):
    if query + suffix not in recorded:
        unrecorded.append(query + suffix)
        return None
    point = recorded[query + suffix]
    return tuple(point) if point else None


lead_placer = T.StreetPlacer(replay, lambda: False)
where, lines = {}, []
for entry in LEADS["sites"]:
    with redirect_stdout(io.StringIO()) as buf:
        got = T.ingest_site(_SiteSession(entry["rows"]), dict(entry["site"], crawl_delay=0), placer=lead_placer)
    lines.append(buf.getvalue().strip())
    for raw, ev in zip(entry["rows"], got):
        where[T._obj(raw["venue"]).get("venue") or "(no venue)"] = (ev.latitude, ev.longitude)
want = {
    "Waterdown": (43.3338473, -79.892598),                       # 315 Dundas Street East, its first part
    "G.L Armstrong": (43.240988, -79.8562997),                   # the school at no. 460
    "Lakewood (Port Dover)": (42.78727791086956, -80.20488201956522),   # the church in brackets dropped
    "Mohawk College": (43.2385213, -79.888144),                  # no country but the site's CA
    "Virtual EarlyON": (None, None),                             # "Virtual via Zoom", no town
    "(no venue)": (None, None),
    "St Thomas Library": (50.716475775, -3.5394476625),          # "Emmanuel Rd": EX2 9AZ's point
    "Bideford Library": (51.0181969, -4.2044537),                # "The Quay"
    "Exmouth Library": (50.6217903, -3.4108492),
    "Sidmouth Library": (None, None),                            # "EX12 2LT Sidmouth" is in Seaton
    "The First Unitarian Church of Hamilton": (43.2573088, -79.8905782),
    "Salle Polyvalente du Fronhof": (48.5856614, 7.4377708),     # Rue des Champs, 67310 Balbronn, FR
}
check("the four leads' real rows land where Photon put them in the dry run",
      where == want, {k: (where.get(k), v) for k, v in want.items() if where.get(k) != v})
check("...asking only the questions recorded, and every one of them",
      unrecorded == [] and len(recorded) == 32, (unrecorded, len(recorded)))
check("...and each site's line counts them",
      lines[0].startswith("[tribe] Today's Family - EarlyON drop-ins (Hamilton, Ontario): kept 6 events "
                          "(4 placed by a geocoded street) in ")
      and "kept 4 events (3 placed by a geocoded street) (1 not placed: 1 the geocoder answered "
          "outside the town) in " in lines[1], lines)


# --- a mailing address, and a Zoom link, are not places (2026-10-25) ----------
# Coffs Harbour Regional Landcare's working bees at Green Bluff Headland give the
# street "PO Box 1730" (5 rows). Photon's answers, recorded that day: the box is
# Coffs Harbour Jetty's post office, 2.6 km from the town's point, so the town
# guard alone kept it, 10.4 km from the headland (-30.2139, 153.1631).
COFFS = (-30.2985996, 153.1094116)            # "2450 Coffs Harbour, Australia" and the town alone
JETTY_PO = (-30.304605, 153.1360274)          # "PO Box 1730, 2450 Coffs Harbour, Australia"
GREEN_BLUFF = (-30.2139375, 153.1630606)
LANDCARE = {"name": "Coffs Harbour Regional Landcare (Coffs Harbour, Australia)",
            "base_url": "https://coffsharbourlandcare.org.au", "category": "volunteer",
            "default_city": "Coffs Harbour", "default_region": "NSW", "default_country": "AU"}
BEE_VENUE = {"venue": "Green Bluff Headland", "address": "PO Box 1730", "city": "Coffs Harbour",
             "zip": "2450", "country": "Australia"}


def working_bee(n, **venue):
    return {"id": n, "title": "Green Bluff Landcare 2026", "start_date": f"2026-1{n % 3}-28 08:00:00",
            "categories": [{"slug": "working-bees"}], "venue": dict(BEE_VENUE, **venue)}


check("the post office is a point the town guard alone would keep: inside the town, not on its node",
      T.SAME_POINT_KM < T.km(JETTY_PO, COFFS) < T.STREET_KM and round(T.km(JETTY_PO, GREEN_BLUFF), 1) == 10.4,
      (T.km(JETTY_PO, COFFS), T.km(JETTY_PO, GREEN_BLUFF)))
coffs = _Photon({"2450 Coffs Harbour, Australia": COFFS, "Coffs Harbour, Australia": COFFS,
                 "PO Box 1730, 2450 Coffs Harbour, Australia": JETTY_PO})
ev = T.to_event(working_bee(1), LANDCARE)
how = coffs.placer().place(ev, working_bee(1)["venue"], LANDCARE)
check("a postal box is no place: refused, the row coordless, and nothing asked",
      how == T.NOT_A_PLACE_POSTAL and ev.latitude is None and coffs.asked == [], (how, ev.latitude, coffs.asked))
with redirect_stdout(io.StringIO()) as buf:
    got = T.ingest_site(_SiteSession([working_bee(n) for n in range(5)]), dict(LANDCARE, crawl_delay=0),
                        placer=coffs.placer())
check("...and its site's line counts the five working bees",
      "kept 5 events (5 not placed: 5 not a place: a postal box) in " in buf.getvalue()
      and all(e.latitude is None for e in got), buf.getvalue())
postal = ["PO Box 1730", "P.O. Box 12", "P O Box 5", "POBox 5", "GPO Box 123", "G.P.O. Box 9",
          "Post Office Box 5", "Locked Bag 4", "Private Bag 3020", "Postfach 1234", "Postbus 123",
          "Postboks 12", "Boîte postale 45", "Apartado 123", "Apartado de Correos 45", "Casilla 123",
          "Casilla de Correo 45"]
check("every common form of a postal box is one, and asks nothing",
      all(T.street_attempts(p) == [] for p in postal), [p for p in postal if T.street_attempts(p)])
streets = ["Box Hill Road", "Calle de la Casilla", "Plaza La Casilla", "Postfachweg 3", "Po Valley Rd",
           "Postbusstraat 2", "Via Po 3", "Bp. 13. ker", "Calle Sagra,17", "Rue des Champs"]
check("...and a street with one of those words in it is still a street, asked as written",
      all(T.street_attempts(s)[0] == s for s in streets), [s for s in streets if T.street_attempts(s)[:1] != [s]])
check("a street beside a postal box is asked without the box",
      T.street_attempts("12 Main St, PO Box 4") == ["12 Main St"]
      and T.street_attempts("Green Bluff Headland, PO Box 1730") == ["Green Bluff Headland"],
      (T.street_attempts("12 Main St, PO Box 4"), T.street_attempts("Green Bluff Headland, PO Box 1730")))
# Today's Family's 25 Virtual EarlyON rows say "Virtual via Zoom; no physical
# location" and name no town, which is all that kept them from Photon.
zoom = _Photon(dict(photon.answers))
ev = T.to_event(drop_in(address="Virtual via Zoom; no physical location"), ON)
how = zoom.placer().place(ev, drop_in(address="Virtual via Zoom; no physical location")["venue"], ON)
check("an online \"street\" in a real town is no place either, and asks nothing",
      how == T.NOT_A_PLACE_ONLINE and ev.latitude is None and zoom.asked == [], (how, zoom.asked))


# --- one writer per calendar (2026-10-25) --------------------------------------
# ajax.ca, bairrobenfica.pt, torrent.es and teruel.es are in tribe_sources.json
# with no block AND in ics_sources.json, whose rows were the only ones on the
# map. The two adapters key one event apart (24 of 24 Ajax events), so a REST
# row placed here would be a second pin beside each stored ics row.
tmp_dir = tempfile.mkdtemp(prefix="tribe-ics-")
CAL = T.ics_calendars(os.path.join(tmp_dir, "missing.json"))
check("a missing ics config claims nothing", CAL == {}, CAL)
bad_cfg = os.path.join(tmp_dir, "broken.json")
open(bad_cfg, "w").write("{not json")
check("...nor does a broken one", T.ics_calendars(bad_cfg) == {})
cal_cfg = os.path.join(tmp_dir, "ics.json")
json.dump([{"url": "https://www.ajax.ca/?post_type=tribe_events&ical=1&eventDisplay=list"},
           {"url": "https://extension.wsu.edu/thurston/events/category/mg/?ical=1"},
           {"url": "https://Example.org/events/?ical=1"}, {"name": "no url"}, "not an entry"],
          open(cal_cfg, "w"))
CAL = T.ics_calendars(cal_cfg)
claims = {
    "https://ajax.ca": True,                          # www. and the export's query aside
    "https://www.ajax.ca/": True,
    "https://extension.wsu.edu/thurston": True,       # the feed is under this site's path
    "https://extension.wsu.edu/snohomish": False,     # another calendar on the same host
    "https://example.org": True,                      # host case aside
    "https://example.org/events": True,
    "https://example.org/blog": False,
    "https://ajax.ca.example": False,
    "": False,
}
got = {b: T.read_by_ics(b, CAL) for b in claims}
check("an ics feed claims a Tribe site on its own host, at or under the site's path",
      got == claims, {b: g for b, g in got.items() if g != claims[b]})
AJAX = {"name": "Ajax", "base_url": "https://ajax.ca", "category": "community", "default_country": "CA"}
AJAX_ARTS = {"venue": "Ajax Centre for the Arts", "address": "105 Bayly Street East", "city": "Ajax",
             "zip": "L1S 1P2", "country": "Canada"}
claimed = _Photon({})
ev = T.to_event({"id": 9, "title": "Ajax Superstar", "start_date": "2026-11-14 18:00:00", "venue": AJAX_ARTS}, AJAX)
how = T.StreetPlacer(claimed.geocode, lambda: False, 0.0, CAL).place(ev, AJAX_ARTS, AJAX)
check("a row of a calendar the ics adapter reads is left to it, and nothing is asked",
      how == T.ICS_READS and ev.latitude is None and claimed.asked == [], (how, claimed.asked))
how = T.StreetPlacer(claimed.geocode, lambda: False, 0.0, CAL).place(
    ev, AJAX_ARTS, dict(AJAX, base_url="https://ajax-arts.example"))
check("...while the same street on a calendar it does not read is asked",
      how == "town not found by the geocoder" and claimed.asked == ["L1S 1P2 Ajax, Canada"], (how, claimed.asked))

# The live configs, since 2026-11-01: NO Tribe site shares a calendar with an
# ics feed. The 32 that did were handed to the REST route, which is the fuller
# writer: the plugin's iCal export caps at 30 upcoming where the route pages
# the whole calendar (chattlibrary.org 831 events against 30, Miami Beach 503,
# Godalming 114, FortWhyte 98), and catalog_curate.mirror_of now keeps a new
# export off a site whose route is configured (test_curate_mirror.py). The
# yield above still protects a pair that slips through by hand. The four with
# no block are placed by the street placer now; their stored ics rows stay
# beside the REST rows until they are past (sync-eventstore-and-paging.md).
LIVE_ICS = T.ics_calendars()
LIVE_SITES = json.load(open(Path(__file__).parent / "tribe_sources.json", encoding="utf-8"))["sites"]
shared = [s["name"] for s in LIVE_SITES if T.read_by_ics(s.get("base_url"), LIVE_ICS)]
check("no live Tribe site shares a calendar with a live ics feed: the REST route is the writer",
      shared == [], shared)
hosts = {T._calendar_at(s["base_url"])[0] for s in LIVE_SITES}
check("...and the four that the ics rows alone used to put on the map are still read, by their route",
      {"ajax.ca", "bairrobenfica.pt", "torrent.es", "teruel.es"} <= hosts)

# The GSC address warning is a real source gap, not permission to alter the
# venue/city fingerprint. The official club contact page supplies this address.
manly = next(site for site in LIVE_SITES if site["base_url"] == "https://www.manlyleagues.com.au")
manly_payload = {"id": 4242, "title": "Club fixture", "start_date": "2099-11-12 19:00:00",
                 "venue": {"venue": "Manly Warringah Rugby League Club",
                           "geo_lat": -33.7601539, "geo_lng": 151.2777952}}
manly_old = deepcopy(manly)
for field in ("address", "region", "postal_code", "country"):
    manly_old["venue"].pop(field, None)
original, enriched = T.to_event(manly_payload, manly_old), T.to_event(manly_payload, manly)
check("Manly's source address reaches the listing without inventing a city key",
      (enriched.address, enriched.region, enriched.postal_code, enriched.city) ==
      ("563 Pittwater Road, Brookvale", "NSW", "2100", None))
check("Manly's address repair keeps identity, venue name and pin",
      (enriched.source_id, enriched.fingerprint, enriched.venue_name, enriched.latitude, enriched.longitude) ==
      (original.source_id, original.fingerprint, original.venue_name, original.latitude, original.longitude))
manly_written = to_row(enriched.as_record("now"), "fixture-host")
check("Manly's address reaches the actual database payload",
      (manly_written["street_address"], manly_written["region_name"], manly_written["postal_code"]) ==
      ("563 Pittwater Road, Brookvale", "NSW", "2100"))


# --------------------------------------------------------------------------- #
# a point several venues share is not any one venue's (2026-11-15)
# --------------------------------------------------------------------------- #
# Marhaba Qatar's REST read, as it came: 8 venue ids, 7 names (the convention
# centre twice), all on Qatar's centroid with no street; and Doha's centroid
# under the exhibition centre's three spellings and one hotel.
QATAR, DOHA = ("25.354826", "51.183884"), ("25.2854473", "51.5310398")
QA_SITE = {"name": "Marhaba", "base_url": "https://marhaba.example", "category": "community",
           "default_city": "Doha", "default_country": "QA", "crawl_delay": 0}


def qa(n, venue, point, **extra):
    v = {"id": 1000 + n, "venue": venue, "country": "Qatar",
         "geo_lat": point[0], "geo_lng": point[1]}
    v.update(extra)
    return {"id": n, "title": f"Show {n}", "start_date": "2026-12-01 19:00:00", "venue": v}


link_event = dict(qa(31, "Reserve", QATAR), website="https://tickets.example/series",
                  url="https://reserve.example/event/jan-8")
check("a shared registration URL remains the default",
      T.to_event(link_event, QA_SITE).ticket_url == link_event["website"])
check("a date-specific source exposes the organizer's individual status page",
      T.to_event(link_event, dict(QA_SITE, prefer_event_url=True)).ticket_url == link_event["url"])
with redirect_stdout(io.StringIO()):
    one = T.ingest_site(_SiteSession([link_event, qa(32, "Reserve", QATAR)]), dict(QA_SITE, skip_ids=[31]))
check("skip only the known duplicate occurrence", [e.source_id for e in one] == ["32"])

centroid = [qa(1, "Aspire Zone", QATAR), qa(2, "Doha Golf Club", QATAR),
            qa(3, "Qatar National Convention Centre", QATAR),
            dict(qa(4, "Qatar National Convention Centre", QATAR), venue=dict(
                qa(4, "Qatar National Convention Centre", QATAR)["venue"], id=999)),
            qa(5, "Lusail International Circuit", QATAR), qa(6, "Katara Cultural Village", QATAR),
            qa(7, "Grand Hyatt Doha Hotel", QATAR),
            qa(8, "Sheraton Doha Resort &#038; Convention Hotel", QATAR)]
spellings = [qa(11, "Doha Exhibition &#038; Convention Center (DECC)", DOHA),
             qa(12, "Doha Exhibition and Convention Center (DECC)", DOHA),
             qa(13, "Doha Exhibition and Convention Centre (DECC)", DOHA),
             qa(14, "Hotel Park – Sheraton", DOHA)]
own = qa(21, "Four Seasons Hotel Doha", ("25.2621282", "51.4649408"), address="Al Daibel Room")
got = T.shared_points(centroid + spellings + [own])
check("7 venues on one point with no street: the point is nobody's",
      got == {(25.354826, 51.183884): 7}, got)
check("one venue under three spellings and one more venue is 2, not 4: Doha's point stands at 3",
      (25.2854473, 51.5310398) not in got and T.shared_points(spellings, at_least=2)
      == {(25.2854473, 51.5310398): 2}, T.shared_points(spellings, at_least=2))
room = [qa(31, "Qatar National Convention Centre", QATAR),
        qa(32, "Qatar National Convention Centre, Auditorium 3", QATAR),
        qa(33, "Katara Cultural Village", QATAR)]
check("a room of a venue is that venue: 3 names, 2 venues", T.shared_points(room) == {},
      T.shared_points(room))
# The National Hispanic Cultural Center, Albuquerque (configured), 2026-11-15:
# four rooms on one point, one street written three ways. 20 of its 29 rows.
nhcc = [qa(41, "Roy E. Disney Center for Performing Arts: Albuquerque Journal Theatre", DOHA,
           address="1701 4th St SW"),
        qa(42, "NHCC Torreón", DOHA, address="1701 4th street SW"),
        qa(43, "Visual Arts Corridor", DOHA, address="1701 4th Street SW"),
        qa(44, "Roy E. Disney Center for Performing Arts: Wells Fargo Auditorium", DOHA,
           address="")]
check("a campus keeps its point: four rooms giving one street, however it is spelled",
      T.shared_points(nhcc) == {}, T.shared_points(nhcc))
apart = [dict(r, venue=dict(r["venue"], address=f"{n} Other Street"))
         for n, r in enumerate(nhcc, 1)]
check("...and the same four names on four streets do not",
      T.shared_points(apart) == {(25.2854473, 51.5310398): 4}, T.shared_points(apart))
odd = [None, "row", 7, {"venue": []}, {"venue": [qa(51, "A", QATAR)["venue"]]},
       {"venue": {"venue": "B", "geo_lat": "0", "geo_lng": "0"}}, {"venue": False}]
check("shared_points reads every shape the plugin sends without raising",
      T.shared_points(odd) == {}, T.shared_points(odd))

with redirect_stdout(io.StringIO()) as buf:
    got = T.ingest_site(_SiteSession(centroid + spellings + [own]), QA_SITE)
check("ingest_site drops the shared point from its 8 rows and keeps every row",
      len(got) == 13 and [e.latitude for e in got[:8]] == [None] * 8, [e.latitude for e in got])
check("...and leaves the spellings' point, and a venue's own, as they were",
      [e.latitude for e in got[8:]] == [25.2854473] * 4 + [25.2621282], [e.latitude for e in got[8:]])
check("...and its line says how many rows lost a point, and why",
      "(8 row(s) on 1 point(s) shared by 7 venues: coordinates dropped)" in buf.getvalue(),
      buf.getvalue())
bare = deepcopy(centroid[0])
for k in ("geo_lat", "geo_lng"):
    bare["venue"].pop(k)
check("a dropped row is the row the venue would make with no geo at all",
      got[0].as_record("now") == T.to_event(bare, QA_SITE).as_record("now"),
      (got[0].as_record("now"), T.to_event(bare, QA_SITE).as_record("now")))

# A town or a country in the address field is what put these venues on the
# centroid, so it does not make them a campus, from one venue or from two.
lusail = [dict(r, venue=dict(r["venue"], address="Lusail")) if n < 2 else r
          for n, r in enumerate(centroid)]
check("7 venues on a centroid and 2 giving only a town ('Lusail') still lose the point",
      T.shared_points(lusail) == {(25.354826, 51.183884): 7}, T.shared_points(lusail))
saint_town = [dict(r, venue=dict(r["venue"], address="Saint-Denis")) if n < 2 else r
              for n, r in enumerate(centroid)]
check("...and so does a town named for a saint, though Saint and Street are both St",
      T.shared_points(saint_town) == {(25.354826, 51.183884): 7}, T.shared_points(saint_town))
one = [dict(r, venue=dict(r["venue"], address="1 Al Corniche Street")) if n == 0 else r
       for n, r in enumerate(centroid)]
check("...and a street that one venue of 7 gives is not a campus's",
      T.shared_points(one) == {(25.354826, 51.183884): 7}, T.shared_points(one))
two = [qa(61, "Children's Library", DOHA, address="1 Library Way"),
       qa(62, "Teen Room", DOHA, address="1 Library Way"), qa(63, "Makerspace", DOHA)]
check("two rooms giving one street and a third giving none are a campus",
      T.shared_points(two) == {}, T.shared_points(two))
for label, addresses in (
        ("Fourth is 4th", ("1701 4th St SW", "1701 Fourth Street SW", "1701 4th St SW")),
        ("Saint is St, and an apostrophe joins", ("10 St. Mary's Rd", "10 Saint Mary's Road",
                                                  "10 St Marys Rd")),
        ("a suite or a town after the street is the same street",
         ("100 Arts Plaza", "100 Arts Plaza, Suite 2", "100 Arts Plaza, Boulder, CO"))):
    rooms = [qa(70 + n, name, DOHA, address=a)
             for n, (name, a) in enumerate(zip(("Main Stage", "Studio Theater", "Gallery"),
                                               addresses))]
    check(f"a campus keeps its point: {label}", T.shared_points(rooms) == {},
          T.shared_points(rooms))
saints = [qa(81, "St. Mary's Church", DOHA), qa(82, "Saint Mary's Church", DOHA),
          qa(83, "St Marys Church", DOHA)]
check("one church spelled three ways is one venue", T.shared_points(saints, at_least=2) == {},
      T.shared_points(saints, at_least=2))
museum = [qa(91, "Museum of Art", DOHA), qa(92, "The Art Museum Studio", DOHA),
          qa(93, "The Art Museum Cafe", DOHA)]
check("'the' and 'of' are not words of a name: three rooms of one museum are 2 venues",
      T.shared_points(museum) == {}, T.shared_points(museum))

# The address path, exactly as for a venue with no geo: the block where it
# stands in, the StreetPlacer for a street abroad, Census for a US street.
# A block with no `names` is a single-venue site's (_block_stands_in), so it
# takes every coordless row: the expected outcome there, where the venues at
# a dropped point are its rooms. On a many-venue site like this one it would
# put Aspire Zone at Katara, which is why such a site's block lists `names`.
blocked = dict(QA_SITE, venue={"name": "Katara", "lat": 25.3600, "lon": 51.5250})
with redirect_stdout(io.StringIO()):
    got = T.ingest_site(_SiteSession(centroid), blocked)
check("a site's venue block stands in for a dropped point, as for a coordless venue",
      [(e.latitude, e.longitude) for e in got] == [(25.36, 51.525)] * 8,
      [(e.latitude, e.longitude) for e in got])
WEST_BAY = (25.3209, 51.5310)
streets = [dict(r, venue=dict(r["venue"], address=f"{n} Al Corniche Street", city="Doha"))
           for n, r in enumerate(centroid[:3], 1)]
qp = _Photon({"Doha, Qatar": (25.2854, 51.5310),
              "1 Al Corniche Street, Doha, Qatar": WEST_BAY,
              "2 Al Corniche Street, Doha, Qatar": WEST_BAY,
              "3 Al Corniche Street, Doha, Qatar": WEST_BAY})
with redirect_stdout(io.StringIO()) as buf:
    got = T.ingest_site(_SiteSession(streets), QA_SITE, placer=qp.placer())
check("a dropped point abroad with a street of its own goes to the StreetPlacer",
      [(e.latitude, e.longitude) for e in got] == [WEST_BAY] * 3
      and "(3 placed by a geocoded street)" in buf.getvalue(),
      ([(e.latitude, e.longitude) for e in got], buf.getvalue()))
us = [dict(r, venue=dict(r["venue"], address=f"{n} Main St", city="Boulder", country="United States"))
      for n, r in enumerate(centroid[:3], 1)]
with redirect_stdout(io.StringIO()):
    got = T.ingest_site(_SiteSession(us), dict(QA_SITE, default_country="US"),
                        placer=_Photon({}).placer())
check("a dropped US point keeps its street and is left for the sync's Census pass",
      [(e.latitude, e.address) for e in got] == [(None, "1 Main St"), (None, "2 Main St"),
                                                (None, "3 Main St")]
      and SYNC._census_parts(got[0].as_record("now")) is not None,
      [(e.latitude, e.address) for e in got])

# Every page is read before a point is judged: two venues on page 1 and the
# third on page 2 are three.
pages = _BodySession([{"events": centroid[:2], "total_pages": 2},
                      {"events": centroid[4:5], "total_pages": 2}])
with redirect_stdout(io.StringIO()):
    got = T.ingest_site(pages, QA_SITE)
check("a point is judged by every page the run read, not by the page it is on",
      pages.asked == [1, 2] and [e.latitude for e in got] == [None] * 3,
      (pages.asked, [e.latitude for e in got]))
with redirect_stdout(io.StringIO()):
    got = T.ingest_site(_SiteSession(centroid[:2]), QA_SITE)
check("two venues on one point are below the bar: a town venue at its own town's point keeps it",
      [e.latitude for e in got] == [25.354826] * 2, [e.latitude for e in got])

print()
print(f"{'FAILURES: ' + ', '.join(fails) if fails else 'all checks passed'}")
sys.exit(1 if fails else 0)
