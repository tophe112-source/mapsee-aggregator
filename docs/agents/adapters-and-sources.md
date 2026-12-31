# The adapters and what individual sources taught

> Part of mapsee-aggregator's agent notes — see `AGENTS.md` for the map. Read this file when the bug is about: Luma, parkrun, businesses vs events, a malformed record, schema.org by accident, webcal, JSON-LD, Overpass slots, seattlecenter, a helper's inherited contract.
> Every note below was measured before it was written; keep the numbers when you edit.

- **A named ticket discount can close before the show (2026-12-31).**
  The JSON-LD adapter keeps a single explicitly named, priced public tier in
  `source_details.deal`. Its zoned `validThrough` and optional `validFrom`
  survive unchanged as `valid_through` and `valid_from`. The Worker checks
  both at read time. The tier's own name precedes the 800-character prose
  cap for migration 0227. The 75 deal checks in `test_admission.py` include
  9 names that earn the discount tag, a closed window, conflicting terms
  and an unrelated seller link. All 270 JSON-LD checks passed, including
  the persisted change from an early bird to 20% off and then a withdrawal
  under the same fingerprint with `--only-new`. These are offline fixtures.
  The adapter makes 0 extra requests. Live yield remains unmeasured.

- **ORGANIZER LINKS NEED A VERIFIED SOURCE (2026-12-16).**
  Meetup can encode a Unicode group name as `cafeteria-la-xarradeta-%EF%B8%8F`.
  Match the native event path before accepting the group URL. During normal
  sync 2 exact Ticketmaster promoter labels have reviewed domains, LIVE NATION
  MUSIC and SAN ANTONIO LIVESTOCK & EXPO. Preserve supplied organizer details.
  All 117 local test scripts passed, including the Meetup and sync fixtures.

- **VOLUNTEER LISTINGS NEED THE ORGANIZER'S FINISH AND MEETING POINT (2026-11-22).**
  Richmond Audubon's December 5 Meetup published 07:30–12:00 EST. Dropping
  `endTime` made the three-hour volunteer fallback end the listing at 10:30.
  The adapter passes through the published offset. At Churchill Valley Greenway,
  Allegheny Land Trust's Tribe venue 33885 had a street and no coordinates.
  Its own [directions](https://alleghenylandtrust.org/green-space/churchill-valley-greenway/)
  pin the Beulah Road entrance at 40.449717, -79.844138. Only that venue ID
  gets the fallback. All three workdays (Nov 28, Dec 12, Dec 19) then retained
  the trailhead, 10:00–13:00 EST, registration link and under-18 guidance
  through EventStore and to_row. The Nov 28 source had put the adult requirement
  past the 800-character excerpt. On publisher-tagged volunteer events the
  adapter moves paragraphs that require registration or an accompanying adult
  ahead of the body. The three previously absent public IDs were verified
  individually and on the Pittsburgh volunteer page.

- **THE OPENAGENDA FRANCE ENTRY NOW READS MQ, GP, GF AND RE, WHICH THE MIRROR
  CODES AS COUNTRIES OF THEIR OWN (2026-11-15).** ods_sources.json asked
  `location_countrycode in ('FR')`, and an overseas department's events carry
  its own ISO code. A group_by on the mirror, rows starting in the entry's
  90-day window: GF 30, MQ 7, RE 7, GP 5 (49). With no horizon there is one
  more GP row, in July 2027. YT, PF, NC, PM, BL, MF and WF held 0 future rows,
  so they are not in the list; measure before adding one. The Latin America
  batch's "MQ 25, GP 7" counted some other way; these are the adapter's own
  query. Lowercase 'fr' holds 14 future rows (13 France Travail appointments,
  1 theatre show in Charleville-Mézières) and is not read. A dry run of
  `ingest_source` on the four codes (scratch store, 2 requests): 49 rows read,
  49 with coordinates, 42 records, because EventStore's fingerprint (title,
  day, venue) folds two sessions of one factory visit on one day into one: GF
  30 to 24, RE 7 to 6, GP 5, MQ 7. The rows are Semaine de l'industrie 2026,
  except Réunion's 4 library sessions in Saint-Denis and Martinique's 6
  Plakatak outings. 1 MQ row is a webinar (attendancemode 2) pinned at the
  Technopôle, because the adapter does not read attendancemode: in the same
  window FR and these four codes hold 601 online and 94 mixed rows of 26,350,
  and the FR ones are written with a pin today. A separate ods candidate could
  not add the codes, because the ledger and dedup key ignore countries. The
  research sandbox's egress reset the first one or two connections to
  public.opendatasoft.com after 10.3 s; a retry 15 s later answered 200 in 0.6
  to 0.9 s, and no request failed three times. Times are in
  `dates-and-timezones.md`. GF, GP and RE are now in
  `catalog_curate._ISO_COUNTRY` (MQ already was): test_coverage_rows.py and
  test_curate_coverage.py fail on a declared code with no country name, and
  did on these three. `python test_ingest_ods.py` (60 cases) passes on the new
  list. The coverage report then read the entry as 5 sources, one per code,
  and ranked French Guiana, Guadeloupe and Réunion as thin countries to
  broaden (targets 8, 9 and 13), Martinique 1 to 2 sources, and pushed the
  United Arab Emirates, Slovenia and South Korea category gaps off the
  20-line list. `_coverage_rows` now counts a code under its nation
  (`_OVERSEAS_OF`) when the same entry declares that nation too, so the entry
  is 1 row, France, and `catalog_curate.py coverage` prints what it printed
  before the codes were added; Plakatak, Martinique's own ics source, still
  counts there (test_coverage_rows.py).

- **WPML AND THE EVENTS CALENDAR RETURN EVERY SHOW TWICE FROM ONE REST ROUTE,
  ONE LANGUAGE A CATEGORY (2026-11-15).** operacluj.ro gave 33 rows: 18
  Romanian and 15 English duplicates, each language under its own category
  slugs (balet/ballet, opera/opera-en). The `/ro/wp-json` and `/en/wp-json`
  prefixes are not routes (HTML, not JSON). `include_categories` with one
  language's slugs removes the duplicates: 18 kept and 18 placed in the dry
  run.

- **`verify_jsonld` CAN PASS A SOURCE WHOSE startDate IS PROSE, AND THE
  ADAPTER STORES THE PROSE (2026-11-15).** Teatro Municipal de Bahía Blanca
  writes startDate as '21 noviembre, 2026 9:00 pm'. verify passed it (1 of 4
  sampled events future), and mapsee_ingest_jsonld stored 5 rows whose
  start_local is that string. It was dropped from the candidates (its events
  were also at another hall, Auditorium Caronti). A jsonld candidate's dry
  run, not its verify, shows whether the date was read.

- **THE EVENTS CALENDAR'S start_date FILTER RETURNS EXHIBITIONS THAT OPENED
  BEFORE IT (2026-11-15).** Para Site (Hong Kong) reported total 3 for a
  start_date of today, and 0 of the 3 start in the future: the route matches
  an event still running. verify counts future starts, so it correctly fails a
  gallery whose calendar is only exhibitions.

- **A SWAP CALENDAR'S DEFAULT CATEGORY MUST NOT TURN EVERY FUTURE EVENT INTO
  A MARKET (2026-10-28).** ReUse Depot's permitted Wix `/event-list` has **3**
  detail links; the existing JSON-LD adapter keeps **1** upcoming Fall Clothes
  Swap on **Nov 15, 12:00–14:30 PST** at the Filipino American Community Hall,
  **7566 High School Rd NE, Bainbridge Island**. Its own page says Free event
  and no donation is needed to shop. `jsonld_sources.json` keeps the calendar
  community-primary; the existing title-based rule supplies market-secondary
  for the swap. No blanket venue pin assigns future offsite events to this hall.
  PACS' permitted `/fleamarket` page gives **Nov 1, 11:00–16:00 PST**, **11020
  NE Halsey St, Portland**, but **0** Event JSON-LD blocks. Its **$10** vendor
  fee is not shopper admission; this event was imported once with unknown
  admission, without adding a recurring source that cannot refresh itself.
  The **2** published addresses each had **1** matching Census street result
  inside the expected town. Live sync inserted **2** new rows in **0.9 s**;
  exact readback confirmed **2/2** times/pins and Fleabop membership, with
  **1** actual database free tag (the swap), and none for PACS. The **97** CI
  scripts passed locally in **32.71 s** after the classification/source changes.

- **ONE WATERFRONT CALENDAR READ DELIVERS 33 DATED OUTINGS (2026-10-27).**
  The permitted official `/events/` page has **42** grid cards: **33** upcoming
  occurrences at the verified Pier 62 / Pier 66 pins, **4** at unconfigured
  places, and **5** program/promotion cards without usable occurrence data.
  The 33 are **28** weather-permitting firepit socials, Halloween salsa,
  **2** Stories Water Keeps dates and **2** winter solstice market dates.
  Every placed card has a year-bearing local start, explicit displayed end,
  own Free admission and poster. `mapsee_ingest_waterfront.py` reads them in
  **1** listing request (plus robots.txt), without detail requests or geocoding;
  unknown places are skipped. JSON-LD yields **0** Events, the public REST
  posts omit schedule fields, Tribe returns **404**, and `?ical=1` is HTML.
  The existing local daily job now refreshes a small separate store with
  `--skip-unchanged`, within a **60 s** fetch budget and **2 MiB** body limit.
  Stable day identities plus source-owned clock refreshes survive time
  corrections and end withdrawals through an actual EventStore save/reload.
  DST gaps/folds are rejected rather than guessed. **15** offline tests cover
  these paths, source admission withdrawal, robots refusal and poster bounds.
  Initial live sync inserted **35** new rows in **2.0 s**, all with verified
  coordinates (**0** geocoder calls); readback verified **35/35** clocks/pins.
  The other **2** are Pike Place Native American Artistry (Nov 7, 11–16) and
  Magic in the Market (Nov 28, 11–18), imported once through the existing ICS
  adapter from publisher exports `?method=ical&id=41148` / `41025`. Those
  exports carry exact UTC clocks in about **2 KiB** for Magic, whereas its
  **220 KB** HTML's Event JSON-LD contains bare dates; the publisher-wide
  MEC export is HTML. Pike Place admission remains unknown; no new recurring
  Pike Place source is claimed. Waterfront's **33** database `free` tags were
  checked after sync: `Admission as listed: Free` matched **0**, while the
  faithful `Admission: Free` matches the product predicate. The test uses the
  vendored 0227 predicate so a fact cannot silently miss the free filter again.
  After review and the store-level correction fix, all **97** CI scripts passed
  locally in **30.56 s**, as did the **2** extra local scripts. **6** distinct
  public event previews returned **200**; the anonymous Nearby `offer:free`
  query returned both new Halloween listings. These are catalog/HTTP checks,
  not evidence of user growth or dollar savings.

- **A CRAWL-DELAY LONGER THAN THE RUN BUDGET FAILED THE WATERFRONT STEP BEFORE
  ITS ONE REQUEST, THREE DAYS RUNNING (2026-11-01).** waterfrontparkseattle.org's
  robots.txt, read 2026-11-01, carries `Crawl-delay: 600` for every agent; the
  10-27 note above found none, and the step passed on 10-28 and 10-29.
  `ingest_site` waits the delay out before its single listing request, so with
  `--max-seconds 60` it raised "run deadline leaves no time" in **1.2 s** on
  10-30, 10-31 and 11-01 (runs 147-149), the `local` feeds job went red each
  day through `Fail when an import or sync failed`, and the page was never
  asked for. The step's budget is now **660 s** (`timeout-minutes` 15, ten of
  them the wait); the adapter prints the wait, and when the budget cannot hold
  the delay names both numbers and the flag. `test_ingest_waterfront.py` sleeps
  a patched 600 and asks once; the 60 s budget asks nothing.
  On 2026-12-06 the one listing GET timed out after **15 s** of inactivity.
  The read timeout now allows up to **30 s**, capped at two thirds of the
  remaining budget. In a simulated **20 s** response after the full delay the
  adapter recovered all **33** fixture rows. With only **12 s** left it sets
  a **4 s** connect and **8 s** read timeout.

- **A CONCERT SERIES IS FIVE PERFORMANCES, NOT A PARISH CALENDAR.** Measured
  2026-10-17: Epiphany Seattle's official 2026-2027 concert page yields **5**
  upcoming occurrences: Requiem on November 1 (admission unstated), Messiah on
  December 4/5 (**$48**), and Zelenka on April 30/May 1 (**$38**). The only
  explicit FREE concert on the page is October 16, already past; the importer
  creates **0** upcoming free claims. The parish ICS had **192** entries,
  **122** future, including rehearsals and other rooms, and omitted these
  admission facts. `mapsee_ingest_recitals.py` instead parses each concert's
  date/admission block, reads explicit years across DST, and keeps unknown
  admission unknown. Its **10 s** crawl delay is honored after robots.txt.
  `recital_sources.json` pins the physical campus at OSM way **224207196**;
  room labels remain on the listing. Daily `local` refresh uses its own tiny
  store and `--skip-unchanged` without `--only-new`, so price/time corrections
  reach existing rows. The tests cover paid/free perks, malformed dates,
  same-day performances and saving successes when another source fails.

