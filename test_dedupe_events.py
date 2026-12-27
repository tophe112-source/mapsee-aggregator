#!/usr/bin/env python3
"""mapsee_dedupe_events: which rows are one event, which one survives, and what
the job sends to the database. No network: the rules are pure functions, and
the I/O half runs against a small in-memory PostgREST (FakeRest) that applies
the same filters the real one would, so a write that loses its scope or its
claimed_at guard reaches rows it must not.

Rows are the census's real rows (2026-10-13, ids shortened) plus the guards it
measured, and every production false positive the two reviews of the first
build found (its own report runs re-read by id, and the census replay): one
pin for two centres, booking-platform sessions, listing pages, a long event
beside its first show, the wrong survivor, a 'Canceled:' title. One line per
case; exits non-zero on any failure."""
import contextlib
import io
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from urllib.parse import parse_qsl, unquote, urlsplit

import mapsee_dedupe_events as D
import mapsee_supabase_sync as S

ok = fail = 0


def check(name, cond):
    global ok, fail
    if cond:
        ok += 1
        print(f"  ok   {name}")
    else:
        fail += 1
        print(f"  FAIL {name}")


def row(i, title, start, end, lat, lon, made, link=None, **kw):
    r = {"id": i, "title": title, "starts_at": start, "ends_at": end, "lat": lat, "lon": lon,
         "created_at": made, "link": link, "claimed_at": None, "last_message_at": None, "promoted_until": None}
    r.update(kw)
    return r


NOW = datetime(2026, 10, 13, 16, tzinfo=timezone.utc)
NO_LINKS = {}
mkrow = row                    # `row` is reused as a loop variable further down


def decide(rows, titles_by_link=NO_LINKS, rsvp=()):
    by = {r["id"]: r for r in rows}
    edges = {}
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            arm = D.match(a, b, titles_by_link)
            if arm:
                edges[(a["id"], b["id"])] = arm
    return edges, D.plan(by, edges, set(rsvp), NOW)


print("the reported pair (Discover SLU renamed its event)")
slu = "discoverslu.com/events/halloween-pet-portraits-3-2"
old = row("5ec4afa8", "Halloween Pet Portraits", "2026-10-13T18:00:00+00:00", "2026-10-13T21:00:00+00:00",
          47.620128544072, -122.339691343269, "2026-09-10T12:10:52+00:00", slu)
new = row("36d74bf7", "Halloween Pet Portraits Fundraiser", "2026-10-13T18:00:00+00:00", "2026-10-13T21:00:00+00:00",
          47.620131471803, -122.339691742701, "2026-09-29T13:53:51+00:00", slu)
check("canonical link drops scheme, www and trailing slash",
      D.canonical_link("x\nTickets / info: https://www.discoverslu.com/events/halloween-pet-portraits-3-2/") == slu)
# urlparse raises ValueError on a malformed host; one such row must read as "no
# link", not abort the nightly run or a sync step (verify3, 2026-10-13).
check("a malformed link is no link, never an exception",
      all(D.canonical_link(f"Tickets / info: {u}") is None
          for u in ("https://[object Object]", "https://foo]/x", "https://exa\uff0fmple.com/a")))
edges, p = decide([old, new])
check("same-page", edges == {("5ec4afa8", "36d74bf7"): "same-page"})
check("keeps the newest import (the source's current title)", p[0]["survivor"] == "36d74bf7")
check("hides the old title", p[0]["hide"] == [("5ec4afa8", "same-page")])

print("\nthe reported Seattle University rename (2026-11-19)")
pratt_link = "events.seattleu.edu/event/fireside-chat-with-dr-tia-noelle-pratt-and-fr-lucas-sharma"
pratt_old = row("33ed89b9-b0c7-4013-b369-77fb72bd4dd7", "Fireside Chat with Dr. Tia Noelle Pratt",
                "2026-11-20T00:00:00+00:00", "2026-11-20T01:30:00+00:00", 47.610752, -122.318706,
                "2026-08-24T13:35:47.594219+00:00", pratt_link, category="community",
                place_name="Sinegal Center for Science and Innovation")
pratt_new = row("b9875fc4-a546-4702-9a18-29d43469fc3e",
                "Fireside Chat with Dr. Tia Noelle Pratt & Fr. Lucas Sharma, S.J.",
                "2026-11-20T00:00:00+00:00", "2026-11-20T01:30:00+00:00", 47.610450342764, -122.316865913726,
                "2026-10-26T18:52:53.399799+00:00", pratt_link, category="community",
                place_name="Sinegal Center for Science and Innovation")
check("the two measured coordinates are 142 m apart, inside the existing radius",
      141 < D.metres(pratt_old, pratt_new) < 143)
edges, p = decide([pratt_old, pratt_new])
check("same source page and time match despite title and coordinate changes",
      edges == {(pratt_old["id"], pratt_new["id"]): "same-page"})
check("the current full title survives; only the old shorter title is hidden",
      len(p) == 1 and p[0]["survivor"] == pratt_new["id"]
      and p[0]["hide"] == [(pratt_old["id"], "same-page")] and not p[0]["left"])
check("an RSVP on the older listing preserves that listing",
      decide([pratt_old, pratt_new], rsvp=[pratt_old["id"]])[1][0]["survivor"] == pratt_old["id"])
check("a later occurrence on the same page stays separate",
      D.match(pratt_old, dict(pratt_new, starts_at="2026-11-21T00:00:00+00:00",
                             ends_at="2026-11-21T01:30:00+00:00"), NO_LINKS) is None)

print("\nkinds the census measured")
cpl = "chipublib.bibliocommons.com/events/6a985ed760ccaf01c022dbce"
a = row("5f394f03", "Mindful Yoga", "2026-10-13T15:30:00+00:00", "2026-10-13T16:30:00+00:00", 41.903937, -87.636761, "2026-09-15T13:11:39+00:00", cpl)
b = row("a61187ae", "Mindful Yoga", "2026-10-13T15:30:00+00:00", "2026-10-13T16:30:00+00:00", 41.9041255, -87.6365797, "2026-10-10T12:45:22+00:00", cpl)
check("a0: one library event, two adapters' keys", D.match(a, b, NO_LINKS) == "same-page")
q = "meetup.com/lets-get-quizical-quiz-in-berlin/events/316812402"
a = row("d9635f21", "QUIZ #95.2 @ Bar Degendorff - 15th of October (Start: 7:30pm)", "2026-10-15T17:30:00+00:00", "2026-10-15T20:30:00+00:00", 52.519146, 13.45195, "2026-10-02T17:47:05+00:00", q)
b = row("6b5d49b3", "QUIZ #95.3 @ Bar Degendorff - 15th of October (Start: 7:30pm)", "2026-10-15T17:30:00+00:00", "2026-10-15T19:30:00+00:00", 52.519146, 13.45195, "2026-10-05T19:59:02+00:00", q)
check("a: a renumbered Meetup quiz on its own page", D.match(a, b, NO_LINKS) == "same-page")
eng = "chipublib.bibliocommons.com/events/6a76369d4523092f003589a3"
timed = row("5db05f80", "Learn English/Aprende Inglés", "2026-10-14T15:00:00+00:00", "2026-10-14T18:00:00+00:00", 41.7818915, -87.7035377, "2026-10-12T15:51:17+00:00", eng)
clockless = row("add9716c", "Learn English/Aprende Ingles", "2026-10-14T05:00:00+00:00", "2026-10-15T04:59:59+00:00", 41.7819595, -87.703537, "2026-10-13T14:34:44+00:00", eng)
edges, p = decide([timed, clockless])
check("all-day copy of a timed programme", list(edges.values()) == ["all-day-copy"])
check("the timed row survives although it is OLDER", p[0]["survivor"] == "5db05f80")
a = row("aaf319df", "The Outsiders - New York", "2026-10-15T17:00:00+00:00", "2026-10-15T20:00:00+00:00", 40.75860334138, -73.987222760124, "2026-10-05T20:59:21+00:00", "seatgeek.com/the-outsiders-1-tickets/broadway/2026-10-15-1-pm/18149378")
b = row("a95ffd2f", "The Outsiders", "2026-10-15T17:00:00+00:00", "2026-10-15T20:00:00+00:00", 40.75860334138, -73.987222760124, "2026-10-11T13:01:39+00:00", "ticketmaster.com/the-outsiders-new-york-new-york-10-15-2026/event/z1r9uzruzqgz17jboy")
check("c: SeatGeek and Ticketmaster, city suffix", D.match(a, b, NO_LINKS) == "same-slot")
a = row("039290bc", "Winnipeg Jets at Chicago Blackhawks", "2026-10-16T00:00:00+00:00", "2026-10-16T03:00:00+00:00", 41.881294800595, -87.674217790667, "2026-09-24T17:44:34+00:00", "seatgeek.com/chicago-blackhawks-tickets/x/nhl/18377190")
b = row("0abfdfc1", "Chicago Blackhawks vs. Winnipeg Jets", "2026-10-16T00:00:00+00:00", "2026-10-16T03:00:00+00:00", 41.88124412, -87.67427375, "2026-09-30T12:55:17+00:00", "ticketmaster.com/chicago-blackhawks-vs-winnipeg-jets-chicago-illinois-10-15-2026/event/040064f0903a77c4")
check("c?: home and away written both ways", D.match(a, b, NO_LINKS) == "same-slot")
a = row("b08615b7", "Maybe Happy Ending", "2026-10-15T23:00:00+00:00", "2026-10-16T02:00:00+00:00", 40.756326325793, -73.983454559164, "2026-10-11T13:01:39+00:00", "ticketmaster.com/maybe-happy-ending-new-york-new-york-10-15-2026/event/z1r9uzruzqgz17jbbp")
b = row("e0489ba9", "Maybe Happy Ending", "2026-10-15T23:00:00+00:00", "2026-10-16T02:00:00+00:00", 40.756326325793, -73.983454559164, "2026-10-11T13:01:39+00:00", "ticketmaster.com/event/z7r9jz1a7-jbu")
check("c1: Ticketmaster lists one performance twice (made in one read, two pages)", D.match(a, b, NO_LINKS) == "same-slot")
a = row("822476b6", "Halloween Bar Crawl [20% DISCOUNT PROMO CODE WITHIN]", "2026-10-24T18:00:00+00:00", "2026-10-24T22:00:00+00:00", 38.907192, -77.03687, "2026-10-07T15:22:23+00:00", "meetup.com/dcdinnerbuddies/events/316788434", category="party")
b = row("92725a42", "Halloween Bar Crawl [20% DISCOUNT PROMO CODE WITHIN]", "2026-10-24T18:00:00+00:00", "2026-10-24T21:00:00+00:00", 38.907192, -77.03687, "2026-10-10T14:28:23+00:00", "meetup.com/citysocial/events/316787576", category="fitness")
check("c1: one crawl in two Meetup groups; end and category differ", D.match(a, b, NO_LINKS) == "same-slot")
sg = "seatgeek.com/digable-planets-tickets/seattle-washington-neptune-theatre-wa-2026-10-20-8-pm/concert/18282801"
tm = row("548e7596", "Digable Planets", "2026-10-21T03:00:00+00:00", "2026-10-21T06:00:00+00:00", 47.66126297, -122.31405191, "2026-07-11T05:05:35+00:00", "ticketmaster.com/digable-planets-seattle-washington-10-20-2026/event/0f0064bde2c683dd")
s1 = row("c3cfe55c", "Digable Planets", "2026-10-21T03:00:00+00:00", "2026-10-21T06:00:00+00:00", 47.661217046479, -122.314182641848, "2026-09-07T18:45:35+00:00", sg)
s2 = row("d3df6659", "Digable Planets with Supreme La Rock", "2026-10-21T03:00:00+00:00", "2026-10-21T06:00:00+00:00", 47.661217046479, -122.314182641848, "2026-10-12T21:47:04+00:00", sg)
edges, p = decide([tm, s1, s2])
# Since 2026-11-28 the survivor is Ticketmaster's row, not SeatGeek's newest
# (RESALE): the box office's row is kept and the marketplace's two are hidden.
check("three rows, one show: one survivor (the box office's, not the marketplace's newest), two hidden",
      len(p) == 1 and p[0]["survivor"] == "548e7596" and len(p[0]["hide"]) == 2)
rs = "runsignup.com/race/wa/seattle/greenlake5kandwellnessfestival"
a = row("61798044", "2026 Greenlake 5K and Wellness Festival", "2026-10-24T15:30:00+00:00", "2026-10-24T18:30:00+00:00", 47.681136735505, -122.326798279627, "2026-08-10T08:11:53+00:00", rs)
b = row("4dd31a12", "2026 Green Lake 5K & Wellness Festival", "2026-10-24T15:30:00+00:00", "2026-10-24T18:30:00+00:00", 47.681136735505, -122.326798279627, "2026-10-07T13:33:05+00:00", rs)
check("a spelling change (Greenlake / Green Lake, and / &)", D.match(a, b, NO_LINKS) == "same-page")

print("\nfalse positives the census measured stay apart")
nyc = "data.cityofnewyork.us/d/tvpp-9vvx"
a = row("t1", "Tennis", "2026-10-13T19:00:00+00:00", "2026-10-13T22:00:00+00:00", 40.7, -73.9, "2026-10-01T06:30:00+00:00", nyc)
b = row("t2", "Tennis", "2026-10-13T19:00:00+00:00", "2026-10-13T22:00:00+00:00", 40.7, -73.9, "2026-10-01T06:30:00+00:00", nyc)
check("NYC Parks permits on one dataset link, made in one read", D.match(a, b, NO_LINKS) is None)
ig = "instagram.com/flopsaucemic"
a = row("fc5efca4", "Status Mic @ Secret Pour (in NYC)", "2026-10-13T23:00:00+00:00", "2026-10-14T02:00:00+00:00", 40.6937298, -73.9298052, "2026-08-29T09:57:24+00:00", ig)
b = row("dfef5d8a", "Flopsauce Mic @ Secret Pour (in NYC)", "2026-10-13T23:00:00+00:00", "2026-10-14T02:00:00+00:00", 40.6937298, -73.9298052, "2026-08-29T09:57:24+00:00", ig)
check("two mics sharing one Instagram link, made together", D.match(a, b, NO_LINKS) is None)
tor = "toronto.ca/data/parks/prd/facilities/complex/123"
a = row("p1", "Pickleball, ages 60+", "2026-10-14T14:00:00+00:00", "2026-10-14T16:00:00+00:00", 43.65, -79.38, "2026-09-01T07:00:00+00:00", tor)
b = row("p2", "Cards, ages 60+", "2026-10-14T14:00:00+00:00", "2026-10-14T16:00:00+00:00", 43.65, -79.38, "2026-09-01T07:00:00+00:00", tor)
check("two drop-ins on one centre's timetable page", D.match(a, b, NO_LINKS) is None)
a = row("l1", "Lane Swim Med Tue 17:30", "2026-10-13T16:30:00+00:00", "2026-10-13T17:30:00+00:00", 51.5, -0.1, "2026-09-01T07:00:00+00:00", "book.everyoneactive.com/session/1")
b = row("l2", "Lane Swim Slow Tue 17:30", "2026-10-13T16:30:00+00:00", "2026-10-13T17:30:00+00:00", 51.5, -0.1, "2026-09-20T07:00:00+00:00", "book.everyoneactive.com/session/2")
check("two lanes of one swim (med / slow)", D.match(a, b, NO_LINKS) is None)
a = row("s1", "Starbucks", "2026-10-14T13:00:00+00:00", "2026-10-15T01:00:00+00:00", 48.8566, 2.3522, "2026-09-01T07:00:00+00:00", "starbucks.fr/store")
b = row("s2", "Starbucks", "2026-10-14T13:00:00+00:00", "2026-10-15T01:00:00+00:00", 48.8590, 2.3522, "2026-09-20T07:00:00+00:00", "starbucks.fr/store")
check("two branches 267 m apart", D.match(a, b, NO_LINKS) is None)
a = row("e1", "EarlyON family drop-in", "2026-10-14T13:30:00+00:00", "2026-10-14T15:30:00+00:00", 43.6500, -79.3800, "2026-09-01T07:00:00+00:00", "toronto.ca/earlyon/1")
b = row("e2", "EarlyON family drop-in", "2026-10-14T13:30:00+00:00", "2026-10-14T15:30:00+00:00", 43.6536, -79.3800, "2026-09-20T07:00:00+00:00", "toronto.ca/earlyon/2")
check("one programme at two centres 400 m apart", D.match(a, b, NO_LINKS) is None)
rep = "seattlerep.org/plays/freak-the-mighty"
a = row("m1", "Freak the Mighty", "2026-10-17T21:00:00+00:00", "2026-10-17T23:30:00+00:00", 47.62, -122.35, "2026-09-01T07:00:00+00:00", rep)
b = row("m2", "Freak the Mighty", "2026-10-18T02:30:00+00:00", "2026-10-18T05:00:00+00:00", 47.62, -122.35, "2026-09-20T07:00:00+00:00", rep)
check("matinee and evening on one show page", D.match(a, b, NO_LINKS) is None)
a = row("w1", "Trivia Night", "2026-10-14T02:00:00+00:00", "2026-10-14T04:00:00+00:00", 47.6, -122.3, "2026-09-01T07:00:00+00:00", "bar.example/trivia")
b = row("w2", "Trivia Night", "2026-10-21T02:00:00+00:00", "2026-10-21T04:00:00+00:00", 47.6, -122.3, "2026-09-20T07:00:00+00:00", "bar.example/trivia")
check("weekly occurrences of one series", D.match(a, b, NO_LINKS) is None)
a = row("h1", "Adult Shinny (18+)", "2026-10-14T23:00:00+00:00", "2026-10-15T00:30:00+00:00", 43.66, -79.4, "2026-09-01T07:00:00+00:00", "anc.ca.apm.activecommunities.com/x/1")
b = row("h2", "Adult Shinny (18+) [Goalies]", "2026-10-14T23:00:00+00:00", "2026-10-15T00:30:00+00:00", 43.66, -79.4, "2026-09-20T07:00:00+00:00", "anc.ca.apm.activecommunities.com/x/2")
check("a goalies session beside the skaters' session", D.match(a, b, NO_LINKS) is None)
a = row("k1", "Arts and Crafts", "2026-09-04T00:00:00+00:00", "2026-09-04T01:00:00+00:00", 37.77, -122.42, "2026-08-01T07:00:00+00:00")
b = row("k2", "Tot Arts and Crafts", "2026-09-04T00:00:00+00:00", "2026-09-04T01:00:00+00:00", 37.77, -122.42, "2026-08-20T07:00:00+00:00")
check("no link: a containing title is not enough (Tot Arts and Crafts)", D.match(a, b, NO_LINKS) is None)
a = row("v1", "Knox", "2026-10-14T00:00:00+00:00", "2026-10-14T03:00:00+00:00", 40.7, -73.99, "2026-09-01T07:00:00+00:00", "ticketmaster.com/knox/event/1")
b = row("v2", "VIP Bowling Lane Add On - Knox - Not a Concert Ticket", "2026-10-14T00:00:00+00:00", "2026-10-14T03:00:00+00:00", 40.7, -73.99, "2026-09-20T07:00:00+00:00", "ticketmaster.com/vip/event/2")
check("a ticket add-on never matches (and so never survives)", D.match(a, b, NO_LINKS) is None)
gen = "nycgovparks.org/events"
a = row("g1", "Lane Swim", "2026-10-19T05:30:00+00:00", "2026-10-19T06:30:00+00:00", 51.5, -0.1, "2026-09-01T07:00:00+00:00", gen)
b = row("g2", "Lane Swim", "2026-10-19T05:30:00+00:00", "2026-10-19T06:30:00+00:00", 51.5, -0.1, "2026-09-20T07:00:00+00:00", gen)
check("a link whose path is a listing (/events) is not an event's page", D.match(a, b, NO_LINKS) is None)
busy = {"x.org/p": {"tennis", "basketball", "soccer"}}
a = row("n1", "Tennis", "2026-10-13T19:00:00+00:00", "2026-10-13T21:00:00+00:00", 40.7, -73.9, "2026-09-01T07:00:00+00:00", "x.org/p")
b = row("n2", "Tennis", "2026-10-13T19:00:00+00:00", "2026-10-13T21:00:00+00:00", 40.7, -73.9, "2026-09-20T07:00:00+00:00", "x.org/p")
check("a link carrying three titles is a listing page", D.match(a, b, busy) is None)
exhibit = row("x1", "Dinosaur Hall", "2026-09-01T16:00:00+00:00", "2026-12-31T01:00:00+00:00", 47.66, -122.31, "2026-08-01T07:00:00+00:00", "museum.org/dino")
talk = row("x2", "Dinosaur Hall: curator talk", "2026-10-14T01:00:00+00:00", "2026-10-14T02:00:00+00:00", 47.66, -122.31, "2026-09-20T07:00:00+00:00", "museum.org/dino")
check("a talk inside a months-long exhibition is not an all-day copy", D.match(exhibit, talk, NO_LINKS) is None)

