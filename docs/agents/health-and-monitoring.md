# Source health, baselines and quiet sources

> Part of mapsee-aggregator's agent notes — see `AGENTS.md` for the map. Read this file when the bug is about: the health check and `stats_snapshot_all`, `external_source`, a green run with no baseline, a source with no retry.
> Every note below was measured before it was written; keep the numbers when you edit.

- **Database health needs two snapshot kinds (December 27, 2026 UTC).**
  Filtering `stats_snapshot_all()` by `cron:probeDb` and `cron:roll_recurring`
  reduced a paired public response from 11 rows to 2 and from 3,241 decoded
  bytes to 718. Both heartbeat rows matched. Seven offline cases kept the
  same verdicts, reports and exit codes. The source health check separately
  needs its source totals and the other cron rows.

- **Check current ingest before retiring a flagged feed (December 22, 2026).**
  Of 446 non-JSON findings on December 20, 346 uniquely matched Tribe
  sources delivered events on December 21 or 22, including 205 on both days.
  Rockville failed both days. Its REST response declared UTF-8 and started
  with a byte order mark. Parsing the same 220,620 bytes as JSON bytes
  instead of already decoded text recovered 24 distinct candidates with
  9 images. The verifier saw 10 upcoming events on its 39,767-byte page.
  Both paths still reject HTML and make one request per page.

- **A large feed finding must not prevent the alert, and a timeout is not permanent removal.**
  Source-health run `42495413069` on 2026-11-08 evaluated **262 findings** but
  GitHub rejected `createIssue`: **maximum 65,536 characters**. `health_issue.py`
  now caps both issue and comment bodies at **60,000 UTF-8 bytes**, reserving the
  truncation notice and run link. The original report remains in logs/summary
  and the `source-health-report` artifact; a failed upload or formatter cannot
  suppress the shell fallback notification. Replaying the current ledger with
  an empty source fixture produced **73,707 report bytes / 59,733 issue bytes**.
  The report groups causes before its long table and dates each ledger probe.
  The weekly audit recorded **242 connection timeouts, 1 connection error and
  18 HTTP 403s**, plus **1 robots refusal**; **260 of 261 failures** were
  CivicPlus calendars across **102 domains**, all previously `ok` or `empty` on
  November 1. Original-URL, original-identity, robots-compliant `verify_ics`
  checks on Altamonte catID31 and Concord catID37 returned **2 and 189 future
  events** in **0.4 and 0.3 seconds** afterward. This establishes recovery from
  another network, not why the GitHub runner timed out. Preserve the findings
  until revalidated; never bulk retire feeds or bypass refusals. The production
  ICS fetch reuses its cached body on connection failures, or raises before
  changing the store when there is no cache. `test_health_issue.py` exercises
  create/comment bodies, Unicode, exact limits, missing reports and a failed
  formatter; `test_health_check.py` pins cause/date reporting without changing
  alert eligibility. No source config or ledger was rewritten for this repair.

- **The database report distinguishes a failed Events or People read from a failed connection.** The five scheduled health runs from November 5 00:15 UTC to November 6 02:07 UTC started **4 h 16 m to 8 h 28 m** apart. The Worker checks the connection and one alternating functional read every five minutes. Its Cloudflare watchdog owns timely alerts. The existing GitHub job grades the latest database heartbeat and preserves the diagnostic in its issue. Fixtures with a **35 ms** successful connection and a **5,000 ms** failed functional read return `component_failed` and exit **1** for both Events and People. Historical heartbeat rows retain their previous verdicts.