- **A SINGLE-EVENT PAGE CAN PUBLISH ADMISSION OUTSIDE ITS EVENT JSON-LD.**
  On 2026-10-17 Music Center of the Northwest's calendar exposed **72**
  distinct detail links. A bounded read of **2** upcoming concerts returned
  Event markup without description or offers; their matching page metadata
  stated each was a free concert. The opt-in `meta_description: true` copies
  only a short matching single-Event detail description, requiring matching
  normalized `og:title` and canonical URL when present. It never overwrites
  Event descriptions/offers or borrows listing/related-card text. Both rows
  pass the real sync and the product's offer classifier as free, not priced:
  CenterPiece on **October 24, 20:00–22:00 PDT**, Haydn & Beyond on
  **November 1, 16:00–17:00 PST**. Per-event addresses are geocoded; there is
  no blanket MCNW venue pin for partner events. Public HTML is permitted;
  the publisher's prohibited JSON/iCal endpoints are not used. Together with
  Benaroya and Epiphany, the live import inserted **8** new importer identities,
  read back **8/8**, and verified **3** actual database `free` tags. Epiphany's
  four paid performances retain **USD 48/38** source offers; its Requiem stays
  unknown. All **83** CI scripts passed locally in **23.5 s**.

- **SEATTLE CHAMBER MUSIC SOCIETY'S CARDS PRINT NO YEAR; ITS CALENDAR BLOCK
  DOES, BY POST ID (2026-11-28).** seattlechambermusic.org is a bespoke
  WordPress/Elementor theme. Its `events` post type answers
  `/wp-json/wp/v2/events`, but with `acf: []` and empty content, so the REST
  record has no date, clock or venue. The listing does: `/events/` (**12**
  cards) and `/events/page/2/` (**5**) print month, day, clock, venue label,
  the publisher's category and `events-tags-*` per card, and one embedded
  `<div class='events_info_s'>` JSON block dates all **17** upcoming post ids
  `MM/DD/YYYY`. `mapsee_ingest_scms.py` joins the two by post id and skips a
  card whose month/day disagree. robots.txt allows everything and puts
  `Crawl-delay: 10` ABOVE its `User-agent` line, where Python's
  RobotFileParser ignores it, so `scms_sources.json` configures the 10 s: the
  live read took **20.3 s** (robots.txt plus 2 pages), 17 of 17 events, 0
  problems. Of the **11** venue labels in the publisher's own filter, **8** are
  pinned (Seattle, Bellevue, Vashon, Bainbridge Island), each **0.0 m** from the
  OSM feature it cites by a Nominatim id lookup, and **2** are skipped by name
  (Private Home, the online Virtual Concert Hall). An unknown label is a
  warning and a skip, never a geocode. The key is sha1(host + post id), so a
  re-dated concert moves instead of leaving a stale copy. The `free` tag (**5**
  of 17: 2 lectures, 2 masterclasses, 1 Azure concert) gives "Free to attend."
  and 0227's `free` offer; an untagged card sends `{}` with `admission_checked`,
  which clears an earlier claim. Education is learning plus music; Azure, which
  its page says is "tailored to children and young adults ... on the autism
  spectrum", is music plus kids. The sync appends the address and the
  "Tickets / info" link, so the description carries only the programme (a
  first draft repeated both). A read in which every upcoming card is refused
  fails the step instead of passing on warnings. 7 of 7 mutations fail
  `test_ingest_scms.py`.

- **Optional search fields need source facts, including negative admission facts.**
  The 2026-10-02 GSC audit checked 40 public URLs / 39 distinct listings. Meetup
  group names were being emitted as people with no public URL; retain the native
  `group.urlname` as an actual Organization URL, with bounded names/slugs. The
  native complete prose now retains restricted admission before truncation:
  first 100 tickets, FREE/Lady, a required themed outfit, purchase and free-until
  entry cannot assert universal free admission. Generic JSON-LD retains its
  named performer/organizer fields alongside conservative ticket facts.
  `validFrom` survives only if every same-price offer publishes the same valid
  zoned ISO datetime; import/event dates are never substitutes. 94 admission
  checks and all 59 test scripts pass; 2 Windows stdout failures needed
  `python -X utf8`, not a source repair. No extra per-event HTTP read was added.
  Ponce's allowed 26,330-byte ICS response had 30 VEVENTs, including 4 City
  Winery occasions tagged UTC at 15:00 despite official pages publishing
  3–5pm Atlanta. Source-configured exact LOCATION overrides now retain the
  official 650 North Avenue NE address / entrance coordinates / organizer;
  the explicit title+LOCATION+TZID rule alone corrects this wall clock to
  America/New_York. Other sources, UTC-Z timestamps and all-day dates remain
  unchanged. Original location/date fingerprints and UID/fallback IDs survive.
  The Mapsee backfill repairs the 2 reported occasions immediately; normal
  source-detail refresh reaches future occurrences. RAM's fresh source page
  still publishes no availability or on-sale date; do not invent them. Its
  published registration cutoff/call notice now survives the 800-character
  prose cap on refresh: 10 event-detail checks retain it without inferring stock.

- **MUSEUM ADMISSION WINDOWS ARE VISITS, NOT ORGANIZED EVENTS.** Google's
  Event guidance excludes business hours. The 2026-10-01 dry run of 14 curated
  museum/fort/gallery programs generated 2,854 records: 2,853 dated windows and
  1 standing VMFA row. All now explicitly carry
  `source_details.listing_type = "visit_window"`, which the Mapsee Worker uses
  for Place metadata; a monthly free-admission offer is also a visit. The
  opt-in changes no fingerprints, dates, coordinates, admission restrictions
  or row cardinality. All 2,854 markers survived EventStore and `build_rows`
  with 0 geocoding calls. Only the 10 programs with existing numeric admission
  facts assert zero prices; the 4 established monthly programs gain no invented
  price facts. Summer meals, the gallery tour and 2 performances retain Event
  defaults. Unsupported opt-ins fail closed. `test_programs.py`: 45/45;
  `test_ingest_programs.py`: 49/49. Deploy the compatible Worker before this
  metadata; 0229 already projects the JSON, so no database migration is needed.

- **NATIVE ZERO PRICES NEED NO PER-EVENT FETCH, BUT MUST SURVIVE REFRESHES.**
  On 2026-10-01 Tribe `cost` and JSON-LD raw Offer/list/AggregateOffer fields
  gain conservative admission normalization: **80 helper checks**, bounded
  to **64 nodes / 6 levels / 32 price digits**. Every offer needs a price for
  universal zero; known positive prices veto global free even with incomplete
  siblings or bounds, while zero-only incomplete offers remain unknown.
  Audience-restricted offers do not invent a paid price. Admission
  markers precede the sync's **600-character** prose cap and the existing 0227
  text tagger. No detail-page request, guessed currency or database schema is
  added. Tribe's opt-in `free_only` filters before venue normalization; a spy
  sees **1 converter call for 4 rows**, dropping unknown/paid/member-only rows.
  - The native reader's transient `admission_checked` flag is not serialized.
    The local EventStore remembers its pricing owner; a successful same-owner
    unknown read clears obsolete prices and injected free prose. Unrelated thin
    readers preserve facts, and native pricing updates retain performer metadata.
    A known paid/restricted source vetoes another source's zero, independently
    of ingestion order; the same owner's paid -> zero correction still applies.
    **11 persisted EventStore -> to_row lifecycle checks** cover these transitions.
    New blank-price rows omit details and do not force daily refreshes; explicit
    clears of previously enriched rows retain the existing detail-sync behavior.
    Fresh thin feeds follow the existing only-new/Wednesday refresh rule.
  - Tribe IDs are local to a publisher. Two different hosts with numeric ID
    **541** previously became **1 persisted record / 1 rekey**; scoped internal
    keys now preserve **2 records / 0 rekeys**, including after save/reload.
    Public source IDs and fingerprints are unchanged; source refs carry publisher
    provenance, so an external ticket link cannot hide the owning feed. Unbound
    legacy refs do not steal another host's event. **64 Tribe checks** cover
    free-only refreshes from zero to paid/unknown, cross-host collisions, legacy
    upgrades and rekeying into an existing destination. New unknown/paid rows
    still skip conversion; the one site lookup avoids rescanning per event.
  - `standing:true` is opt-in for programs with verified year-round weekly hours:
    fixed coordinates, explicit weekday hours and an IANA zone that agrees with
    the sync are required; seasonal/monthly/closure rules are rejected. **29
    standing checks** and the existing **49 program checks** pass. VMFA's weekday
    hours use **1 stable fingerprint**, retaining it on the next day, with no
    geocoder requests. The weekly roller has no holiday exceptions: use dated
    schedules when closures matter. Verified dated site points can separately
    opt into `coords_exact:true` to avoid redundant Census refinement.

- **A VEVENT URL can be the subscription export, not its event page.** Measured
  2026-10-01 on Santa Rosa's category 31 CivicPlus feed: all **5** retained
  volunteer shifts had relative URL
  `/common/modules/iCalendar/iCalendar.aspx?feed=calendar&catID=31`, while their
  descriptions supplied exact `/calendar.aspx?EID=` pages. The old importer
  put the relative export in `sources[].url` and the displayed Tickets / info
  line. `_event_url` now resolves explicit relative URLs with stdlib `urljoin`,
  preserves third-party signup URLs, and replaces a CivicPlus subscription
  only with an already-published same-host event-page URL whose numeric EID
  matches this VEVENT's UID. Missing, wrong-event or foreign description links
  leave the configured calendar home as the info fallback, or no link when
  there is no home. No URL is invented and no extra page is fetched. A home
  fallback never triggers opt-in per-event detail enrichment; malformed URLs
  cannot lose the feed. **10 regression checks** exercise the real ingest and
  final store-to-row link, including these failure paths; RamArt's existing
  **9/9** source-detail checks still pass. Fingerprint/time/location inputs are
  untouched. Existing rows follow the normal only-new/Wednesday refresh rule.

- **An empty iCal DESCRIPTION can hide a useful source page.** The 3 museum
  events in Unsie's 2026-10-01 Search Console notice had full street addresses
  inside LOCATION but no structured address columns, price/status or artists.
  Racine Art Museum's own allowed event pages supply those: `mapsee_event_details`
  reads only their overview/ticket blocks and the matching JSON-LD occasion.
  The opt-in `details: ramart` on 1 ICS source keeps its fingerprint/time/coords.
  A successful `source_details` read refreshes unclaimed rows even in only-new;
  failed reads omit the key and preserve known facts. Skip-unchanged still
  compares these existing rows. Requires Mapsee **0229 applied before shipping**.
  Current facts: 3 exact addresses, 2 named artists, USD 130 public vs 104 member
  price on Potter's Wheel, sold-out/no current price on Pet Portraits, and a free
  family festival with no named performer. Its source's `performer: Organization`
  is a placeholder, not a participant. **9/9** source/ingest/sync checks pass in
  `test_event_details.py`; fake network calls, wrong dates, member-only prices,
  claimed rows and held rekeys are covered. The generic free classifier keeps
  its conservative exclusion for the words "free fall".

- **Luma's Discover feed takes `discover_place_api_id`.** The obvious
  `place_api_id` — which is what the id is called everywhere else in Luma's own
  payloads — is accepted, ignored, and answered with a 200 and a full page of
  events for whatever city the RUNNER's IP is in. Asking for Seattle from a
  GitHub runner returns Columbus, Ohio, silently. `expect_region` in
  `luma_sources.json` turns that into a refusal instead of wrong data; set it on
  every place.

- **One adapter ingests BUSINESSES, not events, and that is a different promise.**
  `mapsee_ingest_osm_food.py` takes takeaway places from OpenStreetMap. Every
  other adapter imports something a venue PUBLISHED; a restaurant existing is
  not a listing, which is why venue outreach can honestly say "nobody at your
  end put them there". Keep readable `opening_hours` mandatory. A venue can
  qualify with published dishes even without an order or booking link.
  One fixture fetch yields two distinct dishes, cuisine and phone. Replaying
  preserves the fingerprint. The 12-dish limit bounds each listing and all
  names stay in the description, outside the checkout tables (which also
  keeps `has_storefront` false so a claimed restaurant still gets offered 0%
  pickup). Two live lessons are pinned in `test_osm_food.py`: an unreadable
  `off` rule crashed the first real run, and refusing it matters most of all
  rules because ignoring "shut" advertises a place as open. And of the first 13
  order links found in Seattle, SEVEN were gift-card pages on genuine ordering
  hosts — `NOT_ORDER_PATH` is why that is now six.

