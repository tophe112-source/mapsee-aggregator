#!/usr/bin/env python3
"""
test_prune_cancelled.py — how mapsee_prune_cancelled READS the table and what a
listing found off is allowed to reach.

Prints one line per case and exits non-zero, like the other gate scripts. The
evidence rules (what counts as cancelled, what is a refusal) are pinned in
test_cancelled_events.py; this file pins the two things around them:

  THE COLLECT pages by keyset, never by OFFSET. Every run 2026-10-20..10-26,
  the 16:55 --days 2 ones included, lost its first two-day window to HTTP 500
  at OFFSET 37.5k-49.5k. A keyset cursor that splits one starts_at instant
  across a page boundary must lose and repeat nothing.

  THE URL INDEX. The Sunday sweep writes {listing: far row ids}; a near run
  that finds a listing off by the same evidence also hides those ids, read
  back first. A live listing, a refusal, a claimed or re-linked or already
  hidden row, and a missing, unreadable or stale file must all leave the run
  exactly as it was before the index existed.

All against a fake PostgREST (sb() patched): no network, no database.
"""
import argparse
import contextlib
import gzip
import io
import json
import os
import sys
import tempfile
import time
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.parse import parse_qsl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mapsee_prune_cancelled as PRUNE

FAILS = []


def check(label, got, want):
    ok = got == want
    print(f"{'ok  ' if ok else 'FAIL'} {label}" + ("" if ok else f"   got {got!r}, want {want!r}"))
    if not ok:
        FAILS.append(label)


# --------------------------------------------------------------------------- #
# A fake PostgREST over a list of rows: eq / is / in / gt / gte / lt filters,
# and=(...) with a nested or(...), order, limit and (so the old code can be run
# against it) offset. Every request is kept, so a test can ask what was SENT.
# --------------------------------------------------------------------------- #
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
    return out + [cur] if cur else out


def _ts(v):
    return datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def _val(col, raw):
    if col in ("starts_at", "hidden_at"):
        return _ts(raw)
    if col == "is_private":
        return raw == "true"
    return raw


def _cmp(row, col, op, raw):
    have = row.get(col)
    if op == "is":
        return have is None if raw == "null" else have is (raw == "true")
    if op == "in":
        return str(have) in raw.strip("()").split(",")
    if have is None:
        return False
    have = _val(col, have) if col in ("starts_at", "hidden_at") else have
    want = _val(col, raw)
    return {"eq": have == want, "gt": have > want, "gte": have >= want, "lt": have < want,
            "lte": have <= want}[op]


def _term(row, term):
    if term.startswith("or(") and term.endswith(")"):
        return any(_term(row, t) for t in _split(term[3:-1]))
    if term.startswith("and(") and term.endswith(")"):
        return all(_term(row, t) for t in _split(term[4:-1]))
    col, op, raw = term.split(".", 2)
    return _cmp(row, col, op, raw)


class FakeDB:
    def __init__(self, rows):
        self.rows = {r["id"]: dict(r) for r in rows}
        self.calls = []

    def __call__(self, path, method="GET", body=None, prefer=""):
        self.calls.append((method, path, body, prefer))
        table, _, qs = path.partition("?")
        assert table == "events", table
        filters, select, order, limit, offset = [], None, [], None, 0
        for k, v in parse_qsl(qs, keep_blank_values=True):
            if k == "select":
                select = v.split(",")
            elif k == "order":
                order = [o.split(".") for o in v.split(",")]
            elif k == "limit":
                limit = int(v)
            elif k == "offset":
                offset = int(v)
            elif k == "and":
                filters.append(f"and{v}")
            else:
                filters.append(f"{k}.{v}")
        hit = [r for r in self.rows.values() if all(_term(r, f) for f in filters)]
        for col, _dir in reversed(order):
            hit.sort(key=lambda r: _ts(r[col]) if col == "starts_at" else str(r[col]))
        hit = hit[offset:offset + limit] if limit else hit[offset:]
        if method == "PATCH":
            for r in hit:
                r.update(body)
            if "return=representation" not in prefer:
                return None
        return [{c: r.get(c) for c in select} if select else dict(r) for r in hit]


NOW = time.time()