print("\nwho survives")
mic = "m.example/events/open-mic-4471"
a = row("o1", "Open Mic", "2026-10-14T02:00:00+00:00", "2026-10-14T04:00:00+00:00", 47.6, -122.3, "2026-09-01T07:00:00+00:00", mic, claimed_at="2026-09-05T00:00:00+00:00")
b = row("o2", "Open Mic Night", "2026-10-14T02:00:00+00:00", "2026-10-14T04:00:00+00:00", 47.6, -122.3, "2026-09-20T07:00:00+00:00", mic)
_, p = decide([a, b])
check("a claimed row is kept, though older", p[0]["survivor"] == "o1" and p[0]["hide"] == [("o2", "same-page")])
a["claimed_at"] = None
_, p = decide([a, b], rsvp={"o1"})
check("a row somebody is going to is kept, though older", p[0]["survivor"] == "o1" and [h for h, _ in p[0]["hide"]] == ["o2"])
_, p = decide([a, b], rsvp={"o1", "o2"})
check("people on both rows: nothing hidden, both left for a person", p[0]["hide"] == [] and len(p[0]["left"]) == 1)
x = row("z1", "Fall Fundraiser Gala", "2026-10-20T01:00:00+00:00", "2026-10-20T04:00:00+00:00", 47.6, -122.3, "2026-09-01T07:00:00+00:00", "a.org/gala")
y = row("z2", "Fall Fundraiser Gala", "2026-10-20T01:00:00+00:00", "2026-10-20T04:00:00+00:00", 47.6, -122.3, "2026-09-10T07:00:00+00:00", "b.org/e/1")
z = row("z3", "Fundraiser Gala - Fall 2026 Edition", "2026-10-20T01:00:00+00:00", "2026-10-20T04:00:00+00:00", 47.6, -122.3, "2026-09-20T07:00:00+00:00", "a.org/gala")
edges, p = decide([x, y, z])
check("star, not chain: z3~z1 (same page), z1~z2 (equal title), z3 and z2 do not match",
      ("z2", "z3") not in edges and ("z1", "z3") in edges and ("z1", "z2") in edges)
check("the member with no direct match to the survivor is left, not hidden",
      p[0]["survivor"] == "z3" and [h for h, _ in p[0]["hide"]] == ["z1"] and p[0]["left"] == ["z2"])
many = [row(f"c{i}", "Karaoke", "2026-10-20T03:00:00+00:00", "2026-10-20T05:00:00+00:00", 47.6, -122.3, f"2026-09-{i+1:02d}T07:00:00+00:00", f"site{i}.com/k") for i in range(13)]
try:
    decide(many)
    check("thirteen rows in one cluster refuse", False)
except ValueError:
    check("thirteen rows in one cluster refuse", True)


# --------------------------------------------------------------------------- #
# Production false positives the two reviews of 2026-10-13 found: real rows of
# the build's own report runs (re-read by id, anon) and of the census replay.
# --------------------------------------------------------------------------- #
def real(i, title, start, end, made, link, place=None, lat=47.6, lon=-122.3, **kw):
    return row(i, title, start, end, lat, lon, made, link, place_name=place, **kw)


def survivor_of(rows, rsvp=()):
    _, p = decide(rows, rsvp=rsvp)
    return p[0]["survivor"] if p else None


def hidden_of(rows, rsvp=()):
    _, p = decide(rows, rsvp=rsvp)
    return {h for x in p for h, _ in x["hide"]}


print("\none publisher, one read, one pin: two venues are two events")
fiz = "fiz-leipzig.de/veranstaltung/"
a = real("7bbb8a78", "Offener Familientreff", "2026-10-14T08:00:00+00:00", "2026-10-14T11:30:00+00:00",
         "2026-10-05T17:06:07.251511+00:00", fiz + "offener-familientreff-8/2026-10-14", "Familienzentrum Thekla")
b = real("cc5a4b34", "Offener Familientreff", "2026-10-14T08:00:00+00:00", "2026-10-14T16:00:00+00:00",
         "2026-10-05T17:06:07.251511+00:00", fiz + "offener-familientreff-4/2026-10-14", "Familienzentrum Mockau")
check("fiz-leipzig: Offener Familientreff at Thekla and at Mockau", D.why_not(a, b, NO_LINKS) == "one read, two venues")
a = real("459ce54f", "Offener Familientreff", "2026-10-14T07:00:00+00:00", "2026-10-14T11:00:00+00:00",
         "2026-10-05T17:06:07.251511+00:00", fiz + "offener-familientreff-11/2026-10-14", "„MüZeL“ Familienzentrum Grünau")
b = real("ccd0bda7", "Offener Familientreff", "2026-10-14T07:00:00+00:00", "2026-10-14T11:30:00+00:00",
         "2026-10-05T17:06:07.251511+00:00", fiz + "offener-familientreff-2-2-2/2026-10-14", "Familienzentrum Paunsdorf")
check("fiz-leipzig: at Grünau and at Paunsdorf", D.match(a, b, NO_LINKS) is None)
a = real("4828c5ec", "Sprechcafé für Frauen – Deutsch lernen für Frauen mit Deutschlehrerin (kostenfre",
         "2026-10-14T08:30:00+00:00", "2026-10-14T10:00:00+00:00", "2026-10-05T17:06:07.251511+00:00",
         fiz + "sprechcafe-fuer-frauen-3-4-2/2026-10-14", "Familienzentrum „Treffpunkt Linde“ Plagwitz")
b = real("df198a3c", "Sprechcafé", "2026-10-14T08:30:00+00:00", "2026-10-14T10:00:00+00:00",
         "2026-10-05T17:06:07.251511+00:00", fiz + "sprachcafe/2026-10-14", "Familienzentrum Thekla")
check("fiz-leipzig: the women's Sprechcafé at Plagwitz is not the Sprechcafé at Thekla", D.match(a, b, NO_LINKS) is None)
a = real("acb015ce", "Alphabetisierungskurs für Frauen", "2026-10-14T22:00:00+00:00", "2026-10-15T21:59:59+00:00",
         "2026-10-13T15:20:08.136761+00:00", "bona-peiser.de/events/alphabetisierungskurs-fuer-frauen", "Bona Peiser")
b = real("37a188c8", "Alphabetisierungskurs für Frauen (KuB)", "2026-10-14T22:00:00+00:00", "2026-10-15T21:59:59+00:00",
         "2026-10-13T15:20:14.283889+00:00", "bona-peiser.de/events/alphabetisierungskurs-fuer-frauen-kub", "MGH")
check("bona-peiser: the literacy course at Bona Peiser is not the one at MGH", D.match(a, b, NO_LINKS) is None)
dx = "operations.daxko.com/online/5096/programsv2/offeringdetails.mvc?program_id="
for t, x, y in (("Preschool Swim Stage 2 (3-5)", ("e239fb45", "TMP5912&amp;offering_id=SES1514074&amp;location_id=B340", "Mukwonago YMCA"),
                 ("fc03408e", "TMP5935&amp;offering_id=SES1515790&amp;location_id=B342", "Tri County YMCA")),
                ("T-Ball Skills (4-6)", ("05263175", "TMP5923&amp;offering_id=SES1516179&amp;location_id=B341", "Southwest YMCA"),
                 ("1d1e87c2", "TMP5971&amp;offering_id=SES1513994&amp;location_id=B340", "Mukwonago YMCA")),
                ("Moving for Better Balance", ("273fa5a4", "TMP6005&amp;offering_id=SES1516196&amp;location_id=B343", "West Suburban YMCA"),
                 ("c148da06", "TMP27603&amp;offering_id=SES1516193&amp;location_id=B607", "New Berlin YMCA Wellness Center"))):
    a = real(x[0], t, "2026-10-13T22:00:00+00:00", "2026-10-13T22:30:00+00:00", "2026-10-13T16:31:23.142523+00:00", dx + x[1], x[2])
    b = real(y[0], t, "2026-10-13T22:00:00+00:00", "2026-10-13T22:30:00+00:00", "2026-10-13T16:31:23.142523+00:00", dx + y[1], y[2])
    check(f"daxko YMCA {t!r} at {x[2]} and at {y[2]}", D.match(a, b, NO_LINKS) is None)
a = real("4913a44f", "The Winter's Tale", "2026-10-15T00:00:00+00:00", "2026-10-15T03:00:00+00:00",
         "2026-09-29T13:03:10.829147+00:00", "ticketmaster.com/event/z7r9jz1a7004e", "Chicago Shakespeare Theater")
b = real("cb4a8133", "The Winter's Tale", "2026-10-15T00:00:00+00:00", "2026-10-15T03:00:00+00:00",
         "2026-09-29T13:03:10.829147+00:00", "ticketmaster.com/event/z7r9jz1aaz_ak", "The Yard at Chicago Shakespeare")
check("control: a stage named inside its venue ('The Yard at Chicago Shakespeare') is that venue",
      D.match(a, b, NO_LINKS) == "same-slot")
a = real("70fe9a0e", 'Exposition "Couleurs Terrestres"', "2026-10-14T07:00:00+00:00", "2026-10-14T15:00:00+00:00",
         "2026-10-10T16:20:08.245742+00:00", "openagenda.com/ocac/events/85046427_exposition-couleurs-terrestres",
         "OCAC - 38 rue pasteur 33150 cenon")
b = real("cbaab49c", "Couleurs Terrestres", "2026-10-14T07:00:00+00:00", "2026-10-14T15:00:00+00:00",
         "2026-10-10T16:20:08.245742+00:00", "openagenda.com/ville-de-cenon/events/88181405_couleurs-terrestres",
         "Les ateliers 38 - 38 rue Pasteur Cenon")
check("control: two OpenAgenda agendas (a multi-tenant host), one address spelled two ways, one read: one event",
      D.match(a, b, NO_LINKS) == "same-slot")

print("\nbooking platforms: two pages at one slot are two sessions")
ea = "book.everyoneactive.com/connect/landing.aspx?Site="
a = real("b0b87210", "Public Swimming Tue 19:00", "2026-10-13T18:00:00+00:00", "2026-10-13T19:00:00+00:00",
         "2026-10-07T14:10:18.306224+00:00", ea + "0334&Activities=3342WS4AM190096&Culture=en-GB", "Green bank Leisure Centre")
b = real("f3176cde", "Public Swimming Tue 19:00", "2026-10-13T18:00:00+00:00", "2026-10-13T19:00:00+00:00",
         "2026-10-12T16:03:49.824045+00:00", ea + "0334&Activities=3342WS4AT190096&Culture=en-GB", "Green bank Leisure Centre")
check("Everyone Active 'Public Swimming Tue 19:00', activity codes AM / AT",
      D.why_not(a, b, NO_LINKS) == "same slot, a booking platform's two sessions")
a = real("eba53522", "Lane Swim Slow Wed 06:00", "2026-10-14T05:00:00+00:00", "2026-10-14T06:00:00+00:00",
         "2026-10-01T13:59:09.074916+00:00", ea + "0083&Activities=0833WS4SM060196&Culture=en-GB", "Westminster Lodge Leisure Centre")
b = real("00679154", "Lane Swim Slow Wed 06:00", "2026-10-14T05:00:00+00:00", "2026-10-14T06:00:00+00:00",
         "2026-10-07T14:10:25.298089+00:00", ea + "0083&Activities=0833WS4SM060096&Culture=en-GB", "Westminster Lodge Leisure Centre")
check("Everyone Active 'Lane Swim Slow Wed 06:00', ...060196 / ...060096", D.match(a, b, NO_LINKS) is None)
a = real("037cd63d", "Vir Bodybalance Tue 20:00", "2026-10-13T19:00:00+00:00", "2026-10-13T19:55:00+00:00",
         "2026-10-05T15:27:22.62925+00:00", ea + "0056&Activities=0562CBB20000425&Culture=en-GB", "Watford Woodside Leisure Centre")
b = real("08768019", "BodyBalance Tue 20:00", "2026-10-13T19:00:00+00:00", "2026-10-13T19:45:00+00:00",
         "2026-10-10T13:19:46.796901+00:00", ea + "0056&Activities=0562CBB20000125&Culture=en-GB", "Watford Woodside Leisure Centre")
check("Everyone Active 'Vir Bodybalance' (virtual) is not 'BodyBalance'", D.match(a, b, NO_LINKS) is None)
a = real("d7d6154a", "Lane Swim Fast Wed 14:00", "2026-10-14T13:00:00+00:00", "2026-10-14T14:00:00+00:00",
         "2026-10-10T13:15:57.716501+00:00", ea + "0330&Activities=3303WS4FT140096&Culture=en-GB", "London Aquatics Centre")
b = real("358fe75c", "Lane Swim Fast Wed 14:00", "2026-10-14T13:00:00+00:00", "2026-10-14T14:00:00+00:00",
         "2026-10-07T14:10:48.308481+00:00", ea + "0330&Activities=3303WS4FC140096&Culture=en-GB", "London Aquatics Centre")
check("census c1 'Lane Swim Fast Wed 14:00', pools FT / FC", D.match(a, b, NO_LINKS) is None)
a = real("801c3f32", "Lane Swim Med Wed 18:30", "2026-10-14T17:30:00+00:00", "2026-10-14T18:30:00+00:00",
         "2026-10-08T14:17:40.871502+00:00", ea + "0330&Activities=3303WS4MC183096&Culture=en-GB", "London Aquatics Centre")
b = real("9f7ccf6b", "Lane Swim Med Wed 18:30", "2026-10-14T17:30:00+00:00", "2026-10-14T18:30:00+00:00",
         "2026-10-07T14:10:55.629323+00:00", ea + "0330&Activities=3303WS4MT183096&Culture=en-GB", "London Aquatics Centre")
check("census c1 'Lane Swim Med Wed 18:30', pools MC / MT", D.match(a, b, NO_LINKS) is None)
a = real("76c4821d", "Zumba Tue 19:00", "2026-10-13T18:00:00+00:00", "2026-10-13T18:55:00+00:00",
         "2026-10-01T13:59:03.109053+00:00", ea + "0158&Activities=1582CZU19000135&Culture=en-GB", "Little Venice Sports Centre")
b = real("1ef93387", "Zumba Tue 19:00", "2026-10-13T18:00:00+00:00", "2026-10-13T18:55:00+00:00",
         "2026-10-05T15:27:16.163379+00:00", ea + "0158&Activities=1582CZU19000326&Culture=en-GB", "Little Venice Sports Centre")
check("census c1 'Zumba Tue 19:00', two studios", D.match(a, b, NO_LINKS) is None)
cpd = "apm.activecommunities.com/chicagoparkdistrict/activity_search/"
a = real("04d20b82", "Ice Skating - Parent-Tot Skate at McFetridge", "2026-10-22T15:15:00+00:00", "2026-10-22T16:00:00+00:00",
         "2026-10-10T12:45:27.067904+00:00", cpd + "622591", "McFetridge Sports Center")
b = real("dcb1cbe7", "Ice Skating - Parent-Tot Skate at McFetridge", "2026-10-22T15:15:00+00:00", "2026-12-17T17:00:00+00:00",
         "2026-10-05T15:09:24.367929+00:00", cpd + "622590", "McFetridge Ice Rink (Indoor)")
check("census c1 McFetridge Parent-Tot 622591 / 622590 (a session and a season)", D.match(a, b, NO_LINKS) is None)
a["ends_at"] = b["ends_at"] = "2026-10-22T16:00:00+00:00"
check("... and with equal ends, still two activity pages on a booking platform", D.match(a, b, NO_LINKS) is None)
b["link"] = a["link"]
check("control: the SAME booking page twice, made apart, is one session listed twice", D.match(a, b, NO_LINKS) == "same-page")

print("\na link that names no event is a listing page, however few titles the run has seen")
pl = "placesleisure.org/centres/latchmere-leisure-centre"
a = real("1c9e9db6", "New Member Tour", "2026-10-14T11:00:00+00:00", "2026-10-14T11:30:00+00:00",
         "2026-09-30T13:26:05.700708+00:00", pl, "Latchmere Leisure Centre")
b = real("5817465e", "New Member Tour", "2026-10-14T11:00:00+00:00", "2026-10-14T17:30:00+00:00",
         "2026-10-07T14:13:20.25011+00:00", pl, "Latchmere Leisure Centre")
check("placesleisure /centres/<centre>: 'New Member Tour' 0.5 h vs a 6.5 h day row",
      D.why_not(a, b, NO_LINKS) == "same page, a listing page")
a = real("216b39bb", "Lane Swim", "2026-10-15T05:30:00+00:00", "2026-10-15T06:30:00+00:00",
         "2026-10-01T13:59:15.575844+00:00", pl, "Latchmere Leisure Centre")
b = real("ebd0d244", "Lane Swim", "2026-10-15T05:30:00+00:00", "2026-10-15T20:15:00+00:00",
         "2026-10-08T14:20:52.509001+00:00", pl, "Latchmere Leisure Centre")
c = real("45a352ef", "New Member Tour", "2026-10-15T11:00:00+00:00", "2026-10-15T11:30:00+00:00",
         "2026-10-01T13:59:18.110713+00:00", pl, "Latchmere Leisure Centre")
d = real("dfaeff0c", "New Member Tour", "2026-10-15T11:00:00+00:00", "2026-10-15T17:30:00+00:00",
         "2026-10-08T14:20:49.021371+00:00", pl, "Latchmere Leisure Centre")
check("Latchmere's other two replayed hides ('Lane Swim', 'New Member Tour' 10-15) stay apart",
      D.match(a, b, NO_LINKS) is None and D.match(c, d, NO_LINKS) is None)
a = real("f4789cae", "Soft Play", "2026-10-14T08:00:00+00:00", "2026-10-14T09:15:00+00:00",
         "2026-09-30T13:25:32.270317+00:00", "placesleisure.org/centres/morpeth-sports-and-leisure-centre")
b = real("005a7be8", "Soft Play", "2026-10-14T08:00:00+00:00", "2026-10-14T16:45:00+00:00",
         "2026-10-07T14:13:11.680422+00:00", "placesleisure.org/centres/morpeth-sports-and-leisure-centre")
check("placesleisure Morpeth 'Soft Play' (production 10-14)", D.match(a, b, NO_LINKS) is None)
a = real("19f7818f", "Fundamentals For Startups", "2026-10-16T19:00:00+00:00", "2026-10-16T20:00:00+00:00",
         "2026-09-15T15:58:22.579495+00:00", "luma.com/cmevents")
b = real("b1d4c362", "Fundamentals for Startups: The good, the bad and the ugly about non-dilutive funding",
         "2026-10-16T19:00:00+00:00", "2026-10-16T20:00:00+00:00", "2026-09-24T16:01:06.716461+00:00", "luma.com/cmevents")
check("luma.com/cmevents is a group's calendar, not one talk's page", D.why_not(a, b, NO_LINKS) == "same page, a listing page")
a = real("39160086", "Fright to Repair", "2026-10-25T23:00:00+00:00", "2026-10-26T01:00:00+00:00",
         "2026-10-06T14:26:54.628406+00:00", "luma.com/zzaa4x39")
b = real("d1aebb9f", "Fright to Repair: Costume & Mending Workshop", "2026-10-25T23:00:00+00:00", "2026-10-26T01:00:00+00:00",
         "2026-10-09T14:25:16.739538+00:00", "luma.com/zzaa4x39")
check("control: a Luma event id (zzaa4x39) names one event: the rename is caught", D.match(a, b, NO_LINKS) == "same-page")
jc = "bibliotecas.jcyl.es/web/jcyl/bibliotecasoria/es/plantilla100detalle/1284347458759/evento/1285675556092/comunicacion"
a = real("f0ccd488", "Club de lectura de los Jueves", "2026-10-14T22:00:00+00:00", "2026-10-15T21:59:59+00:00",
         "2026-09-03T15:06:03.693832+00:00", jc)
b = real("253f8d4e", "Club de lectura de los Jueves", "2026-10-14T22:00:00+00:00", "2026-10-15T21:59:59+00:00",
         "2026-09-11T12:40:45.330214+00:00", jc)
check("control: an id one segment up (/evento/<id>/comunicacion) names one event", D.match(a, b, NO_LINKS) == "same-page")
check("control: /m/4480 names one event, /centres/<centre> and a dataset id do not",
      D.names_an_event("calendar.clonmel.town/federation/m/4480") and not D.names_an_event(pl, ["Lane Swim"])
      and not D.names_an_event("data.cityofnewyork.us/d/tvpp-9vvx", ["Tennis"]))
check("a calendar's front page is a listing even when a title shares its word ('Advent Calendar Craft')",
      D.is_generic("library.example/calendar", {}, ["Advent Calendar Craft"]))
check("control: a page under a centre, branch or facility path is that place's page, even with a number or a shared word",
      not D.names_an_event("toronto.ca/data/parks/prd/facilities/complex/123", ["Pickleball"])
      and not D.names_an_event("placesleisure.org/centres/kings-centre", ["Kings Centre Open Day"]))
gm = "grownyc.org/greenmarket"
a = real("e34b3dc7", "Rockefeller Center Greenmarket", "2026-10-14T04:00:00+00:00", "2026-10-15T03:59:59+00:00",
         "2026-09-03T13:33:20.122107+00:00", gm)
b = real("db85aa3a", "Greenmarket at Rockefeller Center", "2026-10-14T12:00:00+00:00", "2026-10-14T21:00:00+00:00",
         "2026-09-03T13:33:15.468958+00:00", gm)
check("GrowNYC's one page for every Greenmarket: a day row and a timed row made in one read, titles differ",
      D.why_not(a, b, NO_LINKS) == "all-day, made together, titles differ")