- **parkrun start times are NOT in the feed, and they must not be guessed.** They
  vary by country and by SEASON — a UK 9am is an Australian 7am in summer, and
  some UK events start at 09:30. The adapter emits an all-day event and says
  "Start time on the event page." rather than inventing one; `start_times` in the
  config is per-country and deliberately empty until somebody checks a country.
  Its `countries` map is the same discipline one step over: parkrun's country
  codes are opaque integers and the feed carries only a domain, so `97 -> GB`
  is written down as data instead of parsed out of `parkrun.org.uk` by a regex
  that would have to know org.uk is not UK.

- **One malformed record cost an entire site, and the log said "FAILED".** The
  Events Calendar returns `venue` as a dict, as `[]`, and as `[{...}]` from the
  SAME site (105/4 of 109 on bicyclecolorado.org), and `image` as a dict or the
  bare boolean `false`. `or {}` covers the empty list — which is why it read as
  correct — and a POPULATED list raises on the first `.get`. There was no
  per-record try, so the exception unwound to the per-site handler and Bicycle
  Colorado ingested 0 of 105 placeable events while printing something that
  looks like a network fault. `_obj()` normalises the shapes;
  `ingest_site` now skips and COUNTS a bad record. `test_ingest_tribe.py`.

- **Reading a source correctly BY ACCIDENT is not reading it.** schema.org spells
  it `location`; WP Event Manager writes `Location`, on every page it renders.
  `mapsee_ingest_jsonld.py` asked for the lowercase key, got None, and fell back
  to the config's `venue` block — which produced the right pin, so nothing looked
  wrong. What was actually there is `{"name": "-", "address": "-"}`, the
  placeholder that CMS renders for a location nobody filled in, on all 95 of The
  Royal Room's event pages. Read the key without the second rule and it gets
  worse, not better: `"-"` is TRUTHY, so it survives the `if not parts.get(k)`
  gap-fill test, the venue block stops filling, and `"-"` reaches the geocoder as
  a street. The rule is the Squarespace one — a location with no address TEXT is
  not a location — and the fix is the config's venue, never a coordinate
  blocklist. `_ld_get` and `_meaningful`, pinned in `test_ingest_jsonld.py`.

- **A venue calendar carries entries that are not events, and they are the
  best-formed rows in the feed.** The Royal Room posts "CLOSED FOR MAINTENANCE"
  and "Closed for Private Event" as event_listing posts with real dates, because
  a notice is the only thing that CMS can put on a calendar — 5 of its 95. They
  classify as music and pin at the venue like everything else, so they would tell
  somebody a shut venue is open. `skip_title` is matched on the NAME and anchored:
  the other available tell, a 00:00 start, is shared by every one of them and
  would also throw away a New Year's Eve show. Same family as Traders Village's
  car show — the feed works, and it is not what it looks like.

- **A metro Overpass never answered for is UNREAD, and the cursor must not move
  past it.** `overpass_venues` returned `[]` for "the endpoint refused" and for
  "this bbox genuinely has nothing", which is the same conflation as `fetch()`
  returning None for every failure. On 2026-08-19 nine of ten metros hit
  connection resets after the day's earlier sweeps had used the public
  endpoint's patience; every one printed "0 venue(s) publish a website" and the
  cursor advanced past all nine — losing Adelaide, Canberra, Dublin and six more
  for **78 runs**, about eleven weeks at three a day. It returns None now, the
  cursor advances only past metros actually READ, and a metro refused on three
  UTC days running is skipped LOUDLY rather than wedging the sweep on one bbox
  for ever. Since 2026-10-24 the 03:20 and 09:30 crons walk one `osm` cursor
  slot, so a strike counts at most once a day (`stuck[metro] = {n, day}`; a
  bare int is a strike from before). Counted per run, three refusals (day 1
  14:30, day 2 08:40, day 2 14:30) skipped a metro in about 24 h, and a
  skipped metro waits 45-130 days for the 261-metro ring to wrap.
  Rate-limiting is the normal failure here: back off between big sweeps rather
  than assuming a quiet endpoint.

- **`webcal://` is `https://` wearing a hat, and `requests` has never heard of
  it.** It is the standard "subscribe to this calendar" scheme and what parish
  and club sites publish, so discovery proposes it verbatim — and then
  verification dies on `InvalidSchema: No connection adapters were found`, which
  reads as a broken feed rather than as a URL nobody normalised. Eight of one
  sweep's candidates were lost that way and all eight passed once the scheme was
  swapped: **833 future events**. Normalised in `catalog_discover_osm._https` and
  again in `mapsee_ingest_ics._fetch_ics`, because a config edited by hand can
  carry one too.

- **A regex that FINDS a JSON-LD block is not a parser that can READ it, and
  discovery must use the parser.** The Royal Lyceum's programme is 40 well-formed
  `Event` blocks, and `json.loads` refused every one of them: a raw control
  character in a description, which strict JSON rejects and `strict=False`
  accepts. The fingerprint asked by regex and said yes; `mapsee_ingest_jsonld`
  asked by parsing and got nothing — so discovery proposed the page, verification
  reported "no schema.org Event blocks found", and neither end could see the
  other was right. `_parse_ld` now retries non-strict (worth it on its own: 40
  events on one page), and `_has_event_block` parses with the adapter's own
  helpers so the two cannot drift again. Same family as `looks_like_ordering`
  having to agree with `looksLikeOrdering`.

- **VERIFYING IS NOT INGESTING, AND A CITY PUBLISHES ITS SHUT DAYS.** A
  CivicPlus city is many calendars — Gloucester publishes 60 — and there is no
  whole-calendar export, so each is proposed separately and each has to earn it.
  Three tests, cheapest first: the category NAME (free, a DENY list because
  governance vocabulary is small and stable while "Concerts on the Green" is
  not — written as a keep list first, it threw away 4th of July, Juneteenth,
  Halloween and Pickering Barn while keeping "Waste Collection Events"); then
  the feed's own ENTRIES, because 30 of two cities' 47 categories are valid
  iCalendar holding nothing, and several more are meeting schedules or 95
  repetitions of "Juneteenth Day Holiday" that pass any name test; then a cap of
  six per city, ranked by upcoming volume, because 5,770 cities times twenty
  categories is not a file anybody can read.

- **A HELPER IMPORTED IS A CONTRACT INHERITED, AND BOTH OF THIS ADAPTER'S
  PRODUCTION FAILURES WERE ONE GUESSED RATHER THAN READ.**
  `mapsee_ingest_osm_amenities` imports nine helpers from
  `mapsee_ingest_osm_food`, which is exactly right — `parse_opening_hours` is
  eighty lines of refusals each bought with a live failure. What it also
  inherits is nine signatures, and two were assumed:
  `area_bbox` reads `area["center"]` as a PAIR (not `lat`/`lon` keys), and
  `window_at` returns a LIST, with the CALLER owning the next cursor
  (`(start + len(window)) % n`, as `osm_secondhand` does). Unpacking it as a
  pair is a `ValueError` nothing static catches.
  Each cost a runner to find, the second after pulling 7,210 Seattle elements
  from Overpass. Neither was reachable from any of the 41 unit cases, because
  every one of them called `to_event` or a pure helper directly — **the bugs
  were both in `main()`, and nothing ran `main()`**. It now does, against a
  stubbed `sweep_tiles`, and that is the case that would have caught both.
  Read the source of anything you import from a sibling adapter; the docstrings
  are there and both of these were one `inspect.signature` away.

- **A CONFIG THAT PARSES AS JSON IS NOT A CONFIG THAT LOADS.**
  `osm_amenity_sources.json` shipped with `"lat"` and `"lon"` as separate keys
  where `area_bbox` reads a `"center"` PAIR. Valid JSON, reviewed, and all 41
  cases green — because every one of them built a `NormalizedEvent` directly and
  none went near the config. The first real run died on
  `KeyError: 'center'` at the first line of `main()`, after a runner had been
  spent and an Overpass fetch queued. This is the parkrun config that was never
  committed wearing a different hat: a config a job needs is part of the job,
  and nothing that tests only the pure functions can see it.
  `test_ingest_osm_amenities.py` now runs EVERY area through `area_bbox` and
  `tiles`, so the file has to be loadable by the code that will load it.

- **The obvious copy of a fact is the wrong one, and seattlecenter.com offers
  three at once.** Its listing groups cards under a date heading with NO YEAR on
  a calendar that runs seven months ahead, so inheriting it stamps every January
  show eleven months in the past, where the horizon filter drops it in silence —
  the date is only stated in full on the individual event page, which is why
  that adapter pays one request per event. Its locations are Google Maps links
  carrying TWO coordinate pairs, and the first one a regex finds (`@lat,lon`,
  the viewport centre) is a constant 165m west of the place (`!3d!4d`) on every
  link; worse, on a DETAIL page that link usually belongs to a different event,
  because of the related-events rail. Same tell as MyListing's two dates, SLU's
  series start and BikeReg's server offset: when a source spells one fact twice,
  find a record where the two DISAGREE before choosing.
  `mapsee_ingest_seattlecenter.py`, pinned in `test_ingest_seattlecenter.py`.

- **A green sweep can hide a changed Socrata schema.** On 2026-09-09,
  civic run 34358778922 succeeded while NYC Parks returned HTTP 400 because
  `startdate`/`enddate` had become combined floating `starttime`/`endtime`
  timestamps. Ordering/filtering the current fields recovered 1,142 placeable
  rows from 1,153; Chicago Park District supplied another 498 of 500 rows.
  Their configured New York/Chicago timezones apply to naive timestamps and
  query clocks. The targeted sync upserted 1,549 changed events, skipped 29
  unchanged rows and 12 virtual events; public readback matched six sampled
  titles and start instants. Socrata now retries transient failures at most
  three times, leaves 400/403 alone, saves other successful sources and exits
  nonzero after a source failure. Five tests in `test_ingest_opendata.py` pin
  these contracts; changes to its source config also trigger CI.

- **"HAS COORDINATES" WAS THE WHOLE ONLINE TEST, AND AN ORGANISER CAN WALK
  THROUGH IT.** Every adapter that refuses a virtual event refuses it by asking
  whether it has a latitude — `mapsee_ingest_meetup` says so in as many words
  ("online / no venue -> can't map it"). That holds only while the venue box is
  empty. Meetup lets a Zoom event be filed as `eventType: PHYSICAL` with
  anything at all typed into the venue, and then it has coordinates and sails
  past. The reported row did exactly that: "Seattle Gay Virtual Speed Dating on
  Zoom … Join from home", status ACTIVE, venue AND address both the Plus Code
  "JP7Q+33 Mercer Island", city "Seattle" — a street corner on the map for a
  video call, and the sync's Census pass then moved the pin several km by
  geocoding the fabricated address. Measured 2026-09-13 over 2,000 live event
  pages from mapsee.me's own sitemaps: **40 rows say in their own words that
  they are on Zoom and every one is pinned to a street; 35 are online-only and
  ALL 35 came through Meetup** — one commercial speed-dating network reposting
  the same template city by city, into groups that have nothing to do with it (a
  taekwondo group, a calligraphy club, a vegan cookery crew). `looks_online_only`
  in `mapsee_ingest.py` is the predicate; the adapter refuses on it, and
  `mapsee_retire_online_events.py` is the other half for rows already written.

- **THE EXPENSIVE DIRECTION IS THE HYBRID ONE.** The other 5 of those 40 are a
  sangha, a church and a meditation group that genuinely run a room as well as a
  stream, and "Online and In-Person" is a real event at a real address. Refusing
  those would take working congregations off the map to remove a spam network,
  and nothing downstream would ever say so. `_HYBRID_RX` withholds on one clear
  phrase and reads the TITLE as well as the blurb, because one of the five says
  it only in its title.

- **TWO PHRASES WERE DELIBERATELY TAKEN BACK OUT of the online rule, and both
  were in the first draft.** `virtual class`/`virtual session`: a Les Mills
  VIRTUAL class is held in a real studio with the instructor on a screen, and
  OpenActive leisure centres are the biggest single block of rows on the map
  (393 of the 2,000 sampled are `book.everyoneactive.com` alone, with titles
  like "R P M Virtual"). Every other `virtual …` noun fired 0 times across the
  sample, so nothing was lost by dropping the ambiguous two. And `Zoom link`,
  which measured **0 for 2** — both rows carrying it are hybrid. A listing that
  publishes a dial-in usually has somewhere to dial in FROM.

- **A PLUS CODE IS A DROPPED PIN, NOT THE NAME OF A PLACE.** Google Maps offers
  an Open Location Code when you pin somewhere with no address, so it is what
  lands in a venue box filled in by a machine or by somebody with nothing to put
  there — and it renders to the reader as the name of the venue. 6 rows in the
  sample carry one; 5 have it in BOTH the name and the address and all 5 are the
  speed-dating network, and the sixth is a real hike whose venue is "2800 Torrey
  Pines Scenic Dr". `venue_is_only_a_plus_code` therefore demands BOTH halves,
  and that is load-bearing: large parts of the world have no street addressing
  and a Plus Code is the honest ADDRESS there — but the venue is still called
  something. The base-20 alphabet excludes vowels, so the pattern cannot match
  an ordinary word with a plus in it ("Cafe 8+8", "Studio A+").

