# Finding sources: catalogs, discovery, verification, refusals and licences

- **Shared calendar requests and DC pickups (January 1, 2027).** Kubota's two
  Wix indexes both advertised the same 12 links. Replaying both indexes in
  one queue took 17 requests instead of 26, including 3 extra tour dates.
  Keep the entrance pin only with a matching venue and complete address.
  Census moved 4 pins about 80 m east. Everett's adult feed yielded 235
  dates from 237 entries, including 1 already listed. Its 12 reviewed flyers
  cover 213 dates. Match the UID, date, hours, URL, title and room before
  using artwork. Free admission needs separate confirmation for each UID.
  Two DC articles plus robots took 60,231 wire bytes for 7 helmet fitting
  sites. A changed article pauses available listings, a failed read defers
  them and a reserved listing stays reserved. No live quantities.

- **Public hours and pickup rules (December 31, 2026).** Seattle registration
  93642 and the winter guide agree on 11:30–1:30 for shopping. The Trumba
  entry spans 9–2 including intake. Only narrow this UID while its published
  start, end, title, location and link match. A changed time wins. Across
  9,410 timestamps in 4,705 entries from 13 feeds, precompiled date patterns
  and ISO formatting took 32.25 ms versus 45.16 ms median in 10 paired
  local runs. All local, UTC and date values matched.
  One DDOT notice covers 2 DC distribution sites. A changed or removed
  notice pauses both available pickups. A partial response defers them.
  Bainbridge has a second heading inside a video modal. Check all 3 notices
  for Washington pickup, free booklet and access. The 3 new listings used
  64,873 wire bytes including both robots files. No live quantities.

- **DC branch sales and calendar parsing (December 30, 2026).** Two DCPL
  feeds returned 753 entries. Matching exact titles, branches and UIDs
  added 15 secondhand sales alongside 5 district sales. Omit the Palisades
  and Southeast copies on February 13. The Northeast art is for February 6
  only. Review the next quarter before extending these lists.
  Comparing the same 3,746 events across 11 feeds, reusing the 10 supported
  property names and skipping discarded parameters reduced peak traced
  allocations from 8,433,336 to 7,065,729 bytes. Median local parse time
  fell from 60.05 to 43.65 ms in 10 paired trials. All parsed fields matched.
  Keep a separate mutable parameter dictionary for each property.

- **FDR Memorial pickup (December 30, 2026).** The park and fee notices
  verified in 3 requests including robots, with 21,040 response bytes.
  The maps are in the building next to the bookstore, 1.65 miles from
  downtown DC. No quantity is published. The six Seattle-area auction lots
  that left the federal feed after closing have no confirmed sale status.

- **Secondhand sales in existing library calendars (December 29, 2026).**
  The Kitsap feed had 30 filtered sales. Two branch closures and 9 Bainbridge
  entries for 8 already-listed dates left 19. Releasing each page before
  decoding the next reduced peak traced Python allocations from 6.74 MB to
  5.18 MB on the same 8 pages, with all 588 events and 13 cancellations
  unchanged apart from observation times. Including the sales took 5.22 MB.
  DCPL added 5 Tenley dates and 23 district sales with the February flyer.
  Keep the 158 recurring Palisades entries filtered. Great Falls uses the
  regular 30-day calendar plus 3 advance sale dates. Only match a bare
  CANCELLED prefix to an exact reviewed class name. Of 50 Seattle REconomy
  entries, 1 advertised a zero-dollar ticket but charged per blade. Clearing
  its free offer preserved the price list and a second sync wrote 0 rows.

- **Park pickup desks (December 29, 2026).** Seattle visitor information
  shares 1 notice with passes. The Parkway activity book and Glen Echo
  booklets share 2 evidence pages. Wolf Trap needs 2 pages of its own.
  Three new pickups plus 1 renewal used 8 requests including robots and
  68,164 response bytes. Public search and detail agreed for all 3.

- **Plant exchanges and library swaps (December 28, 2026).** One 106-entry
  Miller Library export gave 4 swaps and a guided walk. Its LOCATION is
  regional. Require the UID, title, region and street before pinning a
  reviewed listing. Use public summaries because the descriptions include
  personal contacts. The Rainier Beach exchange already had 1 live row.
  Dolley Madison Library gave 34 dates from 302 entries. The two feeds
  and curated programs added 57 dates, 46 confirmed free. All 57 appeared
  once across 18 Nearby checks and replay wrote 0. Takoma Park's 12 puzzle
  swaps span 00:00–23:59 local in Communico. Limit that one title at that
  branch to Tuesday hours, 09:00–20:00. Preserve genuinely timed revisions.

- **Park pickup checks (December 28, 2026).** Comparing the same 11
  published notices, a scoped Supabase read took 1 GET and 2,756 compressed
  response bytes versus 10 GETs and 5,456 bytes. Results and plans matched.
  Recheck missing IDs and mismatched source URLs individually. Keep
  per-source write guards and handle closures before batching. Separate
  queries confirmed all 52 offers that reached their published deadlines
  were absent from search and detail.

- **Seattle and DC swaps and repair (December 27, 2026).** One Herndon
  Fortnightly Library export supplied 75 public dates from 500 entries.
  Match the local date before treating a dated FCPL class cancellation
  as a notice. The sample contained 2 French class notices and another
  cancelled discussion group. Nearby gained exactly 75 rows at the branch.
  With 10 other dates the import added 85, required 0 geocodes and wrote
  0 on replay. Count the 2 days of Tết separately. Keep the Woodinville
  January 10 book swap under review. The organizer dropped 1 of 12 dates,
  both event and RSVP returned 404, and the venue still advertised it.
  The US GSA feed gave 6 active Seattle-area lots and 0 near DC, with a
  304 on recheck. Bids and reserves cannot supply a Things sale price.

- **Cancellation queue budget (December 27, 2026).** With 614,893 simulated
  URLs and 5,776 standing entries, retaining the earliest candidates per
  group reproduced the same 4,000 picks as the full sort. Peak Python
  allocations in queue selection fell from 64,557,448 to 900,656 bytes
  under tracemalloc. The fixture used distinct URLs. When a URL serves
  both kinds, rank it by its earliest dated start before merging the older
  standing anchors. One request still verifies all its rows.

