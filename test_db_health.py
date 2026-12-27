#!/usr/bin/env python3
"""The database verdict, from the Worker's probe heartbeat. No network.

    python test_db_health.py
"""
import sys
from datetime import datetime, timedelta, timezone

import mapsee_db_health as h

FAILS = 0


def check(label, cond, detail=""):
    global FAILS
    print(f"{'ok  ' if cond else 'FAIL'}  {label}" + ("" if cond else f"   {detail!r}"))
    if not cond:
        FAILS += 1


NOW = datetime(2026, 10, 19, 16, 0, tzinfo=timezone.utc)


def probe(minutes_ago, **payload):
    base = {"ok": True, "ms": 310, "db_ms": 300, "slow": False, "status": 200, "skipped": False}
    base.update(payload)
    return {"kind": h.PROBE_KIND, "payload": base, "computed_at": (NOW - timedelta(minutes=minutes_ago)).isoformat()}


ROLLER = {"kind": h.ROLLER_KIND, "computed_at": (NOW - timedelta(minutes=3)).isoformat(),
          "payload": {"ok": True, "moved": 13404, "stopped": "budget", "lag_listed_min": 0, "error": None}}

v = h.verdict([probe(2, component="events", component_status=200, component_ms=48, cheap_db_ms=23), ROLLER], NOW)
check("a fresh, fast probe is ok, exit 0", v["state"] == "ok" and v["exit"] == 0, v)
check("...and the report carries the total latency, both component timings and the roller's state",
      "300 ms" in v["lines"][0] and "follow_links` check took 23 ms" in v["lines"][1]
      and "`events` check answered in 48 ms" in v["lines"][2] and "moved 13404" in v["lines"][3], v["lines"])

v = h.verdict([probe(3, ok=False, error="database probe: HTTP 503: {\"code\":\"PGRST002\"} after 59193 ms")], NOW)
check("a failed probe is down, exit 1, with the Worker's reason", v["state"] == "down" and v["exit"] == 1 and "PGRST002" in v["lines"][0], v)
check("...and points at the diagnosis file", any("DIAGNOSE_UNHEALTHY.sql" in line for line in v["lines"]), v["lines"])

for component in ("events", "people"):
    v = h.verdict([probe(1, ok=False, component=component, component_status=503,
                         component_ms=5000, cheap_db_ms=35, error=f"database probe {component}: HTTP 503")], NOW)
    report = " ".join(v["lines"])
    check(f"a failed {component} functional check remains unhealthy with exit 1",
          v["state"] == "component_failed" and v["exit"] == 1, v)
    check(f"a failed {component} check reports the answered cheap probe and does not claim total DB failure",
          "follow_links` check took 35 ms (HTTP 200)" in report
          and f"functional `{component}` check failed in 5000 ms (HTTP 503)" in report
          and f"Inspect the `{component}` query" in report
          and "every door's database is not answering" not in report, report)

v = h.verdict([probe(1, db_ms=4120, slow=True, component="people", component_status=200,
                     component_ms=2210, cheap_db_ms=1910)], NOW)
check("a slow probe is slow, exit 1, with the latency", v["state"] == "slow" and v["exit"] == 1 and "4120 ms" in v["lines"][0], v)
check("...with both measured component timings", "follow_links` check took 1910 ms" in v["lines"][1]
      and "`people` check answered in 2210 ms" in v["lines"][2], v["lines"])

v = h.verdict([probe(45, component="events", component_status=200, component_ms=45, cheap_db_ms=12)], NOW)
check("a probe 45 minutes old is stale, exit 2: the alarm is off, not the database down",
      v["state"] == "stale" and v["exit"] == 2 and "45 min ago" in v["lines"][0], v)
check("...and a stale heartbeat still shows its last component timings",
      any("follow_links` check took 12 ms" in line for line in v["lines"])
      and any("`events` check answered in 45 ms" in line for line in v["lines"]), v["lines"])
v = h.verdict([probe(45, ok=False, error="x")], NOW)
check("...even when its last word was a failure (an old failure is not a current one)", v["state"] == "stale", v["state"])
check("...and the age limit is the caller's", h.verdict([probe(45)], NOW, max_age_min=60)["state"] == "ok")
check("the default limit is four missed probes", h.MAX_AGE_MIN_DEFAULT == 20)

v = h.verdict([ROLLER], NOW)
check("no probe row at all is missing, exit 2, naming the Worker task", v["state"] == "missing" and v["exit"] == 2 and "probeDb" in v["lines"][0], v)

v = h.verdict("ReadTimeout", NOW)
check("an unreadable snapshot is down, exit 1",
      v["state"] == "down" and v["exit"] == 1 and "ReadTimeout" in v["lines"][0], v)

v = h.verdict([{"kind": h.PROBE_KIND, "payload": {"ok": True}, "computed_at": "not a time"}], NOW)
check("an unreadable computed_at is stale, not a crash", v["state"] == "stale", v)


# fetch_rows: retries 5xx and transport errors, settles on anything under 500
class R:
    def __init__(self, status, body):
        self.status_code, self._body, self.text = status, body, str(body)

    def json(self):
        if isinstance(self._body, str):
            raise ValueError("not json")
        return self._body


def scripted(script):
    calls = []

    def post(endpoint, headers=None, json=None, timeout=None):
        calls.append(endpoint)
        item = script.pop(0)
        if isinstance(item, type):
            raise item("boom")
        return item
    return post, calls


heartbeats = [ROLLER, probe(2)]
post, calls = scripted([R(503, "down"), ConnectionError, R(200, heartbeats)])
slept = []
rows = h.fetch_rows("https://x.supabase.co/", "k", post=post, sleep=slept.append)
check("a 5xx and a transport error are retried with a widening gap, then the rows come back",
      rows == heartbeats and len(calls) == 3 and slept == [2, 4], (rows, len(calls), slept))
check("every attempt requests only the probe and roller from stats_snapshot_all",
      calls == ["https://x.supabase.co/rest/v1/rpc/stats_snapshot_all?kind=in.(cron:probeDb,cron:roll_recurring)"] * 3,
      calls)
check("the two heartbeats give the same verdict as the complete snapshot",
      h.verdict(rows, NOW) == h.verdict([{"kind": "overview"}, *heartbeats, {"kind": "sources"}], NOW))
post, calls = scripted([R(503, "down"), R(503, "down"), R(503, "still down")])
rows = h.fetch_rows("https://x.supabase.co", "k", post=post, sleep=lambda s: None)
check("three 5xx in a row come back as the reason, not as rows", isinstance(rows, str) and "503" in rows, rows)
post, calls = scripted([R(401, {"message": "bad key"})])
rows = h.fetch_rows("https://x.supabase.co", "k", post=post, sleep=lambda s: None)
check("a 4xx is settled at once: one call, the body in the reason", len(calls) == 1 and "bad key" in rows, (calls, rows))

md = h.render(h.verdict([probe(2)], NOW), NOW)
check("the markdown has a heading, bullets and the state line", md.startswith("### Database: answering") and "_State `ok`" in md, md)

print()
if FAILS:
    print(f"{FAILS} FAILED")
    sys.exit(1)
print("all db-health checks passed")
