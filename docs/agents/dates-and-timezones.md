# Dates, offsets and timezones

> Part of mapsee-aggregator's agent notes — see `AGENTS.md` for the map. Read this file when the bug is about: an offset that belongs to the server, a bare date, a sentinel date, `starts_at`'s first ten characters, two dates on one listing, a year on the wrong side.
> Every note below was measured before it was written; keep the numbers when you edit.

- **Capitol Heights publishes hours under Time Details (December 23, 2026).**
  The [January 9 coat giveaway](https://www.capitolheightsmd.gov/calendar.aspx?EID=5162)
  said all day in ICS. The page and registration form both said 2 to 4 pm
  Eastern. The reviewed `date_only_details` rule changed 1 of 37 retained
  events in a 758-entry feed without fetching an extra page at ingest.
  Nearby returned one listing at 19:00–21:00 UTC. Replay wrote 0 rows.
  A timed revision wins and STATUS:CANCELLED keeps the same fingerprint.

- **OPENAGENDA'S OVERSEAS ROWS CARRY UTC INSTANTS, SO A CARIBBEAN OR INDIAN
  OCEAN TIME NEEDS NO ZONE OF ITS OWN (2026-11-15).** The ODS mirror's
  firstdate_begin reads `2026-11-16T12:00:00+00:00`.
  mapsee_ingest_ods.to_event writes any value with a `+` or a `Z` as start_utc
  and leaves start_local empty, and the sync's `_to_utc_if_naive` passes an
  offset through untouched, so the stored instant is the publisher's; the
  coordinates choose only the zone it is shown in. Measured on the 50 future
  GF, GP, MQ and RE rows of 2026-11-15: 50 of 50 instants, read in
  America/Cayenne, America/Guadeloupe, America/Martinique or Indian/Reunion,
  give the clock of the row's own `timings` offset and of its `daterange_fr`
  text ("Lundi 16 novembre, 09h00" for 12:00Z in Cayenne; "Samedi 21 novembre,
  20h00" for 2026-11-22T00:00Z in Martinique, a day later in UTC). With
  timezonefinder installed, `_tz_for` names the right one of those 4 zones for
  50 of 50 coordinates; without it, the fallback says America/New_York for all
  of them, which would matter only to a naive time, and these have none. The
  dry run is the overseas-codes note in `adapters-and-sources.md`.

- **THE EVENTS CALENDAR CAN EXPORT A LATIN AMERICAN WALL CLOCK UNDER A US ZONE
  (2026-11-15).** cultural.edu.pe (Centro Cultural Peruano Norteamericano,
  Arequipa) stamps every VEVENT `TZID=America/New_York` over Arequipa's local
  digits: 12 VEVENTs, 10 future. `wall_clock_tzids: ["America/New_York"]` (the
  option in the note on wall clocks below) kept 9 rows at the right local
  times in the Latin America batch's dry run (2 dropped by skip_title).
  Arequipa is UTC-5 all year and New York UTC-4 in summer, so read as New York
  a summer row would show an hour early; in November the two agree, which is
  why a look at one month's rows cannot clear such a feed.

- **PORTO MARKET RECURRENCE AND BARCELONA RACE STARTS (2026-11-06).**
  Porto's Feira de Antiguidades e Velharias had 6 upcoming listings. Five fell
  outside the municipal schedule. Both OSM objects (node 13409166068 and way
  1034841469) say `Sa[3] 08:00-18:00`. The next 3 third Saturdays are Nov 21,
  Dec 19 and Jan 16. Preserve the weekday position in `parse_opening_hours`
  and on the listing. [Municipal calendar](https://www.agenda-porto.pt/evento/feira-de-antiguidades-e-velharias-nov26/).
  A Guia BCN agenda search for `Cursa` returned 11 registers. Four had a
  verified race start street and a single published timetable start, including
  Bombers at 08:50 on Nov 8. The agenda date field alone gave 03:00. Check
  the edition's start address and timetable on every import. Keep the register
  and local date as the identity when an organizer changes the clock.
  [Guia BCN race listing](https://guia.barcelona.cat/detall/27a-vueling-cursa-de-bombers-de-barcelona-2026_99400030494.html).

- **AN ALL-DAY CENSUS IS A SHAPE READ, AND A CLOCK FIX MUST REACH THE CACHE.**
  2026-11-04. The live observed-set walk read **822,616** current/future dated
  imported `events_map` rows and **200,016** listed standing rows: **46,300**
  dated windows matched Mapsee's all-day predicate. Another **91,716** whole-day
  standing anchors were already place/timetable records, not new occasions.
  There is no `all_day` column. Read dated rows by id from the current map and
  standing rows through the indexed standing predicate; sorting every equal
  `eff_end` with an id tie-break hit the statement timeout. Preserve checkpoints.
  The source-specific `description_hours` readers recovered **44** Center and
  **5** Dortmund session ranges, keeping the original ids, dates and prose.
  They require the publisher's labelled range and matching weekday, reject
  ambiguous/dated/virtual prose, and leave already-timed source values alone.
  Updating `to_event` alone was insufficient: `EventStore.upsert` fills missing
  fields, so these readers also refresh their sole-owned cached clocks.
  Center Library and Cyber Center now have stable URL-keyed standing identities;
  **2** old daily rows were hidden only after their replacements reached
  `events_map`. Inline calendar JSON-LD must use the Event's canonical URL too;
  looking only at the listing page URL writes another dated copy. A cancelled
  calendar date cannot tombstone an entire permanent place.
  A separate reviewed backfill consolidated **975** source-proven business,
  service and admission copies into **5** parent venues. Exact per-source
  exclusions prevent the copies returning; actual games and dated title
  variations remain. Aquarium hours are verified **09:00–17:00 daily**; the
  other **4** parents explicitly state that opening times are unverified and
  use the existing unknown-hours standing convention, never a 24/7 claim.
  These five parent rows are curated backfill records, not a new hours crawler.
  All writes preserved claimed/private/hidden rows, used optimistic updated-at
  guards and retained pre-write backups; old rows use `hidden_at` alone.
  Another **765** exact publisher-UID/title/date matches were nonoccasions:
  **597** Anacortes historical anniversary facts and **168** Sidney billing,
  tax and household-test reminders. Only History calendar **cat40** was
  retired (permanent `_not_included` prevents a stale verified merge); the
  other **4** Anacortes calendars remain. Sidney Main filters **11** exact
  reminder titles while Parks and TNR remain. Public `venues_near` reads
  confirmed all **7** replacement venues; hidden source rows left `events_map`.
  Mapsee v626's duration experiment changed **81** labels while keeping all
  **45,088** genuine local day boundaries and **158** Ypsilanti records, but
  near-midnight source placeholders were still not real opening clocks.
  **v627 reverted that heuristic change**; the **49** source-verified repairs
  above remain. The full corpus contains
  **18,088** parkrun occurrences on **20** hosts; every host's robots read
  returned 403 and the permitted public event list has no clock fields.
  Those start times remain unverified; a real run is not a permanent venue.
  Audit manifests and backups are local ignored `tmp/` artifacts.

- **When a listing carries two dates, the one the template shows a human is the
  wrong one.** A MyListing card ships its occurrence on the wrapper and the
  LISTING'S NEXT DATE on the inner span the visitor actually reads — stamped
  identically into every card that listing produces, because it is the badge on
  the tile. 55 of 80 live cards on bainbridgeisland.com disagreed between the
  two. Take the span and a fifty-night music residency becomes the same Friday,
  fifty times, each row well-formed and individually plausible. This is the same
  shape as SLU's `date_time`-on-the-series-start and Squarespace's default pin,
  and the tell is the same: when a source offers two spellings of one fact, find
  a record where they DIFFER before choosing, rather than after.
  `mapsee_ingest_mylisting.py`, pinned in `test_ingest_mylisting.py`.

- **A recurring event with no end date projects pins forever, and nothing
  downstream will ever remove them.** `mapsee_cleanup.py` deletes the PAST; a
  2050 Fourth of July is not past and never will be within anyone's planning
  horizon. Live on bainbridgeisland.com: 423 occurrences in 2026, 184 in 2027,
  then a one-or-two-a-year tail — Hometown Halloween, the Polar Bear Plunge —
  running to 2050. So the horizon belongs at INGEST, where the count that was
  dropped can still be printed. Any adapter reading an expanded recurrence
  needs one; `horizon_days` (400) is the MyListing config's.

- **A date-dependent assertion is not flaky, it is wrong one day in seven.**
  `test_osm_food.py` checked that a Saturday-only venue resolves LATER than a
  seven-day-a-week venue — a proxy for "not today" that is false on Saturdays,
  when both resolve to today and `>` fails on equal dates. It went red every
  Saturday and green again on Sunday, which reads as flakiness and gets
  re-run rather than fixed. Assert the property (the row lands on a Saturday),
  never a comparison that happens to hold on the day you wrote it.

- **A timestamp's offset can belong to the SERVER, not the event.** BikeReg
  stamps every `startDate` `00:00:00` with `-04:00` or `-05:00` — including a
  Kailua-Kona race whose own `eventTimeZone` says "Hawaiian". Read as an instant
  that race lands at 18:00 the day BEFORE. Only the date is true. The tell was
  the same as MyListing's two dates and SLU's series start: find the record
  where the two spellings DISAGREE before choosing.

- **A single-venue calendar's `startDate` may carry no offset at all, and that is
  the venue block's real job.** WP Event Manager emits `2026-08-19 19:30:00` —
  naive local, space-separated, no zone, on every event. It becomes an instant
  only because `venue` supplies coordinates the sync turns into a timezone; read
  as UTC, a 7:30pm show is served at 12:30pm. So on a site like this the venue
  block is not a fallback for a missing pin, it is what makes the TIME true, and
  the two halves live in different files with no single place either can be seen
  to be wrong. The round trip is asserted end to end.

- **Counting records is not checking dates.** wisconsinbikefed.org's iCal export
  parses beautifully — 50 VEVENTs, 46 with LOCATION, 41 with a GEO line, real
  riding in the titles — and every event in it is in the PAST: 2025-11-02 to
  2026-04-18, read on 2026-08-16. It was configured on the strength of those
  counts, ingested 0 of 50, and came straight back out. A feed's shape says
  nothing about its horizon. `empty` is not `fail`, so it is recorded in
  `_not_included` as a stale export to re-probe in a season, not as a dead feed.

- **A source can hand you a SENTINEL date, and `mapsee_cleanup.py` can never
  remove it.** British Cycling's Let's Ride returns 172 rides dated in the
  **year 2500**. Cleanup deletes the PAST; 2500 is not past and will not be
  within anyone's planning horizon. It is the "recurring event with no end date
  pins forever" trap arriving pre-made from the publisher rather than built by
  us, and the defence is the same one MyListing needed: a horizon at INGEST,
  where the count that was dropped can still be printed.

- **A BARE DATE NAMES A DAY *SOMEWHERE*, AND FOR MONTHS THAT SOMEWHERE WAS
  GREENWICH.** Six adapters deliberately emit `YYYY-MM-DD` when the source
  publishes no clock — Ticketmaster's `timeTBA` listings, parkrun (whose note on
  why guessing a start time is worse than saying nothing is the clearest
  statement of the rule), BikeReg, RunSignup, Seattle Center's "All Day", every
  civic feed whose exact-midnight stamp is a date in a timestamp column — and
  each one's comment says the same true thing: the row claims a DAY, not a
  minute. `_to_utc_if_naive` returned date-only untouched, which reads as
  honouring that and is the opposite: a bare date handed to a `timestamptz` is
  read at the SERVER's clock, and `_compute_end`'s naive `T23:59:59` landed the
  same way. So the Mariners' ballpark tour reached a phone in Seattle as
  **"Today, 5:00 PM → Tomorrow, 4:59 PM"** — the wrong two days, a nineteen-hour
  window, and precise hours nobody had published. East of Greenwich it fails the
  other way (02:00 → 01:59 the day after). It was every all-day row on earth,
  shifted by its own venue's offset, and nothing could report it because every
  value involved is well-formed.
  `_anchor_all_day` brackets the day using the EVENT's coordinates, which is the
  same fix `_to_utc_if_naive` already made for TIMED rows — date-only was simply
  the branch that returned early. Both edges are converted rather than one plus
  24 hours, because a day is 23 or 25 hours long twice a year and only the tz
  database knows which. A free consequence: `_norm_cmp` could never parse a
  date-only value, so `--skip-unchanged` read every all-day row as `_Unknown`
  and rewrote it on every run.
  ../mapsee holds the other half — `fmtRange` renders a whole-day window as a
  date, because "12:00 AM → 11:59 PM" is still a claim about hours — and
  `tools/check-venue-order.mjs` there grades it. Two repos, one invariant,
  neither wrong on its own; the same shape as `looks_like_ordering` having to
  agree with `looksLikeOrdering`.

- **`starts_at`'s FIRST TEN CHARACTERS ARE NOT RELIABLY THE LOCAL DATE.** A
  `timestamptz` normalises to UTC in the column and PostgREST renders it in the
  connection's zone, so a 00:30 class in British Summer Time reads as the
  previous day — and a 19:40 one reads as 18:40, which is a weekly pattern that
  matches nothing. Convert into the zone the sync derived from the venue's own
  coordinates instead. Both retirement rules now do; only the grid rule's
  per-day grouping still reads the string, where an hour's error costs at worst
  one group boundary.

- **A TICKETMASTER LISTING WITH NO START TIME IS NOT INGESTED.** Anchoring a
  bare day honestly (`_anchor_all_day`, above) still left a row that a phone
  read as "Today, 12:00 AM", and Nearby sorted it above every real event. In
  Seattle's Next-24h window on 2026-09-13, 49 of 800 rows started at local
  midnight; three were Ticketmaster, and one of those was Huskies Women's
  Volleyball, which was ALSO in the table from SeatGeek at 2:00 PM. The owner's
  call was to drop Ticketmaster rows with no clock rather than show them as all
  day. `tm_has_clock` refuses a listing with no `localTime` or with `timeTBA`,
  `noSpecificTime`, `dateTBA` or `dateTBD` set (`timeTBA` wins over a placeholder
  `00:00:00`), and the page log counts the skips; `test_ingest_tm_no_time.py`
  drives both the predicate and the fetch loop. An upsert cannot delete, so
  ../mapsee's migration 0220 hides the rows already written: Ticketmaster URL in
  the description, and a window of exactly a day less one second, which is the
  anchored shape at any UTC offset and never a timed row's. The other 46 (food
  banks, a sculpture walk, multi-day food drives) are genuinely all day and stay;
  ../mapsee now labels them "all day" and sorts them after timed events.

- **"The first full weekend" is not "the first Sunday" plus a Saturday, and the
  two part company one month in seven.** Bank of America's Museums on Us runs
  the first Saturday of the month and the Sunday after it. When the 1st is a
  Sunday, the first Sunday is that day, but its Saturday was last month; the
  programme is on the 7th and 8th. That happens in 17 of the 120 months from
  2026 to 2035 (14.2%), four of them in 2026-27: February, March and November
  2026, and August 2027. `nth: 1` on "Saturday Sunday" would have put a free day
  on the map a week early, on 1 November 2026, inside the first horizon the
  programme ran with. So it is a named rule, `"rule": "first_full_weekend"`, in
  `mapsee_ingest_programs._occurrences`, which finds the Sunday by looking one
  day back for its Saturday. `test_ingest_programs.py` pins 1 November out and
  7-8 November in.

- **AN iCAL FEED CAN STAMP ITS WALL CLOCK AS UTC, OR AS ITS PLATFORM'S DEFAULT
  ZONE, AND BOTH ARE NOW A SOURCE OPTION.** Measured 2026-10-05. Nottingham and
  Nottinghamshire Carers Hub exports all 30 VEVENTs as `TZID=UTC` over local
  digits (a WordPress site left on UTC), so the 13:00 quilting group was 14:00
  BST. osmcal.org stamps an event whose organiser set no zone with `Z`: 32 of its
  207 VEVENTs, and its own API shows the Hamburger Mappertreffen as "13th October
  19:00" with start `2026-10-13T19:00:00+00:00`, which put it at 21:00 in
  Hamburg. Restarters exports a group that never set a zone as
  `TZID=Europe/London`: 6 upcoming rows on 2026-10-05 in its Belgian and New
  Zealand feeds (Waremme 2, Hastiere 3, Manurewa 1). `datetime_overrides` fits
  none of these, because it matches one exact title and place and leaves a `Z`
  value alone. So `utc_is_wall_clock: true` reads a `Z` or UTC-zoned value as
  floating local time, and `wall_clock_tzids: ["Europe/London"]` does the same
  for the zones named. A real zone on the same feed is kept (OSMCAL's Bremen
  meetup stays +01:00). The sync zones a floating time from the row's own
  coordinates: 13:00 in Nottingham is 12:00Z in October and 13:00Z in November,
  and 19:00 in Hamburg is 17:00Z. The date digits do not change, so neither does
  the fingerprint. `test_ics_source_overrides.py` pins all of it. A UK
  Restarters feed needs no flag, because London is where its groups are.

- **A DATE WINDOW THAT MATCHES ON OVERLAP RETURNS RACES THAT BEGAN BEFORE
  TODAY, AND A RACE THAT IS OVER CAN STILL SELL A GALA (RunSignup,
  2026-10-11).** start_date/end_date match any race whose dates overlap the
  window (`search_start_date_only` defaults to F): 45 of 453 Ohio races had a
  next_date already past, and dating by the earliest sub-event wrote 32 rows
  before today (yesterday's 5k beside a virtual week, a walking grand prix
  since 1/1). The adapter now reads only sub-events that do not START before
  today: 27 Ohio rows go and 5 move to their next real date. The next sub-event
  has its own trap: StRides Against Suicide & Overdose ran its walk, 5k and
  four rides on 8/1, leaving a "Silent Auction Gala" on 11/8, which was written
  as an 11/8 fitness event. A race with typed sub-events none of which is
  upcoming is refused (1 of 3,274). `python test_ingest_runsignup.py`.

- **MORE WORDPRESS SITES STAMP THE WALL CLOCK AS UTC, AND ONE AS MOSCOW.**
  2026-10-23: Randall's Island Park Alliance (tribe REST timezone 'UTC+0';
  the 10:00 volunteer day is `DTSTART;TZID=UTC:...T100000`) and Oxford Urban
  Wildlife Group (Events Manager: 10:30 on the page is 103000Z in June and in
  October) both take `utc_is_wall_clock`. Vesanto's site is set to a fixed
  UTC+3, so its export says `TZID=Europe/Moscow` over Finnish wall-clock time;
  `wall_clock_tzids: ["Europe/Moscow"]` reads it right. Fixed-offset tribe
  zone strings ('UTC-6', 'UTC-8') are harmless: the sync localises a naive
  start from the coordinates, not from that string.

- **AN END AT OR BEFORE THE START IS NO END, AND _compute_end AND time_changed
  MUST BOTH SAY SO.** An end at or before the start is no end: `_real_end` in
  mapsee_supabase_sync.py, and BOTH _compute_end and time_changed must call
  it. Measured 2026-10-23 over 5,880 live rows in 12 metros: 30 ended at their
  start (Town Hall Seattle 10, Seattle City Council 7, Berlin 10) and 3
  berlin.de rows on the DST day ended at 00:00Z before a 15:30-19:45Z start.
  Only _compute_end applied the rule at first, and time_changed then returned
  True for both shapes once the refresh stored the default (Town Hall 02:30Z
  stored 04:30Z, berlin.de 00:00Z stored 18:30Z). That means a 'new time' on
  every daily --only-new run, for good. test_sync_all_day.py section 8 runs
  time_changed against to_row's own output.

- **SEATGEEK'S "TBD AT <TEAM>" GAMES ARE AT A TIME NOBODY SET (2026-10-23).**
  4 live rows read "TBD at <team> - World Series (Home Game N)" (Chicago 2,
  Seattle 2), every one at 03:30 local, and at least 2 of them cannot both
  happen. These games and any listing flagged date_tbd/time_tbd/datetime_tbd
  are dropped, never kept as a bare day, which is the same call the owner made
  for Ticketmaster's tm_has_clock. The log line counts them as "N with no date
  or time set". The flag names are SeatGeek's documented ones and are
  unverified against a live record (no SEATGEEK_CLIENT_ID), but the title rule
  does not need them. `python test_ingest_seatgeek.py`.

- **A JSON-LD startDate CAN BE A UTC INSTANT PRINTED WITH NO OFFSET, AND
  `naive_is_utc` + `timezone` IS NOW A JSON-LD SOURCE OPTION (2026-10-25).**
  Tartu Kultuuriaken prints 2026-10-25T10:00:00 for 'P 25. okt 2026 | 12:00'
  and 2026-10-23T16:00:00 for 'R 23. okt 2026 | 19:00' (5 of 5 pages, both
  sides of the DST change). Read as local naive time, every row was 2-3 h
  early. The option turns such a stamp into the zone's wall clock WITH its
  offset, so the date digits that the fingerprint and the past check read are
  local, and the sync passes the stamp through. It runs after the MEC rule and
  only on stamps the page printed naive. Tartu itself is held
  (adapters-and-sources.md); the option is in place for the next site that
  prints UTC naive. GAM (Santiago) prints LOCAL naive times ('Sá y Do — 17 h'
  beside 17:00:00), so the option is per site, never a default.

- **A FIXTURE DAY TAKEN FROM NOW CROSSES MIDNIGHT UTC IN THE LAST 15 MINUTES OF
  THE DAY (2026-11-01).** `test_cancellations.py` built its successor fixtures on
  `D = NOW + 6 days`, with the re-timed session at D + 15 min on the same
  occurrence link. `absent_successors` takes a successor on a shared link only
  on the same UTC day (`fs[:10] == gs[:10]`), so from 23:45 UTC the moved
  session was tomorrow's: the script failed 2 cases on main (35c1454), on the
  R1 walkers branch and on their merge alike at 23:49-23:52 UTC, having passed
  the same main tree at 20:20 UTC (99 of 99); its CI run on the 20:24 UTC push
  was green by timing. D is now that day at 12:00 UTC; the fixture's offsets
  span 0 to +6 h and never cross a day. Fixed and unfixed ran in the same
  minute, 23:52 UTC: 151 ok against 2 FAIL.

- **A ONE-DAY EVENT WITH STATED HOURS IS OVER WHEN ITS HOURS ARE, NOT AT ITS
  MIDNIGHT (2026-11-08).** Short Run Comix Festival ran 11:00-18:00 on
  2026-11-07 in Seattle, which is 02:00 UTC on the 8th. By date alone (end date
  before today, where it is held) the finished festival stays upcoming until
  08:00 UTC, Seattle's midnight. The daily cron is 06:17 UTC, 22:17 the evening
  before in Seattle, so a run on time, or a dispatch that evening, would have
  read and written it again. The last 30 scheduled aggregate-events runs
  (2026-10-15 to 11-07) actually started 10:48-16:31 UTC, every one after
  midnight in Seattle (03:48 PDT at the earliest), which is why the date-only
  rule has not shown it. `mapsee_ingest_annual.read_page` now takes
  `now_minute`, the minute of the day where the event is held (`now_for` reads
  it in the entry's `timezone`), and refuses a single day whose stated end has
  passed. Live: kept at 17:44 PST, refused at 18:01 PST with "past: the
  2026-11-07 edition ended at 18:00 where it is held". Once refused, the page
  walk stops there (adapters-and-sources.md has why). MAPSEE_TODAY fixes the
  day and leaves the minute None, so a run with a pinned date is date-only;
  `test_ingest_annual.py` (122 cases) passes the minute itself: 18:00 refused,
  17:44 kept. The same row's clock is stamped into start_utc/end_utc with the
  entry's timezone (2026-11-07T19:00:00Z to 2026-11-08T02:00:00Z), never left
  naive: `_to_utc_if_naive` in mapsee_supabase_sync.py zones a naive time from
  the row's coordinates and passes it through unchanged without them, so on an
  entry without coordinates '2026-11-07T11:00:00' would have been stored as
  11:00 UTC.

- **TWO OR MORE DATED DAYS JOINED ONLY BY CONNECTIVES ARE ONE EVENT, NOT
  SINGLES (2026-11-08).** mapsee_ingest_annual read "Saturday, November 7 &
  Sunday, November 8, 2026" as two single days. The shared trailing year sat on
  Sunday alone, so year-first ranking started the festival on its second day,
  with Saturday's 11:00-18:00 clock (review a6.py, today 2026-10-01); "November
  7, 2026 - November 8, 2026" kept only the first day, and "December 31, 2026 -
  January 1, 2027" lost January 1 as "two years in play". Joining pairs fixed
  those, and a second review found the same failure one day longer: "Friday,
  November 6 & Saturday, November 7 & Sunday, November 8, 2026", the same with
  "+", with ", ..., and", and with a day pair at its head ("Friday & Saturday,
  November 6 & 7 and Sunday, November 8, 2026") each gave 2026-11-08..11-08.
  Now _days folds every run of single days whose gaps are only &, and, +, a
  dash, to, through, thru or a list's comma (JOIN_RX, LIST_RX) into one range.
  The year is the last day's, stated or from its weekday; each earlier day
  takes the year of the day after it, one less across a year end; and every
  day's weekday is checked. A run is not joined when a day states another year,
  when the days go backwards, or when it is longer than MAX_FAIR_DAYS (21):
  "Saturday, November 7, 2026, Saturday, November 6, 2027" stays two dates. A
  year written in front of the first day still refuses it ("2025: November 7 &
  November 8, 2026"). Each string above now reads its whole span, all day, and
  Short Run's saved pages are unchanged (the hero on 311 of 311 days). `python
  test_ingest_annual.py`, section 3b. A reschedule, "moves from Saturday,
  November 6th, 2027 to Saturday, November 13th, 2027", reads as one range
  2027-11-06..11-13 (the pair rule did the same; before it, the old day alone):
  both are wrong. A LIST JOINS ONLY NEIGHBOURING DAYS: "&", "and", "+" and a
  comma list days, while a dash, "to" or "through" spans them, and the chain
  treated both alike, so "workshops: Saturday, October 24 and Saturday, October
  31, 2026" read as one eight-day all-day event (the review's p_join.py).
  Across a listing connective the next day must now be the day after (SPAN_RX
  names the gaps that span); "Saturday, November 7 through Saturday, November
  14" still spans. Neither a chain nor a RANGE_RX match crosses a line:
  "<p>Saturday, October 31</p><p>&#8211; Saturday, November 7, 2026</p>" was
  one range through RANGE_RX. Three mutants (no neighbour rule, a chain across
  a line, a RANGE_RX match across a line) each fail 1 or 2 of 295 cases.

- **MIDNIGHT WITH NO END IS A DATE IN A TIMESTAMP COLUMN, AND A CLOCK THE SITE
  WILL NOT SHOW IS NOT A CLOCK (2026-11-21).** Reported from a phone: Cornish's
  A New Brain, curtain 2pm and 8pm, read "Tomorrow, 12:00 AM → 3:00 AM" and was
  off the map eleven hours before its matinee. Discover SLU's feed puts
  `12:00 am` in `date_time` when the editor set no time and says so with
  `dont_display_time: 1`; the site's own front-end returns an empty time label
  for that flag (`Kv` in its calendar bundle) and its event page prints the
  dates alone. **230** of 327 rows carry the flag: **93** are `12:00 am`, and
  **137** hide another hour. Checked against each listing's own words, **114**
  of the 137 are wrong (three gallery shows at their opening reception's hour
  on every weekday they hang, 111 rows) and 23 agree. So `mapsee_ingest_slu`
  reads a flagged row as a bare date unless the publisher states the hour where
  it can be checked against the row's own date: a line of `long_description`
  that BEGINS with that date and is otherwise all clocks ("November 21st – 2pm
  and 8pm", "Thursday, Dec 3: 10:00 am to 4:00 pm"; weekday and year must
  agree; a line that opens with a label, "Opening Reception: Nov 12 from
  6-8pm", is not read), or an hour range printed at the tail of
  `custom_date_display_text` ("…, 12 - 5 pm"). On the live feed: 158 rows a
  day, 10 from prose, 15 from the printed range, and 3 days with two
  performances. A day's second performance is its own row with a clock-widened
  fingerprint (`later_fingerprint`); the first keeps `make_fingerprint`'s, so
  the stored row is corrected by `time_changed` rather than orphaned. Cost,
  known: Monday trivia (6 rows, hidden 5:00 pm, true) is now all day.
  THE NET IS IN THE SYNC, because SLU is not alone. Over **17,513** upcoming
  rows in 26 metros (`/api/near`, 14 days), **44** start at exactly local
  midnight; **36** end exactly a category default later, which is no end of
  their own, and none of the 36 reads as a midnight event (SLU 7, a
  Ticketmaster museum day ticket 3, a Tribe synagogue's Hebrew dates stamped
  00:00 → 00:00 with `all_day: false` 3, kickoff-less football, clinics). The
  **8** with a real end (a club night to 5:00, a four-day congress) are
  untouched. `_midnight_names_a_day` in mapsee_supabase_sync.py turns a start
  at 00:00:00 where the event is, with no real end (`_real_end`), into the
  bare day `_anchor_all_day` brackets; standing rows and `pin_only` are
  skipped, and a row with no zone passes through. `to_row` and `time_changed`
  both go through `_row_window`, so a stored "12:00 AM → 3:00 AM" row is
  rewritten once and never again: on the next daily run when the record
  carries coordinates, and, since the stored row's pin joined the state read,
  when it carries only an address too (sync-eventstore-and-paging.md, the
  2026-11-21 note; that day's run corrected no stored SLU row).
  Without timezonefinder `_tz_at` falls back to US longitudes, so the Berlin
  and Vienna cases fail locally and pass in CI. Three sync mutants (rule off,
  real end ignored, `time_changed` not sharing it) fail 8, 1 and 3 of 40
  cases; two adapter mutants (flag ignored, no widened key) fail
  `test_ingest_slu.py`. `python test_sync_all_day.py` section 9, `python
  test_ingest_slu.py`.