kc = "chipublib.bibliocommons.com/events/6a21ec655459385f1bd2730a"
a = real("e4d81d8f", "Knit and Crochet Circle", "2026-10-13T21:00:00+00:00", "2026-10-13T23:00:00+00:00",
         "2026-10-11T13:01:35.565442+00:00", kc, lat=41.9254709, lon=-87.6580587)
b = real("fd1dffce", "Knit and Crochet Circle", "2026-10-13T05:00:00+00:00", "2026-10-14T04:59:59+00:00",
         "2026-10-11T13:01:41.206385+00:00", kc, lat=41.9255981, lon=-87.6580963)
check("control: CPL's two adapters in one sync, one title: still an all-day copy", D.match(a, b, NO_LINKS) == "all-day-copy")
fest = real("f7", "Day of the Dead Festival", "2026-11-01T07:00:00+00:00", "2026-11-02T07:00:00+00:00",
            "2026-09-01T07:00:00+00:00", "city.example/dia-de-los-muertos-2026")
parade = real("f8", "Day of the Dead Festival: Parade", "2026-11-01T18:00:00+00:00", "2026-11-01T19:00:00+00:00",
              "2026-09-01T07:00:00+00:00", "city.example/dia-de-los-muertos-2026")
check("[synthetic] a one-day festival is not hidden behind its parade (one page, one read)", "f7" not in hidden_of([fest, parade]))

print("\na long event is not hidden behind a short one that starts with it")
for la_, lb_, t1, t2, e1, e2 in (
        ("a98b8ce9", "d525f756", "Dance First Think Later", "Dance First Think Later - Vernissage",
         "2026-11-15T17:00:00+00:00", "2026-10-13T19:30:00+00:00"),
        ("427d998b", "b9e1509d", 'Exposition "Couleurs Terrestres"', 'Exposition "Couleurs Terrestres"',
         "2026-12-11T16:00:00+00:00", "2026-10-13T18:00:00+00:00"),
        ("35cb2284", "996f121c", "EN MÊME TEMPS Olivia Grandville, Mille Plateaux, CCN La Rochelle", "En même temps",
         "2026-10-15T18:45:00+00:00", "2026-10-13T18:45:00+00:00")):
    a = real(la_, t1, "2026-10-13T16:00:00+00:00", e1, "2026-09-09T15:02:33+00:00", f"openagenda.com/x/events/{la_}-1")
    b = real(lb_, t2, "2026-10-13T16:00:00+00:00", e2, "2026-09-24T13:21:53+00:00", f"openagenda.com/y/events/{lb_}-2")
    check(f"{t1[:32]!r} ({D.hours(a):.0f} h) is not hidden behind {t2[:32]!r} ({D.hours(b):.1f} h)",
          D.why_not(a, b, NO_LINKS) == "same start, ends 12 h+ apart")
a = real("e7a3a920", "Luuttumusiikin pop-up", "2026-10-14T12:00:00+00:00", "2026-10-15T13:00:00+00:00",
         "2026-10-06T14:11:14.750536+00:00", "tapahtumat.hel.fi/fi/events/helsinki:agqraaxhvy", "Itäkeskuksen kirjasto")
b = real("038ea384", "Luuttumusiikin pop-up", "2026-10-14T12:00:00+00:00", "2026-10-14T13:00:00+00:00",
         "2026-10-13T15:04:36.466958+00:00", "tapahtumat.hel.fi/fi/events/helsinki:agqtj62nfi", "Itäkeskuksen kirjasto")
check("a 25 h pop-up beside its 1 h slot (ends exactly 24 h apart) is two rows", D.match(a, b, NO_LINKS) is None)

print("\nwho survives: the venue's own row, the whole event, the original")
good = real("f9ddae2b", "Musical Bingo", "2026-10-14T07:30:00+00:00", "2026-10-14T07:30:00+00:00",
            "2026-08-22T09:42:25.464466+00:00", "ofbrciyc.com.au/event/musical-bingo-2/2026-10-14", "Illawarra Yacht Club")
wrong = real("54ac843f", "Musical Bingo", "2026-10-14T07:30:00+00:00", "2026-10-14T07:30:00+00:00",
             "2026-09-19T12:35:56.215794+00:00", "hutchinsonmn.gov/event/city-council-meeting-2/2026-12-22", "Illawarra Yacht Club")
check("the yacht club's own row survives, not the newer one linking a Minnesota council meeting on 12-22",
      survivor_of([good, wrong]) == "f9ddae2b")
good = real("acee419d", "Bön och samtal", "2026-10-14T16:00:00+00:00", "2026-10-14T16:45:00+00:00",
            "2026-09-05T14:33:04.571285+00:00", "triangelkyrkan.se/kalender/bon-och-samtal-4/2026-10-14", "Triangelkyrkan")
wrong = real("149a978a", "Bön och samtal", "2026-10-14T16:00:00+00:00", "2026-10-14T16:45:00+00:00",
             "2026-09-19T12:35:39.277961+00:00", "shakerlakes.org/event/fall-bird-banding-3/2026-09-21", "Triangelkyrkan")
check("the church's own row survives, not the one linking an Ohio bird-banding on 09-21", survivor_of([good, wrong]) == "acee419d")
good = real("a405e749", "Drawing Workshop", "2026-10-14T09:25:00+00:00", "2026-10-14T10:45:00+00:00",
            "2026-08-20T09:49:30.882127+00:00", "wecl.org.uk/activities-and-events/drawing-workshop-40/2026-10-14")
wrong = real("3e6add67", "Drawing Workshop", "2026-10-14T09:25:00+00:00", "2026-10-14T10:45:00+00:00",
             "2026-09-20T12:53:43.546297+00:00", "muskegon-mi.gov/event/city-hall-closed-10-2/2027-04-16")
check("the library's own row survives, not the one linking 'City Hall closed' on 2027-04-16", survivor_of([good, wrong]) == "a405e749")
check("D.link_ok: a link dated within a day of the start is the row's own (a Sydney date is the UTC day after)",
      D.link_ok(dict(good, starts_at="2026-10-13T13:00:00+00:00")) and not D.link_ok(wrong))
nk = "nourishknoxville.org/event/"
mkt = real("7c98ae7b", "Market Square Farmers Market", "2026-10-14T14:00:00+00:00", "2026-10-14T17:00:00+00:00",
           "2026-09-04T14:36:20.140931+00:00", nk + "market-square-farmers-market-4/2026-10-14")
mov = real("8c545236", "Nourish Moves at the Market Square Farmers Market", "2026-10-14T14:00:00+00:00",
           "2026-10-14T17:00:00+00:00", "2026-09-04T14:36:20.140931+00:00",
           nk + "nourish-moves-at-the-market-square-farmers-market/2026-10-14")
check("an activity HELD AT the farmers market is a listing of its own: neither row is hidden (the build's 1,069)",
      hidden_of([mkt, mov]) == set() and D.why_not(mkt, mov, {}) == "same slot, a service held at the other")
gc = real("afb1eaa8", "Gary Clark Jr.", "2026-10-14T02:00:00+00:00", "2026-10-14T05:00:00+00:00",
          "2026-08-30T12:12:41.694383+00:00", "ticketmaster.com/gary-clark-jr-denver-colorado-10-13-2026/event/1e0064bcc893fb99",
          "Paramount Theatre")
cs = real("be9788b0", "Paramount Theatre Club Seating: Gary Clark Jr.", "2026-10-14T02:00:00+00:00",
          "2026-10-14T05:00:00+00:00", "2026-08-30T12:12:41.694383+00:00",
          "ticketmaster.com/paramount-theatre-club-seating-gary-clark-denver-colorado-10-13-2026/event/1e0065129938919c",
          "Paramount Theatre")
sgc = real("d7475e22", "Gary Clark Jr.", "2026-10-14T02:00:00+00:00", "2026-10-14T05:00:00+00:00",
           "2026-08-02T18:04:40.562452+00:00",
           "seatgeek.com/gary-clark-jr-tickets/denver-colorado-paramount-theatre-co-2026-10-13-8-pm/concert/18280694",
           "Paramount Theatre - CO")
check("the concert survives its club-seating upsell (one read)", survivor_of([gc, cs]) == "afb1eaa8")
check("... and with SeatGeek's row too, a concert survives and the upsell is hidden",
      survivor_of([gc, cs, sgc]) in ("afb1eaa8", "d7475e22") and "be9788b0" in hidden_of([gc, cs, sgc]))
car = real("fc176740", "Children's Carnival", "2026-10-14T22:30:00+00:00", "2026-10-15T00:00:00+00:00",
           "2026-08-05T21:00:17.623591+00:00", "events.k-state.edu/event/childrens-carnival", "K-State Student Union")
booth = real("29b14ea3", "Strong Complex Booth | Children's Carnival", "2026-10-14T22:30:00+00:00",
             "2026-10-15T00:00:00+00:00", "2026-10-08T19:54:38.022779+00:00",
             "events.k-state.edu/event/strong-complex-booth-childrens-carnival", "K-State Student Union")
check("the carnival survives one booth at it, though the booth is two months newer", survivor_of([car, booth]) == "fc176740")
cp = "commonpoint.org/event/"
orig = real("330050e3", "2.1 Oct-June – 5 day program", "2026-10-14T18:00:00+00:00", "2026-10-14T22:00:00+00:00",
            "2026-10-10T14:37:26.944857+00:00", cp + "2-1-oct-june-5-day-program/2026-10-14", "Central Queens (Forest Hills)")
copy = real("17687e70", "Copy of – 2.1 Oct-June – 5 day program", "2026-10-14T18:00:00+00:00", "2026-10-14T22:00:00+00:00",
            "2026-10-10T14:37:27.44076+00:00", cp + "copy-of-2-1-oct-june-5-day-program/2026-10-14", "Central Queens (Forest Hills)")
check("the original survives its 'Copy of', made half a second later", survivor_of([orig, copy]) == "330050e3")
a = real("77791a43", "Frank Catalano", "2026-10-13T23:00:00+00:00", "2026-10-14T02:00:00+00:00",
         "2026-10-10T12:43:17.678623+00:00", "ticketmaster.com/event/z7r9jz1aav9-n", "Birdland")
b = real("c3241ce2", "Frank Catalano Quintet feat. Randy Brecker", "2026-10-13T23:00:00+00:00", "2026-10-14T02:00:00+00:00",
         "2026-10-10T12:43:17.678623+00:00",
         "ticketweb.com/event/frank-catalano-quintet-feat-randy-birdland-jazz-club-tickets/14224924", "Birdland Jazz Club")
check("an exact creation tie is broken by the fewer title words, not by id (the id favoured the longer)",
      survivor_of([a, b]) == "77791a43")
a = real("b502de15", "IDENTIDADES EN ESCENA", "2026-10-13T16:30:00+00:00", "2026-10-13T18:00:00+00:00",
         "2026-10-07T15:58:28.50647+00:00", "mad.convoca.la/event/identidades-en-escena-2", "CS La Cheli")
b = real("c01571b0", "CURSO IDENTIDADES EN ESCENA", "2026-10-13T16:30:00+00:00", "2026-10-13T18:00:00+00:00",
         "2026-10-07T15:58:28.50647+00:00", "mad.convoca.la/event/curso-identidades-en-escena-3", "CS La Cheli")
check("... and within one publisher ('CURSO IDENTIDADES EN ESCENA', one read)", survivor_of([a, b]) == "b502de15")
# All 24 of the build's production hides that kept a row whose link names
# another date (its "Tickets / info" is another site's event: an adapter bug)
# and hid the venue's own: (hidden, kept, titles, start, ends, made, links).
WRONG_SITE = [
    ('a9cf2f01', '01e79168', 'Thursday Club 9am Shotgun Start course reopens at 1pm', 'Thursday Club 9am Shotgun Start course reopens at 1pm', '2026-10-14T20:00:00+00:00', '2026-10-15T00:00:00+00:00', '2026-10-15T00:00:00+00:00', '2026-08-24T10:16:58.59894+00:00', '2026-08-30T15:00:41.296136+00:00', 'kaiapoigolf.co.nz/event/thursday-club-9am-shotgun-start-course-reopens-at-1pm-17-5-2/2026-10-15', 'bagneuxenvironnement.org/evenement/invendus-alimentaires-95/2026-09-22'),
    ('08c1a2a9', '5234dec5', 'Brugermøde', 'Brugermøde', '2026-10-14T11:00:00+00:00', '2026-10-14T12:00:00+00:00', '2026-10-14T12:00:00+00:00', '2026-08-31T17:22:13.997229+00:00', '2026-09-05T14:33:02.991684+00:00', 'mmnv.dk/begivenheder/brugermoede/2026-10-14', 'kvakare.se/event/digital-andakt-13/2026-09-06'),
    ('1268c447', '0ad1808c', 'Edinburgh College', 'Edinburgh College', '2026-10-14T08:00:00+00:00', '2026-10-14T13:45:00+00:00', '2026-10-14T13:45:00+00:00', '2026-08-20T09:49:36.325049+00:00', '2026-09-19T12:35:33.053893+00:00', 'duncanplace.org/event/edinburgh-college-6-2/2026-10-14', 'pgparks.com/event_list/community-center-teen-nights/2026-10-24'),
    ('acee419d', '149a978a', 'Bön och samtal', 'Bön och samtal', '2026-10-14T16:00:00+00:00', '2026-10-14T16:45:00+00:00', '2026-10-14T16:45:00+00:00', '2026-09-05T14:33:04.571285+00:00', '2026-09-19T12:35:39.277961+00:00', 'triangelkyrkan.se/kalender/bon-och-samtal-4/2026-10-14', 'shakerlakes.org/event/fall-bird-banding-3/2026-09-21'),
    ('1e2371f4', 'c5d68695', 'Healthy Yucaipa Walking Group', 'Healthy Yucaipa Walking Group', '2026-10-14T02:00:00+00:00', '2026-10-14T03:00:00+00:00', '2026-10-14T03:00:00+00:00', '2026-09-09T15:01:48.102923+00:00', '2026-09-11T12:40:38.410936+00:00', 'yucaipa.gov/calendar/healthy-yucaipa-walking-group/2026-10-13', 'chapelforeurope.eu/event/morning-prayer-6-2/2026-09-11'),
    ('1e399b89', '71a1683e', 'Community Pickleball (Beginner)', 'Community Pickleball (Beginner)', '2026-10-14T23:00:00+00:00', '2026-10-15T01:00:00+00:00', '2026-10-15T01:00:00+00:00', '2026-08-20T09:49:38.51374+00:00', '2026-09-09T15:01:54.141194+00:00', 'shantzmc.ca/event/community-pickleball-beginner-4/2026-10-14', 'homechurch.at/termin/jog-pray/2026-12-01'),
    ('22cfd373', 'a59375d1', 'Warmteplek', 'Warmteplek', '2026-10-14T08:30:00+00:00', '2026-10-14T12:00:00+00:00', '2026-10-14T12:00:00+00:00', '2026-09-11T12:40:34.701723+00:00', '2026-09-19T12:35:19.903791+00:00', 'facebook.com/huisvandemenstongerenbilzensinttruiden', 'michigancityin.gov/city-event/city-council-regular-meeting-2/2027-01-19'),
    ('2ddc40a4', '297ff25e', 'Free Wednesday Trivia', 'Free Wednesday Trivia', '2026-10-14T08:00:00+00:00', '2026-10-14T10:00:00+00:00', '2026-10-14T10:00:00+00:00', '2026-08-20T09:49:44.47862+00:00', '2026-08-30T15:00:45.125977+00:00', 'clubkirrawee.com.au/event/free-wednesday-trivia/2026-10-14', 'sacre-coeur-montmartre.com/evenement/office-du-matin/2026-10-04'),
    ('351248bd', '7f4aac93', 'Customer Service Point', 'Customer Service Point', '2026-10-14T09:00:00+00:00', '2026-10-14T16:00:00+00:00', '2026-10-14T16:00:00+00:00', '2026-08-20T09:49:30.882127+00:00', '2026-09-19T12:36:22.244797+00:00', 'wecl.org.uk/activities-and-events/customer-service-point-4-2/2026-10-14', 'la-passerelle.fr/agenda/atelier-bois-2/2026-09-26'),
    ('94082a8b', '7f4aac93', 'Customer Service Point', 'Customer Service Point', '2026-10-14T09:00:00+00:00', '2026-10-14T16:00:00+00:00', '2026-10-14T16:00:00+00:00', '2026-08-28T21:41:12.28551+00:00', '2026-09-19T12:36:22.244797+00:00', 'tickets.rivajgroup.com/fr/manifestation/9185/nash', 'la-passerelle.fr/agenda/atelier-bois-2/2026-09-26'),
    ('3549ae02', '598e7a9f', '40% OFF CLUB CLASSICS', '40% OFF CLUB CLASSICS', '2026-10-14T00:30:00+00:00', '2026-10-14T03:30:00+00:00', '2026-10-14T03:30:00+00:00', '2026-08-22T09:42:27.991023+00:00', '2026-09-21T14:27:02.881113+00:00', 'theshellharbourclub.com.au/event/40-off-club-classics/2026-10-14', 'sacre-coeur-montmartre.com/evenement/confessions/2026-10-31'),
    ('a405e749', '3e6add67', 'Drawing Workshop', 'Drawing Workshop', '2026-10-14T09:25:00+00:00', '2026-10-14T10:45:00+00:00', '2026-10-14T10:45:00+00:00', '2026-08-20T09:49:30.882127+00:00', '2026-09-20T12:53:43.546297+00:00', 'wecl.org.uk/activities-and-events/drawing-workshop-40/2026-10-14', 'muskegon-mi.gov/event/city-hall-closed-10-2/2027-04-16'),
    ('7ee8c3f2', '54ac843f', 'Bingo', 'Musical Bingo', '2026-10-14T07:30:00+00:00', '2026-10-14T07:30:00+00:00', '2026-10-14T07:30:00+00:00', '2026-09-03T15:03:16.820356+00:00', '2026-09-19T12:35:56.215794+00:00', 'ofbrciyc.com.au/event/bingo/2026-10-14', 'hutchinsonmn.gov/event/city-council-meeting-2/2026-12-22'),
    ('f9ddae2b', '54ac843f', 'Musical Bingo', 'Musical Bingo', '2026-10-14T07:30:00+00:00', '2026-10-14T07:30:00+00:00', '2026-10-14T07:30:00+00:00', '2026-08-22T09:42:25.464466+00:00', '2026-09-19T12:35:56.215794+00:00', 'ofbrciyc.com.au/event/musical-bingo-2/2026-10-14', 'hutchinsonmn.gov/event/city-council-meeting-2/2026-12-22'),
    ('f6346e10', '69676548', '$5 Happy Hour', '$5 Happy Hour', '2026-10-14T06:00:00+00:00', '2026-10-14T07:00:00+00:00', '2026-10-14T07:00:00+00:00', '2026-08-20T09:49:45.341991+00:00', '2026-09-25T13:48:06.740055+00:00', 'manlyleagues.com.au/event/happy-hour-49-off/2026-10-14', 'overtonpark.org/event/field-notes-2/2026-11-16'),
    ('f894eb5c', '8cd86eee', 'We Love Schnitzels Wednesday Night', 'We Love Schnitzels Wednesday Night', '2026-10-14T06:30:00+00:00', '2026-10-14T09:30:00+00:00', '2026-10-14T09:30:00+00:00', '2026-08-20T09:49:44.47862+00:00', '2026-09-11T12:40:33.421221+00:00', 'clubkirrawee.com.au/event/we-love-schnitzels-wednesday-night/2026-10-14', 'demens.nu/evenement/najaarsontmoetingen/2026-09-21'),
    ('baf7eb85', '9e96684c', 'Tapestry Weaving', 'Tapestry Weaving', '2026-10-14T11:00:00+00:00', '2026-10-14T13:00:00+00:00', '2026-10-14T13:00:00+00:00', '2026-09-11T12:40:33.421221+00:00', '2026-09-27T14:01:44.961441+00:00', 'creatiefschrijven.be/cursussen/nieuw-een-mozaiek-van-jouw-verhaal', 'sacre-coeur-montmartre.com/evenement/office-du-matin/2026-10-22'),
    ('d7330a27', '9e96684c', 'Tapestry Weaving', 'Tapestry Weaving', '2026-10-14T11:00:00+00:00', '2026-10-14T13:00:00+00:00', '2026-10-14T13:00:00+00:00', '2026-08-20T09:49:30.882127+00:00', '2026-09-27T14:01:44.961441+00:00', 'wecl.org.uk/activities-and-events/tapestry-weaving-40/2026-10-14', 'sacre-coeur-montmartre.com/evenement/office-du-matin/2026-10-22'),
    ('121af009', '35066988', 'The Tween Thing', 'The Tween Thing', '2026-10-13T22:00:00+00:00', '2026-10-13T23:30:00+00:00', '2026-10-13T23:30:00+00:00', '2026-09-19T12:35:54.168946+00:00', '2026-09-25T13:48:06.145102+00:00', 'laurelms.com/event/the-tween-thing-3/2026-10-13', 'lafittegreenway.org/event/move-groove-2/2026-10-07'),
    ('8f7a47bc', '15fec2cb', 'Third Hill Brewing Pub Run', 'Third Hill Brewing Pub Run', '2026-10-13T22:00:00+00:00', '2026-10-13T23:00:00+00:00', '2026-10-13T23:00:00+00:00', '2026-08-04T09:57:02.057244+00:00', '2026-08-26T15:30:52.489328+00:00', 'mcrrc.org/calendar-event/pub-runs-2-2/2026-10-13', 'lgbthealth.org.uk/event/building-us-2/2026-11-16'),
    ('38a770ec', '48386a4c', 'Girls Brigade', 'Girls Brigade', '2026-10-13T17:30:00+00:00', '2026-10-13T19:00:00+00:00', '2026-10-13T19:00:00+00:00', '2026-08-20T09:49:32.28088+00:00', '2026-09-03T15:03:19.421286+00:00', 'paisleystgeorges.org.uk/event/girls-brigade-160', 'thesporties.com.au/event/tradies-happy-hour/2026-09-25'),
    ('6687fa5c', '66ceb356', 'Banko', 'Banko', '2026-10-13T17:00:00+00:00', '2026-10-13T20:00:00+00:00', '2026-10-13T20:00:00+00:00', '2026-09-01T15:26:54.706686+00:00', '2026-09-11T12:40:33.848241+00:00', 'xn--lsbyforsamlingshus-4tb.dk/arrangement/banko-3/2026-10-13', 'demens.nu/evenement/koffieklets/2026-10-05'),
    ('a2b24b3e', '704f6f3c', '(10AM-12AM Hourly) The Hollywood Comedy (in LA)', '(10AM-12AM Hourly) The Hollywood Comedy (in LA)', '2026-10-13T17:00:00+00:00', '2026-10-14T06:00:00+00:00', '2026-10-14T06:00:00+00:00', '2026-08-19T09:30:27.969218+00:00', '2026-09-04T20:38:35.551752+00:00', 'slotted.co/thehollywoodcomedy', 'ylojarvi.fi/tapahtuma/tiurankammarin-tuolijumppa-3/2026-09-08'),
    ('abc14914', 'a7dfc5ee', 'Tuesdays at Twilight', 'Tuesdays at Twilight', '2026-10-13T23:00:00+00:00', '2026-10-14T01:00:00+00:00', '2026-10-14T01:00:00+00:00', '2026-09-28T16:38:22.487545+00:00', '2026-10-01T15:26:23.473186+00:00', 'neworleanscitypark.org/event/tuesdays-at-twilight/2026-10-13', 'taumarunui.co.nz/event/progressive-hatha-yoga-for-all/2026-12-22'),
]
for h_, k_, ht, kt, st, he, ke, hc, kc, hl, kl in WRONG_SITE:
    pair = [real(h_, ht, st, he, hc, hl), real(k_, kt, st, ke, kc, kl)]
    if survivor_of(pair) != h_:
        check(f"the venue's own {ht[:30]!r} ({h_}) survives the row linking {kl[:40]}", False)
