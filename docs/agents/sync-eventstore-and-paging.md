# The sync, EventStore, upserts, paging, cursors, fingerprints and series

- **Small syncs only need copies of their own events (December 26, 2026).**
  In Actions run 51952726285 the recital, SCMS and waterfront syncs had
  2, 13 and 12 stored events. The later dedupe step saw 7,021 hidden copies
  of 6,691 kept events. Replaying those sizes offline with one matching
  music copy per selected event cut the three lookups from 24 GETs to 3,
  21,063 rows to 27 and 2,885,655 compact JSON response bytes to 3,702.
  All three sets of output rows matched. Keep the full scan for more than
  100 IDs and for snapshots shared across batches. Even one kept event
  can have enough copies to need a second page.

- **Count UTF-8 bytes on event writes (December 22, 2026).** On 978 distinct
  saved events in 22 mocked requests, compact UTF-8 took 1,230,377 bytes
  versus 1,319,044 previously, down 6.7%. All decoded batches matched.
  Median local serialization plus request preparation rose from 12.9 to
  17.5 ms for the whole sample. This measures traffic into the database,
  with no claim of lower metered egress. Keep the explicit bytes and
  backslash replacement for feeds containing unpaired surrogates.

- **An unchanged missing price is still missing (December 16, 2026).**
  Re-reading the Tokyo River Friends feed produced 7 empty detail objects
  on 7 previously unpriced events. Each would request an unnecessary detail
  refresh. After the guard, both passes produced identical public rows and
  0 detail clears. A publisher withdrawing an actual offer still clears it.
  For Things, full comparison of 14 live lots across two reads transferred
  13,717 response bytes plain versus 2,436 with the standing pruner's gzip
  helper. All fields matched. This measures payload bytes only.

- **Preserve the stored text keys when speeding up event fingerprints.**
  On December 14, 2026 extracting Unicode words after ampersand expansion
  took 16.681 ms per 2,518 fingerprints versus 24.983 ms for the two regex
  replacements (local medians, six passes of 15 batches). Every key matched
  4ac98c5, including 513 Nearby rows. The 105 program configs produced the
  same 2,005 records with geocoding disabled. Keep the stored hash examples
  in test_event_details.py independent of the current normalizer.

- **Size import requests once per ID and preserve every Meetup match.**
  On December 12, 2026, two local replays of 5,000 ownership candidates
  used 1.73–1.83 CPU seconds before and 0.06–0.08 after incremental URL
  accounting. Both made 50 stub requests and returned identical ownership.
  The separate read-back uses the same 100-ID, 6,000-byte limits. For
  19,831 and 19,983 SHA-1 IDs (the previous run's Meetup leg counts),
  simulated comparisons took 399 GETs instead of 438. Selection is unchanged.
  In a synthetic 47-keyword, 7,050-hit metro, 6,087 exact repeats reused
  normalization. Both paths produced the same 772 events, 28 tombstones
  and store counters. CPU plus modeled waits fell from 17.2–17.4 to 14.1
  seconds, excluding HTTP. The 300 ms pause starts after body receipt.
  Linux logs report process peak RSS per metro. Check `test_ingest_meetup.py`,
  `test_sync_lookup.py` and `test_skip_unchanged.py` before changing either path.

- **ONE TICKET SELLER CAN LIST THE SAME PERFORMANCE UNDER TWO TITLES
  (2026-11-28).** Over the live UTC windows from November 28 through
  December 11, an initial snapshot listed 252,207 public imported rows and
  7,129 candidate pairs. The standalone report replay listed 252,094 rows
  and 7,127 pairs (340 GETs across 261 listing pages, all 14 windows complete).
  Of 34 Ticketmaster pairs with different titles, identical stored start,
  end and coordinates, and equivalent venue names, four differed only by
  an extra number. All four were Billy Crystal performances at the Imperial
  Theatre. The report corroborated three. It requires the full title and
  local date in one Ticketmaster event URL, an opaque Ticketmaster event URL
  on the shorter row, and a SeatGeek occurrence link on that shorter row
  with the full title and exact local date and time. The fourth performance
  (December 1 at 7 p.m. local) had its SeatGeek link on the full-title row,
  so the short-title row still needs review. The short row's SeatGeek link
  was inherited through the existing deduper's earlier decision to hide a
  SeatGeek copy behind it. The seller page identifies the full title and
  occurrence independently. The connection between the two Ticketmaster
  event IDs is still an inference from the stored rows and links.

  The same scan counted 1,742 same-slot pairs protected by the booking or
  level guards. Eston Leisure Centre lists fast and slow lane swims at the
  same pin and time. Ticketmaster gave both the Kansas City DII volleyball
  tournament pass and its first quarterfinal the exact same stored slot.
  Paradis Latin had separate show-only and champagne tickets at one slot.
  Each pair stayed separate under the experiment. The observations cover
  one numbered production at one venue. The numerical-title case across
  distinct editions is exercised offline.

  Run `python mapsee_report_ticket_aliases.py --days 14 --report <path>` with
  the existing Python dependencies and Supabase environment variables. The
  opt-in command reads upcoming and ongoing public imported rows in UTC date
  windows, excluding pins and standing rows. It uses GET only and reports
  evidence for review. It flags windows with expired budgets or failed
  reads and returns a nonzero exit code when a scan is incomplete. Its
  results are outside the production planner. `test_report_ticket_aliases.py`
  passes 16 offline checks and runs in the public Tests workflow.

- **ONE EVENT, EVERY SELLER: THE KEPT ROW NAMES THE SELLERS OF THE COPIES HIDDEN
  BEHIND IT (2026-11-28).** A report over three UTC days of live rows (50,331
  listed, 148 GETs, 29 s, read-only) planned 1,667 hides, 475 of them a
  seatgeek.com row beside a ticketmaster.com one (all same-slot), 27 SeatGeek
  beside TicketWeb. Read by hand, 45 of those 475 sampled: 45 the same show, 0
  wrong. Hiding the copy used to drop its link. Now `seller_links_pass` (last
  in every collapser run, and after `--unhide`) writes one last paragraph on
  the kept row, `🎫 Also on — SeatGeek: <url>  ·  TicketWeb: <url>`: one entry
  per publisher that is not the kept row's own (`seller_key`: ticketmaster.com
  and ticketmaster.co.uk are one), listed sellers first, at most 3, the same
  bytes for the same copies. 673 kept rows in those three days would carry
  one. A copy whose link is another event's page (`copy_counts`) is never
  named; a claimed kept row is never written; a kept row with no link of its
  own gets no line, so the line always sits after "Tickets / info:", where
  ../mapsee 0227 and every tail cut stop reading. The PATCH is filtered on the
  `updated_at` the row was read with. `to_row` never writes the line: the
  sync's `carry_also_on` puts the STORED line on the row it compares and
  writes (inside `unchanged_ids`' own read, no extra request), so a refresh
  neither rewrites a kept row for the line nor loses it. A write that skips
  that read loses the line until the collapser's next run. ../mapsee draws one
  chip per seller (`parseImportedDesc`, `extActionsHtml`); land that first, or
  an old shell shows the line as text. `test_dedupe_events.py` (263 checks),
  `test_skip_unchanged.py`. The repo's own SeatGeek docstring says its terms
  forbid showing other sellers' listings; the terms could not be fetched that
  day (403), so whether a SeatGeek chip may sit beside another seller's is the
  owner's call, not a measured fact.

- **BESIDE THE BOX OFFICE'S ROW, A RESALE MARKETPLACE'S ROW IS THE COPY
  (2026-11-28).** `survivor_key` chose the newest import among equals, which
  says which of ONE publisher's titles is current and nothing about two
  publishers. Of the 475 planned Ticketmaster/SeatGeek hides above it kept
  SeatGeek's row in 308: a city suffix in the title ('Hadestown - New York'
  beside 'Hadestown') and no blurb, genre or 📺 line. `RESALE = {"seatgeek"}`
  now ranks after the whole-over-part term and before age. Claimed, engaged,
  clock and own-link terms still outrank it: a SeatGeek row with an RSVP is
  kept and names Ticketmaster. Two pinned cases moved with it (Digable
  Planets, Buena Vista Social Club): the other row is kept, the same doors.