def at(days, frac=0.0):
    """A starts_at the way PostgREST writes it, `days` from now (whole second)."""
    dt = datetime.fromtimestamp(int(NOW) + days * 86400, timezone.utc) + timedelta(seconds=frac)
    return dt.isoformat()


def uid(n):
    return str(uuid.UUID(int=n))


def row(n, days, url=None, frac=0.0, **kw):
    r = {"id": uid(n), "title": f"row {n}", "starts_at": at(days, frac), "external_source": "mapsee",
         "is_private": False, "hidden_at": None, "claimed_by": None, "claimed_at": None,
         "description": f"Blurb.\n\nTickets / info: {url}" if url else "Blurb."}
    r.update(kw)
    return r


def put(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def collected_ids(rows_by_url):
    return sorted(r["id"] for rows in rows_by_url.values() for r in rows)


# --------------------------------------------------------------------------- #
print("collect: a keyset cursor, never an OFFSET, and nothing lost at a page boundary")
# Seven rows at ONE instant, then two at the same second plus 0.25 s (PostgREST
# writes the fraction, and the cursor must keep it), on a page size of 3: two
# page boundaries fall inside the instant. Window 2 holds four more.
rows = ([row(n, 1, f"https://x.test/e/{n}") for n in range(10, 17)]
        + [row(n, 1, f"https://x.test/e/{n}", frac=0.25) for n in (20, 21)]
        + [row(30, 1.5, "https://x.test/e/30")]
        + [row(n, 2 + n % 10 / 5, f"https://x.test/e/{n}") for n in (40, 41, 42, 43)])
eligible = sorted(r["id"] for r in rows)
rows += [row(50, 5, "https://x.test/e/50"),                       # beyond --days 4
         row(51, -0.2, "https://x.test/e/51"),                    # already started
         row(52, 1, "https://x.test/e/52", hidden_at=at(-3)),     # hidden: never listed
         row(53, 1, "https://x.test/e/53", external_source=None), # a community event
         row(54, 1, "https://x.test/e/54", is_private=True),
         row(55, 1.2, "https://x.test/e/55", claimed_by=uid(9001)), # listed, then skipped
         row(56, 1.3)]                                              # listed, nothing to probe
db = FakeDB(rows)
with patch.object(PRUNE, "sb", db), patch.object(PRUNE, "PAGE", 3):
    scanned, by_url, skipped = PRUNE.collect(argparse.Namespace(days=4, back=0, max_pages=90))
got = collected_ids(by_url)
check("every eligible row is collected exactly once across two boundaries inside one instant",
      got, eligible)
check("...and nothing else (started, beyond the horizon, hidden, community, private, claimed)",
      sorted(set(got) - set(eligible)), [])
check("scanned counts the claimed row and the row with no link as read", scanned, len(eligible) + 2)
check("no window was skipped", skipped, [])
check("discard the blurb after grouping ordinary links",
      any("description" in r for group in by_url.values() for r in group), False)
check("collect leaves the display titles out of bulk pages",
      any("title" in r for group in by_url.values() for r in group), False)
meetup_link = "https://WWW.Meetup.com/en-US/club/events/123/"
original = row(57, 1, meetup_link)
PRUNE._group_row(by_url, dict(original))
check("a localized Meetup URL keeps the full description for the edit guard",
      by_url[meetup_link], [original])
listing = [p for m, p, _b, _pr in db.calls if m == "GET"]
check("no request carries offset=", [p for p in listing if "offset=" in p], [])
check("no request carries count=", [p for p in listing if "count=" in p], [])
check("every request orders starts_at, id and carries the three filters",
      all("order=starts_at.asc,id.asc" in p and PRUNE.LISTED in p for p in listing), True)
check("a cursor page names the last row's instant with its fraction (.250000Z), '+' never bare",
      any("or(starts_at.gt." in p and "250000Z" in p for p in listing) and not any("+" in p for p in listing),
      True)


class _Stuck(FakeDB):
    """A server that ignores the cursor: the same full page every time (and,
    so a missing guard fails here instead of hanging the gate, an error from
    the 10th request on)."""
    def __call__(self, path, method="GET", body=None, prefer=""):
        self.calls.append((method, path, body, prefer))
        if len(self.calls) >= 10:
            raise RuntimeError("still asking")
        return [dict(r) for r in list(self.rows.values())[:3]]


stuck = _Stuck([row(n, 1, f"https://x.test/e/{n}") for n in range(60, 66)])
with patch.object(PRUNE, "sb", stuck), patch.object(PRUNE, "PAGE", 3), \
        contextlib.redirect_stderr(io.StringIO()):
    _, _, skipped = PRUNE.collect(argparse.Namespace(days=2, back=0, max_pages=90))
check("a page that does not move the cursor is a skipped window, not an endless loop",
      (len(stuck.calls) <= 3, len(skipped)), (True, 1))


# --------------------------------------------------------------------------- #
print()
print("the URL index: key, build, load")
check("scheme and host fold, the fragment goes, path case and query stay",
      PRUNE._url_key(" HTTPS://Leisure.TEST/Tenby-Centre?a=B#today "), "https://leisure.test/Tenby-Centre?a=B")
check("a path differing only in case is a different listing",
      PRUNE._url_key("https://leisure.test/tenby-centre") == PRUNE._url_key("https://leisure.test/Tenby-Centre"),
      False)

A = "https://leisure.test/Tenby-Centre"          # a timetable: one page, many sessions
A2 = "HTTPS://LEISURE.TEST/Tenby-Centre#today"   # the same request, spelled differently
F = "https://pool.test/timetable"                # live
H = "https://blocked.test/e/1"                   # answers 403
R = "https://refuses.test/e/1"                   # robots.txt says no
E = "https://later.test/e/1"
TIX = [f"https://tix.test/e/{i}" for i in range(5)]   # five dead at once: a refusing host

sweep_rows = [
    row(100, 0.5, A), row(101, 3, A), row(102, 30, A2), row(103, 100, A),
    row(104, 60, A), row(105, 45, A), row(106, 50, A), row(108, 70, A),
    row(107, 80, A, claimed_by=uid(9002)),       # claimed at sweep time: never indexed
    row(110, 3, "https://single.test/e/1"),        # one row: nothing a nearer row could bring in
    row(120, 15, "https://far.test/e/1"), row(121, 20, "https://far.test/e/1"),  # beyond reach
    row(130, 0.5, "https://near.test/e/1"), row(131, 1.5, "https://near.test/e/1"),  # all near
    row(140, 9, E), row(141, 40, E),
    row(150, 0.5, F), row(151, 20, F),
    row(160, 0.5, H), row(161, 20, H),
    row(170, 0.5, R), row(171, 20, R),
] + [row(180 + i, 0.5, u) for i, u in enumerate(TIX)] + [row(190 + i, 20, u) for i, u in enumerate(TIX)]

doc = PRUNE.build_url_index({u: [r for r in sweep_rows if r["description"].endswith(u) and not r["claimed_by"]]
                             for u in {r["description"].split(": ", 1)[1] for r in sweep_rows}}, NOW)
check("the near row is left out, the far rows of both spellings share one entry",
      doc["urls"].get(PRUNE._url_key(A)), sorted(uid(n) for n in (101, 102, 103, 104, 105, 106, 108)))
check("one row, every row beyond reach, or every row near: no entry",
      [k for k in doc["urls"] if any(h in k for h in ("single.test", "far.test", "near.test"))], [])
check("a listing whose soonest row is 9 days out is reachable and keeps both ids",
      doc["urls"].get(E), [uid(140), uid(141)])

CAL = "https://library.test/events"            # a calendar's own page, linked by every row it lists
cal = {CAL: [row(2000 + k, 0.5 + k * 0.3) for k in range(PRUNE.URL_INDEX_MAX_FAR + 8)]}
big = PRUNE.build_url_index({**cal, "https://one.test/e": [row(3000, 1), row(3001, 9)]}, NOW)
check(f"a listing with more than {PRUNE.URL_INDEX_MAX_FAR} far rows is a calendar's page: left out, and counted",
      (CAL in big["urls"], big["left_out"]["listings"], big["left_out"]["rows"] > PRUNE.URL_INDEX_MAX_FAR,
       "https://one.test/e" in big["urls"]), (False, 1, True, True))
over = {k: [uid(4000 + j) for j in range(PRUNE.URL_INDEX_MAX_FAR + 1)] for k in ("https://cal.test/x",)}

VERDICTS = {A: "gone", A2: "gone", F: "live", H: "unknown", R: "robots", "https://near.test/e/1": "live",
            **{u: "gone" for u in TIX}}


class _Robots:
    def __init__(self, *a, **k):
        pass

    def check(self, url):
        return {"allowed": True, "crawl_delay": None}


def run(db, *argv, verdicts=VERDICTS, probe=None):
    """main() with the database, the probe and robots.txt faked -> (exit, stdout)."""
    out = io.StringIO()
    with patch.object(PRUNE, "sb", db), patch.object(PRUNE, "SUPABASE_URL", "https://db.test"), \
            patch.object(PRUNE, "SERVICE_KEY", "k"), patch.object(PRUNE.robots_txt, "Robots", _Robots), \
            patch.object(PRUNE, "cancellation_verdict", probe or (lambda u, robots=None, **k: verdicts.get(u, "live"))), \
            patch.object(sys, "argv", ["mapsee_prune_cancelled.py", "--delay", "0", *argv]), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = PRUNE.main()
    return code, out.getvalue()


# Use the real probe, collect and write. One public page names exactly one
# occurrence, even when a second stored row shares its ticket URL.
page_url = "https://www.meetup.com/a-group/events/316949185/"
match = row(901, 1, page_url)
later = row(902, 1, page_url, frac=0.25)
page_event = {"@type": "LiteraryEvent", "eventStatus": "https://schema.org/EventCancelled",
              "startDate": match["starts_at"], "url": page_url}
page_bytes = ('<script type="application/ld+json">' + json.dumps(page_event) + '</script>').encode()


def page_run(database, *args, body=page_bytes, encoding="identity", size=None):
    with patch.object(PRUNE.urllib.request, "urlopen") as fetch:
        response = fetch.return_value.__enter__.return_value
        response.headers = {"content-type": "text/html", "Content-Encoding": encoding,
                            "Content-Length": str(len(body) if size is None else size)}
        response.geturl.return_value = page_url
        response.read.side_effect = lambda count: body[:count]
        result = run(database, "--days", "2", *args, probe=PRUNE.cancellation_verdict)
        check("the whole run fetches the shared listing once", fetch.call_count, 1)
        check("the page request accepts gzip", fetch.call_args.args[0].get_header("Accept-encoding"), "gzip")
        return result


db = FakeDB([match, later])
page_run(db)
check("report mode makes no cancellation or hide writes", [c for c in db.calls if c[0] == "PATCH"], [])
code, _ = page_run(db, "--apply")
marked = db.rows[match["id"]]
check("one matching occurrence gets all three identical stamps",
      (code, bool(marked["cancelled_at"]), marked["cancelled_at"] == marked["hidden_at"] == marked["page_cancelled_at"]),
      (0, True, True))
check("another start on that URL stays visible",
      (db.rows[later["id"]]["hidden_at"], db.rows[later["id"]].get("cancelled_at")), (None, None))

packed_page = gzip.compress(page_bytes)
gzdb = FakeDB([match, later])
code, trace = page_run(gzdb, "--apply", body=packed_page, encoding="GZip")
check("report publisher bytes separately from database traffic",
      f"Publisher pages read: 1 (1 gzip), {len(packed_page)} body bytes on the wire, "
      f"{len(page_bytes)} bytes scanned" in trace, True)
check("the same occurrence on a compressed page receives the cancellation",
      (bool(gzdb.rows[match["id"]].get("page_cancelled_at")), gzdb.rows[later["id"]]["hidden_at"]),
      (True, None))
oversize = page_bytes + b" " * PRUNE.PAGE_BYTES + page_bytes.replace(b"EventCancelled", b"EventScheduled")
for label, payload, encoding, size in (
        ("truncated trailer", packed_page[:-3], "gzip", None),
        ("short transfer", packed_page, "gzip", len(packed_page) + 9),
        ("unsupported encoding", page_bytes, "br", None),
        ("invalid stream", page_bytes, "gzip", None),
        ("truncated calendar", oversize, "identity", None),
        ("compressed truncated calendar", gzip.compress(oversize), "gzip", None)):
    partial = FakeDB([match])
    page_run(partial, "--apply", body=payload, encoding=encoding, size=size)
    check(label + " cannot hide a listing", [c for c in partial.calls if c[0] == "PATCH"], [])

far_match, far_other = row(910, 10, page_url), row(911, 11, page_url)
far_rows = [match, far_match, far_other]
far_event = dict(page_event, startDate=far_match["starts_at"])
far_body = ('<script type="application/ld+json">' + json.dumps(far_event) + '</script>').encode()
with tempfile.TemporaryDirectory() as tmp_index:
    index_path = os.path.join(tmp_index, "index.json")
    PRUNE.write_url_index(index_path, {page_url: far_rows}, NOW)
    db = FakeDB(far_rows)
    code, _ = page_run(db, "--url-index", index_path, "--apply", body=far_body)
    check("only the matching indexed occurrence gets marked; both other dates stay visible",
          (code, bool(db.rows[far_match["id"]].get("page_cancelled_at")),
           db.rows[match["id"]]["hidden_at"], db.rows[far_other["id"]]["hidden_at"]), (0, True, None, None))

for edit in ({"description": "Tickets / info: https://elsewhere.test"}, {"starts_at": at(3)},
             {"claimed_at": at(-1)}, {"is_private": True}, {"hidden_at": at(-1)}):
    db = FakeDB([match])
    def edit_before_write(path, method="GET", body=None, prefer=""):
        if method == "PATCH":
            db.rows[match["id"]].update(edit)
        return db(path, method, body, prefer)
    code, _ = page_run(edit_before_write, "--apply")
    changed = db.rows[match["id"]]
    check(f"a concurrent {next(iter(edit))} edit wins over the page",
          (code, changed.get("cancelled_at"), changed["hidden_at"]), (0, None, edit.get("hidden_at")))

db = FakeDB([match])
def fail_page_write(path, method="GET", body=None, prefer=""):
    if method == "PATCH" and "page_cancelled_at" in body:
        raise RuntimeError("simulated write failure")
    return db(path, method, body, prefer)
code, _ = page_run(fail_page_write, "--apply")
check("a failed cancellation exits nonzero and does not fall back to a plain hide",
      (code, db.rows[match["id"]]["hidden_at"]), (1, None))


tmp = tempfile.mkdtemp()
path = os.path.join(tmp, "prune_url_index.json")
code, out = run(FakeDB(sweep_rows), "--write-url-index", path,
                verdicts={u: "live" for u in VERDICTS})
written = json.load(open(path, encoding="utf-8"))
check("the full sweep writes the file", (code, sorted(written["urls"]) == sorted(doc["urls"])), (0, True))
check("...and says what it weighs", "URL INDEX: wrote 17 far row(s) of 10 listing(s)" in out, True)
check("...stamped now, version 1, cut at 2 days",
      (written["version"], written["near_days"], abs(PRUNE._epoch(written["written_at"]) - NOW) < 120),
      (1, 2, True))

os.remove(path)
try:
    run(FakeDB(sweep_rows), "--write-url-index", path, verdicts=None)   # the probe phase crashes
except Exception:
    pass
check("it is written BEFORE the probing, so a run that dies probing still leaves it to save",
      os.path.exists(path), True)
put(path, json.dumps(written))


# --------------------------------------------------------------------------- #
print()
print("a near run: a listing found off also hides the far rows the index holds")


def week_later():
    """The table a near run finds days after the sweep: the far rows of A have
    moved on in every way a row can."""
    rows = [dict(r) for r in sweep_rows]
    by = {r["id"]: r for r in rows}
    by[uid(102)]["claimed_by"] = uid(9003)                                      # claimed since
    by[uid(103)]["description"] = "Blurb.\n\nTickets / info: https://leisure.test/new-page"  # re-linked
    by[uid(104)]["hidden_at"] = "2026-10-01T00:00:00+00:00"                     # an organizer's take-down
    by[uid(105)]["claimed_at"] = at(-1)                                         # claimer's profile deleted
    del by[uid(106)]                                                            # deleted
    by[uid(108)]["starts_at"] = at(-0.1)                                        # moved to a time now past
    return FakeDB(list(by.values()))


db = week_later()
code, out = run(db, "--days", "2", "--url-index", path, "--apply")
hidden = sorted(i for i, r in db.rows.items() if r["hidden_at"] and i != uid(104))
check("the dead listing's near row and its one still-qualifying far row are hidden, nothing else",
      hidden, [uid(100), uid(101)])
check("...with one stamp", len({db.rows[i]["hidden_at"] for i in hidden}), 1)
check("'far rows hidden from the URL index' is counted", "far rows hidden from the URL index: 1" in out, True)
check("a row claimed since the sweep is skipped", db.rows[uid(102)]["hidden_at"], None)
check("a row whose claimer deleted their profile (claimed_at only) is skipped", db.rows[uid(105)]["hidden_at"], None)
check("a row re-linked since the sweep is not condemned by its old link", db.rows[uid(103)]["hidden_at"], None)
check("a row that has started since (moved earlier) is left, like the collect leaves it",
      db.rows[uid(108)]["hidden_at"], None)
check("an organizer's take-down keeps its own stamp", db.rows[uid(104)]["hidden_at"], "2026-10-01T00:00:00+00:00")
check("a live listing hides nothing, near or far", (db.rows[uid(150)]["hidden_at"], db.rows[uid(151)]["hidden_at"]),
      (None, None))
check("a 403 hides nothing, near or far", (db.rows[uid(160)]["hidden_at"], db.rows[uid(161)]["hidden_at"]),
      (None, None))
check("robots.txt refusing hides nothing, near or far",
      (db.rows[uid(170)]["hidden_at"], db.rows[uid(171)]["hidden_at"]), (None, None))
check("a host answering dead wholesale hides nothing, near or far",
      [i for i in [*range(180, 185), *range(190, 195)] if db.rows[uid(i)]["hidden_at"]], [])
patches = [p for m, p, _b, _pr in db.calls if m == "PATCH"]
check("every hide carries the collect's filters and both claimed columns",
      bool(patches) and all(PRUNE.LISTED in p and "claimed_by=is.null" in p and "claimed_at=is.null" in p
                            for p in patches), True)
lookups = [p for m, p, _b, _pr in db.calls if m == "GET" and "select=id,title&" in p]
check("one small sample lookup keeps titles in the report",
      len(lookups) == 1 and PRUNE.LISTED + PRUNE.UNCLAIMED in lookups[0] and "row 100" in out, True)
reads = [p for m, p, _b, _pr in db.calls if m == "GET" and "id=in." in p and p not in lookups]
check("the far ids are read back first, under the same filters, not yet started",
      bool(reads) and all(PRUNE.LISTED in p and "starts_at=gte." in p for p in reads), True)
with patch.object(PRUNE, "sb") as empty_lookup:
    check("nothing affected costs no title lookup", (PRUNE.report_titles([]), empty_lookup.called), ({}, False))


def no_titles(path, method="GET", body=None, prefer=""):
    if "select=id,title&" in path:
        raise TimeoutError("report unavailable")
    return sample_db(path, method, body, prefer)


sample_db = FakeDB([row(i, 1, A) for i in range(31)])
code_sample, report = run(no_titles, "--days", "2", "--apply")
check("missing titles fall back to IDs without losing hides outside the sample",
      (code_sample, uid(0) in report, uid(30) in report,
       sum(bool(r["hidden_at"]) for r in sample_db.rows.values())), (0, True, False, 31))
check("the near run leaves the file as it found it", json.load(open(path, encoding="utf-8")), written)

print()
print("...and without a usable index the run is the run it was before")
base = week_later()
run(base, "--days", "2", "--apply")
before = sorted(i for i, r in base.rows.items() if r["hidden_at"] and i != uid(104))
check("no --url-index: only the near row", before, [uid(100)])
stale = dict(written, written_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - 9 * 86400)))
for k, (label, content, says) in enumerate((
        ("a missing file", None, "URL INDEX: none at"),
        ("a corrupt file", "{not json", "URL INDEX: unreadable"),
        ("a file nine days old", json.dumps(stale), "older than 8"),
        ("another version", json.dumps(dict(written, version=2)), "not version 1"))):
    p = os.path.join(tmp, f"case-{k}.json")
    if content is not None:
        put(p, content)
    db = week_later()
    code, out = run(db, "--days", "2", "--url-index", p, "--apply")
    check(f"{label}: the same hides as no index, said aloud",
          (code, sorted(i for i, r in db.rows.items() if r["hidden_at"] and i != uid(104)), says in out,
           "far rows hidden from the URL index: 0" in out), (0, before, True, True))