check(f"all {len(WRONG_SITE)} production wrong-site survivors give way to the venue's own row",
      all(survivor_of([real(h_, ht, st, he, hc, hl), real(k_, kt, st, ke, kc, kl)]) == h_
          for h_, k_, ht, kt, st, he, ke, hc, kc, hl, kl in WRONG_SITE))
# The build's 5 commonpoint hides that kept 'Copy of - X' over X.
COPIES = [
    ('330050e3', '17687e70', '2.1 Oct-June – 5 day program', 'Copy of – 2.1 Oct-June – 5 day program', '2026-10-14T18:00:00+00:00', '2026-10-14T22:00:00+00:00', '2026-10-10T14:37:26.944857+00:00', '2026-10-10T14:37:27.44076+00:00', 'commonpoint.org/event/2-1-oct-june-5-day-program/2026-10-14', 'commonpoint.org/event/copy-of-2-1-oct-june-5-day-program/2026-10-14'),
    ('a16e4d8f', '30e49d13', '2.1 Oct-June – 5 day Bus', 'Copy of – 2.1 Oct-June – 5 day Bus', '2026-10-14T18:00:00+00:00', '2026-10-14T22:00:00+00:00', '2026-10-10T14:37:26.944857+00:00', '2026-10-10T14:37:27.44076+00:00', 'commonpoint.org/event/2-1-oct-june-5-day-bus/2026-10-14', 'commonpoint.org/event/copy-of-2-1-oct-june-5-day-bus/2026-10-14'),
    ('698954fc', '2934156d', '2.1 Oct-June – 5 day Bus', 'Copy of – 2.1 Oct-June – 5 day Bus', '2026-10-13T18:00:00+00:00', '2026-10-13T22:00:00+00:00', '2026-10-10T14:37:26.516731+00:00', '2026-10-10T14:37:26.944857+00:00', 'commonpoint.org/event/2-1-oct-june-5-day-bus/2026-10-13', 'commonpoint.org/event/copy-of-2-1-oct-june-5-day-bus/2026-10-13'),
    ('722bc04e', 'a072c7a6', 'Bronx – Tuesday – Level 1 – (5-9 years) – 5:15PM-6:00PM', 'Copy of – Bronx – Tuesday – Level 1 – (5-9 years) – 5:15PM-6:00PM', '2026-10-13T21:15:00+00:00', '2026-10-13T22:00:00+00:00', '2026-10-10T14:37:26.944857+00:00', '2026-10-10T14:37:26.944857+00:00', 'commonpoint.org/event/bronx-tuesday-level-1-5-9-years-515pm-600pm/2026-10-13', 'commonpoint.org/event/copy-of-bronx-tuesday-level-1-5-9-years-515pm-600pm/2026-10-13'),
    ('b3850a74', 'c9f6b65d', '2.1 Oct-June – 5 day program', 'Copy of – 2.1 Oct-June – 5 day program', '2026-10-13T18:00:00+00:00', '2026-10-13T22:00:00+00:00', '2026-10-10T14:37:26.516731+00:00', '2026-10-10T14:37:26.516731+00:00', 'commonpoint.org/event/2-1-oct-june-5-day-program/2026-10-13', 'commonpoint.org/event/copy-of-2-1-oct-june-5-day-program/2026-10-13'),
]
check(f"all {len(COPIES)} commonpoint originals survive their 'Copy of' twins (made in one read)",
      all(survivor_of([real(h_, ht, st, en, hc, hl), real(k_, kt, st, en, kc, kl)]) == h_
          for h_, k_, ht, kt, st, en, hc, kc, hl, kl in COPIES))
renamed = real("rn2", "Paramount Theatre presents: Gary Clark Jr.", "2026-10-14T02:00:00+00:00", "2026-10-14T05:00:00+00:00",
               "2026-09-30T12:12:41+00:00", gc["link"])
check("control: on ONE page the newer title still wins (the key the source still emits)", survivor_of([gc, renamed]) == "rn2")

print("\na title that says the event is off is never hidden behind one that does not")
pr = "calendar.prattlibrary.org/event/preschool_storytime_8477"
old_ = real("8ddb5af5", "Preschool Storytime", "2026-10-14T14:15:00+00:00", "2026-10-14T15:15:00+00:00",
            "2026-08-04T09:56:45.695545+00:00", pr, "Patterson Park")
cur = real("2d3fad89", "Canceled: Preschool Storytime", "2026-10-14T14:15:00+00:00", "2026-10-14T15:15:00+00:00",
           "2026-09-24T16:01:08.232031+00:00", pr, "Patterson Park")
check("control: nobody on either, the newer 'Canceled:' row survives and the stale one is hidden",
      survivor_of([old_, cur]) == "2d3fad89" and hidden_of([old_, cur]) == {"8ddb5af5"})
_, p = decide([old_, cur], rsvp={"8ddb5af5"})
check("an RSVP on the stale row keeps it, and the 'Canceled:' row is left for a person, not hidden",
      p[0]["survivor"] == "8ddb5af5" and p[0]["hide"] == [] and p[0]["left"] == ["2d3fad89"])
kyr = "calendar.prattlibrary.org/event/know-your-rights-renter-tenant-advocacy-chr-2026"
a = real("85c1e7f8", "Postponed: Know Your Rights - Renter/Tenant Advocacy with the Pro Bono Resource Center of Maryland",
         "2026-10-14T17:30:00+00:00", "2026-10-14T18:30:00+00:00", "2026-08-27T19:27:24.848079+00:00", kyr)
b = real("41a172a0", "Know Your Rights - Renter/Tenant Advocacy with the Pro Bono Resource Center of Maryland",
         "2026-10-14T17:30:00+00:00", "2026-10-14T18:30:00+00:00", "2026-08-28T20:29:26.07291+00:00", kyr)
_, p = decide([a, b])
check("'Postponed: Know Your Rights' is left for a person, not hidden behind the plain title",
      p[0]["hide"] == [] and p[0]["left"] == ["85c1e7f8"])
a = real("d3a384ba", "Not cancelled - Live band karaoke / multigroup event", "2026-10-21T01:00:00+00:00",
         "2026-10-21T05:00:00+00:00", "2026-10-07T15:22:02.565139+00:00", "meetup.com/iwanttodothatchicago/events/316360819",
         "All Star Seafood and Sports")
b = real("fa046719", "Live band karaoke/ Multigroup event", "2026-10-21T01:00:00+00:00", "2026-10-21T05:00:00+00:00",
         "2026-10-06T15:16:39.042968+00:00", "meetup.com/chicagoismyoyster/events/316789935", "All Star Seafood and sports")
check("control: 'Not cancelled - ...' is not a cancel mark (two Meetup groups, one karaoke night)",
      not D.says_off(a) and len(hidden_of([a, b])) == 1)

print("\naudience words the sync's list lacks (kept local to the collapser)")
a = real("f1", "Schwimmen für Frauen", "2026-10-15T17:00:00+00:00", "2026-10-15T18:00:00+00:00",
         "2026-09-01T07:00:00+00:00", "baeder.example.de/kurs/schwimmen-1", "Stadtbad")
b = real("f2", "Schwimmen", "2026-10-15T17:00:00+00:00", "2026-10-15T18:00:00+00:00",
         "2026-09-20T07:00:00+00:00", "baeder.example.de/kurs/schwimmen-2", "Stadtbad")
check("[synthetic] a women's swim is not the public swim ('Frauen')", D.match(a, b, NO_LINKS) is None)
a.update(title="Natación para mujeres")
b.update(title="Natación")
check("[synthetic] 'Natación para mujeres' is not 'Natación'", D.match(a, b, NO_LINKS) is None)
check("the sync's own audience list is unchanged (absent_successors reads it)",
      not D._AUDIENCE_WORD.fullmatch("frauen") and D.AUDIENCE_EXTRA.fullmatch("frauen"))

# --------------------------------------------------------------------------- #
# The second safety review (2026-10-13): its report run of the revised module
# over 2026-10-15 (anon, read only; 558 planned hides re-read by id and read
# by hand, 13 wrong) and its 23-case adversarial suite. Every case is here.
# A case marked KNOWN pins a shape no rule refuses yet, with what the rule
# that would refuse it costs, so changing it is a decision and not a drift.
# --------------------------------------------------------------------------- #
print("\nproduction rows of 2026-10-15 (the second safety review)")
gig = real("8b849a01", "Hazlett", "2026-10-15T02:00:00+00:00", "2026-10-15T05:00:00+00:00",
           "2026-07-19T07:31:41.111435+00:00", "ticketmaster.ca/hazlett-vancouver-british-columbia-10-14-2026/event/110064efdcf0b40a",
           "Commodore Ballroom", 49.2806462, -123.1208652, category="music")
pre = real("c0cf381f", "The Pre-Show Speakeasy with Hazlett - NOT A SHOW TICKET", "2026-10-15T02:00:00+00:00",
           "2026-10-15T05:00:00+00:00", "2026-07-30T09:33:02.169778+00:00",
           "ticketmaster.ca/the-preshow-speakeasy-with-hazlett-not-vancouver-british-columbia-10-14-2026/event/110064f6bdbfabda",
           "Commodore Ballroom", 49.2806462, -123.1208652, category="other")
check("the Hazlett concert is not hidden behind 'The Pre-Show Speakeasy with Hazlett - NOT A SHOW TICKET'",
      D.why_not(gig, pre, NO_LINKS) == "ticket add-on")
tmx = "ticketmaster.com/san-antonio-spurs-vs-phoenix-suns-san-antonio-texas-10-14-2026/event/"
spurs = [real("2704d952", "San Antonio Spurs vs. Phoenix Suns", "2026-10-15T00:00:00+00:00", "2026-10-15T03:00:00+00:00",
              "2026-07-17T01:09:43.157476+00:00", tmx + "3a0064eee408dcfc", "Frost Bank Center", 29.4330386, -98.4337987,
              category="sports")]
for i_, t_, e_ in (("1e527495", "Courtside Experience", "3a006515ae79eb85"), ("edd874cc", "Frost Club Level Access", "3a006515ae79eb86"),
                   ("d9455050", "Post-Game Free Throw", "3a006515ae79eb87")):
    spurs.append(real(i_, "San Antonio Spurs vs. Phoenix Suns " + t_, "2026-10-15T00:00:00+00:00", "2026-10-15T03:00:00+00:00",
                      "2026-10-06T13:28:44.688413+00:00", tmx + e_, "Frost Bank Center", 29.4330386, -98.4337987, category="other"))
check("the Spurs-Suns game survives its 'Courtside Experience' package (a newer row, sports -> other)",
      survivor_of(spurs[:2]) == "2704d952")
check("... and the 4-row cluster production had (Courtside, Frost Club Level Access, Post-Game Free Throw) keeps the game",
      survivor_of(spurs) == "2704d952" and hidden_of(spurs) == {"1e527495", "edd874cc", "d9455050"})
atel = real("dceff9c9", 'Atelier "Handicap et Fonction Publique"', "2026-10-15T12:00:00+00:00", "2026-10-15T14:30:00+00:00",
            "2026-10-06T16:48:43.697913+00:00", "openagenda.com/francetravail/events/atelier-handicap-et-fonction-publique-5749624",
            "Agence LYON CROIX-ROUSSE", 45.726933, 4.837876)
web = real("5fb1c752", "Handicap et Fonction Publique", "2026-10-15T12:00:00+00:00", "2026-10-15T13:30:00+00:00",
           "2026-10-08T15:56:28.240817+00:00", "openagenda.com/francetravail/events/handicap-et-fonction-publique-8618991",
           "Lyon - Agence VENISSIEUX", 45.726933, 4.837876)
check("KNOWN: Croix-Rousse's in-person workshop still matches Vénissieux's webinar (one agenda pins both to 69007; "
      "'one read, two venues' per agenda refuses 2 likely-true France Travail pairs; an online word in one title "
      "refuses 6 hybrid IBM watch parties on 10-15 and 2 census true pairs)", D.match(atel, web, NO_LINKS) == "same-slot")
ton = real("f1fff4b6", "Recreation: Zumba Toning", "2026-10-15T07:00:00+00:00", "2026-10-16T06:59:59+00:00",
           "2026-10-08T14:34:34.442318+00:00", "cnh.bc.ca/event/zumba-toning", "CNH Main House", 49.2367332, -123.032835)
zum = real("28d6fb5b", "Recreation: Zumba", "2026-10-15T07:00:00+00:00", "2026-10-16T06:59:59+00:00",
           "2026-10-08T14:34:34.442318+00:00", "cnh.bc.ca/event/zumba", "CNH Main House", 49.2367332, -123.032835)
check("'Zumba Toning' is not hidden behind 'Zumba': two clockless day rows made in one read, titles differ",
      D.why_not(zum, ton, NO_LINKS) == "two clockless day rows, one read, titles differ")
check("control: two clockless day rows made in one read with ONE title still match",
      D.match(dict(zum, link="cnh.bc.ca/event/zumba-2"), zum, NO_LINKS) == "same-slot")
for own_, wrong_, t_, s_, e_, mo, mw, lo, lw, pl, la_, lo_ in (
        ("fc87af74", "8cc6b770", "Plateau Stand-Up Gold Edition", "2026-10-15T17:30:00+00:00", "2026-10-15T19:00:00+00:00",
         "2026-09-11T12:40:37.492561+00:00", "2026-09-24T13:21:30.466213+00:00", "comedyket.be",
         "espaciomujermadrid.es/evento/taller-de-canto-coral-y-reparacion-emocional-desde-la-voz-2",
         "Comedy Ket – rue Haute", 50.8471433, 4.3471005),
        ("7e1b66bc", "043c0ed7", "Thursday Night Club Raffles", "2026-10-15T08:00:00+00:00", "2026-10-15T08:00:00+00:00",
         "2026-08-22T09:42:27.113083+00:00", "2026-09-19T12:35:59.817839+00:00",
         "thesporties.com.au/event/thursday-night-club-raffles/2026-10-15",
         "espaciomujermadrid.es/evento/monografico-empoderamiento-genero-y-autoestima", "Warilla Sports Club", -34.5586459, 150.8622122),
        ("b6dcffc9", "f36cda3a", "Initiation à l’électricité et l’électronique niveau débutant", "2026-10-15T18:00:00+00:00",
         "2026-10-15T19:30:00+00:00", "2026-09-20T12:53:42.395085+00:00", "2026-09-25T13:48:08.254887+00:00",
         "culture-numerique.com/agenda/initiation-a-lelectricite-et-lelectronique-niveau-debutant-4",
         "sfct.org/event/stand-up-for-nature-2", "Culture numerique", 48.6924296, 2.4329022)):
    a = real(own_, t_, s_, e_, mo, lo, pl, la_, lo_)
    b = real(wrong_, t_, s_, e_, mw, lw, pl, la_, lo_)
    check(f"the venue's own {t_[:30]!r} survives the newer row whose undated link is {lw.split('/')[0]}'s "
          f"{lw.rsplit('/', 1)[-1][:28]!r}", survivor_of([a, b]) == own_)
check("D.link_names_row: a slug of 2+ words none of which is in the title or place is another event's page",
      not D.link_names_row(b) and D.link_names_row(a)
      and D.link_names_row(dict(a, link="meetup.com/some-group/events/316254383"))
      and D.link_names_row(dict(a, link="comedyket.be")))

print("\nproduction rows of 2026-10-16 (the third safety read: one publisher, two sessions)")
nevas = "meetup.com/new-england-volleyball-and-socializing-nevas/events/"
vb_open = real("de09c841", "Intermediate Indoor volleyball", "2026-10-16T23:00:00+00:00", "2026-10-17T01:00:00+00:00",
               "2026-10-07T15:24:56.92608+00:00", nevas + "316877293", "Husky Den", 41.876472, -72.717155)
vb_inv = real("a5c56935", "High Intermediate Indoor Volleyball (invite only)", "2026-10-16T23:00:00+00:00",
              "2026-10-17T01:00:00+00:00", "2026-10-11T14:53:53.416743+00:00", nevas + "316929269",
              "Husky Den (new location)", 41.876472, -72.717155)
check("'Intermediate Indoor volleyball' is not hidden behind 'High Intermediate ... (invite only)': two levels, one court",
      hidden_of([vb_open, vb_inv]) == set() and D.why_not(vb_open, vb_inv, {}) == "same slot, two levels")
check("level_marks: 'high' counts only before a level word, 'only' never ('8 Nights Only' is not a level)",
      D.level_marks("High Intermediate Indoor Volleyball (invite only)") == {"high intermediate", "intermediate", "invite"}
      and D.level_marks("High Hopes Tour") == set() and D.level_marks("Live in Concert: 8 Nights Only") == set()
      and D.level_marks("Salsa for Beginners") == {"beginners"})
cb_tm = real("a6d2a626", "Clint Black & Midland - Live in Concert: 8 Nights Only", "2026-10-15T23:00:00+00:00",
             "2026-10-16T02:00:00+00:00", "2026-07-11T08:45:44.854207+00:00",
             "ticketmaster.com/clint-black-midland-live-in-concert-louisville-kentucky-10-15-2026/event/160064b3eaeff999",
             "The Louisville Palace", 38.2481389, -85.7580034)
cb_sg = real("65ca9def", "Clint Black with Midland", "2026-10-15T23:00:00+00:00", "2026-10-16T02:00:00+00:00",
             "2026-10-08T19:54:06.740324+00:00",
             "seatgeek.com/clint-black-tickets/louisville-kentucky-louisville-palace-2026-10-15-7-pm/concert/18282655",
             "Louisville Palace", 38.248206454723, -85.757932867672)
check("... so Clint Black's two ticket sites (10-15) are still one concert", D.match(cb_tm, cb_sg, {}) == "same-slot")
pima = "pima.bibliocommons.com/events/"
our = real("a5ace907", "Our Space", "2026-10-16T18:00:00+00:00", "2026-10-16T19:00:00+00:00",
           "2026-09-25T13:52:34.59265+00:00", pima + "6a9224c84cb69d003e242cb5", "Eckstrom-Columbus Library",
           32.2065444, -110.9003283, category="party", categories=["fitness"])