- **An active pg_cron job can still inherit the wrong timeout.** On 2026-09-09,
  `mapsee-refresh-stats` (job 4) was active at `23 */6 * * *`, but its last three
  runs each failed after 120s inside the category aggregate. The source snapshot
  was 313h old, and the latest 15 health runs could not evaluate ingestion.
  `ops/repair_stats_cron.sql` records the inspected command and guarded repair:
  set a bounded 10m statement timeout BEFORE calling `refresh_stats(30)` in the
  cron command, preserving schedule/owner. The one-time catch-up's SQL-editor
  request eventually showed a gateway error, but the public snapshot RPC proved
  all three core rows advanced to `2026-09-09T13:35:31Z`. Check database state
  before retrying an ambiguous UI response. The next health run evaluated
  sources instead of failing on stale statistics.
  The venue sitemap's daily job 2 had the same 120s failure; its guarded command
  repair and catch-up advanced `cron:venue_sitemap` from August 30 to September 9
  at `13:48:28Z`, also verified through the public snapshot RPC.

- **Community posting activity is not an ingest schedule.** After the snapshot
  repair, run `34358782959` had one finding: `community` had no new event for
  11 days against an 8-day ingest budget. SQL defines that bucket as NULL
  `external_source`, so it measures people posting, not a scheduled importer.
  The exact bucket stays visible in totals/the full table but is excluded from
  baseline SILENT/MISSING/DRAINED alarms. Imported sources still fail those
  checks. The 57 health assertions cover both cases without resetting baseline.

- **The health check reads `stats_snapshot_all()`, NOT `source_stats()`.** The
  latter aggregates `public.events` on read and cannot finish inside the API
  role's ~3s statement timeout — ../mapsee migration 0112 retired it for exactly
  that and moved the product onto a snapshot a cron computes. The aggregator kept
  calling it and failed its first eight runs, reporting a Postgres 57014 as
  "one or more sources have gone quiet". Two rules fell out and both are now
  tested (`test_health_check.py`): read what the product reads, and put the
  server's own error body in the report — a status code alone diagnoses nothing.

- **A source in the health report is `external_source`, which is `'mapsee'` for
  everything this repo writes.** So it sees the aggregator as ONE bucket: it can
  tell you the pipeline stopped, never that the Meetup adapter did. No per-
  adapter provenance is persisted (`external_id` is a bare fingerprint hash).
  `FEED_DOWN`, from the curator audit, is the per-feed signal.

- **A green source-health run with no baseline means "no opinion", not
  "healthy".** SILENT / MISSING / DRAINED all compare against
  `source_health_baseline.json`; without the file the job passes having evaluated
  nothing, which is what it did on every run where the RPC answered. CI now
  passes `--seed-baseline` and commits the result.

- **A source that runs one day a week has no retry, and nothing notices.** The
  OSM Overpass sweep is 245 calls, so it carries `run_weekdays` — and with `[0]`
  that was a single window per week, inside the longest job in the repo. Monday
  2026-08-10 the `feeds` job hit its 120-minute timeout, and the entire
  international market catalogue was absent for the week: Berlin's 11 OSM
  Flohmärkte sat in OSM with parseable `opening_hours` inside a configured
  bbox and never reached the table. Nothing reported it and nothing could — the
  health check sees `external_source='mapsee'` as one bucket, so it can say the
  pipeline stopped but never that ONE source did. Now `[0, 4]`, so a lost run
  costs three days rather than seven.

- **THE WEEKLY AUDIT HAD RECORDED NOTHING SINCE MID-SEPTEMBER, AND WENT GREEN
  EVERY SUNDAY.** On 2026-10-04 `catalog_curate.py audit` probed 3,240 configured
  feeds in 94 minutes and found 211 broken and 33 with nothing upcoming. Then it
  reached the first jsonld entry and formatted its `listing` for the log line.
  `listing` is a LIST, so `e.get(key)[:60]:60` raised TypeError. The audit's
  only `_save_ledger` sat after the loop, so the commit step found "ledger
  unchanged", and the job summary said nothing. No "Weekly catalog audit" commit
  is among the ledger's last 100, and the ledger listed 0 configured feeds as
  `fail`. The traceback was in the log, 60 lines ABOVE the output it followed,
  because `| tee` block-buffered stdout and stderr is not. Now the line takes a
  list's first URL, the ledger is saved after every config file (since
  2026-10-29 every 200 probes and on any way out: `ci-and-jobs.md`), the step runs
  `python -u ... 2>&1`, and a missing "entries are BROKEN" summary line is an
  `::error::`. `test_curate_reapply.py` runs the real `cmd_audit` over a jsonld
  list and a crashing third file, and fails on the old code.