ids, note = PRUNE.load_url_index(path, NOW)
check("a fresh file loads every entry", sum(len(v) for v in ids.values()), written["rows"])
odd = dict(written, urls={PRUNE._url_key(A): [uid(101), "1),hidden_at.is.null,id.in.(x"]})
put(os.path.join(tmp, "odd.json"), json.dumps(odd))
check("an id that is not a uuid never reaches a filter",
      PRUNE.load_url_index(os.path.join(tmp, "odd.json"), NOW)[0], {PRUNE._url_key(A): [uid(101)]})
put(os.path.join(tmp, "over.json"), json.dumps(dict(written, urls={**written["urls"], **over})))
check("...and an entry over the cap is dropped on load, whoever wrote it",
      "https://cal.test/x" in PRUNE.load_url_index(os.path.join(tmp, "over.json"), NOW)[0], False)
future = dict(written, written_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW + 86400)))
put(os.path.join(tmp, "future.json"), json.dumps(future))
check("a file stamped tomorrow is not believed", PRUNE.load_url_index(os.path.join(tmp, "future.json"), NOW)[0], {})

try:
    with contextlib.redirect_stderr(io.StringIO()):
        run(FakeDB([]), "--url-index", path, "--write-url-index", path)
    both = "accepted"
except SystemExit as e:
    both = e.code