services = [real(i_, t_ + " at Our Space", "2026-10-16T18:00:00+00:00", "2026-10-16T19:00:00+00:00", m_, pima + l_,
                 "Eckstrom-Columbus Library", 32.2065444, -110.9003283, category="learning")
            for i_, t_, m_, l_ in (("3522a12c", "Vote Riders Identification Clinic", "2026-09-25T13:52:39.573261+00:00",
                                    "6aa826ae3dd190003e71d542"),
                                   ("9c8c6f98", "Homeless Resource Navigator", "2026-09-25T13:52:39.315042+00:00",
                                    "6a7bbd7a3f18f80030ba881d"),
                                   ("c46f577a", "Esperanza: A Fresh Start for Homeless Vets", "2026-10-02T14:47:05.094076+00:00",
                                    "6abef4fca85a2c00337c8696"),
                                   ("db6bf01d", "Community Mental Health and Addiction Resources",
                                    "2026-10-01T15:27:08.425052+00:00", "6abd9dc59d27a000454dbea0"))]
check("four services 'X at Our Space' (each its organisation's own page and text) are not hidden behind 'Our Space'",
      hidden_of([our] + services) == set()
      and all(D.why_not(our, x, {}) == "same slot, a service held at the other" for x in services))
check("held_at: 'at' says where it is held; a package sold at the show and a 'Copy of' are not services",
      D.held_at("Our Space", "Vote Riders Identification Clinic at Our Space")
      and not D.held_at("Gary Clark Jr.", "Paramount Theatre Club Seating: Gary Clark Jr.")
      and not D.held_at("Duran Duran", "Venue Premium at Duran Duran")
      and not D.held_at("Our Space", "Copy of at Our Space")
      and not D.held_at("Our Space", "Our Space at the Library"))


print("\nshapes the rules allow (the second safety review's synthetic cases)")
a = real("b1", "Lane 50m Med Thu 12:45", "2026-10-15T11:45:00+00:00", "2026-10-15T12:45:00+00:00", "2026-10-10T07:00:00+00:00",
         "book.everyoneactive.com/connect/landing.aspx?Site=0353&Activities=3534", "Ponds Forge Sports Centre")
b = real("b2", "Lane 50m Med Thu 12:45", "2026-10-15T11:45:00+00:00", "2026-10-15T12:45:00+00:00", "2026-10-11T07:00:00+00:00",
         "everyoneactive.com/centre/ponds-forge-international-sports-centre", "Ponds Forge Sports Centre")
check("[production shape] the booking-platform refusal does not depend on which row has the smaller id",
      D.match(a, b, NO_LINKS) is None and D.match(b, a, NO_LINKS) is None)
t1 = real("t1", "Offener Familientreff", "2026-10-14T08:00:00+00:00", "2026-10-14T11:30:00+00:00", "2026-10-05T17:06:07+00:00",
          "fiz-leipzig.de/veranstaltung/offener-familientreff-8/2026-10-14", "Familienzentrum Thekla")
t2 = real("t2", "Offener Familientreff", "2026-10-14T08:00:00+00:00", "2026-10-14T11:30:00+00:00", "2026-10-08T17:06:07+00:00",
          "fiz-leipzig.de/veranstaltung/offener-familientreff-4/2026-10-14", "Familienzentrum Mockau")
check("KNOWN: Thekla and Mockau still match when the source added one 3 days later ('two venues' without the "
      "one-read condition refuses 3 census true pairs and ~3 of 6 production ones)", D.match(t1, t2, NO_LINKS) == "same-slot")
lib = real("e1", "Toddler Time", "2026-10-15T14:00:00+00:00", "2026-10-15T15:00:00+00:00", "2026-10-04T17:01:16+00:00",
           "library.example.org", "Danforth Library", 43.69177, -79.30157)
cc = real("e2", "Toddler Time", "2026-10-15T14:00:00+00:00", "2026-10-15T16:00:00+00:00", "2026-10-04T17:01:28+00:00",
          "ymca.example.org", "East YMCA", 43.69238, -79.30183)
check("KNOWN: two operators' centres 70 m apart, one read, both 'Toddler Time' (the EarlyON shape) still match "
      "(a two-publisher two-venue rule costs 1 census true pair and 1 production one)", D.match(lib, cc, NO_LINKS) == "same-slot")
a = real("y1", "Yoga", "2026-10-15T16:00:00+00:00", "2026-10-15T17:00:00+00:00", "2026-09-01T07:00:00+00:00",
         "communitycentre.example/events/yoga-1234", "Hillside Community Centre", 47.6000, -122.3000)
b = real("y2", "Yoga for Seniors", "2026-10-15T16:00:00+00:00", "2026-10-15T17:00:00+00:00", "2026-09-20T07:00:00+00:00",
         "library.example/event/yoga-for-seniors-5678", "Hillside Branch Library", 47.6008, -122.3000)
check("[synthetic] two publishers 90 m apart: 'Yoga' is not 'Yoga for Seniors' (1 census true pair, Lenny Pearce's "
      "'Toddler Rave', is the cost)", D.why_not(a, b, NO_LINKS) == "same slot, two publishers, titles")
check("control: across two publishers a show's '(16+)' or '3.0' is still the show",
      D.match(dict(a, title="Seun Kuti"), dict(b, title="Seun Kuti and Egypt 80 (16+)"), NO_LINKS) == "same-slot")
a = real("n1", "Storytime", "2026-10-15T17:30:00+00:00", "2026-10-15T18:00:00+00:00", "2026-09-01T07:00:00+00:00", None,
         "Central Library", 47.6000, -122.3000)
b = real("n2", "Storytime", "2026-10-15T17:30:00+00:00", "2026-10-15T18:00:00+00:00", "2026-09-20T07:00:00+00:00", None,
         "Downtown YMCA", 47.6010, -122.3000)
check("KNOWN: no links, 111 m apart, 'Storytime' at a library and at a YMCA still match (a no-link two-venue rule "
      "drops 5 likely-true production hides and prevents none seen)", D.match(a, b, NO_LINKS) == "same-slot")
fest = real("f1", "Day of the Dead Festival", "2026-11-01T07:00:00+00:00", "2026-11-02T07:00:00+00:00",
            "2026-09-01T07:00:00+00:00", "city.example/events/day-of-the-dead-festival")
par = real("f2", "Day of the Dead Festival: Parade", "2026-11-01T18:00:00+00:00", "2026-11-01T19:00:00+00:00",
           "2026-10-01T07:00:00+00:00", "city.example/events/day-of-the-dead-festival")
check("[synthetic] a one-day festival is not hidden behind its parade added a month later on its page",
      D.why_not(fest, par, NO_LINKS) == "all-day, a part of the day's event" and "f1" not in hidden_of([fest, par]))
lst = "library.example/events/list?tribe-bar-date=2026-10-15"
a = real("l1", "Storytime", "2026-10-15T17:30:00+00:00", "2026-10-15T18:00:00+00:00", "2026-09-01T07:00:00+00:00", lst)
b = real("l2", "Storytime for Toddlers", "2026-10-15T17:30:00+00:00", "2026-10-15T18:00:00+00:00",
         "2026-09-20T07:00:00+00:00", lst)
check("[synthetic] a listing link with a date in its query is not 'the same event page'",
      D.why_not(a, b, NO_LINKS) == "same page, a listing page")
a["link"] = b["link"] = "example.org/whats-on/october2026"
check("[synthetic] a month's listing ('october2026', letters and digits) is not 'the same event page'",
      D.why_not(a, b, NO_LINKS) == "same page, a listing page")
check("control: an id in the query still names an event (Brisbane's trumba eventid), and a Luma token still does",
      D.names_an_event("brisbane.qld.gov.au/trumba?trumbaembed=view%3devent%26eventid%3d201608453")
      and D.names_an_event("luma.com/zzaa4x39"))
treff = real("c1", "Offener Treff", "2026-10-15T15:00:00+00:00", "2026-10-15T17:00:00+00:00", "2026-09-01T07:00:00+00:00",
           "verein.example.de/veranstaltung/offener-treff", "Nachbarschaftshaus")
treff_off = real("c2", "Entfällt: Offener Treff", "2026-10-15T15:00:00+00:00", "2026-10-15T17:00:00+00:00",
           "2026-10-12T07:00:00+00:00", "verein.example.de/veranstaltung/entfaellt-offener-treff", "Nachbarschaftshaus")
check("'Entfällt: Offener Treff' (the import's own off-word) is not hidden behind the stale 'Offener Treff'",
      "c2" not in hidden_of([treff, treff_off]))
treff_off["title"] = "Fällt aus: Offener Treff"
check("'Fällt aus: ...' likewise, and 'verschoben' is a mark too",
      "c2" not in hidden_of([treff, treff_off]) and D.says_off({"title": "Verschoben: Offener Treff"}))

# Production 2026-11-09: the all-day-copy rule would have hidden Asbury Park's
# "(No Meeting)" row behind the stale 7 PM meeting on the same page.
wlc = real("w1", "Wesley Lake Commission", "2026-11-18T00:00:00+00:00", "2026-11-18T02:00:00+00:00",
           "2026-09-01T07:00:00+00:00", "cityofasburypark.com/calendar.aspx?EID=3496", "Asbury Park")
wlc_off = real("w2", "Wesley Lake Commission (No Meeting)", "2026-11-17T05:00:00+00:00", None,
               "2026-11-07T15:47:31+00:00", "cityofasburypark.com/calendar.aspx?EID=3496", "Asbury Park")
check("'Wesley Lake Commission (No Meeting)' is not hidden behind the stale meeting row",
      "w2" not in hidden_of([wlc, wlc_off]) and D.says_off(wlc_off))
check("control: 'No Meeting Required: Open Studio' is not a cancel mark",
      not D.says_off({"title": "No Meeting Required: Open Studio"}))

print("\nthe kept row carries its copies' categories (every door, every category chip)")
M = D.merged_categories
check("no copies: the row's own value comes back as it is (the same list, in its order, or None)",
      M("music", ["party", "food"], []) == ["party", "food"] and M("music", None, []) is None)
check("a copy's primary becomes a secondary of the kept row", M("music", None, [("theater", None)]) == ["theater"])
check("never 'other' (no door), never the kept row's primary (0108's CHECK)", M("music", None, [("other", ["music"])]) is None)
check("its own secondaries first and never displaced, then the copies' primaries, then theirs; at most 2",
      M("kids", ["learning"], [("community", ["party"])]) == ["learning", "community"]
      and M("arts", None, [("kids", ["learning"]), ("party", ["fitness"])]) == ["kids", "party"])
once = M("kids", ["learning"], [("community", ["party"])])
check("applying it twice changes nothing", M("kids", once, [("community", ["party"])]) == once)
check("categories_cover: 'other' never needs carrying, a missing secondary does",
      D.categories_cover("music", None, "other", None) and not D.categories_cover("music", ["theater"], "kids", None))
bv = "Gerald Schoenfeld Theatre"
bv_sg = real("7b45a950", "Buena Vista Social Club", "2026-10-15T23:00:00+00:00", "2026-10-16T02:00:00+00:00",
             "2026-10-12T21:46:45.765836+00:00",
             "seatgeek.com/buena-vista-social-club-tickets/new-york-new-york-gerald-schoenfeld-theatre-2026-10-15-7-pm/concert/18208918",
             bv, 40.758551626649, -73.987100705462, category="music", categories=None)
bv_mu = real("1a6496d3", "Buena Vista Social Club - The Musical - New York", "2026-10-15T23:00:00+00:00",
             "2026-10-16T02:00:00+00:00", "2026-10-08T19:53:21.350604+00:00",
             "seatgeek.com/buena-vista-social-club-the-musical-tickets/broadway/2026-10-15-7-pm/18208918",
             bv, 40.758551626649, -73.987100705462, category="theater", categories=None)
bv_tm = real("8431e506", "Buena Vista Social Club", "2026-10-15T23:00:00+00:00", "2026-10-16T02:00:00+00:00",
             "2026-10-11T13:01:39.944328+00:00",
             "ticketmaster.com/buena-vista-social-club-new-york-new-york-10-15-2026/event/z1r9uzruzqgz1avz6at",
             bv, 40.758551626649, -73.987100705462, category="theater", categories=None)
_, p = decide([bv_sg, bv_mu, bv_tm])
# On 10-15 the kept row was SeatGeek's 'music' row carrying 'theater'. Since
# 2026-11-28 (RESALE) it is Ticketmaster's 'theater' row carrying 'music': the
# other row, the same two doors, which is what the union is for.
check("production 10-15: Broadway's 'Buena Vista Social Club', kept as Ticketmaster's 'theater' row, carries "
      "'music' from SeatGeek's copy, so the show stays in both doors",
      p[0]["survivor"] == "8431e506" and len(p[0]["hide"]) == 2 and p[0]["categories"] == ["music"]
      and p[0]["was"] == ("theater", None))
tv = "Sherwood Public Library"
keep_ = real("35413982", "Teen Volunteer Club", "2026-10-15T23:00:00+00:00", "2026-10-16T00:00:00+00:00",
             "2026-10-02T14:46:29.771222+00:00", "sherwoodoregon.gov/events_detail/teen-volunteer-club-5/2026-10-15", tv,
             45.3566509, -122.8401164, category="volunteer", categories=["community", "kids"])
copy_ = real("ffd57b8e", "Teen Volunteer Club", "2026-10-15T23:00:00+00:00", "2026-10-16T00:00:00+00:00",
             "2026-09-25T13:50:43.242248+00:00", "wccls.bibliocommons.com/events/69fe74250c0f2c4503f98b72", tv,
             45.3567779, -122.8401462, category="kids", categories=["learning", "volunteer"])
_, p = decide([keep_, copy_])
check("production 10-15: a copy whose 'learning' has no room on the kept row (two secondaries already) stays visible",
      p[0]["hide"] == [] and p[0]["no_room"] == ["ffd57b8e"] and p[0]["left"] == ["ffd57b8e"] and p[0]["categories"] is None)
copy_["categories"] = ["volunteer"]
_, p = decide([keep_, copy_])
check("... and once everything it carries is on the kept row, it is hidden with nothing to write",
      [h for h, _ in p[0]["hide"]] == ["ffd57b8e"] and p[0]["categories"] is None)
m1 = real("5f394f03", "Mindful Yoga", "2026-10-13T15:30:00+00:00", "2026-10-13T16:30:00+00:00", "2026-09-15T13:11:39+00:00",
          cpl, None, 41.903937, -87.636761, category="fitness", categories=["learning"])
m2 = real("a61187ae", "Mindful Yoga", "2026-10-13T15:30:00+00:00", "2026-10-13T16:30:00+00:00", "2026-10-10T12:45:22+00:00",
          cpl, None, 41.9041255, -87.6365797, category="fitness", categories=None)
_, p = decide([m1, m2])
check("census: CPL's Mindful Yoga kept as the open-data row ('fitness') takes BiblioCommons' 'learning' (awaresie.com)",
      p[0]["survivor"] == "a61187ae" and p[0]["categories"] == ["learning"])
m2["claimed_at"] = "2026-10-11T00:00:00+00:00"
_, p = decide([m1, m2])
check("a CLAIMED kept row is never written: the copy that would need its categories stays visible",
      p[0]["survivor"] == "a61187ae" and p[0]["hide"] == [] and p[0]["no_room"] == ["5f394f03"])

print("\ncandidates (the grid the job pairs rows on before reading any link)")
pairs = D.candidate_pairs([old, new])
check("the reported pair is a candidate", pairs == [("36d74bf7", "5ec4afa8")])
far = row("far", "Halloween Pet Portraits", "2026-10-13T18:00:00+00:00", "2026-10-13T21:00:00+00:00",
          47.6216, -122.3397, "2026-09-10T12:10:52+00:00")         # ~165 m north
check("a row 165 m away is not", D.candidate_pairs([old, far]) == [])
north = [row("n1", "Fika", "2026-10-14T08:00:00+00:00", "2026-10-14T09:00:00+00:00", 78.2232, 15.6301, "2026-09-01T07:00:00+00:00"),
         row("n2", "Fika", "2026-10-14T08:00:00+00:00", "2026-10-14T09:00:00+00:00", 78.2232, 15.6359, "2026-09-02T07:00:00+00:00")]