- **TWO ROWS OF ONE TICKET ADD-ON ARE ONE ROW TWICE, AND THE STORED ADD-ONS HAVE
  THEIR OWN RETIREMENT (2026-11-28).** Seattle's next 24 hours listed 'WAMU
  Theater Amplified Access: Steve Lacy (Not an Event Ticket)' twice beside the
  concert: one Ticketmaster page, two fingerprints, made 23.9 h apart, and
  `NOT_AN_EVENT` refused every pair with an add-on in it. Two add-ons with the
  SAME title now go on to the ordinary rules (that pair: same-page); an add-on
  still never matches its show, and two different add-ons stay two. The rows
  themselves are products the import has refused since 10-23: over the next 10
  UTC days (189,403 rows listed) 39 were still live on a Ticketmaster link, 28
  by the import's rule and 11 by shapes it missed, 7 of those made after it
  shipped ('<show> | Parking ticket' x4 on ticketmaster.cz, 'JUNHEE VVIP
  Add-on'). `_TM_NOT_A_TICKET_RX` now takes parking + ticket/permit anywhere
  and 'add-on' / 'add on'; not a title that only ends in 'parking' (the band
  '4 HR PARKING'). The same titles on meetup.com (12) are real meet-ups, so
  `mapsee_retire_ticket_addons.py` (report by default; `--apply`; `--unhide
  --stamp`) hides a stored row only when its own link is Ticketmaster's or
  Live Nation's, with `hidden_at` alone, never a claimed or engaged row. It
  runs from retire-ticket-addons.yml (dispatch only), not as a step of
  prune-cancelled.yml, where it sat for an hour: there it waited behind the
  prune sweep's whole budget inside one 45-minute job. Its listing is the
  collapser's, unfiltered: 95 days in 293 s (121 rows found, anon key), while
  one `or=(title.ilike...)` statement over a day's ~20,000 rows hit the
  statement timeout on day +3. A day that cannot be listed costs only its own
  rows. `test_retire_ticket_addons.py`: 9 checks.

- **Localist edits keep the event's identity (2026-11-19).** Seattle
  University's API returned ID `53541560544801` for the reported Fireside
  Chat. Localist now uses the calendar hostname plus the publisher's event ID
  for its key. The title, venue, URL and date can change independently. It still
  imports the first occurrence in the window for each publisher event.
  The sync adopts the old title/date/venue key only when the stored row has
  the same event page, exactly one matching successor and no `duplicate_of`.
  It keeps the row UUID and holds a conflicting or failed move rather than
  inserting a copy. A Seattle University 30-day preview found 25 matches
  among 26 listings, with 0 held. The live pilot moved all 25 in 1.19 s,
  including read-back, with every UUID and visibility state preserved.
  Stable IDs also carry source cancellations.
  Cancellations under an old shared key require the exact URL. This does not
  identify pre-existing copies that already have a different legacy key. The
  58 configured Localist hosts had no exact hostname overlap in the other
  `*_sources.json` catalogs. Independent publishers can still cross-post.

- **A matching rule cannot hide a copy while automatic dedupe is off.** On
  2026-11-19, Seattle University's Fireside Chat appeared twice: the shorter
  August title and the longer October title had different fingerprints but
  the same event page, 00:00-01:30Z slot and venue. Their coordinates were
  141.96 m apart, within the existing 150 m radius; `match()` already returned
  `same-page`. `DEDUPE_APPLY` was unset. A bounded repair through the existing
  planner/writer hid exactly 1 older, unclaimed copy, with 0 RSVPs, keeping
  `b9875fc4-a546-4702-9a18-29d43469fc3e` visible. No scheduler or global switch
  changed. `ops/2026-11-19_pratt_event_duplicate.json` records the before/after
  IDs, stamp and reversal. The exact pair plus RSVP and separate-occurrence
  guards now pass in `test_dedupe_events.py`: 241 checks, 0 failures.

- **An EventStore save publishes a complete snapshot in one replacement.**
  On Python 3.12, saving 4,000 synthetic normalized events with Unicode
  titles took 4,047,023 bytes on disk and 47,840,239 bytes of peak traced
  allocations inside `save()`. Streaming compact JSON to a sibling
  temporary directory took 2,614,982 bytes and 99,946 bytes respectively.
  `test_cancellations.py` interrupts the final replacement, reads the
  previous snapshot, then retries and reloads both events.

- **EventStore encodes one row at a time before the atomic replacement.**
  A Python 3.12 replay alternated the old and new writers on 131,065
  synthetic rows. Both wrote the same 159,415,618 bytes, including the
  Unicode event descriptions, tombstones, complete reads and seen
  fingerprints. Across five timed saves after warm-up, median CPU time went
  from 5.55 to 2.53 seconds and elapsed time from 5.78 to 2.76 seconds.
  The cancellation test also interrupts encoding after valid rows have
  reached the temporary file and checks the previous snapshot byte for byte.

- **Persistent Eventbrite imports respect the seven-day cleanup window.** On
  2026-11-12 the residential sync wrote 10,632 rows. After scheduled cleanup,
  a second live sync of the same store found 10,373 candidates. Of these,
  10,331 were missing dated events already eligible for cleanup, 41 were
  moderated, and one stored time correction was written. The opt-in
  `--new-retention-days 7` uses the normalized start and end after the
  ownership read. Stored corrections, ongoing events, recurring rows, pins
  and source cancellations retain their usual paths. CI reads the token's
  organizations and the residential job handles metro discovery.
  On December 10, 2026, the API gave Seattle's Deli Fest a **one-hour** slot.
  The adapter dropped its finish, so the public listing showed **three hours**.
  Eventbrite's published UTC and local ends now reach the store and sync.

- **ONE SYNC RUN READS ONE ADAPTER SNAPSHOT.** Measured 2026-10-17 with
  production `main()` and a metadata-bearing fixture: the live path opened
  the same store **3** times (legacy identities, cancellations, event rows);
  dry-run opened it **2** times. Both now open it **1** time and share parsed
  JSON with `legacy_pairs`, `cancellation_inputs` and `build_rows`. The
  live fixture still passes the old identity to rekeying and the tombstone to
  cancellation; dry-run still prints its event title and tombstone count.
  Standalone helpers retain their file-reading behavior. The source snapshot
  is released after row construction, before the remaining database writes.
  `test_sync_lookup.py` has **29** passing tests, with unchanged-row and
  cancellation checks also passing. Counts establish local file I/O savings,
  not a measured reduction in network traffic or the database bill.

> Part of mapsee-aggregator's agent notes — see `AGENTS.md` for the map. Read this file when the bug is about: an upsert that cannot delete, OFFSET vs keyset, PostgREST 5xx, `series_id`, `make_fingerprint`, `--ignore-cursor`, a toggle overtaken by a new kind of row.
> Every note below was measured before it was written; keep the numbers when you edit.

- **SCOPING A SOURCE ID PREVENTS NEW COLLISIONS, BUT DOES NOT REPAIR OLD ROWS.**
  On 2026-10-02 the map showed 3 Improv Happy Hour rows for one Seattle show.
  Unexpected Productions, Blessington Parish (an Irish Mass) and Lockleaze
  (a Bristol Baby Hub) all published Tribe ID 10011650. Their live normalized
  fingerprints exactly matched the 3 stored external IDs; only `425e0db3...`
  was the Seattle event. Before 294b34f the global `(tribe, numeric_id)` lookup
  rekeyed a populated record to another publisher's fingerprint while keeping
  its Seattle fields, then replaced its source URL. Supabase upserts on the
  new fingerprint cannot remove the old row. Publisher-scoped lookup now
  prevents that merge, but existing corrupt rows require a separate repair.
  `ops/2026-10-02_improv_happy_hour_duplicates.sql` records the guarded,
  reversible hide of 2 unclaimed copies with 0 attendees; the verified current
  Seattle fingerprint stays visible with the publisher's Eventbrite link.
  The latest automated dedupe step also timed out after 12 minutes (run
  37008068654, job 110957722472); a successful overall job is not evidence
  that its continue-on-error cleanup finished. The persisted Tribe regression
  now checks 3 publishers through `build_rows`, including each external ticket
  URL. Do not identify the publisher from a third-party checkout hostname.

- **A feed's ownership guard must read that feed's IDs, not the global catalog.**
  `fetch_import_state` combines existence and claimed-state reads in batches
  of at most 100 IDs / 6 KB URL, before any writes. In `test_sync_lookup.py`,
  three incoming IDs require one request and return two rows at both 1,000 and
  1,000,000 synthetic catalog rows. A server cap of two still finds a claimed
  row on page four. Fifteen checks cover bounded URLs, both sync modes,
  duplicate IDs, missing ownership, incomplete/changed Content-Range and
  no writes after failure. A successful HTTP response alone is insufficient:
  verify exact count and every page before treating a missing ID as new.
  Lookup failure stops the import; unchanged-content comparison may still
  fail toward writing only AFTER ownership is verified. This is a request
  cost model, not a live query benchmark or an atomic claim/write lock.

- **`--only-new` PAID TO PREPARE EVERY ROW IT THEN DROPPED.** `main()` ran
  `build_rows` — Spotify lookups, the Census batch, `to_row` — on the whole
  store, and only then read the import state and dropped existing ids. On
  2026-09-12 the 13 syncs checked 280,223 ids to upsert 15,549 rows; Meetup's
  final sync alone geocoded 22,276 of 53,871 rows (12,832 unique addresses
  matched) to write 2,480. Under `--only-new` the same single
  `fetch_import_state` read now runs first, on the store's fingerprints
  (`to_row`'s `external_id`), via `build_rows(keep=...)`, so only new records
  are enriched, geocoded and built. The read now covers placeable RECORDS, not
  built rows, so it also checks the coordless ones the geocoder would have
  dropped: 286,641 ids instead of 280,223 on that day's stores (+2.3%; Races
  alone 14,131 against 8,209). Refresh days are unchanged (build, then read),
  and a failed read still stops the sync before any write — and now before any
  geocoding. Geocode, import-state and upsert phases print their seconds.
  `test_sync_lookup.py` pins both orders and the failed read, and is now in
  `tests.yml`, which never ran it.

- **An upsert cannot delete, so a fix to what we WRITE never reaches what is
  already written.** When a link dies the ingest skips the place, no row is
  produced, and the row from when it worked survives with its dead button —
  `--only-new` means the sync would skip it even if one were produced. Two
  levers: `--ignore-cursor` + `full_refresh` re-examines and rewrites existing
  rows, and `mapsee_prune_links.py` cuts a line whose destination is provably
  gone. Neither is automatic; both are dry by default.

- **OFFSET paging against our own database gets dearer every page, and it fails
  the day the catalog outgrows it.** `mapsee_indexnow` walked new events with
  `limit=1000&offset=N`, which asks Postgres to produce and DISCARD N rows before
  returning the next thousand — so a full walk costs quadratically in pages. It
  worked for months and died on 2026-08-22 at exactly `offset=6000`, once a
  26-hour window held more than 6,000 new events (the sweeps of the previous days
  are what put it over). The fix is a KEYSET: ask `created_at > the last one I
  saw`, which costs the same on page seven as on page one. The cursor must be
  `(created_at, id)` and not `created_at` alone — a merge lands hundreds of rows
  on one timestamp, and a keyset on a non-unique column either serves that
  timestamp for ever or skips its tail. `test_indexnow.py`. The other `offset=`
  callers in this repo are third-party APIs (Socrata, ODS, Recreation.gov) and
  bounded, so they are not the same bug.

- **A KEYSET FIXED THE COST PER PAGE AND LEFT THE NUMBER OF PAGES UNBOUNDED,
  which is the half that broke next.** `mapsee_indexnow` walks every indexable
  event created in the last 26 hours; measured 2026-08-26 that window held
  ~261,600 rows, so the walk was ~262 requests against the ANON role's ~3s
  ceiling and one slow page ended it. Three rules fell out. **The walk is
  CAPPED and runs NEWEST-FIRST** — IndexNow is a freshness hint with a 10,000
  URL protocol ceiling and everything in the window is in the sitemap anyway,
  so announcing the newest ten thousand is the honest submission; ascending, a
  capped walk would have kept the STALEST rows and dropped everything that had
  just landed. **A timeout re-asks the SAME page before shrinking one** —
  halving is the right answer for OFFSET paging, where the cost IS the
  discarded prefix, and with a keyset (measured flat at 0.4s from page 1 to
  page 60) going 1000 to 125 only buys eight times the requests and eight times
  the exposure; `PAGE_MIN`'s own comment already said this and had no other
  lever. **And out of levers, it announces what it has** rather than raising.

- **"A SUBSET OF THE SITEMAP" IS AN INVARIANT TWO FILES HAVE TO KEEP, AND ONE
  OF THEM MOVED.** `fetch_new_event_ids`' own docstring says its predicates are
  "lifted verbatim from sitemapEvents()" and that IndexNow must announce a
  subset, "never a superset". Then ../mapsee 0194 added `pin_only: is.false` to
  both sitemap queries and nothing added it here, so this job spent months
  announcing `/e/` pages for drinking fountains and playgrounds that the
  sitemap deliberately withholds. Nothing could report it: both ends answer
  200 and every URL is real. It got materially worse the day "a thing that
  never shuts is not a listing" moved several hundred rows per metro into
  furniture. A comment saying two things must agree is not a mechanism;
  `test_indexnow.py` now asserts the predicate set.

- **`raise_for_status()` throws the diagnosis away.** That failure reported
  `500 Server Error: Internal Server Error for url: ...` and nothing else,
  because requests never looks at the body — so the one thing that says WHICH
  5xx it is, and therefore whether to take a smaller bite or wait for the edge,
  was discarded at the moment it mattered. Exactly what `mapsee_health_check`
  learned when it reported a 57014 as "one or more sources have gone quiet".
  Quote the server back: `_explain()` here, and the same rule everywhere.

- **Two different 5xx come back from PostgREST and they want opposite things.**
  A statement timeout (`57014`) means we asked for too much, and the answer is a
  SMALLER bite — `mapsee_cleanup.py` halves its batch, and retrying the identical
  request just burns the run's time budget doing what already failed. An upstream
  503 — `upstream connect error or disconnect/reset before headers`, Envoy unable
  to reach Postgres — means the request never happened, and the same one works
  once the edge recovers. Both are `>= 500`, so anything talking to Supabase has
  to tell them apart; getting it backwards is silent in either direction. On
  2026-08-14 a roughly hour-long Supabase outage took out three scheduled jobs,
  and only `mapsee_health_check._rpc` (which has always retried 5xx, and reports
  "could not run" as distinct from "a source has gone quiet") failed in a way
  that said what had happened. `mapsee_menu_links.sb` died on a nine-frame urllib
  traceback ending in `HTTP Error 503`, which reads like a bug in that file;
  `mapsee_cleanup` gave up on the first one. Both retry now, `test_cleanup.py`
  and `test_menu_links.py` pin the distinction, and a sustained outage still
  FAILS — it just fails in one greppable sentence that says the work is safe to
  retry. Do not convert these to `exit 0`: a provider being down for an hour and
  a job that has silently stopped must not look the same.

- **`upsert` WAS THE ONE PLACE THAT STILL TREATED EVERY FAILED BATCH ALIKE,
  and it multiplied an outage by fifty.** A batch whose retries ended on any
  status fell through to row-by-row isolation, so a final 503 cost 3 + 50x3 =
  153 POSTs per 50-row batch against a database already failing (2026-08-29
  13:36:49, OpenActive, `503 PGRST002 Could not query the database for the
  schema cache`). The final answer now decides: a 4xx (not 408/429) isolates;
  a 500 (57014, or a trigger's non-P0001 raise) halves 50 -> 25 -> 12 and
  isolates only what still fails at 12; a 502/503/504/408/429 is the request
  never happening, so the batch is LOST in 3 POSTs, counts toward
  `GIVE_UP_AFTER`, and the next batch waits ~8s (retries back off ~2s/~4s,
  jittered). A 503 mid-isolation stops the isolation. And "the next run will
  re-send them" was half true: a lost UPDATE on a refresh day is not re-sent
  until the next one, because the `--only-new` runs between skip existing ids.
  `test_sync_transport_loss.py` pins all three paths.

- **A read-back that only warns at 99% says nothing on the day it matters.**
  The 2026-09-09 Wednesday refresh compared 221,000 stored rows and rewrote
  76,946 of them, 95% from two adapters: OpenActive 46,798 of 63,228 and
  Meetup 16,258 + 10,075. `unchanged_ids` names a column only when it differs
  on 99% of a sync's rows, which none did, so the log never said which columns
  made those rows differ. It now prints `Skip-unchanged: N of M stored rows
  differ; most-blamed columns: a n, b n, c n` on every read-back, so the next
  refresh day names the cause. Diagnostics only — the comparison is unchanged.
  `test_skip_unchanged.py` pins the line.

- **One source id can mean many events, and EventStore deletes on the
  collision.** 39 of BikeReg's 1,246 ids come back once per occurrence date.
  `upsert` keys on `(source, source_id)` and POPS the stored record when the
  fingerprint moves, so a bare id makes each occurrence delete the one before
  it: 1,269 ingested, 1,148 surviving, every casualty an earlier date of a
  series. Put the occurrence date in `source_id`. This is the Localist duplicate
  bug running backwards, and the `rekeyed` counter is what makes it visible.

- **`--ignore-cursor` MAKES A RUN UN-REPEATABLE, so fusing it with "rewrite
  existing rows" made a backfill impossible to finish.** The ingest reads
  `cursor = {} if a.ignore_cursor else load_cursor(...)` and then refuses to
  SAVE one — every such run starts at candidate 0 and leaves the cursor where it
  was. `osm-amenities.yml` had ONE input, `full_refresh`, passing both
  `--ignore-cursor` AND dropping `--only-new`, so dispatching it ten times
  re-swept the same first window ten times. Measured after the run that was
  meant to backfill 0205's `icon`: **278 of 1,000 sampled Seattle furniture rows
  still NULL, London 689, Paris 618** — and no number of repeats would have
  moved them. A backfill wants ADVANCE + REWRITE, which is precisely the
  combination the fused input could not express. They are two inputs now
  (rewriting is now what every run does; `restart_cursor` restarts), and the
  general shape is worth the name: when one flag sets two independent knobs, the
  combination it cannot reach is the one somebody will eventually need.

- **`make_fingerprint` is date-keyed on purpose, and a matinee is not the
  evening show.** It truncates its date argument to `YYYY-MM-DD` because it is
  the CROSS-SOURCE key and two feeds describing one gig disagree about the
  minute — right for all 34 adapters that came before, because their sources do
  not run the same event twice in a day. Seattle Rep does: Freak the Mighty
  plays 2:00 p.m. and 7:30 p.m. on the same Saturday, filed as separate
  listings because they are separate performances people hold separate tickets
  to. `name|date|place` is byte-identical for the pair and `EventStore` dedupes
  on the fingerprint PRIMARY, so one simply vanished — 59 events in, 57
  fingerprints out, both casualties a matinee. `mapsee_dedupe_events.py` already
  draws this line the same way and says why; if you add a source with same-day
  repeats, widen the key by the clock as `occurrence_fingerprint` does, and
  leave all-day rows hashing to exactly what the shared helper returns.

- **`series_id` is assigned after the fact, not at ingest.** A repeating listing
  publishes each occurrence separately and the store is rebuilt every run, so the
  occurrences never meet in memory — the table is the only place a series is
  visible whole. `mapsee_link_series.py` runs after the sync and stamps them.
  Its failure mode is silent and bad: chain two unrelated events and one of them
  disappears from the map behind the other (`collapseSeries` in
  `../mapsee/site/js/app.js` folds a series to its next occurrence), with nothing
  in any log to say so. That is why it has a test, refuses implausibly large
  groups, and never touches a claimed row.

- **A TOGGLE'S MEANING CAN BE OVERTAKEN BY A NEW KIND OF ROW.** ../mapsee's
  "Hide open shops" sent `p_hide_standing`, which drops every row with
  `recurring_hours` — the same set as "shops" for exactly as long as imported
  restaurants and second-hand shops were the only standing rows there were.
  Folding leisure timetables into standing rows would have made one toggle
  labelled for shops hide every pool and gym in the country. The category
  decides now (`food`, `market`), client-side, because teaching `events_near`
  about shop-ish categories is a migration and 0204-0208 is a recent enough
  lesson in what an unverifiable change to that function costs.

- **A PAGE HIDDEN WHOLE MOVES THE NEXT ONE BY A FULL PAGE, AND `max(1, PAGE -
  decided)` SKIPPED ITS FIRST ROW.** A retire tool filters on `hidden_at`, so
  under `--apply` every row it hides leaves the result set, and the offset for
  the next page must shrink by exactly that many. `mapsee_retire_online_events`
  advanced by `max(1, PAGE - len(page_ids))`. When a whole page matched, that
  stepped one row too far. It also counted rows DECIDED rather than WRITTEN, so a
  failed PATCH left rows in the set that the cursor then treated as gone.
  Simulated with a page of 3 over an in-memory table (2026-09-25), rows 4 and 8
  of 9 were never examined. It now advances by `PAGE - rows actually written`,
  which always makes progress, because either rows leave the set or the offset
  moves. `mapsee_retire_parkrun` went further, to a keyset on
  `(starts_at, id)`. Its first dry run walked 284,624 rows, and two 4-day
  windows answered 500 at offsets of about 54,000. A keyset costs the same on
  every page and needs no correction at all. `test_ingest_parkrun.py` runs that
  walk, including four rows on one timestamp across a page boundary: a keyset
  on `starts_at` alone loses them, and that mutant fails the test. **The keyset
  still stuck at the same two places**, because `events` has no index on
  `(starts_at, id)`. One page inside a run of rows that share a `starts_at` must
  fetch and sort the whole run, and a cluster of standing rows is tens of
  thousands of them. The second dry run failed after `2026-09-24T22:00Z` and
  `2026-09-30T06:00Z`, with the same 14,891 hits. The walk now steps strictly
  past an instant it cannot page through, finding the next instant with an
  `order=starts_at` probe, which needs no sort. It then judges every skipped
  instant against the weekly schedule of the parkrun rows it did find (seven
  days, plus or minus an hour for clock changes). Only an instant that could
  hold one makes the run INCOMPLETE. That check was not academic. The third dry
  run walked 436,667 rows and stepped past four instants. One of them,
  `2026-09-26T00:00Z`, did hold a parkrun row ("Plantation Forest parkrun"),
  and equality on that instant plus `category=eq.running` found it in 67 ms,
  where no page of the instant could be read. So every stepped-past instant is
  now swept through category filters; the weekly check only judges one that
  cannot be swept.

- **AN UNHIDE WALK IS NOT THE HIDE WALK RUN BACKWARDS, AND ITS DRY RUN
  OVERCOUNTS.** `mapsee_retire_parkrun.py --unhide` walks the same window over
  `hidden_at=not.is.null`. The hide took 12.5 minutes; the unhide took **34**
  (dry, run 6) and **33.5** (apply, run 7). Hidden rows are sparse (35,767
  among the ~450k the hide walked), so a page scans far to fill 500, and **60**
  instants on the first day timed out and were stepped past at ~29 s each
  (three ~8 s attempts), which is most of the run. `retire-parkrun.yml`'s limit
  went from 40 to 90 minutes before the apply for that reason. The dry run
  counted **17,923** rows to restore; the apply restored **17,870**, the exact
  number hidden. The 53 were counted twice: a page reads part of an instant,
  the next page times out, and the sweep of the stepped-past instant reads all
  of it again. In an apply the first write takes a row out of the hidden set,
  so the sweep cannot see it twice. When instants were stepped past, trust an
  apply's written count over a dry run's hits.

- **READING A SOURCE BETTER CHANGES EVERY ROW'S IDENTITY, so the sync moves
  the rows instead of inserting new ones.** `external_id` is a fingerprint of
  the title and the venue text, and the upsert keys on it and cannot delete:
  the day the ics adapter stopped reading OpenAgenda as ISO-8859-1, every one
  of its rows would have been written a second time, clean, beside the garbled
  one. An adapter that knows an event's old identity now says so
  (`legacy_fingerprints`), and `rekey_legacy` runs before anything reads
  existence. A row still under an old key is PATCHed to the new one, keeping
  its id, its /e/ link and any claim. If the new key already has a row, the
  old one is hidden, and left alone if claimed. A record whose old row cannot
  be looked up or moved is held back for that run, never inserted, and a moved
  row is written even under `--only-new`, since it still carries the garbled
  text. Measured end to end on 13 real feeds, with the old reader's keys as
  the table: 2,738 rows under an old key, 2,737 moved, 1 hidden (the same
  event twice, once with a no-break space before "!"), 0 held, and the table's
  row count unchanged. The only old row left is the cancellation the fixed
  reader refuses. The adapter stops emitting old keys after `LEGACY_KEYS_UNTIL`
  (2026-11-30), when every such row has moved or is past.

- **ONE FAILED CHUNK OF THE STATE READ USED TO COST THE NIGHT; IT IS RETRIED NOW (2026-10-09).** `fetch_import_state` failed closed on the first non-200 among its chunks of 100 ids, and OpenActive alone has about 690 of them.
  - In run 120, 6 jobs' syncs stopped with "Could not verify imported event ownership": Races at 13:24, Ticketmaster at 13:27, OpenActive at 13:54, then Meetup, local and civic. `rec` (14:09) and `ics` (17:03) synced fine after the blip.
  - Each chunk now gets `STATE_READ_TRIES` = 3 attempts, backing off 2 s then 4 s. A retry re-reads the chunk from offset 0 and keeps nothing from a failed try.
  - A persistent failure still fails closed before any write. Its message now names the reason (our own check's words, or an exception's class, never its text, which can carry the URL).

- **CLEANUP MUST NOT COUNT THE CATALOG BEFORE EVERY BOUNDED DELETE RUN.** On
  2026-10-09, run 37951179234 hit 57014 while counting, then deleted only
  **46** rows before even a **10**-ID fetch timed out. October 10 live EXPLAIN
  already used the valid `events_aggregator_cleanup_idx`; adding `ORDER BY
  starts_at,id` only added Incremental Sort (limit cost 1,436.65 to 1,456.77),
  so no sort or duplicate index was shipped. Apply now goes directly to
  bounded candidate fetches; dry-run alone requests `count=planned`, since
  `count=estimated` can still perform an exact count. The source/start/end
  safety predicates remain on every delete. The behavioral fixture makes **3**
  requests to fetch/delete two rows and observe exhaustion, with **0**
  preliminary count requests; a failed dry-run count remains a visible error.
  All **73** CI test scripts passed. This removes wasted work; it does not
  prove the Micro database's separate memory/I/O pressure has been resolved.
  (2026-10-27: `order=starts_at.asc` alone now ships, because the frozen pin
  band needs the index walk to stop at the limit and a local model seq-scanned
  ~193k buffers without an ORDER; the id tiebreak this note measured is still
  refused.)

- **RUNSIGNUP'S 1,000 CAP CUTS BY NAME, SO AN OVER-CAP STATE LOSES THE END OF
  THE ALPHABET (2026-10-11).** Florida's 120 days answered exactly 1,000 and
  page 4 ended at "Volusia Flagler HS XC". Two date halves held 701 and 431,
  1,042 unique races: the lost 42 ran W to Z and 31 were keepable ("Zonta ABC
  Run/Walk"). A capped state is now halved by date until each half fits (10
  requests instead of 5), a race that straddles the cut is kept once by
  race_id, and only a single day still over the cap prints the NOTE. Texas was
  at 910. `python test_ingest_runsignup.py`.

- **THE JANITOR NEVER DELETES A STANDING ROW, HIDDEN OR NOT (2026-10-12;
  narrowed 2026-10-27).** mapsee_cleanup deleted every imported row whose
  window ended 7 days ago, standing rows too, and a delete cascades to the
  row's chat and RSVPs. A centre, library or pool is one standing row the
  database's roller moves to today, and the roller was doing 5,000 rolls an
  hour against ~20,800 due (../mapsee 0234): its queue head sat at
  2026-10-08T21:59Z, four days old. From 10-12 the filter carried
  `and=(or(recurring_hours.is.null,hidden_at.not.is.null))`, which still
  deleted a HIDDEN standing row. That was a conduct hole: the roller skips
  hidden rows, so the window freezes and the row ages past the cutoff, and
  `fetch_import_state` keys on whether the row exists, so the next sync
  re-inserts a deleted take-down VISIBLE (hidden_at alone, as AGENTS.md
  promises, came back ~8 days later) and `mapsee_retire_thin_artwork.py
  --unhide` had nothing to put back. How many it deleted 10-12..10-26 was not
  measured. The filter is now a plain `&recurring_hours=is.null` on the
  candidate read and the delete, and asserts refuse any `hidden_at` clause.
  `python test_cleanup.py`: 7 checks fail against the 10-12 code; a
  table-backed case runs main against six rows and keeps the hidden standing
  row while both past dated rows (one hidden) go.

- **THE COLLAPSER FAILED FOR WEEKS WHILE ITS STEP SHOWED GREEN (2026-10-13).**
  `mapsee_dedupe_events.py` listed every imported row with no `starts_at` floor
  (about 1.49M planned rows; it was sized for 193k) and its --max-seconds bounded
  only the deletes. The step ran 12m12s, its timeout, on most runs 09-22..10-07
  and 4-5 minutes from 10-08, and annotated exit 1 on all 25 runs 09-19..10-12
  (ci-and-jobs.md); its log was never read (gh refuses the blob redirect), so
  why it failed from 10-08 is inferred, not seen. A census of 25,369 live
  imported rows in 11 metros then found 1,153 redundant rows (4.5%; Chicago
  11.1%), among them the owner's report: "Halloween Pet Portraits" and "...
  Fundraiser" at 9th & Thomas, one Discover SLU page renamed, so two
  fingerprints. It now lists one UTC day of live rows at a time under a budget
  that covers the listing, the reads and the writes, and it hides rather than
  deletes (cancelled-events.md). `python test_dedupe_events.py`.

- **A KEYSET NEEDS A LOWER BOUND THE INDEX CAN USE, NOT JUST AN or() (2026-10-13).**
  Paging one day of live rows by `or(starts_at.gt.X,and(starts_at.eq.X,id.gt.Y))`
  alone climbed 0.81, 0.45, 0.85, 1.52, 2.03 s over five pages on the anon key;
  with `starts_at.gte.X` beside the or(), 0.77, 0.45, 0.52, 0.48, 0.49, 1.01 s.
  One sample each, and the faster ran second over the same pages (a warm
  cache can explain part of it); the job's own listing of 10-14 (28,759 rows in
  29 pages, median 1.09 s, max 1.95 s) is the better evidence. 1.26 s and 3.23 s,
  quoted here before, were over all 35 list requests of that run, 6 of them
  57014s at 3.13-3.23 s on the started days. `count=exact` hit
  57014 at 3.2-3.6 s on three of four days. The collapser's cursor is
  `and=(starts_at.gte.S,or(starts_at.gt.S,id.gt.I),starts_at.lt.H)` and it never
  sends offset= or count=; `test_dedupe_events.py` pins both.

- **A DAY THAT HAS STARTED SCANS EVERY ROW THAT STARTED, TO RETURN THE FEW STILL
  ON (2026-10-13).** Live rows (`ends_at >= now`) by a `starts_at` range cost the
  rows the range scans. Anon key, 3 s ceiling: today and yesterday as whole days
  hit 57014 on page 1, as did five of six 3-hour slices of today, while
  tomorrow (all upcoming) listed 28,759 rows in 29 pages (median 1.09 s). So
  `list_window` splits a day at now: the started part goes in 6-hour slices
  that HALVE on a timeout down to 15 minutes (re-asking the same range only
  repeats the scan), the rest is the plain keyset. Run that way, today listed
  13,324 rows in 70 pages with 9 statement timeouts (the run had 16: the other
  7 were yesterday's 28 requests for 111 rows), and four quarter-hours still
  failed (04:00, 05:00, 07:00, 15:00Z: thousands of rows on one instant, which
  no slice splits). A failed part is reported, exits 1, and the rest of the day
  is used: a row missing from a window can only lose a match. The service role
  (8 s, no RLS) is not measured. Older running days go LAST: 3 of the census's
  854 reference hides involve a row started 2+ days before (Chicago Park
  District season programmes, 21-29 days back).

- **ONE EVENT, TWO CATEGORIES (2026-10-13).** 305 of 1,012 matched pairs carry
  two different categories: all-day copies 127, same key drifted 54, one source
  with similar titles 41, cross-source 36, one source listing twice 23, renames
  18, loose cross-source 6. One "Halloween Bar Crawl" in two Meetup groups is
  party in one and fitness in the other. The old key (title, category, start)
  lost every one of them; the collapser no longer compares category.

- **1.5 KM SINGLE-LINK MERGED BRANCHES AND CENTRES (2026-10-13).** The old
  `find_duplicates` over the 25,369 census rows: 613 clusters, 728 drops, 287 of
  them more than 150 m from the kept row (EarlyON drop-ins at other centres 123,
  Starbucks 10, Dunkin' 8, Chipotle 7); single-link chains reached 7 Starbucks
  in central Paris. Now 150 m, standing rows are not listed, and a member is
  hidden only if it matched the survivor itself (a star, not a chain; 10 of 864
  census members were left by that rule).

- **TWO ROWS ON ONE PAGE MADE IN ONE READ ARE TWO RECORDS (2026-10-13).** NYC
  Parks "Tennis" x21 on one dataset link, "Status Mic" / "Flopsauce Mic" on one
  Instagram link, Toronto "Pickleball, ages 60+" / "Cards, ages 60+" on one
  centre page: same page, same start, created together. Requiring rows on one
  page to be created at least 12 h apart left 0 false positives in the census
  and gave up 18 true pairs.

- **ONE PUBLISHER'S TWO PLACES ON ONE PIN ARE TWO EVENTS, AND A BOOKING
  PLATFORM'S TWO PAGES AT ONE SLOT ARE TWO SESSIONS (2026-10-13).** fiz-leipzig,
  bona-peiser and a YMCA (operations.daxko.com) geocode several sites to one
  coordinate: 7 of the 1,069 hides the build planned on production (10-12..14)
  were one programme at two centres, 0.0 m apart, made in one read. Now one
  publisher (not a multi-tenant host: Meetup, OpenAgenda, Eventbrite, Facebook,
  Luma), made under 12 h apart, with place names that each carry a word the
  other lacks, is two venues; room words do not count ("The Yard at Chicago
  Shakespeare" is "Chicago Shakespeare Theater": 5 census c1 pairs). On a
  booking platform (Everyone Active, Better, ActiveCommunities, PerfectMind,
  Daxko, Places Leisure, SFPL) two pages at one slot never match: 55 of the
  1,069 were such pairs, 52 Everyone Active ("Public Swimming Tue 19:00"
  ...AM190096 / ...AT190096), unverified at the source but distinct by code.
  The census labels "one domain, equal title, same start" true by rule (c1 has
  no booking exclusion; c1? did), so its "0 of 11,871 sessions" was partly
  circular: 4 c1 pairs are given up, 3 Everyone Active pools and McFetridge's
  session beside its season.

- **A LONG EVENT AND A SHORT ONE THAT START TOGETHER ARE TWO (2026-10-13).**
  1,098 of 1,100 census true same-start pairs end under 6 h apart, 0 at 6-48 h.
  The build hid a 59-day exhibition behind a 2 h row of it, a 33-day one behind
  its vernissage, a 49 h run behind its first 1.2 h show, and a 25 h pop-up
  behind its 1 h slot: their ends are exactly 24 h apart, so "more than 24 h"
  (the review prototype) missed it. END_GAP_H is 12: 26 of the 1,069 planned
  hides refused (12 OpenAgenda / Ticketmaster.fr runs, 12 Places Leisure day
  rows, the pop-up, 1 Everyone Active). On the census, 2 true-labelled
  same-start pairs end 48 h+ apart; the one the build matched (McFetridge's
  session beside its season, c1 by rule) is refused, and 12 rather than 24
  costs nothing there.

- **A LINK THAT NAMES NO EVENT IS A LISTING PAGE, HOWEVER FEW TITLES THE RUN HAS
  SEEN ON IT (2026-10-13).** The title count per link grows only from rows read
  so far: in a replay of the census 9 hides sat on links where it had seen 2
  titles or fewer and the census 3 to 65 (placesleisure.org/centres/latchmere
  12, grownyc.org/greenmarket 65). `names_an_event` now asks the link itself:
  an id in its last segment (5+ digits, 12+ hex, Luma's "zzaa4x39", /m/4480) or
  one or two up (/evento/1285675556092/comunicacion), 3+ digits in the query,
  or a title word in the last two segments, and never a page under /centres/,
  /branch/, /facilities/. 0 census true pairs lost; 20 of the 1,069 refused (16
  Places Leisure centre pages). A day row and a timed row made in one read on
  one page must carry one title (GrowNYC's page for every Greenmarket; a
  festival and its parade): CPL's 45 such copies do, 1 does not ("Adult Basic
  Computer Skills Help").

- **THE COLLAPSER'S RULE, MEASURED (2026-10-13, revised after two reviews).**
  Over the census's 15,632 labelled candidate pairs, with each link's titles
  counted census-wide: the build matched 999 true and 0 labelled not-a-duplicate,
  the revision 994 and 0 (the 5 given up are in the notes above). Through the
  job's own main() over the census rows (replay, now = 10-13T15:00Z): 866
  hidden (same-slot 422, same-page 325, all-day copy 119), 1,040 of 1,373 true
  pairs resolved (75.7%), redundancy 1,153 -> 308 rows (4.5% -> 1.21%;
  Chicago 0.8%); 4 hides on links the census labelled listing pages (One Story
  Time x2, which the census read as a rename; Select Budget Committee x2,
  ambiguous) and 17 on pairs it never labelled (the coverage review re-read
  them with production links). The build: 875, 1,045, 304, 9 and 17. Its
  1,069 production report hides (anon key, report only), re-decided: 914
  unchanged, 107 no longer hidden, 47 keep the other row, 1 left for a person.
  Left out on purpose: re-timed (24) and re-dated (18) copies, cross-posts whose
  titles name different things, standing rows (154 + 17), 6 cross-source pairs
  with another start, and two bars 78 m apart both running "Trivia Night" from
  two publishers (a place-name test there would refuse 9 census true pairs:
  "Garcias" / "Garcia's Chicago"). Read 50 pairs per rule from the first nightly
  dedupe-report before DEDUPE_APPLY goes on. The third version (below: add-ons,
  clockless classes, undated wrong-site links, the categories union): labelled
  pairs 991 true and 0 not; the replay 805 hidden (same-slot 417, same-page
  275, all-day copy 113), 973 of 1,373 true pairs, redundancy 369 (1.45%;
  Chicago 81, 2.5%). The fourth (below: two levels, a service held at the
  other, the door rules, wrong-site copies): labelled pairs 990 true and 0 not
  (the talk 'au Salon SME', c1?, is now two); the replay 804 hidden (same-slot
  416), 972 of 1,373, redundancy 370 (1.46%; Chicago 81, 2.5%), because 58
  copies whose categories do not fit stay visible, 56 of them on chipublib
  links and every one of those beside or behind an open-data row (50
  BiblioCommons rows beside an open-data kept row, 4 two open-data rows, 2 the
  other way round); without that rule 862, 1,036 and 312 (1.23%). Replayed
  without the 238 open-data-shaped CPL rows, the state once the feed is gone:
  629 hidden, 308 redundant (1.23% of 25,131; Chicago 19, 0.6%), 699 of the
  1,032 true pairs that remain, 2 copies left for want of room, 0 doors lost
  other than a wrong-site copy's own (3 kept rows lose wegosie).

- **"NEWEST WINS" MEANS "THE KEY THE SOURCE STILL EMITS", WHILE ITS SOURCE IS
  STILL CONFIGURED (2026-10-13).** For a rename it does: 1 of 1 rename page
  checked (Discover SLU) shows the newer title, and 6 of 7 re-dated or re-timed
  Meetup pages show the newer row's value (Randonnée 316422086's says 10-11,
  neither row's: 10-18 newer, 10-24 older). For an all-day copy both keys are
  still emitted, by two adapters, and in 193 of 219 the clockless row is the
  newer one, so newest-wins would keep the row without a time 88% of the time.
  It fails when the newer row's source is retired: 81 of 87 Chicago Public
  Library same-page hides in the replay keep a newer row made 1.18-3.24 days
  (median 2.01) before its start, the open-data shape this branch retires, and
  once that feed is gone nothing updates or cancels the kept row
  (libraries-bibliocommons.md says when to switch on). The order now: claimed,
  people on it (RSVP, chat, promotion), a row with a clock, a row whose link is
  its own page (no other date), the whole event over '<a part> <sep> <it>' or
  '<it> <a package>' on another page at the slot and over a row whose undated
  link names another event, newest import; on an exact creation tie not a 'Copy
  of', then the fewer title words, then id.

- **WHO SURVIVES: THE VENUE'S OWN LINK, THE WHOLE EVENT (2026-10-13).** Of the
  build's 1,069 production hides, 24 kept a newer row whose "Tickets / info"
  named another site's event on another date (a yacht club's "Musical Bingo"
  linking a Minnesota council meeting on 12-22) and hid the venue's own; a
  booth two months newer hid "Children's Carnival"; ties inside one read went to
  the id, keeping "Nourish Moves at the Market Square Farmers Market" over the
  market and a club-seating upsell over the concert. Re-decided: 24 keep the
  venue's row (`link_ok`), 12 the whole event (`part_of`, same-slot edges only:
  on one page the newer title is the one the source emits), 11 the shorter title
  of an exact tie. The report lists every row whose link names another date
  (`link_names_another_date`): that is an adapter's bug to find, not the
  collapser's to fix.

- **THE SECOND SAFETY READ: ADD-ONS, CLOCKLESS CLASSES, UNDATED WRONG-SITE LINKS
  (2026-10-13).** A report run of the revised rules over a day nobody had seen
  (2026-10-15, anon, 558 planned hides, all re-read by id and read by hand)
  found 13 wrong (2.3%): 3 distinct events hidden ('Hazlett' behind 'The
  Pre-Show Speakeasy with Hazlett - NOT A SHOW TICKET'; 'Recreation: Zumba
  Toning' behind 'Recreation: Zumba', two 24 h rows made 0 s apart; a France
  Travail workshop behind another agency's webinar on one pin) and 10 wrong
  survivors (9 rows whose undated link is another site's event; the Spurs game
  behind its 'Courtside Experience'). Now: NOT_AN_EVENT takes 'not a <1-2
  words> ticket'; '<event> <package word>' (courtside, VIP, access, experience,
  post-game ...) ranks with the parts; two clockless day rows made in one read
  under two titles are two; a link whose last slug spells 2+ words, none in the
  row's title or place, ranks below a neighbour whose own link names it; the
  booking-platform test looks at both links (match(a, b) was not match(b, a));
  'Entfällt', 'Fällt aus', 'verschoben' are cancel marks; across publishers a
  1-2 word title beside one that adds an audience word ('Yoga' / 'Yoga for
  Seniors') is two; an all-day row and '<its title>: <part>' are two; a
  listing link with a date in its query or a month token ('october2026') names
  no event. Cost on the census's labelled pairs: 994 -> 991 true (Bona Peiser's
  two clockless courses, Lenny Pearce's 'Toddler Rave'), 0 not-true. That day
  re-planned cluster by cluster: 541 unchanged, 8 keep the other row, 2 behind
  another row, 3 no longer matched, 4 left visible (categories); 4 of 553
  still wrong (the France Travail pair; 'Weekly Specials', 'Potters Wheel
  Taster' and 'AA Rush Hour' keep a wrong-site row, whose slug shares a word
  with the title or has only one: counting a single word fixed 'AA Rush Hour'
  but flipped 3 Ticketmaster rows whose ids read as words). The build's 1,069: 1,054 as the revision
  decided, 13 other survivors, 1 more no longer hidden. Pinned as KNOWN in
  test_dedupe_events.py, each with what refusing it costs: the France Travail
  pair, Thekla/Mockau made days apart (3 census true pairs), two operators'
  centres 70 m apart (1 + 1), no-link 'Storytime' 111 m apart (5 production
  hides), and an RSVP that lands between a batch's re-read and its PATCH
  (events has no column that says 'has an RSVP'; the re-read is now per batch
  of 100 copies, so the window is one batch, not the day). The RSVP read is a
  keyset on event_id: a server that ignored offset= kept it going 28 reads.

- **A HIDE TOOK THE EVENT OFF THE COPY'S DOORS: THE KEPT ROW CARRIES ITS COPIES'
  CATEGORIES (2026-10-13).** A door and its category chips match `category =
  any(keys) OR categories && keys`. On the 2026-10-15 plan (categories re-read
  for all 1,093 rows, 11 anon GETs), 127 copies carried a category the kept row
  lacked and 93 lost a whole door (plansie 31, unsie 26, bar 21, vivosie 20;
  theater lost Broadway shows kept as Ticketmaster 'other' rows). One function
  (`merged_categories` in mapsee_supabase_sync) is applied in three places:
  the collapser PATCHes the kept row's categories before hiding (only if the
  row still holds what was read, unclaimed and visible); the sync merges the
  copies' categories into every stored kept row it writes
  (`merge_copy_categories`: the row's id rides the state read, the copies are
  one keyset in duplicate_of order, which 0236's partial index serves; its plan
  is unmeasured until 0236 is applied), BEFORE skip-unchanged, so a refresh
  neither drops the union nor rewrites the row every day; and each collapser
  run starts with `kept_rows_pass`, which gives a kept row that lost it the
  union back and un-hides a copy that no longer fits. The window the sync
  merge closes, measured on 8 runs of aggregate-events (67 sync steps): a sync
  step finished a median 4.8 h, at most 5.9 h, before the dedupe job could
  start, and the exact-detail adapters (Meetup, JSON-LD, Tribe, OpenActive, ICS
  organizers) rewrite their stored rows daily, every adapter on Wednesday; the
  17:23 festival sync would wait for the next run. A product projection
  (events_map_src) was not needed. 0108 allows 2 secondaries: the row's own
  stay, copies' primaries fill first; a copy that does not fit stays visible
  (4 of 557 copies on 10-15; 58 of 862 in the census replay, 56 of them on
  chipublib links beside or behind an open-data row). Re-planned at that
  revision, 0 of 553 hides lost a door or a category (at HEAD, 2 lose a door
  and 7 a category on 10-15, all wrong-site copies' own, by design), and of
  the re-review's 122 (primary differs, a category lost) 118 stay hidden with
  every door, 2 are no longer hidden ('Hazlett'; the Spurs game, now kept) and
  2 stay visible for want of room. A claimed kept row is never written; its
  copies that need it stay visible. mapsee_reclassify.py now applies the
  union too (the third safety read, below).

- **TURNING THE COLLAPSER ON: A SWITCH WITH THREE POSITIONS AND SIX STEPS
  (2026-10-13).** One switch ('true') used to arm both the bounded first write
  and the 9 scheduled runs a week (21 days ahead, 60 back). DEDUPE_APPLY is now
  unset (report), 'bounded' (the nightly job reports and runs `--apply --days 0
  --lookback 0`, which only keeps what was hidden; dedupe-events.yml may apply
  at most 7 days each way) or 'true' (the nightly job hides).
  test_workflow_contracts.py runs both workflows' shell for each value. The
  steps (also in ../mapsee 0236's ORDER): 1. land this branch (CPL's open-data
  feed goes with it); 2. read the first nightly report, 50 pairs per rule, at
  most 1 wrong in 50; 3. apply 0236 and VERIFY; 4. dispatch mode report: it
  prints "duplicate_of present" and "Hidden copies: 0"; 5. no sooner than 5 days
  after the first daily run without vsdy-d8k7, and once 0236's CPL check returns
  0, set 'bounded' and dispatch apply with days 3, lookback 3, then open 20 kept
  rows' /e/ pages (copy gone from the place sheet, kept row on each door the
  copy was on); 6. set 'true'. Undo a run with unhide-report then unhide and its
  stamp; unsetting the variable stops new hides only.

- **THE THIRD SAFETY READ: ONE PUBLISHER'S TWO SESSIONS, A SERVICE HELD AT A
  PROGRAMME, A DOOR THAT LEAVES OUT A MARKET, A COPY'S MISFILE (2026-10-13).**
  A report run over 2026-10-16 (547 planned hides, all re-read by id and read
  by hand) found 8 wrong, all same-slot: 5 of the 103 within one publisher
  ('Intermediate Indoor volleyball' behind 'High Intermediate ... (invite
  only)', one Meetup group, one court; four services 'X at Our Space', each its
  own organisation, page and text, behind the Pima library's 'Our Space'), a
  'Discovery Club' at two branches geocoded 31 m apart, and two wrong-site
  survivors whose slugs carry no words. The created-apart rule would not have
  helped: those parts were made 0-169 h apart, the volleyball 95.5 h, and
  within one publisher 56 of the 103 hides were made under 12 h apart, 37 of
  them on a multi-tenant host (two Meetup or OpenAgenda groups cross-posting). Now: two titles whose level words
  differ (beginner ... invite; 'high', 'upper', 'lower' only before one;
  'only' never, or 'Clint Black ... 8 Nights Only' went on 10-15) are two
  sessions, and '<something> at|@|bei|au|im <the other title>' on its own page,
  with no package word, is a service held at the other, a listing of its own.
  Cost: 0 and 1 census labelled pairs (a talk 'au Salon SME', c1?), 0 and 1 of
  the build's 1,069 ('Nourish Moves at the Market Square Farmers Market',
  judged distinct), 0 and 0 of 10-15. The bar.ventures rule (../mapsee
  src/lens.js `notPrimary`: never a market primary) now binds the union both
  ways (NOT_PRIMARY_DOORS in the sync): a market copy's food is not carried
  onto a non-market kept row, and a food copy behind a market kept row is not
  covered; both stay visible (0 such clusters on 10-15, 10-16 or the census,
  pinned in test_dedupe_events.py). A copy whose link is another event's page
  (another date, or a slug naming another event) carries nothing: 3 kept rows
  on 10-16, 6 on 10-15 (7 copies), 3 in the census (two events) would have
  gained a category from one, and every one read by hand was the other event's
  ('fitness' on a comedy show from a parks department's fitness class,
  'volunteer' on a heritage walk from a lake clean-up, 'theater' on a youth
  drop-in from a council meeting). The sync drops such a category the next
  time it writes the kept row; to know which copies count it reads the text of
  only the copies that would add a category (one in.() request per 100), and
  the nightly pass reads only the copies its kept row does not cover.
  mapsee_reclassify.py had been a fourth writer without the union (on 10-16
  it would have dropped a union category from 89 of the 91 kept rows given
  one): it now reads the hidden copies (refusing --apply if it cannot), sweeps
  them with their kept rows, and compares the kept row's own recomputed
  categories PLUS its copies'. Re-planned offline from the saved 10-16 listing
  and descriptions (the old module reproduces the reported 547 exactly): 542
  hides, the 5 wrong ones gone and nothing new, 3 wrong left (Discovery Club,
  the two wrong-site survivors: 0.55%); 10-15 re-planned: the same 553, 4
  wrong. 0 doors lost or widened on either day or in the census replay, other
  than the wrong-site copies' own. Left as they are: 'Discovery Club' at two
  branches with no links (refusing two place names without links costs 3
  likely-true 10-15 hides and 2 of the 1,069), and kept rows whose link is a
  shop with nothing in its slug (klappei.stager.co for a Galway Candlelight
  concert, amazone.be for a Brno puppet show): step 2's read of 50 pairs per
  rule should open the kept row's link, not only the hidden one's.

- **📺 WATCH IS A RULE ABOUT A LEAGUE, NEVER A GUESS ABOUT A TITLE.**
  2026-10-17. The map now shows an "Apple TV" chip on a Sounders match. The row
  never said where it is streamed — Ticketmaster states the league (sub-genre
  "MLS") and nothing about broadcasters — so the sync holds `BROADCAST_RULES`,
  keyed on `NormalizedEvent.genre` (the Ticketmaster adapter now keeps
  `_primary_genre` as a field, and it is in `_FILLABLE` so a refresh fills it),
  gated on category `sports`, and `to_row` writes the LAST tail line in the
  Listen line's shape: `📺 Watch — Apple TV: https://tv.apple.com/mls`. The
  table holds exactly the leagues with one home: MLS, because every MLS match
  is on Apple TV (the 2023–2032 deal). A league whose games split across
  networks per fixture (NBA, NFL) has no honest single answer and is NOT a
  candidate, however big; "Seattle vs Montreal" is also a hockey game, and a
  title tells you nothing. **The URL was verified, not recalled**: the short
  alias 301s to the channel page; the three collection/room URLs that seemed
  right from memory were all 404 (a link that 404s is worse than no button).
  Written LAST so every cutter that stops at the first marker — 0227's SQL
  regexp, `offers_0227.body_text`, `measure_deals.py`, the app's peek blurb —
  drops it with the rest; the three Python/JS cutters also learnt the marker for
  a body whose only marker it is, which no Ticketmaster row can be (they all
  carry "Tickets / info:"). The SQL trigger was left alone: it cuts at the first
  marker, and the line never reaches the body it tags from. `test_sync_watch.py`
  (11) runs the adapter, the rule, the tail order and the measurer's own cutter;
  **5 of 5 mutants caught** on this side (the sports gate dropped, the line
  written before Listen, a title guess, the adapter dropping the field, the
  measurer's alternation removed — that last one survived a check that compared
  strings until the check ran the cutter). The app half is in
  `../mapsee/docs/agents/events-and-sheets.md`.

- **A LEAGUE'S SERVICES ARE ORDERED FREE-FIRST, AND A FREE ONE SAYS SO.**
  2026-10-17. `BROADCAST_RULES` entries are now `(service, url, free)`;
  `broadcast_for` sorts free ones first whatever order the table lists them
  in, and `to_row` writes "(free)" after a free service's name ("📺 Watch —
  Open TV (free): …  ·  PayWall+: …"). The app points its one chip at the
  first service, so this order IS the recommendation, and a rule that listed
  a paywall ahead of a free stream would be recommending the wrong one. Apple
  TV is `False`: MLS's free matches are a weekly selection, not a fact about
  the league. The bar for adding a league is unchanged — one verifiable home,
  or one verifiable free home, for every fixture — and nothing was added, because
  nothing else meets it; the structure is what this adds. `test_sync_watch.py`
  (14) runs the ordering on a table of its own, so it is graded rather than
  the one entry's accident; **4 of 4 mutants caught** on this side (free-first
  removed, reversed, the flag not written, Apple TV claimed free).

- **UTF-8 READ AS WINDOWS-1252, UNDONE AT THE WRITE BOUNDARY (`_fix_mojibake`).**
  2026-10-18. A PJ Library description arrived as "High Holidays â€“
  preparing … itâ€™s time": the feed decoded its own UTF-8 as cp1252 before
  sending. `_clean_text` now runs `_fix_mojibake` FIRST — before the entity
  decode — mapping each character back to the byte cp1252 made it from
  (Latin-1 for 0xA0–FF, `_CP1252_HIGH` for the 27 in 0x80–9F) and decoding
  as UTF-8 strictly, twice, gated on the telltales ("â€", "Ã", "Â"). A
  string that was never mojibake fails a step and is untouched; a character
  no cp1252 byte makes (CJK beside a telltale) stops it. A repaired description
  differs from the stored one, so the sync's skip-unchanged writes it on the
  next run — which is how the rows already stored come right, aggregator-side,
  as sources refresh; the app repairs at render meanwhile. `test_sync_mojibake.py`
  (10): the screenshot's text, accents, curly quotes, the double case, the two
  non-mojibake cases, and that the repair precedes `html.unescape` so `&amp;`
  beside it still decodes. **4 of 4 mutants caught** on this side (lenient
  decode, one pass, after the entity decode, and the lenient decode again once
  the fixture actually reached the decoder).

- **A LEGACY KEY ANOTHER RECORD WRITES LIVE GETS THAT RECORD'S ROW HIDDEN, FOR
  GOOD (2026-10-24).** `rekey_legacy` moves a row from a legacy fingerprint to
  its new one. If the new key already has a row, it hides the legacy row with
  `hidden_at` alone, which no lift matches. It never asks whether the same
  store writes that legacy key live. repair-cafe.ch replayed this with a
  double posting: Murten -4 and -4b on one day, -4 kept, then -4 re-dated to
  31.10. Run 2 moved the 24.10 row to 31.10 and inserted -4b under 24.10. Run
  3 printed "moved 0, hid 1 of 1 whose new key already had a row", and -4b's
  real session stayed hidden on every later run. The adapter now drops any
  legacy key that a row of the same run is written under, and removes it from
  that page's cursor `keys`. Over four runs both rows stay shown, and 4 checks
  fail without the fix (`test_ingest_repaircafe_ch.py`).
  `cancellation_targets` already drops live keys from a tombstone's legacy
  list; `rekey_legacy` does not yet, so any adapter that keeps old keys across
  runs must filter them itself.

- **TWO ADAPTERS ON ONE CALENDAR KEY ONE EVENT APART, SO PLACING THE SECOND
  ONE DOUBLES THE MAP (tribe vs ics, 2026-10-25).** ajax.ca, bairrobenfica.pt,
  torrent.es and teruel.es are in tribe_sources.json with no venue block and
  in ics_sources.json, because their REST venues carry no geo. ics hashes the
  whole LOCATION and tribe hashes the venue and town, so 24 of 24 Ajax events
  that start together had two fingerprints. Until the street placer, the REST
  rows were dropped at the sync as coordless and the ics rows were the only
  ones. Placing them would have added 39 Ajax, 20 Benfica and 15 Torrent rows
  beside the stored ics rows, and the dedupe hides a copy only within 150 m
  once DEDUPE_APPLY is true. mapsee_ingest_tribe now leaves a site to ics when
  an ics_sources.json feed reads it (same host, www. aside, at or under the
  site's path; WSU Snohomish is not the Thurston feed's), and a test over the
  live configs fails if a non-US one is missed. Retiring the ics entry hands
  the calendar to tribe, and its stored ics rows stay beside the new ones
  until they are past. `python test_ingest_tribe.py`. Done on 2026-11-01 for
  all 31 shared sites, because the export caps at 30 upcoming where the route
  pages the whole calendar (curation-and-discovery.md, "ONE SITE, ONE FEED");
  the live-config check now asserts no shared host, and the yield stays as the
  guard for a pair added by hand.

- **ONE UID ON SEVERAL DATES WAS ONE ROW, WITH THE LAST DATE'S KEY AND THE
  FIRST DATE'S START (2026-10-25).** The ics parser reads no RECURRENCE-ID,
  and EventStore keys a row by (source, UID). So each later date of a UID
  re-keyed the record. Repair Cafe Toronto's 16 upcoming RECURRENCE-ID
  instances of 2 UIDs gave 31 kept VEVENTs, 18 rows and 13 re-keys. Each
  survivor was hashed from its last date but started on its first: Port Union
  starts 2027-01-16 but is keyed 2027-12-11, so a date appended to the series
  would mint a new database row and orphan the old one.

  Measured over 222 configured feeds (41,109 VEVENTs, 1 req/s per host,
  robots.txt): only kre-museum.jp (Event Organiser) did it, 2 dates under one
  UID with no RECURRENCE-ID. No feed repeated a UID on one date.

  `ingest_ics` now keys the first date of a UID, in walk order, by the bare
  UID, and every later date "<UID>/<date>" (mapsee_gcal's shape). A cancelled
  later date tombstones only its own date. An offline replay of the 231
  downloaded bodies: 0 of 17,358 rows lost or re-keyed, 16 tombstones
  unchanged, 14 rows added, and 3 rows whose start now matches their own
  fingerprint. The database keys on the fingerprint, so those 3 stored rows
  correct their start on the next full write (Wednesday's refresh under
  --only-new).

- **THE FROZEN PIN BAND STOPPED THE JANITOR AT 20,410 (2026-10-26).** Job
  121659644598 deleted 20,300 rows at 0.47-0.78 s per 100, took 7.5 s for the
  next 100, timed out fetching 100, 50, 25 and 12 ids, got 10 more and exited
  1 at 15:20:49 with "Even 10 ids time out on fetch". Its cutoff
  (10-19T15:17Z) was the first past the 465,926 pins ../mapsee 0239 froze at
  local midnight of 10-19 (cohorts 10-18 22:00Z, 23:00Z, 10-19 04:00-07:00Z);
  10-25's cutoff (10-18T13:14Z) sat just below and that run finished. 0113's
  `events_aggregator_cleanup_idx` holds every pin and the old OR clause was
  checked on the heap, so every page re-walked the band (0235: ~0.23 ms a
  stale row, the 8 s ceiling after ~35k). The 11 runs 10-15..10-25 deleted a
  mean of 28,599 a day. The fix has two halves: the filter's plain
  `recurring_hours=is.null` plus `order=starts_at.asc` (one key, before
  `&limit=`) here, and ../mapsee 0241's `events_cleanup_dated_idx`
  (external_source, starts_at) WHERE external_source IS NOT NULL AND
  recurring_hours IS NULL. On a local model the fetch read 325 buffers through
  it against 82,433 through 0113, in custom and forced-generic plans; the old
  OR clause kept 0113 even beside the new index, and without ORDER the model
  seq-scanned ~193k buffers. 0113 stays: without it the spam purge walk read
  193,506 buffers instead of 1,029. Falsifier: the first run after the build
  clears the backlog with no "Fetch timed out" and ends "Nothing left to
  delete".

- **THE LOOKBACK FOLLOWS THE SWITCH: 6 WHILE IT REPORTS, 60 WHEN IT HIDES
  (2026-10-27).** Over the 8 complete runs after ../mapsee 0239, days -7..-60
  cost 300 GETs and 131-148 s per run. 49-51 of those pages and 108-134 s were
  the 10-18/19 pin band. The band also held about 10 of the 13 statement
  timeouts and the OWED 10-18 22:00-22:15Z slice, which was each run's only
  exit-1 cause from 10-19 on. Before 0239 the owed slice moved daily with the
  roller: 10-13..10-17 at 22:00Z, plus 04:00Z on 10-14/15/16. Lookback 6 drops
  all of this (the band is fully out from 10-26) at a cost of 39-43 report
  clusters out of 7,900-8,500 (0.5%). 'true' keeps 60, because the census's
  only lookback hides were 3 Chicago Park District season programmes 21-29
  days old. A 'true' run therefore exits 1 on the band until 12-17 or until
  the band is fixed at the index; do not shorten its lookback to hide that.
  Rollout changes: step 2 now reads an existing nightly artifact (the 10-26
  one is kept until about 11-25) or a dispatched report, and setting 'bounded'
  at step 5 is what restarts the scheduled job.

- **A LINE to_row STOPS WRITING IS RETIRED PAIRWISE IN unchanged_ids, NEVER IN
  _norm_cmp.** _norm_cmp sees one value, so stripping there is unconditional.
  That would freeze ~65k stale-dated Google links on OA standing rows and hide
  real 🔎 changes on rows that keep the line. Without any normalisation, the
  first daily run after 2026-10-27 would have rewritten ~78k OpenActive rows
  for the 🔎 line and ~66k standing rows for the opener, all non-HOT
  (description feeds events_link_domain_idx and events_link_regdomain_idx), on
  an instance already failing with 57014. _retired_lines reads the stored
  description as today's to_row would write it, when a retired line is the
  only difference. The 🔎 line goes only when ours has no 🔎 at all (a
  Ticketmaster row compares it exactly). On a dated row it always goes. On a
  standing row it goes only while its search date equals our starts_at[:10],
  so the row is written once, at the roll it is written at anyway. The old
  weekly opener reads as the new one only when it is byte-identical to what
  the old adapter wrote for its own count (bucket and plural regenerated),
  with the same day count, behind an identical '⚠️ Not on' line. Rows whose
  prose overflows DESCRIPTION_MAX are written once, because the
  46-48-char-shorter opener moves _cap_prose's cut. That is
  fail-toward-writing, and the count is unmeasured. test_skip_unchanged.py
  section 11: each 'written' case fails against one looser implementation
  (unconditional strip, no ours-has-🔎 guard, day-count-blind, any old-looking
  opener, no ⚠️ group, whole row taken for equal).

- **A MEETUP ROW CHANGES DOOR EVERY DAY BECAUSE ITS CATEGORY IS THE FIRST
  KEYWORD THAT FOUND IT, AND THAT KEYWORD MOVES.** Both Meetup stores are
  rebuilt from nothing every run. Within a run the first (metro, keyword) pair
  whose eventSearch top 200 held an event fills its category. eventSearch is
  capped at 200 per keyword per metro (on 10-26 NYC answered 9,855 hits for
  1,656 events), and the international leg starts at a different country every
  day, so the first pair drifts. From the sync's blame lines over
  10-22..10-26, category differed on 4,408-4,818 stored rows a day on the US
  leg and 4,146-4,569 on the international leg, about 20% of the ~21-23k rows
  compared. Each of those UPDATEs also carried ends_at (blamed 2,483-2,910)
  and the music-only Listen line (1,613-1,796). Re-sending the same store
  blames ~0 (10-24: 48,482 rows compared, 4,486 blamed, all from the day's
  re-sweep), so the flips come from day to day.
  `mapsee_meetup_category_cache.py` runs once per leg, between its sweep and
  its sync, and holds fingerprint -> [first category, date]. It writes only
  events[*].category, never tombstones, seen, complete_reads or _meta. It is
  versioned by a sha1 of the parsed DEFAULT_KEYWORDS, so a keyword remap
  reaches every event the next day. Its cache has its own actions/cache pair
  (`meetup-categories-*`): a third path in the census/spotify pair would
  change that pair's version hash and orphan every sync-answers-meetup-* entry
  (12,825 of the US leg's 13,541 addresses were answered from it on 10-26). It
  is REPORT ONLY until the repository variable `MEETUP_STICKY_CATEGORIES` is
  'true'. Read the '  net rows per door if held' line for party, fitness and
  food before switching it on: a first sighting is found far out, plausibly by
  a narrow keyword late in the list, and the sync guards only kids, market and
  volunteer guesses. The international report includes border events (689 of
  28,833 on 10-26) that the filter drops before its sync, so treat it as an
  upper bound. On 28.8k-event fixtures the pass takes 0.24-0.35 s and the
  cache is 1.9 MB.

- **THE JANITOR'S INDEX IS mapsee's 0241, AND ONLY THE NARROWED FILTER CAN USE
  IT (2026-10-27).** mapsee's `events_cleanup_dated_idx (external_source,
  starts_at) where external_source is not null and recurring_hours is null`
  leaves out every pin and standing row. The dedupe's LIVE listing already
  implies that predicate. mapsee_cleanup.py can use the index only once it
  sends `recurring_hours=is.null` with no hidden_at arm, plus
  `order=starts_at.asc`. With the index built, the old
  `and=(or(recurring_hours.is.null,hidden_at.not.is.null))` filter still walks
  0113's index: on a local PG16 model it took 368,331 buffers to return an
  empty last page that costs 3,015 on the new index, and the first page went
  from 26,127 to 3,114 buffers. Dedupe band slice 10-18 22:00-22:15Z: 141,887
  -> 92 buffers, the same under generic and custom plans. Do not ask for 0113
  to be dropped: the spam purge's unscoped walk needs it (1,029 buffers vs a
  193,506-buffer seq scan). After the build,
  `../mapsee/backend/sql/2026-10-27_cleanup_dated_idx_check.sql` must read
  PASS. The first janitor run after that should delete over 20k rows with no
  'Fetch timed out' and end 'Nothing left to delete'.

  LIVE 2026-10-27. The owner built it at about 15:30Z; the check file read
  PASS at 15:37Z (index valid and ready, 7,806,976 B against 0113's 65,953,792
  B; the janitor fetch and the 10-18 22:00-22:15Z dedupe slice both name it
  under force_generic_plan and force_custom_plan). That day's scheduled run
  (job 122256229134, 14:40Z, before the build) deleted 160 rows and stopped at
  'Even 10 ids time out'. A dispatched run straight after the build (job
  122285176335) deleted 32,232 rows in 153 s at 0.4-0.5 s per 100, with no
  fetch timeout, and ended 'Nothing left to delete.'

- **AN --ONLY-NEW SYNC READ THE STATE OF ITS WHOLE STORE TO WRITE A FEW PER
  CENT OF IT; --state-cache READS ONLY WHAT IT MUST (2026-10-27).** On 10-26
  the only-new syncs that write more than exact-detail rows (Ticketmaster and
  global, the four feed groups and their checkpoints, races) read 461,619 ids
  in 892.3 s; 443,328 of them were stored. They kept 18,291 new ids, 17,957
  exact-detail refreshes, 470 time changes, 60 relists and 31 held-back
  cancellations. civic read 165,899 ids to keep 15,435, and ics read 134,774
  to keep 956. `--state-cache PATH` keeps {fp: STATE_FIELDS, claimed, read_on}
  taken ONLY from what a state read returned. The next --only-new run reads: a
  fingerprint the file lacks; one read more than 8 days ago; a source time
  that differs from the cached one; our equal cancellation stamps at any age;
  source_details; a row moved or held this run; anything `keep_reason` keeps
  against the cached values; and a deterministic 1% sample. If more than 1% of
  the sample differs, every id is read, with a ::warning::. The file leaves
  out every row handed to upsert(), moderated, Census-held, re-keyed,
  cancelled or lifted, and every id a read did not find. Expected saving is
  400-480k ids on each of the 6 non-refresh days. Read it from the 'State
  cache: N of M stored row(s) skipped unread' lines, and read the drift from
  '...k of S sampled rows differ from the cache, m of them written today'. At
  civic's size the file is 21.6 MB (4.3 MB gzipped), and load + decide + save
  take 0.55 + 1.3 + 0.77 s locally.

- **A STALE STATE-CACHE ENTRY CAN ONLY DELAY A WRITE, AND THE DELAYS ARE
  NAMED.** A skipped row is dropped exactly as a stored, unchanged row always
  was, so nothing is written on a cached value. Every row that reaches
  upsert() is in that run's read (test_sync_state_cache checks this over 21
  runs), and a lift still names both exact stamps the read saw. Three things
  wait for the 8-day TTL, the 1% sample or Wednesday's refresh. First, a row
  deleted while its source still lists it at the same time is inserted again
  only then. Second, an equal-stamp cancellation written by ANOTHER store's
  sync on a shared fingerprint is lifted only then. Third, when two stores
  write different times for one fingerprint, the last writer stands. A
  pre-existing gap is made slower, not caused: ../mapsee's cancel_event
  DELETEs a claimed row that has no history, and the next --only-new run
  re-imports it as an unclaimed import; with the cache that waits for the TTL
  or the refresh.

- **mapsee_retire_perday_osm'S STANDING-ROW READ NOW ASKS pin_only=eq.false;
  IT WAS THE LAST AGGREGATOR READER OF ../mapsee 0156's events_recurring_idx
  (2026-10-27).** The read is
  recurring_hours=not.is.null&hidden_at=is.null&order=ends_at.asc, 500 rows a
  page up to offset 100k. Only 0156's index fitted it, and that index also
  holds every furniture pin. Without it, each page is a whole-heap scan plus a
  top-N sort: 193,130 buffers against 439 with an index, on a
  production-shaped copy. With &pin_only=eq.false the read matches the
  predicate of 0235's events_recurring_listed_idx. On a local PG16 table with
  only that index, the old filter did a seq scan (25,074 buffers) and the new
  one read 502 buffers through the index, both as a literal and as a custom
  plan. A forced generic plan cannot prove the predicate. A pin is never a
  restaurant's replacement, so this can only shrink `replaced`, meaning fewer
  hides. No other aggregator REST read combines recurring_hours=not.is.null
  with order=ends_at (grep, 2026-10-27). test_retire_perday.py pins the URL by
  driving main() with the REST call stubbed.

- **THE ODS OFFSET CAP CUT OPENAGENDA FRANCE AT 10,000 ROWS EVERY DAY,
  SILENTLY; IT IS NOW READ IN DATE WINDOWS (2026-11-08).** The Explore v2.1
  records endpoint serves offset + limit up to 10,000 (`OFFSET_CAP`) and no
  deeper. `mapsee_ingest_ods` pages 100 at a time ordered by
  `firstdate_begin`. On six runs (2026-11-01, -03 to -07) "OpenAgenda France"
  made exactly 100 requests, no page failed, and it kept 9,982-9,990 rows. So
  the far end of its 90-day window was never read, and nothing was printed:
  the 2026-11-07 civic recovery artifact's 8,617 France records start on 12
  of the 90 days (11-07 to 11-18). The OFFSET-paging note above calls the
  third-party `offset=` callers "bounded, so they are not the same bug":
  bounded, yes, and for this source, truncating. One count probe on
  2026-11-08 (a review's, HTTP 200 in 0.7 s) said the 90-day French query
  holds 28,495; probes from the sandbox were reset after 10.3 s, so that
  number was not reproduced.

  A source with `window` (only France: `max_windows` 32, `max_requests` 500,
  `max` 30,000) whose first page reports `total_count` >= 10,000 goes to
  `ingest_windowed`, which halves it by start date until each window is under
  the cap, earliest half first. Each window is the ORIGINAL query (its
  `now()` bounds and country filter) plus half-open `date'YYYY-MM-DD'`
  bounds, so the windows split it exactly. A row seen twice is dropped by
  `source_id`. One day is the smallest window, and a day still over 10,000 is
  read to the cap with the loss printed (a 12,500-row test day keeps 10,000
  and names the 2,500). An over-cap source WITHOUT `window` now prints how
  many rows it did not read. The build had `max` 45,000; it is 30,000
  because the rows are paid for in the civic sync step, not here, and that
  step's timeout is now 105 minutes for civic, Mobilizon's one-off rows
  included (ci-and-jobs.md's 95.4-MINUTES note has the arithmetic).

  The open ends are anchored on the first page's earliest row, not on the
  machine's date. With MAPSEE_TODAY 23 days late (2026-12-01 against a
  portal on 2026-11-08) and the open end anchored on "today", a 12,023-row
  open window could not be split and 2,023 rows were lost; anchored, all
  25,090 rows came back in 257 requests, as with the right date. A date 14
  days early (2026-10-25) also reads exactly the 25,090.

  Only the `>= date'...'` form has been seen to parse on this dataset
  (`verify_ods` logged "41760 future records" with it on 2026-11-01). So a
  400 to a windowed query falls back to the plain read of the original
  query: 10,000 rows in 1 + 1 + 99 requests, never less than before; after a
  window that worked, the plain read tops up to the same 10,000, each stored
  once. A 403 or 429 ends the walk with no fallback (a 429 on the fifth
  request: 5 requests). Below the cap nothing changes: a 3,000-row source
  asks the same 31 URLs, byte for byte, with or without `window`.

  Cost: the step took 165-182 s for about 210 requests, at most 0.84 s a page
  with the 0.3 s `PAUSE_S`, which every windowed request after the first now
  waits too (256 waits in 257 requests). The front-loaded 25,090-row fixture
  took 257 requests (7 windows, 3 splits). At the 500-request bound the step
  is about 8.6 min (400 pages more than the plain read); `test_ingest_ods.py`
  counts all 499 on top of 182 s and prints 10.0 min of the `ingest_ods`
  step's 60.

  UNMEASURED:
  - Whether `<date'...'` parses live. The first windowed CI run prints "the
    query holds N" and "the windows read hold N", which is the production
    check that the windows split the query.
  - Whether one French day ever passes 10,000 (a national day such as the
    Journees du patrimoine).
  - Whether ties on the non-unique `firstdate_begin` skip rows across pages:
    dedupe catches repeats, not skips.
  - The `/exports/json` endpoint as a one-request alternative: no offset cap,
    but its size, time and throttling on this dataset are unknown.

  `test_ingest_ods.py`, 60 cases (section 12's 7 are the per-host refusal in
  adapters-and-sources.md). At build it had 44 and caught 15 mutations; a
  review then found that deleting the windowed sleep passed all 44, and the
  PAUSE_S case now fails it.

- **THE URLLIB WALKERS READ THE DATABASE UNCOMPRESSED; TWO OF THE THREE ON A
  SCHEDULE NOW ASK FOR GZIP AND PRINT WHAT THE WIRE CARRIED (2026-11-10).** `requests`
  sends `Accept-Encoding: gzip, deflate` by default, so the sync, the janitor,
  the spam purge and IndexNow always asked. The 10 scripts whose REST helper
  is `urllib.request` never did, and 3 of them run on a schedule:
  `mapsee_prune_cancelled.py` (14 runs a week), `mapsee_menu_links.py`
  (Wednesdays) and `mapsee_retire_thin_artwork.py` (Sundays, inside
  osm-amenities.yml). The first two now ask. The prune collect is the big one: 500-row pages of
  `id,title,description,claimed_by,starts_at`, 41.5k-46.5k rows a near run
  (the note in cancelled-events.md) plus a ~13.4k-row standing slice, and the
  whole horizon on Sundays. Measured without a database, on the 228 distinct
  rows the repo's own `to_row` builds while the `test_ingest_*.py` fixtures
  run, as one page in those five columns: 173,396 bytes plain (761 a row; the
  description is 78% of it, median 566 bytes) against 31,414 gzipped at level
  6 (138 a row, -81.9%). At that row size a near run is about 42-46 MB plain
  and 7.6-8.3 MB compressed; that is arithmetic on fixture rows, not a
  production reading. `mapsee_standing.rest_text` decodes only when the
  response says `Content-Encoding: gzip` and never sniffs, so a server that
  ignores the header is read exactly as before, and a truncated gzip body
  raises into the walker's existing page retry. UNMEASURED: whether the
  database's edge compresses a PostgREST answer for this client at all, and
  the real row size. Both are in every prune run's log from now on: `REST: N
  request(s), X MB on the wire, Y MB decoded (K gzipped)`; "0 gzipped" means
  the header was ignored and nothing was saved. This cuts response bytes
  (egress), not buffers or statements: the same rows are read. The other 8
  urllib walkers are unchanged: 7 are dispatch-only (reclassify, prune_links,
  uncancel, four retire_* scripts), and retire_thin_artwork's `_req` looks
  for 57014 in an error BODY, which would also have to be decoded before it
  may ask. `rest_text` and `ACCEPT_GZIP` are there for them. `test_standing_pass.py` G1-G8, `test_prune_cancelled.py` (the real
  `sb()` over a stubbed urlopen, 7 cases), `test_menu_links.py` (1 case).
  Looked at in the same pass and left alone, each for a reason: the state
  read's `Prefer: count=exact` (it is the fail-closed completeness check, and
  its cost on a 100-id IN is unmeasured); folding skip-unchanged's read-back
  into the state read on refresh runs (one lookup a stored row instead of two,
  but it widens the read-to-compare window from seconds to the length of the
  state read and holds every stored row in memory); the spam purge's and
  link-series' whole-table walks (both already behind owner variables).

- **THE JANITOR'S NEXT PAGE STARTS WHERE THE LAST ONE ENDED (2026-11-16).**
  Every candidate fetch in `mapsee_cleanup.py` walked
  `events_cleanup_dated_idx` (../mapsee 0241) from the oldest start. Each page
  therefore stepped again over the entries of every row earlier pages had
  deleted (dead until VACUUM; autovacuum did not run once in the 82 h to
  2026-11-16 01:42Z) and over every still-running row, which only the heap can
  refuse. From the owner's snapshot of that window: 1,745 scans read
  105,738,866 entries and fetched 14,802,325 heap rows to delete 122,460 rows;
  the window's 4 runs deleted 41,419 + 29,573 + 23,838 + 27,629 in 1,739 pages
  (statement #30), about 60.6k entries and 8.5k heap rows per page of at most
  100. The fetch after a successful page now asks for
  `&starts_at=gte.<the page's latest start, floored to the second>`: `gte`, so
  a tie on the boundary past the page's limit is not skipped. The DELETE keeps
  its full scope. Each run walks the running band once, and a row that becomes
  deletable behind the cursor (or arrives with an older start) waits for the
  next day's run, which starts unbounded. Local PG16 A/B on two identical
  clones, 43,486 deletes in 435 pages: fetch buffers 818,474 -> 58,726
  (-92.8%), index entries read 1,072,829 -> 113,640, rows deleted identical.
  The first fetch of a run is unchanged; it timed out on 11-14 and 11-15 and
  halved the batch to 50 for the rest of those runs. Bounding it by `ends_at`
  (only running rows hold one at or after the cutoff) is an untested
  follow-up. `test_cleanup.py` drives the job against a table fake that counts
  the index range each fetch walks; removing the floor fails 3 checks, `gt`
  instead of `gte` fails 5.

- **A DAILY TIME CHANGE NEEDED A ZONE, AND AN ADDRESS-ONLY RECORD HAS NONE
  UNTIL THE GEOCODER RUNS (2026-11-21).** `time_changed` decides before
  `build_rows` geocodes (that order is what an `--only-new` run saves), and a
  naive local time with no coordinates is not an instant, so it returned False:
  "leave it to Wednesday". That was every stored row of every adapter that
  knows a street and no point (Discover SLU, most Tribe and ics venues). The
  run on `12c4708` (14:42-19:50 UTC) showed it: A New Brain's NEW 8:00 PM row
  was written, and the five stored Food Drive days stayed 12:00 AM → 2:00 AM.
  The stored row already has a pin, the one the geocoder gave this address
  last time, so `lat`/`lon` joined `STATE_FIELDS` (same bounded read, no extra
  request) and `time_changed` falls back to them when the record has none; the
  record's own coordinates still win, and no pin on either side is still
  "leave it to Wednesday". Measured against the live map that evening, SLU's
  feed through `to_events` and each row's stored times and pin from
  `/api/near`: of 80 matched rows, **52** of 58 the site shows no time for
  read as a time change (0 before), and **0** of 22 timed rows did, before or
  after. The state cache carries the two numbers (`PLACE_FIELDS`;
  `_state_cache_entry_ok` wants a number there and a string elsewhere), and
  its version is derived from `STATE_FIELDS`, so every file written before is
  refused once and each store's next `--only-new` run reads every id, as a
  first run does. A sampled row whose pin moved counts as drift, like a moved
  time. A kept row is geocoded like any other; one the geocoder cannot place
  is dropped by `build_rows`, unwritten, and is kept again the next day (read
  from the code, not yet seen in a run). Two mutants (no fallback, pin type unchecked) fail 4 and 1
  cases of `test_sync_state_cache.py`; `test_sync_all_day.py` section 10.
