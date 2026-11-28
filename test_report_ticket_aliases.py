#!/usr/bin/env python3
"""Offline checks for the opt-in ticket title report."""
from collections import Counter
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

import mapsee_dedupe_events as dedupe
import mapsee_report_ticket_aliases as report
from mapsee_supabase_sync import ALSO_ON_MARK, canonical_link, with_also_on

counts = Counter()


def check(label, condition):
    counts[bool(condition)] += 1
    print(f"  {'ok  ' if condition else 'FAIL'} {label}")


class FakeRead:
    def __init__(self, rows):
        self.rows = rows
        self.urls = []

    def get(self, url, **_):
        self.urls.append(url)
        rows = [r for r in self.rows if not r.get("is_private") or "&is_private=is.false" not in url]
        if "select=id,description" in url:
            rows = [{"id": r["id"], "description": r["description"]} for r in rows]
        return SimpleNamespace(status_code=200, json=lambda: rows)


def row(id_, title, place_name, url, **fields):
    description = f"Tickets / info: {url}"
    return {"id": id_, "title": title, "place_name": place_name, "description": description,
            "link": canonical_link(description), **fields}


def main():
    start = "2026-10-14T00:00:00+00:00"
    now = datetime.fromisoformat(start)
    common = dict(starts_at=start, ends_at="2026-10-14T03:00:00+00:00", lat=40.75, lon=-73.98)
    short = row("9930d27b-ac65-42e1-a927-be7fc6d553ea", "Northbound Players", "Foundry Theatre - NY",
                "https://www.ticketmaster.com/event/Z7r9jZ9B1234", **common)
    long = row("a02bd6ba-e9ec-4386-9cb0-7769ed96f13d", "Northbound Players: 260", "Foundry Theatre",
               "https://www.ticketmaster.com/northbound-players-260-new-york-new-york-10-13-2026/event/"
               "Z1r9uZruZqGZ1AvZa_6", **common)
    seller_url = "https://seatgeek.com/northbound-players-260-tickets/broadway/2026-10-13-8-pm/12345678"
    short["description"] = with_also_on(short["description"], ALSO_ON_MARK + "SeatGeek: " + seller_url)
    reason = dedupe.why_not(short, long, {})
    check("production declines the numeric-title Ticketmaster pair", reason == "same slot, one publisher, titles")
    with patch.object(report, "_tz_for", return_value=timezone(timedelta(hours=-4))):
        check("seller evidence follows the venue date across UTC midnight",
              report.alias_evidence(short, long, reason) == (seller_url, "corroborated"))
        for label, first, second in [
            ("seller evidence only on the full title", {"description": None}, {"description": short["description"]}),
            ("a different seller date", {"description": short["description"].replace("-10-13-", "-10-14-")}, {}),
            ("a different seller time", {"description": short["description"].replace("-8-pm", "-9-pm")}, {}),
            ("a different seller edition", {"description": short["description"].replace("260-tickets", "261-tickets")}, {}),
            ("a lookalike seller host", {"description": short["description"].replace("seatgeek.com/", "seatgeek.com.example/")}, {}),
            ("a different box office date", {}, {"link": long["link"].replace("-10-13-", "-10-14-")}),
            ("a different venue room", {}, {"place_name": "Foundry Theatre Annex"}),
            ("a different finish time", {}, {"ends_at": "2026-10-14T03:30:00+00:00"}),
        ]:
            check(f"report declines {label}", report.alias_evidence(short | first, long | second, reason)[0] is None)
        check("report respects the booking-session guard",
              report.alias_evidence(short, long, "same slot, a booking platform's two sessions")[0] is None)
        check("two numbered editions at one venue and time stay separate",
              report.alias_evidence(long, long | {"title": "Northbound Players: 261"}, reason)[0] is None)
        fake = FakeRead([short, long, long | {"id": "private", "is_private": True}])
        db = dedupe.Db("https://db.example", "unused-key", fake)
        result = report.audit(db, now, 1, lambda: False)
    check("report counts one corroborated pair and excludes a private twin",
          result["totals"]["rows"] == 2 and result["totals"]["corroborated"] == 1
          and result["reviews"][0]["seatgeek_url"] == seller_url)
    check("report sends only GETs scoped to public imports",
          db.calls == {"GET": 2} and all("external_source=eq.mapsee" in url and "is_private=is.false" in url
                                        for url in fake.urls))
    fake = FakeRead([short, long])
    db = dedupe.Db("https://db.example", "unused-key", fake)
    result = report.audit(db, now, 1, lambda: bool(fake.urls))
    check("report stops before a description read when the budget expires",
          len(fake.urls) == 1 and result["windows"][0].get("description_issue") == "budget"
          and result["totals"]["incomplete_windows"] == 1 and not result["reviews"])
    with redirect_stderr(StringIO()) as err:
        try:
            report.main(["--apply"])
        except SystemExit as exc:
            check("report rejects --apply before connecting", exc.code == 2 and "--apply" in err.getvalue())
        else:
            check("report rejects --apply before connecting", False)
    print(f"\n{counts[True]} passed, {counts[False]} failed")
    return int(bool(counts[False]))


if __name__ == "__main__":
    raise SystemExit(main())