- **A REFUSAL AT THE BOUNDARY LEAVES EVERYTHING ALREADY WRITTEN EXACTLY WHERE IT
  IS**, and this repo now has three scripts that exist only to say so —
  `mapsee_retire_thin_artwork`, `mapsee_retire_perday_osm` and
  `mapsee_retire_online_events`. Ship the retire pass WITH the ingest rule, share
  one predicate between them so they cannot drift, and hide rather than delete so
  `--unhide` can take it back. The one wrinkle: `hidden_at` is a single column
  several tools set, so `--unhide` here can restore a row that
  `mapsee_prune_cancelled` hid for being cancelled — most of these listings are
  both. It is self-healing (the pruner re-hides within the day), but run
  `--unhide` because you think THIS rule was wrong, not as a general undo.

- **A VENUE BLOCK PINS EVERY COORDLESS EVENT AT ITS VENUE, including the ones
  held somewhere else, and no automatic rule can tell which those are.**
  Measured 2026-09-27 over the Events Calendar sites that carry a `venue`
  block: 183 of them, 7,633 events. 7,042 had no coordinates of their own and
  all took the block's. 2,865 named no venue, 1,974 gave the block's own
  address, 1,374 named only a room or an alias, and the rest gave another
  address. The obvious rule, "not the block's city, so not the block", would
  have been wrong about almost every one of the 336 that differed: Den Haag vs
  's-Gravenhage (91), Etobicoke vs Toronto (87), Vanier vs Ottawa (73), Lurup vs
  Hamburg (30). Outside the US a row the block does not place is DROPPED, since
  Census is the only geocoder at the sync, so that rule would have deleted
  them. The strays that could be identified were a few dozen, most of them
  in two sites: UMFA's Land Art Week trips ("Rozel Point", "Powder Mountain",
  no address) beside 18 rows that say only "UMFA", and a Tampere centre's
  events in Oulu, Kemi and Rovaniemi. How many of the 1,374 room-or-alias rows
  are strays cannot be read from the data. A US stray WITH a street is fixed by the sync anyway, because the
  Census pass re-geocodes every row that has an address. But the block also
  lent its street to events without one, which the Census pass geocoded
  straight back to the block. So `names` on a block is an opt-in: it then
  fills only an event that names no venue or one of those names, and lends
  neither its coordinates nor its street to anything else. Set on UMFA and
  kuurosokeat.fi. Squarespace and JSON-LD have the same fallback and were not
  measured.

- **COMMUNICO PUTS "ONLINE" IN THE BRANCH HALF OF THE LOCATION, and the sync's
  online check never saw it.** A row-level review of 46 library calendars
  (2026-09-28, 36 of them Communico `*.libnet.info` feeds) found online
  sessions written as "Online - Virtual Room", "Virtual - Zoom", "Virtual
  Branch - Virtual Room 3" and "Virtual Library - ...". 101 carried GEO:0;0,
  which the adapter correctly ignores, so it sent the LOCATION to Photon and
  pinned whatever came back: OCLS's 59 went to the Orange County centroid and
  a shoe shop, PGCMLS's 34 to a schools office, HEPL's 4 to a bank. 114 more
  carried the owning branch's GEO and were pinned at the branch (Miami-Dade
  38, Jacksonville 27). `is_virtual` in the sync reads a venue made ONLY of
  placeholder words, so "Virtual - Virtual Room - Adult Programming" passed
  it. `ONLINE_LOC_RX` in `mapsee_ingest_ics.py` now skips such a row before
  GEO is read, and counts it on the feed's line. It matches the room half too
  ("Westlake Porter Public Library - Online"). Look-alikes stay:
  "Virtual Reality Lab - Room 2", "Online Learning Center, 5 Elm St". Over the
  837-feed corpus of 2026-09-27 it matches 315 of 70,904 ics rows: 28
  distinct strings, every one of them plainly online. The same
  review found Kent County's LOCATION reaching Photon with a literal `&nbsp;`,
  because only `&amp;` was unescaped. It found "Offsite - Offsite" and "In the
  Community -" guessed onto a post office and a community centre: they are
  now placeholders, and "In the Community - Lincoln Park" still geocodes.

- **AN iCALENDAR FEED THAT NAMES NO CHARSET IS UTF-8, and `resp.text` read it
  as ISO-8859-1.** requests gives a `text/*` body without a charset HTTP/1.1's
  default, and RFC 5545 says an iCalendar stream's default is UTF-8.
  OpenAgenda serves a bare `text/calendar`, so every accented character of its
  57 feeds became two (the "é" of "Numériques" arrived as U+00C3 U+00A9), on
  the map and in the fingerprint. In the 2026-09-28 corpus that was 3,692
  listings in 58 feeds; the 58th, wina-gent.be, garbled only descriptions.
  `_decode_ics` now decodes the octets as UTF-8 after unfolding them (a fold
  may split a character) and keeps `resp.text` for a declared charset or a
  body that is not UTF-8. Replayed over 13 of the feeds, fetched once each: of
  3,031 records the old reader built, 2,708 had a garbled title or venue and
  none do now. Changing the text changes the identity, so the adapter also
  hashes each event as the old reader did (the same parser over the Latin-1
  reading) into `legacy_fingerprints`, and 3,030 of the 3,031 old identities
  are recovered that way. The one it misses is "Point Information Nantes
  Solidaire : ANNULÉ", which the fixed reader recognises as a cancellation and
  refuses. None of these feeds sends an ETag or Last-Modified, so none was ever
  in `ics_feed_cache.json`; any feed that was is fetched afresh once
  (`FEED_CACHE_VERSION`).
  CORRECTION, measured 2026-10-05: the 3,692 were the review corpus, read
  locally, not the map. The 57 OpenAgenda feeds landed 2026-09-27 22:07Z
  (6d32217) and the ICS rotation first reached them in run 107 (2026-10-03),
  after the fix (0923c1f, 2026-09-29 10:54Z), so no garbled copy of theirs
  was ever written. Runs 107 and 108 printed no `Legacy re-key:` line, because
  none of the 10,715 legacy keys in run 108's store is in the table (20 of 20
  sampled: clean key present, legacy key absent). The re-key has done work once:
  run 102 (2026-09-29), 7 rows found, 7 moved, 0 held. A silent re-key is
  therefore not a failure by itself; it prints only when a legacy key is found.