- **THE DATABASE HAS A PROBE, AND ITS VERDICT IS AN ISSUE (2026-10-19).** The
  mapsee Worker writes `cron:probeDb` every **five minutes** (ok, ms, db_ms,
  slow, status; the reason when it failed) into `stats_snapshot`;
  `mapsee_db_health.py` reads it through `stats_snapshot_all()` and grades it on
  the ROW'S clock, never this run's - a scheduled run here started **seven
  hours** late that day: ok (0), down or slow (1), stale over **20 min** or
  missing (2: "the alarm is off", never "healthy"). An unreadable snapshot is
  down (three rows of a tiny table did not come back). `db-health.yml` (`*/30`
  and dispatch; schedule + dispatch only, it reads the service key) opens
  `db-health` / `db-health-check` issues and closes them when the probe
  answers. `test_db_health.py`: 17 cases.

- **FEED_DOWN NEVER SAW A CONFIG SHAPED `{"sites": [...]}`, SO 114 DEAD FEEDS
  WENT UNREPORTED (2026-10-29).** `configured_dead()` read a bare list or a
  "sources" key and one field per entry, while tribe, jsonld, mobilizon,
  squarespace, gancio and venuepilot nest theirs under "sites". On 10f27b9,
  114 configured feeds had a ledger `fail` from the 10-18 audit and none was
  listed (tribe 69, jsonld 38, mobilizon 5, squarespace 2); the "130" it did
  list were ics 129 and opendata 1. Now every config is read through
  `catalog_curate._entries` and every entry keyed `_canon(_key_of(...))`, the
  key `cmd_audit` writes (jsonld's first listing URL, `venuepilot:<ids>`,
  ods's derived URL), with the ledger's keys canonicalised the same way. Over
  10f27b9's configs and ledger it returns 244 (130 + 114); over round 1's
  ledger on wt/dead130-sys 118: tribe 69, jsonld 38, mobilizon 5, squarespace
  2 and the 4 left for the owner (the old code: 4). A pending owner decision
  is not a ledger row, and the audit rewrites rows (Lakeville catID 35 and 36
  are still listed on /iCalendar.aspx, so Sunday would file them `empty`), so
  an entry carrying `_hold` is reported whatever its row says, until the field
  goes (Big Lake catID 29 carries one: its renters' names). A configured
  entry whose row is `refused`, the audit's robots.txt verdict
  (ci-and-jobs.md), is reported too: 0 on 10-29. On the final tree it returns
  3: Edina catID 76, Cromane Seafest and Big Lake catID 29.
  `test_health_check.py`.

- **A RED RUN FOR A QUIET SOURCE SAID NOTHING THE ISSUE HAD NOT, 25 RUNS IN A
  ROW (2026-11-01).** `source-health.yml` exited 1 after filing the issue
  whenever the check found a SILENT / MISSING / DRAINED / FEED_DOWN row, so
  every scheduled run from 2026-10-11 15:03Z to 11-01 15:26Z (25 of 25; the
  last green 10-11 10:45Z) was red, and the README badge with them, over
  findings issue #32 carried in a comment a day (24 comments by 11-01; after
  that day's curation, one held feed: Big Lake catID 29). Only exit 2, nothing
  evaluated, was a red that carried news. Now exit 1 leaves the run green with
  a `::warning::` and only exit 2 fails the job; `test_workflow_contracts.py`
  runs the step's script under both statuses. The baseline the check compared
  against was seeded 2026-08-10 with 106,594 upcoming `mapsee` rows against
  1,154,244 on 11-01: DRAINED (a 60% fall) could not have fired above 42,638
  rows, a fall of 96%, and the held feed, in no baseline's `configured_dead`,
  was a problem row every day rather than the backlog note that list makes of
  it. Re-seed with the workflow's `update_baseline` dispatch after a trusted run.