- **Free pickups and secondhand stock (December 26, 2026).** Seattle added
  2 pickup notices and DC added 6 within 30 miles. The Seattle ranger desk
  lists 4 free eligibility programs alongside paid passes. Keep the free
  options together and verify eligibility at the desk. The two Frederick
  Douglass items have separate IDs. A shared National Capital Parks notice
  covered 5 desks. The batch used 15 document requests plus robots, 148,600
  compressed body bytes and 0 repeat writes. These are pickup notices
  without shelf counts. Pause on changed evidence. The Fort Totten station
  page offered free mulch while [Helping Hand](https://dpw.dc.gov/helpinghand)
  still reported a shortage. Wait for confirmed restocking. Nextdoor's
  [marketplace search](https://developer.nextdoor.com/reference/search-fsf-items)
  requires platform approval and covers only 7 days. Aging out cannot
  establish that an item was sold.

- **Book swaps and ranger pickups (December 26, 2026).** One Lost The Plot
  collection fetch gave 12 upcoming cards. Match title, venue and the whole
  map address for the 5 swaps across 4 cities. Keep the cancellation prefix
  on the event itself. Iterating past cards without copying them cut peak
  Python parser allocations from 556,099 to 44,015 bytes there and 468,082
  to 34,870 on Volunteer Park Trust. All 74 cards matched the previous
  parse on shared fields. Glen Echo's 10 and 11 a.m. programs meet in
  Maryland, but the weekday booklet desk is in McLean, Virginia. A full
  precision Things pin returned 400. Check the 3-decimal grid before sync.
  Nearby returned all 9 events once and the second sync wrote 0.

- **Mount Rainier Seed Swap Festival (December 25, 2026).** The invitation
  drops a zero from the street number. Both the calendar location and park
  directory give 4701 31st Place. January 7 is the visitor RSVP deadline.
  December 24 was for exhibitors. Nearby went from 3 to 4 events on January
  30 after adding the festival. A second sync wrote 0. Look up imported
  rows by both external_source and external_id. Filtering only by external_id
  returned HTTP 500 while the paired lookup returned 1 row.

- **Seattle children's books and Kings Park programs (December 25, 2026).**
  Victory Heights' January 16 poster rendered at 332 px on a 360 px screen.
  Kings Park's 500 LibCal entries yielded 37 group programs in 30 days.
  FCPL explicitly covers adults and children. Require both the reviewed
  title and audience wording at the branch before labeling a program free.
  That covered 30 sessions. Keep the separate 5 remaining book sale dates
  unpriced. Only November 28 appears in the export, but the event page
  gives hours through December 31. The branch pin is 101 m from Census.
  Nearby returned all 43 additions once. A repeat sync wrote 0 rows.
  On 995 Kings Park and John Marshall entries, deferring LOCATION cleanup
  until after date filtering on calendars without clock rules cut calls
  from 909 to 99. With admission settings held constant all 97 outputs
  matched. Median local CPU fell from 56.25 to 50 ms per pair of feeds
  across 12 alternating batches of 5. This measures parsing and ingestion
  without downloads or database writes.

- **Seattle seeds, Greenbelt repairs and John Marshall exchanges (December 24, 2026).**
  Tilth returned 16 events. Only the January 23 seed swap had an unconditional
  zero price. Census moved it 167 m from the farm's own directions. Preserve
  venue 524 only while the published coordinates match. Greenbelt's 5 repair
  dates say Suite 301 and 10 am Eastern, despite the Suite 108 office footer
  and GMT export. LibCal campus 3445 contained 495 events. The next month
  yielded 60 public group or drop-in sessions, including 23 open dates each
  for puzzles and seeds. The branch closes at 5 pm December 31. Retain
  publisher IDs for cancellations. Nearby had all 66 additions once, the
  final sync made 0 writes and 0 address lookups. Check June repairs in May.

- **Yokohama's second edition opened (December 24, 2026).** Both editions
  use the same city notice and PDF. The new notice confirmed the first 9
  still available and the next 5 released. The same HTML took 59,465 bytes
  plain or 15,066 compressed, with identical SHA-256 after decoding. Pair
  the gzip ETag with its encoding. The identity ETag sent with gzip got a
  full 200, the matched one got 304. Rechecking both editions read 0 body
  bytes. Klondike's 3 reviewed notices also matched locally after a hosted
  hold. Check the next hosted result for any specific changed notice.

- **Seattle and DC clothing swaps and park pickups (December 23, 2026).**
  All 3 January swaps appeared once in Nearby with matching posters at
  360 px. The Alexandria craft swap and Seattle Fabric Fix-It had 5 public
  copies between them. Checking the library UID and repair organizer's
  ticket link left 2 current listings. Klondike and Greenbelt give away
  Junior Ranger booklets at public desks. Their 5 pickup and fee pages
  plus robots took 43,377 compressed body bytes per check and 0 writes on
  replay. A changed notice or 404/410 pauses pickup. An outage leaves the
  48-hour expiry in place. The parks publish no live shelf counts.
  [Trash Nothing](https://trashnothing.com/developer) has groups in
  both areas. Confirm app registration and reuse permission before import.
  Its [API](https://trashnothing.com/api/v1.4/trashnothing-openapi.yaml)
  can recheck 10 IDs together. The global change feed has only 50
  changes per page, so prefer local batches for a small inventory.

- **Things reads the entire bounded council robots file (December 23, 2026).**
  Moreton Bay sent 659,317 bytes, 65,179 compressed. Cutting at 512,000
  shortened a project restriction to `/Serv` and lost 1,654 later rules.
  All 8,567 rules together allowed the nursery page. The voucher passed
  without a change to its noon December 24 cutoff. Things rejects any
  file over 2 MB before parsing. The other readers retain their limit.

  Yokohama's port and transit counter lists 12 types at ¥110–1,300.
  The × column means no mail orders. Check both the price list and the
  sales desk page. Share the price request with the library listings.
  With the free Asahi card, the 13 additions took the public total from
  56 to 69. All 13 opened at 360 or 390 pixels. The next 5 Naka cards
  share 2 checks with the first 9 and wait until 09:30 JST December 24.

- **Volunteer Park changed its work party page (December 23, 2026).**
  The January 9 link gave 404. Both versions of the calendar showed
  February 13 in its place. Hide the stale listing without asserting a
  cancellation. The existing February ID retained its poster and gained
  free admission and the Black Sun meeting point. In New Plymouth the
  18 individual performances and activities brought Nearby from 37 to 55
  distinct rows. All 18 have separate program URLs and share the official
  festival photo. Check rain announcements for Park Choir on December 31.

- **An updated pickup schedule can pause an in-stock giveaway (December 22, 2026).**
  Both Akishima card notices changed. The importer held both. Review of
  the stock statements and holiday hours restored the same 2 IDs. Stop
  the tourist desk listing December 27 at 15:00 JST and the museum desk
  at 17:30. Naka's 9 current cards and 3 starting December 24 at 09:30 JST
  share one notice and PDF. Check both editions when the ward updates
  its page. The 15 new library and ecology items share the City Hall
  price list with earlier books. Seven conditional checks returned 304,
  103 bytes for robots, zero writes on replay across 26 reviewed offers.
  The city publishes sales listings without live shelf quantities.

- **Volunteer Park has two different January 7 free windows (December 22, 2026).**
  The Conservatory closes at 4 pm. The Seattle Asian Art Museum confirms
  5 pm even though the Trust's entry says 11 am. The January 9 work party
  names Black Sun in an eventlist-excerpt. Keep those meeting instructions
  and omit the navigation link. The adapter binds corrections to the full
  event URL and review_digest of the title, times, location and public text.
  Both collection URLs gave the same two keys on replay. Nearby went from
  114 to 116. Pukekura Park went from 0 to 33 nightly walks through January
  24 in New Zealand. All three organizer images loaded at 360 pixels.

- **One Moreton Bay voucher covers four nurseries (December 20, 2026).**
  Keep one ID for the financial year. Check the council's whole offer
  between the two normalTemplate markers. Two full pages differed only
  in a telemetry script. A changed offer pauses the listing. An incomplete
  page cannot renew it. The December 24 noon AEST cutoff protects the
  Pine Rivers holiday closure. Recheck January 5 before extending it.
  This is a voucher for eligible owners, with no live plant counts.

  Two free Yokohama station cards and nine ¥700–1,800 publications also
  passed. The book prices matched the municipal catalog and the edition
  tables. Check again before December 28 at 17:00 JST. Six conditional
  reads gave six 304s and the Izumi catalog is shared. The complete
  43-listing dry run used 22 publisher requests and 126,869 body bytes,
  including robots, versus 15 requests and 29,874 bytes for 31 listings
  that morning. The twelve additions replayed without writes and each
  opened at 360 or 390 pixels with its source link and no contact button.

- **Verify event artwork in the actual mobile page (December 20, 2026).**
  Bogotá's three city images returned 580,527–875,864 bytes with a Mapsee
  referrer but zero bytes in Chrome on the event pages. Omit them until
  an authorized working flyer is available. The three Nearby windows
  went from zero to 28 free performances across December 20–23. Keep the
  seven nightly start times distinct. Replay found 28 identical rows.

- **One Yokohama notice covers seven free pickup desks (December 19, 2026).**
  Keep the building number in each item's ID and its public address and
  coordinates together. Review the first edition again by Dec 23 JST before
  the second starts. The city promises restock notices but supplies no live
  quantities. The three paid goods at Izumi Ward Office share a stock page
  with City Hall's ¥400 keychain. Check each outlet's second document even
  if the common page gave a 304. One run across 31 listings used 15 public
  requests including robots, ten 304s and 30,391 body bytes. Shared evidence
  saved one request and one 1.5 s pause. Replay wrote zero rows.

- **The Seattle MLK youth march starts in the park (December 19, 2026).**
  The Jan 16 program flyer below the Parkways banner gives 11 am gathering,
  11:30 speeches and 12:30 departure, with no end time. Keep one event at
  the starting park. In Western Australia the Dec 20 concert and Jan 3
  concert meet at Excelsior and Evans. No concert Dec 27. In Yokohama
  three installations each have 11 nights remaining. Seven public windows
  went from 71 to 120 unique listings with all 49 share previews verified.

- **Two free cards and a ¥400 keychain brought Things to 21 offers (December 18, 2026).**
  Akishima's two cards have different pickup desks. Keep the page ID and
  original edition on restock. Check the intro, pickup rules and explicit
  在庫あり before renewing. Yokohama's counter sells only the keychain from
  the Izumi range. The × in its price list means no postal sales. Check both
  the list and the mascot page for withdrawals or price and stock changes.
  A changed document pauses the listing for review. A 410 closes it. A
  timeout leaves the 48-hour expiry alone. Recheck the three holiday cutoffs
  on Dec 27, 28 and 29 in Japan. Replay wrote 0 rows. The three Akishima
  HTML bodies together took 29,877 bytes with gzip, down from 112,397 with
  identical decoded contents. Conditional checks still take priority.

- **Four walks share a trailhead at Bowl and Pitcher (December 18, 2026).**
  Keep the Dec 31 walk separate. The Jan 1 groups have three registration
  IDs and start at 9, 11 and 1:30 Pacific. Include those times in the title
  because program identity uses the day. Smith Gap and Summit both start
  at 9 but use different lots. The Jan 1 parking waiver excludes Sno-Parks.
  Fourteen Nearby searches went from 28 to 50 distinct events across
  Washington and Cape Town. All 19 selected images matched share previews.

- **Akishima has separate offers and wanted tables (December 17, 2026).**
  The two tables both use 12-1. The offer is a low table and the request
  is a bicycle. Use only the first table between the two exact headings.
  Check the municipal update date, eligibility rules and the digest of
  each row's three normalized cells. The server rebuilds the page daily.
  Use the publication year in the key, including when a November item
  remains available in January. The reviewed ETag returned a 304, avoiding
  36,549 bytes. The robots file added 103 bytes. A changed row waits for
  review. A missing row on a complete board closes once. A failed request
  leaves leases alone and still honors reviewed sold or removed flags.
  For 10 Yokohama lots, selecting just the five state columns on a changed
  or gone source cut the compressed fixture from 1,373 to 366 bytes.
  Public search returned 4 Akishima offers plus the original 14 Yokohama
  lots. The Akishima pin is the referral desk. Recheck before the Dec 28
  office closing used as our cutoff. See the city's policy on PDL 1.0.

- **Check both the event ID and the entrance (December 17, 2026).**
  The Seattle city feed put the Jan 18 Pigeon Point check-in about 470 m
  from DNDA's published main entrance. Scope the override to UID plus the
  exact old LOCATION. Keep that raw location for the cancellation key.
  The old link redirected to a general page. A new link from the city wins.
  On a 500-event replay, 1 of 218 keys changed its details and 0 changed
  identity. Leverkusen's NABU calendar only exposes dates in JSON-LD.
  Check individual iCal exports for local hours. The two Jan 13 sessions
  in Manfort meet back to back at 17:00 and 19:00 CET. Only the first
  explicitly offers free entry. Five January additions took Nearby from
  182 to 187 with no losses. Use original factual notices without photos.

- **Check the station and registration detail before pinning a park event (December 16, 2026).**
  Tokyo River Friends supplied 10 events at 3 stations with 0 structured
  venues. Require the Funabori title and the station gate in the directions.
  The 7 January–July dates agree with Meetup at 13:00–17:00 JST. Its image
  host refused automated reads. The December 26 key matched the live event.
  Seattle Parks' Winter Break Party is activity 94209, a free wreath party
  for ages 12–15. The shared holiday banner is unrelated to that activity.
  Green Kirkland's calendar has one 10:00–14:00 heading for 5 distinct
  volunteer sessions at 4 parks. Use the organizer's Eventbrite IDs and
  original adapter fingerprints in `reviewed_events` through the last UTC
  day. The Mon/Thu extra job checks admission and sellouts in the same
  official API read. Street interpolation shifted the four pins 11–63 m.
  Keep the matching venue IDs and reviewed pins. The final replay of all
  13 events made 0 geocoding calls and 0 writes.

- **Municipal Things rounds are separate from events (December 15, 2026).**
  Yokohama's site policy §3 permits numbers and simple tables. Use original
  labels, measurements and terms only. Keep photos, email addresses and city
  prose out. Asahi has 10 lots and Konan 4. The second list reuses November
  numbers in December, so key by source, round and lot. Each round in
  `things_rounds.json` needs a reviewed window, printed inventory and current
  application notice. Check the city application system for exact cutoff times.
  Save the validator and SHA-256 from the same complete response. A new PDF
  or changed notice withholds all lots until reviewed. Keep sold or withdrawn
  IDs in the round with `state` set to `sold` or `removed`. Never roll dates
  forward just because an old PDF is still accessible. Run
  `python mapsee_sync_things.py` before applying. The December dry run returned
  5 conditional 304s, saving 1,677,380 body bytes over five full downloads.
  Two scheduled checks share the event pruner each day. Renewals write once
  per source when 24 hours or less remain, capped at the round deadline.
  See `test_sync_things.py` for closed, moderated and interrupted reads.

- **Washington First Day Hikes and Auckland volunteer calendars (December 15, 2026).**
  Seven programs produced the same 28 fingerprints twice with geocoding
  disabled. Washington lists 10 free walks and a separate planting at
  Deception Pass. The 9 a.m. planting needs one ticket per car at Pass Lake.
  The 1 p.m. walk starts at Bowman Bay and needs no booking. Saltwater was
  already on the map. Kaipātiki lists 8 free sessions at its EcoHub. Respect
  its /assets exclusion. Urban Ark welcomes drop-ins at 9 more sessions but
  gives no price. Check the meeting schedule as well as the calendar before
  adding May, which says both the 9th and the 16th.
  On the 42 UW Botanic Gardens VEVENTs, stable in-place sorting took 0.061 ms
  versus 0.073 ms and peaked at 3,654 versus 6,726 traced bytes. On 100 copies
  shuffled together the peak fell from 692,900 to 297,480 bytes. Both paths
  preserved equal starts and legacy pairs, including 3 malformed starts added
  to that larger input. These measurements cover only local sorting.

- **Rosario railcar mornings and outdoor films, two Buenos Aires parks and Seattle (December 14, 2026).**
  La Isla de los Inventos lists 34 free dates across four programs. Its
  seasonal page closes December 25 and January 1 despite the Friday labels.
  On December 20 and 27 keep both the 10:00 library and 20:30 film. Check
  February's cinema end time before extending it. Buenos Aires publishes
  hours, a pin and photos for each of two outdoor holiday programs.
  Seattle's last Pioneer Park carolers perform December 17 from 3 to 5 p.m.
  despite the midnight calendar export. At Matthews Beach the kids start at
  11:45 a.m. and the main plunge starts at noon. A missing finish on a timed
  program previously became 23:59:59. Leave it unset for sync's estimate.

- **Seattle shore concerts and museum days, Cape Town Waterfront (December 13, 2026).**
  Seattle Parks lists six remaining free bonfires. Argosy gives the choir
  and 20-minute set at each park. In Volunteer Park the December 19 meetup
  at 3 p.m. occupies one hour of a seven-hour free museum day. Keep both.
  The Waterfront's Mini Explorers calendar narrows Santa's hours to ten
  dates and gives two Zip Zap shows on each of eight days. Give the shows
  distinct titles because the fingerprint omits the hour. Six programs
  replayed as the same 36 rows with images.
  Across 97 programs on December 13, skipping unused date filters and
  formatting dates only for closures cut median local filtering time for
  810 sites from 2.325 to 1.229 ms. All 1,975 rows matched with geocoding
  disabled, as did each site's dates over a 365-day test window.

- **Seattle daytime admission and carousel hours, four Tasmanian carol nights (December 12, 2026).**
  The Conservatory calendar did not yet show January 7. The visit page and FAQ
  confirm free admission on the first Thursday of every month, 10 a.m. to
  4 p.m. The December 3 evening celebration is separate. The Westlake Park
  carousel has 22 remaining dates, including two early closes. Its detail page
  gives a map point several blocks west of the park. Use the park's Pine
  Street address. Two Huonville programs are about 325 m apart with different
  hosts, dates, meeting points and flyers. Campbell Town and Burnie each
  have a dated council flyer. Replaying the six sources produced the same
  27 identities with artwork.

  On 90 scheduled programs, clipping the date loop to the inclusive season
  before checking weekdays cut candidate dates from 3,424 to 800. Six local
  samples per build, each averaging 120 passes, gave median date generation
  times of 3.096 and 1.608 ms. This is a small CPU saving. All 1,955 rows in
  an offline replay and all schedules over 415 daily windows matched. Keep
  the horizon exclusive and the season's last day inclusive.

- **Two Pasir Ris cleanups and eight George Town markets (December 1, 2026).**
  Ocean Purpose Project published two free December beach cleanups. For the
  December 12 session the organizer's directions identify the hub 65 m from
  the booking system's generic address point. Hin Bus Depot publishes four
  named Saturday markets by week of month and a Sunday market. Its 28-day
  window produced eight dates. December 19 has its own Christmas edition;
  the regular third-Saturday title resumes in January. A repeat of the
  programs produced the same ten identities. A proposed Jurong library
  activity was already visible under a different title at the same time.

  Checking applicable dates before geocoding was measurable on the previous
  44-program catalog. Two December 1 replays produced identical normalized
  output for all 2,772 rows. With an empty cache, the ten geocoder requests
  and 11 seconds of mandatory waits for sites without dates fell to zero.
  Both warm-cache replays made zero external requests.

- **The Chicago Socrata audit must expand both ends of the ingest window (December 1, 2026).**
  The verifier sent a literal `{now+21d}` and reported HTTP 400 for My CHI.
  My Future. Using the adapter's date formatter and bounded source timeout
  gave HTTP 200 and three sampled records with the same verifier limit. A
  separate full-width request returned 639 source records. The November 30
  Civic ingest's HTTP 503 was a separate failure.

- **New Zealand repair cafés and Auckland conservation programs (November 30, 2026).**
  The national Restarters export contained 1,084 VEVENTs and three upcoming
  sessions. The Wellington export shared 126 historical IDs with it. Filtering
  the Wellington feed to Upper Hutt Repair Cafe Trust kept five distinct IDs
  across its history, including the December 12 session at Upper Hutt Baptist
  Church. Exact address matches for Papakura and Levin reduced Photon lookups
  from three to one in a replay of the national feed. All three database rows
  compared equal. Sandringham's LINZ address point was 101 m from the live pin.

  Five individually dated sessions qualified in Auckland: two Ōrewa repair
  cafés, the Lynn Reserve playground community day and two Kaipātiki EcoHub
  gatherings. The two EcoHub booking pages supplied their own map links.
  The generic JSON-LD reader kept both listings but produced zero geolocated
  database rows from their street addresses alone. The dated program entries
  preserve both organizer pins and the registration links. Two program passes
  produced the same five IDs. Wider public venue and time searches found zero
  copies of the six additions before publication.

- **Library programs, volunteer shifts and Arizona star parties (November 29, 2026).**
  The BiblioCommons adapter kept 390 unique SDG Library programs at 15 eastern
  Ontario venues and 65 at Ocean City Free Public Library in New Jersey over
  90 days. All 455 had publisher coordinates. Nineteen browse, pickup and
  drop-off listings were excluded. Lancaster's in-person spice discussion
  and Ocean City's gift-wrapping workshop qualified.

  Nature in the City published 57 dated calendar entries. The Squarespace
  reader kept 24 nursery shifts and 13 Adah's Stairway workdays. Each requires
  the organizer's title, venue name and street to match before using its
  published meeting point. The nursery meets behind the bleachers, about
  304 m from the campus street geocode. All 37 local time ranges matched the
  organizer's visible dates and hours.

  The Tucson club's December 11 Catalina State Park and December 26 Agua
  Caliente Park sessions qualified as two date-bounded programs. The club
  moved the Agua Caliente session from December 12. Its December 20 solar
  session already appeared in Mapsee under the park's title, “Sun Party”
  Solar Viewing (East District), at the same time and visitor center.

- **CHAMBER-MUSIC PRESENTERS: 81 HOMEPAGES, 15 CANDIDATES, 7 PLACEABLE
  CALENDARS (2026-11-28).** Asked for Seattle Chamber Music Society's "related
  events in all cities", a hand list of **91** presenters (US, Canada, UK,
  Ireland, Australia, New Zealand, continental Europe) went through
  `osm.find_calendar` and `to_candidate` on the `discover osm` session (per-host
  gap, one robots.txt per origin, response cache). **10** were configured or
  failed recently in the ledger. The other **81** took **3 min 55 s** at 4
  workers: **38** no calendar, **4** offsite (Facebook, Instagram), **16** with an
  unreadable robots.txt (some guessed domains have no DNS; others resolve and
  the session's egress proxy answered 502), **5** challenged, **1** `Disallow: /`
  (Shriver Hall), **17** fingerprinted and **15** shaped. Two were Google
  calendars and were left out. `verify` passed **8** of **13** (Atlanta Chamber
  Players' robots.txt refuses `/*?`), plus the Vancouver Recital Society once its
  listing was moved from one concert page to the homepage's `/concert/<slug>/`
  links. Running each ADAPTER on its entry before merging changed **3** answers.
  Chamber Music Charleston (**11** future events, none naming a venue) and Friends
  of Chamber Music of Miami (**0** of 7 placeable: its map links end "Coral
  Gables, Florida, 33146", which `_split_maplink` does not split, and it plays
  three halls) went to `_not_included`. The Victoria Conservatory's TEC carried
  **72** "Independent Concerts" hall rentals, so `include_categories` keeps its
  own three. Merged: Schubert Club (Saint Paul), Chamber Music Hawaii, Savannah
  Music Festival and the conservatory (TEC); Phoenix Chamber Music Society
  (Phoenixville, PA, not Arizona) and the VRS (JSON-LD); Music Toronto
  (Squarespace). The trial reads gave **78** unique events. Presenters play
  several halls, so no entry keeps the probe's venue block unless every listed
  concert names one hall (Music Toronto: **8** of 8 at the Jane Mallett Theatre).

- **TWENTY-ONE DATED WAYS TO TAKE PART WITHOUT RECURRING FEED REQUESTS (2026-11-19).**
  Thirteen organizer and city pages returned HTTP 200 with the production UA
  after robots checks (17,345–1,153,463 body bytes, one-time review). Eighteen
  date-bounded program entries yield **21** occurrences from November 20 to
  December 19 across six cities. Lakewood has **6** food-drive shifts, Seattle **6** listings,
  Philadelphia **4**, Portland **3**, Detroit **1**, and Boston **1**.
  The public map returned **32** rows in **19** date-and-venue windows
  (242–357 ms, HTTP 200, no stale responses). None matched the proposals.
  The existing Carkeek cleanup is a different shift from the nursery tour.
  Lakewood's daytime sorting and evening bagging have separate titles and
  IDs on the same date and at the same venue.
  - Pin Rainier Beach's field at Seattle Parks GIS object **4310**. The
    school street-address geocode is about **306 m** east. Census returned
    **0** matches for NextFab's street address, while Philadelphia's AIS
    returned **1** exact match at **39.9784948, -75.1396547**.
  - The Green Lake project calendar gives the December 2 presentation and Q&A's
    **17:30–19:30** hours. The city post gives the gym and the separate
    December 12 drop-in at the Parks tent.
  - The real program reader, EventStore, and sync row builder keep **21**
    unique rows after two upserts each, about **22.7 KB** of compact UTF-8
    JSON. They retain local times, exact pins, source links, and participation
    details. Primary categories are **11** community, **9** volunteer,
    and **1** learning. On December 20 the reader emits **0** of those rows.
  - These entries add **0** runtime feed or geocoding requests in replay
    and **0** jobs. The scheduled import still has to write new rows. The
    replay measures the new database payload in isolation.
    Seattle's public-safety survey and Philadelphia2050 feedback have deadlines
    but no single event venue. The Long Beach Public Works calendar has **4/4**
    UIDs already in the configured city feed.
    Evidence is in `.catalog-probe/nov19-community/`.

- **SEVEN HAND-TARGETED CELLS ON 2026-11-15, AND WHAT EACH INPUT PAID.** Seven
  agents, one thin cell each, production User-Agent, robots.txt first.
  Candidates and local verify passes: running 68 and 41, volunteer 35 and 13,
  kids 58 and 44, outdoors 69 and 40, Latin America and the Caribbean 36 and
  4, Middle East and Asia-Pacific 13 and 8, Eastern and Southern Europe 23 and
  16. Yield per input: `catalog_discover_osm.find_calendar` on club homepages
  about 15% (US running clubs 51 hosts: 6 Tribe or jsonld and 5 Google; UK
  clubs 27: 4; running stores 28: 2); 148 hand-picked volunteer and
  conservation homepages gave 48 calendars and 10 volunteer feeds that pass
  verify (61 had none, 6 linked offsite, mostly Eventbrite, 12 refused, 20
  unreachable through the sandbox's proxy, 1 asked Crawl-delay 60); one Tribe
  REST probe per host found upcoming events on 37 of 184 US nature-centre,
  Audubon, land-trust and garden hosts (20%) and on 1 of 64 in Canada, the UK,
  Australia, New Zealand and Ireland, so The Events Calendar is a US outdoor
  platform; 51 children's-museum and science-centre homepages gave 5 with
  upcoming events and 4 proposals, close to 2026-10-23's 8 of 85; 327 Latin
  American institution homepages (Wikidata P856 for classes Q1329623, Q7075,
  Q24354, Q33506, Q207694, plus hand lists) gave 39 fingerprints (12%) and 4
  sources (1.2%), with 84 unreadable (60 robots.txt unanswered, 15 challenged,
  6 refused); about 150 Middle East and Asian homepages gave about 8 (5%), and
  about 25 hosts, most .ae government and culture sites, were unreachable from
  the sandbox; guessed Eastern European institution homepages answered the
  REST route with future events 3 of 64, about 3 of 68 and 0 of 24 times
  (about 4%), and find_calendar on 20 capital-city institutions found 1 feed
  (gkr.hr's `/api/events.ics`). About a third of running-club domains guessed
  from memory did not resolve: take hosts from search results. Unreachable
  through the proxy (CONNECT 502) is a fact about the sandbox, not a refusal,
  and none was ledgered.

- **SEARCH FOR THE EXPORT'S URL, NOT THE BUTTON'S WORDS (2026-11-15).** Search
  engines index The Events Calendar's per-day and per-month `?ical=1` URLs.
  Quoted `"?ical=1"` with a running phrase (run club, road runners, half
  marathon, trail running, 5k road race, group run) found 10 of the 20 Tribe
  running sites of the day; the same quote limited to a country (site:.si,
  .ro, .lt, .bg, .ee, .cy) or paired with a city found 10 of Eastern and
  Southern Europe's 16 passes. A result whose URL has the shape
  `/events/tag/<x>/day/<date>/` or `/events/month/<yyyy-mm>/` found Marhaba
  Qatar, KL Events Calendar and philippinestravelguides in 1 to 3 probes each.
  What does not work: TEC's boilerplate ('Export Outlook .ics file', 'Events
  Search and Views Navigation', 'Loading Events') gave 0 usable sites in 9
  searches, its translated button ('Izvozi dogodke', 'Eksportēt pasākumus',
  'Eksportuoti renginius', 'Exportă evenimente') 0 in 4, and 'Export .ics
  file', 'Subscribe to calendar' and '/events/category/' almost only
  aggregators. A domain-suffix filter ('com.my', 'org.il') with plain-language
  queries did better than any phrase. Two cheap fingerprints: `GET
  /wp-json/?_fields=namespaces` names a WordPress site's event plugin in one
  request (62 sites without TEC: mec/v1 10, eventon/v1 5, events-manager/v1 2,
  my-calendar/v1 1), and a Drupal university calendar can export everything as
  one ICS: HKUST's `/events/ics` held 1,074 VEVENTs (671 future) beside the
  linked `/events/ics?ics_mode=academic_calendar`, so look for an `ics_mode`
  link and drop the parameter.

- **LIBCAL IS FAR FROM SATURATED, AND ONE LIBCAL HOST CAN BE A WHOLE
  CONSORTIUM (2026-11-15).** Configs and ledger held 125 LibCal hosts. 8
  searches for a children's programme title plus 'libcal.com' ('Toddler
  Storytime', 'Baby Storytime', 'Lego Club', 'Preschool Storytime', 'Family
  Storytime', 'Wiggle') found 32 tenants in neither; 25 gave 36 feeds and 36
  of 36 passed verify. Of the other 7, robots.txt refused 1 (johnjermain), 1
  answered 404, 1 had 0 VEVENTs on both cids, 2 were capped (washcolib 500
  rows reaching 32 days, forbeslibrary 500 reaching 55) and 2 were not built.
  owwl.libcal.com lists 29 member libraries' calendars and
  bookings.myli.org.au 17 branch calendars, each its own cid with its own
  venue (OWWL gave 6 feeds of 47 to 387 upcoming, MYLI 7 of 17 to 125); the
  `/calendar` page's select lists the calendar cids first and the campus ids
  after them. A single library's LOCATION is a room (Camarillo: 78 'Homework
  Center' and 35 'Community Room' of 179; Belleville: 76 'Story Time Room'),
  and `location_overrides` built from every distinct LOCATION kept Warwick's
  311 rows at the library with 0 Photon lookups; read the room list by eye,
  because some rooms are other sites (Belleville's 'Sumpter Media Center',
  FDLPL's 'Buechel Branch' and 'Chapter 52'). A tenant costs 2 requests plus 1
  per cid, at Crawl-delay 10 where it asks. University LibCal tenants in the
  UAE are student-facing and online (MBRU 11 of 14 rows online, Zayed
  University CEI 32 of 32, HCT 0 future, NYUAD 1 with no LOCATION), and
  cmu.libcal.com mixes Pittsburgh and Qatar rows under one cid.

- **EVENTRAC SERVES 528 UK RUNNING EVENTS AS SCHEMA.ORG PAGES THE JSONLD
  ADAPTER ALREADY READS (2026-11-15).**
  www.eventrac.co.uk/calendars/sport-events/list links 1,071 event pages on
  224 organiser hosts (white-label domains and `*.eventrac.co.uk`). Each
  organiser's own `<host>/calendars/sport-events` lists only its own: 528
  unique links over 22 running organisers, 0 shared between hosts (Saturn
  Running 80, Wild Deer Events 61, Its Grim Up North 59, Nice Work 54, ATW
  Events 49, Zig Zag 38). Every `/e/<slug>-<id>` page carries a schema.org
  Event with location.geo and OfflineEventAttendanceMode, and the platform's
  stock robots.txt allows `/calendars/` and `/e/`. A dry run on Saturn and ATW
  placed 16 of 16 with coordinates and the right dates. A link_pattern with a
  negative lookahead for triathlon, duathlon, swim, cycle, sportive, gravel,
  ride and event-pass trims a mixed organiser before any page is fetched:
  ATW's 86 links became 49.

- **A TRIBE SITE'S OWN CATEGORIES MAKE A MIXED CALENDAR USABLE, BUT A
  CATEGORY'S `count` IS ALL-TIME (2026-11-15).** `include_categories` kept 11
  of 12 rows at Bolsa Chica Land Trust, 13 of 28 at A Rocha Canada, 18 of 31
  at EcoMatters ('nature') and 2 of 7 at Hill Country Conservancy; without it
  paid tours, day camps and retreats ride on the volunteer key. The
  publisher's own 'kids' slug or a `category_aliases` entry (child to kids)
  made kids a second category on 125 of 166 Wingecarribee rows, 90 of 151
  Trails Regional Library rows and 43 of 98 Lewisboro rows, without a kids
  primary. Montshire was not aliased because its 'program' category also holds
  adult garden talks. SCHC Scarborough's 'earlyonchild' category shows count
  1,035 and holds 0 events in the next 90 days and 1 since 2026-01-01: ask the
  events route for upcoming rows before proposing a category.

- **MEASURE skip_title OVER EVERY PAGE, AND ANCHOR A SKIP WORD THAT REAL
  TITLES ALSO CONTAIN (2026-11-15).** Iowa Children's Museum's members-only
  'Member Hour' was 24 of 50 rows on page 1 and 50 of 84 over the 90-day
  window, so the dry run kept 19, not about 49; Discovery Center's 'Closed
  Mondays' was 7 on page 1 and 13 in all. Green Trike's 'Diaper Bank' also
  matched its 'Play to Learn | <library> | Monarch Diaper Bank on the Go'
  playgroups, and anchoring it to '^Monarch Diaper Bank' raised the kept rows
  from 68 to 79. Members-only rows ride in good feeds: Bucks County Audubon 7
  of 11 'Private Event:', Norfolk Botanical Garden 11 of 48 'Member
  Exclusive:'. Standing rows still need a look after verify passes: VINS (536
  TEC events in 120 days, daily raptor shows), Naples Botanical Garden (589,
  daily tours and exhibitions) and Environnement Calvados on OpenAgenda (34 of
  38 future rows are one museum's opening days) were withheld.

- **RUNNING STORES ARE THE DENSE RUNNING FEEDS, AND A THIRD OF CLUB CALENDARS
  ARE GOOGLE'S (2026-11-15).** Specialty-store chains on The Events Calendar
  gave the most rows with per-store streets: Charm City Run 209 and Runners
  Roost 149 events in 120 days. Fleet Feet stores publish per-store Google
  Calendars under personal addresses (held), and fleetfeet.com's robots.txt
  disallows /feeds/. 10 of the 31 club and organiser sites with a calendar use
  a Google group calendar, which verify skips without recording when
  GOOGLE_CALENDAR_API_KEY is unset, so a running sweep without the key
  under-reports. 4 of 9 jsonld finds on club homepages had events_evidence
  False and to_candidate refused them (Gulf Winds on MEC, San Diego Track
  Club, Orlando Runners Club, Bristol & West AC on Wix).

- **A MULTI-SITE ORGANISATION OFTEN POSTS NO VENUE ON THE EVENT
  (2026-11-15).** OzFish: 34 free volunteer days, every venue a state or
  region name. TreesCharlotte: 31 upcoming, the TreeDays with no venue and 3
  of the 4 addressed rows tree giveaways. WSU Extension Island: 11 weekly
  beach cleanups with no venue. They pass verify and cannot be placed, so they
  were left out. Multi-site outdoor organisations (Audubon chapters, land
  trusts, trail alliances) got default_city, region and country and no venue
  block, so each TEC venue is placed by its own street; a block went only on
  single-site gardens and nature centres, with `names` where off-site venues
  exist. The jsonld adapter fills a block's lat/lon into an event that names
  its own venue without geo, so multi-site jsonld sources (Valley Forge, Sea
  and Sage) carry no block. Guessing CivicPlus volunteer categories city by
  city pays little: on 7 city sites, `/iCalendar.aspx` named one volunteer
  category (Frisco's 'Environmental Services - Teens4Green', catID 83); Plano
  and Chandler answered 404, Round Rock 403, McKinney challenged robots.txt. A
  lead outside verify's types: sanantonioparks.galaxydigital.com (City of San
  Antonio Parks) fits `mapsee_ingest_galaxydigital.py`'s city-department rule
  but needs a hand-measured entry (robots, operator terms,
  location_overrides).

- **IN LATIN AMERICA THE EVENTS CALENDAR IS RESIDUE AND THE BIG AGENDAS ARE
  CUSTOM-BUILT (2026-11-15).** 19 Tribe-labelled sites in AR, CL, CO, CR, PE,
  PR, JM and BR returned 0 upcoming events from REST, or the route was off
  (rest_no_route 404); 22 more UNAM culture and institute hosts answered no
  TEC JSON at all. The national and municipal cultural agendas carry no
  machine-readable events: 9 of 9 sampled detail pages had 0 Event blocks
  (Biblioteca Nacional AR, Idartes, BibloRed, MIM, Británico, AF Lima, Museo
  Moderno BA, Gran Teatro Nacional, M100). Probes are better spent on small
  WordPress or Squarespace institutions; the 4 sources of the day were MACA
  (Uruguay's first), Instituto Francés de Chile, Cultural Arequipa and Parque
  Explora. query.wikidata.org answered 429 to 4 of 12 SPARQL queries even 45
  to 105 s apart (the egress is shared), and Overpass reset (overpass-api.de),
  timed out (kumi.systems) and answered 504 (maps.mail.ru), so no OSM venue
  walk ran.

- **OPENAGENDA'S HTML SEARCH NAMES AN AGENDA BY THE UID BEFORE ITS SLUG
  (2026-11-15).** Seasonal calendars answered empty, not dead, as the notes
  on a valid empty calendar and Edina's Braemar Arena (below) already say: in
  November, cityfestival.thisisathens.org (the May festival), muzeulastra.ro,
  ghidlocal.com and visitbulgaria.com answered the Tribe route 200 with 0
  upcoming and were recorded as empty. On openagenda.com/fr/agendas?search=<q>
  (robots.txt is an empty Disallow) the agenda id is the `"uid":N,"image"`
  value just before the agenda's slug; the other uid beside it is not the
  agenda. Of 26 nature, botanic and hiking agendas found that way, 8 had
  future events in mid-November and 12 were valid empty calendars (the
  conservatoires botaniques, sorties-nature-limousin and ffrandonnee-nord are
  seasonal). Of 14 Guadeloupe and Martinique agendas found through the keyless
  search API, 13 held 0 upcoming VEVENTs and 1 held one: the live French
  Caribbean rows are national campaigns, read through the ODS mirror once the
  France entry asks for their own country codes (`adapters-and-sources.md`).

- **FOUR SMALL ADDITIONS RETAIN 32 DATED EVENTS WITHOUT ADDING DAILY FEED FETCHES (2026-11-14/15).**
  Production-UA/robots verification and adapter -> EventStore -> real row builder
  retain **32** rows across **4** cities; these are validation counts, not proof
  that the next scheduled import has published them.
  - Hannesarholt, Reykjavík: **15** rows, November 18-December 19; **45-day**
    horizon, **1 page**, **50** requested records. API **141,976** body bytes,
    robots **634** bytes, latest fetch **1.0 s**. Publisher names Grundarstígur 10;
    official Visit Iceland publishes the matching place's **64.1442721,
    -21.935638117** coordinate. The fallback matches this venue only. Sync makes
    **0** geocode/enrichment calls. Exact title filters hold **2** listings whose
    API dates contradict their own prose; no date is invented. Icelandic copy
    remains intact; secondary categories carry **5 music / 3 theater** rows.
  - Bacon Free Library, Natick: kids-events only, **60 days / 1 page / 50**
    requested. **91,803** body bytes yield **21** reader records and **14**
    physical storytimes, November 16-December 29, **10:00-10:30 EST**. Seven
    locationless Lapsit records drop without a fallback. Crucially, an offline
    `build_rows(..., geo_session=None)` replay did not prove production placement:
    the publisher's native pin is **2,857.7 m** from its street. The production
    path makes **1** free Census batch request (**135** response bytes, **0.7 s**)
    and exact-matches **58 ELIOT ST, NATICK, MA 01760** at **42.271682188495,
    -71.316457761176**. Warm-cache replay makes **0** requests and keeps identical
    rows. Weather and accessibility restrictions survive the public prose cap.
  - Bridgeport Art Center, Chicago: **2** publisher-listed open studios,
    November 20 and December 18, **19:00-22:00**. Handmade Arcade, Pittsburgh:
    **1** general-admission session, December 6, **11:00-18:00**. A public
    **4-city / 4-request** map review found a Meetup outing to the same market
    on December 5, **12:00-17:00**; the official **11:00-18:00** session would
    overlap it with a different start that nightly dedupe would retain, so it
    is not added. No proposed Hannesarholt, Natick or Chicago title was present.
    The **4** map reads returned HTTP 200, **1-390** rows, **0.202-5.133 s**;
    Chicago's cold read is not represented by the cheaper six-request canary.
    Bounded
    program configs expire after those dates, retain registration and admission
    conditions, and make **0** ingestion or sync geocoding requests. Do not import
    Handmade Arcade's continuous December 4-6 span: it includes overnight
    closures, a **$30** preview and **$25** early shopping. The public general
    sessions use reserved pay-what-you-can tickets, including a cost-barrier option.
  - **2** Oberhausen single-event downloads are retired: **294 / 309** body
    bytes, each **1** distinct VEVENT on October 22 / 26 and **0** upcoming.
    They are not duplicate whole-site feeds. Their removal offsets the **2**
    new one-page live feeds in the daily request count; no database rows are
    deleted. Bytes, first inserts and storage still grow: fixed request counts
    do not establish flat billing. No paid API, infrastructure, cadence or
    runtime budget is added. Evidence is in `.catalog-probe/nov14-*` and
    `.catalog-probe/cost-audit/`; the related refresh fix is in `ci-and-jobs.md`.

- **A NEW CALENDAR CAN BE A DUPLICATE, AND ITS EVENT LINK CAN BE A DROPPED FIELD (2026-11-05).**
  This pass adds **1** source: Art Design Xchange's bare Squarespace `/events`
  collection in Portland. Production UA and robots allow the page; **1,017,313**
  body bytes carry **24** dated listings. The real reader and row builder retain
  **23** (November 6-February 14), each with its own published event page and
  **417 Southeast 11th Avenue** address; **1** Census address match places all
  23. The config's venue block supplies only city/state/country, no street or
  fallback coordinate: a future unlocated event cannot inherit ADX's pin.
  The film party's **$25 nonmember** price and required registration survive
  the public prose cap. The **2** “Butch Bootcamp: Craft Circle” sessions
  initially became fitness; a fitness-only guard for that exact branded phrase
  keeps both primary and secondary categories in community. A genuine Yoga
  signal elsewhere still promotes; bare fitness bootcamps remain unchanged.
  - Long Beach Public Library's **324/324** future UIDs already appear in the
    configured City of Long Beach calendar's **510** future UIDs. Its separately
    validated library feed is **not added**. Comparing whole feeds, not URL
    strings, prevented an entirely duplicate source.
    The existing city source instead gains **16** exact LOCATION variants for
    **14** library/partner venue addresses, verified with Census exact matches
    (including the published directional prefixes on El Dorado and Fire
    Station #8). Captured-feed replay places **312** unique rows on these pins,
    with the same fingerprints before/after and **0** library geocoding calls.
    Other city locations keep their existing handling. The old city feed has no
    GEO for these events and the local Photon cache has no corresponding entries;
    no claim is made that the previous production pins were wrong.
  - Trumba supplies its published event-page URL in folded `X-TRUMBA-LINK`,
    which `parse_ics` previously discarded. The reader now retains that field
    and uses a valid absolute HTTP(S) link when there is no distinct ordinary
    `URL`; a real signup URL keeps precedence. The captured city feed has
    **650/650 VEVENTs** with usable published links, including event id
    **210934780**. Offline replay through the adapter and real row builder
    preserves its exact encoded `trumbaEmbed` URL without a detail-page request.
    Of the **312** pinned library-program rows, **309** use specific Trumba
    event links and **3** retain their explicit ordinary source URLs.
    This improves existing supply; it is not 650 new events. Stored rows receive
    prose/link updates on the regular full refresh, while new rows get them at
    their first import.
  - Holds: The Arc Portland Metro has **4** physical activities, but a malformed
    mall address drops **1** and a repeated description pushes the dance night's
    **$5** entry fee beyond the **800-character** public prose cap. NAAM's
    application/training notice has no event location. AS220 names multiple
    rooms without streets in the collection. ReBuilding Center's calendar block
    yields **0/0** to the existing reader; Depave yields **0/4** with missing
    addresses across different sites. No guessed venue fallback or new adapter
    is shipped for these leads. Local evidence: `.catalog-probe/nov05-*`.
  Public `/api/near` also confirms the October 22 batch is live: **18** current
  Bike Works rows, **397** Spartanburg rows at **10** branch names, and **13**
  Grove work parties at the curated garden point. November 5's incremental feed
  import and sync passed; November 4's full ICS refresh hit its **20-minute**
  checkpoint and full-sync step caps after **255,676** unique records. That is
  a separate weekly-refresh follow-up, not evidence these new rows are live.
  All **102** CI gate scripts passed locally in **138.6 s**, plus the final
  exact-location source contract and the captured-feed placement replay.

- **A COMMUNITY SOURCE EARNS ITS PLACE AFTER THE PUBLIC ROW, NOT THE FEED COUNT.**
  On 2026-10-22, **3** new sources passed production-UA/robots verification and
  actual adapter -> EventStore -> `build_rows`: **411** retained dated listings,
  all with source links and coordinates. These are local validation counts, not
  a claim that the new rows have reached production; the existing daily jobs
  ingest the committed configs. Same-day records may already have ended.
  - Bike Works, Seattle: **20** events in a **60-day** window from **1** API
    page (**112,494** response bytes): **12** volunteer repair parties, **4**
    Open Shop sessions and **4** reuse sales. Default `community` promotes the
    12 repair parties to `volunteer` without misfiling the other 8. All 20 use
    the warehouse's publisher-linked Google Maps *place target* coordinate,
    not its viewport center; the fallback names only Bike Works Warehouse.
    The final rows retain the repair parties' **18+**, application and
    orientation requirements. Open Shop's stated sliding-scale price remains.
  - Spartanburg County Public Libraries: **398 VEVENTs -> 378 unique rows** at
    **10** branches, October 22-March 17. The official homepage embeds Trumba
    `scpl_events`; https://www.spartanburglibraries.org/Locations supplies all
    10 addresses. Exact LOCATION overrides use **8** Census exact-address
    matches plus OSM library ways **687406436** (Cowpens, exact address) and
    **679127695** (Landrum, exact address). The source's branch names alone are
    insufficient: Middle Tyger's first named-place match was about **570 m**
    from its published 170 Groce Road address match. The anchored systemwide
    closure filter removes **2** notices while preserving holiday crafts and
    caregiving programs. Final categories: **289 learning / 51 kids / 38 fitness**.
  - Grove Community Garden, Eugene: **36 VEVENTs / 33 future dates**, capped at
    the soonest **13** (October 25-January 17), Sunday **14:00-16:00 Pacific**
    across the DST change. Its GEO **30.246447,-92.006407** is in Louisiana;
    the exact LOCATION override uses the named garden's OSM way **1463243588**
    and publisher address **1605 Moss Street**. The publisher warns its recurring
    posting can miss cancellations. Source-config `attendance_note` prepends
    that instruction so it survives the sync's **800-character** prose cap;
    the original prose stays in the store and identity/link stay unchanged.
  - The full sync path matters too: address geocoding moved Grove's verified
    garden point about **251 m** north and Landrum's building point about
    **116 m**. The **11** verified ICS venue blocks now opt into the existing
    `coords_exact` contract; the ICS reader propagates it only from the selected
    venue block when explicitly `true`. Other calendars keep their existing
    geocoding behavior. Tests run the adapter through the real row builder with
    a deliberately wrong geocoder to prove both paths. The final live-geocoder
    validation keeps **391** curated points untouched and matches the remaining
    **20** Bike Works rows through **2** address variants in **1** batch request;
    its warehouse street-point refinement is **52.2 m**. All **411** rows survive.
  Holds: FamilyWorks lists a November 26 playgroup despite its published
  Thanksgiving closure; Wilsonville category 27 gives **1,314/1,405** future
  entries a **23:59** end; Parks Tacoma's API returns **403** (not retried).
  Repair Bank mixes warehouse, transfer-station and corporate sessions without
  collection-level event locations. Long Beach's Trumba feed has **411**
  VEVENTs but its **18** distinct physical locations remain unverified; do not
  count those as added. Scratch evidence is `.catalog-probe/oct22-*` locally.

- **A RELATIVE TEST DATE NEEDS THE OFFSET FOR THAT DATE.** On 2026-10-22 the
  Google Calendar test's `today + 13 days` is November 4, after Los Angeles
  changes to **UTC-8**. Its hardcoded **UTC-7** fixture represented **09:00**
  local while expecting **10:00**, the only failure in the **87-script** local
  gate. `test_gcal.py` now builds its source and parity-export timestamps with
  `ZoneInfo`, and explicitly checks summer **-07:00** and winter **-08:00**.
  The production conversion was correct and is unchanged.

- **THE COVERAGE REPORT NEEDS ONLY THE METRO BOXES AT A VENUE'S LATITUDE.**
  Measured 2026-10-17: indexing the **261** swept metro boxes by integer
  latitude narrows a surveyed point to about **4** candidate boxes, then runs
  the existing exact bbox and nearest-center tests. `test_coverage_rows.py`
  compares indexed and exhaustive results for every surveyed point in both
  `CONFIG` and `EXTRA_CONFIG`; country inference keeps its separate rules.
  Seven interleaved warm coverage runs on the final catalog had a median
  **0.1831 s** exhaustive and **0.1251 s** indexed (**1.46x** throughput), with
  the same **5,322** rows after duplicate CPL source removal. This reduces local
  curation work as source coverage grows; it adds **0** dependencies and makes
  **0** network requests.

> Part of mapsee-aggregator's agent notes — see `AGENTS.md` for the map. Read this file when the bug is about: `catalog_curate`, the ledger and its statuses, `_not_included`, sitemaps and robots, bot challenges, site builders vs calendars, calendar plugins, licences.
> Every note below was measured before it was written; keep the numbers when you edit.

- **FREE COVERAGE IS A MEASURED CITY GAP, NOT COMPLETE DISCOVERY.** On 2026-10-01,
  **121/121** supported city centers answered the public cached `categories_near`
  API: **121 GETs / 66,166 bytes / 26.6 seconds**, no stale or failed replies.
  Window: Oct 1-15 UTC; each square has a 35 km half-width, rather than the
  /free page's circular radius. **114 cities** have at least one `offer:free`
  label; **15 have fewer than 5**, including **7 with zero**: Budapest, Cork,
  Dunedin, Guadalajara, Monterrey, Pune and Tauranga. Counts include standing
  activities and overlap across neighboring metros; do not sum them into a
  global inventory. `catalog_free_city_coverage.json` preserves the snapshot
  derived from `Mapsee/src/cities.js`.
  - The batch adds **13 curated programs across 12 cities**: Cleveland, Kansas
    City, Richmond, Cork, Galway, Dunedin, Christchurch, Tauranga, Guadalajara,
    Monterrey, Budapest and Pune. Actual program -> EventStore -> production-path
    `build_rows` yields **260 unique rows / 0 network calls**, using verified
    venue points. Most are museum visit windows, not 260 separate organized
    events; the Dunedin tour and two Tauranga concerts are three one-off events.
    Preserve source links, paid-tour/exhibition exclusions, check-in requirements,
    gallery access limitations, approximate concert end times and holiday rules.
    Dated programs expire at verified boundaries; omit Nelson's Dec 31 visit
    because its early closing hour is unconfirmed. VMFA opens **365 days/year**:
    its weekly hours become **1 stable row instead of 42**. The three US museums
    fall from **108 to 67 rows**; museums with holidays retain dated schedules.
    Mexico's two museum schedules and Pune's museum are bounded to October,
    avoiding later unverified holiday hours. MUSA's published **Oct 16** museum
    night closes at **21:00**, last entry **20:30**; its regular closing window
    is excluded that day so one dated row carries the extended hours.
    Darshan's publisher confirms free
    entry for ages **3+**, daily **10:00-17:00** except Thursdays and hourly
    shows, but does not give a final-show/last-entry time: its **26 October
    rows** represent visitor windows, not invented individual show sessions.
    All **260/260** program rows and **20/20** retained library rows match the
    Python free tagger, whose pattern block passes parity with migration 0227.
    Age/booking restrictions stay visible; optional paid tours/donations also
    cause secondary priced/cheap tags, without changing the free base visit.
  - Hawai'i State Public Library System: its robots-allowed Tribe API yields
    **588 unique IDs / 12 pages / 3,721,600 successful body bytes**. `free_only`
    keeps **20 native zero-price physical events** and drops **568 unknown costs**
    before venue conversion. All 20 survive `build_rows` with source coordinates;
    production retains its usual Census batch refinement. Configure 50 rows/page,
    12 pages and 31 days: the server clamps 100 to 50. A page-four **500 / 2,482
    bytes** was followed by an ordinary successful 50-row request; no refusal was
    bypassed. Its live total changed **587 -> 588** during pagination. Configure
    `Pacific/Honolulu` so UTC midnight does not skip the current local day.
  - Holds: Toitu's robots challenge; Tauranga's screening vs paid non-resident
    gallery entry; Cabanas' current prices vs stale free-Tuesday claims;
    Montreal without established reuse permission;
    Louisville's robots denial; Vegas's robots/DNS failure; Lyon and Brighton
    without a supported feed. A Louisville page was accidentally fetched after
    its denial during research and was not used in curation.
  This is verified supply ready for ingestion, not proof that production already
  gained every row or that any city is exhaustive. Tauranga's Oct 16-17 concerts
  sit outside the snapshot's next-two-week window.

- **VOLUNTEERING NEEDS A SHIFT, A MEETING PLACE AND AN ACTIONABLE ORGANIZER LINK.**
  The 2026-10-01 volunteer batch adds **2 sources / 8 unique upcoming shifts**,
  verified through the production adapters and `build_rows`, without database
  writes. Cold source reads total **2 GETs / 33,032 decoded response bytes**;
  WHC's three rows need **1 Census batch POST / 2 unique address matches**.
  Santa Rosa's four verified address points are saved through the existing
  shared cache writer, preserving all **110** prior entries; neither adapter
  calls Photon or fetches an individual event page during these final probes.
  This is supply ready for the next ingest, not a production-row count.
  - Washington Hebrew Congregation: publisher category `hunger-project` keeps
    **3 food-packing/service sessions**, all 13:00-15:00 local. Oct 11 and Dec 13
    meet at JBSC, 11810 Falls Road, Potomac MD; Nov 22 Sunday Stuffing meets at
    Temple, 3935 Macomb St NW, Washington DC. No shared venue fallback is used.
    The **22,502-byte** API response contains both venues; Census places 3/3
    rows from 2/2 addresses in one request. Food packing welcomes ages 8+ and
    links registration; December still says registration coming soon. The
    November event's header/structured date agrees on Nov 22, while some
    donation-dropoff prose names older dates; do not infer those as shifts.
  - Santa Rosa Recreation & Parks: the published category 31 subscription has
    **16 VEVENTs -> 5 unique shifts**, with **11 titles excluded before geocoding**.
    Keep only `Park-A-Month Volunteer Program:` and `Santa Rosa Rural Cemetery
    Workday`; other city recreation events must not inherit `volunteer`.
    Oct 10/17, Nov 14/21 and Dec 12 all run 09:00-12:00 at four named park or
    cemetery street addresses. The **10,530-byte** initial feed GET becomes
    **304 / 0 body bytes** on repeat, retaining the same five rows and pins.
    The Oct 10 event provides tools/gloves, links Register and requires an
    accompanying adult for under-13s. Each displayed info link now reaches its
    exact event page rather than the subscription export (see adapter note).
  - Useful-looking leads were held: Eugene yielded **27** recurring work-party
    rows and **3** location-less matches, but its feed also emitted Dec 25
    without confirmation from the bounded December-page check; Sabil's and
    Cleaner Coast's existing-adapter runs kept **0**, with respectively
    contradictory venue information and missing event-level locations.
    Fayette-Spalding's linked ICS contained **15 past events / 0 future** despite
    current cleanup prose on its website. St Ambrose's robots and API both
    answered **502**, so no source was configured. Tzu Chi's official terms
    prohibit automated extraction without authorization; its measured JSON-LD
    yield was **0** before that finding, and its exact page is in `_not_included`.
    GoodGym is already configured: its licensed OpenActive feed kept **546**
    unique upcoming records from **867**, including food-bank and litter-pick
    shifts with native points and signup links; no duplicate source was added.

- **PUBLIC WELCOME EVENTS SHARE CALENDARS WITH PRIVATE SESSIONS AND NO-MEETING NOTICES.**
  The 2026-10-01 organization batch adds **3 sources / 20 unique upcoming
  events**, using existing Tribe, Squarespace and ICS adapters. Actual cold and
  repeat ingests each make **3 source GETs / 310,955 decoded response bytes /
  0 Photon calls**; preflight robots reads and one-time Census matches are
  separate. All 20 records carry coordinates and source links and retain
  `community`; Brooklyn's two also derive the existing `market` secondary.
  This is verified supply for the next ingest, not a production-row count.
  - Made New Makerspace, Omaha: **14 unique rows**, comprising **13 free Tuesday
    open houses** (Oct 6-Dec 29, 17:30-20:00) and the public Nov 10 Fir Lumber
    Rally. Publisher category **123** says members and non-members are welcome;
    category **127** is private. `include_categories: [123]` requests that
    category through TEC's documented CSV parameter, then checks returned IDs
    and slugs before applying any venue fallback. The ignored-query fixture
    keeps **2 public rows and excludes 4 private/unlabelled rows** across two
    pages, including a malformed private record; invalid scopes fail before
    fetching. One API GET is **152,750 bytes**. The Census match for 5366 F St
    supplies the coordinate; no per-event detail/category API fetch is needed.
  - Brooklyn Repair Cafe: **2 unique events**, Oct 25 and Nov 22, 10:00-13:00,
    at Another World, 629 Nostrand Ave. The bare Squarespace collection is
    allowed; its query exports are refused and never fetched. One listing GET
    is **127,548 bytes**. Its Census venue point fills both articles; the sync
    still performs its usual Census batch refinement for street addresses.
  - Rotary Club of Irvine: the official page invites visitors and links its
    Teamup meetings subscription. **28 VEVENTs -> 4 meetings**, with **21 past
    and 3 `NO Club Weekly Club Meeting` notices** excluded by `skip_title`.
    One feed GET is **30,657 bytes**, with no validator/304 on repeat. Photon
    returned 403 during a cold probe (**8 failed lookup attempts**); the exact
    shared LOCATION key is now saved through the existing geocode-cache writer
    from a Census match for 3 Ethel Coplen Way, Irvine CA 92612. That gives the
    four rows a verified address point with **0 runtime geocoding requests**.
    The calendar supplies their info link; no visitor price is inferred.

- **A CALENDAR THAT PARSES CAN SEND A LIBRARY ROOM TO ANOTHER STATE.**
  The 2026-10-01 hand-curation batch verified publisher calendar links and
  robots rules, then ran the production ICS adapter before adding anything.
  Cornelius Public Library's CivicPlus category 23 produces **115 unique
  upcoming rows within 90 days**, after the civic gate refuses **3 governance
  rows**, from **1 feed request + 3 initial Photon lookups** (10.5 seconds).
  A same-process repeat takes **1 feed request + 0 Photon lookups**, keeps the
  same 115 rows and takes 0.2 seconds. Preflight separately makes one robots.txt
  request and one official calendar-page request, both 200; the publisher page
  links the subscription and its robots rules allow the page and feed.
  Its street address is 1370 N Adair St, and the room/address queries land at
  the library. It is configured as `learning`, with the civic marker and no
  geocode suffix; existing persistent geocode and conditional-feed caches still
  apply. This is measured ingestable supply, not proof those rows are already
  in production Supabase.
  Truro's main calendar has **105 VEVENTs, 72 within 90 days**, but `LOCATION`
  `-` acquired a town pin with a suffix and a Serbia pin without one; its
  Highland Center address acquired a Pennsylvania pin. Truro Youth adds only
  **8 distinct UIDs beyond 8 overlaps** with the main feed. Brockton Teens has
  **11 upcoming VEVENTs / 9 stored**, but two room strings for one branch
  geocoded 3.4 km apart. All three feed URLs are recorded with their
  measurements in `jsonld_sources.json._not_included`, the existing cross-type
  decline registry; `ics_sources.json` is a bare feed list, not a registry.
  These are placement failures, not robots refusals. Reconsider when the source
  or adapter can place the actual locations, rather than publishing a guessed
  branch pin or spending the same discovery requests again.

- **THE MAP CAN BE ASKED WHAT EACH DOOR SHOWS, and it answers the question the
  coverage report cannot.** `mapsee.me/api/near?fn=categories_near` with a
  bbox and a `ws`/`we` window returns per-category counts off the live
  projection - what the CLASSIFIER produced, which the thin-ground note below
  says the database does not expose per category. It does, per box. Measured
  2026-09-24 over all 261 swept metros (+/-0.25 degrees, events starting in the
  next 14 days, one throttled request each): fewer than 5 `kids` events in
  **178**, none in 108; `arts` thin in 141, `sports` 134, `running` 118,
  `party` 117, `volunteer` 105, `community` in only 15. Germany's kids door
  was thin in 13 of 14 metros while its median metro held 243 community
  events, France's in 12 of 13 (median 265). And the label count cannot see
  any of it: `kids` read 46 sources before this session added 38 library
  systems whose programmes are storytimes by the thousand, and 46 after,
  because the systems are filed `learning` and the rows classify themselves.
  Aim a curation run at the census, not at the report. A 24-metro read of the
  kids layer itself (`events_near`, `cats=kids`) is what found the Meetup
  noise in `classification-and-categories.md`; the per-door count alone would
  have called New York's 41 rows supply.

- **THE OSM WALK CAN BE PINNED TO A KIND, AND A PINNED WALK IS 40 METROS A RUN,
  NOT 3.** Asked 2026-09-21 for "the schedule of every community centre": the
  full `discover osm` sweep had already landed **125 community-centre and 45
  library calendars** among its 1,016 OSM-found sources (Barcelona 11, Basel 10,
  Paris 10, Warsaw 10 ...), but at 3 metros a day it stood at metro **42 of 261
  (Milan)** with the whole US — where the amenity pins were just widened — sorted
  last. `--kinds community_centre,library` (workflow input `osm_kinds`) narrows
  the Overpass union to those kinds via `kind_keys()`, read off `OSM_SELECTORS`
  so the two cannot drift, and keeps its OWN cursor slot
  (`osm|community_centre,library`) so it never moves the full sweep's place.
  Cost measured locally on Hong Kong: **43 venues, 75 seconds**, 31 of them
  already `known-dead` in the shared ledger. The first live run (35697117316,
  2026-09-22) corrected that sample: **31 of 40 metros in 55 minutes, 3,312
  venues** (Brussels alone 422, Warsaw 262, Helsinki 261), 2,391 of them
  known-dead and skipped without a request, **20 candidates, 7 verified and
  merged** (Lokalhus Syd, Sellon kirjasto, KVIC Brno-Vinohrady ...). So the
  walk's 40 (the 09:30 cron ran it until 2026-10-24) is a ceiling the budget cuts to ~30, the unread nine
  come round next run, and the globe takes about nine runs. An unknown kind raises,
  because a pin that silently matched nothing would report a clean empty sweep
  (the parkrun shape).

- **The coverage report invented 26 of the 60 countries it claimed.** It is not
  a status page: its thin-ground ranker decides where the next curation run
  spends its budget, and `coverage --json` is the only record of whether the
  catalog grows. Four defects fed it at once, found 2026-09-06 by reading one
  report. (1) `ALL_TYPES = sorted(CONFIG) + sorted(EXTRA_CONFIG)` listed jsonld,
  mylisting and venuepilot twice — they are declared in BOTH tables over the
  same file — and `_coverage_rows` walked both paths: 107 sources counted twice,
  1702 reported against 1595 real, a 6.7% inflation carried by every
  `total_sources` in `coverage_history.jsonl`. (2) `_rows_parkrun` iterated
  `countries`, a MAP of parkrun's numeric country id to an ISO code, as a list —
  all 20 countries filed under names like "97", "3", "85", each tripping the
  "0-2 sources" FLAG, while the 20 real ones read as having no running supply at
  all against ~2,965 weekly events. (3) `default_country` was used raw and the
  configs use two conventions (gancio writes "DE", mobilizon writes "Germany"):
  15 sources split into six phantom rows, and "CA" with 1 source was FLAGged as
  needing feeds three lines under "Canada" with 36. (4) Nothing consulted
  `_url_country`, which has been in the file since the ccTLD work, so 539 of
  1702 rows (32%) sat under "?" — indistinguishable to the ranker from a country
  with no feeds. Fixing all four: `?` 539 -> 178, countries 60 -> 37, Sweden 14
  -> 51, Denmark 22 -> 48, New Zealand 16 -> 53, Australia 46 -> 84. That fix
  then sat uncommitted until 2026-09-14, and main fixed (2) and (3) on its own
  meanwhile (`_iso_countries`), so (1) and (4) were still live when it landed:
  on a4bb0cf's configs the report counted 2,975 rows where one walk gives
  2,809 (jsonld 328 for 164 entries) and filed 734 of them (24.7%) under `?`.
  After, with four spam hosts also retired from `mobilizon_sources.json`: 2,805
  rows, 200 under `?` (7.1%), Belgium 28 -> 66, Sweden 16 -> 53, New Zealand 17
  -> 53, Canada 38 -> 73. None of it ever failed a run; the arithmetic of a
  growth metric is exactly what a green run cannot check, which is why
  `test_coverage_rows.py` pins the invariants (no type counted twice, no country
  that is a number or a bare ISO code) rather than today's totals.

- **The best location data in the catalog was invisible to the report: 824 of
  840 surveyed venues read as metro "?".** `_locate` reads a source's NAME and
  its `geocode_suffix`, and that is all an ics-shaped config carries — but 840
  entries place themselves with a `venue` block instead, a surveyed OSM point
  with an address. Measured 2026-09-20: lat/lon on 836 of them, a city on 399,
  a country on 132, and the report could read none of it. That is 26% of the
  catalog, and it is every source the venue walk has ever proposed: "Nectar
  Lounge, Seattle WA" read as metro ?, country ?, which the thin-ground ranker
  cannot tell apart from a country with no feeds. `_locate_entry` now falls
  back, in order of how directly the thing was observed — `_metro` (868 of
  them), the venue's stated city/region/country, then the surveyed point — and
  metro "?" goes 1,004 -> 133 while country "?" goes 276 -> 219, with ZERO rows
  moving from one named country to another.

- **A METRO BBOX IS A SWEEP RADIUS, NOT A BORDER, and letting geometry name the
  country got 24 rows wrong.** The first version of the fallback above took the
  country from whichever swept metro's bbox contained the venue's point. It
  located 820 of 824 — and moved Musee de l'Impression sur Etoffes (Mulhouse,
  `.fr`) into Switzerland via Basel, De Muziekgieterij (Maastricht, `.nl`) into
  Belgium via Liege, Hans-Peter Porsche TraumWerk (Bavaria, `.de`) into Austria
  via Salzburg, and three Geneva-adjacent French venues into Switzerland. Every
  one was a border case the ccTLD already had RIGHT. `_metro` has the same flaw
  for the same reason: it records which sweep found the venue, not where the
  venue is. So the rule is split — geometry and provenance may name the METRO,
  and only a statement ABOUT THE VENUE (its own `venue.country`, or its city and
  region together) may name the COUNTRY. Everything else still falls through to
  the ccTLD rescue, which is where it belongs.

- **`_rows_jsonld` must not start calling `_locate`.** Adding the venue fallback
  to the generic path was safe; wiring the same call into the jsonld expander
  was not. `_locate` reads a name's parenthetical as a city and defaults it to
  the United States, so "i45 (industrie 45)" — a club in Zug — became a US
  metro called "industrie 45". The expander keeps its original country rule
  (ccTLD, then the US only when the NAME scan found a US metro) and takes only
  the metro from the new fallback. The US default has to stay keyed to the name
  scan rather than to the metro, because the metro can now come from a Swiss
  venue block and "metro is known, therefore American" would then be false.

- **Three registries that are not ccTLDs and still name one country.** `.cat` is
  Catalonia's sponsored TLD and every holder is in Spain — 14 rows, and it is
  why the metro table read "Barcelona ?" beside "Barcelona Spain". `.gov` and
  `.edu` are US-restricted registries; everywhere else uses gov.uk, gov.au,
  edu.au, ac.uk, which the table already resolves through their real ccTLD. 50
  rows between them. The surrounding rule still holds for `.org`, `.com`,
  `.net`, `.eu` and `.social`, which say nothing: those are the 217 rows that
  remain "?" and they are honest.

- **Six countries the report FLAGged as thin were reachable by no backend at
  all, so the flag could never be closed.** Measured 2026-09-20 by crossing the
  coverage rows against `metros_global.json` and `CITY_CLASSES`: Iceland,
  Jamaica, Lithuania, Malaysia, Puerto Rico and Slovenia each had exactly ONE
  source, and in every case it came from a global feed (parkrun, bikereg, a
  Mobilizon instance) rather than from anything that went looking. The ranker's
  advice for them is "broaden metros and categories", and there was no metro
  list and no city class to broaden. Five now have a civic walk — Iceland 77
  cities (reykjavik.is), Lithuania 112 (vilnius.lt), Slovenia 40 (Ljubljana),
  Malaysia 40 (Kuala Lumpur), Jamaica 2 from 8 rows (ksac.gov.jm) — plus South
  Korea (Seoul) and the UAE (Dubai, dm.gov.ae), which the OSM venue walk swept
  but the town walk never did. All seven sort to the FRONT of the thinnest-first
  rotation, so they are the next seven civic runs.

- **Puerto Rico is not missing, it is absent from the data.** Its
  `municipality of Puerto Rico` class answers in 43 seconds with ZERO rows: the
  78 municipios are in Wikidata, but not carrying an official website and
  coordinates and a population together, which is what the walk needs. Hong Kong
  has no settlement class to name at all — it is one city whose subdivisions are
  districts, and the OSM venue walk already sweeps it. Neither is worth another
  attempt without new evidence.

- **Adding a country to CITY_CLASSES and not to COUNTRY_NAMES ships the bug the
  suffix work existed to fix.** Caught on the first live verification of the new
  batch: Jamaica's geocode suffix came out `, Kingston, JM` — an ISO code, the
  exact shape that filed twenty Swiss venue calendars under the United States.
  `cityclass` prints the suffix for this reason, which is how it was seen before
  anything shipped. The two tables are asserted in step at import and pinned by
  a test.

- **The thin-ground ranker counts LABELS, not supply, and the label is
  `community` by construction — so the four starved categories cannot be fed by
  the backends that are actually growing.** Measured 2026-09-20 over all 51 runs
  in `coverage_history.jsonl` (20260810 -> 20260920, 901 -> 3,164 sources).
  Of the +2,263 grown: **community +1,579, seventy per cent of everything**,
  then learning +176, arts +144, fitness +104 — against kids +24, outdoors +26,
  running +21 and **volunteer +4**. The four the ranker points every gap sweep
  at took 3.3% of six weeks of growth, and `running`'s +21 is one jump on
  20260825 that is the parkrun expansion, not a sweep. The cause is structural,
  not a bad query list: 993 of the 1,139 civic-discovered sources (87%) are
  `community`, because `to_candidate` files ics/tribe/mylisting under
  DEFAULT_CATEGORY and the ONLY path that reads a programme's own name —
  `civicplus_candidates` -> `category_for_feed` — exists on CivicPlus, which is
  a US platform. So the twenty countries added to CITY_CLASSES will deliver
  essentially 100% `community`, and `volunteer` will still read as starved.
  **A whole town's calendar IS mixed, so `community` is the honest label** — the
  events inside it reach the right door through the promotion regexes in
  mapsee_supabase_sync, not through the config. Which means the ranker is
  measuring the wrong thing, and no amount of curation will move its numbers.
  The obvious cheap fix DOES NOT WORK, and it was measured rather than assumed.
  The Events Calendar exposes its category list — 18 of 24 civic-discovered town
  calendars answered `/wp-json/tribe/events/v1/categories` — so giving Tribe the
  treatment CivicPlus gets looks like the same trick played worldwide. It is
  not: of 142 distinct category names across those 18, **96 (68%) are local
  vocabulary no word list can hold** ("Route 66", "CAC", "Band Comp", "Healthy
  Point", "Attractions", "Awareness"), 34 are governance the deny list already
  refuses, 7 happen to BE a lens key, and `category_for_feed` recovers exactly
  5 — two learning, two kids, one volunteer. That is the same wall the note
  above `CIVIC_DENY_RX` describes from the other side: governance vocabulary is
  small and stable, programme vocabulary is unbounded and local. A few names are
  worth having anyway ("Arts & Culture" and "Arts/Culture" are arts, "Athletics"
  is fitness, and the ampersand is the only reason the first is dropped today),
  but that is a handful, not a fix. The real one is to rank by what the
  CLASSIFIER produced per category rather than by what the configs declare —
  which needs a per-category count the DB does not currently expose, since
  `stats_snapshot_all` is per SOURCE. Until then, read `volunteer: 13` as "13
  feeds SAY volunteer", never as "the volunteer door is empty".

- **Where the events actually go is not where the config says.** The tribe
  adapter already reads each event's own categories and passes them through
  `norm_categories`, which keeps only names that are ALREADY a lens key and
  drops the rest — so the platform's own labels are lost at ingest and the sync
  never sees them. That is why the 7 of 142 that survive are the ones spelled
  exactly "Arts", "Community", "Food", "Outdoors". Anything richer has to come
  from the promotion regexes reading the event's TITLE, which is what
  `mapsee_supabase_sync` does and is the reason a mixed town calendar still
  fills the right doors.

- **A whole-file ledger write silently loses a concurrent writer.**
  `_save_ledger` dumped the in-memory copy over the file, and every sweep loads
  the ledger once at the start and saves it minutes or hours later — so
  anything another run wrote in between is gone. Measured 2026-09-20: a
  `ledger --offsite --refresh` that had loaded the file dropped ten
  neighbourhood-association probes another session had written while it ran,
  all dated the same day. Nothing errored, nothing was reported, and the next
  sweep would simply re-probe ten sites already answered. It re-reads and
  merges now, with `_merge_ledgers` — the rule `cmd_reapply` has always used
  for the same collision, more recent probe wins a shared URL. Nothing deletes
  from the ledger, so a union cannot resurrect something removed on purpose.
  This matters because the repo's working mode reaches it: more than one agent
  works the same checkout.

- **`offsite:<host>` recorded the host and threw away the LINK, which is the
  only part anything could act on.** 358 venues in the ledger were probed,
  found to have a calendar, and filed as failures naming the platform: facebook
  158, instagram 77, eventbrite 46, ticketmaster 24, humanitix 21, tickettailor
  9, trybooking 6, universe 6, linktr.ee 3, dice 3, meetup 2, axs 1. The note
  above `OFFSITE_HOSTS` already calls this "the only measurement this repo has
  of what venues WORLDWIDE actually use", and it is — but an id lives in the
  URL and nowhere else, so the tally could never become a source. `find_calendar`
  keeps `offsite_url` now, `ledger --offsite` reads it, and `--refresh`
  re-probes the ones recorded before the change (one GET per KNOWN venue, no
  Overpass, no discovery — the ledger's 90-day TTL would otherwise hide them
  for three months over a one-line fix).

- **Almost none of it routes, and that is the finding.** Harvested 37 links on
  2026-09-20 and checked each platform against its own adapter rather than
  against the intuition that "we already ingest that". EVENTBRITE, the biggest
  routable-looking pile at 46, does NOT: `mapsee_ingest_eventbrite`'s header
  states that `/o/<slug>-<id>` profile ids are a different id space from the
  organization ids the API serves and that organizer-scoped fetching 404s, and
  its `organizers` list is documented as "NOT fetched". Four real `/o/` ids were
  harvested (Georges River Libraries 7982128494, Glenorchy Library Tasmania
  6685743883, Pilar 18004751158, Rochester Hills Museum 31205740733) and were
  NOT added, for that reason. Ticketmaster and Meetup are already swept
  nationally by metro, so a venue found this way is covered before it is
  configured; AXS needs partner credentials this project does not hold;
  facebook and instagram are two thirds of the tally and have no API we may
  read; humanitix was assessed in August. What is left is DICE, and only as a
  `/venue/<slug>` link — an `/event/` link names a night, not a room.

- **A plugin's footer credit was being read as "this venue's events are
  elsewhere".** Only visible once the link was recorded: Eventbrite's WordPress
  plugin puts `eventbrite.com/l/wordpress?ref=wpfooter` in the site footer, and
  a footer is on every page. Two of the 24 harvested eventbrite links were that
  or a bare `eventbrite.co.uk/` brand link — about 8%. It is not a cosmetic
  miscount: `offsite:` parks the venue in the ledger as dead for 90 days, so a
  venue whose own calendar the probe simply failed to find is retired on the
  strength of a plugin credit. `_offsite` now refuses a bare host and an `/l/`
  path.

- **A re-probe is also how you learn a site has GROWN a calendar.** One of the
  60 re-probed (Buchhandlung List) now serves its own JSON-LD and no longer
  reads as offsite at all; `--refresh` reports those rather than scraping the
  old page for a link, and leaves them for the next sweep to propose properly.

- **The one backend that can find a whole town's calendar anywhere on earth had
  one country in it, and 20 more were measured in an afternoon.**
  `catalog_discover_civic` says in its own header that it "works the same way in
  every country that has the class", and `CITY_CLASSES` held a single entry
  while the cursor read `{"country": "US", "offset": 2140}` — so every civic run
  since the file was written walked further down the same list of US cities. It
  is also the richest backend here: two 40-city batches returned 64 verified
  sources carrying 44 local-music events, 57 festivals and parades, 40
  block-party-shaped events and 58 market days, against a Socrata sweep that
  measured ZERO event-shaped datasets for "block party", "street fair" or
  "community festivals". Measured 2026-09-19/20, each with the query the file
  actually runs: 40 of 40 cities for every one of CA, GB, IE, AU, NZ, DE, NL,
  BE, CH, AT, SE, NO, DK, FI, ES, PT, MX, JP, ZA and IN, and the site each
  returns is the real town hall (toronto.ca, london.gov.uk, stadt-zuerich.ch,
  berlin.de, lisboa.pt, joburg.org.za). The rotation then orders itself: with
  the live catalog the first eight runs go to Portugal, Japan, South Africa,
  Mexico, India, Norway, the Netherlands and Spain, and the US sorts last with
  its 2,140 cities of walking intact.

- **ONE CLASS IS A US LUXURY, and the seed towns you pick decide what you get.**
  5,770 American cities are all `city in the United States`; nowhere else is
  like that. Canada's settlements-with-a-website split across `municipality`,
  `city or town of Quebec`, `town`, `parish municipality`, `village` and a class
  per province — naming one takes 652 of ~1,500 and misses Toronto. And a
  country's classes cannot be read off a few towns alone: four German seeds
  (Regensburg, Göttingen, Konstanz, Bamberg) proposed `college town` and
  `compact city` and never `municipality of Germany`, which is what ordinary
  German towns are in — and ordinary towns are where the community calendars
  are. Two generators, unioned: the Action API's `wbsearchentities` for the
  phrase ("municipality in Germany" -> Q262166), and `P31` off mid-sized seed
  towns. Mid-sized because a capital is often in a class no other town shares.
  Both halves need filtering: the phrase search matched "City of Canada Bay" —
  an Australian council — for Canada until the label had to END with the country,
  and Mississauga's own `P31` includes `weather station` and `federal electoral
  district`, and an electoral district has a population AND a website, so the
  verification query cannot tell them apart afterwards.

- **Forty rows is not forty cities, and in Switzerland it was two.** A row from
  the civic query is a (city, class, population statement) combination, so a
  country whose classes overlap and whose towns carry a population series
  returns the same town many times. Measured 2026-09-20 over a 40-row page: the
  United States 40 cities, Denmark 37, Portugal 38, Norway 37 — but the United
  Kingdom 29, New Zealand 25, India 23, Canada 20, Austria 19, Mexico 19, Japan
  16, Belgium 12, South Africa 9, Finland 4 and **Switzerland 2**. A civic run
  meant to probe forty Swiss towns probed two, and the rotation only comes back
  to Switzerland once a turn of a 21-country wheel. `cities()` now pages until
  it has `limit` DISTINCT cities (cap `CITY_PAGES_MAX`, three), which is the
  cheap half of the fix; the expensive half — asking SPARQL for one row per city
  — means GROUP BY and SAMPLE around the label service, which is where these
  queries start timing out. Live after: Denmark 109 cities in 120 rows, Belgium
  60 in 120, Sweden 40 in 40 and one page, because it stops as soon as it has
  enough.

- **A cursor over ROWS cannot be advanced by a count of CITIES.** The partial
  read — a batch cut short by the civic step's ten-minute deadline — used
  `offset + read`, and `read` is cities where the offset is rows. With paging
  the two diverge by however many duplicates the batch held, so after three
  Danish cities the cursor moved three rows and the next run re-read the same
  head. Each city now carries `_row`, the row it FIRST appeared at, and a
  partial read advances to the first UNREAD city's own row: proven on a
  synthetic batch whose third city really is 40 rows in, where the old rule said
  3. A batch from an older cursor that has no `_row` falls back to the old
  arithmetic rather than guessing.

- **Five countries time WDQS out, and they have a structure in common.** France,
  Italy, Poland, Czechia and Brazil each answered 500 or 504 to three attempts
  over two days. They are the countries whose settlements are tens of thousands
  of small municipalities — France alone has ~35,000 communes — so `ORDER BY
  DESC(?pop)` has the largest set to sort before `LIMIT` sees any of it. They
  are LEFT OUT rather than listed hopefully, which is CITY_CLASSES' own rule. A
  population floor is the obvious next thing and is UNMEASURED: one attempt at
  `FILTER(?pop >= 3000)` for France answered 500 after 103s, on a day the
  service was also refusing healthy queries — the US query that has always taken
  1.9s answered 504 twice — so it proved nothing either way. Brazil is the one
  worth the most: `mapasculturais` is its only other supply. Re-measure any
  country with `python catalog_curate.py cityclass <ISO>`.

- **The governance filter was English-only, and the civic walk now leaves the
  US.** `CIVIC_SUMMARY_RX` is what `governance_heavy` reads a feed's SUMMARY
  lines with, and it is the ONLY thing standing between a town hall's meeting
  schedule and the map — a council calendar passes the name test, verifies
  perfectly, and lands as twenty `community` events. Its English half was built
  from what live sweeps proposed (Woodbury's Holidays, Mount Vernon's IDA
  Calendar, Mansfield's 70 bare holiday names). The rest is VOCABULARY and is
  labelled as such in the file: nothing has swept a German town yet. What makes
  writing it down safe rather than a guess is `governance_heavy`'s own floor —
  two thirds of a feed's SUMMARY lines must match before anything is refused —
  so only unambiguous COMPOUNDS are listed. `Gemeinderat`, `conseil municipal`,
  `gemeenteraad`, `consiglio comunale`, `kommunfullmäktige`, `reunião de
  câmara`, `sesja rady`, `zastupitelstvo` each name one thing; a bare `Sitzung`,
  `réunion` or `möte` is the word "meeting" and would refuse a reading group.
  `test_discover_civic.py` pins both directions, including the Brazilian book
  club whose entries say `Reunião`. Replace this with a measurement the first
  time a non-US sweep produces one. The same asymmetry the English list
  documents applies: governance vocabulary is small and stable, programme
  vocabulary is unbounded and local, so the list names what we are sure we do
  NOT want.

- **Three curated files were in neither config table, so the report read them
  as empty ground — and each one was a country it was FLAGging.** `coverage`
  walks `CONFIG` and `EXTRA_CONFIG` and nothing else. Measured 2026-09-19:
  Brazil was FLAGged "no arts, community, fitness, kids, learning feeds yet"
  while `mapasculturais_sources.json` holds the two state registers that are, in
  AGENTS.md's own words, the only source that puts anything on the map there
  (one measured at 329 genuinely future occurrences); the United Kingdom was
  FLAGged for `volunteer` while GoodGym, a national volunteering network, is
  entry seven of `openactive_sources.json` — one of the nine curated volunteer
  sources on earth; and `learning` counted 244 without the six BiblioCommons
  systems behind 28,314 upcoming programmes. Three expanders later: 3,131 rows
  -> 3,155, Brazil 14 -> 16 with `community` no longer zero, UK 64 -> 76 with a
  `volunteer` row, Canada 74 -> 76. `coverage_history.jsonl` carries that as a
  step, not growth. None of the three can go in `CONFIG` — that table is what
  `verify` and `merge` PROBE, and these are hand-curated adapters, not
  candidates a sweep can propose. `country` and `city` were added to
  `bibliocommons_sources.json` for this: two of the six systems are Canadian
  (Edmonton, Vancouver) and the adapter reads neither key, so inferring the
  country from the library's NAME would be a guess about exactly the thing the
  report exists to state.

- **The report read the whole world as the United States, 115 sources of it.**
  Measured 2026-09-19 over 3,131 live rows. `_parse_place` knew two spellings of
  a place: a two-letter US STATE code, and a country in `_COUNTRY_ALIASES` — a
  17-entry hand-written table. Everything else fell through to "the last comma
  part is the metro", and `_locate` then applied the bare-`(City)`-is-US
  convention on top, so the country's own name or code BECAME the metro and the
  country became the US. 103 rows ended in a foreign ISO code (`, Zurich, CH` —
  20, then Stockholm 10, Brussels 10, Sydney 7, Paris 6, Oslo 6, Copenhagen 5,
  Warsaw 5, Madrid 5, Brno 3, Auckland 2, Vienna 2, London, Winnipeg, Dublin)
  and 12 more in a country name the alias table happened to lack (Sweden 3,
  Italy 2, Hong Kong 2, Norway 2, Spain, Finland, Denmark). That is where the
  `*CH 20`, `*SE 10`, `*BE 10` and `*Wien 9` rows in the metro table came from.
  Fixing it: US 1,882 -> 1,784, Switzerland 80 -> 100, Sweden 53 -> 66, Belgium
  73 -> 83, Norway 15 -> 23, Denmark 48 -> 54, Spain 22 -> 28, Czechia 21 -> 24,
  France 52 -> 58, Australia 84 -> 92, Hong Kong 3 -> 5. The direction is the
  point: it inflated the one country the ticketing APIs already blanket and hid
  real supply in eleven that read as thin ground. `_country_named` resolves all
  three spellings and `_ISO_COUNTRY` — which already knew every one of these —
  is read both ways round. The US-state branch still runs FIRST and must: `CA`
  in a geocode suffix is California, `DE` Delaware, `IN` Indiana.

- **894 more rows named a STATE where the metro belongs.** Same defect, other
  half. The civic backend writes `geocode_suffix` as `, City, Region` and
  Wikidata's region label is the full name, so `, Eau Claire, Wisconsin` parsed
  as metro "Wisconsin" — and `_US_STATES` is codes only, so the full names were
  not states to it. The country came out right by accident, via the bare-token
  US default. That was the entire top of the metro table (`*Texas 173`,
  `*Florida 125`, `*California 76`, `*Minnesota 71`), a report claiming 173
  sources in one "metro" that is a state with a hundred towns in it. With
  `_US_STATE_NAMES` in the same branch, 1,209 metro rows now name the actual
  city (Shawnee, Mansfield, Lakeville, Idaho Falls, Royal Oak, Poway). "New
  York" is the one name that is legitimately both, and 11 rows carry it as a
  metro correctly.

- **A two/three-letter token in a source's name is an acronym, not a city.**
  `_locate` preferred the name's `(...)` over the geocode suffix, which is right
  for "(DC metro)" and wrong for "Eau Claire — Redevelopment Authority (RDA)",
  "Centre Franco-Iranien (CFI)" and a gancio entry spelling its parens
  "(US, IL)". Each became a US metro with one source in it — the exact shape the
  thin-ground ranker chases and sends a run at. `_looks_like_a_code` refuses
  both that and the metro slot generally, so `, Winnipeg, MB` and `, SA` fall to
  the ccTLD rescue instead and come back Canada and Australia.

- **Both generators now SPELL THE COUNTRY OUT in the suffix they ship, so the
  rescue above stops being needed.** The venue backend built its metro label as
  `f"{name}, {ISO}"` and that label is the geocode_suffix floor for every ics
  candidate a metro proposes — `, Zurich, CH` was written into
  `ics_sources.json` 20 times, and it is not just unreadable by the report, it
  is a suffix a geocoder has to guess at. `metros()` carries `country_name` from
  `metros_global.json`, which has held it all along. The civic backend wrote no
  country at all, which was true while it swept one: `, Issaquah, Washington`
  means the US to a US-default geocoder. `, Bern` does not mean Switzerland to
  one — Bern, Kansas, Bern, Indiana and Bern, Idaho are all real. US towns keep
  the two-part form 900 shipped sources already use; everywhere else gets the
  country. The cursor still keys on the ISO code via `metro_key`, so none of
  this moves the walk.

- **An ISO code with no name in `_ISO_COUNTRY` becomes a country.** `IS` and
  `JM` reached the report as two countries called "IS" and "JM", each with one
  source and each FLAGged as needing feeds — a gap invented by a lookup miss.
  They are the only two codes any config declares that the table lacked;
  `test_coverage_rows.py` now walks every `*_sources.json` and fails on the next
  one.

- **The curation ledger records candidates too.** Most `"status": "fail"` rows
  are URLs that were probed and rejected — that is the process working. Only the
  ones still present in a `*_sources.json` are regressions; `configured_dead()`
  in `mapsee_health_check.py` is what separates them. The schema key is
  `"status"`, not `"ok"` — discovery filtered on the latter for months and so
  never filtered at all.

- **`status` has THREE values, and `empty` is not `fail`.** A feed that parses
  fine with nothing upcoming is a venue between seasons, not a broken feed;
  recording both as `fail` is why FEED_DOWN reported 15 configured regressions
  when six were genuinely broken. `_status_for()` decides. Discovery skips both
  (proposing a source that ingests zero is the same waste either way); only
  `fail` is a regression, and only `fail` is worth retiring from a config.

- **The audit retries; candidate verification does not.** Re-probing the 15
  feeds the audit had marked dead-while-configured found four answering
  normally, all four having failed on a ReadTimeout or a 403. A `fail` on a
  CONFIGURED feed parks it for 90 days and reports it as a regression, so it is
  worth a second look; a fresh candidate that times out costs nothing to skip
  and comes round again next week.

- **AN EMPTY CIVICPLUS CATEGORY AND A DELETED ONE ARE THE SAME 474 BYTES, SO
  THE SITE'S OWN LIST DECIDES (2026-10-29).** `www.urbandale.org`'s catID=34
  (Library Events, on the site) and catID=99987 (never existed) both answered
  HTTP 200, text/calendar, 474 bytes, 0 VEVENTs. `verify_ics` called both
  "0 vevents / 0 future" and `_status_for` filed both `fail`: 82 of the 130
  configured feeds FEED_DOWN listed that day were CivicPlus categories saying
  exactly that, of 1,275 CivicPlus feeds configured. `/iCalendar.aspx` lists
  every live category, quiet ones included (Urbandale's 9 held 34, 38 and 39,
  all three empty). Now a CivicPlus feed (`iCalendar.aspx?catID=<n>`) that is
  a VCALENDAR with no VEVENT reads that list once per origin per run, robots
  asked first, and `civicplus_verdict` decides: listed is `empty` ("catID 34
  still listed on /iCalendar.aspx as 'Library Events'"), gone is `fail`, an
  unreadable list stays `fail`. The verdict carries its status (`Verdict`),
  not a wording `_EMPTY_RX` happens to match; no other platform's verdict
  moved, and `verify` still never proposes an empty candidate. Live that day,
  production UA, >= 1.1 s between requests to a host: 15 flagged feeds on 8
  hosts went 14 `fail` -> `empty` (every catID still listed; Redmond 12
  categories, La Porte 7, Indianola 8, Huntington Park 10) and 1 to `ok`
  (Redmond's Environmental Sustainability had 1 future event again); catID
  99987 came back `fail`, "no longer listed (9 categories are)". Three more
  flagged hosts (gloucester-ma.gov, casagrandeaz.gov, braintreema.gov) had an
  unreachable robots.txt from this container and were not fetched.
  `test_curate_audit.py`.

- **A VERIFIER THAT READS DATES ITS OWN WAY REJECTS WHAT THE ADAPTER INGESTS.**
  `verify_opendata` took a start value's first ten characters as an ISO date,
  so City of Calgary's `next_date_times` ("October 27 2026 1 - 4 p.m.") was
  "not a date column (sample: 'October 27')" in the 2026-10-18 audit while
  production kept 9 of 9 rows on 10-25 and 10-27 and 12 of 13 on 10-28, and
  FEED_DOWN reported a working source. It now dates a row with
  `mapsee_ingest_opendata._iso_parts` and counts it future when the adapter's
  past-event drop would keep it (its end date, else its start). Live
  2026-10-29: Calgary went `fail` -> `ok` ("3 rows, sample: Coffee,
  conversations & community - Acadia Aquatic & Fitness Centre"), and the other
  12 opendata datasets were `ok` before and after. A value the adapter cannot
  date ("October 27" with no year, "TBD") is still "not a date column".

- **244 CONFIGURED FEEDS FEED_DOWN, 188 OF THEM NOT DEAD: 125 QUIET, 49
  WORKING, 14 FIXED; 53 RETIRED, 1 HELD, 2 LEFT TO THE AUDIT (2026-10-29).** Round 1
  took the 130 the health check listed (ics 129, opendata 1); round 2 the 114
  it had never seen, because `configured_dead()` did not read configs shaped
  `{"sites": [...]}` (tribe 69, jsonld 38, mobilizon 5, squarespace 2;
  health-and-monitoring.md). Every flag came from the 10-18 audit (the 10-25
  one timed out without committing). Evidence per feed: production's own line
  (runs 138-144, 10-23 to 10-28), the audit on a GitHub runner, a recheck from
  another network with the production UA (robots.txt first, its Crawl-delay
  honoured), and for a fix the verifier again at apply time plus a dry run
  through the adapter. A second agent told to refute each verdict corrected 3
  of 130 and 6 of 114; a final review of round 1 found 15 faults, applied in
  a corrections pass, and one of round 2 found 9 more, resolved here (below
  and ci-and-jobs.md). GitHub's view decides.
  *Quiet* (125 `empty`): 70 CivicPlus categories still listed on their site's
  `/iCalendar.aspx`; 36 The Events Calendar sites whose REST route answers 200
  JSON with an empty `events` list and which held 1 to 146 events in the past
  year (Saint Boniface Museum 109, Tempio Ten Shin 146 weekly zazen sittings);
  6 more whose `?ical=1` answers 404 or 0 bytes between seasons; 3 Google
  calendars read through the API; 2 Mobilizon instances answering with past
  events (Bosvreugd 92 since 2025-01-01, litera.tools 10); 3 jsonld agendas
  between events (Modern Events Calendar printing its no-events text on New
  Rock and MEERGroen, Lambda's 4 past); 5 other valid empty VCALENDARs.
  *Working* (49 `ok`): production read them that week. Lakeville Heritage
  Center 300 per run, Nashville Public Library 206-209 of 250 (audit 503),
  LGBT Community Center of Greater Cleveland 462-468 (audit 403, and in run
  144 one of 40 tribe sites with a one-day 202; 0 in runs 140 and 143), Le
  Kalepin 109-121 and Mobilizon Italia 55-70 (audit ReadTimeouts), Forterra
  (BEGIN:VCALENDAR at character 8,120). 18 Wix listings the audit read as "no
  schema.org Event blocks found" (18 of the 65 Wix-pattern entries it probed):
  production kept events from each (Teatro Verdi 19 of 19 pages, Sea Monster
  Lounge 33 of 33), and verify passes all 18 again. `verify_jsonld` dropped a
  non-200 event page without a word, so what GitHub was answered is unknown;
  its failing note now says how many link pages the listing had, how many it
  fetched, what each non-200 answered and how many robots.txt disallows (those
  are not fetched; when it disallows every page sampled the entry is
  `refused` with the rule, not `fail`), so a repeat explains itself.
  *Fixed* (14, each re-verified and dry-run): round 1 Warrensburg (deleted
  catID 27 -> its visitors bureau's Events Calendar, 146), The Good Society
  (its own export, 534 VEVENTs), Mathallen Oslo (-> the tribe REST route;
  `?ical=` disallowed, 410), Heal the Bay (the list export), lkg-bremen (->
  `/events.ics`, 50), Mount Vernon WA (`wall_clock_tzids`, as the
  corrections did for its catID 32 and Canton OH 26, 27, 34), Soumagne (->
  `/events.ics` with a venue block: 7 of 8 event pages name the hall; 27
  vevents / 26 future). Round 2: Pittsburg KS left The Events Calendar for My
  Calendar on the same WordPress (-> `?feed=my-calendar-ics&span=year`, 288
  vevents / 22 future; without `span` the export is the current month),
  Tabernaklet (-> Events Manager's `?ical=1`, 80 / 80), ASPA Centret (->
  www.indenfor.dk/kalender/, 39/290; the old host fails TLS), Roter Baum
  Berlin (`venue.names`, so 49 of its 60 rows go to their own street, not one
  block), and 3 jsonld listings that were ONE event's page, moved to the
  venue's own list: Le Zénith (its homepage, 108 show pages), POP
  Braine-l'Alleud (`/agenda/`, 12), St. Louis Bridge Center (`/schedule`, 50
  games). ReMuA's tribe entry gets the `crawl_delay` 10 its robots.txt asks
  (read again 10-29).
  *Held* (1): Los Ranchos de Albuquerque left Squarespace for CivicPlus catID
  24 and 23 (3 + 3 verified, 10-29). Until the owner rules on CivicPlus's
  lowercase Disallow (below) no new CivicPlus feed is added, so neither is
  configured: both rows are `held` (`ledger --held`; the entries are in
  ics_sources.json at aacf717), and the Squarespace row stays `fail`, saying
  its replacement is held.
  *Refused* (16, `_not_included`): Ridgecrest x2, Portland Museum of Art,
  Granville Island, The Helena May; 10 tribe sites with a 403 on every GitHub
  read, 8 of which answer this container (MARJCC 312 events, Main Street
  Takoma 272, Sixth & I 38, Kós Károly 31), so the block is on GitHub's
  ranges (7 were added by agent commits and read 403 at their first GitHub
  audit, 10-11); OEC Korfbal, whose robots.txt is now `Disallow: /`.
  *Not working* (32, ledger `fail`): round 1's deleted catID, Yorba Linda
  Library (585 rows the adapter refuses), single-event `.ics` files (5 more
  beyond the 244: lkg-bremen 2, WLB 3) and dropped plugins; round 2's
  removed The Events Calendar (Sacré-Cœur, 1,465 events at merge, now a
  custom plugin with no schema.org Event; 't Reghthuys, now a Google embed of
  a personal address; Cirkel Ordenen to goMember;
  Lemoore and Lawrence KS to CivicPlus and OpenCities), zero unique supply
  (Camera Turin: all 8 entries in two years are site notices; Buntes Haus: a
  second domain of roter-baum.berlin, the same 5 event ids; both also in
  `_not_included`), Cheshire Ireland's deleted collection, 6 jsonld listings
  that were one event's page and passed, Lotto Arena (one event's page, GLORY
  110 on 17.10.2026; its sitemap was configured in round 2 and reverted: each
  session's first page goes through a 5-hop silent sign-in via
  api.mybeat.beatvenues.be, whose robots.txt answered 403, and
  auth.beatvenues.be, and with max_events 150 a visit re-read 100 sitemap
  pages; that row is `refused`, and the venue is declined in
  jsonld_sources.json's `_not_included` by its homepage and sitemap, so no
  walk proposes another of its event pages: the venue walk now honours a
  declined bare host under any page of it, since 25,303 of the 72,884
  osm-venue homes in the ledger carry a path, and one, gldf.org/ronchin-59.html,
  was probed on 10-28 to find the calendar tribe_sources.json declines),
  Kitchener Oktoberfest (EventON draws
  by AJAX), Gleis 21 (a Guidle iframe), Centre des musiciens du monde (EventON
  prints `2026-11-4T19:30-4:00`: unpadded, so June dates compare as upcoming,
  and -4:00 is an hour early in winter). BRONKS, Schouwburg Noord and OLT
  Rivierenhof print `2026-11-03CET09:30:00+0100`, which PostgreSQL 16 refuses
  and `pg_refused_stamp` does not catch.
  *Booking schedules* (5 of the 244 and 11 more, into jsonld_sources.json's
  `_not_included`): A CIVICPLUS CATEGORY OF BOOKINGS IS NOT EVENTS. Retired
  when its entries are bookings, read on `Calendar.aspx?CID=<n>&showPastEvents=true`
  (titles naming the renter, "Reserved", an equipment rota), kept only where it
  carries public events no sibling feed has (Edgewater catID 25: 11 of 14
  VEVENTs are its Community Market). Lakeville catID 35: 88 of 111 entries
  name a private person; Rochester MI catID 41: 646 of 747 "Reserved";
  Vandalia catID 27: 53 of 87 trailer RESERVED/UNAVAILABLE. Nothing in the
  adapters refuses such a title (`notice_reason` and `spam_reason` pass
  Tagungszentrum Mikado's "Private Buchung"); Big Lake catID 29 (286 of 525
  titled with a renter's full name, about 125 public) is the owner's call and
  carries `_hold`, so FEED_DOWN lists it daily until the owner decides. THE
  RETIREMENT HOLDS: all 16 were found by the civic walk, and the walk,
  `verify` and `merge` read no `_not_included` while 10 of the 16 rows were
  still `ok`; now all three skip every key in every CONFIG file's map
  (`_declined_keys`), the 16 rows are `fail` "retired 2026-10-29: a
  reservation schedule, not events; ...", and CIVIC_DENY_RX refuses booking
  names: `reserv(ations|ed)`, `room rental(s)`, a `facility rental(s)` not
  after "park", `picnic shelter(s)`, `shelter <letter>`, `trailer(s)`,
  `availability`, `booking(s)`. They refuse 16 of the 16 and, of the 1,254
  CivicPlus categories configured on 10-29, one other: Edgewater's "Park
  Reservations" (174 of 184 entries "Reserved"). They miss what is kept for
  its public events: Big Lake's "Park Facility Rental", Ferndale's "Park
  Facility Rentals" (47) and "All Other Park Facility Rentals" (52, 16 of 19
  public) and "Pioneer Pavilion", so no bare rental, pavilion or gazebo.
  *Left to the audit* (2): Cromane Seafest, which round 1 retired as dead on
  "http 200 / no VCALENDAR", the same pair as three Events Calendar festivals
  it kept as quiet, unrechecked (robots.txt unreachable from here); the entry
  is back as at 10f27b9 with its 10-18 row, and the audit, which now asks
  the REST route, decides. Edina catID 76 (its listing unreadable from here).
  WHICH ANSWER PROVES A QUIET CALENDAR EXISTS IS PER PLATFORM: CivicPlus, the
  category still listed (a quiet and a deleted one are the same 474 bytes);
  The Events Calendar, its route answering an `events` list, where a removed
  plugin answers 404 (`rest_no_route` JSON or a page: all 6 in round 2,
  Sacré-Cœur, Pittsburg, 't Reghthuys, Cirkel Ordenen, Lemoore, Lawrence);
  `verify_tribe` now files the empty list `empty` (it said "0 events / 0
  future", outside `_EMPTY_RX`), so the 36 hold at the next audit that probes
  them; six other platforms by a missing calendar's error (next note).
  Mobilizon's and Modern Events Calendar's quiet answers now read `empty` as
  well (next note): through the new verifiers Bosvreugd and litera.tools
  answered `empty` live on 10-29, New Rock and MEERGroen offline from the
  bodies saved that day, so those four hold too. Production's tribe adapter
  logs a page-1 404 as "kept 0 events", the line a quiet calendar logs, and
  the jsonld job reaches a site about once in 6 runs (45-minute slices of
  1,058), so neither log alone proves a feed dead. `configured_dead()`: 130 listed (114 hidden) -> 3:
  Edina catID 76 and Cromane Seafest left to the audit, and Big Lake catID 29
  on its `_hold`.

- **A VALID EMPTY CALENDAR PROVES THE CALENDAR EXISTS ONLY WHERE A MISSING ONE
  ANSWERS SOMETHING ELSE, SO THE RULE IS PER PLATFORM AND MEASURED
  (2026-10-29).** Round 1 kept 14 non-CivicPlus feeds `empty` by hand and
  `verify_ics` called all 14 `fail` again: the Google ones by construction
  (mapsee_gcal's `timeMin` is today, so a quiet calendar is "0 vevents", and
  `_EMPTY_RX` needs N > 0 VEVENTs). Asked for a calendar id that does not exist
  (production UA, robots.txt first, 1-2 requests each): LibCal `cid=999999` on
  leeds and smu-sg answered 200 text/html, 19 B, "invalid calendar id";
  OpenAgenda `agendas/99999999999` 404; botgarten.unibas.ch
  `.../99999999.ics` 200 with a 0-byte body; My Calendar's
  `?feed=my-calendar-ics` on a WordPress without it (forterra.org) and an
  unregistered `?feed=` on theblackaltar.org 404 (wp_die XML); Vortex
  `?vrtx=ical` on a missing nhm.uio.no folder 404; CivicPlus catID 99987 the
  same 474-byte empty VCALENDAR a quiet category answers. Google through the
  Calendar API is read, not measured (no key here): any non-200 raises
  `GcalError` and only a 200 becomes VCALENDAR text. `EMPTY_CALENDAR_RULES`
  says it per platform: on those six a valid empty calendar is `empty`, the
  note saying why ("a missing one answers 404, so this one exists"); CivicPlus
  keeps its `/iCalendar.aspx` test; any other platform keeps "0 vevents / 0
  future" -> `fail`. Configured that day: LibCal 307, Google 459, OpenAgenda
  66, My Calendar 61, unibas.ch 6, Vortex 4. THE EVENTS CALENDAR between
  seasons answers `?ical=1` with a 0-byte 200 (Aldeburgh Food and Drink,
  British Cider Week, Buffalo Niagara Waterkeeper, Fiddlehead Brewing) or a
  0-byte 404 (Berlin Food Week, Dublin Festival of History), while its REST
  route answers 200 JSON. So for a `?ical=1` feed answering 404 or 200 with no
  VEVENT, `/wp-json/tribe/events/v1/events?per_page=10&start_date=<today>`
  (robots.txt asked for that exact URL) decides: `events` empty is `empty`
  ("...; The Events Calendar REST answers 200 with 0 upcoming"), upcoming
  events there is `fail` saying the tribe adapter would read it, anything
  else `fail`. And a calendar is what mapsee_ingest_ics reads: VEVENTs counted
  by its `parse_ics` over its `_decode_ics` text, BEGIN:VCALENDAR looked for
  anywhere (it was `txt[:400]`). Through the new `verify_ics` at
  06:15-06:16Z, paced as the audit runs it: all six Events Calendar sites
  `empty` with that note; Forterra, whose `</style>BEGIN:VCALENDAR` sits at
  character 8,120, "5 vevents / 5 future" (it was "http 200 / no VCALENDAR";
  production kept 4 of 5 on 10-25, 10-27 and 10-28); both LibCal feeds,
  OpenAgenda, unibas.ch and My Calendar `empty`; Botanisk hage (Vortex) `ok`
  1/1. Cromane Seafest was not fetched: its robots.txt was unreachable from
  this container at 05:46Z and 06:16Z. The REST test is asked only of a feed
  that is plainly the site's whole calendar at its origin (375 of the 415
  configured `?ical=1` feeds): a scoped export (a category, a tag, a
  multisite subsite such as extension.wsu.edu/thurston/) keeps `fail` with no
  advice, because the route answers for the whole site or the network root.
  MOBILIZON: a former instance answers its `/api` with a 404 page (ibb.info),
  a quiet one 200 JSON with `total` 0, and asked from a year back Bosvreugd
  answered 41 and litera.tools 5 (206 and 98 since 2000), so a normal answer
  with nothing upcoming is asked once more, a year back: events there are
  `empty`, none `fail`. MODERN EVENTS CALENDAR with nothing on prints its
  no-events text alone in an events container ("Aucun événement trouvé !" on
  New Rock, "Geen evenementen gevonden!" on MEERGroen, 0 `mec-event-article`
  on either), which `verify_jsonld` now files `empty`; a removed page answers
  404 and a removed shortcode prints no container. The text needs a visible
  character: a container holding only whitespace (which a script may fill;
  not measured on any MEC skin) stays `fail`. `test_curate_audit.py`.

- **CIVICPLUS'S STOCK ROBOTS.TXT NOW DISALLOWS `/common/modules/icalendar/` IN
  LOWER CASE, AND ALL 1,270 CONFIGURED FEEDS ARE CAMELCASE: WHICH READING
  BINDS IS THE OWNER'S CALL (open, 2026-10-29).** 40 of the 602 configured
  CivicPlus origins sampled (seed 20261029; robots.txt requests only, one
  origin at a time, the unreachable ones asked again): 35 read, 5 unreachable
  from this container. All 35 carry a `# added 2026-10-20` (14) or
  `2026-10-21` (21) `by Add-RobotsRules` block in the group that applies to us,
  with `Disallow: /common/modules/icalendar/` in lower case only (0 with the
  camelCase path), `/rss.aspx` beside `/RSS.aspx` (35 of 35), and
  `Crawl-delay: 10` (35 of 35). The configured feeds use
  `/common/modules/iCalendar/iCalendar.aspx` (1,270 of 1,270); robots_txt
  matches paths case-sensitively, as RFC 9309 says, so they read as allowed on
  all 35, and the same feeds with the path lower-cased read as refused on all
  35. Reading 1: the rule binds as written, the camelCase path is not
  disallowed, nothing changes. Reading 2: the block writes both cases for
  /rss.aspx but one for icalendar, which reads as meaning the module whatever
  its case; then the 1,270 go to `_not_included` like the 76 of 2026-09-30.
  At stake: production's 10-28 ics job kept 44,528 of 98,779 VEVENTs from
  1,269 CivicPlus feeds, 16.1% of the 275,894 the whole job kept. Its pacing:
  mapsee_ingest_ics paces a host only by entries' `crawl_delay`
  (`_crawl_delays`) and never reads robots.txt, and 15 of the 1,270 feeds (on
  8 hosts) carry one; on 10-28, 625 of 662 consecutive same-host CivicPlus
  reads without it were under 10 s apart (576 under 2 s; the config holds 650
  same-host pairs back to back). The audit now honours the 10 s
  (ci-and-jobs.md); the ingest does not. UNTIL THE OWNER RULES, NO NEW
  CIVICPLUS FEED IS ADDED: Los Ranchos de Albuquerque's catIDs 24 and 23,
  verified 3 + 3 on 10-29, are ledger `held`, not configured. `held` meant
  only a personal-address calendar; verify, the civic walk and the venue walk
  now skip any held row (verify even with `--recheck`, which re-holds a
  personal one), and `ledger --held` lists them with what is owed. The 1,254
  configured feeds are untouched.

- **`_not_included` in a sources file is an editorial NO, and discovery reads
  it.** `mobilizon_sources.json` declines an instance for spam and another for an
  unclear licence. Both verify fine, because verification proves a feed works,
  not that we want it. Anything that proposes sources must consult
  `_not_included()` or it will re-propose them every week. So must what passes
  them on: until 2026-10-29 only the venue walk and Mobilizon discovery read
  it, and the 16 booking calendars retired that day (all found by the civic
  walk, 10 with `ok` rows) could have come straight back. The civic walk,
  `verify` (even with `--recheck`) and `merge` now skip every key in every
  CONFIG file's map (`_declined_keys`, jsonld's under any listing URL). A
  bare host in the map declines the whole site to the venue walk, under any
  page an OSM `website` names (Lotto Arena, 10-29): 1 of the 72,884 osm-venue
  homes then was a page on a declined host (gldf.org/ronchin-59.html); a
  declined page with a path declines only that page.

- **A widget key on somebody's page is not a feed you may read.**
  theveraproject.org embeds a DICE widget whose `partnerId` and `apiKey` are in
  plain sight, and using them would reach `api.dice.fm` — the ONE path
  dice.fm/robots.txt disallows, with somebody else's credential. What is allowed
  is the venue's own DICE PAGE (`Allow: /`, listed in DICE's published sitemap),
  whose `__NEXT_DATA__` already carries the events server-rendered, so no API
  call is needed at all. `mapsee_ingest_dice_venue.py` reads that and nothing
  else. If you ever need more than the page carries, that is the signal to get a
  real `DICE_API_KEY`, not to borrow one.

- **A publisher's OWN published client key is the owner's call, and he made
  it once (2026-10-11).** Luminate TeamRaiser walk finders carry a client key
  in the charity's own page (ACS `ACSAPI`, Alzheimer's `ALZADARDA` in a hidden
  input, Komen `pink` in a plain URL); Blackbaud documents it as "not a secure
  password. You can include this key in a hidden field of a web form". Unlike
  DICE's, the key is the DATA OWNER's, the call is the one their own finder
  makes, and robots.txt on all three hosts has no rule touching
  /site/CRTeamraiserAPI. Asked, the owner said "Yes use them";
  `luminate_sources.json` records it in `_decision`, including that the
  charities were not asked. It is not a general licence: the Heart Walk,
  Breakthrough T1D and Autism Speaks hosts disallow the same path in
  robots.txt and stay unread, and a third party's widget key on somebody
  else's page is still DICE's case.

- **The stock Squarespace robots.txt disallows `?format=json`, on every site on
  the platform.** It is not a per-site choice a friendly organiser could waive —
  the same file ships with volunteerparktrust.org and sfmamarkets.com alike, and
  `User-agent: *` is the group that applies to us. `mapsee_ingest_squarespace.py`
  read it for months before anyone checked. It now reads the bare collection
  page, which is allowed, and which turns out to carry the exact UTC instant in
  the Google Calendar export link the template renders for humans. What the page
  does NOT carry is any coordinate, so the config's `venue` block went from
  fallback to requirement. The address it does offer glues street to city
  ("1247 15th Avenue East Seattle, WA, 98112"), and `_split_maplink` refuses to
  guess the boundary unless the config's own `city` confirms it — a wrong street
  is a pin on a real road that nobody is standing in.

- **A failed fetch is not a dead page, and conflating them is expensive.**
  `fetch()` returns `None` for every failure — 403, timeout, non-HTML — and the
  first version of the destination check read that as "gone". The big ordering
  hosts all block scrapers, so `order.toasttab.com`, `www.toasttab.com` and
  `ubereats.com` came back as zero bytes and would every one have been discarded,
  including a Toast URL `test_menu_links.py` itself asserts is valid. Measured:
  the Seattle backfill found 41 order links across 317 candidates with the bug
  and 96 without it. `destination_verdict()` keeps `unknown` apart from `dead`
  and only `dead` — a real 404/410, or HTML we actually retrieved with an empty
  `<title>` — may drop a link. The default everywhere is to keep, because the
  behaviour it replaced (no check at all) was already fail-open.

- **National CKAN portals publish SPREADSHEETS ABOUT events, not event feeds.**
  Measured 2026-08-22 over all 14 portals: 4,781 datasets examined, 4,332 skipped
  `no_datastore`, **0 candidates**. Sampling the resources says why — 1,634 of
  1,653 are plain files against 19 datastore_active, and the formats run 1,335
  XLSX to 42 CSV. What matches "events" is a register, an attendance count or a
  funding line; `mapsee_ingest_ckan` reads the DataStore API, and teaching it CSV
  would not rescue much because the bulk is spreadsheets. Keep the backend, the
  cursor is cheap and the 19 are real — but do not spend a curation run there
  expecting a country to be filled. Three portals were ADDED that day after
  probing (Slovenia, Latvia, Greece answer `/api/3/action` 200/success); Czechia,
  Spain, Norway, Estonia, Poland and Slovakia were probed and rejected, and that
  is recorded in `CKAN_PORTALS` so nobody repeats it. Unaddressed and known:
  `CKAN_QUERIES` is English only, so a Greek portal is searched for "events".

- **A CURSOR MUST ADVANCE BY WHAT WAS EXAMINED, and "the window's length" stops
  being that the moment anything can stop early.** `osm-food` set
  `cursor = start + len(window)` BEFORE the loop, which was right while the only
  exit was finishing it. With a budget it would march past venues nobody looked
  at, so it moves after the loop and counts. Pinned in `test_osm_food.py`
  through the REAL `main()`, because that is where it lives — the same gap that
  cost `mapsee_ingest_osm_amenities` two production runs this month. Writing
  that case found one more of the family: `m.CURSOR_PATH = <tmp>` does NOT
  redirect `load_cursor`, whose signature is `path=CURSOR_PATH` — a DEFAULT
  ARGUMENT bound once at def time — so the test read the repo's committed
  cursor and reported Paris=178 for a run that examined nothing.

- **A curated city list is only as complete as its last audit, and Seattle has
  TWO market operators.** Neighborhood Farmers Markets and the Seattle Farmers
  Market Association both run markets; `market_sources.json` was built from the
  first and silently missed three of the second's five (Central District, Madison
  Park, South Lake Union) until 2026-08-12. National coverage does not save you
  here — the USDA directory carries Central District under its former name,
  Madrona. Enumerate every operator's own sitemap when auditing a city.

- **A search endpoint that ignores every paging parameter still answers 200.**
  `bikereg.com/api/search` returns exactly 100 events and ignores `page`,
  `offset`, `count`, `MaxResults`, `startdate`/`enddate`, `state` and `radius`
  alike — and reports `ResultCount: 100`, so nothing in the envelope reveals the
  1,267 events withheld. An adapter built on it would look complete for ever.
  The GraphQL gateway BikeReg's own docs recommend is cursor-paged with a real
  `hasNextPage` and a `totalCount`, which is the whole reason
  `mapsee_ingest_bikereg.py` is on it. Same lesson as RunSignup's silent
  1,000-row cap, one step worse: there the tail was detectable by counting.

- **The catalogs cannot see the long tail, and the map can.** Socrata, CKAN and
  joinmobilizon list DATASETS and INSTANCES, so discovery could only ever find
  what somebody had published to a data portal — never a gallery, a zendo or a
  brewery with a Tuesday quiz. Measured against the 1,181 hand-curated Seattle
  sources uncouchme.com publishes: 745 distinct hosts, **648 appearing exactly
  once**. That tail is the bulk of a city and no query would have reached it.
  It is, however, ON THE MAP — OSM tags what programmes things and a third of
  them carry a `website`. 1,656 programme-venues in the Seattle bbox, 599 with a
  site; 98 of those hosts were on the hand-built list too (so the method finds
  the same real places a human found) and 387 were not, of which 114 had a
  calendar on a platform this repo already reads. `discover osm`. What it
  CANNOT find is a Meetup group, an Eventbrite organiser, a blog or a listings
  column — 638 of that 745. It complements hand curation; it does not replace
  it, and a metro it has swept is not a metro finished.

- **Detecting a site BUILDER is not detecting a calendar.** `tribe`,
  `wp-event-manager` and `my-calendar` are calendar PLUGINS: finding one means
  the site has an events system and a feed follows. Squarespace and Wix are how
  the whole site is BUILT, so they match on every page of every site using them,
  including a hand-written "What's On" with nothing behind it. On the first
  London sweep 4 of the 5 candidates that failed verification were Wix sites
  found that way, and White Bear Theatre's turned out not to run Wix Events at
  all. A builder now has to show its events app — Squarespace names the
  collection in the body class, Wix routes through `/event-info/` — and the two
  need different config shapes, because a WordPress `/event/<slug>/` pattern
  matches nothing on Wix.

- **A bot challenge does not answer 403, and the 200 is the dangerous one.**
  dmhsus.org (SiteGround) answers **202** with an `sgcaptcha` body on every path
  including `/robots.txt`, so permission cannot even be established.
  theblackaltar.org's WAF answers a clean **200** with a spinner saying "One
  moment, please…" — on `/wp-json/…/events?from=…`, while the SAME endpoint
  without a query string returns real JSON. A 200 is worst because HTML arrives
  where JSON was expected, and the honest readings of that are "broken feed" and
  "calendar with nothing on", neither of which happened. Match the words, not
  the status. Same policy as sfbike.org: a challenge is a NO, and we do not
  impersonate a browser to get round one.

- **"We cannot read it" is two findings, and only a SECOND NETWORK tells them
  apart.** A publisher who turned bot management on is a NO to honour; a WAF
  scoring the caller's address is not a decision anybody made about mapsee, and
  this pipeline runs from GitHub's addresses rather than from wherever somebody
  happened to probe. `catalog_probe.py` reports what a URL serves AND the egress
  IP it was seen from; `probe-url.yml` runs it from a runner. Both sites that
  prompted it came out differently: dmhsus.org answers 202+sgcaptcha here and
  **403 from GitHub**, on every path including /robots.txt — closed, and an
  earlier note in `jsonld_sources.json` guessing "IP reputation" from the
  caller's IP appearing in the challenge URL was WRONG and is corrected.
  theblackaltar.org answers this sandbox with a spinner and a runner with a real
  200 — a working calendar that would have been retired as dead. Do not record
  either verdict from one vantage point.

- **A feed can pass verification and still put nothing on the map.** "Returns
  future events" is what `verify` asks; `mapsee_ingest_ics` separately DROPS a
  VEVENT carrying neither GEO nor LOCATION, and that count only appears once the
  source is configured and running — Seattle Parks Foundation was 20 of 30
  unplaceable and merely looked two-thirds empty. `catalog_probe.py --verify`
  reports the placeable fraction before the merge, which matters most for a feed
  nobody can open locally.

- **A refusal is not a fact about the site, so it must not be written down as
  one.** theblackaltar.org served one probe and challenged the next, seconds
  apart from the same IP, then blocked steadily once probed repeatedly. "This
  site has no events page" is stable and worth parking in the ledger for the
  90-day TTL; a challenge, a timeout or a 5xx is how the site felt about us for
  one request. Parking those would retire a working calendar over a bad moment —
  and with the metro cursor, nobody would look again for months. They cost one
  request to re-probe, so `_discover_osm` simply does not record them.

- **Detecting a calendar plugin tells you it HAS events, not what it will hand
  you.** Events Manager was routed to the JSON-LD adapter because it is a
  WordPress events plugin; the Bongo Club's page carries `WebPage` and `WebSite`
  and no `Event` at all, so every candidate found through it failed for a reason
  that had nothing to do with the site. What it does have is an iCal export on
  any calendar page — `/events-main/?ical=1` is 3.1MB where the site root's is
  27KB, which is why `FEED_TEMPLATES` interpolates `{cal}` and not just
  `{origin}`. Check what a platform EXPORTS before assigning it an adapter.

- **A deep event page can be a better crawl seed than the index, and only
  measurement says which.** Landing the fingerprint on `/events/guys-dolls`
  makes a config that dies silently the day that show closes, so `_prefer_listing`
  walks up to `/events/`. But the Lyceum's index is JS-rendered: it yields **0**
  links matching the crawl pattern where the single show's page yields 4. The
  guard only takes the parent once it has been fetched and shown to link at least
  two siblings — a parent that is not an index is a source that ingests nothing,
  which is the same rule as never merging a constructed feed URL unproven.

- **A platform can imply a feed URL the page never links.** My Calendar (100k+
  WordPress installs, and what small arts orgs and congregations actually reach
  for) publishes iCal at `/?feed=my-calendar-ics` and links it from nowhere, so
  scraping for an `.ics` href finds nothing and a perfectly readable site looks
  unreadable. `FEED_TEMPLATES` constructs it — and then FETCHES it, because a
  constructed URL merged unproven is a source that ingests zero.

- **`cmd_merge` rewrote whole files to add one line.** It dumped at `indent=2`
  into files stored at `indent=1`, so adding a single source to
  `ics_sources.json` produced a 3,653-line diff — every line of a 260-entry file
  re-indented around it. A merge nobody can read is a merge nobody checks, which
  is the opposite of what the ledger and the verify step are for. `_file_indent`
  reads the file's own shape and writes it back that way.

- **A calendar PAGE is often not the whole calendar; the sitemap is.** The Royal
  Room's `/events/` renders 12 cards and loads the rest over admin-ajax, so an
  adapter pointed at it imports 12 of 95 and looks complete. The site's own
  event-post sitemap — declared in its robots.txt — is all 95 with no paging at
  all. `link_pattern` is a regex over whatever the listing URL returns, so a
  sitemap is a valid `listing`, and usually the better one. Same shape as
  BikeReg's search endpoint that answers 200 with a silent hundred-row ceiling.

- **Cloudflare's bot challenge is a NO, and curl getting through is not a
  second opinion.** sfbike.org's robots.txt allows everything (`User-agent: *`,
  `Allow: /`, Content-Signal `search=yes`), and the endpoint still answers
  python-requests with a 403 "Just a moment..." while answering curl with a 200
  — identical URL, UA, headers and pacing. That is a client-FINGERPRINT block,
  not a rate limit, and beating it means impersonating a browser to defeat bot
  management somebody deliberately turned on. Declined in
  `tribe_sources.json._not_included`, same line as the borrowed DICE key.

- **A whole national catalogue can sit on one licence, and it is worth
  checking.** All 127 OpenActive dataset pages that parse — across five
  independent catalogs and 175 landing pages — are CC-BY 4.0. The attribution
  that licence requires is written into every row's description by the adapter;
  it is the term we hold the data on, not a footer. What it also bought: these
  feeds carry their own coordinates (499/500 with `geo`, 500/500 with a
  structured `PostalAddress` on one publisher; 91% across sixteen), and outside
  the US that is the difference between a source and nothing at all — the only
  geocoder here is US Census, so `mapsee_ingest_tribe` reported "kept 43 events"
  for Calgary and placed zero of them.

- **A CivicPlus city's calendar names its own category, and every one of them
  was filed `community` anyway.** The platform has no whole-calendar export, so
  a town is one source per PROGRAMME, and the link that carries each feed URL
  carries the programme's name beside it. `CIVIC_DENY_RX` already reads that
  name to refuse a tax or a zoning calendar — and then `civicplus_candidates`
  threw it away and stamped `DEFAULT_CATEGORY` on the survivors. Measured
  2026-09-13 over all 363 civic-discovered ics sources: 363 of 363 `community`,
  including 34 named "Library", 8 named for a library's children's or teen
  programme, 2 "Farmers Market" and one "Volunteer Opportunities". The fattest
  category in the catalog (`community`, 1,010) was being fed by the calendars of
  the thinnest (`kids` 25, `volunteer` 10). `category_for_feed` reads the name;
  re-filing the 45 that state one moved `kids` 25 -> 33 and `learning` 123 -> 157
  with no new source at all — the same "check whether the supply is missing or
  merely unlabelled" that fleabop's classifier note records.

- **"Parks & Recreation" is the one that must STAY `community`, and it is the
  biggest thing the rule leaves out.** 51 of the 52 civic sources whose name
  matches anything outdoorsy are a parks DEPARTMENT's whole calendar, which is
  mixed by construction: it is where a town puts its summer concert series, its
  movies in the park and its block party alongside the trail walks. Filing them
  `outdoors` would have moved 51 sources of exactly that supply off awaresie,
  the neighbourhood door, to win the one genuinely-pure nature centre in the
  set. AGENTS.md's pure-vs-mixed rule, applied to the category that would most
  have flattered the coverage report.

- **Municipal open data does not publish local music, festivals or block
  parties, and the Socrata catalog says so plainly.** Measured 2026-09-13
  against the live federated catalog, page 1 of each: "block party" matches 87
  datasets, "street fair" 44, "community festivals" 49, "concerts" 15, "live
  music" 16, "parades" 18 — and every one of those six yields **zero** datasets
  that are both event-shaped (`_infer_map`) and not already configured or
  known-dead. "concerts in the park" and "summer concert series" match 6 and 0
  datasets in total. What the words do match is permit tables, which
  `_DISCOVER_REJECT` refuses for good reason. Do not add these queries; the same
  shape as the fitness/running measurement in curate-catalog.yml's header. The
  supply for this kind of event is the `civic` backend — a town's OWN calendar.
  Two 40-city batches run the same day returned 64 verified sources, and across
  the 45 that stayed `community`: 44 local-music events (Apache Junction alone
  runs a "Concert in the Park" series), 57 festivals and parades, 40
  block-party-shaped events (movies in the park, food-truck nights) and 58
  market days. The second batch was far richer than the first, so do not read
  one batch as the rate.

- **A PARK DISTRICT IS NOT A CITY, so `civic` discovery can never propose it.**
  `catalog_discover_civic` generates candidates from Wikidata's "city in the
  United States" class, and the agencies that run free naturalist-led hikes —
  county forest preserves, regional open-space districts, Audubon chapters,
  nature centres — are not in it. Probed 64 of them by hand 2026-09-13 with the
  same `find_calendar` the other backends use: **18 carry a machine-readable
  calendar** (tribe, CivicPlus, Trumba, LibCal, Squarespace), 5 are behind a bot
  challenge, 2 unreachable, the rest publish a calendar no fingerprint matches.
  17 verified and merged, and they took `outdoors` from 26 sources to 33 — the
  one starved category that no amount of civic or Socrata discovery had moved.
  A hand-curated seed list is the right shape here, the same as
  `fair_sources.json`: there is no catalog to walk.

- **Verification proves a feed PARSES; only an ingest proves it DELIVERS.** Two
  of four Bend sources passed `verify` and were merged, and a full run through
  their own adapters kept almost nothing. Measured 2026-09-20.
  VOLCANIC THEATRE PUB: `verify` said 25/25 sampled events future; the ingest
  kept ONE. The listing's 25 schema.org Event blocks carry no `url`, so every
  one takes the listing page as its `source_id` and `EventStore`'s
  `(source, source_id)` guard keeps a single row. The real links are tixr.com,
  which answers 403 to the production UA, so following them is a refusal too.
  Not an adapter bug: 239 of the 240 jsonld sites carry a `link_pattern` that
  matches real event pages, and the one that does not — Nectar Lounge — ingests
  all 10 because its Event blocks each carry a `url`.
  FIRST UNITED METHODIST: `verify` said 27 vevents / 27 future, and it is 27
  copies of ONE title, "In-Person Worship Service". A weekly service schedule,
  the same shape as the City Park feed whose 365 vevents were 365 copies of
  "Public Historical Tour". Both are now in `_not_included` with their numbers.
  The general lesson is the cheap one: after `merge`, run the adapter over just
  the new entries and count DISTINCT titles and placed rows, not the verifier's
  "future events".

- **An ics feed with an empty LOCATION is placeable after all, and the option
  already exists.** The church's 27 VEVENTs each carry `LOCATION:` with nothing
  after it, and the adapter kept 0 with "27 unplaceable — more than half this
  feed has no location". `ics_sources.json` takes a `venue` block, then "used
  ONLY for a VEVENT that carries neither LOCATION nor GEO" (since 2026-10-12 also
  for a LOCATION that names the venue, and not for a bare VEVENT when the block
  says `pin_unnamed: false`; see adapters-and-sources.md), added for a neighbourhood
  yard sale that is a few hundred porches; with the church's surveyed OSM point
  it kept 27 of 27, pinned correctly. It came out anyway, for being standing
  rows — but a single-venue calendar with no LOCATION is a `venue` block away
  from working, not a dead end.

- **Verification proves the feed, and the NAMES still have to be read.** Six of
  the 28 park candidates were dropped before verifying and two more after, all
  on what their titles turned out to be: a county's Public Health, Workforce
  and Emergency Management calendars riding along on the same CivicPlus site as
  its open space; a "Calendar of Observances" that is a list of dates rather
  than events at a place; an "SMSD Aquatic Center - Lap Lane Availability" feed,
  which is the bookable-badminton-court mistake exactly; a mansion publishing
  "Wedding Site Tours", "Open for Visitors" and "Closed for Private Event" — an
  ANTI-event; and a "City Park" feed whose 365 vevents are 365 copies of "Public
  Historical Tour", one standing row per day. Every one of those feeds parses
  perfectly and returns future events. The second batch added two more of the
  same family, and they are the ones to watch for: "Douglas County Open Space"
  and "Frederick County — Energy and Environment" turn out to be a Planning
  Commission, a Land Use Public Hearing, a Historic Preservation Board and a
  Sustainability Commission Meeting. A governance calendar wearing an
  open-space name gets past `CIVIC_DENY_RX` because the denied word is in the
  DEPARTMENT, not in the calendar's own label.

- **The big free-walk organisations are closed to us, and that is their
  decision.** Probed 2026-09-13 with the production User-Agent: ramblers.org.uk
  answers **403** on /robots.txt itself, sierraclub.org returns a bot-management
  interstitial, wildlifetrusts.org a Cloudflare challenge, and Milwaukee County,
  St. Louis County, Marin County, Santa Clara County and Riverside County Parks
  the same. Do not retry with a browser UA. mountaineers.org is the one that
  says yes in writing — `User-agent: * / Allow: /` with
  `Content-Signal: search=yes,ai-train=no,use=reference` — and it names
  ClaudeBot, GPTBot and CCBot in individual Disallow groups, so anything reading
  it must be honest about which UA it sends.

- **Open data has trail INVENTORIES, not led walks, and the catalog says so as
  plainly as it did for block parties.** Measured 2026-09-13 against the live
  Socrata federated catalog, page 1 of each: "guided hikes" matches 5 datasets
  in total, "ranger programs" 5, "naturalist programs" 3, "hiking trails
  events" 1, "bird walks" 11. The big ones are big and empty — "nature
  programs" 600, "park programs" 514, "recreation programs" 476 — and across
  all eleven new terms, plus the two `parks events` / `recreation programs`
  queries already in DISCOVER_QUERIES, **zero** datasets are both event-shaped
  (`_infer_map`) and not already configured or known-dead. A city publishes the
  GEOMETRY of its trails and the boundary of its parks; the Tuesday morning
  bird walk along that trail is on the nature centre's own calendar. So do not
  add these queries — the same answer as for local music and festivals, and the
  reason the park-agency seed list above is a hand-curated file rather than a
  discovery backend.

- **A neighbourhood-wide yard sale has no LOCATION, and it is the one event
  the calendar exists for.** Measured 2026-09-19 while curating for fleabop:
  Montlake Community Club's public Google Calendar (montlake.net/calendar is an
  embed; the `calendar/ical/<id>/public/basic.ics` export is the feed, as it is
  for the 23 Google calendars already in `ics_sources.json`) carried 65 VEVENTs,
  2 upcoming, and the "Montlake Yard Sale" had no LOCATION - a sale that is a
  few hundred porches and a map has no address to put there. Overlook
  Neighborhood Association's calendar was the same: 100 VEVENTs, and its 2023,
  2024 and 2025 yard sales all had no LOCATION while everything else carried a
  street. The ICS adapter dropped every one of them as unplaceable, correctly,
  so the source would have ingested exactly the events nobody curated it for.
  `venue` on an ICS source (same block as Squarespace's) now pins a VEVENT that
  carries NEITHER LOCATION nor GEO to the neighbourhood centroid; a LOCATION
  that Photon cannot place is still dropped, because that is a place we failed
  to find, not an event without one. A first run kept the 2026 yard sale ("1
  pinned to the source's venue") and nothing else changed. Of the neighbourhood
  garage-sale days found the same way, only these two publish a feed at all:
  PhinneyWood, Maple Leaf, Wedgwood and West Seattle Garage Sale Day are a
  static page each (two of them Google Sites), Rose City Park and Wedgwood's
  WordPress have no calendar plugin, Mt Tabor and Multnomah Village are Wix,
  and West Seattle Blog's All-in-One export is Disallowed by name in its
  robots.txt (see `tribe_sources.json._not_included`). The clothing-swap
  organisers were thinner still: SwapDC and Near South verify and have 0
  upcoming, Swapanistas is one day a year on Wix, and A2ZERO (Ann Arbor's
  monthly city-hall swap) is the one on a platform with an adapter - Luma, 4
  upcoming, all with coordinates.

- **Neighbourhood associations live on Squarespace, and a search finds the
  sale before it finds the calendar.** Second pass 2026-09-20, twenty US
  metros searched for "neighborhood association" + garage/yard sale: 30-odd
  association sites, of which six carry a feed. Five are Squarespace
  collections (Bryn Mawr, Linden Hills and Lyndale in Minneapolis, Heart of
  Lincoln Square in Chicago, Hyde Park in Kansas City, Multnomah in Portland -
  2, 5, 6, 2, 9 and 37 upcoming) and NONE of the 240-odd articles across them
  carried a map link, so every one needed a `venue` block at the
  neighbourhood centroid; Lyndale's page also embeds a Google Calendar, which
  is the richer copy (285 VEVENTs, 10 upcoming, 9 with a street) and became the
  source instead. Three WordPress sites answered the Tribe REST route with 0
  events (Lind-Bohanon, Longfellow, Old North End): the plugin is installed and
  the sale is a page, not an event. Everything else was a static page (Site
  Kit, Elementor, Weebly, Google Sites, Wild Apricot). The yield is roughly one
  configurable source per three association sites found, and the search engine
  returns listing aggregators (gsalr, garagesalefinder, yardsalesearch) ahead
  of the associations after the first page, so the second query for a metro
  is worth less than the first.

- **A CivicPlus city almost never has a garage-sale calendar, so do not scan
  for one.** The three garage-sale feeds in `ics_sources.json` (Little Elm,
  Midlothian, Sebastian) all came from `civic` discovery, and the obvious
  follow-up - discovery drops a category with nothing upcoming at probe time
  and caps a city at 6, so the seasonal sale categories it walked past should
  be recoverable - was measured 2026-09-20 over every CivicPlus origin already
  configured: 472 origins, 423 answered `/iCalendar.aspx` (49 were 403s or
  timed out), and among them exactly FOUR categories named a garage, yard,
  rummage, flea or swap sale. Three were the three already configured; the
  fourth (Glenpool, OK) had nothing upcoming. Zero candidates. The civic walk
  is already taking every one of these that exists, and the reason the count
  is tiny is that a city with a garage-sale permit programme publishes it as a
  permit list, not a calendar. Sale-shaped supply for fleabop comes from
  neighbourhood associations and swap organisers, not from city calendars -
  see the two notes above. The Luma search for the same day: eight
  clothing-swap event pages resolved to eight calendars, two US ones with
  anything upcoming (A2ZERO, Home Ec NYC), one in Amsterdam with 33.

- **BiblioCommons is a platform no backend can propose, and 38 systems were one
  request each away.** Its tenants are not in Socrata or CKAN, their catalogue
  is not a calendar plugin `find_calendar` fingerprints, and `bibliocommons` is
  not in CONFIG, so `verify` and `merge` cannot touch it - the six configured
  on 2026-09-03 were the only six. Probed 2026-09-24 with one GET per slug
  (`gateway.bibliocommons.com/v2/libraries/<slug>/events?limit=1`, production
  UA; the gateway has no robots.txt): 88 slugs, **38 answered with events**,
  Hamilton with a count of 0, 18 with a 403 (Ottawa, Calgary, NYPL, DC,
  Milwaukee, Indianapolis, Las Vegas-Clark, San Antonio, Tampa...), 3 with a
  410, 28 with a 404. The slugs that worked came from search results for
  `<slug>.bibliocommons.com/v2/events`; guessing from a library's name hit
  about half as often. Verified by running the adapter itself, which kept
  58,629 upcoming within 90 days: Toronto 6,020, San Jose 4,369, King County
  3,946 (Seattle's suburbs - SPL itself refuses), San Diego County 3,858,
  Christchurch 3,197, Pima 2,761 - in metros the door census above found
  thin (Tucson kids 3, Grand Rapids 2, Kansas City 2, Olympia 3, Halifax 64
  events of ANY kind). The refusals are in the config's `_not_included`, the
  same rule as every other 403.

- **A hand-picked seed list fed volunteer and outdoors again, and the venue
  fallback decided what could ship.** 89 conservation and volunteer
  organisations (waterkeepers, tree planters, land trusts, park conservancies,
  nature centres) in the 23 US metros plus Halifax, Winnipeg and Dunedin that
  the census showed thin, probed with `find_calendar` exactly as the park
  agencies were: 30 candidates (34%, against the parks' 28%), 41 no calendar,
  13 unreachable from here, 5 behind a 403 or bot challenge - the last two not
  recorded, from one vantage point. `verify` passed 22; the adapters and the
  titles cut that to 13. PLACEMENT decided most of the drops, not parsing: an
  organisation that works at many sites posts events with no address, and
  giving it a venue fallback pins every clean-up at its office. So Golden Eagle
  Audubon (0 of 15 placeable), Keep Truckee Meadows Beautiful (0 of 3) and
  Frontera Land Alliance (1 of 20) went to `squarespace_sources.json`'s new
  `_not_included`, where the OSM walk will read them before re-proposing them
  WITH their office's OSM point; single-venue sites went in with theirs
  (FortWhyte Alive 117 of 117 placed, Alaska Botanical Garden 0 -> 23 of 23 -
  Canadian addresses cannot reach the Census geocoder at all). Categories came
  from the titles, not the names: Friends of Lafitte Greenway's calendar is
  yoga, boot camp and movies in the park, so `community`, not `volunteer`.

- **A closure notice is not an event, and about 0.2% of the US map is one.**
  Measured 2026-09-24 over 31,173 live titles from 40 US metros (the next 90
  days): ~55 are the venue saying it is shut - "Library Closed - Thanksgiving",
  "All City Facilities CLOSED", "Museum Closed for an Event", "CRC Closed" seven
  times - mostly civic ICS and libraries, which CIVIC_HOLIDAY_RX does not reach
  because it is anchored on the holiday's NAME. The seed batch above met the
  same thing on nature centres: Des Moines Botanical Garden 5 of 93 ("Closed
  Christmas Day", with the garden's address, so they place - shipped anyway),
  Fontenelle Forest 5 of 93 ("NATURE CENTER CLOSED" - deferred in
  `tribe_sources.json._not_included`, because the venue fallback it needs would
  place them), Santa Fe Conservation Trust 4 (no address, dropped at sync). The
  trap for whoever writes the gate is in the same sample: "Table 12 - The
  Dimming - CLOSED", "Adventures of the Silly Scoundrels (Closed)" and
  "Currently Closed to New Players" are FULL game sessions, and "Closing
  Reception" and "Closing Day" are events. A closure gate has to name the
  place that is shut - office, library, centre, museum, garden - or open with
  "Closed for / on / at <day>".

- **`verify` PASSES A PAID COURSE CATALOGUE. A ROW-LEVEL REVIEW REFUSED 21 OF
  628 VERIFIED FEEDS AND RE-FILED 9 MORE.** Twenty-two discovery cells
  (2026-09-27) proposed 631 sources. A check that ran each feed through its own
  adapter (future rows, placeable rows, online rows) kept 627. Six review
  agents then read each feed's live rows, and what they refused had passed both
  checks:
  - Paid registration catalogues (7). Danville's CivicPlus `catID=24`: 10 of
    12 upcoming rows were ActiveNet course listings. Cranberry Township
    `catID=61`: 131 of 134 were numbered course sessions. Also Anderson Parks
    (45 of 50 sampled), a seniors' centre, and three Hungarian community houses
    (Pannka: 98 of 100 rows state an entrance fee).
  - Commercial listings (2). Downtown OKC: 100 of the first 150 rows priced,
    19 free. Also a business-improvement area's member promotions.
  - Four more that were not events anyone can attend: a library's
    room-booking diary, a bookmobile calendar (124 of 147 rows at LOCATION
    "Bookmobile" with no GEO), a district council's meetings (17 of 17), and a
    young carers' closed programme (24 of 30).
  - LibCal views (8); see the next note.

  The re-filings were about the DEFAULT category, which only decides rows that
  `derive_categories` does not promote. The reviewers checked each default row
  by row through it. Milwaukee Domes as `kids` would have put 7 memory-loss
  sessions and 2 closure notices on unsie.com. As `outdoors`, its 14 storytimes
  still reach kids. Choose the default for the rows the classifier cannot
  place, not for the site's headline.

- **A LIBCAL AUDIENCE VIEW IS THE SAME CALENDAR, and one batch proposed 12 of
  them.** LibCal serves a calendar as `ical_subscribe.php?cid=N` and also as
  `?src=p&cid=N&aud=...`, which is the same calendar filtered to an audience.
  Brentwood's `src=p&cid=2720` shared 314 of 314 UIDs with `cid=2720`.
  Albuquerque's five views had the same future counts as their plain calendars
  (313, 158, 114, 228, 367). Discovery finds the view because a library's
  "Kids" or "Teens" page links it. Configuring it adds a request per run and no
  rows. Configure the plain `cid` only. On 2026-09-27 the review caught 8, the
  merge caught 3 more by rule (a `src`/`aud` URL whose host and `cid` are
  already plain), and the adapter check caught 1. The refused URLs are in the
  ledger as `fail`.

- **A TOWN CALENDAR CURATED BY HAND SKIPS THE TOWN-HALL FILTER.** The
  adapters apply the filter only when `_found` starts with `civic:`: ics has
  for a long time, tribe since 2026-09-27 and localist since 2026-10-12. Civic discovery writes that
  prefix. A person or an agent pasting a CivicPlus `iCalendar.aspx` URL does
  not. Of the 607 feeds merged on 2026-09-27, 46 were town calendars with no
  marker: 43 CivicPlus feeds and 3 municipal Events Calendar sites. Unmarked,
  their "City Council Meeting" and "Library Closed" rows would have reached
  the community door. They were merged as `civic:city -> civicplus
  (hand-curated)` and `civic:city -> tribe (hand-curated)`. Of the 1,101
  CivicPlus feeds configured before that batch, 31 still carry no `civic:`
  prefix: 25 were found as `parks:agency -> civicplus[...]` and 6 have no
  `_found` at all. The filter does not reach any of them. When you add a town's
  own calendar by hand, write the prefix.

- **A COMMUNICO LIBRARY CAN ANSWER ON TWO HOSTNAMES, AND A LIBRARY'S WEBSITE
  REFUSING US IS NOT ITS CALENDAR REFUSING US.** The two library and
  university cells of 2026-09-28 proposed 59 entries. They were 46 distinct
  calendars, because 13 were proposed by both cells. Four more were one
  calendar under two names: `attend.indypl.org`, `attend.cuyahogalibrary.org`,
  `attend.hcplc.org` and `attend.ocls.org` share 498 to 500 of 500 UIDs with
  their `*.libnet.info` twins. Configure the `libnet.info` one, and check
  `attend.` before proposing either. Separately, jaxpubliclibrary.org serves a
  Cloudflare challenge and columbuslibrary.org a CloudFront 403. Their
  Communico calendars are on the vendor's host (`jaxpubliclibrary.libnet.info`,
  `columbus.libnet.info`), whose robots.txt allows `/feeds`, and both answered
  the production UA with 500 rows. They were configured on that reading: a
  different host with its own published policy, reached with the honest UA,
  is not a way round a refusal. If a library says otherwise, its feed comes
  off. The same review kept 41 of the 46 calendars (the 5 drops were the
  `attend.` twins and a campus calendar that was mostly internal) and made no
  category change.

- **VERIFY NEVER READ ROBOTS.TXT, AND 127 CONFIGURED REQUESTS ARE ONES IT
  WOULD HAVE REFUSED.** "Respect robots.txt" was enforced nowhere: verify
  proved a feed parsed and had something upcoming, and the weekly sweep
  committed whatever passed. `python catalog_curate.py robots`, 2026-09-30,
  over the request each INGEST adapter actually makes (the tribe REST route
  with its query, not the page the feed was found on): 3,587 requests on 2,686
  origins; 3,341 allowed, 127 disallowed on 82 origins, 83 still challenged
  and 36 unreachable. The 127 are five kinds, and they are different decisions:
  30 Google calendars (calendar.google.com is `Allow: /$` then `Disallow: /`);
  20 open-data API reads (OpenDatasoft's stock file disallows `/api/`:
  Brisbane's 11 datasets and six other portals; San Mateo's Socrata
  `datahub.smcgov.org` is `Disallow: /`; one OpenActive feed, sportsuite
  `/api/`); 22 library-platform feeds (all 11 LibraryCalendar tenants, whose
  platform file ends in a second `User-agent: *` group of `Disallow: /` and
  then an allow-list of named search engines, and 7 of the 82 configured LibCal
  hosts, whose `*` group is `Disallow: /`: FIU, Denver, UMN, Tulane, Whitby,
  Fresno, Johannesburg); 5 platform APIs (VenuePilot's GraphQL host is
  `Disallow: /`, three Mobilizon instances, one Mapas Culturais); and 50 single
  sites (`Disallow: /` 15, `/*?` 14, `/wp-json/` 9, the rest one pattern each,
  such as `*ical=*` and `/*ical=`). Verify now asks first. A Disallow is ledger
  status `refused`: parked for the 90-day TTL like a `fail`, never counted as a
  dead feed, and the candidate is never fetched at all, only its robots.txt.
  When a host asks for a Crawl-delay, verify writes it into an ics or tribe
  entry, because the audit found 7 hosts that serve several paced feeds with
  none configured (four LibCal hosts at 10 s, fortwhyte.org at 60 s). The
  command edits nothing: what becomes of the 127 is the owner's decision, as
  parkrun's was. The owner's first decision was the Google 30. With
  GOOGLE_CALENDAR_API_KEY set they are read through the Calendar API, which
  robots.txt allows, and the report stops listing them. The 2 whose config
  holds a secret `private-...` address cannot be read that way (see
  `adapters-and-sources.md`). The second decision, the same day, drew the
  line the rule is held to. robots.txt binds a publisher's own pages and
  feeds. A documented public API used within its usage policy is exempt
  (`DOCUMENTED_API_TYPES`: Socrata, OpenDatasoft, CKAN, Localist, Gancio,
  Mobilizon, Mapas Culturais, OpenActive). VenuePilot's widget GraphQL stays
  bound, for DICE's reason. Re-run under that line with the key set: 74
  publisher requests on 70 origins still refused (ics 44, tribe 28, jsonld 1,
  venuepilot 1). The report lists 24 API reads on 12 origins apart, as
  exempt: 17 OpenDatasoft, 3 Mobilizon, 2 Socrata, 1 Mapas Culturais, 1
  OpenActive. One trap in taking this measurement: the first, parallel pass
  read 129 origins' files as challenged. Asked one at a time, 100 of the 214 origins
  that had come back challenged or unreachable answered normally, because 16
  connections at once from one address is what a shared host's WAF answers
  with its "One moment, please" page. `Robots.prefetch` re-asks those alone
  before believing them; the ingest adapters never burst, so the quiet answer
  is the one they get. `robots_txt.py` is RFC 9309 (longest match, a tie to
  Allow, `*` and `$`, merged groups, percent-encoding normalised on both
  sides). urllib.robotparser ignores `*` inside a path, so it reads Houston
  Food Bank's `Disallow: *ical=*` and Minneapolis Parks' `Disallow: /*?*ical=`
  as allowing the `?ical=1` exports that both files refuse. `test_robots.py`
  pins the matcher on seven real files.

- **THE 74 CAME OUT, AND WHEN A WHOLE PLATFORM REFUSES, THE LETTER GOES TO
  THE VENDOR.** The owner's third decision, 2026-09-30: retire what the line
  refuses. A fresh fetch that afternoon still refused 74 publisher requests
  (ics 45, tribe 27, jsonld 1, venuepilot 1; the morning's run had counted
  ics 44 and tribe 28), and with the 2 secret-address Google calendars 76
  entries left the configs, each into `_not_included` quoting its rule and
  the path it covers. `ics_sources.json` is a bare list, so its 47 went into
  `jsonld_sources.json`'s, as Bend UMC's had; `venuepilot_sources.json` is
  empty now. In production run #102, 12 of the 74 had supplied 1,405 rows,
  Santa Fe Public Library 1,109 of them. 22 library systems (26 feeds) were
  among them, in three kinds that need three different letters. The 12 on
  LibraryCalendar serve a byte-identical rule set (one md5 over the rule
  lines on all 12, Santa Fe's own domain included), so the file is the
  vendor's, not the library's. The 7 LibCal tenants chose theirs: 75 of the
  82 configured tenants carry no `Disallow: /`. 3 run their own WordPress.
  The letters are `../mapsee/outreach/partners/library-calendar-permission.md`.
  Left alone: 83 entries whose robots.txt answered with a challenge and 36
  whose host did not answer at all. RFC 9309 has a crawler assume complete
  disallow while a file is unreachable, so those are the next question, not
  a settled one, and not a stable one either: the re-run after the move
  found 2 more refused, Christ Church Cathedral (Dublin, `Disallow: /wp-json/`)
  and the Wabano Centre (Ottawa, `Disallow: /*?`), both of which had answered
  the afternoon's first fetch with a bot challenge. They went the same way, 78
  entries in all, and that run's DISALLOWED list was those 2 and nothing else.
  A challenged host is unread, not cleared, so re-run `robots` before trusting
  an empty list. To restore a retired source, copy its entry back from its
  config at f8465bf, delete its `_not_included` key, and let `verify` pass it
  through the gate.

- **A NEIGHBOURHOOD GROUP ON GOOGLE SITES POSTS ITS EVENTS AS PROSE, AND THE
  CALENDAR BLOCK IT COULD USE NAMES A CALENDAR GOOGLE WILL NOT LET US READ.**
  Measured 2026-09-30 on Judkins Park Neighbors
  (sites.google.com/view/judkinsparkneighbors). sites.google.com/robots.txt
  disallows only `/feeds` and `/*/_/`, so the page may be read. It is one page,
  and its one upcoming event is a paragraph: "Fall BBQ! Saturday, October 3rd
  at the Judkins Park Picnic Shelter ... 2-5pm". It has no calendar, no
  schema.org Event, and links out only to a Google Form, Facebook and
  Instagram. No adapter reads that, and one barbecue a season is not worth a
  scraper. Three of four Google Sites that a search for neighbourhood
  calendars turned up do embed the native Calendar block, which Google Sites
  renders server-side as `<iframe aria-label="Calendar, <name>"
  src="https://www.google.com/calendar/embed?...&src=<id>">`. The host is
  www.google.com, not calendar.google.com, and one block carried seven `src=`
  ids. `fingerprint()` in catalog_discover_osm.py matches only `.ics` hrefs and
  webcal links, so discovery has never seen an embed. Of 600 random sites the
  ledger files as `no-calendar` (a pool of 31,104), 483 could be read and 14
  (2.9%) embed a Google Calendar. That is roughly 700 across the pool. Two of
  the 14 carry the id base64-encoded (`src=c3NiY0Bzd29yZHNzYWlsaW5nLmll` is
  ssbc@swordssailing.ie), and one links a `basic.ics`. Not one of them is
  readable as iCal (see `platforms-probed.md`: calendar.google.com refuses us).
  So discovery now reads the embed (`fingerprint` labels it `gcal-embed`) and
  proposes the calendar under its export URL, which is its identity in
  `ics_sources.json`. `verify` reads it through the Calendar API
  (`mapsee_gcal.py`). Without GOOGLE_CALENDAR_API_KEY set, verify skips it
  unrecorded, so a missing key is never a 90-day verdict. Only a block's
  first calendar is proposed, because a candidate is one source. The 31,104
  sites filed `no-calendar` before this are re-probed as their 90-day ledger
  rows lapse. For a group that posts prose, the honest route is a person
  posting the event on mapsee.
  `/api/import` on the Judkins page gets the date (October 3) but reads
  "2-5pm" as a 17:00 start and titles the event "Home" (the site's og:title),
  so both need correcting by hand. The same sample found 11 of the 600
  homepages under `Disallow: /` for us. Discovery fetched every one of them,
  because `find_calendar` does not read robots.txt. Only verify does.
  Since 2026-10-05 both walks (`_discover_osm`, `_discover_civic`) read it for
  every request and redirect hop, through `_PacedSession`.

- **A CALENDAR FOUND THROUGH A VENUE IS OFTEN NOT THAT VENUE'S PROGRAMME, SO
  PIN IT BY HAND, FROM ITS EVENTS.** Nine OSM-found Google calendars put
  nothing on the map because none of their events carried a LOCATION. Their
  events, listed with `smoke-gcal.yml`'s `show` input on 2026-09-30, decided
  each one. Four were right to pin, 294 events in all. St. Herman's Orthodox
  Church in Edmonton is 116 services, all at the church. Betlehem in Bergen
  had 101 of 154 at its hall; `venue_skip` keeps off the weekly online prayer
  meeting ("på nett"), the weekly street evangelism and a camp at Alværa.
  Lasswade Archery Club had 72 of 131: it shoots at a school hall AND at Grove
  Farm, so only the sessions its titles place at Lasswade are pinned. CVMC's
  5 regattas are at its harbour. Five were wrong to pin. Mercedarias de la
  Caridad is the Diocese of Málaga's whole agenda: cathedral masses, councils,
  and "XXVII Domingo del Tiempo Ordinario", which is not an event. Pitkäjärven
  Vaeltajat and Mankkaan makasiini are scout troops whose entries are trips.
  Ruderclub Rapperswil-Jona lists a meeting in Lausanne and a camp in
  St. Moritz. Chiro JEZ holds its ball at another hall. Each carries a
  `_note` saying why. 4 of 9 is why discovery still writes no `venue` for
  an ics candidate (`to_candidate`): a venue is a claim about every event
  that names no place, and here it was false five times out of nine.
  `venue_skip` is a per-source regex over the title. A match is left
  unplaced, and the ics log line counts it.

- **THE PIPELINE'S OWN INFRASTRUCTURE APIS REFUSE CRAWLERS TOO.** Checked
  2026-09-30 with `robots_txt.py` while looking up those venues. Photon,
  which geocodes every LOCATION the ics adapter reads, is `Disallow: /`.
  Nominatim disallows `/search`. overpass-api.de disallows `/api/`, which is
  the endpoint OSM discovery, all three OSM places adapters and the markets
  adapter call.
  api.openstreetmap.org disallows `/api/`, www.openstreetmap.org `/node/` and
  `/search`, and query.wikidata.org `/sparql`. Each publishes a usage policy
  for exactly the programmatic use the pipeline makes of it. So "respect
  robots.txt", read literally, would stop the geocoder and every OSM walk.
  And the verify gate reads it literally, so it refuses an OpenDatasoft
  dataset for the same stock `Disallow: /api/`. The distinction the owner has
  kept in practice is between a PUBLISHER's own pages and feeds, where
  robots.txt is that publisher's consent (Squarespace's JSON, DICE's API, and
  since 2026-09-30 Google's iCal export), and a documented API used within its
  usage policy. The owner drew the line there that day (see the robots
  note above): the APIs are exempt, the publishers' pages and feeds are not.

- **A WIX SITE'S EVENT ROUTE IS ITS OWN, ALL OF THE PATH IN FRONT OF THE SLUG, AND A WIX EVENT PAGE IS NOT A LISTING.** `to_candidate` wrote `/event-info/{}` for every Wix find. On the 14 Wix sites in `jsonld_sources.json` (2026-10-04) that route answers on 2 (Sea Monster Lounge, Remy's). On the other 12, `/event-info/<slug>` was a 404 and the site's own route a 200: `/event-details/` on 9, a renamed `/events/` on 3. Also, 13 of the 15 entries had ONE event's page as `listing`, a source that dies with that event. `find_calendar` now reads the route off the page's own same-host links that run through a slug from the warmup data's EVENT objects (not blog posts, which ship `"slug"` too). It keeps everything in front of the slug, because the adapter `urljoin`s the template against the listing's ORIGIN and a free site lives at `<user>.wixsite.com/<site>/`. Example: centrecultureltheux.wixsite.com/cctheux (13 events, 12 upcoming) verifies False with `/event-details/{}` and True with `/cctheux/event-details/{}`. The ledger holds 20 wixsite.com Wix candidates refused 'no schema.org Event blocks found', every one checked at the host root. HEART Headingley's events all link TicketSource, which reuses the slug, so without the host test the route would read as `/heartcentreheadingley/`. A Wix page holding one event, or none and no Event block of its own, is swapped for the homepage that linked it. After the fix the 11 corrected entries verify on their homepages (78 upcoming between them), and KokoTeatteri ingests 11 events from 11 pages where it used to read one.
- **THE COMMUNITY WALK READ 31 METROS A RUN ONLY WHILE IT WALKED GROUND THE FULL SWEEP HAD ALREADY PROBED.** Over 13 runs (2026-09-22..10-03), the ledger already settled 71% and 57% of listed venues in runs 1-2. Past Yokohama (metro 50; the full sweep's cursor is at 69) that fell to 1-27%, with German and Dutch metros at 155-516 venues. A run makes about 950-1,450 live probes in its 55 minutes (2.3-3.5 s each). On 09-25 each probe took 22.9 s, when 155 of 163 probes were unreachable. So `--metros 40` never limited a run: 7 runs ended on the budget, and 6 on a metro Overpass refused four times running. Those 6 used 60 of their 330 minutes, and two read nothing. Overpass now gets 8 tries (each try failed about half the time: 67/134, 22/67, 12/22, 6/12), but only within 600 s. An ask can hang for its 200 s timeout, and eight hangs would be about 32 minutes on one metro, outside the deadline the caller checks between metros; the patience caps it at about 800 s, under the 865 s that four asks cost. A probe's connect timeout is now 6 s. Which timeout fired on the unreachable probes is not measured yet.

- **TWO REVIEWERS PER FEED STILL MISS A MIRROR IN ANOTHER BATCH; A FINGERPRINT
  OVERLAP DOES NOT.** The 2026-10-04 worldwide sweep for low-cost gatherings
  verified 107 candidates. Each ran alone through its own adapter, then two
  reviewers read its rows (data quality, community fit), with a judge on
  disagreement. 90 agreed (74 kept, 16 refused), and 17 went to a judge. 7 of
  those judge runs died on a session limit and were decided by hand from the
  same summaries: 5 Restarters mirrors, Trailkeepers of Oregon (2 of 21 trail
  parties carry an address the Census can match), and North East Museums
  (mostly ticketed exhibitions). Restarters.net serves one group under
  `network/<id>`, `group-area/<place>` and `group-area/<province>`. A batch that
  held both spellings caught the twin. Namur, Brabant wallon and Hainaut had
  their spellings in different batches, and only a pairwise overlap of the
  stores' fingerprints found them: 29 of 29, 79 of 79, 74 of 74. Run the
  overlap before a merge, not instead of the review. 74 feeds merged; two more
  had landed from another session the same day. They cover 32 countries and
  territories, with 3,771 upcoming rows: 2,858 placed by their own adapters
  and 1,028 US rows left to the Census pass.

- **OUTSIDE THE US A ROW THE ADAPTER DOES NOT PLACE IS GONE, AND A REVIEWER'S
  COORDINATE IS A CLAIM TO CHECK.** The sync's only geocoder is the US Census,
  so three single-venue Events Calendar sites placed nothing: Espacio Matta
  (0 of 13), Netanya AACI (0 of 15) and The Book Lounge (0 of 8). OSM venue
  blocks took them to 12 of 12, 14 of 14 and 8 of 8. Espacio Matta's block
  lists its `names`, so a show held elsewhere is not pinned to the centre.
  AACI's does not, so its 3 rows titled 'In Person or on Zoom' at the same
  street are placed. Coffs Harbour Landcare stays at 67 of 207: its groups
  work from Corindi to Toormina, and a block would put them all on one point.
  17 override pins were looked up in Photon and Nominatim before use. 14 match
  an OSM object to the metre. Gembloux uses the address point 73 m from the
  claimed one, Whitehead is street-level, and Downpatrick's bowls club was
  confirmed by name. One claim was wrong: a reviewer called 52.3837237,
  16.9600244 Poznan's Jubilat, and it is OSM's Dom Kultury "Polan 100". An
  override matches LOCATION exactly, so take the strings from the live feed,
  never retype them: Ljubljana's 'Slovanska knjižnica – 2. nadstropje' has an
  en dash.

- **THE OSM WALK READS ROBOTS.TXT NOW, FOR EVERY REQUEST AND EVERY REDIRECT HOP.** Until 2026-10-05 only `verify` read robots.txt, so discovery fetched what a venue linked. On Halifax, 10 of 11 library-branch probes fetched halifaxpubliclibraries.ca/explore/?post-type=..., which that host disallows (`Disallow: /explore/`), and one homepage redirected to facebook.com, which disallows everything. `_PacedSession.send` now reads the origin's robots.txt before sending anything: one read per origin per run, through the gate. Measured live: Halifax 12 requests refused and 15 robots.txt reads for 25 probes; Hamilton 19 reads for 28 probes; 0 disallowed requests sent. How each outcome is recorded:
  - A refused homepage, or a homepage that redirects somewhere refused, becomes a `refused` osm-venue row, with the rule in the reason, and `_dead_recently` skips it for 90 days.
  - An unreachable robots.txt is the week-long `unreachable`.
  - A challenge on robots.txt is counted, not written.
  - A Crawl-delay over 30 s means the page is skipped, never asked sooner.

  Civic discovery (`_discover_civic`) probed with a plain session until the same day; it now
  takes `_robots_probe_session` and parks a refused town homepage `refused` the same way
  (`test_discover_osm.py`'s civic cases; reverting it fails 3). Wikidata, a documented API,
  keeps the plain session.

- **FOUR PROBES AT ONCE BUY 1.6-2.3x, NOT 4x, AND ONE HOST DECIDES IT.** Measured 2026-10-05 on identical venue lists against main's one-at-a-time code, both inside robots.txt:
  - Halifax: 46.7 s down to 28.1-29.0 s.
  - Hamilton: 72.2 s down to 32.0 s. That is one main sample; a review run a day earlier implied about 53 s, which would be 1.7x.

  The host gate costs about 1 s per same-host follow-up: one worker of the new code took 67.3 s on Halifax. A metro's critical path is its biggest same-host chain (11 of Halifax's 25 venues are on one library site), and the other workers sit idle while it drains. The run's cache takes the repeats off that chain: 11 of 58 requests on Halifax and 19 of 80 on Hamilton were repeats under main, 1 and 0 now.

- **THE LEDGER HAS TWO NEW KINDS OF OSM-VENUE ROW, SO ITS TOTAL WILL STEP UP.** These are `unreachable` (parked 7 days, UNREACHABLE_TTL_DAYS) and robots.txt `refused` (parked 90 days). `catalog_curate.py ledger` now prints every status, so the header adds up: 42,762 = 3,723 ok + 38,719 broken + 291 empty + 9 refused + 20 reopened on 2026-10-05. `coverage_snapshot` counts every row in `ledger.total` but only `fail` in `dead`, so a jump in `coverage_history.jsonl`'s ledger total after this change is these rows.

- **A METRO WHERE MOST PROBES RAISED IS NOT READ.** With `find_calendar` raising on every venue, the pool tallied 30 errors, wrote nothing, and moved a 3-metro cursor three metros (review, 2026-10-04). It now stops when at least 3 probes, and more than half, have raised (OSM_PROBE_ERRORS_STOP): the metro stays unread and the run raises after saving the ledger. A single page that breaks the parser still costs only that venue.

- **ONLY WORKING AND COMPLIANT SOURCES (OWNER, 2026-10-05): 81 RETIRED, AND
  GITHUB'S VIEW DECIDES.** Evidence per configured source: production logs of
  runs 107 and 108 (Sat and Sun, by name), Sunday's audit (GitHub runner), a
  recheck from another network, and robots.txt for all 3,974 configured requests.
  *Refused* (56, into `_not_included`): every GitHub read was a 401, 403, a 202
  challenge, or a bare 307 with no Location. Most answer another network fine,
  so the block is on GitHub's address ranges, where the import runs: Golden,
  CO (2,102 events), Baltimore Magazine (1,728 upcoming), Prospect Park
  Alliance, Prattville, Seal Beach. The way back is the operator, never a
  disguise. *Operator says no crawlers* (7): `Disallow: /` on an API read
  (Vagancio, 3 of 70 Mobilizon instances, San Mateo County's market data, Mapa
  Cultural do Ceará, most of Brazil's supply), plus Kestrel Land Trust's feed.
  Gancio's and Mobilizon's stock files allow all, so those are the operators'
  choices. *Not working* (18, ledger `fail`, so discovery may find them again
  after DEAD_TTL): a 404 on every read (9 jsonld listings that were one Wix
  event's page), a 500, an HTML page, timeouts from GitHub on every read.
  KEPT, and why: 101 of the 102 iCal requests robots.txt refuses are Google
  calendars, read through the Calendar API since the key was set. 19 open-data
  API reads sit under OpenDataSoft's (and one SportSuite's) stock
  `Disallow: /api/`, under the 2026-09-30 API line: 12 Brisbane datasets, the
  two OpenAgenda exports, Basel, Bologna, Wallonia and Castilla y Leon. 25
  sources answer robots.txt with a challenge but serve their feed to
  production. An empty calendar is not a dead one: the audit read Edina's
  Braemar Arena as "0 vevents" the same weekend production kept 300 of 432.

- **A PLATFORM'S EVENT CAP HID MOST OF A LIBRARY'S PROGRAMME: 57 OF 244 CONFIGURED LIBCAL, COMMUNICO AND TRUMBA FEEDS REACHED LESS THAN 60 DAYS (2026-10-10).** LibCal's `ical_subscribe.php` returns at most 500 VEVENTs, as does Communico's `/feeds?data=`. Trumba returns 200 unless asked for `?events=N`. `verify` passes a capped feed because it still has future rows.
  - One read of every configured feed on the three platforms, under the production User-Agent, found 57 at the cap and reaching less than 60 days ahead: 34 Communico, 15 LibCal, 8 Trumba.
    - Fairfax County Public Library and Winnipeg: 500 events and 0 in the future (LibCal sorts the oldest first). Singapore's NLB GoLibrary: 1.
    - Arlington: 5 days. Montgomery County MD's Trumba calendar: 7 days. Brisbane's Trumba calendars: 9 days.
    - The Communico systems reached 7-17 days: Las Vegas-Clark County and Orange County 7, LA County and Hamilton 11, Sacramento 17. The audit's first figure of 22 days was wrong. It counted the VTIMEZONE block's `DTSTART:20261101` (the daylight-saving change) as an event. Count `BEGIN:VEVENT` blocks, never bare DTSTART lines.
  - The fixes are each platform's own parameters, not a new adapter:
    - LibCal: one feed per branch, `src=p&cid=N&cam=M`. A `cam` view is a location filter, not the audience view of the note above, so it is not the same calendar. FCPL's 9 branch views share 0 UIDs pairwise, and Arlington's 8 do too.
    - Communico: a location filter inside the base64 `data` (ids from the site's own eeventcaldata), grouped to stay under 500. MCPL's 8 groups share 0 UIDs and hold 485 of the all-branch feed's 500.
    - Trumba: `?events=2000`. Seattle Public Library's calendar then returns 1,074 VEVENTs (all of it) and Montgomery County's 1,571.
  - The capped entry is removed in the same commit, or its rows double-list.
  - Outcome on 2026-10-10: 45 systems split into 319 feeds and 8 Trumba calendars widened, all verified, with UIDs disjoint within each system. Examples of rows in the next 90 days:
    - Columbus Metropolitan: 500 to 6,759. Miami-Dade: 500 to 5,236. Las Vegas-Clark County: 500 to 3,764.
    - Winnipeg: 0 to 1,085. Singapore's GoLibrary: 1 to 489.
  - Not splittable: Newark (NJ) and Oceanside (CA) have no branch filter. Airdrie and White Plains are single buildings over the cap on their own. Partial (still capped in one feed): Heights' Lee Road reaches 68 days, Hamilton's Central and Orlando's main library under 90.
  - Every split adds a request to the ICS step. That step already stops at its 220-minute budget after about 438 of the 2,200 feeds (run 120), so it reads the config in about 5 days.

- **A GOOGLE CALENDAR HAS SEVERAL PLACES ON A PAGE, NOT ONLY THE IFRAME
  (2026-10-12).** Polish Home (polishhome.org, Seattle) was filed no-calendar on
  2026-10-11 by a walk that HAD followed its /calendar/ page: Pretty Google
  Calendar keeps the id in an inline script, `pgcal_inlineScript({"gcal":...,
  "google_api":<the site's own key>})`. `mapsee_gcal.page_ids` reads iframes,
  pgcal "gcal"/"cal_ids", FullCalendar `googleCalendarId`, subscribe `cid=`,
  event-link `eid=` (base64 '<event> <calendar>', @m=gmail.com,
  @g=group.calendar.google.com; how a Simple Calendar page names its calendar)
  and bare export URLs. It never reads `google_api` or `googleCalendarApiKey`
  and returns nothing without an '@'. Measured honestly: of 55 readable
  no-calendar centre homepages and the pages they link, 1 carried an id in one
  of these forms, and 4 published their programme only as plain HTML.

- **A VERDICT THE PROBE REACHED RECORDS WHICH PROBE REACHED IT.** osm-venue rows
  carry `probe` (catalog_discover_osm.PROBE_VERSION, 2 since 2026-10-12) and the
  `cal_url` the probe read (never the homepage, never a URL carrying an
  address). A no-calendar or offsite row from an older probe has lapsed in
  `_dead_recently`, now the one predicate both the walk and verify ask (verify
  kept its own copy, and proposed-then-dropped a centre whose old row sat under
  its candidate's own key). The bump released 37,806 no-calendar and 632
  offsite rows (they would have expired by 2027-01 anyway). Bump PROBE_VERSION
  only when the probe learns to see a calendar it could not see before.

- **A CENTRE'S CALENDAR IS PROPOSED ON THE CENTRE, AND PINS ONLY WHAT NAMES
  IT.** An ics find through community_centre, library or social_centre gets a
  venue block from the OSM element: name, lat, lon, city/region/postcode/country,
  `street_hint` (100 of 106 Seattle-area centres with a website have one),
  `aliases` (16 of 106), `pin_unnamed: false`, and NO `address` (the sync's
  Census re-geocode needs a street, and would move the row off the centre's
  4-decimal key). About 10 of 30 community_centre ics finds belonged to another
  body (sport clubs, scouts, a church, a youth group, hall-booking diaries) and
  20-25 of the 259 configured centre/library finds are wider than the building,
  and curate-catalog.yml merges with no person in between: so an event that
  names no place stays unplaceable until a person who has read the calendar
  deletes `pin_unnamed`. The adapter logs how many that holds back.

- **WHAT A CENTRE CALLS ITS PROGRAMME, AND WHAT IT YIELDED.** CAL_LINK_RX ranks
  programme words behind calendar words: programs, classes, activit-,
  actividad/atividad, aktivit/attivit, termine (Gemeindetermine yes, Determine
  no), diary, schedule; "What's On" is a calendar word. MAX_FOLLOW is 3 in the
  osm walk, 2 in the civic walk (city homepages unmeasured). Over the 55 saved
  centre homepages the words add 11 follows on 8 homepages and the third follow
  6 on 6 (requests +31%), and none of the 17 new pages carries a
  machine-readable calendar. Offsite links are read on followed pages too, but
  never a link to ONE event (/e/, /event/, /events/<n>): a centre's events page
  lists other organisers' events. Share buttons, posts, photos and videos are
  never offsite (17 of 632 offsite rows were these).

- **A DISCOVERED PERSONAL ADDRESS IS HELD, AND APPEARS IN NOTHING COMMITTED OR
  PUBLIC.** A discovered ics entry whose Google id is @gmail.com or
  @googlemail.com is judged by verify and written to the ledger under
  `held:<sha256(id)[:16]>` with the venue's homepage, metro and provenance; it
  never reaches merge, its log lines print the name only, and a URL carrying '@'
  is printed host-only. `catalog_curate.py ledger --held` is the owner's list.
  Expected share: 40 of 110 Google calendars found through a community_centre,
  4 of 15 through a library. 70 ledger keys committed before this change still
  contain an @gmail.com id. amenity=social_centre is a selector now, and the
  pinned community walk (community_centre, library, social_centre) kept its place
  (US:Kansas City, 205 of 261).

- **A HAND-TARGETED BATCH PAYS WHERE THE SWEEP CANNOT REACH, AND A DIRECTORY IS
  THE INPUT THAT PAYS.** 2026-10-23: six agents, one thin cell each (volunteer,
  kids, running/outdoors, continental Europe, Latin America/Asia-Pacific,
  Eastern Europe/MEA), each candidate then read by a second agent told to refute
  it. 97 proposed, 87 kept, 85 passed `verify` plus 2 Mapas Culturais registers.
  Yield per input: about 300 volunteer-organisation homepages gave 10 (3%); the
  RRCA club directory (947 club pages, 821 hosts) gave 6 run clubs, because the
  norm is a club with no venue (NY Flyers 0 of 50 events with one, Mountain
  Club of Maryland 0 of 158); 85 children's-museum and science-centre homepages
  gave 22 fingerprints and 8 survivors once the titles were read (standing daily
  rows, planetarium shows, stale exports); 57 zoos, aquaria and botanic gardens
  gave nothing worth a row (Lincoln Park Zoo 53 of 58 'Fall Fest'); Wikidata
  institutions with an official website (library Q7075, cultural centre
  Q1329623, P856) gave 3,066 hosts in no config or ledger, about 70
  fingerprints and 15 sources. Homepages picked by hand: 1 in 300. Small Finnish
  municipalities run their whole calendar on The Events Calendar (4 of 4 found
  were in no ledger row), so the civic walk has not reached Finland's ~300.

- **MOST OPENAGENDA AGENDAS ARE DEAD, AND A LIVE ONE IS OFTEN ONE SERVICE.**
  2026-10-23: 451 of 541 agendas matched by keyword (83%) and 87 of 96 found by
  city name had no future event. Of the live ones, '14e quartiers populaires'
  is 128 of 192 timings at France Services desks. Count distinct titles, not
  timings. Agendas overlap: the Association des communes genevoises agenda
  holds 963 of the City of Geneva's 1,119 events, all 21 of Onex's and all 38
  of the libraries', while Vernier (0 of 70) and Nyon (1 of 72) are not in it.
  The search API (`openagenda.com/api/agendas?search=`) answers keyless and
  robots.txt allows it; the export is `/agendas/<id>/events.v2.ics`.

- **A LEDGER `ok` ROW THAT NO CONFIG HOLDS IS USUALLY A DECISION, NOT LOST
  WORK.** 2026-10-24: 268 ok rows had no config key. 154 are declined in a
  `_not_included`; 71 were configured once and removed by a later commit (46 by
  the split of capped library feeds into branch groups); 43 were never
  configured, mostly hand decisions of the 2026-10-04 batch (Restarters'
  `group-area/<place>` spellings mirror its `network/<id>` feeds 29 of 29, 79 of
  79, 74 of 74). Re-merging from the ledger would bring the mirrors back. A
  candidate a reviewer refused leaves no status of its own, so the reason lives
  only in a `_not_included` entry or a commit message.

- **A CIVIC TURN OUTSIDE THE US ENDS EARLY, SO THE US NOW USES THE REST OF ITS
  TEN MINUTES (2026-10-23).** Runs 114, 116, 118, 121 and 123 were non-US
  turns (MX, NO, FI, JP, AT). They took 3.6, 7.1, 2.6, 3.7 and 6.3 of their 10
  minutes and walked 344 cities, for 4 candidates and 0 verified. The one US
  turn since the rotation began (run 108) read 55 cities in the 10 minutes,
  about 11 s a city, and verified 31 (29 ics, 2 tribe). The US sorts last
  thinnest-first, so it gets one turn in about 30. Before the rotation, the
  walk had given 1,228 configs from 2,140 US cities (0.57 a city); run 108
  gave 0.56. Configs: 1,228 civic-found sources carry a US suffix and 20 do
  not. `_discover_civic` now gives the time a non-US turn leaves (at least 60
  s, `CIVIC_TOPUP_MIN_S`) to one US batch from `offsets['US']`, until the
  deadline. The cursor still names the country whose turn it was. A cursor
  naming the US would restart the ring at the thinnest country every run,
  because the US is last in the order. Expect about +15 verified a day, and
  about 12 after junk. Per 31 verified, run 108's junk was 2 police calendars,
  2 rental/reservation calendars, 1 project page, and 5 feeds with a single
  VEVENT. 3,573 US cities remain (offset 2,197 of 5,770).
  `test_discover_civic.py` section 9 drives it.

- **THE COMMUNITY WALK HAD WRAPPED ONTO ITS OWN OLD ROWS, SO 09:30 IS NOW A
  SECOND FULL-SWEEP PASS (2026-10-23).** Runs 115, 117, 120, 122 and 124 were
  pinned to community_centre, library and social_centre. They verified 60 in
  234.5 osm-minutes (15.4 an hour). Over the same period, the daily full sweep
  verified 430 in 334 (77 an hour). The walk had wrapped: Kansas City 205 on
  10-12, Bordeaux 133 now. 86.5% of its 6,087 probes re-asked keys the ledger
  already held. Re-asking rows an older probe version wrote verifies about
  1.0% (99 per 9,898), against 3.0-4.7% per probe on new ground. Per venue,
  centres are not the problem: 5.22% vs 3.87% for other kinds in 10 fully
  walked metros. The 09:30 cron now runs osm over every kind, 40 metros, on
  the shared `osm` cursor. The `osm|community_centre,library,social_centre`
  slot stays in curation_cursor.json, so a dispatch with osm_kinds can resume
  it. The gain depends on the ground. DE metros 117-128 are new (6,840 of
  7,007 .de rows are probe v2). Metros 129-178 (FR, CA, AU, GB) are mostly
  lapsed v1 rows (.fr 1,217/1,855, .ca 685/711, .au 1,034/1,078, .uk
  1,165/1,319), so expect parity with the old walk there. The US non-centre
  kinds at 179-260 are new again.

- **A CONTACT-SENTENCE RATE FROM ONE SAMPLE CAN BE ZERO AND STILL WRONG
  (2026-10-24).** The Natuurwerkdag's first live run read 49 job pages and
  dropped 0 contact sentences, and _measured said so. The review's 15 other
  pages had 3: a named person with a mobile on 2, an organisation's e-mail on
  1. Over all 86 distinct pages read that day, 4 carry one. Record a privacy
  filter's yield over the widest sample there is, not over the run that
  happened to be logged. natuurwerkdag_sources.json is also in
  catalog_curate._ROBOTS_EXTRA, as the HTML adapters reading a publisher's own
  pages are.

- **EVERY HOMEPAGE THE WALK ASKS IS WRITTEN DOWN, SO A RESUMED METRO DOES NOT
  PAY FOR IT TWICE (2026-10-23).** 2,002 of 7,044 probes in daily runs 118,
  121 and 123 (28%) left no ledger row, so a metro the deadline cut short
  asked them again. Berlin's second visit (run 121) spent about 500 of its
  2,443 probes on run 118's homes, and its `configured` tally went from 46 to
  158. Now a probe that produced a candidate writes the home `found` with
  `cal_key`, the candidate's ledger key (the hash for a held calendar). A 4xx
  other than 429, a Crawl-delay past the cap, or a find no candidate could be
  made of writes `probed`. Both are osm-venue rows, parked
  UNREACHABLE_TTL_DAYS (7) by `_probed_recently`, and written only where the
  home has no row or an osm-venue one, never over a verify's. A `found` home
  whose cal_key is configured or declined is skipped as `configured` with no
  TTL (the community walk re-probed 91-170 such homes a run). A challenge, a
  429 and a 5xx are still not written. verify, coverage_snapshot and the
  health check read only ok/fail/empty/refused, so the new rows only raise the
  ledger total, as `unreachable` did. `python test_discover_osm.py`.

- **A JSONLD FIND IS PROPOSED ONLY WHEN ITS LISTING SHOWS AN EVENT
  (2026-10-23).** 'no schema.org Event blocks found' was 154 failures in 6
  daily runs, about 26 a run. In a sample of 16, all 16 were builder or plugin
  labels with 0 matching links. `events_evidence` is the page's own Event
  block, Wix events in its warmup data, or a link the candidate's
  `link_pattern` matches (`jsonld_link_pattern`, absolute and on the listing's
  host, as verify reads it). It is read off the page that becomes listing[0],
  not the page in hand: the homepage when Wix switches to it, the first
  followed page in the ok-homepage branch, and True when `_prefer_listing`
  walked up to a parent. A reviewer's read of the configured OSM jsonld
  sources without an Event block found 35 of 35 readable ones pass: 11
  wp-event-manager and 5 modern-events on the link pattern (3-49 links each),
  and 20 of 59 sampled Wix on wix_events (3-110 each). A find without evidence
  is tallied `jsonld-without-events(<labels>)` and parked `osm probe:
  no-calendar` for DEAD_TTL, so a later PROBE_VERSION re-asks it.

- **AN OLDER PROBE'S VERDICT LAPSES AT 60 DAYS, NOT THE DAY THE PROBE IMPROVED
  (2026-10-23).** Lapsing every v1 no-calendar/offsite row at once sent both
  walks back over ground they had read: 86.5% of the community walk's 6,087
  probes in runs 115, 117, 120, 122 and 124 re-asked a key the ledger already
  had. Re-asked v1 rows verified 1.0% (99 of 9,898), against 3.0-4.7% per
  probe on new ground. `PROBE_REASK_DAYS = 60` in `_dead_recently` re-parks
  26,174 of the 28,947 v1 rows on the 2026-10-24 ledger; the other 2,773 are
  60-89 days old and stay lapsed. verify asks the same predicate, so a v1 row
  under 60 days old is known-dead to both. The note 'A VERDICT THE PROBE
  REACHED RECORDS WHICH PROBE REACHED IT' now holds from day 60, not from the
  bump.

- **A PARKED HOMEPAGE MUST NOT COST THE CALENDAR IT FOUND (2026-10-24).** The
  walk stops STARTING probes at --limit and lets the running ones settle, so
  it returns up to OSM_PROBE_WORKERS - 1 finds past the limit, and settle has
  already parked each one's homepage `found` for a week. cmd_discover then cut
  the list at the limit: with --limit 2 and 4 workers it found 5, parked 5 and
  wrote 2, and the resumed metro skipped the other 3 as probed-recently, so
  they waited for the walk's next lap. The osm backend's finds are now written
  out whole (at most 303 at CI's 300); the other backends are still cut. The
  same review closed three smaller costs. A held calendar's row names it by
  `_held_key` hash, so the configured skip also asks the hash of every
  configured or declined Google iCal key; without it, a held calendar the
  owner added by hand had its home asked again every week. A jsonld find with
  no event is parked only where the homepage's row is the walk's. A lapsed
  offsite row keeps its organizer link (760 osm-venue offsite rows carry one
  on the 2026-10-24 ledger, 301 v1 and 459 v2) when the re-probe answers a
  4xx, a Crawl-delay, a timeout or an unusable find: `ledger --offsite` lists
  a link only under an offsite reason, so the row is left as it is and
  unparked. A fresh no-calendar or offsite verdict, or a find, still replaces
  it. `python test_discover_osm.py`.

- **A CIVIC TOP-UP ASKS WIKIDATA ONLY FOR AS LONG AS IT HAS (2026-10-24).**
  The US top-up can start with 60 s of the 10-minute civic budget left.
  `cities()` waits up to 200 s a request, and a 429/503 adds 75 s and another
  200 s, so one unbounded ask could run the backstop about 8.7 min over, in a
  daily job measured at 69.6-73.7 of its 90 minutes. The top-up's ask is now
  bounded by the time left less 30 s (at least 20; the US answers in 1.9 s). A
  DMO ask is bounded by the time left under its own 45 s, and none is made
  past the deadline, where the walk reads no city. A turn keeps the 200 s,
  which Canada's 117 s answer needs. Not yet bounded: `_sparql`'s single
  Retry-After sleep (up to 75 s, in catalog_discover_civic.py).

- **`catalog_curate.py robots` reads only CONFIG and `_ROBOTS_EXTRA`
  (2026-10-24).** kct_sources.json was in neither, so the report listed 0
  kct.cz requests of 5,586. It is in `_ROBOTS_EXTRA` now (5,587). 16 other
  `*_sources.json` are still in neither: affiliate, barcelona, bibliocommons,
  bikereg, facility_hours, linkedevents, montreal_loisirs, osm_amenity,
  osm_food, osm_secondhand, phl_parks, program, recital, restaurant,
  runsignup, toronto_rec. A config whose adapter reads a publisher's own pages
  belongs in `_ROBOTS_EXTRA`; a documented API does not.

- **OUTSIDE THE US A NO-CALENDAR VERDICT IS MOSTLY TRUE: THE CALENDAR EXISTS
  AND PUBLISHES NOTHING A WALK CAN READ (2026-10-25).** 60 non-US homepages
  the ledger filed no-calendar (30 civic-city in FI, NO, JP, AT, DK, SI, SE,
  LT, IS, MX; 30 probe-2 osm-venue rows in PL, CZ, FI, SE, DK, NO, JP),
  re-probed with find_calendar through the walk's own gated session. 56 were
  readable. The first thing that stopped the walk: 24 an HTML-only calendar
  (RIS-Kommunal's per-event iCal; Japanese, Slovene, Polish and Czech
  municipal CMSs; WordPress posts); 12 a platform with an API and no adapter
  (Eventz.today 3: tapahtumat.nokiankaupunki.fi, kajaani.fi,
  postojna.dogodki.today; Cruncho 2: Halmstad, Skellefteå; Moya FullCalendar
  2: olfus.is, vik.is; DPL CMS 2: genbib.dk, rdb.dk; LinkedEvents 1:
  kalenteri.jyvaskyla.fi, which is keskisuomievents.fi/api/v1 with 2,198
  events from today and a robots.txt that allows it; Helmet 2, which is
  Helsinki's LinkedEvents and ingested already); 13 no calendar on the site; 6
  JavaScript-only; 1 robots.txt. 14 named the calendar only in a word the walk
  lacked. 7 sent no header charset (all 6 Japanese) and were read as Latin-1.
  3 spent a civic follow on a waste or meeting calendar and 3 on a prevent…
  link. 0 hid a calendar link in a single-quoted or unquoted href. 2 followed
  an &amp;-mangled URL (rousinov.cz answered 400). Unescaping hrefs is NOT
  done yet: 14 ledger keys and 9 ics_sources.json lines carry an entity, so a
  fix would re-propose them under new keys unless dedupe learns both spellings
  first. The hand-found Finnish towns (Vesanto, Muhos, Hirvensalmi,
  Rautalampi) are found by the old probe; the civic walk had not reached them.
  Recall on 255 configured calendars in 14 of these countries, probed from
  their homepages: 233 found by the old probe, 44 of the 49 found by hand
  among them.

- **THE WALKS' OTHER LANGUAGES ARE A FALLBACK, ONE FOLLOW AT MOST
  (2026-10-25).** Of 56 readable non-US homepages filed no-calendar, 14 named
  their calendar only in a word the walk did not read (Wydarzenia, Akce,
  Dogodki, Viðburðir, Hva skjer, Tapahtumakalenteri, イベント). Read in the same
  pass as the old words, these words moved 14 of 255 configured calendars to a
  key no config holds. So they are read only when the old words led nowhere
  and the homepage shows no platform, and they get one follow at most
  (INTL_MAX_FOLLOW). On 325 readable non-US no-calendar homepages that cost
  646 -> 730 requests and found 1 verify-passing candidate. A link that writes
  waste, bookings or meetings onto the calendar word (Müllkalender,
  Hentekalender, Møtekalender, varauskalenteri), or names occupancy, is not
  followed: 15 osm-venue ledger rows had one as their first followed page, and
  0 of 5,529 shipped entries match. `(?<!pr)events?`: 81 osm-venue rows had a
  prevent... page as theirs. A page whose header names no charset is decoded
  by its own <meta>: 7 of 56 sample homepages, including all 6 Japanese.

- **EVENT ORGANISER'S EXPORT IS THE SITE ROOT'S, NOT THE HOMEPAGE'S PATH
  (2026-10-25).** Its FEED_TEMPLATE reads {root}, the scheme and host only.
  From {origin} (the homepage as it answered, path included), two OSM venues
  on subpages of one WordPress site proposed two keys for one export. The
  subpage spelling is not even the calendar: depana.org/?feed=eo-events is
  869,625 bytes with 443 VEVENTs, while
  depana.org/assemblea-general/?feed=eo-events is a 350-byte VCALENDAR with
  none, which the probe accepts and verify fails. A WPML language prefix loses
  nothing: jidyszland.pl/pl/ and the root give identical 227 bytes. All 8
  eo-events keys in configs and ledger sit at the root. My Calendar still uses
  {origin}, and it has the same duplicate-key flaw
  (essenfueralle.org/beziehen/biel-bienne/ and /zuerich/ export byte-identical
  feeds). It cannot move to the root until the dedupe learns its path
  spelling, because 4 configured My Calendar feeds carry a path
  (photofri.ch/pcfwp/, papermuseum.jp/ja/, kultur-vor-ort.com/mosaik/,
  leroy-groningen.nl/het-leroyhuis/).

- **A PLUGIN THAT OUTRANKS THE PAGE FOR ITS EXPORT DOES NOT WHEN THE EXPORT
  DID NOT ANSWER (settled_adapter, 2026-10-25).** My Calendar, Event Organiser
  and Events Manager rank above jsonld-event, Modern Events and WP Event
  Manager in adapter_for. When their FEED_TEMPLATES export was refused,
  switched off or not a VCALENDAR, a site the other reader would have shaped
  was parked ics-without-feed again on every probe. The find is now re-read
  without those labels, and keeps `ics` and its reason only when nothing else
  names an adapter. Incidence is unmeasured: 0 of the 9 ics-without-feed
  ledger rows carry a second label.

- **A CALENDAR THAT NAMES ITS PLACE ONLY IN THE EVENT URL IS A `url_venues`
  BOOK AWAY FROM WORKING (2026-10-25).** Texas Parks & Wildlife's iCal
  (plone.app.event `@@event_listing_ical?mode=future`) has 609 VEVENTs with no
  LOCATION and no GEO, and the adapter dropped every one. 570 of them sit
  under /calendar/<park>/ in 68 park folders (474 upcoming); 39 sit in 4
  statewide folders (education, recruiting, Texas Outdoor Family, events) that
  are somewhere different each time.

  `url_venues: [{pattern, venue}]` pins a no-place VEVENT whose absolute URL
  matches a pattern. It runs before the source's own `venue`; `venue_skip`
  still applies; and the log counts the VEVENTs no pattern knows, so a new
  park folder shows up.

  The book came from each park page's printed "Latitude:/Longitude:", read
  once at 1 req/s; the 5 park units came from their parent park's page. Every
  point is within 15 km of Photon's answer for the park (median 1.1 km). Dry
  run: 469 kept, 444 rows within 120 days at 65 parks. In their own text, 6 of
  474 upcoming park events are elsewhere: 2 ONLINE PROGRAM and 4 outreach
  events. The venue_skip catches 5; Buescher's Trunk or Treat stays about 4 km
  off, because Purtis Creek's event of the same title is at its park.

  Plone stamps every VEVENT TZID=US/Central, El Paso parks included, and the
  event page shows "8:30a". So `wall_clock_tzids: ["US/Central"]` lets the
  sync zone the 3 El Paso parks as America/Denver.

  The candidate is held for TPWD's terms (platforms-probed.md).

- **A JSONLD HOST THAT ASKS A CRAWL-DELAY OF 30 s OR LESS CAN BE PROPOSED NOW
  (2026-10-25).** The adapter reads robots.txt itself, so `_PACED` in
  catalog_curate.py does not need 'jsonld': the config's `crawl_delay` only
  lengthens the pace. A host asking more than 30 s is read from its listing
  alone. verify_jsonld still sends the listing and the first event page back
  to back, which breaks a 10 s delay by one request; it should pace by the
  file it just read. GAM-style sites (an Event on every detail page, none on
  the listing) already work through link_pattern: GAM read 6 of 76 linked
  pages and kept 2 (2026-10-25).

- **THE VOLUNTEER DOOR'S THREE UNCHECKED PLATFORMS, GATED 2026-10-25:
  HUMANITIX REFUSES BY ITS TERMS, BETTER IMPACT PUTS THE PLACE IN PROSE,
  GALAXY DIGITAL IS READ.** All three were checked with our own User-Agent.
  - Humanitix: robots.txt is `Allow: /`, but its Website Terms of Use 2(d) say
    you will not "Use any software, automated device, robot, spider, scraper,
    or other process or means to access, retrieve, scrape or index the
    Websites or any content on the Websites without our express written
    consent", and clause 4 forbids to "copy, monitor ... extract ... publish
    or distribute any material". That is a refusal (Northey Street City Farm,
    Perth City Farm, Green Adelaide and Get Outdoors Nevada stay out).
  - Better Impact (MyImpactPage): app.betterimpact.com/robots.txt disallows
    only /Status, /Application, /Content, /Images and /System, and its SaaS
    agreement 2.4 binds the customer. It passes, but the 26 Sacramento
    activity pages read give the place in prose ("3901 Land Park Dr. (picnic
    area behind Fairytale Town)") and sign up through "Fill in an
    application". Not built.
  - Galaxy Digital passes and is built as mapsee_ingest_galaxydigital.py:
    - The same 1,151-byte robots.txt on 4 portals and on api2: `User-agent: *
      / Disallow:`.
    - galaxydigital.com/terms-and-conditions licenses the software to the
      customer ("Reproduce, modify, copy, deconstruct, sell, trade, or resell
      the Services") and says nothing of reading public pages.
    - Each portal's "Terms and Conditions" link is its /privacy page.
    - An operator's own site must be read too. Olympia: "may be distributed or
      copied", but lists of individuals "may not be used for commercial
      purposes". Portland and Mecklenburg: nothing on reuse. www.wwu.edu
      failed TLS from our client (robots.txt unreachable, so RFC 9309 says
      disallow), so WWU's portal is parked in galaxydigital_sources.json
      `_not_included`.
  - VolunteerMatch and Idealist remain off-limits by ToS.

- **A HAND SWEEP OF LIBRARY PLATFORMS FOUND 98 SYSTEMS NO BACKEND DISCOVERS:
  44,880 PROGRAMMES IN 90 DAYS (2026-10-25).** No discovery backend finds a
  BiblioCommons tenant, a Communico tenant or a LibCal calendar id; each was
  found by hand, checked by a second agent told to refute it, and passed
  `verify` under the production User-Agent in host-paced rounds (LibCal
  tenants ask Crawl-delay 10).
  - BiblioCommons: 20 systems, 7,266 rows (Dayton Metro 2,027 to Laurel County
    86), every row on the gateway's own branch point.
  - Communico: 40 systems as 77 feeds, 18,842 rows. Communico ignores its own
    `days` filter and caps a feed at 500, so a big system is split by location
    id until each feed reaches its horizon; a feed capped short of 90 days
    (Hartford Downtown, Buffalo Central) was dropped.
  - LibCal: 38 systems as 123 feeds, 18,772 rows.
  - Placement: 1,299 LibCal and 2,247 Communico `location_overrides` pin each
    room to its own branch, where the tenant's record carried the wrong
    address (Allen County's Little Turtle under the Main Library's) or GEO
    0;0. In the final dry run 50,792 of 50,853 kept rows were placed and none
    at the wrong branch.
  - Left out: Delaware County PA (off-site rows the ics adapter cannot yet
    refuse), Cedar Mill/Bethany (already read through the wccls BiblioCommons
    gateway).

- **ONE SITE, ONE FEED: 31 SITES WERE READ BY THEIR REST ROUTE AND BY ITS ICAL
  EXPORT, AND THE EXPORT CAPS AT 30 (2026-11-01).** The sweep had verified both
  halves of The Events Calendar on 31 hosts (32 ics entries; extension.wsu.edu
  had two county slices) and merged both. Measured with the production UA:
  townhallseattle.org's export carried 30 VEVENTs, 25 of them the same title
  and date as the REST page (58 events in all); schuylkillcenter.org 29 of 30
  against 41; textilemuseum.ca 9 of 15 against 13. The export is capped at 30
  upcoming where the route pages the whole calendar: chattlibrary.org 831,
  events.miamibeachfl.gov 503, godalming-tc.gov.uk 114, fortwhyte.org 98,
  schlitzaudubon.org 97, against 30 each. Since 2026-10-25 mapsee_ingest_tribe
  had yielded to the ics feed on a shared host (sync-eventstore-and-paging.md),
  so each of these venues was on the map with at most 30 events. The 32 exports
  are out and the route is the writer; six REST entries took the export's more
  specific category (townhallseattle.org, torrent.es, teruel.es and
  extension.wsu.edu learning; kulturkinder.net and lebensnah.de kids).
  `mirror_of` (catalog_curate.py) keeps it so: `verify` and `merge` refuse an
  export of a site whose route is configured, a second export of a site that
  has one (the route answers the same calendar from any page: mezrab.nl's two
  URLs answered 2,089 identical UIDs, occii.org's /agenda and /events 1,790,
  win-e-v.de was configured six times at 10,229 each; 10 such aliases removed,
  each measured identical or a strict subset; einewelthaus.de's two kept, 0
  shared UIDs), and print a REST candidate for a site whose export is
  configured for a hand swap. A category, tag, venue or organizer export is a
  slice, so two slices of one site are not mirrors of each other. The
  test_ingest_tribe live-config check now asserts the inverse (no shared host);
  the adapter's yield stays as the guard for a pair added by hand. Their stored
  ics rows stay beside the REST rows until they are past, as the 10-25 note
  said they would. `python test_curate_mirror.py`.

- **A SINGLE EVENT'S ICAL DOWNLOAD IS NOT A CALENDAR (2026-11-01).** 54
  configured ics URLs had the shape of a per-event export (The Events
  Calendar's /events/<slug>/ical/, event.ics, addtocal.ics, download.ics?ids,
  kalender-eintrag/<id>/); 34 carried exactly one VEVENT and 33 of those had
  none upcoming - the next event is under a new URL, so the source dies with
  its event and the audit never flags it (`empty`, not `fail`). 29 removed (the
  other 5 went by another rule the same day). verify_ics now fails exactly one
  VEVENT behind such a shape as `fail`, naming the shape. The shape alone is
  not the rule: feeds.apps.wayne.edu/events/main/ical wears it with 167 VEVENTs
  and verifies.

- **THE FIRST BUDGETED AUDIT'S 128 FEED_DOWN, WORKED THE SAME DAY: 15 BACK, 3
  QUIET, 29 RE-FOUND, 80 RETIRED, 1 HELD; FEED_DOWN 1 (2026-11-01).** Sunday's
  audit (70 minutes, 7,238 of 7,238, 1,056 s of Crawl-delay waits across 4,934
  origins) left 128 fail/refused rows on configured entries, 116 of them `ok` a
  week before. Rechecked the same day from a second network with the verifier:
  12 of 19 network failures and 3 of 7 CivicPlus feeds answered (ok); 3
  CivicPlus categories are still listed on their site's /iCalendar.aspx
  (`empty`); the rest could not read robots.txt from either network (RFC 9309:
  refused). Of the 80 gone (404, 5xx, no Event blocks, no VCALENDAR, not json),
  `find_calendar` from each site's homepage through the walk's robots-gated,
  host-paced session found a calendar on 53 (46 on a page, 7 on the homepage;
  13 unreachable, 9 with none, 4 moved to a booking platform, 1 refusing): 41
  candidates, 31 verified, 26 merged (22 jsonld, 3 tribe, 1 ics; the rest were
  configured already under another entry). 36 of the 48 dead jsonld seeds were
  deep event pages ("A deep event page can be a better crawl seed", above); their
  replacements are listings. Retired, with the evidence written into
  `_not_included` (jsonld's map for an ics feed, as the reader documents): 47
  gone, 15 robots.txt refusals, 18 refusals (401-403) under the production UA.
  Held: Big Lake. FEED_DOWN after: 1. Dead entries must come out BEFORE the
  replacements are verified, or `mirror_of` refuses a site's replacement
  because its own dead REST entry is still configured; and `_not_included` is
  written only for a site that got no verified replacement, or it would decline
  the replacement. Entries, main to this commit: ics 3,578 -> 3,474, tribe
  1,953 -> 1,933, jsonld 1,241 -> 1,212, squarespace 279 -> 278; the civic walk
  (Canada, 101 cities from offset 120) added 7 verified of 11 proposed (6 routes, 1 iCal; 2 routes answered 0 upcoming, Iqaluit's iCal 500, Ingersoll's Google calendar is held for the Calendar API key), 8 US cities from offset 2232 before its budget ran out; the OSM walk's Overpass
  call for Newcastle upon Tyne did not answer, so its cursor stayed. Hamilton
  (NZ) was the one event metro of 179 with no civic-pin area and has one now;
  rvdehertog.nl's geocode_suffix named 's-Hertogenbosch without its country
  and read as a US metro in `coverage`. TRAP: a walk's ledger snapshot folded
  back with `reapply` wins a same-day tie (`_merge_ledgers` is `>=`), so a
  snapshot taken before a same-day re-verification reverts that key to the
  audit's `fail`: 2 of the 38 keys verified today (selk-mitte.de,
  cineteatropax.it/events, each replaced under its own old key) came back as
  FEED_DOWN after the fold-back and were verified again after it. Fold the
  walks back first, verify last.

- **MERGE USES A SOURCE'S IDENTITY, NOT THE FIRST VALUE IN ITS CONFIG KEY
  (2026-11-02).** Run 41436632518 verified 163 OSM candidates, including 2
  VenuePilot venues, then crashed after writing 161 additions to four other
  catalogs: `_canon` called `strip()` on an integer account ID. The commit
  step repeated the same failure, so none of the additions landed. VenuePilot's
  `account_ids` are valid integers; `_key_of` already sorts and joins the whole
  list into its `venuepilot:` identity. `cmd_merge` now uses `_entry_keys` for
  existing entries and candidates, also indexing every JSON-LD listing alias
  immediately. `test_curate_reapply.py` reproduces the empty-catalog crash and
  covers existing IDs, reordered IDs, distinct account groups, URL aliases,
  ODS and retries. The workflow's `set +e` also hid the first failure: the shell
  regression returned 0 for failures in both the first and last backend before
  the fix, and 1 afterward while still visiting all 5 backends. Successful and
  dry runs return 0; the existing always() snapshot/commit steps remain.

- **MOBILIZON DISCOVERY'S DIRECTORY WAS UNREACHABLE FOR 27 RUNS AND NO SUMMARY
  SAID SO; DISCOVERY NOW READS FEDIDB TOO (2026-11-08).**
  instances.joinmobilizon.org could not be reached from the GitHub runners on
  any daily curate run from 2026-10-12 to 2026-11-07: 27 runs and 0 Mobilizon
  candidates, after a last good read of 86 instances on 2026-10-11, and on
  2026-11-08 it was unreachable from a second network too. Each run printed
  "(instance directory unreachable: ...)", and the step summary then kept only
  verify's and merge's `^  FLAG` lines plus discover's `skipped:`, `advanced`,
  `UNREAD` and `SKIPPING`, so nobody saw it. FediDB (api.fedidb.org) is keyless
  and documented ("public, read only and needs no key"), its robots.txt an
  empty `Disallow:`; it lists 135 Mobilizon servers (4 cursor pages of 40) and
  205 Gancio ones (6 pages). `_discover_mobilizon` now reads both directories
  and unions them by host (`_fold_host` drops a leading www.); joinmobilizon's
  rows still face MOBILIZON_MIN_EVENTS (5) and MOBILIZON_MIN_HEALTH (50), and
  FediDB's carry neither (next note). Paging stops at FEDIDB_MAX_PAGES (10, 400
  servers) with a `FLAG ... UNREAD` line, and when neither directory answers
  discover prints `  FLAG every Mobilizon instance directory was UNREAD: ...`.
  curate-catalog.yml's summary now also keeps discover's own `  FLAG ` and
  `  requests: ` lines. A run with only joinmobilizon down still prints
  "(joinmobilizon directory unreachable: ...; FediDB alone this run)", which no
  summary pattern matches; the `requests:` line is what shows. On 2026-11-08,
  joinmobilizon down, FediDB alone gave 134 hosts: 59 configured, 2 declined, 6
  test servers, 67 probed, 18 proposed and 18 of 18 verified, against 0
  candidates on each of the 27 runs before (two of the 18 are declined since
  and one is held for size: notes below). Mobilizon discovery stays on every
  daily curate run, with a 5-minute `--max-minutes` backstop (ci-and-jobs.md).
  UNMEASURED: whether api.fedidb.org is reachable from the runners;
  joinmobilizon stays as the other source. `python test_discover_fedi.py`.

- **A FEDIDB HOST'S `status_count` DOES NOT PREDICT A CALENDAR, AND VERIFY
  CANNOT SEE A FEDERATED MIRROR (2026-11-08).** FediDB rows carry no
  totalLocalEvents and no health score, and their `stats.status_count`
  (nodeinfo localPosts) is no substitute. Against one searchEvents probe of 72
  instances: events.amanite.be had status_count 0 and 63 upcoming,
  agenda.gayfr.social 1 and 91, mobilizon.colibris-outilslibres.org 7 and
  1,746, even.tooot.im 3,442 and none. Gated at MOBILIZON_MIN_EVENTS it would
  have dropped 12 hosts, 6 of them with upcoming events, so it only orders the
  candidates. "Let verify decide" was measured too, and it is not enough. Of
  the 67 FediDB hosts that no config, decline, ledger row or test-server name
  knew, one probe each found 29 with nothing starting today or later, 6 with no
  usable answer, and 32 live, 14 of which mostly served the configured
  instances' own events: an instance that follows another serves its events
  through searchEvents, and the adapter reads it unscoped. f.termine.di.day 100
  of 100 from events.diday.org; cdp89, cirkau and colibris-outilslibres 81 of
  81 from agenda.collectifs.net; events.nomad.wf 92 of 97 from lekalepin.fr;
  events.daoine.eu 79 of 100 from mobilizon.ie; the lowest
  termine.refa.digital, 2 of 4. verify passes every one of them, and merge
  would write a second copy. So every candidate that clears the free gates gets
  one searchEvents probe (MOBILIZON_PROBE_LIMIT 100, no `sortBy`), and so does
  each configured instance: 67 + 66 probes in 24 s at 6 at a time. A candidate
  is quiet when no event begins today or later; searchEvents also returns
  events that began years ago, which is how events.doesliverpool.com's 6 and
  mobilizon.libreon.fr's 5 past-dated adverts looked live. A candidate is a
  mirror by Gancio's rule (`_resolve_mirrors`), ordered by searchEvents'
  `total` because the 100 read are a sample. The free gates also skip test
  servers: 6 of FediDB's 134 Mobilizon hosts, four of them (test2, test3, test4
  and tests.keskonfai.fr) copies of the declined keskonfai.fr;
  tests.keskonfai.fr answered 1,689 upcoming events.
  `python test_discover_fedi.py`.

- **SEARCHEVENTS' DEFAULT ORDER HIDES A CONFIGURED INSTANCE'S COPIES OF A
  CANDIDATE'S EVENTS; EACH EVENT'S `url` SHOWS THEM (2026-11-08).** Without
  `sortBy`, searchEvents answers latest start first: of the 89 instances that
  answered more than two events (limit 20, 2026-11-08), 87 came back in that
  order, and mobilizon.tavias.de ran from 2028-05-27 down to 2028-01-15. So a
  big configured instance's 100-event sample is its far future, and a small
  candidate's near-term events never meet it by title and start. The discovery
  probe (MOBILIZON_DISCOVER_PROBE) now also asks for each event's `url`, at no
  extra request: an event in a configured instance's sample whose url is on the
  candidate is the candidate's own event, served again, and
  MOBILIZON_SERVED_MIN (2) of them make the candidate a mirror. Live run,
  28.0 s for 67 candidate + 66 configured probes: the configured samples
  carried 3,746 events, 1,706 of them published on 42 other hosts. Five
  candidates had 2 or more: mobilize.berlin 208, klimatkalendern.nu 189,
  f.termine.di.day 100 and termine.refa.digital 4, all four also dropped by the
  title rule, and mobilizon.grin.hu, which answered no searchEvents itself. So
  the check changed nothing that day (mobilizon.chapril.org, which was
  proposed, had 1 such event). The other direction is visible: all 52
  upcoming events of mobilizon.com.br were published on eventos.coletivos.org,
  which no config and no directory row names. It was not a rule here; since
  the review of the same day a follower of ANY one host with fewer than
  MOBILIZON_SERVED_MIN events of its own is a mirror (A MOBILIZON CANDIDATE
  ONLY FEDIDB LISTS WAITS FOR A HUMAN, below). The ingest adapter now asks
  START_TIME_ASC (adapters-and-sources.md); this probe still sends no `sortBy`.
  UNMEASURED: how often that happens, and whether asking START_TIME_ASC here
  would let the title test catch these on its own.
  `python test_discover_fedi.py`.

- **TWO OF MOBILIZON DISCOVERY'S 18 VERIFIED CANDIDATES WERE ALL ADVERTISING,
  AND ONLY THE RECORD CAN REFUSE THEM (2026-11-08).** The FediDB union in
  `_discover_mobilizon` proposed 18 instances on 2026-11-08, and
  `verify_mobilizon` passed all 18. meetup.furryfederation.com, FediDB's
  busiest unlisted host (status_count 40,669), answered 42 upcoming events and
  all 42 are adverts: Vietnamese betting sites and SEO articles, agency adverts
  and 7 predatory-conference calls; `mapsee_spam.is_spam` refused none of them.
  mobilizon.public.cat answers 149 upcoming, and its first 100 are only 13
  distinct title-and-start pairs: IPTV resellers, LED drivers and a fat-tyre
  e-bike. Mobilizon discovery runs on every daily curate run (03:20) and merge
  needs no human, so both hosts are declined in mobilizon_sources.json's
  `_not_included` (11 entries now), which `_declined_keys()` reads before any
  probe. test_discover_fedi.py reads the REAL file and fails while either key
  is missing, so the discovery code cannot ship ahead of the declines. No rule
  for an all-advertising instance was attempted: one sample's titles decided
  these two (spam-and-content.md has the instance from the spam side). Both
  came from FediDB alone, and such a candidate is now held for a human (below). UNMEASURED: whether any of the other 15 proposed instances
  (the 18, less these two and the one held for size, next note) carries adverts
  that the per-row gate does not catch.

- **A MOBILIZON CANDIDATE WITH MORE THAN 1,000 UPCOMING EVENTS IS HELD FOR A
  HUMAN, NOT PROPOSED (2026-11-08).** politikvonunten.org answered 5,943
  upcoming events. Its sample has a federal funding call ("Förderaufruf
  Bundesprogramm ..."), a trade fair ("AGRAR Unternehmertage 2028") and
  Démosphère relays. Of the 61 candidates that answered on 2026-11-08, 5 had
  more than 1,000; four of those were already mirrors, so the hold took exactly
  this one, and the next largest kept candidate was mobilizon.tavias.de at 606.
  Size alone is not the objection: 7 of the 66 configured instances are over
  1,000 too (ticketzon.it 9,199, mobilisons.ch 2,149, mobilizon.fr 1,874,
  agenda.collectifs.net 1,724, event.portes-imaginaire.org 1,612,
  mobilizon.libretic.fr 1,599, events.diday.org 1,235), and each of those was
  added by hand, which is the point of the hold. MOBILIZON_MAX_TOTAL = 1000; a
  held host is printed as `too big: ...` and counted as `too_big`. It is not
  written to the ledger, so it costs one POST a run until someone adds or
  declines it. UNMEASURED: how much of politikvonunten.org's content is already
  read through configured ics or Demosphere feeds.
  `python test_discover_fedi.py`.

- **GANCIO HAS TWO DIRECTORIES, AND FIVE KINDS OF ROW IN THEM THAT ARE NOT A
  NEW CALENDAR (2026-11-08).** gancio_sources.json was seeded by hand (30
  sites). FediDB (205 rows, 204 hosts) and gancio.org/instances (74 bare
  instance roots, 15 not in FediDB; robots.txt 404, which RFC 9309 reads as
  allow-all) list 219 distinct hosts between them. One GET of /api/events per
  host (90 days ahead) found five kinds of row that are not a new calendar.
  REDIRECT ALIASES: FediDB lists a host and the host it redirects to as two
  servers (agenda.askapunk.nl, gancio.daghe.xyz,
  cal.fs-physik-meteo.uni-mainz.de, and fomo.rheinmain.social ->
  events.rheinmain.social, which is also where the configured rheinmain.social
  lands); three of the research's seven "mirror pairs" are redirects.
  FEDERATION: all.askapunk.net carries 0.99 of its 261 distinct events from 13
  other askapunk instances, events.karlsruhe-social.de repeats 107 of 107 from
  the configured keepkarlsruheboring.org, flypost.ie and flypost-gancio.fly.dev
  share 42 of 42, and tucsontimeline .info and .detritus.net 6 of 6. DEMOS AND
  TEST SERVERS: demo.gancio.org, legacy.gancio.org and des.convoca.la ("Gancio
  para pruebas", 83 of its 94 events from two configured instances).
  ONLINE-ONLY CALENDARS: at least 0.9 of events at a place named "online" on 4
  instances; the next is 0.5 and no configured site is above 0.29
  (GANCIO_ONLINE_SHARE 0.8). ADULT CALENDARS: two notes on. `discover gancio`
  follows redirects (now hop by hop, each asked like a request of its own: A
  REDIRECT IS A REQUEST TO ANOTHER HOST, below), and probes the 30 configured
  sites the same way so their final hosts and event sets are known. Mirrors are
  resolved smallest first with title+start as the key (`_resolve_mirrors`): a
  share of at least 0.5 (GANCIO_MIRROR_SHARE) and at least 2 shared events
  (GANCIO_MIRROR_MIN). An event counts as covered only if the copy already read
  is at least as placeable, which keeps an origin whose only other copy has no
  coordinates (devent.cz carries akce.nolog.cz without them). Dropped
  candidates were 0.98 or more covered; kept ones with 2 or more shared events
  were at 0.25 or less (gancio.pl 18 of 72, backend.prikbord.page 25 of 159).
  Smallest first keeps the 13 askapunk city instances and drops the aggregator.
  Live run with `--limit 12`: 351 requests in 65 s. Gate counts: configured 29,
  declined 5, ledger 1, test/demo 3, alias 4, quiet 35, online-only 4, refused
  1, unreachable 5, not Gancio 2, mirror 5. That left 125; 12 were proposed and
  11 verified (one connection reset). The whole pool is read every run, because
  the mirror test is only sound over all of it; `limit` cuts what is proposed,
  and GANCIO_MAX_PROBES (400) bounds what is asked. A replay of the same day
  with no limit proposed 128, so curate-catalog.yml proposes at most 25 a run
  unless a dispatch names a limit. It reads gancio on Wednesdays only, since
  one read is about 350 requests to volunteer-run servers that change slowly
  (the 03:20 run; the 03:50 gap sweep skips it when pinned to categories,
  because gancio carries none), and on a dispatch of all or gancio, with
  `--max-minutes 5`; test_workflow_contracts.py pins all three. default_country
  comes from the TLD unless nodeTimezone names another continent: sapratza.in
  is Sardinian, not Indian, and is the only one of the 64 TLD-country hosts
  whose zone contradicts its TLD. Gancio's default zone, Europe/Rome, is still
  set on German instances, so finer zone checks are not used.
  `python test_discover_fedi.py`.

- **FEDI DISCOVERY NOW RECORDS A REFUSAL, AND ASKS THE LEDGER ABOUT THE HOST AN
  ALIAS REDIRECTS TO (2026-11-08).** A 401, 403 or 429 from a Gancio or
  Mobilizon candidate used to be counted and never written down, so
  acties.todon.nl's 403 would have been asked again on every run.
  `_fedi_refusal` now writes a ledger row with status `fail`, the status verify
  writes for a 403 (`refused` stays a robots.txt verdict, see `_status_for`),
  and a reason like "discover gancio: http 403, a refusal; not asked again for
  90 days". `_dead_recently` skips such a host for DEAD_TTL (90 days), and
  `cmd_discover` saves the ledger whenever a refusal row was written. The free
  gates also asked the ledger only about the LISTED host: if old.example
  redirects to new.example and new.example is dead in the ledger, old.example's
  probe proposed https://new.example again (reproduced offline). The alias loop
  now asks `_dead_recently` about the host an alias lands on too, and prints
  "alias: <host> -> <final>, which the ledger has parked". Replay of the
  2026-11-08 Gancio data with calendar.askapunk.nl, gancio.daghe.org and
  cal.fs-physik-atmo.uni-mainz.de marked dead: the three aliases count as
  `ledger`, 179 candidates are probed and 125 proposed, none of them a dead
  host. With the real ledger the replay is unchanged: 128 candidates, 353
  requests, and one refusal row (acties.todon.nl).
  `python test_discover_fedi.py`.

- **ADULT CALENDARS ARE REFUSED BEFORE VERIFY, BY NAME AND BY THE SHARE OF
  THEIR EVENTS, AND EACH WORD IS CUT TO ITS ADULT SENSE (2026-11-08).** The
  app's store listings answer "Sexual content, nudity, suggestive material: No"
  (../mapsee/store/CONTENT-RATING.md), and the curate workflow merges what
  verifies with no human in the loop, so an adult calendar has to be refused
  before verify, which would pass it. `_ADULT_RX` is read over the host,
  nodeinfo name and description. Its first version (kink*, bdsm, fetish*,
  fetisch*, fétiche*, bootblack*, porn*, nsfw, erotic*, erotik*, swinger*,
  bondage, playparty) matched kinkcalendar.site, puppycalendar.eu and
  bootblack.events of 209 Gancio instances and none of FediDB's 135 Mobilizon
  hosts. But one hit refuses a whole calendar, and it also matched `porn\w*` in
  Pornic and Pornichet (two French towns, on two French-heavy backends),
  `kink\w*` in Kinky Boots (the musical), `f[eé]tiche\w*` in the idiom "le lieu
  fétiche des Rennais" (a favourite haunt) and `swinger\w*` in a Lindy Hop
  club's "Swingers". It is now `kink(?!y\s+boots)`, `porn(?!ic)`,
  `f[eé]tichis\w*` and `swinger(?:club|party|treff)`, and over all 220 Gancio
  hosts it still matches exactly those three, and none of 1,444 Mobilizon
  titles read the same day. Gained: French and Spanish fetishism (`fétichiste`,
  `fetichismo`). Lost: an English "swingers club" written with a space. Words
  left out, each measured: `sex` (band names in 5 of mkeshows.com's all-ages
  bills, Toronto's Bovine Sex Club, Warsaw's "Hex and Sex"), `xxx`
  (demo.gancio.org's description), `leather` and `latex` (crafts), `puppy` (a
  pet calendar's word; puppycalendar.eu is still caught by "fetish"). For
  Gancio the events' own titles and tags are a backstop, read as a share: at
  least 1/3 and at least 3 events (ADULT_EVENT_SHARE, ADULT_EVENT_MIN). The
  three adult calendars score 26/31, 20/34 and 4/5; the next highest instance
  is mlg.convoca.la at 1/7, and the configured offbeat.amsterdam is 3/500.
  Mobilizon candidates were read by host, name and description only; the
  probe's sampled titles are now read by the same share (the hold note below
  measures it). The three are also declined on the record in
  gancio_sources.json, with their numbers.
  UNMEASURED: adult words in languages other than English, German, French,
  Spanish and Italian. `python test_discover_fedi.py`.

- **A CONFIGURED FEED NAMED SHORT RUN A MONTH AHEAD, AND NOW SOMETHING READS
  IT: `catalog_mentions.py`, 34 REAL LEADS OF 41 ON ITS FIRST DAY
  (2026-11-08).** Short Run Comix Festival (Seattle, free, 2026-11-07) was on
  no discovery channel: its date is WordPress prose on its own site, and every
  backend in catalog_curate.py starts from a catalog of datasets, a directory
  of instances, a city or a venue, never from a festival's organiser. Yet SPL's
  Trumba feed carried "The Public Life of Comics" (2026-11-08): "in
  coordination with the 14th annual Short Run Comix Festival, taking place on
  Saturday, November 7th from 11 am to 6 pm at Seattle Design Center". Nothing
  read named events out of stored rows. `catalog_mentions.py` now does, over
  aggregate-events' feeds-* stores, daily in curate-catalog.yml, into
  mention_queue.json. On run 42375501479 (2026-11-07) it read 5 stores,
  1.03 GB, 611,881 rows (557,303 with prose) in 57 s at 4.1 GB peak. It found
  6,728 candidates: a capitalised run ending in festival, fest, fair, expo,
  con, convention, biennial, week, art walk or open studios. It refused 5,436
  with no frame, 835 with the keyword inside a longer name, 154 named by the
  row's own title, 53 observances, 36 own programmes (a library's included), 19
  holidays (a keyword with nothing before it; the bare "Festival of Lights" is
  79 of the candidates), 7 generic names, 6 past years and 3 performer credits.
  The 179 kept make 155 observations (one per row and name) and 53 distinct
  names. 11 are covered: all 11 checked by hand, each a title such as "STEMz
  Fest 2026" within 3 days. 1 is configured: Short Run,
  annual_sources.json#short-run. 41 are pending, and every one was read by
  hand: 34 real (83%). Real means the prose names a separate, organised,
  current or annual occasion, judged from the row's own text with no site
  visited. Short Run's entry has its name, 2026-11-07 resolved from the
  yearless "Saturday, November 7th" against the referring row's start, and
  Seattle Design Center. The first full rule set gave 61 pending, 32 real
  (52%). Each rule added after that is a class the hand check found: performer
  credits ("has performed at ... including the annual"), holidays, "during this
  X", a past year on either side of the name, and a generic title that the name
  ends with. The 7 false of the 41 are in mention_queue.json's `_not_included`
  with reasons, so the queue started at 34 pending (46 mentions with the 11
  covered and 1 configured): BIJC and NYC Jewelry Week, Congo Week, ELPL
  Animation Film Festival, Woodson Youth Theatre Festival, Jane Austen Week,
  Essence Festival and Virginia Cider Week. A decline is keyed by NAME, so it
  refuses every later mention of that name: Essence Festival's reason (named
  only in a film synopsis) says to take the line out once a source names the
  real festival (New Orleans, every July). What the rules cost, by eye: the
  inside-a-name rule refused 16 distinct framed names, and about 8 were real
  festivals whose scraped prose lost its full stop ("Hague Justice Week This
  activity ..."). A self misfire lost "Fall City Festival of Lights" under
  "Festival of LEGO Lights". The generic list refuses 108 names, 4 of them
  real, 2 since recovered. The observance list was cut to what matched: 50
  guessed week-words and 5 adjectives matched nothing. The 1,028 unframed names
  that pass every other rule are mostly performers' festival lists: 45 sampled,
  3 real, all behind non-English frames. French, Italian, German and Dutch
  frames are now read, adding 5 real pending. Left out after measuring: "at",
  "for", "including", "with" and "of the", whose candidates were mostly credits
  and the names of bodies. UNMEASURED: recall beyond that 45-name sample; any
  day's stores but 2026-11-07's; how many of the 34 sites publish a date
  mapsee_ingest_annual.py can parse; venue precision (1 venue read, and it was
  right). `python test_mentions.py`.

- **ONE RULE ADDS, KEEPS AND PRUNES A MENTION, OR A LEAD FLICKERS OUT OF THE
  QUEUE (2026-11-08).** The merge in catalog_mentions.py used to decide twice
  whether a date was stale. A NEW mention was refused only when its own
  observation's dates had all ended more than 30 days (PRUNE_DAYS) earlier; the
  prune looked instead at the dates folded into the entry from every referring
  row. A key named by one row with a date and another without one fell between
  the two rules: on the 2026-11-07 stores 1 of 53 keys, One Health Festival
  (rows starting 2026-11-20 and 2026-11-26 carry a date, rows starting
  2026-11-24 and 2026-11-25 do not). The real 2026-11-08 scan was replayed
  daily for 140 days from 2026-11-09. From 2026-12-29 the undated row created
  the mention and the stale-dated row's date pruned it IN THE SAME RUN, 90 days
  running: each run printed "1 new ... 1 pruned" and the lead was gone. With
  the stale-dated row sorting first, the mention was absent and present on
  alternate days from 2026-12-21, with first_seen reset each time and the
  committed bytes changing daily. Now `_current()` is the only rule: an
  observation that names only stale dates is dropped before anything sees it,
  only current dates are folded, and a key that a current observation named
  this run is never pruned. The same 140 days now add nothing, and the bytes
  change on 2 days, both real prunes. A consequence: a mention whose dates have
  all passed, but which an undated row still names, keeps its old dates for as
  long as that row is in the stores. UNMEASURED: how often both kinds of
  referring row outlive the 30-day horizon. `python test_mentions.py`.

- **A "COVERED" MENTION IS DECIDED AGAIN ON EVERY RUN, AND PRUNED LIKE A
  PENDING ONE (2026-11-08).** Until 2026-11-08 the state moved one way only. A
  pending mention became covered the first time any store titled the name
  within 3 days (COVER_DAYS) of a mentioned date, nothing moved it back, and
  the prune skipped every state except pending. So a festival covered this year
  stayed covered when next year's edition, not yet on the map, was named, and
  covered entries piled up, one per distinct name: 11 of the 46 mentions in the
  first committed queue. Now each run that names a key with a current
  observation sets covered if any of those observations is covered, and pending
  otherwise; configured and declined belong to a human and are left alone;
  covered and pending mentions are pruned by the same date rules (PRUNE_DAYS 30
  for a dated one, UNDATED_PRUNE_DAYS 60 for an undated one). On the 2026-11-07
  stores every key was either all-covered (11) or all-uncovered (42), so
  re-deciding changed no state. In the 140-day replay of the 2026-11-08 scan,
  one covered mention whose dates ended in mid-November was pruned on
  2026-12-16. UNMEASURED: how often a covered festival's next edition is named
  before its own row is listed. `python test_mentions.py`.

- **A MENTION'S SAMPLE IS CUT AFTER ITS ADDRESSES ARE MASKED, NEVER BEFORE
  (2026-11-08).** mention_queue.json is public, and each sample is a
  300-character (SAMPLE_CHARS) cut of somebody's description. Scrubbing the cut
  let half an address through: an address cut inside its domain no longer looks
  like one to `_EMAIL`, and "+44 20 7946 " no longer looks like a phone number
  to `_PHONE`. On the 2026-11-07 audit 11 of 6,728 candidate samples ended
  inside an address or a phone-like run, 10 of them genuine: an info@ address
  cut inside its domain (four), a festival's address cut right after its @
  (three), two more addresses cut inside their domains, and a library's number
  cut after its seventh digit. None was among the 155 kept, so
  the committed queue was clean ("@" appears in it only as "@ Traditional").
  `mask()` now replaces every address and phone number in the WHOLE description
  with a placeholder of the same length, and `excerpt()` cuts the masked text
  and drops any word the cut split; referrer titles, cut at 140 characters, go
  through the same two steps. Re-scanned, 0 of the 6,728 samples end in an
  address or phone fragment. The 7 samples that still contain "x@y" are a
  handle with no domain (an "instagram@" handle), a street corner
  ("CentreSt@CoreySt") and a festival's name ("Music@Menlo" x5), all refused as
  no-frame. The whole-word edges changed the text of 115 of the 155 kept
  samples, but a sample is written only when a mention is created, so the
  committed queue re-applied with the new code is byte-identical, and 0 of the
  155 referrer titles (the `ref_key` input) changed. test_mentions.py places an
  address and a phone number at every cut offset from 150 to 330 (362 cuts).

- **A MENTION QUEUE THAT DOES NOT PARSE IS REFUSED, NEVER REBUILT FROM NOTHING
  (2026-11-08).** mention_queue.json is edited by hand: declines, and reasons
  in `_not_included`. The reader used to turn a parse error into {} and merge
  into that. On 2026-11-08 the real scan was re-applied onto the committed
  queue with one doubled comma added: the run exited 0, printed "53 new", and
  wrote a queue with all 7 `_not_included` reasons gone and the 7 declined
  names back as pending (34 -> 41). curate-catalog.yml's commit step would have
  committed that file. `read_queue()` now makes the run exit 1, leaving the
  bytes as they are, when the file does not parse, is not an object, or has a
  `_not_included`, `mentions` or mention entry that is not an object; the check
  runs before the scan. The workflow already reads rc 1 as "queue unchanged":
  the scan step drops the saved scan, and the commit step's re-apply is
  `|| echo`. test_mentions.py also parses the committed file and checks its 3
  keys and 4 states, so a broken hand edit fails CI before a scheduled run
  meets it. The saved scan (mention_hits.json) is now written atomically
  (`_write_atomic`), because the step that writes it has a timeout and the
  commit step re-applies whatever file is there.

- **A DATE OR A VENUE NEAR A MENTIONED NAME IS BOUNDED BY WHERE IT STARTS, NOT
  CUT (2026-11-08).** `dates_near` used to search text[start:start+240], so the
  regex's lookahead could not see past the cut: "November 15" cut after its "1"
  was read as November 1st, and a range cut before its end lost the end. It now
  searches the whole text and keeps the first match that STARTS before the
  sentence end (or the 240-character limit). `venue_near` had the same defect
  with an endpos at 90 characters, which cut "Seattle Design Center" to
  "Seattle Desig" in a constructed case. It now requires "at <Name>" to start
  within 90 characters (VENUE_AFTER_DATE) of the date, and reads the name to
  the end of its sentence. On the 2026-11-07 stores this changed 1 of the 155
  kept observations: One Health Festival's 2026-11-20 became
  2026-11-20/2026-11-27. No venue changed, and all 8 dated observations already
  carried their festival's start date. A fixture lesson from the same day: the
  first test put the cut between "1" and "5" in the raw string, but
  `clean_text()` collapsed a double space in it, the cut moved past the "5",
  and a mutant that searched a slice passed. The fixture now asserts
  clean_text(text) == text before measuring the cut. `python test_mentions.py`.

- **A REPORTED MISS IS FIXED FOR ITS KIND, AND `test_seeds.py` CHECKS THE FIX
  IS IN THE REPO (2026-11-08).** seeds.json holds the owner's reported misses.
  Each seed names a class, and `_classes` names the generator that finds that
  class from now on. The first class is "prose-only annual festival on an
  organiser's own site": catalog_mentions.py feeds hand-checked
  annual_sources.json entries, which mapsee_ingest_annual.py reads every run.
  test_seeds.py (29 checks, no network) fails unless each resolution is backed
  by the repository. `annual` needs an annual_sources.json site with that key
  on the seed's host. `configured` needs the host in `_config_keys()` (8,903
  keys) or in a `_ROBOTS_EXTRA` file: fair_sources.json alone carries 48
  state-fair hosts that no CONFIG key has, so a CONFIG-only check would fail a
  fixed fair. `declined` needs a `_not_included` entry or a dated reason.
  `held` and `pending` need a dated reason, and a pending seed reported more
  than 30 days ago fails where today is pinned (AN AGEING PENDING SEED, below;
  on a push it only warns). A seed stores URLs only: Short Run's published
  contact is a personal mailbox, and the test fails on any address anywhere in
  a seed. First seed: https://shortrun.org/, reported 2026-11-07, resolved
  `annual` as annual_sources.json#short-run. All 7 mutations of the checker
  were caught. When annual_sources.json is missing, the real seeds are checked
  against a fixture instead. UNMEASURED: nothing yet uses a seed's class to
  choose the next discovery work.

- **CLOUDFLARE'S CHALLENGE SCRIPT AT THE END OF A NORMAL PAGE IS NOT A
  CHALLENGE; LOOK ONLY AT THE PAGE'S HEAD (2026-11-07).** Cloudflare injects
  `/cdn-cgi/challenge-platform/scripts/jsd/main.js` into pages it serves
  normally, and that string matches `robots_txt.CHALLENGE_RX`. Of the 45
  state-fair homepages read 2026-11-07, 4 (Florida, New Jersey, Texas, Wyoming)
  carry it within 800 characters of `</html>` while serving the full page, and
  none has it in the first 8,192 characters. A whole-page check would have
  refused all four as bot challenges; a real challenge page IS its head.
  `mapsee_ingest_fairs.Polite`, the one door the fairs and annual adapters both
  go through, therefore looks only at the first 6,000 characters
  (CHALLENGE_HEAD), as robots_txt already does for a robots.txt.
  test_ingest_fairs.py holds both cases: the script at the tail is a page, a
  "Just a moment..." title is a refusal.

- **A 403 OR A 429 ON /robots.txt ITSELF REFUSES THE HOST IN THE INGEST
  ADAPTERS' POLITE DOOR; ANY OTHER 4XX IS STILL "NO FILE" (2026-11-08).**
  `robots_txt.Robots` follows RFC 9309 2.3.1.3 and reads every 4xx on
  /robots.txt as "unavailable, allow all". Until 2026-11-08
  `mapsee_ingest_fairs.Polite`, the door both the fairs and the annual adapters
  go through, then asked the same host for its homepage: a fake session showed
  robots.txt 429 followed by GET /, and the same for 403. That contradicts the
  owner's rule that a 403 or a 429 is a refusal, and this repo's long reading
  of a 403 on robots.txt as "permission cannot be established"
  (platforms-probed.md: reparatur-initiativen.de, ramblers.org.uk,
  api.funraise.io, the WebTrac tenants). Polite now records `http403` and
  `http429` as a refusal of the host for the run, with no retry. Measured
  first, one GET of /robots.txt with the production UA on each of the 48 fair
  origins plus shortrun.org: 39 ok, 2 html, 5 http404 (Alaska, Minnesota, New
  Jersey, Tennessee, Wisconsin, still allow-all as the RFC says), 2 challenge
  (Arizona and Oregon, whose 403 carries a challenge body and was already
  refused), 1 unreachable (California), and no plain 403 or 429. No fair is
  lost. Polite's own out-of-time reasons begin "run deadline", and both walks
  stop on `why.startswith("run deadline")`: the earlier `"deadline" in why`
  also matched a refused URL such as /entry-deadlines/, which is quoted in its
  reason, and ended the walk (test_ingest_annual.py, then 122 cases; a mutant
  is caught). UNMEASURED: a 401 on /robots.txt is still read as allow-all, and how
  many hosts send one is not known. `python test_ingest_fairs.py`.

- **THE ROBOTS AUDIT READS A URL INSIDE A LIST TOO, NAMED AFTER ITS NEAREST
  ENTRY (2026-11-08).** `_walk_urls` in catalog_curate.py lists the requests of
  every `_ROBOTS_EXTRA` file for `catalog_curate.py robots`, and it skipped any
  URL held in a list, though annual_sources.json's `pages` and
  lcsd_sources.json's lists are fetched as well. It now yields each such URL
  under the name of its nearest entry ("?" when there is none). The audited
  `_ROBOTS_EXTRA` requests went from 178 to 180, and only lcsd_sources.json
  changed (7 -> 9). `python test_robots.py` has 2 checks for it.

- **DISCOVERED FEDI INSTANCES ARE ASKED ROBOTS.TXT BEFORE THE FIRST REQUEST
  (2026-11-08).** `discover mobilizon` and `discover gancio` probed and
  proposed a candidate whose operator refuses every crawler, the owner's
  2026-10-05 rule notwithstanding, and merge needs no human:
  gancio.antroposofiachile.net (`User-agent: *` / `Disallow: /`) was 9th of 12
  in that day's live `discover gancio --limit 12`, and verify passed it 20/20,
  because `_robots_gate` exempted both types. Each candidate's robots.txt is
  now read once per run, before anything else is asked of it, and only `/` is
  asked, so a path rule such as `Disallow: /api` still does not bind the
  documented API. `Disallow: /` for `*` or for MapseeAggregator is parked
  `refused` for DEAD_TTL; a challenged file is `fail`; a 401, 403 or 429 on it
  is `fail`, as a refusal on the API is. verify's `_robots_gate` refuses the
  same for a hand-written gancio or mobilizon entry; configured instances are
  not re-judged. A live `discover gancio` later that day (182 candidates)
  refused jamme.la, gancio.antroposofiachile.net and eventos.pelumpen.com, and
  could not read 9 more files; asked again one at a time minutes later, 7 of
  the 9 answered 200 (bilbi.info's certificate failed, infoates.cat timed out).
  So an UNREACHABLE file (a timeout, a reset, a 5xx) is skipped for the run and
  written nowhere, as an unreachable API is, and asked again next run: a `fail`
  row would have kept 7 reachable instances out for DEAD_TTL on one bad read.
  verify still parks it `fail`. `catalog_curate.py robots` (report only) now
  lists a configured instance whose operator refuses every crawler under
  DISALLOWED, as bound, where it said "Not bound by it"; the Sunday audit still
  exempts both types, so such an instance is reported there and nowhere else.
  Pinned by `test_discover_fedi.py` (2b, the Gancio robots.txt run, 6b, the
  robots report): removing the candidate gate failed 27 (gancio) and 22
  (mobilizon) of its then 223 cases; parking an unreachable file again fails 6
  of 227, and the report's old exemption 1.

- **A REDIRECT IS A REQUEST TO ANOTHER HOST, SO FEDI DISCOVERY ASKS IT LIKE ONE
  (2026-11-08).** Both probes let requests follow redirects. Gancio read the
  landing host's robots.txt only afterwards and Mobilizon never: a candidate
  serving its own robots.txt but sending /api elsewhere put a request on a host
  refusing every crawler, and once that host was parked the alias was skipped
  unparked, so a fake whose redirect is a real second request saw 1 GET to the
  refusing host on each of 3 runs (a 308 POST for Mobilizon). `_fedi_follow`
  now asks every hop with allow_redirects=False under its own operator's lock:
  a host not asked yet goes to `_fedi_stop` (declined or ledger-parked: not
  asked at all), an origin not asked yet to robots.txt (`_fedi_gate`, per
  origin, so www. is asked apart; a configured host is not re-judged), and a
  refusal parks both names. A 303, or a 301/302 to a POST, goes on as a GET, as
  requests does. Live that day: 5 Gancio redirects, same aliases as before, and
  2 Mobilizon ones (a 302 and a 301, both still 400 as GET). The old fixtures
  swapped Resp.url and never made the landing request. Pinned by
  `test_discover_fedi.py` 2c, 3 and 6c': 16 mutants, 1 to 26 of 223 cases each.

- **A MOBILIZON CANDIDATE ONLY FEDIDB LISTS WAITS FOR A HUMAN (2026-11-08).**
  On the first FediDB read, 2 of the 18 candidates that verified were all
  advertising (meetup.furryfederation.com 42 of 42, mobilizon.public.cat) and
  `mapsee_spam.is_spam` refused none; merge needs no human and Mobilizon runs
  daily. Such a host is now printed as `  FLAG mobilizon: held for a human,
  only FediDB lists it: <host> (<total> upcoming; e.g. "<title>", ...)`,
  counted as `held`, not written for merge and not parked, so it is asked again
  every run. With joinmobilizon unreachable every candidate is held (15 on a
  live run that day). Two rules read the probe's sample. ADULT_EVENT_SHARE over
  the titles refused nothing live: 1 adult-worded title in the 66 configured
  instances' 3,749 sampled events, 0 in the candidates' 1,504. A follower of
  ANY one host is a mirror when at least MOBILIZON_SERVED_MIN and half of the
  sample was published there (each event's `url`) AND fewer than
  MOBILIZON_SERVED_MIN events are its own: the share alone marked 20 of the 66
  configured in two live runs (mobilize.adminforge.de 43 own, termine.social
  21); with the floor 9, each with 0 or 1 own. mobilizon.com.br (0 of 52) is
  still one. Pinned by `test_discover_fedi.py` 2 and 2b (2 of 4 from one host
  with 1 own a mirror, with 2 own kept; 2 of 5 kept).

- **ONE OPERATOR, ONE REQUEST AT A TIME, IN FEDI DISCOVERY (2026-11-08).** The
  probe pools sent up to six requests at once with no per-host limit: over the
  real gancio_sources.json and five candidates, a fake session saw 3 in flight
  at once on convoca.la, 3 on askapunk.net and 2 on acontece.gal. Requests are
  now grouped by operator (`_operator_of`: the last two labels, three under a
  ccTLD's generic second level such as com.br or org.uk), each group run by one
  worker, biggest first, in every phase of both backends, and every request,
  each redirect hop included, holds that operator's lock. A lock alone is not a
  schedule: 14 side-by-side subdomains among 40 loners, at 0.1 s a request,
  took 6.40 s with the lock alone, 6.60 s taking operators in turns and 4.99 s
  grouped, where the 14-host chain alone is 4.2 s. Live with the grouping and
  every robots.txt read (production UA, 2026-11-08): `discover gancio` 86.4 s
  (182 candidates, 30 configured, 124 nodeinfo) and `discover mobilizon` 28.4 s
  (65 + 66 probes), inside the workflow's `--max-minutes 5`; a cut run proposes
  nothing. Pinned by `test_discover_fedi.py` 6c (peak 1 per operator at 6
  workers, every phase and a cross-operator redirect).

- **GANCIO.ORG/INSTANCES IS READ THROUGH POLITE (2026-11-08).** Its own robots
  check took a 403 or 429 on robots.txt as allow-all, fetched the page 0.0 s
  after a `Crawl-delay: 30`, and followed redirects without asking again
  (reproduced on a fake session). `_gancio_org_hosts` now goes through
  `mapsee_ingest_fairs.Polite` with the run's session: a 403, a 429 or a
  challenge refuses, the page waits max(1 s, Crawl-delay) after robots.txt and
  never past the run's deadline, and every redirect hop is asked of its own
  robots.txt. The review read gancio.org's robots.txt as a 404 (allow-all) on
  2026-11-08, so a run costs 1 s more. Pinned by `test_discover_fedi.py` 6d.

- **THE PHONE MASK READS ANY GROUPING AFTER A PHONE WORD, AND A 0-LED ZIP IS
  NOT A LEAD (2026-11-08).** `mask()` in catalog_mentions.py is the only filter
  on the samples and titles of mention_queue.json, which curate-catalog.yml
  commits daily unreviewed. Round one added French pairs and the Spanish
  3-2-2-2 (one separator throughout, so "07.11.26 14.00" stays a date) and bare
  9-11 digit runs whatever the first digit (2,155 descriptions held 2,582 of
  them, 764 right after "phone"). Round two measured what that still left right
  after a phone word in the 2026-11-07 stores (557,268 described rows): 950
  runs of 9+ digits in 938 rows and 178 of 8 digits, such as Swedish "0xxx-xxx
  xx xx", Finnish "0x xxx xxxxx", German "0xxx/xxxxxxx" and "xxx- xxx-xxxx".
  `_PHONE_KW` now masks the whole run after 26 phone words (tel, puh, gsm,
  ring, call, Enquiries, WhatsApp, German "unter", Cyrillic and Persian ones)
  once it holds 7 digits. That leaves 0 of the 950 and 0 of the 178, and it
  masks 4,789 more spans in 4,646 rows, none of them a date or a time, with no
  title changed. The UK "0xxxx" lead took a ZIP such as "CT 06xxx" for an area
  code and left the last 4 digits of the number after it in clear (6 tribe
  rows). It is now a branch that must end where the number ends. The review's
  fixed 3-3 tail would have unmasked 68 German 5-digit area-code numbers, 51 of
  them right after an e-mail address. Old and new code over the same 6,728
  candidates (--today 20261108) give the same verdicts, titles and dates, the
  same 179 kept, and a byte-identical queue; 12 samples change, all refused
  Hong Kong "Enquiries:" lines. The committed queue re-masked: 0 of 138 texts
  change. STILL UNMASKED: 1,417 separated 9-13 digit runs in 1,166 rows with no
  phone word right before them (a second number after "oder", an address that
  ends "Australia", "T :"). Over-masked: a 0-led postcode before a season
  ("0xxxx 20xx-20xx"), 0 of them in the stores. `python test_mentions.py` (19
  groupings after a phone word, 8 phone words with nothing to mask, 3 ZIPs, 4
  German area codes).

- **A FIXTURE QUOTES NO REAL ADDRESS OR NUMBER, AND test_mentions.py READS ITS
  OWN SOURCE FOR ONE (2026-11-08).** The review found catalog_mentions.py
  quoting a county officer's mailbox local part (the 2026-11-07 civic store
  holds exactly one address with it, at a .gov domain naming the county),
  test_mentions.py pairing it with the real festival and the county's
  switchboard, and a firstname.lastname address at a real church domain for a
  pastor the committed queue names (the name occurs 18 times in the civic
  store, and the fixture's address nowhere, so it was invented, but
  deliverable-looking). Fixtures now use example.org, invented names and
  fictitious numbers only: NANP 555-01xx, Ofcom's 020 7946 0xxx, 07700 900xxx
  and 01632 960xxx, ARCEP's 06 39 98 xx xx, ACMA's 0491 570 xxx and (07) 5550
  xxxx, PTS's 070-174 06 xx and 08-465 004 xx. A shape with no fictitious range
  of its own (a Belgian 2-3-2-2, a Finnish 2-3-5) is one of those numbers
  regrouped, and a comment writes a shape with x's. `quoted_contacts()` fails
  on any address in catalog_mentions.py or test_mentions.py that is not at
  example.org/.com/.net (or a cut of one), and on a bare local part with no
  domain at all, which the first guard read as a cut of example.org although
  the quotation it was written for was exactly that, and on any number outside
  those ranges, whether `_PHONE` finds it or `_PHONE_KW` finds it after a phone
  word. Restoring either quotation, in the fixture or in the docstring, fails
  it (4 of 4 mutations). A Swedish-shaped number with real-looking digits put
  back in a comment fails it too, and passes once the keyword scan is removed
  (mutation); so does a bare mailbox local part put back in a comment
  (mutation). `python test_mentions.py`.

- **AN AGEING PENDING SEED FAILS ONLY WHERE MAPSEE_TODAY IS SET; ON A PUSH IT
  IS A ::warning:: ANNOTATION (2026-11-08).** test_seeds.py read the wall
  clock, so a seed pending more than 30 days would have turned the push gate
  red on the next unrelated commit, although tests.yml runs on push only.
  Unpinned, `gate()` prints that one rule and exits 0. It is a `::warning::`
  annotation under GitHub Actions (`warn_line()`), which the run's summary page
  lists, and a WARN line elsewhere; every other rule fails either way. Measured
  in a mirror whose seeds.json holds a seed reported 2026-10-01: unset, one
  "pending for 38 days" line and exit 0, prefixed `::warning::` with
  GITHUB_ACTIONS=true; MAPSEE_TODAY=20261108, two FAIL lines and exit 1.
  tests.yml does not pin the date, so curate-catalog.yml's last step, "Reported
  misses are resolved within 30 days", runs `MAPSEE_TODAY=$(date -u +%Y%m%d)
  python test_seeds.py` on the daily 03:20 run and on dispatch. It warns and
  does not fail, because the rule asks a person to act and a red schedule would
  say the catalog broke: run as Actions runs it (`bash --noprofile --norc -eo
  pipefail`), on the same mirror it exits 0 with a `::warning::` and a step
  summary listing the seed's FAIL lines, and on the real seeds.json 0 with
  nothing written. `test_workflow_contracts.py` pins it: after the commit,
  today pinned, no `exit $rc`. Its json reads are with-blocks: `python -X dev`
  counted 26 unclosed-file ResourceWarnings from test_seeds.py before and 0
  after. `python test_seeds.py` (29 checks).