cells = [int(r["lon"] // D.GRID_DEG) for r in north]
check(f"at 78.2 N a pair {D.metres(*north):.0f} m apart, {cells[1] - cells[0]} grid cells apart in longitude, is still found",
      D.candidate_pairs(north) == [("n1", "n2")] and D.metres(*north) < D.RADIUS_M and cells[1] - cells[0] >= 2)
other = row("o", "Halloween Pet Portraits", "2026-10-13T19:00:00+00:00", "2026-10-13T22:00:00+00:00",
            47.620128544072, -122.339691343269, "2026-09-10T12:10:52+00:00")
check("another start at the same place is not", D.candidate_pairs([old, other]) == [])
check("two carried rows are not paired again (their own window saw them)",
      D.candidate_pairs([], carry=[old, new]) == [])
check("the window order is -1, 0..20, then -2..-60 (the dearest and least productive last)",
      D.window_order(21, 60) == [-1] + list(range(21)) + list(range(-2, -61, -1)))


# --------------------------------------------------------------------------- #
# the I/O half: a small PostgREST
# --------------------------------------------------------------------------- #
class Resp:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body
        self.text = body if isinstance(body, str) else json.dumps(body)

    def json(self):
        return json.loads(self.text)


def _split(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
            continue
        depth += ch == "("
        depth -= ch == ")"
        cur += ch
    return out + ([cur] if cur else [])


def _val(col, v):
    if v is None:
        return None
    if isinstance(v, list):                       # text[] as PostgREST spells it in a filter
        return "{" + ",".join(v) + "}"
    return (datetime.fromisoformat(str(v).replace("Z", "+00:00")) if col.endswith(("_at", "_until"))
            else str(v))


def _test(r, col, opv):
    v = r.get(col)
    if opv == "is.null":
        return v is None
    if opv == "not.is.null":
        return v is not None
    if opv == "not.is.true":
        return v is not True
    if opv == "is.false":
        return v is False
    op, val = opv.split(".", 1)
    if op == "in":
        return v in val[1:-1].split(",")
    if v is None:
        return False
    a, b = _val(col, v), _val(col, val)
    return {"eq": a == b, "gt": a > b, "gte": a >= b, "lt": a < b, "lte": a <= b}[op]


def _cond(r, expr):
    if expr.startswith("or("):
        return any(_cond(r, e) for e in _split(expr[3:-1]))
    if expr.startswith("and("):
        return all(_cond(r, e) for e in _split(expr[4:-1]))
    col, opv = expr.split(".", 1)
    return _test(r, col, opv)


class FakeRest:
    """events and event_rsvps, with the filters the job uses. `hook(method,
    url, n)` may mutate the tables before a call is answered, or return a
    Resp to answer it instead."""

    def __init__(self, events, rsvps=(), has_column=True, hook=None):
        self.events = {e["id"]: dict(e) for e in events}
        self.rsvps = [{"event_id": i} for i in rsvps]
        self.has_column = has_column
        self.hook = hook
        self.calls = []

    def _answer(self, method, url, body=None):
        self.calls.append((method, url, body))
        if self.hook:
            got = self.hook(method, url, len(self.calls))
            if got is not None:
                return got
        parts = urlsplit(url)
        q = parse_qsl(parts.query, keep_blank_values=True)
        table = parts.path.rsplit("/", 1)[-1]
        if "duplicate_of" in parts.query + json.dumps(body or {}) and not self.has_column:
            return Resp(400, {"code": "PGRST204" if body else "42703",
                              "message": "column events.duplicate_of does not exist"})
        rows = list(self.events.values()) if table == "events" else list(self.rsvps)
        meta = {}
        for k, v in q:
            if k in ("select", "order", "limit", "offset"):
                meta[k] = v
                continue
            if k == "or":                          # a top-level or=(...), as PostgREST takes it
                rows = [r for r in rows if _cond(r, "or" + v)]
                continue
            expr = v[1:-1] if k == "and" else None
            rows = [r for r in rows if (all(_cond(r, e) for e in _split(expr)) if expr is not None
                                        else _test(r, k, v))]
        if method == "GET":
            for key in reversed((meta.get("order") or "").split(",")):
                if key:
                    col = key.split(".")[0]
                    rows.sort(key=lambda r: (_val(col, r.get(col)) is None, _val(col, r.get(col)) or ""))
            off = int(meta.get("offset", 0))
            rows = rows[off:off + int(meta.get("limit", 10 ** 9))]
            cols = (meta.get("select") or "").split(",")
            return Resp(200, [{c: r.get(c) for c in cols} for r in rows])
        for r in rows:
            r.update(body)
        return Resp(200, [{"id": r["id"]} for r in rows])

    def get(self, url, headers=None, timeout=None):
        return self._answer("GET", url)

    def patch(self, url, headers=None, data=None, timeout=None):
        self.prefer = (headers or {}).get("Prefer")
        return self._answer("PATCH", url, json.loads(data))


def ev(i, title, start, end, lat, lon, made, link=None, **kw):
    e = {"id": i, "title": title, "starts_at": start, "ends_at": end, "lat": lat, "lon": lon,
         "created_at": made, "claimed_at": None, "last_message_at": None, "promoted_until": None,
         "external_source": "mapsee", "hidden_at": None, "cancelled_at": None, "pin_only": False,
         "recurring_hours": None, "is_private": False, "duplicate_of": None,
         "description": f"Something.\nTickets / info: https://www.{link}/" if link else "Something."}
    e.update(kw)
    return e


SLU_OLD = "5ec4afa8-3c59-4826-8dfe-6e5aeef468fb"
SLU_NEW = "36d74bf7-1d76-4f88-8cf2-65b2c95c5b8b"


def slu_rows():
    return [ev(SLU_OLD, "Halloween Pet Portraits", "2026-10-13T18:00:00+00:00", "2026-10-13T21:00:00+00:00",
               47.620128544072, -122.339691343269, "2026-09-10T12:10:52+00:00", slu),
            ev(SLU_NEW, "Halloween Pet Portraits Fundraiser", "2026-10-13T18:00:00+00:00",
               "2026-10-13T21:00:00+00:00", 47.620131471803, -122.339691742701, "2026-09-29T13:53:51+00:00", slu),
            ev("99999999-0000-4000-8000-000000000001", "Trivia Night", "2026-10-14T02:00:00+00:00",
               "2026-10-14T04:00:00+00:00", 47.61, -122.33, "2026-09-01T07:00:00+00:00", "bar.example/trivia"),
            # a user's own event, at the same slot with the same title: never read, never written
            ev("99999999-0000-4000-8000-000000000002", "Halloween Pet Portraits", "2026-10-13T18:00:00+00:00",
               "2026-10-13T21:00:00+00:00", 47.620128544072, -122.339691343269, "2026-09-01T07:00:00+00:00",
               external_source=None)]


def run(fake, *args):
    os.environ.update(SUPABASE_URL="https://db.example", SUPABASE_SERVICE_ROLE_KEY="unused-test-key",
                      MAPSEE_TODAY="20261013")
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "r.json")
        with contextlib.redirect_stdout(out):
            code = D.main(list(args) + ["--report", path], http=fake)
        report = json.load(open(path)) if os.path.exists(path) else {}
    return code, out.getvalue(), report


slept = []
D._sleep = slept.append
ticks = iter(range(10 ** 9))
D._clock = lambda: 0.0                               # unless a case moves time


def patches(fake):
    return [c for c in fake.calls if c[0] == "PATCH"]


print("\nreport mode")
fake = FakeRest(slu_rows())
code, out, rep = run(fake, "--days", "2", "--lookback", "1")
check("report mode sends 0 PATCH", patches(fake) == [] and code == 0)
check("it would hide the old title, naming the new one",
      [(h["id"], h["survivor"], h["arm"]) for h in rep["hidden"]] == [(SLU_OLD, SLU_NEW, "same-page")])
check("every request is scoped to imported rows (or reads event_rsvps by id)",
      all("external_source=eq.mapsee" in u or "/event_rsvps?" in u for _, u, _ in fake.calls))
check("the user's own event was never listed", "99999999-0000-4000-8000-000000000002" not in json.dumps(rep))
check("no listing sends offset= or count=",
      not any(("offset=" in u or "count=" in u) for _, u, _ in fake.calls if "/events?" in u))
check("the first listing starts at yesterday's midnight (MAPSEE_TODAY=20261013, window -1)",
      "starts_at.gte.2026-10-12T00%3A00%3A00.000000Z" in next(u for _, u, _ in fake.calls if "and=(" in u))

print("\napply")
fake = FakeRest(slu_rows())
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
w = patches(fake)
check("one PATCH", len(w) == 1 and code == 0)
url, body = w[0][1], w[0][2]
check("the PATCH carries the scope and every guard (claim, hidden, chat, a live promotion)",
      all(s in url for s in ("external_source=eq.mapsee", "claimed_at=is.null", "hidden_at=is.null",
                             "last_message_at=is.null",
                             "or=(promoted_until.is.null,promoted_until.lt.2026-10-13T12%3A00%3A00.000000Z)",
                             f"id=in.({SLU_OLD})")))
check("the listing asks for place_name (two venues on one pin)",
      any("place_name" in u for m, u, _ in fake.calls if "and=(" in u))
check("the body is exactly hidden_at and duplicate_of",
      set(body) == {"hidden_at", "duplicate_of"} and body["duplicate_of"] == SLU_NEW)
check("the stamp is the run's now (MAPSEE_TODAY at 12:00Z)", body["hidden_at"] == "2026-10-13T12:00:00+00:00")
check("the old row is hidden and names the survivor",
      fake.events[SLU_OLD]["hidden_at"] and fake.events[SLU_OLD]["duplicate_of"] == SLU_NEW)
check("the survivor and the user's event are untouched",
      fake.events[SLU_NEW]["hidden_at"] is None
      and fake.events["99999999-0000-4000-8000-000000000002"]["hidden_at"] is None)
check("return=representation, so the count is what the database did", fake.prefer == "return=representation")
code2, out2, rep2 = run(fake, "--apply", "--days", "2", "--lookback", "1")
check("a second run finds nothing (the copy is no longer listed)", patches(fake) == w and rep2["hidden"] == [])

print("\nthe database decides at write time")
claimed_since = FakeRest(slu_rows(), hook=lambda m, u, n: (
    fake_c.events[SLU_OLD].update(claimed_at="2026-10-13T11:00:00+00:00") if m == "PATCH" else None))
fake_c = claimed_since
code, out, rep = run(fake_c, "--apply", "--days", "2", "--lookback", "1")
check("a copy claimed after the listing is not hidden (claimed_at=is.null in the filter)",
      fake_c.events[SLU_OLD]["hidden_at"] is None and "skipped 1" in out)


def hide_survivor(m, u, n):
    if m == "GET" and "select=id&hidden_at=is.null" in u:
        gone.events[SLU_NEW]["hidden_at"] = "2026-10-13T11:00:00+00:00"


gone = FakeRest(slu_rows(), hook=hide_survivor)
code, out, rep = run(gone, "--apply", "--days", "2", "--lookback", "1")
check("a survivor hidden before the write: its cluster is not written",
      patches(gone) == [] and gone.events[SLU_OLD]["hidden_at"] is None and "survivor gone 1" in out)
seen_rsvp = []


def late_rsvp(m, u, n):
    if "/event_rsvps?" in u:
        seen_rsvp.append(u)
        if len(seen_rsvp) == 2:                    # the re-read just before the write
            late.rsvps.append({"event_id": SLU_OLD})


late = FakeRest(slu_rows(), hook=late_rsvp)
code, out, rep = run(late, "--apply", "--days", "2", "--lookback", "1")
check("an RSVP arriving before the write: that row is skipped",
      patches(late) == [] and late.events[SLU_OLD]["hidden_at"] is None and "late RSVP 1" in out)


def arrives(**kw):
    def hook(m, u, n):
        if m == "PATCH":
            arriving.events[SLU_OLD].update(kw)
    return hook


for what, kw in (("a first chat message", {"last_message_at": "2026-10-13T12:00:30+00:00"}),
                 ("a paid promotion", {"promoted_until": "2026-10-20T00:00:00+00:00"})):
    arriving = FakeRest(slu_rows(), hook=arrives(**kw))
    code, out, rep = run(arriving, "--apply", "--days", "2", "--lookback", "1")
    check(f"{what} arriving after the listing keeps the copy visible (the PATCH filter decides)",
          arriving.events[SLU_OLD]["hidden_at"] is None and "skipped 1" in out)
arriving = FakeRest(slu_rows(), hook=arrives(promoted_until="2026-10-12T00:00:00+00:00"))
code, out, rep = run(arriving, "--apply", "--days", "2", "--lookback", "1")
check("control: a promotion that ended before the run does not keep it", arriving.events[SLU_OLD]["duplicate_of"] == SLU_NEW)
misdated = slu_rows()
misdated[1]["description"] = "x\nTickets / info: https://hutchinsonmn.gov/event/city-council-meeting-2/2026-12-22/"
code, out, rep = run(FakeRest(misdated), "--days", "2", "--lookback", "1")
check("a link naming another date is counted and listed in the report (an adapter's bug to find)",
      [r["id"] for r in rep["link_names_another_date"]] == [SLU_NEW] and rep["totals"]["link_names_another_date"] == 1
      and "link names another date" in out)
engaged = FakeRest(slu_rows(), rsvps=[SLU_OLD])
code, out, rep = run(engaged, "--days", "2", "--lookback", "1")
check("a row people are on survives, though older", [h["id"] for h in rep["hidden"]] == [SLU_NEW])

print("\nthe column, and refusals")
nocol = FakeRest(slu_rows(), has_column=False)
code, out, rep = run(nocol, "--apply", "--days", "2", "--lookback", "1")
check("a missing column downgrades --apply to a report and exits 1",
      patches(nocol) == [] and code == 1 and "duplicate_of is missing" in out and rep["mode"] == "report")
code, out, rep = run(FakeRest(slu_rows(), has_column=False), "--days", "2", "--lookback", "1")
check("without --apply a missing column is not a failure", code == 0 and len(rep["hidden"]) == 1)
crowd = [ev(f"aaaaaaaa-0000-4000-8000-{i:012d}", f"Show {i}", "2026-10-13T20:00:00+00:00", "2026-10-13T22:00:00+00:00",
            40.0 + i * 0.01, -74.0, "2026-09-01T07:00:00+00:00", f"tix.example/show-{i}") for i in range(30)]
crowd += [ev(f"bbbbbbbb-0000-4000-8000-{i:012d}", f"Show {i}", "2026-10-13T20:00:00+00:00", "2026-10-13T22:00:00+00:00",
             40.0 + i * 0.01, -74.0, "2026-09-20T07:00:00+00:00", f"tix.example/show-{i}") for i in range(30)]
share = FakeRest(crowd)
code, out, rep = run(share, "--apply", "--days", "1", "--lookback", "0")
check("30 hides in 60 rows (limit max(25, 15%)) refuse the window, exit 1",
      patches(share) == [] and code == 1 and "REFUSED" in out and rep["refused"])
code, out, rep = run(FakeRest(crowd), "--days", "1", "--lookback", "0", "--max-share", "0.6")
check("the same window under a deliberate --max-share 0.6 reports 30", code == 0 and len(rep["hidden"]) == 30)

print("\na door that leaves out a primary (bar.ventures: never a market)")
SY_ = __import__("mapsee_supabase_sync")
check("a market copy's food is not carried onto a community kept row: bar.ventures had neither row",
      M("community", None, [("market", ["food"])]) == ["market"])
check("... so that copy is not covered (oneday.cafe needs its food) and stays visible",
      not D.categories_cover("community", ["market"], "market", ["food"]))
mk_keep = real("f0000001", "Harvest Fair", "2026-10-17T15:00:00+00:00", "2026-10-17T19:00:00+00:00",
               "2026-10-10T08:00:00+00:00", "harvestfair.example/events/harvest-fair-2026", "Town Green",
               category="community", categories=None)
mk_copy = real("f0000002", "Harvest Fair", "2026-10-17T15:00:00+00:00", "2026-10-17T19:00:00+00:00",
               "2026-09-01T08:00:00+00:00", "localharvest.example/market/48123", "Town Green",
               category="market", categories=["food"])
_, p = decide([mk_keep, mk_copy])
check("plan: the market copy behind a community kept row is left visible, and the kept row is not written",
      p[0]["survivor"] == "f0000001" and p[0]["hide"] == [] and p[0]["no_room"] == ["f0000002"]
      and p[0]["categories"] is None)
check("a food copy behind a MARKET kept row is not covered: hiding it took the event off bar.ventures",
      not D.categories_cover("market", ["food"], "food", None) and D.categories_cover("market", ["food"], "market", None))
fd_keep = dict(mk_keep, category="market", categories=["food"])
fd_copy = dict(mk_copy, category="food", categories=None)
_, p = decide([fd_keep, fd_copy])
check("plan: that food copy stays visible beside the market row", p[0]["hide"] == [] and p[0]["no_room"] == ["f0000002"])
check("a market copy behind a FOOD kept row is carried as it always was (bar.ventures already had the event)",
      M("food", None, [("market", ["food"])]) == ["market"] and D.categories_cover("food", ["market"], "market", ["food"]))
both = M("community", None, [("food", None), ("market", ["food"])])
check("once another copy put the event on bar.ventures, a market copy's food may come too; twice changes nothing",
      both == ["food", "market"] and M("community", both, [("food", None), ("market", ["food"])]) == both
      and D.categories_cover("community", both, "market", ["food"]) and D.categories_cover("community", both, "food", None))
check("NOT_PRIMARY_DOORS is bar.ventures' rule: party, music, food, never a market primary",
      SY_.NOT_PRIMARY_DOORS == {"bar": (frozenset({"party", "music", "food"}), frozenset({"market"}))})
lens_js = next((x for x in (os.environ.get("MAPSEE_LENS_JS"), os.path.join(os.path.dirname(os.path.abspath(__file__)),
                "..", "mapsee", "src", "lens.js")) if x and os.path.exists(x)), None)
if lens_js:
    src = open(lens_js, encoding="utf-8").read()
    doors = {}
    for m_ in re.finditer(r'\n  (\w+): \{\n    key: "(\w+)"(.*?)\n  \},', src, re.S):
        body = m_.group(3)
        cats = re.search(r'\n    categories: \[([^\]]*)\]', body)
        notp = re.search(r'\n    notPrimary: \[([^\]]*)\]', body)
        if notp:
            doors[m_.group(2)] = (frozenset(re.findall(r'"(\w+)"', cats.group(1))),
                                  frozenset(re.findall(r'"(\w+)"', notp.group(1))))
    check(f"... and it is every door with notPrimary in {os.path.normpath(lens_js)}", doors == SY_.NOT_PRIMARY_DOORS)
else:
    print("  skip ../mapsee/src/lens.js is not beside this checkout (MAPSEE_LENS_JS names it)")

print("\na copy whose link is another event's page carries nothing (copy_counts)")
doyle_keep = real("945f0330", "Eliott Doyle en spectacle", "2026-10-16T18:00:00+00:00", "2026-10-16T19:10:00+00:00",
                  "2026-08-30T15:00:40.070785+00:00", "lecomedyclub.com/evenements/eliott-doyle-spectacle/2026-10-16",
                  "Le Comedy Club", 48.870786, 2.3485094, category="theater", categories=None)
doyle_copy = real("bc2ff3cc", "Eliott Doyle en spectacle", "2026-10-16T18:00:00+00:00", "2026-10-16T19:10:00+00:00",
                  "2026-09-19T12:35:33.053893+00:00", "pgparks.com/event_list/get-fit-mobile-fitness-on-the-fly/2026-09-24",
                  "Le Comedy Club", 48.870786, 2.3485094, category="theater", categories=["fitness"])
_, p = decide([doyle_keep, doyle_copy])
check("production 10-16: the comedy show's copy linking a parks department's fitness class is hidden, and its "
      "'fitness' is not carried onto the comedy club's row",
      p[0]["survivor"] == "945f0330" and [h for h, _ in p[0]["hide"]] == ["bc2ff3cc"] and p[0]["categories"] is None
      and p[0]["not_counted"] == ["bc2ff3cc"])
check("copy_counts: another date in the link, or a slug naming another event, and the copy does not count; "
      "its own page does", not D.copy_counts(doyle_copy) and D.copy_counts(doyle_keep)
      and not D.copy_counts(dict(doyle_keep, link="espaciomujermadrid.es/evento/taller-de-canto-coral-para-mujeres"))
      and D.copy_counts({"title": "X", "description": "no link", "starts_at": "2026-10-16T18:00:00+00:00"}))
fe = real("c1000001", "Free English Classes", "2026-10-16T17:00:00+00:00", "2026-10-16T19:00:00+00:00",
          "2026-09-01T08:00:00+00:00", "laurelms.com/event/story-time-at-the-laurel-jones-county-library/2027-03-02",
          "Jones County Library", category="learning", categories=["fitness"])
check("a dated other event's link (2027-03-02 on a 10-16 row) counts for nothing either", not D.copy_counts(fe))


print("\nthe kept row's categories, written before its copies are hidden")


def cat_rows(keep_cats=None, copy_cat="kids", copy_cats=None):
    rows = slu_rows()
    rows[0].update(category=copy_cat, categories=copy_cats)          # the old title: hidden
    rows[1].update(category="community", categories=keep_cats)       # the new title: kept
    return rows


fake = FakeRest(cat_rows())
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
w = patches(fake)
check("two PATCHes: the kept row's categories, then the hide", len(w) == 2 and code == 0
      and w[0][2] == {"categories": ["kids"]} and set(w[1][2]) == {"hidden_at", "duplicate_of"})
check("the categories PATCH names the row and everything it was read with (unclaimed, visible, its category "
      "and categories): the database decides",
      all(s in w[0][1] for s in (f"id=eq.{SLU_NEW}", "external_source=eq.mapsee", "claimed_at=is.null",
                                 "hidden_at=is.null", "category=eq.community", "categories=is.null")))
check("the kept row now carries the copy's category, and the copy is hidden behind it",
      fake.events[SLU_NEW]["categories"] == ["kids"] and fake.events[SLU_OLD]["duplicate_of"] == SLU_NEW
      and rep["hidden"][0]["survivor_categories_to"] == ["kids"])
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
check("the next night finds the union in place and writes nothing",
      len(patches(fake)) == 2 and "Hidden copies: 1 behind 1 kept row(s)" in out and "lacked" not in out)
fake.events[SLU_NEW]["categories"] = None                             # a refresh wrote the row's own value
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
w = patches(fake)
check("a kept row a sync rewrote without the union gets it back first thing, from the copy behind it",
      fake.events[SLU_NEW]["categories"] == ["kids"] and len(w) == 3 and "categories=is.null" in w[2][1]
      and "1 kept row(s) lacked a copy's category: given the union 1" in out and rep["kept_rows"]["given"] == 1)
fake.events[SLU_NEW]["categories"] = ["music", "food"]               # two secondaries: no room for 'kids'
code, out, rep = run(fake, "--days", "2", "--lookback", "1")
check("report mode only counts it: 1 copy to un-hide, nothing written",
      len(patches(fake)) == 3 and rep["kept_rows"]["unhidden"] == 1 and fake.events[SLU_OLD]["hidden_at"])
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
check("--apply UN-hides a copy whose categories no longer fit (it is the only row left in that door)",
      fake.events[SLU_OLD]["hidden_at"] is None and fake.events[SLU_OLD]["duplicate_of"] is None
      and "duplicate_of=eq." + SLU_NEW in patches(fake)[3][1] and "cancelled_at=is.null" in patches(fake)[3][1])
check("... and that night's window does not hide it again: no room is 'left for a person'",
      [l["why"] for l in rep["left"]] == ["its categories do not fit on the kept row"] and rep["hidden"] == [])


def moved(m, u, n):
    if m == "PATCH" and "categories=" in u and "duplicate_of" not in u:
        moving.events[SLU_NEW]["categories"] = ["arts"]              # the sync wrote it a moment ago


moving = FakeRest(cat_rows(), hook=moved)
code, out, rep = run(moving, "--apply", "--days", "2", "--lookback", "1")
check("a kept row whose categories moved since the listing is not written, and neither are its copies",
      moving.events[SLU_OLD]["hidden_at"] is None and moving.events[SLU_NEW]["categories"] == ["arts"]
      and "kept row moved 1" in out and code == 0)
mine = cat_rows()
mine[1]["claimed_at"] = "2026-10-01T00:00:00+00:00"
fake = FakeRest(mine)
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
check("a claimed kept row is never written; the copy that needs its categories stays visible",
      patches(fake) == [] and rep["left"][0]["why"] == "its categories do not fit on the kept row")
hid = cat_rows()
hid[0].update(hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=SLU_NEW)
hid[1].update(hidden_at="2026-10-12T13:00:00+00:00")                 # taken down since
code, out, rep = run(FakeRest(hid), "--days", "2", "--lookback", "1")
check("a copy whose kept row another writer hid since is counted, and stays hidden",
      rep["kept_rows"]["orphaned"] == 1 and rep["orphaned_copies"] == 1 and "another writer has hidden since" in out)
code, out, rep = run(FakeRest(cat_rows(), has_column=False), "--days", "2", "--lookback", "1")
check("without the column the pass is skipped, as everything that names duplicate_of is", rep["kept_rows"] is None and code == 0)

kept_only = cat_rows()
kept_only[0].update(hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=SLU_NEW)   # hidden on an earlier night
fake = FakeRest(kept_only + [ev("88888888-0000-4000-8000-000000000001", "Halloween Pet Portraits Fundraiser",
                                 "2026-10-13T18:00:00+00:00", "2026-10-13T21:00:00+00:00", 47.620131, -122.339691,
                                 "2026-10-01T07:00:00+00:00", slu)])
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
check("DEDUPE_APPLY=bounded's nightly '--apply --days 0 --lookback 0' lists nothing and hides nothing new, "
      "and still gives a kept row its copies' categories back",
      code == 0 and not any("and=(starts_at" in u for _, u, _ in fake.calls) and rep["windows"] == []
      and fake.events[SLU_NEW]["categories"] == ["kids"]
      and fake.events["88888888-0000-4000-8000-000000000001"]["hidden_at"] is None)

# The nightly pass and a copy whose link is another event's page: its text is
# read (only because the kept row does not cover it), it does not count, and so
# it is neither given to the kept row nor un-hidden.
misled = cat_rows(copy_cat="community", copy_cats=["fitness"])
misled[0].update(hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=SLU_NEW,
                 description="Tickets / info: https://www.pgparks.com/event_list/get-fit-mobile-fitness-on-the-fly/2026-09-24")
fake = FakeRest(misled)
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
text_reads = [u for m, u, _ in fake.calls if "select=id,title,place_name,starts_at,description" in u]
check("the nightly pass reads the text of a copy its kept row does not cover, finds another event's link, "
      "and leaves both rows as they are",
      code == 0 and len(text_reads) == 1 and f"id=in.({SLU_OLD})" in text_reads[0] and patches(fake) == []
      and fake.events[SLU_OLD]["hidden_at"] and fake.events[SLU_NEW]["categories"] is None
      and rep["kept_rows"]["not_counted"] == 1 and rep["kept_rows"]["short"] == 0)
covered = cat_rows(keep_cats=["kids"])
covered[0].update(hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=SLU_NEW)
fake = FakeRest(covered)
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
# ...by the categories pass, whose select this is. seller_links_pass (below)
# reads every copy's link, which is its whole job, under its own select.
check("a covered copy costs no text read",
      code == 0 and not any("select=id,title,place_name,starts_at,description" in u for m, u, _ in fake.calls)
      and rep["kept_rows"]["short"] == 0)
mkt_kept = cat_rows(keep_cats=["food"], copy_cat="food")
mkt_kept[1].update(category="market")
mkt_kept[0].update(hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=SLU_NEW)
fake = FakeRest(mkt_kept)
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
check("a food copy hidden behind a market row is UN-hidden by the nightly pass: it was the event's way onto "
      "bar.ventures", code == 0 and fake.events[SLU_OLD]["hidden_at"] is None and rep["kept_rows"]["unhidden"] == 1)
dm = cat_rows(copy_cat="community", copy_cats=["fitness"])
dm[0].update(description="Tickets / info: https://www.pgparks.com/event_list/get-fit-mobile-fitness-on-the-fly/2026-09-24")
fake = FakeRest(dm)
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
check("--apply hides a copy whose link is another event's page WITHOUT its categories, and says so",
      code == 0 and fake.events[SLU_OLD]["duplicate_of"] == SLU_NEW and fake.events[SLU_NEW]["categories"] is None
      and len(patches(fake)) == 1 and rep["totals"]["not_counted"] == 1
      and "hidden WITHOUT their categories, because their link is another event's page: 1" in out)
noroom = cat_rows(keep_cats=["music", "food"])
code, out, rep = run(FakeRest(noroom), "--days", "2", "--lookback", "1")
check("the Copies line splits what is left: for a person, and for want of room",
      "1 left visible (0 for a person, 1 because their categories do not fit)" in out
      and "copies left visible because their categories do not fit: 1" in out)

print("\nwrite-time races and bounds (the second safety review's I/O cases)")


def rsvp_lands(m, u, n):
    if m == "PATCH" and "hidden_at" in json.dumps(racing.calls[-1][2] or {}):
        racing.rsvps.append({"event_id": SLU_OLD})


racing = FakeRest(slu_rows(), hook=rsvp_lands)
code, out, rep = run(racing, "--apply", "--days", "2", "--lookback", "1")
check("KNOWN: an RSVP landing after the batch's RSVP re-read and before its PATCH is not seen (events has no column "
      "that says 'has an RSVP', so the PATCH filter cannot ask); the window is one batch",
      racing.events[SLU_OLD]["duplicate_of"] == SLU_NEW)
two = slu_rows() + [ev("77777777-0000-4000-8000-000000000001", "Board Game Night", "2026-10-13T20:00:00+00:00",
                       "2026-10-13T23:00:00+00:00", 40.1, -75.1, "2026-09-01T07:00:00+00:00", "games.example/night-881"),
                    ev("77777777-0000-4000-8000-000000000002", "Board Game Night!", "2026-10-13T20:00:00+00:00",
                       "2026-10-13T23:00:00+00:00", 40.1, -75.1, "2026-09-20T07:00:00+00:00", "games.example/night-881")]
D.ID_BATCH = 1
order = FakeRest(two)
code, out, rep = run(order, "--apply", "--days", "2", "--lookback", "1")
D.ID_BATCH = 100
at = next(k for k, (m, u, _) in enumerate(order.calls) if "select=id&hidden_at=is.null" in u)
seq = "".join("P" if m == "PATCH" else "R" for m, u, _ in order.calls[at:] if m == "PATCH" or "/event_rsvps?" in u)
check("the RSVP re-read is made per batch, just before that batch's PATCH (window: one batch, not the day)",
      code == 0 and seq == "RPRP" and len(patches(order)) == 2)
user = ev("u9", "Mine", "2026-10-13T18:00:00+00:00", "2026-10-13T21:00:00+00:00", 47.6, -122.3, "2026-09-01T00:00:00+00:00",
          slu, external_source="user", hidden_at="2026-10-01T00:00:00+00:00", duplicate_of=SLU_NEW)
fake = FakeRest(slu_rows() + [user])
code, out, _ = run(fake, "--unhide", "--id", "u9", "--apply")
check("--unhide --id on a user's own hidden row (duplicate_of set by hand) leaves it hidden",
      fake.events["u9"]["hidden_at"] == "2026-10-01T00:00:00+00:00" and patches(fake) == [])


def endless_listing(m, u, n):
    if m == "GET" and "and=(starts_at" in u:
        return Resp(200, [{"id": f"r{i:04d}", "title": f"T{i}", "lat": 0.0, "lon": float(i), "category": None,
                           "categories": None, "starts_at": "2026-10-13T18:00:00+00:00",
                           "ends_at": "2026-10-13T19:00:00+00:00", "created_at": "2026-09-01T00:00:00+00:00",
                           "claimed_at": None, "last_message_at": None, "promoted_until": None, "place_name": None}
                          for i in range(1000)])


D._clock = lambda: float(next(ticks))
endless = FakeRest([], hook=endless_listing)
code, out, rep = run(endless, "--days", "1", "--lookback", "0", "--max-seconds", "30")
D._clock = lambda: 0.0
listed = sum(1 for m, u, _ in endless.calls if "and=(starts_at" in u)
check(f"a server that ignores the keyset cannot keep the listing going: {listed} pages, then BACKLOG, exit 1",
      code == 1 and listed < 40 and "BACKLOG" in out)


def endless_rsvps(m, u, n):
    if "/event_rsvps?" in u:
        return Resp(200, [{"event_id": SLU_OLD}] * 1000)


ignoring = FakeRest(slu_rows(), hook=endless_rsvps)
code, out, rep = run(ignoring, "--days", "2", "--lookback", "1")
reads = sum(1 for m, u, _ in ignoring.calls if "/event_rsvps?" in u)
check(f"the RSVP read is a keyset on event_id: a server that ignores it costs {reads} reads, then the window is owed",
      reads == 2 and code == 1 and rep["owed_windows"])
probe = FakeRest([], rsvps=[SLU_OLD] * 1000 + [SLU_NEW])
got = D.read_rsvp_ids(D.Db("https://db.example", "k", probe), [SLU_OLD, SLU_NEW])
reads = [u for m, u, _ in probe.calls if "/event_rsvps?" in u]
check("an event with 1,000 RSVPs fills a page; the next page starts after it (event_id.gt), never offset=",
      got == {SLU_OLD, SLU_NEW} and len(reads) == 2 and f"and=(event_id.gt.{SLU_OLD})" in reads[1]
      and not any("offset=" in u for u in reads))
crowd_ = [dict(e) for e in crowd]


def deaf(m, u, n):
    if m == "PATCH":
        return Resp(200, [])                                         # a filter the database reads differently


code, out, rep = run(FakeRest(crowd_, hook=deaf), "--apply", "--days", "1", "--lookback", "0", "--max-share", "0.6")
check("a hide filter that matches nothing is an error, not a green run ('hid 0 of 30' exits 1)",
      code == 1 and "::error::The hide filter matched 0 of 30" in out)

print("\nthe sync keeps the union when it rewrites a kept row (mapsee_supabase_sync)")
import mapsee_supabase_sync as SY  # noqa: E402


class SyncStub:
    def __init__(self, pages, status=200, body=None):
        self.pages, self.status, self.body, self.calls = list(pages), status, body, []

    def get(self, url, headers=None, timeout=None):
        self.calls.append(url)
        return Resp(self.status, self.body if self.body is not None else (self.pages.pop(0) if self.pages else []))


page1 = [{"id": f"c{i:04d}", "duplicate_of": "k1" if i < 999 else "k2", "category": "kids", "categories": None}
         for i in range(1000)]
page2 = [{"id": "c9999", "duplicate_of": "k2", "category": "theater", "categories": ["music"]}]
st = SyncStub([page1, page2])
got = SY.read_hidden_copies(st, "https://db.example", "k", datetime(2026, 10, 13, tzinfo=timezone.utc))
check("the sync reads the hidden copies in one keyset over the partial index (duplicate_of, then id)",
      len(got["k1"]) == 999 and got["k2"] == [{"id": "c0999", "category": "kids", "categories": None},
                                               {"id": "c9999", "category": "theater", "categories": ["music"]}]
      and len(st.calls) == 2
      and "duplicate_of=not.is.null" in st.calls[0] and "hidden_at=not.is.null" in st.calls[0]
      and "external_source=eq.mapsee" in st.calls[0]
      and "and=(duplicate_of.gte.k2,or(duplicate_of.gt.k2,id.gt.c0999))" in st.calls[1])
check("before 0236 (a 400 naming the column) there is nothing to merge; any other failure is None",
      SY.read_hidden_copies(SyncStub([], 400, {"code": "42703", "message": "column events.duplicate_of does not exist"}),
                            "https://db.example", "k", NOW) == {}
      and SY.read_hidden_copies(SyncStub([], 503, {}), "https://db.example", "k", NOW) is None)
check("a server that ignores the copies' keyset is a failed read (None), not a loop",
      SY.read_hidden_copies(SyncStub([page1, page1, page1]), "https://db.example", "k", NOW) is None)
kept_row = {"external_id": "fp-kept", "category": "music", "categories": None, "title": "Buena Vista Social Club"}
new_row = {"external_id": "fp-new", "category": "music", "categories": None, "title": "Something new"}
COPY_X1 = [{"id": "x1", "duplicate_of": "k-uuid", "category": "theater", "categories": None}]
TEXT_X1 = [{"id": "x1", "title": "Buena Vista Social Club - The Musical - New York", "place_name": "Gerald Schoenfeld",
            "starts_at": "2026-10-16T23:00:00+00:00",
            "description": "Tickets / info: https://seatgeek.com/buena-vista-social-club-the-musical-tickets/broadway/"
                           "2026-10-16-7-pm/17465311"}]
st = SyncStub([COPY_X1, TEXT_X1])
n = SY.merge_copy_categories(st, "https://db.example", "k", [kept_row, new_row], {"fp-kept": {"id": "k-uuid"}}, NOW)
check("a STORED row the collapser kept is written with the union; a new row is not touched",
      n == 1 and kept_row["categories"] == ["theater"] and new_row["categories"] is None)
check("... the copy that adds a category has its text read (one request of ids), to ask whose page its link is",
      len(st.calls) == 2 and "id=in.(x1)" in st.calls[1] and "description" in st.calls[1]
      and "external_source=eq.mapsee" in st.calls[1])
misled = [{"id": "x2", "title": "Eliott Doyle en spectacle", "place_name": "Le Comedy Club",
           "starts_at": "2026-10-16T19:00:00+00:00",
           "description": "Tickets / info: https://www.pgparks.com/event_list/get-fit-mobile-fitness-on-the-fly/2026-09-24"}]
doyle = {"external_id": "fp-doyle", "category": "theater", "categories": ["fitness"], "title": "Eliott Doyle en spectacle"}
n = SY.merge_copy_categories(SyncStub([[{"id": "x2", "duplicate_of": "k-doyle", "category": "theater",
                                          "categories": ["fitness"]}], misled]), "https://db.example", "k",
                             [dict(doyle, categories=None)], {"fp-doyle": {"id": "k-doyle"}}, NOW)
check("a copy whose link is another event's page (a parks department's fitness class) adds nothing",
      n == 0)
row = dict(doyle, categories=None)
SY.merge_copy_categories(SyncStub([[{"id": "x2", "duplicate_of": "k-doyle", "category": "theater",
                                     "categories": ["fitness"]}], misled]), "https://db.example", "k",
                         [row], {"fp-doyle": {"id": "k-doyle"}}, NOW)
check("... so the next write of the kept row clears the misfile an earlier union put there (theater, no fitness)",
      row["categories"] is None)
st = SyncStub([[{"id": "x3", "duplicate_of": "k-uuid", "category": "music", "categories": None}]])
r3 = dict(kept_row, categories=None)
check("a copy that adds nothing costs no text read",
      SY.merge_copy_categories(st, "https://db.example", "k", [r3], {"fp-kept": {"id": "k-uuid"}}, NOW) == 0
      and len(st.calls) == 1)
st = SyncStub([COPY_X1])
st.get = (lambda orig: (lambda url, headers=None, timeout=None: orig(url, headers, timeout) if "duplicate_of=not.is.null"
                         in url else Resp(500, {})))(st.get)
check("a failed text read leaves the rows as derived (None), like a failed copies read",
      SY.merge_copy_categories(st, "https://db.example", "k", [dict(kept_row, categories=None)],
                               {"fp-kept": {"id": "k-uuid"}}, NOW) is None)
st = SyncStub([])
check("no stored row in the write: no read at all",
      SY.merge_copy_categories(st, "https://db.example", "k", [dict(new_row)], {}, NOW) == 0 and st.calls == [])
check("a failed read leaves the rows as derived (None: the sync warns, the nightly pass restores the union)",
      SY.merge_copy_categories(SyncStub([], 500, {}), "https://db.example", "k", [dict(kept_row, categories=None)],
                               {"fp-kept": {"id": "k-uuid"}}, NOW) is None)
check("the state read asks for the row's id in the same request", "id" in SY.ID_FIELD)


def small_sync_scope():
    ids = [f"12345678-1234-1234-1234-{i:012x}" for i in range(101)]
    target = ids[0]
    common = dict(duplicate_of=target, external_source="mapsee", hidden_at=NOW.isoformat(),
                  ends_at=NOW.isoformat(), category="music", categories=None)
    # A full page tied on the same kept row. Only the next page adds a category.
    copies = [dict(common, id=f"c{i:04d}") for i in range(1000)]
    copies += [dict(common, **TEXT_X1[0], category="theater"),
               dict(common, **misled[0], category="fitness")]
    copies += [dict(c, id="z" + c["id"], duplicate_of=ids[1]) for c in copies[:1000]]
    fake = FakeRest(copies)
    row = dict(kept_row, categories=None)
    detail = {"fp-kept": {"id": target}}
    n = SY.merge_copy_categories(fake, "https://db.example", "k", [row], detail, NOW)
    check("small sync reads only its own copies on both pages, then checks links before merging",
          n == 1 and row["categories"] == ["theater"] and len(fake.calls) == 3
          and all(f"duplicate_of=in.({target})" in url for _, url, _ in fake.calls[:2])
          and "id.gt.c0999" in fake.calls[1][1] and "id=in.(x1,x2)" in fake.calls[2][1])
    failed = FakeRest(copies, hook=lambda m, u, i: Resp(503, {}) if i == 2 else None)
    row = dict(kept_row, categories=None)
    check("a failed second page never applies a partial union",
          SY.merge_copy_categories(failed, "https://db.example", "k", [row], detail, NOW) is None
          and row["categories"] is None and len(failed.calls) == 2)

    def query(keys, snapshot=None):
        db = FakeRest([])
        rows = [{"external_id": k} for k in keys]
        SY.merge_copy_categories(db, "https://db.example", "k", rows,
                                 {k: {"id": k} for k in keys}, NOW, snapshot=snapshot)
        return db.calls[0][1]

    hundred = query(ids[:100] + [target])
    check("up to 100 distinct stored UUIDs fit one bounded filter",
          "duplicate_of=in.(" + ",".join(ids[:100]) + ")" in hundred and len(hundred) < 6000)
    check("large syncs, unexpected IDs and shared refresh snapshots still scan all copies",
          all("duplicate_of=not.is.null" in url and "duplicate_of=in." not in url
              for url in (query(ids), query([target, "invalid"]), query([target], snapshot={}))))


small_sync_scope()


class Stored:
    def __init__(self, row):
        self.row = row

    def get(self, url, headers=None, timeout=None):
        sel = unquote(url.split("select=", 1)[1].split("&", 1)[0]).split(",")
        return Resp(200, [{k: v for k, v in self.row.items() if k in sel}])


stored = dict(kept_row, external_source="mapsee", categories=["theater"])
check("skip-unchanged then sees the merged row as unchanged: a kept row is not rewritten every day",
      SY.unchanged_ids(Stored(stored), "https://db.example", "k", [dict(kept_row)]) == {"fp-kept"})
check("... while a row written WITHOUT the union would differ (the daily flip this prevents)",
      SY.unchanged_ids(Stored(stored), "https://db.example", "k", [dict(kept_row, categories=None)]) == set())

print("\nmapsee_reclassify.py keeps the union, and can take a misfiled one off")
import mapsee_reclassify as RC  # noqa: E402

bvk = {"id": "k1", "title": "Buena Vista Social Club", "description": "Live at the Gerald Schoenfeld Theatre.",
       "category": "music", "categories": ["theater"], "claimed_by": None}
bvc = {"id": "c1", "title": "Buena Vista Social Club - The Musical - New York", "place_name": "Gerald Schoenfeld",
       "starts_at": "2026-10-16T23:00:00+00:00", "claimed_by": None, "category": "theater", "categories": None,
       "description": "Tickets / info: https://seatgeek.com/buena-vista-social-club-the-musical-tickets/broadway/"
                      "2026-10-16-7-pm/17465311"}
p_, e_ = RC.recompute_kept(bvk, [bvc], lambda c: (c["category"], c["categories"]))
check("recompute_kept: a kept row's own recomputed categories plus its copy's ('music' keeps 'theater'), "
      "so the sweep proposes no change",
      p_ == "music" and "theater" in (e_ or []) and RC.transition("music", ["theater"], p_, e_) is None)
dk = {"id": "k2", "title": "Eliott Doyle en spectacle", "description": "Un spectacle d'humour.", "category": "theater",
      "categories": ["fitness"], "claimed_by": None}
dc = {"id": "c2", "title": "Eliott Doyle en spectacle", "place_name": "Le Comedy Club",
      "starts_at": "2026-10-16T18:00:00+00:00", "claimed_by": None, "category": "theater", "categories": ["fitness"],
      "description": "Tickets / info: https://www.pgparks.com/event_list/get-fit-mobile-fitness-on-the-fly/2026-09-24"}
p_, e_ = RC.recompute_kept(dk, [dc], lambda c: (c["category"], c["categories"]))
check("... and a 'fitness' an earlier union carried from a copy linking another event's page comes off: "
      "'theater -fitness'", RC.transition("theater", ["fitness"], p_, e_) == "theater -fitness")


def reclass_run(argv, copies, rows, copy_rows, fail_copies=False):
    """main() over a fake PostgREST: rows in the first window only."""
    calls = []

    def sb(path, method="GET", body=None, prefer=""):
        calls.append((method, path, body))
        if method == "PATCH":
            return None
        if "id=in.(" in path:
            ids = path.split("id=in.(", 1)[1].split(")", 1)[0].split(",")
            return [copy_rows[i] for i in ids if i in copy_rows]
        if "offset=0" in path and not any(m == "GET" and "offset=0" in pth for m, pth, _ in calls[:-1]):
            return rows
        return []
    old = (RC.sb, RC.read_hidden_copies, RC.SUPABASE_URL, RC.SERVICE_KEY, os.sys.argv)
    RC.sb = sb
    RC.read_hidden_copies = lambda *a, **k: (None if fail_copies else copies)
    RC.SUPABASE_URL, RC.SERVICE_KEY = "https://db.example", "k"
    os.sys.argv = ["mapsee_reclassify.py"] + argv
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = RC.main()
    finally:
        RC.sb, RC.read_hidden_copies, RC.SUPABASE_URL, RC.SERVICE_KEY, os.sys.argv = old
    return code, out.getvalue(), [c for c in calls if c[0] == "PATCH"]


copies_ = {"k1": [{"id": "c1", "category": "theater", "categories": None}],
           "k2": [{"id": "c2", "category": "theater", "categories": ["fitness"]}]}
code, out, w = reclass_run(["--apply", "--allow", "theater-fitness", "--days", "1"], copies_, [bvk, dk],
                           {"c1": bvc, "c2": dc})
check("--apply writes the kept row without the misfiled category (and the copy, re-derived from its own text), "
      "and never strips the union Buena Vista keeps",
      code == 0 and [x[1] for x in w] == ["events?id=eq.c2&external_source=eq.mapsee", "events?id=eq.k2"]
      and w[1][2] == {"category": "theater", "categories": None} and not any("k1" in x[1] for x in w))
code, out, w = reclass_run(["--apply", "--allow", "music-theater", "--days", "1"], {}, [bvk], {})
check("without its copies the same row WOULD lose 'theater' (what the sweep did before it read them)",
      len(w) == 1 and w[0][2]["categories"] in (None, []))
code, out, w = reclass_run(["--apply", "--allow", "music-theater", "--days", "1"], None, [bvk], {}, fail_copies=True)
check("a failed read of the hidden copies refuses --apply (exit 2, nothing written)", code == 2 and w == [])
code, out, w = reclass_run(["--days", "1"], copies_, [bvk, dk], {"c1": bvc, "c2": dc})
check("the dry run sweeps the hidden copies too and says how many",
      code == 0 and w == [] and "and 2 hidden copies behind them" in out and "theater -fitness" in out)


print("\npaging, timeouts and the budget")
D.PAGE = 3
tie = [ev(f"cccccccc-0000-4000-8000-{i:012d}", f"Drop-in {i}", "2026-10-13T17:00:00+00:00" if i < 5 else
          "2026-10-13T19:00:00+00:00", "2026-10-13T23:00:00+00:00", 41.0 + i * 0.01, -87.0,
          "2026-09-01T07:00:00+00:00") for i in range(8)]
pager = FakeRest(tie + slu_rows())
code, out, rep = run(pager, "--days", "1", "--lookback", "0")
w0 = next(x for x in rep["windows"] if x["day"] == "2026-10-13")
upcoming = [u for m, u, _ in pager.calls if "and=(starts_at.gte.2026-10-13T12%3A00" in u or "or(starts_at.gt." in u]
check("ten rows on five tied starts list once each; from now on, 4 pages of 3",
      w0["rows"] == 10 and len(upcoming) == 4)
check("the second page asks starts_at.gte.<cursor> beside or(starts_at.gt, id.gt)",
      re.search(r"and=\(starts_at\.gte\.2026-10-13T17%3A00%3A00\.000000Z,or\(starts_at\.gt\.2026-10-13T17%3A00%3A00"
                r"\.000000Z,id\.gt\.cccccccc-0000-4000-8000-000000000002\),starts_at\.lt\.", upcoming[1]) is not None)
D.PAGE = 1000
started = [ev("ffffffff-0000-4000-8000-000000000001", "Still on", "2026-10-12T20:00:00+00:00", "2026-10-14T02:00:00+00:00",
              45.0, -73.0, "2026-09-01T07:00:00+00:00"),
           ev("ffffffff-0000-4000-8000-000000000002", "Over", "2026-10-12T05:00:00+00:00", "2026-10-12T06:00:00+00:00",
              45.1, -73.0, "2026-09-01T07:00:00+00:00")]


def span_hours(u):
    m = re.search(r"and=\(starts_at\.gte\.([^,]+),starts_at\.lt\.([^)]+)\)", unquote(u))
    if not m:
        return None
    a, b = (datetime.fromisoformat(x.replace("Z", "+00:00")) for x in m.groups())
    return (b - a).total_seconds() / 3600


def slow_slices(m, u, n):
    h = span_hours(u)
    if m == "GET" and h is not None and "2026-10-12" in unquote(u) and h > 1:
        return Resp(500, {"code": "57014", "message": "canceling statement due to statement timeout"})


del slept[:]
halving = FakeRest(started + slu_rows(), hook=slow_slices)
code, out, rep = run(halving, "--days", "1", "--lookback", "1")
w1 = next(x for x in rep["windows"] if x["day"] == "2026-10-12")
spans = [span_hours(u) for _, u, _ in halving.calls if span_hours(u) is not None and "2026-10-12" in unquote(u)]
check("a started day lists only its rows still running (one of two)", w1["rows"] == 1 and code == 0)
check("a statement timeout halves the started slice (6, 3, 1.5 h) instead of re-asking it",
      spans[:4] == [6.0, 3.0, 1.5, 0.75] and halving.calls and slept == [] and rep["owed_windows"] == [])


def always_slow(m, u, n):
    if m == "GET" and span_hours(u) is not None and "starts_at.gte.2026-10-12" in unquote(u):
        return Resp(500, {"code": "57014", "message": "canceling statement due to statement timeout"})


floor = FakeRest(started + slu_rows(), hook=always_slow)
code, out, rep = run(floor, "--apply", "--days", "1", "--lookback", "1")
check("a started day that times out even at 15-minute slices is owed as one part, and exits 1",
      rep["owed_windows"] == ["2026-10-12 00:00-24:00Z (timeout)"] and code == 1)
check("... and the next window still lists and hides", floor.events[SLU_OLD]["duplicate_of"] == SLU_NEW)


def span(u):
    m = re.search(r"starts_at\.gte\.([^,]+)(?:,or\([^)]*\))?,starts_at\.lt\.([^)]+)\)", unquote(u))
    return tuple(datetime.fromisoformat(x.replace("Z", "+00:00")) for x in m.groups()) if m else None


def today_started_slow(m, u, n):
    got = span(u)
    if (m == "GET" and got and got[0] >= datetime(2026, 10, 13, tzinfo=timezone.utc)
            and got[1] <= datetime(2026, 10, 13, 12, tzinfo=timezone.utc)):
        return Resp(500, {"code": "57014", "message": "canceling statement due to statement timeout"})


part = FakeRest(started + slu_rows(), hook=today_started_slow)
code, out, rep = run(part, "--apply", "--days", "1", "--lookback", "0")
w0 = next(x for x in rep["windows"] if x["day"] == "2026-10-13")
check("today's started part times out: it is owed, and today's rows from now on are still used",
      rep["owed_windows"] == ["2026-10-13 00:00-12:00Z (timeout)"] and w0["status"] == "partial"
      and part.events[SLU_OLD]["duplicate_of"] == SLU_NEW and code == 1)
del slept[:]


def timeouts(m, u, n):
    if m == "GET" and "and=(starts_at.gte.2026-10-14" in u:
        return Resp(500, {"code": "57014", "message": "canceling statement due to statement timeout"})


slow = FakeRest(slu_rows(), hook=timeouts)
code, out, rep = run(slow, "--apply", "--days", "2", "--lookback", "1")
check("57014 three times on a day ahead: re-asked after 2 s and 4 s, then that day is owed",
      rep["owed_windows"] == ["2026-10-14 00:00-24:00Z (timeout)"] and slept[:2] == [2.0, 4.0]
      and sum("and=(starts_at.gte.2026-10-14" in u for _, u, _ in slow.calls) == 3)
check("... the other windows still run and hide, and the run exits 1",
      slow.events[SLU_OLD]["duplicate_of"] == SLU_NEW and code == 1)
D._clock = lambda: float(next(ticks))
code, out, rep = run(FakeRest(slu_rows()), "--days", "21", "--lookback", "60", "--max-seconds", "5")
check("an exhausted budget lists the remaining windows as BACKLOG and exits 1",
      code == 1 and "BACKLOG" in out and len(rep["backlog"]) > 70 and rep["windows"][0]["day"] == "2026-10-12")
D._clock = lambda: 0.0

print("\nthe carry (a one-day row starts the UTC day before its timed twin)")
syd = "library.example.au/events/storytime-77"
sydney = [ev("dddddddd-0000-4000-8000-000000000001", "Storytime", "2026-10-13T13:00:00+00:00",
             "2026-10-14T12:59:59+00:00", -33.8731, 151.2065, "2026-10-12T07:00:00+00:00", syd),
          ev("dddddddd-0000-4000-8000-000000000002", "Storytime", "2026-10-14T00:00:00+00:00",
             "2026-10-14T01:00:00+00:00", -33.8731, 151.2066, "2026-10-01T07:00:00+00:00", syd)]
fake = FakeRest(sydney)
code, out, rep = run(fake, "--days", "3", "--lookback", "0")
got = [(h["id"][-1], h["survivor"][-1], h["arm"], h["day"]) for h in rep["hidden"]]
check("a Sydney one-day row in window d matches its timed twin in window d+1",
      got == [("1", "2", "all-day-copy", "2026-10-14")])

print("\none add-on listed twice (2026-11-28, Seattle's next 24 h)")
AMP = "WAMU Theater Amplified Access: Steve Lacy (Not an Event Ticket)"
amp_link = "ticketmaster.com/wamu-theater-amplified-access-steve-lacy-seattle-washington-11-28-2026/event/0F006505CBF9342A"
amp1 = mkrow("5ef8fb31", AMP, "2026-11-29T04:00:00+00:00", "2026-11-29T07:00:00+00:00", 47.59605, -122.33319,
           "2026-09-30T12:56:00+00:00", amp_link)
amp2 = mkrow("557ee105", AMP, "2026-11-29T04:00:00+00:00", "2026-11-29T07:00:00+00:00", 47.59605, -122.33319,
           "2026-09-29T13:03:00+00:00", amp_link)
show = mkrow("41b48ca4", "Steve Lacy: Oh yeah? Tour", "2026-11-29T04:00:00+00:00", "2026-11-29T07:00:00+00:00",
           47.59605, -122.33319, "2026-09-29T13:03:13+00:00",
           "ticketmaster.com/steve-lacy-oh-yeah-tour-seattle-washington-11-28-2026/event/0F006505934273DF")
check("two rows of one add-on, one page, made a day apart, are one row twice",
      D.match(amp1, amp2, NO_LINKS) == "same-page" and D.match(amp2, amp1, NO_LINKS) == "same-page")
check("...and neither matches the show it is sold beside",
      D.why_not(amp1, show, NO_LINKS) == "ticket add-on" and D.why_not(show, amp2, NO_LINKS) == "ticket add-on")
other_amp = dict(amp2, id="0a0a0a0a", title="WAMU Theater Amplified Access: Tape B (Not an Event Ticket)")
check("two DIFFERENT add-ons at one slot stay two", D.why_not(amp1, other_amp, NO_LINKS) == "ticket add-on")
edges, p = decide([amp1, amp2, show])
check("the plan hides one add-on row behind the other and leaves the show alone",
      len(p) == 1 and p[0]["survivor"] == "5ef8fb31" and p[0]["hide"] == [("557ee105", "same-page")])

print("\nthe kept row names its other sellers (seller_links_pass)")
TM_ID, SG_ID, TW_ID, TM_OLD = ("aaaaaaaa-0000-4000-8000-00000000000%d" % n for n in (1, 2, 3, 4))
TM_URL = "https://www.ticketmaster.com/men-without-hats-atlanta-georgia-10-13-2026/event/0E00AbCd12345678"
SG_URL = "https://seatgeek.com/men-without-hats-tickets/atlanta-georgia-buckhead-theatre-2026-10-13-8-pm/concert/17654321"
TW_URL = "https://www.ticketweb.com/event/men-without-hats-buckhead-theatre-tickets/13988765"


def seller_rows():
    def one(i, made, url, title="Men Without Hats"):
        e = ev(i, title, "2026-10-14T00:00:00+00:00", "2026-10-14T03:00:00+00:00", 33.8390, -84.3800, made)
        e.update(description=f"A show.\n\nTickets / info: {url}\n\n\U0001F50E More on this show: https://www.google.com/search?q=x",
                 updated_at=made, category="music")
        return e
    return [one(TM_ID, "2026-09-20T07:00:00+00:00", TM_URL), one(SG_ID, "2026-09-10T07:00:00+00:00", SG_URL),
            one(TW_ID, "2026-09-11T07:00:00+00:00", TW_URL),
            one(TM_OLD, "2026-09-01T07:00:00+00:00", TM_URL, "Men Without Hats - 2026 Tour")]


ALSO = f"\U0001F3AB Also on — SeatGeek: {SG_URL}  ·  TicketWeb: {TW_URL}"
check("the line names each other publisher once, listed sellers first, and never the kept row's own",
      S.also_on_line(TM_URL, [TW_URL, SG_URL, TM_URL.replace("0E00AbCd12345678", "0E00FFFF")]) == ALSO
      and S.also_on_line(TM_URL, [TM_URL]) is None and S.also_on_line(None, []) is None)
check("ticketmaster.co.uk beside ticketmaster.com is one seller; a venue's own box office is named by its host",
      S.also_on_line(TM_URL, ["https://www.ticketmaster.co.uk/x/event/1"]) is None
      and S.also_on_line(TM_URL, ["https://order.pnb.org/events?k=nutcracker"])
      == "\U0001F3AB Also on — order.pnb.org: https://order.pnb.org/events?k=nutcracker")
check("at most three, and the same bytes whatever order the copies were read in",
      S.also_on_line(TM_URL, ["https://a.example/1", "https://b.example/1", SG_URL, TW_URL]).count(": https://") == 3
      and S.also_on_line(TM_URL, [SG_URL, TW_URL]) == S.also_on_line(TM_URL, [TW_URL, SG_URL]))
d0 = seller_rows()[0]["description"]
check("the line is the description's last paragraph, set once, replaced in place and removable",
      S.with_also_on(d0, ALSO) == d0 + "\n\n" + ALSO and S.with_also_on(S.with_also_on(d0, ALSO), ALSO) == d0 + "\n\n" + ALSO
      and S.with_also_on(d0 + "\n\n" + ALSO, None) == d0 and S.read_also_on(d0 + "\n\n" + ALSO) == ALSO
      and S.read_also_on(d0) is None)
check("the link is read as written: a Ticketmaster id keeps its case", S.link_url(d0) == TM_URL)

newer_sg = seller_rows()
newer_sg[1].update(created_at="2026-10-01T07:00:00+00:00")          # SeatGeek's row is the newest import
fake = FakeRest(newer_sg[:2])
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
check("the box office's row is kept over a resale marketplace's newer one, and names it",
      code == 0 and fake.events[SG_ID]["duplicate_of"] == TM_ID and fake.events[TM_ID]["hidden_at"] is None
      and fake.events[TM_ID]["description"].endswith(f"\U0001F3AB Also on — SeatGeek: {SG_URL}"))
rsvped = seller_rows()[:2]
fake = FakeRest(rsvped, rsvps=[SG_ID])
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
check("...but a row people are on still outranks it: the SeatGeek row with an RSVP is kept, and names Ticketmaster",
      fake.events[TM_ID]["duplicate_of"] == SG_ID and fake.events[SG_ID]["hidden_at"] is None
      and fake.events[SG_ID]["description"].endswith(f"\U0001F3AB Also on — Ticketmaster: {TM_URL}"))

fake = FakeRest(seller_rows())
code, out, rep = run(fake, "--days", "2", "--lookback", "1")
check("a report writes nothing and counts the kept rows whose copies are on another seller",
      code == 0 and patches(fake) == [] and rep["totals"]["kept_rows_other_sellers"] == 1
      and "on another seller" in out)
fake = FakeRest(seller_rows())
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
desc = fake.events[TM_ID]["description"]
check("--apply hides the three copies and the kept Ticketmaster row ends with one line naming SeatGeek and TicketWeb",
      code == 0 and all(fake.events[i]["hidden_at"] and fake.events[i]["duplicate_of"] == TM_ID
                        for i in (SG_ID, TW_ID, TM_OLD))
      and desc == d0 + "\n\n" + ALSO and rep["seller_lines"]["written"] == 1 and rep["seller_lines"]["with_line"] == 1)
line_patch = [(u, b) for m, u, b in fake.calls if m == "PATCH" and b and "description" in b]
check("that PATCH names the row, unclaimed, visible and unmoved since it was read, and writes the description only",
      len(line_patch) == 1 and f"id=eq.{TM_ID}" in line_patch[0][0] and "claimed_at=is.null" in line_patch[0][0]
      and "hidden_at=is.null" in line_patch[0][0] and "updated_at=eq.2026-09-20T07%3A00%3A00%2B00%3A00" in line_patch[0][0]
      and "external_source=eq.mapsee" in line_patch[0][0] and set(line_patch[0][1]) == {"description"})
before = len(patches(fake))
code, out, rep = run(fake, "--apply", "--days", "2", "--lookback", "1")
check("the next run writes nothing: the line already says what the copies say",
      code == 0 and len(patches(fake)) == before and rep["seller_lines"]["to_write"] == 0)
# The sync rewrote the kept row from to_row and lost the line (its read failed):
fake.events[TM_ID]["description"] = d0
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
check("a kept row the sync rewrote without its line gets it back, even with no window listed ('bounded')",
      code == 0 and fake.events[TM_ID]["description"] == d0 + "\n\n" + ALSO)
# A copy that was un-hidden is no longer another seller of the kept row.
fake.events[TW_ID].update(hidden_at=None, duplicate_of=None)
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
check("a copy no longer hidden leaves the line",
      fake.events[TM_ID]["description"] == d0 + f"\n\n\U0001F3AB Also on — SeatGeek: {SG_URL}")
rows = seller_rows()
rows[0].update(claimed_at="2026-10-01T00:00:00+00:00")
rows[1].update(hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=TM_ID)
fake = FakeRest(rows)
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
check("a claimed kept row is never written: its text is its organiser's",
      fake.events[TM_ID]["description"] == d0 and not [1 for m, u, b in fake.calls if m == "PATCH" and "description" in (b or {})])
rows = seller_rows()
rows[1].update(hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=TM_ID,
               description="Tickets / info: https://www.pgparks.com/event_list/get-fit-mobile-fitness-on-the-fly/2026-09-24")
fake = FakeRest(rows)
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
check("a copy whose link is another event's page is not a seller of this one",
      fake.events[TM_ID]["description"] == d0 and rep["seller_lines"]["with_line"] == 0)
rows = seller_rows()
rows[1].update(hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=TM_ID)


def moved(method, url, n):
    if method == "PATCH" and "description" not in url and f"id=eq.{TM_ID}" in url:
        fake.events[TM_ID]["updated_at"] = "2026-10-13T11:59:00+00:00"     # the sync wrote it meanwhile


fake = FakeRest(rows, hook=moved)
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
check("a kept row that moved between the read and the write is left for the next run, and is not owed",
      code == 0 and fake.events[TM_ID]["description"] == d0 and rep["seller_lines"]["changed"] == 1
      and rep["seller_lines"]["owed"] == 0)


def refuse(method, url, n):
    if method == "GET" and "select=id,description,title,place_name,starts_at" in url:
        return Resp(500, {"message": "boom"})


fake = FakeRest(rows, hook=refuse)
code, out, rep = run(fake, "--apply", "--days", "0", "--lookback", "0")
check("a failed read of the copies' links is owed: exit 1, nothing written",
      code == 1 and rep["seller_lines"] is None and "seller lines could not be checked" in out
      and fake.events[TM_ID]["description"] == d0)
rows = seller_rows()
rows[0].update(description=d0 + "\n\n" + ALSO)
rows[1].update(hidden_at="2026-10-13T12:00:00+00:00", duplicate_of=TM_ID)
fake = FakeRest(rows)
code, out, _ = run(fake, "--unhide", "--stamp", "2026-10-13T12:00:00+00:00", "--apply")
check("--unhide puts the copy back and takes its name off the row it was hidden behind",
      code == 0 and fake.events[SG_ID]["hidden_at"] is None and fake.events[TM_ID]["description"] == d0)

print("\nunhide")
STAMP = "2026-10-13T12:00:00+00:00"
hid = slu_rows()
hid[0].update(hidden_at=STAMP, duplicate_of=SLU_NEW)
hid.append(ev("eeeeeeee-0000-4000-8000-000000000001", "Other run", "2026-10-15T18:00:00+00:00",
              "2026-10-15T19:00:00+00:00", 47.6, -122.3, "2026-09-01T07:00:00+00:00",
              hidden_at="2026-10-12T12:00:00+00:00", duplicate_of=SLU_NEW))
hid.append(ev("eeeeeeee-0000-4000-8000-000000000002", "Taken down", "2026-10-15T18:00:00+00:00",
              "2026-10-15T19:00:00+00:00", 47.6, -122.3, "2026-09-01T07:00:00+00:00", hidden_at=STAMP))
fake = FakeRest(hid)
code, out, _ = run(fake, "--unhide", "--stamp", STAMP)
first = next((u for m, u, _ in fake.calls if "duplicate_of=not.is.null" in u), "")
check("unhide reports unless --apply", patches(fake) == [] and code == 0 and "Copies this job hid that match: 1" in out)
check("its filter has duplicate_of=not.is.null and the quoted stamp ('+' is %2B)",
      "hidden_at=eq.2026-10-13T12%3A00%3A00%2B00%3A00" in first and "external_source=eq.mapsee" in first)
code, out, _ = run(fake, "--unhide", "--stamp", STAMP, "--apply")
check("--apply clears hidden_at and duplicate_of on that run's copies only",
      fake.events[SLU_OLD]["hidden_at"] is None and fake.events[SLU_OLD]["duplicate_of"] is None
      and fake.events["eeeeeeee-0000-4000-8000-000000000001"]["hidden_at"] == "2026-10-12T12:00:00+00:00"
      and fake.events["eeeeeeee-0000-4000-8000-000000000002"]["hidden_at"] == STAMP
      and all(set(b) == {"hidden_at", "duplicate_of"} for _, _, b in patches(fake)))
help_out = io.StringIO()
try:
    with contextlib.redirect_stdout(help_out):
        D.main(["--help"])
    check("--help prints and exits 0 (argparse %-formats help text)", False)
except SystemExit as exc:
    check("--help prints and exits 0 (argparse %-formats help text)", exc.code == 0 and "--max-share" in help_out.getvalue())
try:
    with contextlib.redirect_stdout(io.StringIO()):
        D.main(["--unhide"], http=FakeRest([]))
    check("--unhide without --stamp or --id refuses", False)
except SystemExit as exc:
    check("--unhide without --stamp or --id refuses", "never un-hides everything" in str(exc))

print(f"\n{ok} passed, {fail} failed")
if __name__ == "__main__":                 # test_retire_ticket_addons imports this file for FakeRest
    raise SystemExit(1 if fail else 0)