check("one run never both reads and writes the file", both, 2)

db = week_later()
code, out = run(db, "--days", "2", "--url-index", path)
check("a dry run writes nothing and says what the index would add",
      ([m for m, *_ in db.calls if m == "PATCH"], "far rows the URL index would hide: 1" in out), ([], True))

# --------------------------------------------------------------------------- #
# The REAL sb(), with only urlopen stubbed: it asks for gzip, decodes what the
# server says it compressed, reads a plain answer as before, and counts bytes.
# --------------------------------------------------------------------------- #


class _Answer:
    def __init__(self, body, headers):
        self._body, self.headers = body, headers

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


page = json.dumps([row(n, 1, url=f"https://cal.test/{n}") for n in range(500)]).encode()
packed = gzip.compress(page)
sent = []


def _gz_server(req, timeout=None):
    sent.append(req)
    return _Answer(packed, {"Content-Encoding": "gzip"})


def _plain_server(req, timeout=None):
    sent.append(req)
    return _Answer(page, {})


with patch.object(PRUNE, "SUPABASE_URL", "https://db.test"), patch.object(PRUNE, "SERVICE_KEY", "k"), \
        patch.object(PRUNE, "REST_TALLY", {}):
    with patch.object(PRUNE.urllib.request, "urlopen", _gz_server):
        got = PRUNE.sb("events?select=id,title,description,claimed_by,starts_at&limit=500")
    check("sb() asks our database for gzip", sent[-1].get_header("Accept-encoding"), "gzip")
    check("...and a gzip page decodes to the same 500 rows", got, json.loads(page))
    with patch.object(PRUNE.urllib.request, "urlopen", _plain_server):
        got = PRUNE.sb("events?select=id&limit=500")
    check("a server that ignores the header is read exactly as before", got, json.loads(page))
    check("the run's tally: 2 requests, one compressed, wire bytes against decoded",
          dict(PRUNE.REST_TALLY),
          {"requests": 2, "wire": len(packed) + len(page), "decoded": 2 * len(page), "gzipped": 1})
    check("a 500-row page of the collect's columns is under a third of its size on the wire",
          len(packed) * 3 < len(page), True)
    with patch.object(PRUNE.urllib.request, "urlopen", lambda req, timeout=None: _Answer(b"", {})):
        check("an empty body (return=minimal) is still None", PRUNE.sb("events?id=in.(x)", "PATCH", {"a": 1}), None)

db = week_later()
code, out = run(db, "--days", "2")
check("every run prints what its reads cost on the wire", "REST: " in out and "on the wire" in out, True)

print()
if FAILS:
    print(f"{len(FAILS)} FAILED: " + "; ".join(FAILS))
    sys.exit(1)
print("all prune collect and URL index checks passed")