- **A GOOGLE CALENDAR READ THROUGH THE CALENDAR API HAS TO PARSE LIKE ITS
  EXPORT, OR EVERY ROW MOVES.** calendar.google.com/robots.txt refuses the
  iCal export (`curation-and-discovery.md`), so with GOOGLE_CALENDAR_API_KEY set
  `mapsee_gcal.py` reads a Google calendar through the Calendar API v3.
  www.googleapis.com serves no robots.txt (a 404). It then writes the events
  back as VCALENDAR text for this adapter. Measured 2026-09-30: an unkeyed call
  answers 403 "Method doesn't allow unregistered callers ... Please use API Key
  or other form of API consumer identity". A fake key in the `X-Goog-Api-Key`
  header turns that into 400 "API key not valid", so the header is read and the
  key never has to be in a URL. Identity was the risk. The fingerprint's date
  is whatever `_parse_dt` reads off DTSTART, and for a `Z` time that is the UTC
  date: a 9:30pm show in Edmonton (03:30Z) is filed under the next day. The
  rows the export made from 7 Google calendars in production (2026-09-29) were
  221 of 227 timed in UTC, 2 in a local zone and 4 all-day. Their UIDs were the
  export's (`...@google.com`, or `CSVConvert...` for imported events), which
  the API returns as `iCalUID`. So the text writes a one-off event in UTC with
  its iCalUID, and a series in its own zone. `test_gcal.py` runs the same
  events through `ingest_ics` both ways, and every export row comes back under
  its fingerprint. What changes is series: this parser ignores RRULE, so the
  export gave a series only its first occurrence. The API expands it
  (`singleEvents=true`), and each instance needs a UID of its own
  (`<iCalUID>/<originalStartTime>`), because EventStore re-keys a (source,
  source_id) that returns with a new fingerprint and a shared UID leaves only
  the last instance. 2 of the 30 configured Google calendars (Richmond Yacht
  Club, Edsvikens Tennisklubb) hold a secret `private-...` address. The API
  cannot open a private calendar with a key, so those two log NOT READ.
  Measured with the real key (`smoke-gcal.yml`, 2026-09-30): 28 of 30 read.
  Of the 224 still-upcoming rows the export had made from 7 of them, 223 came
  back under the same fingerprint. The one that did not is a screening no
  longer in the theatre's calendar: Garneau's "NAZA" had four, and the other
  three matched, including the one whose UTC date is the next day. Reading 400
  days ahead kept 949 rows, 616 of them series instances the export could
  never give. That is why the window is now 180 days (`DAYS_AHEAD`), the
  catalog's usual one, with `within_days` per source. Re-run at 180 days: 614
  rows, 315 from a series. 195 of the 196 production rows inside the window
  matched (the same screening missing). The 28 beyond it, yacht races as far
  out as August 2027, are not re-read. An import cannot delete, so they stay
  as they are, and come back under the same fingerprint once inside the
  window. Nine calendars keep
  nothing because their events carry no LOCATION (Betlehem 314 VEVENTs,
  Mercedarias 283, St. Herman's 246, Lasswade Archery 154). A `venue` block
  like Montlake's would pin them. That is a curation decision, not a reader
  bug.

- **MODERN EVENTS CALENDAR'S `"price": "0"` IS AN EMPTY COST FIELD, NOT A FREE EVENT.** MEC copies the event's cost field into `offers.price`. For an empty field the Pro build (7.36) writes "0" and the Lite source (`features/schema.php`) writes "".
  - Measured 2026-10-04 on 26 MEC calendars: 39 of 39 event pages whose block says "0" print no cost line. All 8 with a cost filled in print it.
  - On 20 configured listings, 188 of 388 upcoming events (224 of 455 listed, 11 of 19 sites) carried the zero. `normalize_admission_facts` read every one as free, giving "Free to attend.", then offer:free from 0227 and isAccessibleForFree on /e/<id>. Whitehorn's "$10 drop-ins" yoga was one of them.
  - `_mec_unset_price` drops a bare zero on any page matching `modern-events-calendar|mec-event`. The row then carries `source_details` `{}`, not None, so the sync writes NULL over a stored free claim.
  - Typed text ("Free", "kostenfrei") stays as written, and the admission reader treats it as unknown.
  - MEC's own printed "Free" (`<dd class="mec-events-event-cost">`, from `render_price()` on a zero) is believed, but only on an event page holding a single Event. It appeared on 0 of 60 sampled zero-price pages.
  - `python test_ingest_jsonld.py`.
- **MODERN EVENTS CALENDAR PRINTS THE WALL CLOCK AS IF IT WERE UTC.** MEC stores an occurrence as the local wall clock read as UTC, and its own links show it: Haus Steinstraße's `&time=1791576000` is 20:00Z for a 20:00 show. The JSON-LD prints that instant in the site's offset, here `22:00:00+02:00`.
  - Measured 2026-10-04 on 15 event pages from 9 MEC sites: 14 were late by exactly the site's offset.
    - Whitehorn prints "6:45 pm" next to a block saying 12:45-06:00.
    - Ateliertheater prints 19:30 next to 21:30+02:00 before 25 Oct and 20:30+01:00 after, so the error follows DST.
    - Basler Papiermühle's site is set to UTC, so Basel saw everything 2 h late.
    - The 15th page matched only because the UK was at +00:00.
  - `_mec_wall_clock` hands the sync the naive UTC wall clock before `to_event`, and the sync localises it from the venue. This happens before the date is taken, so the fingerprint uses the corrected date: a block saying `2026-10-24T00:00+02:00` is the 23rd's night, as its `?occurrence=2026-10-23` url says.
  - Lite writes bare dates, which pass through untouched.
  - Live after the fix: 0 of 118 timed candidate rows keep an offset, and every one checked against its page matches.
- **ONE URL WITH SEVERAL DATES WAS ONE ROW.** `EventStore.upsert` looks a row up by source_id before the fingerprint. The Florrie gives every Tuesday's yoga the same url with no `?occurrence=`, so each later date re-keyed the first row and kept the first date's time. Live 2026-10-04: "kept 91 events" into a store holding 21.
  - In the 20-listing sample, 127 of 417 upcoming inline blocks share an id with another date.
  - `_shared_urls` appends `#<date>` only to an id that the same page shows with more than one date, on every JSON-LD site. The fingerprint (external_id) never involved source_id, so DB identity is unchanged.
  - After the fix: 89 kept, 89 stored, 0 re-keyed.

- **THE TRIBE ADAPTER TAKES `skip_title` NOW, AND A `website` WITH NO SCHEME
  IS NO LINK.** Haydon Wick Parish Council (2026-10-04) files "Planning &
  Highways Meeting", "Finance & Policy Meeting" and three more committees beside
  its memory café. `CIVIC_TITLE_RX` knows none of those phrasings, and
  `include_categories` would also drop the 6 Companions Café rows, which carry
  no category. So tribe compiles `skip_title` the way ics and jsonld do
  (case-insensitive search; an invalid pattern raises before any request) and
  counts what it drops on the log line; `\bMeeting$` takes the council 56 -> 50.
  Kuldiga's library uses it for a recurring closure notice. The event link was
  `website or url`, and `website` is free text: 7 of BCUT Timisoara's 8 rows
  said `www.bcut.ro`, and 26 of Trekanten's said `www.makerspace0220.dk`, a
  typo for 9220. A `website` without `http(s)://` now falls back to the
  event's own page. `test_ingest_tribe.py` pins both.

- **A SQUARESPACE EXCERPT CARRIES ITS STYLE BLOCK, AND A ZOOM TALK TAKES A VENUE BLOCK'S PIN.** In the community-centre seed round's dry run (2026-10-05), 36 of 63 Squarespace rows on 3 of 4 sites ended in '#block-<hex> { --tweak-text-block-padding ... mix-blend-mode ... }', because `_clean` stripped the tags and kept what was inside `<style>`. It now drops style, script and noscript elements whole, and a live re-run of Lendrum and Valley Gardens has 0 of 25 rows with CSS. On The Events Calendar, Peninsula JCC's 'Let's Talk About It: Virtual Discussion Group' (a Zoom link, 18 of 222 rows) named no venue, so the config's venue block pinned every one at the J. `mapsee_ingest_tribe.online_with_no_place` now refuses a row that `looks_online_only` and names no street of its own (or a place called Online or Zoom): 18 refused live. A 'Hybrid – PJCC Conference Room A & Virtual' class and rows naming the J's street stay. Rows already stored are `mapsee_retire_online_events.py`'s to take off.

- **A COMMUNITY HALL'S iCAL CAN BE ITS BOOKING DIARY.** Cloverdale Community League (Edmonton, Events Manager) writes wall-clock times as DTSTART...Z, so every timed row was 6-7 h early. ics `utc_is_wall_clock` (14dedd8) fixes that: 09:30 Gentle Yoga, 20:00 Hatha. But 7 of its 32 rows in 90 days are the hall's bookings, not events: 'Celebration of Life 26--34', 'Cloverdale Resident rental 26-28', 'Case -Bob Zukerman', two polling station days and 4 Sportball (a commercial kids' programme), read live 2026-10-05. A title filter would catch these seven and not the next family's booking, so the feed is held and not merged.

- **`limit` IS COUNTED IN WALK ORDER, SO THE ICS ADAPTER NOW WALKS SOONEST FIRST (2026-10-10).** Capitol Heights, MD's CivicPlus feed lists 790 VEVENTs newest first, from 2034-11-27 down to tomorrow. With `limit` 100 the adapter kept 78 'Grocery Giveaway' rows dated 2032-2034 and 0 in the next 90 days; the first in-window VEVENT sat at index 750.
  - `verify` passed it, because those far-future rows count as future.
  - `ingest_ics` now orders VEVENTs by DTSTART before the loop. The legacy reading is permuted the same way, since it is paired with the events index for index.
  - `test_ingest_ics.py` holds a newest-first case.

- **NPS PAGED WITH `start`, WHICH /events DOES NOT HAVE, SO EVERY STATE WAS ITS
  FIRST PAGE (2026-10-11).** The swagger lists only pageSize and pageNumber;
  start=0 and start=50 returned byte-identical Virginia pages, so the adapter
  read 50 of Virginia's 254 events and upserted them 6 or 7 times (the
  2026-10-08 log's "VA 903" was page 1's 129 occurrences 7 times over).
  pageSize=500 returns 50 rows and echoes `"pagesize": "50"`, so the end test
  reads the ECHOED size. The sweep was 23 states; it is now all 50, DC, PR, VI,
  GU, AS and MP. 30 of Virginia's first 100 events have no lat/lon: 21 name a
  visitor centre of their park, which is the place. A park's own point is NOT
  bounded by the 5 km spread of its known places, which is a lower bound on the
  park's size: Civil War Defenses of Washington's four located events sat
  within 9 m of one cemetery, so a Shepherd Parkway clean-up would have taken a
  point 9 to 14 km off. The order is a named visitor centre; else a US street
  in the location, sent to the sync with no point (12 of 47 distinct locations,
  no false reads; Census matched 11); else the park point only when the
  location is empty or names the park and the 5 km test passes; else left out.
  `dates` ignores exclusions (13 of 13 future EXDATEs listed), so the called-off
  days are tombstoned. The key allows 1,000 requests an hour: a 429 or 403 ends
  the run, as do X-RateLimit-Remaining 20 and --max-requests 900.
  `python test_ingest_nps.py`.

- **LOCALIST READ TEN PAGES, WHATEVER THE CALENDAR HELD, AND SAID "KEPT" AS IF
  THAT WERE ALL OF IT.** `range(1, 11)` at pp=100: one pp=1 request per tenant
  on 2026-10-11 found 18 of 56 tenants above 1,000 occurrence wraps, 10,274
  unread. events.in.gov held 3,099 over 31 pages and page 10 ended on
  2026-10-26, so no Indiana state-park hike after that morning ever arrived.
  `distinct=true` makes one wrap per event (48,710 wraps became 25,285 events,
  515 pages became 281; the old and new walks stored 11,246 common rows
  identical field for field). `max_pages` per source (default 20; twelve
  tenants carry 25 to 50, the busiest past 90 days x 1.25, with `measured_*`
  beside them), 1 s between pages (the Crawl-delay in 57 of 57 robots.txt), and
  a failed page keeps the pages before it (UGA's page 9 timed out; 583 rows
  survived). Live, all 57 tenants: 404 pages, 2,082 s and 11,437 kept became 280
  pages, 1,466 s and 12,933 kept. Read to its end, a STATE calendar brings its
  town halls (Indiana's titles went 69 -> 151 town-hall rows beside 65 -> 95
  hikes), so events.in.gov is `civic:state` and gets the ics/tribe town-hall
  gate (154 wraps refused, all 95 hikes kept), and NC DNCR a `skip_title` for
  its 11 'Public Meetings'. Localist's `free` flag (14% of 25,197 events) and
  `ticket_cost` are still not read. `python test_ingest_localist.py`.

- **THE WALK ADAPTERS: A DATE IS A DAY, AND "FREE" IS WORDED FOR 0227
  (2026-10-11/12).** Luminate's `event_date` is a day and its clock is noise
  (San Diego 00:00:00.568 for an 8:00 AM walk), so a row is all-day. December
  31 is the charities' fiscal placeholder (189 of 1,055 Relay, 36 of 175 Making
  Strides records), while AVA's 5 Dec 31 rows are real New Year's Eve walks.
  AVA is mostly not free: 35 of 122 event pages state a walker fee ($4 on 33)
  and 4 more carry an "additional fee" notice with no amount. "Free to walk."
  and "Free to register." match none of ../mapsee 0227's free patterns (0 rows
  tagged); "Free to join" does (AVA 1 of 119, Luminate 253 of 435: every
  Alzheimer's row and 14 Komen MORE THAN PINK walks). A club's hotel "reduced
  rate" was tagged discount until lodging and parking price prose was kept out.
  `offers_0227.py` is 0227's predicate copied verbatim, with a drift check
  against ../mapsee when it sits beside the checkout. A session-wide
  `Accept: application/json` made both RallyBound hosts answer /robots.txt
  with 406, which RFC 9309 reads as "no rules", and kidneywalk.org's Cloudflare
  edge cached it for 4 hours: only the API request may ask for JSON.
  `python test_ingest_ava.py`, `test_ingest_rallybound.py`, `test_ingest_luminate.py`.

- **A PUBLISHER'S OWN "FREE" NEVER REACHED THE FREE TAG, BECAUSE 0227 READS
  ONLY WORDS (2026-10-12).** Localist carries `free` and `ticket_cost`, NPS
  `isfree` and `feeinfo`, and neither adapter wrote a word of them, so
  /c/<city>/free could not show a free hike unless its blurb happened to say
  so. Localist, all 57 tenants (25,197 events): 3,592 flagged free, and 133 of
  them say otherwise in their own fields, every one read: 60 price
  `ticket_cost` ("Admission Cost $15 Student Cost FREE"), 31 name who it is
  free FOR ("Free for students and Rec Sports members"), 42 say it in the blurb
  (a fee, "day use fees may apply", "available only to University of
  Rochester Employees"). So the flag is right 3,461 times in 3,592 (96.4%).
  `cost_line()` leads the description with "🎟 Free to attend." only for a
  flag nothing contradicts, says a price as its AMOUNTS with "(not free)"
  (0227's FREE_NEG veto; quoting the field whole carried 13 discount and 2
  pwyw tags in), and names an audience as restricted. Replayed through
  to_row, 12,547 rows went from 884 tagged free to 2,980 (2,135 gained, 39
  lost: priced or restricted rows whose prose had said free), and no other tag
  moved. NPS, Virginia's first 100: 95 isfree, 5 of them still need the
  park's $20 entrance or a pass (Harpers Ferry, Great Falls), and those lead
  with a line whose "isn't free" vetoes the tag; the 78 with a day in 90 days
  went from 4 tagged free to 69. Both lines lead, ahead of the sync's
  800-character cut, and no fingerprint moved; stored rows take them on the
  Thursday refresh of the extra sources. `python test_ingest_localist.py`,
  `python test_ingest_nps.py` (13 and 25 checks fail with the change reverted).

- **A CENTRE CALENDAR'S LOCATION THAT NAMES THE CENTRE LANDS ON THE CENTRE'S
  OWN POINT (2026-10-12).** A `venue` block used to pin only VEVENTs with
  neither LOCATION nor GEO; a LOCATION naming the venue went to Photon and
  reached the OSM listing's 4-decimal key only by luck, and 0 of 172 Google
  calendars used location_overrides. `mapsee_ingest_ics._names_venue` pins a
  LOCATION when one part names the venue (its name or `aliases`, generic words
  such as community/centre/hall ignored, a kind word such as library/park/church
  meaning another place unless the venue's own name carries it) or carries the
  `street_hint` house number and street; never when another house number is
  written, when a part says Out of Building / Offsite / Online, or when the
  publisher's GEO is more than 100 m off. A pinned row keeps the feed's LOCATION
  as its place name. Against the 479 hand-written overrides on 112 venue sources
  it names 464 of 474 at-venue strings and 1 of 5 elsewhere ones (whose exact
  override is read first). Replaying 127 of 128 non-Google venue feeds (18,201
  VEVENTs) moved 229 rows, all onto their own venue, and lost 0. A pin meant to
  link to an OSM listing must be the LIVE listing's lat/lon with no street
  address: Polish Home's Postpass centroid 47.616949 rounds to 47.6169 while the
  listing is drawn at 47.6169525 (47.6170). Polish Home (way/229910960, its
  Pretty Google Calendar's "gcal" id; the page's own key never read) and the
  four 2026-10-11 Seattle Google calendars carry `pin_unnamed: false` until
  smoke-gcal --show (it now lists every distinct LOCATION, labelled the way the
  adapter places it) shows their bare titles are the venue's own programme: of
  the 7 older Google venue blocks, Lasswade's 56 and Betlehem's 53 bare events
  turned out to be elsewhere. The Urban League feed was misfiled as Rainier Beach
  Community Center (0 of its 30 VEVENTs are there). `python
  test_ics_venue_location.py`.

- **COMMUNICO'S FEED IGNORES ITS OWN `days` FILTER, SO THE 500 CAP IS SPENT ON
  WHATEVER COMES BACK.** 2026-10-23: per-location `/feeds?data=` exports return
  rows through 2030 (Palisades: 168 'Friends Book Sale' rows), and DC Public
  Library's all-branch feed reached 17 days. Eight feeds filtered by location
  id (ids from `api.communico.co/v1/<tenant>/locations`, which answers;
  `/ages` answers 405) kept 2,438 rows where one feed kept 500. A location
  record can carry GEO 0;0 (Lamond-Riggs, 66 rows), which `location_overrides`
  fixes.

- **A FEED THAT REUSES ONE UID FOR A WHOLE SERIES LOSES ALL BUT ONE DATE.**
  Repair Cafe Toronto's iCal puts 9 dates under one UID with no RECURRENCE-ID;
  the store keys rows on the UID, so 31 kept VEVENTs became 18 rows
  (2026-10-23). Not proposed until the adapter keys a repeated UID by its date.

- **TWO GANCIO CONFIGS CAN BE ONE CALENDAR, AND THE ADAPTER COUNTS IT TWICE.**
  rheinmain.social and fomo.rheinmain.social both redirect to
  events.rheinmain.social: 145 of 145 title+start pairs identical on
  2026-10-23, written under two source_ids because rows are keyed on
  `base_url`. One retired 2026-10-24. Follow a candidate's redirect before
  merging it.

- **SPOTIFY RESOLVED 0 ARTISTS IN 24 OF 24 SYNCS, SO IT ASKS ONLY A NAMED
  PERFORMER AND STOPS WHEN NOTHING ANSWERS.** Spotify enrichment asks only
  about lineup[0], never a title. On 2026-10-23, 24 of 24 syncs resolved 0
  artists. The Meetup job meanwhile grew the cache from 2,908 to 5,728 names,
  all of them event titles, at 468-580 s per sync. SpotifyResolver stops after
  25 non-200 answers in a row or 200 lookups without a hit. It caches only a
  hit or a dated 200-miss (30 days), never the old '' entries written after a
  403/429.

- **A MEETUP VENUE THAT IS ONLY THE CITY, ON A CITY'S OWN POINT, IS NOT
  IMPORTED, WHICHEVER SWEEP MEETS IT (2026-10-23).** Live over 5,880 rows near
  12 metro centres, 24 Meetup rows named for their city (or TBA, "wird noch
  bekannt gegeben") sat on Meetup's point for that city: Berlin 52.52,13.405
  x6, Paris x5, Melbourne x4 (3 of them hikes 40 min to 2 h out), Mexico City
  x3, London x2, New York x2 and Amsterdam x2. The name alone is not the test.
  5 rows named for their city carry a pin of their own and are kept, and so is
  "TBD - Chicago" at 703 m out. What marks the bare city is a point within 1
  km of a centre we sweep (Meetup's Paris point is 121 m from ours). The pin
  is checked against EVERY centre, the 261 in metros_us.txt plus
  metros_global.json (`sweep_centres`), not only the centre whose sweep found
  it. All the legs write one meetup_events.json, and 24 of the 261 centres lie
  inside another centre's radius. Amsterdam is 34 km from Utrecht's 25 mi
  sweep, and Baltimore and Richmond are inside DC's 100 mi sweep, so a check
  against the asking centre alone let a neighbour's sweep import a row its own
  sweep had refused. The nearest two centres are 20.3 km apart, so 1 km never
  reaches the wrong city. The name is read first, so only matching rows pay
  for the 261 distance checks. A city that is nobody's centre is not caught. A
  CANCELLED row on a city point still goes to store.cancel: the 24 rows stored
  before the refusal stay on the map until their dates pass, and a
  cancellation is the only thing that removes them early. `python
  test_ingest_meetup.py`.

- **A LOCATION THAT IS ONLY THE CALL SOFTWARE IS AN ONLINE SESSION, BUT A ZOOM
  ROOM IS A DOG GYM.** A LOCATION that is only the call software ("On Zoom",
  "Teams", "Online (Zoom)", "Zoom (see registration link)") is an online
  session (ONLINE_LOC_RX in mapsee_ingest_ics, 2026-10-23). In a sample of
  5,880 place names, the old branches matched 0 of the 10 call-only names and
  the new ones match 9, with 0 false positives; 8 of them were UW ics rows
  pinned at the campus geocode. The tenth, a Meetup venue "ZOOM ROOM", is left
  out on purpose: Zoom Room is a US chain of dog-agility gyms, so "room" is
  not a suffix. The pattern stops NEW rows only: the stored live ones need a
  place_name backfill, which does not exist yet.

- **A NATUURWERKDAG TITLE CAN NAME ANOTHER DAY THAN ITS CARD (2026-10-24).**
  The finder's date filter offers only the two Natuurwerkdag days (Friday 6
  and Saturday 7 November 2026), so an organiser whose job is on another day
  says so in the title: card 13751 "Kom 'n weekje eerder helpen op zaterdag 31
  oktober @ ENCI-groeve" and 23783 "Zaterdag 31 okt.: ..." are both dated
  Friday 6 November, and the first build wrote 13751 on the 6th, a week after
  the work. `title_names_another_day` refuses a title whose named weekdays
  (also inside a word: "Vrijdagmiddag") leave out the card's own day, or whose
  named day and month ("31 okt.", "31 oktober") are not the card's. It refuses
  exactly those 2 of 530, and keeps the other 31 titles that name a day, among
  them "op vrijdagmiddag en zaterdagochtend" on a Friday card. Nothing is
  re-dated. `python test_ingest_natuurwerkdag.py`.

- **A NATUURWERKDAG JOB CAN BE CLOSED TO THE PUBLIC, AND THE FINDER DOES NOT
  SAY SO (2026-10-24).** The Friday Junior programme is for primary-school
  classes (/natuurwerkdag-junior/). 1 of 86 job pages read says "Dit is een
  besloten klus voor schoolklassen" (Natuurpark Overstegen), and 2 of 530
  titles name "Natuurwerkdag Junior". `_CLOSED` needs the noun ("besloten
  klus", "alleen voor schoolklassen/leerlingen"), because real pages say "we
  hebben besloten ...", "Alleen voor grote klussen wordt een loonwerker
  ingeschakeld" and "je staat er niet alleen voor". It found 0 false positives
  on 86 pages. A closed job is refused and NOT mark_seen: mark_seen is for a
  reason that is ours, and a row the listing wrote before the page was read
  (the live scratch run kept 514 records while run 2 kept 513) must leave by
  --retire-absent. A Junior title is never written from the listing alone; it
  is held, and seen, until its page is read.

- **A DEFAULT-PIN GUARD MUST COUNT PER DAY, AND A GUARD TESTED ONLY AS A PURE
  FUNCTION IS NOT TESTED (2026-10-24).** On the Natuurwerkdag finder, 15 of
  501 points carry 2 different titles. 12 of them are one site's Friday and
  Saturday jobs under two titles ("... (vrijdag)" / "... (zaterdag)"), and the
  most on one day is 2 (3 points: a morning and an afternoon session, two jobs
  of one farm, and Polsbroek's probable re-posting 16015/22472, which stays
  two rows). The first build said "measured max 1" and set 2, which left no
  headroom. `crowded_points` now counts per point per day, with
  max_titles_per_point 3. Mutation testing on the first build's test: deleting
  the loop that writes stale-but-uncapped cached pages, ignoring province
  outliers, ignoring crowding, accepting an unreadable clock, or skipping the
  cache-agreement check under a deadline each left all 113 checks green. The
  loop matters most on day 8, when the first run's ~523 reads all come due at
  once: without it ~460 rows go unwritten, and --retire-absent would trip its
  breaker. Every guard is now a fixture card run through read_site
  (fixtures/natuurwerkdag/listing-guards.html), and 14 mutations each turn the
  test red.

- **KČT (kct.cz): A START THAT SAYS HOW TO GET THERE IS NOT A PLACE NAME, AND
  A SEASON IS NOT AN OCCASION (2026-10-24).** 86 of the 408 start/finish texts
  on 237 event pages are "hvězdicově", "individuální", "libovolné ...", "dle
  propozic", "z místa bydliště" or carry no capital letter ("rozhledna").
  Copied as venue_name they became the map label and fed the fingerprint on 11
  rows. mapsee_ingest_kct.py names a start pin with such a start after its
  finish (the Cimburk ruin its pin is at), or leaves it unnamed (9 rows), and
  keys an unnamed row's fingerprint on the district. Two pages ran 210 and 214
  days ("Jarní Vysočinou": Start 18. 8. 2026, Cíl 20. 3. 2027, a slip for 20
  March); EventStore only trims spans over 400 days, so they would show as on
  now until spring. Rows over 7 days are refused: 233 of 237 run 0-3 days, and
  1,047 of 1,056 future list rows run 7 or fewer. `python test_ingest_kct.py`.

- **A TRIBE SITE'S LINE NOW SAYS HOW LONG IT TOOK, WHERE A DEADLINE CUT IT,
  AND A PAGE IT COULD NOT READ.** Every `[tribe] <site>: kept N events ...`
  line, and every FAILED line, ends with " in N.Ns", flushed as it happens, so
  the slow sources can be named from the log. On 10-21 one 8 KB log flush
  covered 117.7 min and 54 ICS sources, and nothing in it could say which
  source took the time. A site the step deadline stops between pages says
  "(stopped at the deadline before page N)" and keeps the rows it already
  read. Now that a site's events go back to main instead of being upserted as
  they come, an exception on page 2+ (a `total_pages` of "3 pages", a body
  that is JSON null or a list) is caught per page and logged "pN unreadable
  page": before that catch the "3 pages" case kept 0 of its 3 rows under a
  FAILED line, where the upsert-as-you-go adapter had kept all 3.

- **A SITEMAP OF 1,866 SESSION PAGES IS READ ONCE PER LASTMOD, AND LASTMOD IS
  NOT THE DATE (repair-cafe.ch, 2026-10-24).** Every Swiss repair café posts
  one WordPress `repairevent` page per session. WP REST carries no date (acf:
  []), and there is no Event JSON-LD or iCal. The "Nächste" listing links the
  café, not the session, and its ?paged=2 returns page 1 again. Yoast's two
  repairevent sitemaps list 1,866 URLs. Lastmod is when a post was edited: GZ
  Loogarten created a series on 2025-10-24 that runs to 2027-01-27 (15 months
  later), and a bulk re-save on 2025-09-01 touched 360 old posts.
  `mapsee_ingest_repaircafe_ch.py` keeps a cursor. A page is fetched once per
  lastmod, newest first, and never when it was last modified over 18 months
  ago (590 URLs). Upcoming sessions are rebuilt from the cursor every run.
  Reading all 1,276 other pages took five runs and gave 218 sessions inside
  180 days: 216 placed, and 176 of the café map's 199 next dates written. A
  warm run costs 7 requests and 0.3 min. mapsee_prune_cancelled's daily full
  sweep re-reads 180 of those rows' pages, so the sweep, not the adapter, is
  most of the load on the host. A parser change must bump PARSER_VERSION,
  which re-reads only the upcoming pages. `python
  test_ingest_repaircafe_ch.py`.

- **THE JSON-LD ADAPTER NOW READS ROBOTS.TXT AND KEEPS ITS CRAWL-DELAY
  (2026-10-25); THIS REPLACES 'THE JSON-LD ADAPTER HAS NO CRAWL-DELAY'.** Of
  the 835 configured sites (692 hosts), 31 were on a host asking 2-150 s (2-3
  s: 8, 10 s: 12, 20-30 s: 10, 150 s: 1) and were read at about 1 s. Each
  host's robots.txt is now read once a run (robots_txt.Robots). A request
  waits max(1 s, the config's `crawl_delay`, the file's Crawl-delay) after
  that host's last answer, across sites. Costs and savings: 1,202 s a full
  pass (206 event pages on 12 listings); the old 1 s sleep after every site's
  last page is gone. A wait over 30 s is not slept and that page is not asked,
  and the robots.txt read counts as the host's first request (d812b3b): GRAAP
  asks 150 s, so it is not asked at all, where it was read at 1 s; Askim's
  first page waits 10 s after its robots.txt. A challenged robots.txt asks
  nothing, and a request that raises still stamps its host. A wait that would
  end past the deadline is not started. What robots.txt refuses is not asked:
  0 listings are disallowed today; 16 sit behind an unreadable or challenged
  file, and only lafontana.org's listing would have loaded. A host answering
  429 is asked nothing more that run. Askim Kulturhus dry run: 49 of 52 pages
  in 547 s. `python test_ingest_jsonld.py`.

- **TARTU KULTUURIAKEN'S OCCURRENCE PAGES ALL CARRY THE EVENT'S ONE DATE, NOT
  THEIR OWN (2026-10-25).** Its 'Kõik' listing (?starting_time=5) links 1,206
  occurrences (?event=<id>) of 692 events. In a 300-page run, 29 events had
  several pages, and every page of each gave the same startDate as the bare
  /et/syndmus/<slug> page. Lammas Shaun's five showings (25 Oct to 8 Nov) all
  say 8 Nov 13:00. Oscar & Roosamamma's seven upcoming showings all say 23
  Oct, so it is dropped as past (37 of 299 events go that way). Keying by the
  occurrence page buys nothing, so a config would capture the slug and read
  each event once (url_template), one row per event at its JSON-LD date. Tartu
  is held until its rows can be placed with a town check
  (geocoding-and-addresses.md). The other showings exist only in the listing's
  cards, which carry no JSON-LD.

- **GALAXY DIGITAL ("GET CONNECTED") PORTALS: THE LISTING'S DATE TEXT DECIDES
  WHAT IS READ, A CORNER NEEDS A MEASURED PIN, AND NOBODY'S CONTACT IS COPIED
  (2026-10-25).** One template per host: /need/ (12 needs a page; a table on
  Portland, a card grid elsewhere) and /need/detail/?need_id=N (a Location
  table, plus a Shifts table with "N of M" open spots, or "Happens On" with a
  free-text clock).
  - Standing roles are refused unread: 0 of 7 "Flexible" pages and 0 of 5
    ranged pages had a dated shift, and 44 of WWU's first 60 needs say "Is
    Ongoing". Every other page is re-read each run because spots fill.
  - Live: 92 requests, 1.7 min, 98 shifts on 3 portals, two runs with the same
    98 fingerprints.
  - Refused needs: 12 of Portland's 48 pages require a background check (SUN
    Community Schools clubs); the 13th SUN club needs `skip_programs`; 7 have
    no Location.
  - Refused shifts: 6 of 723 shift rows are a "12:00am to 3:00am" placeholder;
    5 shifts full.
  - Placement: intersections, trails and address ranges get no answer from
    Census, and Photon put "NE Sacramento St and NE 66th Ave, Portland" at a
    restaurant on NE 49th. So 8 Portland Locations are pinned in the config,
    keyed by exact Location text and measured by Census corner addresses and
    OSM extents. 2 stay refused (Holman ln; N Lombard and N Bruce). Census
    matched 39 of the 40 street addresses.
  - People: 72 contact sentences were dropped on 59 of 80 pages. Two traps:
    Olympia's editor wraps "please call\n360-..." inside one <p>, so a source
    newline must be a space or "please call" survives; and "please reach out
    to <First> <Last> by phone or email" has neither an address nor a number.
  - Program vs Agency: a city portal's "Program" block is a programme ("Nature
    Patches"), so the promoter is the department; a volunteer centre's
    "Agency" block is the organiser.
  - Absence is judged only on a read that finished (review, 2026-10-25): a
    portal is `mark_complete`d only when every listing page and every need
    page read, and every shift line parsed. The fixture's "Thu Nov 18, 2026"
    (a Wednesday) is a shift line the adapter cannot read, so that read is not
    complete and --retire-absent takes nothing off; a later listing page
    holding no need is a gap, not the end of the list. A pinned need refused
    today is `seen` under the key its row was written with (the override's
    venue, "Rose City Bluff"), not the page's Location text. "Contact Jane Doe
    at the front desk." is a named contact. Each check fails on the previous
    adapter. `python test_ingest_galaxydigital.py`.

- **RULE-EXPANDED CIVIC CALENDARS WROTE 7,574 ROWS MORE THAN A YEAR OUT; THE
  ICS ADAPTER NOW KEEPS 365 DAYS (2026-10-27).** The 10-26 ics store held
  7,574 of its 134,814 rows starting more than 365 days after the run, from
  224 sources. Examples: Roeland Park 293 of 300 (out to 2069), Hinesville 288
  of 300 (2051), St. Peters 279 of 300 (2098), Burlington 158 of 164 (2124).
  There were 803 distinct titles, led by 'Water Bill Due Date' x288 and
  'Farmer's Market' x236. All 22 festival- or fair-like titles among them were
  rule repeats, not festivals announced a year ahead. The cap is HORIZON_DAYS
  = 365, or the source's own within_days. It is checked after the past check
  and before any geocode, so a far row never takes a near row's `limit` slot.
  A STATUS:CANCELLED VEVENT beyond the horizon still tombstones. The only
  within_days in ics_sources.json was Santa Rosa's 90, which until now reached
  only the Calendar API path. It is honoured now (3 rows, none past 90 days).
  Test fixtures dated 2099 so they 'stay upcoming' are refused by the horizon:
  test_ingest_ics, test_feed_budgets and test_event_details lift
  ICS.HORIZON_DAYS, and the horizon's own cases use dates counted from today.

- **MOBILIZON ANSWERS LATEST START FIRST, SO ITS SEVEN BIGGEST INSTANCES GAVE
  0 ROWS WITHIN 90 DAYS; THE ADAPTER ASKS FOR START_TIME_ASC AND WALKS THREE
  OF THEM DEEPER (2026-11-08).** Without sortBy, searchEvents answers the
  latest start first, so an instance with more upcoming events than limit x
  max_pages (100 x 5 = 500) was read 4-24 months out and never in the coming
  weeks. Read 2026-11-06..08: ticketzon.it's five pages spanned
  2027-05-07..2028-11-30, mobilisons.ch's 2027-03-04..2030-09-15 and
  event.portes-imaginaire.org's 2027-02-06..2028-02-03, and all 500 of
  di.day's lay past the 365-day horizon (2029-08-07..2038-01-12), so it kept 0
  of its 1,235. Seven instances hold more than 500 upcoming: ticketzon 9,172
  (9,199 at another read), mobilisons 2,149, mobilizon.fr 1,874 (1,873),
  agenda.collectifs.net 1,724, event.portes-imaginaire.org 1,612, libretic
  1,599 and di.day 1,235. Run through the real ingest_site into scratch
  stores, the old query kept 0 rows within 90 days on all seven;
  `sortBy:START_TIME_ASC` at the same five pages kept 500, 498, 450, 498, 499,
  498 and 235, in that order.
  - The fallback. Asked of all 66 configured instances on 2026-11-08 (limit
    20, page 1, production User-Agent), 65 accepted the argument and every
    page came back ascending. HTU Events, an older Mobilizon, answers `Unknown
    argument "sortBy" on field "searchEvents" of type "RootQueryType"`. On an
    error naming sortBy, START_TIME_ASC or SearchEventSortOptions
    (`_SORT_REFUSED`), `fetch_page` waits crawl_delay and asks that page once
    more as QUERY_UNSORTED; `ingest_site` reads the rest of the site that way
    and its line says "unsorted". HTU kept 71 that way in the full run. Any
    other GraphQL error ends the walk as before, and a 403 or 429 is never
    asked twice. mapsee_spam_audit.audit_site reads through the same
    `fetch_page`, so HTU is audited too.
  - The cost. 70 sorted pages answered in a median 0.49 s (p90 1.09, max
    2.28); deep offsets are no slower (ticketzon's page 92 took 0.70 s, its
    page 8 0.62 s); 5 pages on each of the 7 gave 0 duplicate uuids.
  - The head of the order. Ascending puts what began long ago first: page 1 at
    limit 100 held 100 already-begun rows of 100 on
    event.portes-imaginaire.org, 83 on mobilizon.fr, 77 on
    agenda.collectifs.net and 64 on libretic. A page that kept nothing, had
    nothing beyond the horizon and held at least one row already over
    (STALE_AFTER, spam-and-content.md) is not counted against max_pages, at
    most OVER_PAGES_MAX = 5 such pages a site. One page did on 2026-11-08, on
    Social Org Mx, a one-row instance.
  - The depth. Sorted, five pages reach only 5 days on ticketzon (to
    2026-11-13) and 12-14 days on the others. max_pages is now 55 on
    ticketzon.it (about 1.9 days a page; 90 days out, 2027-02-06, is about
    page 53 of 92), 25 on mobilisons.ch (its 2,149 upcoming are 22 pages, and
    the walk stops at `total`) and 20 on mobilizon.fr (1,873 upcoming, 19
    pages, 27.5 s against about 8 s for 5). agenda.collectifs.net,
    event.portes-imaginaire.org and mobilizon.libretic.fr stay at 5 on
    purpose: they federate with mobilizon.fr, and of the 1,204 events the four
    French instances' deep pages added, mobilizon.fr alone carries 1,192.
    Replayed offline from one captured full run, all four at 5 gives a store
    of 10,587 rows (7,302 starting 14-365 days out), mobilizon.fr at 20 gives
    11,657 (8,366), and all four at 20 gives 11,668, for about 50 s and 51
    more requests a day. The six entries' `_note`s in mobilizon_sources.json
    carry their page dates.
  - The walls. With ticketzon at 55, mobilisons at 25 and the rest at 5, the
    full run over all 66 took 268 s and kept 13,551 (10,852 unique, 9,399
    within 90 days; CI on 11-06 kept 7,118 in 206 s), and ticketzon marked 455
    of the 5,500 rows it read CANCELLED. With all four French instances at 20
    it took 336.1 s of the step's 3,600. `python test_ingest_mobilizon.py`.
  - UNMEASURED: the shipped config's own wall (about 290 s, estimated by
    subtracting the three mirrors' measured walls); rows lost at page
    boundaries (START_TIME_ASC sorts on a non-unique key and pages by offset,
    so a duplicate shows in the count where a missed row would not); the civic
    sync's time to insert the one-off new rows (at most 8,117, 6,561 of them
    placed; ci-and-jobs.md's 95.4-MINUTES note projects it); and whether the
    mirror relation holds as instances follow and unfollow each other.

- **OPENAGENDA FRANCE READ 12 OF ITS 90 DAYS: THE OPENDATASOFT OFFSET CAP CUT
  IT SILENTLY, AND A SOURCE WITH `window` IS NOW READ IN DATE WINDOWS
  (2026-11-08).** The Explore v2.1 records endpoint serves offset + limit up
  to 10,000 (OFFSET_CAP) and no further. On six runs (2026-11-01 and 11-03 to
  11-07, CI logs), "OpenAgenda France" kept 9,982 to 9,990 rows after exactly
  100 requests, with no failed page, and nothing said it had stopped short.
  The query is ordered by start date, so the 10,000 were the earliest: in the
  2026-11-07 civic recovery artifact the 8,617 France records (9,987 kept,
  then merged by fingerprint) start on 12 days, 2026-11-07 to 11-18, of the 90
  the query asks for. One count probe at the module's User-Agent on 2026-11-08
  (a review's, HTTP 200 in 0.7 s) gave total_count 28,495 for the 90-day
  French query; probes from the sandbox where this was written were reset
  after 10.3 s, twice on 11-08 and on every earlier attempt, so that number is
  the review's and was not reproduced.
  - How it reads now. A source with `window` in ods_sources.json whose first
    page reports total_count of 10,000 or more goes to ingest_windowed. Each
    window is the original query plus half-open `date'YYYY-MM-DD'` bounds on
    the start column, halved until it is under the cap and never below one
    day, read earliest first within max_windows and max_requests (France names
    32 and 500, the defaults; 500 requests are 400 more than the plain read's
    100: at most 400 x 0.84 s = 5.6 min more, at the measured 0.84 s a page).
    Rows are deduped by source_id, and every windowed request after the first
    waits PAUSE_S, as the plain loop's pages do. A 400 to a windowed query
    runs the plain read instead; a 403, a 429 or a reset ends the walk. A
    source under the cap sends the same URLs as before, byte for byte, and an
    over-cap source without `window` now prints how many rows it did not read.
    The front-loaded 25,090-row test fixture took 257 requests in 7 windows (3
    splits).
  - Why France's `max` is 30,000: the sync pays for it, not this step. Every
    row read here is written by the civic job's sync step, whose timeout is
    now 105 minutes, Mobilizon's one-off rows of the same commit included
    (ci-and-jobs.md's 95.4-MINUTES note has the arithmetic). The other
    OpenAgenda entry kept 715 to 976 and the largest city dataset 1,933, so
    neither is windowed. `python test_ingest_ods.py` (60 cases).
  - UNMEASURED: whether the portal parses the `<date'...'` bound. Only `>=`
    has been seen to work, through verify_ods; the 400 fallback covers it. The
    first windowed run's summary line prints the query's total_count and the
    windows, splits and requests it used.

- **A 403 OR 429 FROM AN OPENDATASOFT PORTAL REFUSES THE HOST FOR THE REST OF
  THE RUN, NOT ONE SOURCE (2026-11-08).** Both OpenAgenda entries in
  ods_sources.json are on public.opendatasoft.com (France first), and 12 of
  the 18 sources share prod-brisbane-queensland.opendatasoft.com. main() kept
  no state between sources: with France's first page reporting 25,000 and
  every later request to the host answered 429, the code before this fix
  asked public.opendatasoft.com three times, the third for the next source
  right after the refusal, while the windowed read's comment said a refusal
  was not asked again; France's windows raise its requests to that host from
  about 100 to up to 500 (`max_requests`). Now a 403 or 429 in the plain
  read, the windowed walk, or the plain read a windowed 400 falls back to puts
  the host in main()'s `refused` (host -> why), and every later source on it
  prints `not asked; <host> refused this run (HTTP 429 to OpenAgenda France)`
  instead of being read. A 400 refuses nothing: it is the portal rejecting a
  query. Through main() with the real config, the same stub's requests went
  from public.opendatasoft.com x3 then the next host to x2 then the next host.
  `test_ingest_ods.py` section 12 (7 of its 60 cases) runs main() over the
  real two OpenAgenda entries and a source on another host; removing the skip
  in main(), the record in any of the three read paths or the map passed to
  the windowed read, or counting a 400 as a refusal, each fails 1-4 cases.

- **NO OPENDATASOFT ROW CARRIED A CREDIT; THE TWO OPENAGENDA ENTRIES NOW END
  WITH ONE, AND THE LICENSOR AND DATE ARE STILL MISSING (2026-11-08).**
  `mapsee_ingest_ods` had no rights, licence or licensor column in its map,
  and a row's description was the source's own text alone, so 0 of its rows
  named where the data came from; the only provenance was `source =
  ods:<name>` and the `canonicalurl` link. Licence Ouverte 2.0, which
  OpenAgenda's own export carries per event (`rights.license` etalab-2.0 on 20
  of 20 sampled Bordeaux events, 2026-11-07), asks for the licensor's name and
  the date of last update. A source's `attribution` is now the LAST paragraph
  of every description: one line of at most ATTRIBUTION_MAX = 200 characters
  (the sync's TAIL_KEEP_MAX), refused before any request otherwise. That is
  the form the sync's `_cap_prose` protects: a 2,228-character description cut
  to 797 kept the credit last. Both OpenAgenda entries carry "Event data:
  OpenAgenda (openagenda.com), via the Opendatasoft public dataset
  evenements-publics-openagenda." (107 characters). It names no licence and no
  date, because two things are UNMEASURED from the sandbox, where
  public.opendatasoft.com resets its connections: the mirror dataset's own
  licence, and which of its columns, if any, name the originating agenda or
  the last update. The other 16 ODS sources carry no credit; only Brisbane
  City Council Events has a recorded licence (CC BY 4.0, in its `_found`), and
  Bologna, Basel, Castilla y Leon, Wallonia and the other 11 Brisbane datasets
  have none recorded. Existing rows gain the line when the Wednesday refresh
  rewrites them (the description is a compared column). `python
  test_ingest_ods.py`, section 10.

- **AN ANNUAL EVENT'S name_rx NAMES THE EVENT, NOT THE ORGANISER, BECAUSE
  EVERY POST ON THE ORGANISER'S HOMEPAGE SAYS THE ORGANISER'S NAME
  (2026-11-08).** mapsee_ingest_annual.py believes a single day only with
  `name_rx` within NAME_BEFORE (90) characters before it or in its own
  paragraph, then ranks stated-year dates by distance to that name. The first
  Short Run entry used `short\s+run`. Measured on the saved shortrun.org
  homepage (48 dates) with one post excerpt inserted, that regex let the post
  beat the hero every time, and each was written as "Short Run Comix Festival
  <year>" at the Seattle Design Center: a pre-party "Kick off Short Run at the
  Marathon Art Show, Friday, November 6th, 2026" gave 11-06; a Spring Market
  post gave 2027-05-15; a panel "presented with Short Run, Sunday, November
  8th, 2026" gave 11-08; and "Short Run's 11th annual Trailer Blaze comics
  residency runs April 4 – 18, 2027" gave 2027-04-04..04-18 on 11-01, 11-08
  and 2027-02-01 alike.
  - The fix. With `short\s+run\s+comix` (annual_sources.json now) all four
    give the hero (2026-11-07, 11:00-18:00, FREE!). The daily sweep of the
    saved homepage then gives the hero on all 311 days from 2026-01-01 to
    11-07, with the byline rule on and off; with the organiser's name and the
    rule off it lost 181 of those days to a "June 30, 2026" byline after
    "Self-published by Short Run Seattle". "Short Run Comix Festival" is on
    that homepage 8 times, the hero's <h1> among them; the regex's match
    there, "Short Run Comix", ends 48 characters before the date. A live run
    at 2026-11-08 03:29 UTC with the new regex still chose the live hero and
    kept 0 rows: the 2026-11-07 edition had ended at 18:00. catalog_mentions
    marks a mention `configured` with the same regex: 1 of the 46 queued
    mentions matches it, under both the old and the new one. `python
    test_ingest_annual.py`.
  - UNMEASURED: whether the 2027 hero keeps "Comix" within 90 characters of
    its date. If it drops it, the entry reads no edition, which is the failure
    to prefer over a wrong one.

- **IN A PROSE DATE READER, A DENY WORD AFTER THE DATE COUNTS ONLY INSIDE ITS
  OWN PARAGRAPH, AND A BYLINE IS ANCHORED TO ITS OWN SHAPE (2026-11-08).** Two
  rules in mapsee_ingest_annual.judge() refused Short Run's own kind of
  sentence.
  - The deny window (the fairs' CONTEXT_CHARS, 45 characters either side)
    crossed into the next paragraph. On the real homepage the hero's paragraph
    ends ". FREE!" and the next begins "Add yourself to our mailing list for
    deadline reminders", whose "deadline" is 83 characters after the date: a
    margin of 38. "...Saturday, November 6th, 2027. FREE!</p><p>Join our
    mailing list for deadline reminders.</p>" and "...2027, 11am -
    6pm</p><p>Table fees and the exhibitor FAQ</p>" each refused the festival.
    Now the window after the date stops at the newline when the date's
    paragraph goes on. A date that ENDS its block ("<h3>Saturday, March 6th,
    2027</h3><p>Application deadline</p>") is described by the next block, so
    there it still crosses, and a heading BEFORE a date always counts.
    Clipping always, as first proposed, kept that application date; a test now
    fails on it.
  - The byline rule (BYLINE_RX, over the BYLINE_BEFORE = 40 characters before
    a date) allowed any 26 characters between
    "posted/published/updated/modified/edited" and the date. That refused
    "Schedule published! Short Run is Saturday, November 6th, 2027", "UPDATED:
    Short Run moves to Saturday, November 13th, 2027" and "Map updated for
    Short Run, Saturday, November 6th, 2027". It now requires the word, an
    optional "by <one or two words>", an optional "on" or ":", then the date
    or the first date of a "Posted on <date> <edit date>" pair. On the saved
    homepage, with today 2026-01-01, the old and new rules refuse the same 17
    bylines.
  - The fairs adapter reads flattened text and is unaffected. `python
    test_ingest_annual.py`. UNMEASURED: other WordPress themes' bylines, such
    as an author name of three words or more before "on" (A BYLINE IS MARKED
    BY ITS ELEMENT'S CLASS, below, covers those a theme marks up), and any
    range-shape annual entry (none is configured).

- **ONCE AN EDITION'S OWN STATED HOURS HAVE ENDED TODAY, NO LATER PAGE MAY
  BRING IT BACK AS ALL-DAY (2026-11-08).** mapsee_ingest_annual reads the
  homepage, then the entry's configured `pages` while nothing upcoming has
  been found. A single day whose stated clock has ended in the event's zone
  counts as over (Short Run 2026 ended 18:00 PST on 11-07, which is 02:00 UTC
  on the 8th). But a later page that states the same day with no clock was
  still read. Measured with the saved homepage and programming page
  ("Saturday, Nov. 7th", no clock) as `pages`, today 2026-11-07: at 17:44, 1
  row at 11:00-18:00; at 18:01 and 22:17, 1 all-day row each, carrying
  admission_checked with {}, which clears the FREE the morning row held.
  `read_page` now sets `Result.ended`, and `ingest_site` stops there: 18:01
  and 22:17 give 0 rows and the page is not requested. The next day the date
  alone says past and the pages are read again, so at most one evening is lost
  if a page announces the next edition. No entry configures `pages` today, so
  the bug was latent. The page loops here and in mapsee_ingest_fairs now stop
  for time only when Polite's reason starts with "run deadline": it was
  `"deadline" in why`, and a refused URL such as /entry-deadlines/, quoted in
  its own reason, ended the walk. `python test_ingest_annual.py` (122 cases)
  pins both, and the substring version fails it.

- **AN ANNUAL EVENT'S NEXT EDITION IS CHECKED BY ITS MONTHS, ITS WEEKDAY AND A
  HALF-YEAR GAP, NOT BY WORDS ALONE (2026-11-08).** Once an edition is past,
  mapsee_ingest_annual took any date near the event's name that its deny list
  did not foresee as the next edition. With the real hero plus one paragraph
  and the config's name_rx, today 2026-11-20 (review a7.py), "Exhibitor
  applications ... are open until Friday, March 5th, 2027" and three like it
  gave 2027-03-05, a "Spring Market: Saturday, May 15th, 2027" gave 2027-05-15
  and a volunteer "Orientation is Saturday, October 30th, 2027" gave
  2027-10-30. A curated `months` of [10, 11] refused five of the six, and a
  second review found six more inside it, each written as "Short Run Comix
  Festival <year>": a "feedback survey closes Friday, November 27th, 2026", a
  "leftover zine sale: Saturday, November 28th, 2026", an "exhibitor list goes
  live Friday, October 1st, 2027", "Volunteer training is Saturday, October
  30th, 2027", a "Halloween zine swap" the same day and "lottery results:
  Monday, October 4th, 2027". Now annual_sources.json takes `months` and
  `weekdays` (day names; load_sites refuses anything else), and Short Run's are
  [11] and ["Saturday"] with no margin: its five editions on the saved homepage
  (2022-11-05, 2023-11-04, 2024-11-02, 2025-11-01, 2026-11-07) are each the
  first Saturday of November, 364 to 371 days apart. pick() also refuses a
  candidate that starts within EDITION_GAP_DAYS (180) after the newest past
  date that passes every other rule. Every string above is now refused; the
  next edition, 364 days after the past hero, is read beside it; and a past fee
  deadline 57 days before an edition refuses nothing, because it fails a deny
  word. The deny word "orientation" is gone: unanchored, it refused the
  festival's own "Saturday, November 6th, 2027" for "Every gender and
  orientation welcome!", a "Volunteer Orientation" nav link above the <h1> and
  "disorientation zines". The daily sweep of the three saved pages, byline rule
  on and off, is unchanged: the hero (11:00-18:00, FREE!) on all 311 days
  2026-01-01 to 11-07 and nothing on all 419 days 2026-11-08 to 2027-12-31.
  `python test_ingest_annual.py`, sections 2b, 2d, 9 and 10. STILL OPEN: a
  named November Saturday that no deny word foresees, more than 180 days after
  the newest past edition on the page or with none on it, is read as the event;
  and an edition moved to October or off a Saturday reads as none until the
  config is widened.

- **A BYLINE IS MARKED BY ITS ELEMENT'S CLASS, AND NOT ONLY ON A <time>
  (2026-11-08).** In the review's a8.py, "<a rel=category>Short Run Comix
  Festival</a> &middot; <time class="updated">November 20, 2026</time>" put the
  name 12 characters before the date with no "Posted" word, and the date was
  kept as the festival on 2026-11-20. A <time> whose class or itemprop said
  updated, modified or published became a byline mark. A second review then
  kept the same date as the festival from <span class="published">, from a
  <span class="published" itemprop="datePublished"> inside a "posted-on" span
  and from hAtom's <abbr class="updated">, with months or without.
  _BYLINE_MARK_RX now marks a time, span, abbr, div or p whose class or
  itemprop contains published, updated, modified, posted-on, entry-date or
  post-date. The attribute name stands alone (data-class="updated" is not one),
  an element with nothing inside marks nothing, nested marks merge into one,
  and a class that also says dtstart, dt-start, start-date or start-time is an
  events plugin's own date and is kept. A mark refuses only the date it sits
  on, so a post's byline above the hero refuses nothing. On the saved homepage
  page_text is byte-identical with marks asked. It carries 57 marks: 37 on
  <time> dates and 20 on the "Posted on" words of "posted-on" spans. Judging
  each of its 48 dates as of its own day, the markup alone and the anchored
  BYLINE_RX each refuse the same 35. `python test_ingest_annual.py`, section
  2c. UNMEASURED: which classes other themes write. The span shapes are the
  reviewer's memory of Divi- and Astra-style themes, and the dtstart case is
  from memory of The Events Calendar; neither was read from a live site.

- **FREE ADMISSION: A COMPOUND, A CHILD'S FREE OR A PRICE BESIDE IT IS NOT;
  FREE FOR KIDS AND GROWN-UPS IS (2026-11-08).** mapsee_ingest_annual's FREE_RX
  matched \bfree after a hyphen, so beside "Tickets $10" each of "A scent-free
  event", "Step-free entrance", "barrier-free entry" and "Alcohol-free." wrote
  source_details {'free': True, 'offer': {'price': '0'}}, a free offer for
  Event JSON-LD (review a1.py, a2.py); so did "children 12 and under free"
  (a4.py). Refusing the hyphen and vetoing on a $, euro or pound price fixed
  those. A second review found more. The same compounds without a hyphen ("A
  scent free event", "Step free entrance", "Alcohol free.") were still free,
  and so were prices in other currencies or in words ("Admission CHF 15",
  "Entry 120 kr.", "Tickets ¥10", "Tickets: ten dollars", "ten bucks"). The
  clause-wide child rule also took FREE from "Kids and grown-ups get in FREE!",
  "Youth and adults free.", "Kid-friendly and free to attend" and four kids'
  festival titles ("Kids Comic Fest is FREE!"). Now FREE_PERK_RX cuts 22
  compounds, hyphenated or not (scent, smoke, alcohol, step, barrier, judgment,
  ...). A kids word counts only as the clause's subject, with nothing but an
  age between it and free ("Kids under 12 get in free", "children under five
  free", "Under 12? Free!"). PRICE_RX also reads ¥ and ₹, codes such as CHF,
  SEK, NOK, DKK, JPY and INR, kr, zł and a price in words. Every string above
  now gives the intended answer, and Short Run's own "11am - 6 pm. FREE!" stays
  free on all 311 days of the saved-homepage sweep. `python
  test_ingest_annual.py`, section 5. A price anywhere in the date's paragraph
  still vetoes a real FREE ("FREE! Tote bags $5", "bring 2 pounds of canned
  food"): a missed FREE costs nothing, while a false one is a wrong offer.
