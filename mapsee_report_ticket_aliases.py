#!/usr/bin/env python3
"""Report possible Ticketmaster title aliases among upcoming Mapsee listings.

This experiment reads public imported rows through the deduper's listing and
candidate selection. Its results are for manual review and never reach its
planner or writer. Set SUPABASE_URL and SUPABASE_ANON_KEY (or the existing
SUPABASE_SERVICE_ROLE_KEY) and run with --report to keep the evidence as JSON.
"""
import argparse
from collections import Counter
from datetime import timedelta
import json
import os
from pathlib import Path
import re
from types import SimpleNamespace
from urllib.parse import urlsplit

import requests

import mapsee_dedupe_events as dedupe
from mapsee_supabase_sync import (
    ALSO_ON_MARK, _ident_words, _tz_for, canonical_link, link_url, read_also_on, seller_key,
)

NUMERIC_SUBTITLE = re.compile(r"([^:]+):\s*([0-9]+)")
TM_ID = r"(?=[a-z0-9_-]*[0-9])(?=[a-z0-9_-]*[a-z])[a-z0-9_-]{8,}"
TM_SHORT = re.compile(rf"ticketmaster\.com/event/({TM_ID})")
TM_LONG = re.compile(rf"ticketmaster\.com/([a-z0-9-]+)/event/({TM_ID})")
VENUE_REGION = re.compile(r"\s+-\s+[A-Z]{2}$")
SG_DETAIL = re.compile(
    r"/([a-z0-9-]+)-tickets/[^/]+/"
    r"([0-9]{4}-[0-9]{2}-[0-9]{2})-([0-9]{1,2})(?:-([0-9]{2}))?-(am|pm)/[0-9]+/?"
)


def _venue(row):
    return _ident_words(VENUE_REGION.sub("", (row.get("place_name") or "").strip()))


def _exact_slot(a, b):
    return (a.get("lat") is not None and a.get("lon") is not None
            and a["lat"] == b.get("lat") and a["lon"] == b.get("lon")
            and a["starts_at"] == b["starts_at"] and a["ends_at"] == b["ends_at"])


def _seat_geek_occurrence(description, title_slug, local):
    line = read_also_on(description)
    if not line:
        return None
    for seller in line.removeprefix(ALSO_ON_MARK).split("  ·  "):
        label, sep, url = seller.partition(": ")
        if not sep or label != "SeatGeek":
            continue
        try:
            parts = urlsplit(url)
        except ValueError:
            continue
        if parts.scheme != "https" or parts.netloc not in {"seatgeek.com", "www.seatgeek.com"}:
            continue
        match = SG_DETAIL.fullmatch(parts.path)
        if not match or match[1] != title_slug or match[2] != local.date().isoformat():
            continue
        hour, minute = int(match[3]), int(match[4] or "0")
        listed_hour = hour % 12 + (12 if match[5] == "pm" else 0)
        if 1 <= hour <= 12 and listed_hour == local.hour and minute == local.minute:
            return url
    return None


def alias_evidence(short, long, reason):
    """Return (evidence URL, result) for a short title beside a numeric subtitle."""
    if reason != "same slot, one publisher, titles":
        return None, "existing rule or guard"
    subtitle = NUMERIC_SUBTITLE.fullmatch(long["title"])
    if not subtitle or _ident_words(short["title"]) != _ident_words(subtitle[1]):
        return None, "different titles"
    venue = _venue(short)
    if (not _exact_slot(short, long) or not 0 < dedupe.hours(short) < dedupe.ALL_DAY_MIN_H
            or not venue or venue != _venue(long)):
        return None, "different slot or venue"
    short_link = TM_SHORT.fullmatch((short.get("link") or "").partition("?")[0])
    long_link = TM_LONG.fullmatch((long.get("link") or "").partition("?")[0])
    if not short_link or not long_link or short_link[1] == long_link[2]:
        return None, "different Ticketmaster link shape"
    zone = _tz_for(short["lat"], short["lon"])
    if zone is None:
        return None, "venue timezone unavailable"
    local = dedupe.utc(short["starts_at"]).astimezone(zone)
    slug = _ident_words(long["title"]).replace(" ", "-")
    if not long_link[1].startswith(slug + "-") or not long_link[1].endswith(local.strftime("-%m-%d-%Y")):
        return None, "Ticketmaster title or date differs"
    evidence = _seat_geek_occurrence(short.get("description"), slug, local)
    return (evidence, "corroborated") if evidence else (None, "no matching SeatGeek link on short title")


def _read_descriptions(db, ids, budget):
    descriptions = {}
    for chunk in dedupe._chunks(ids):
        if budget():
            return descriptions, "budget"
        resp = db.get(f"{db.base}{dedupe.LIVE}&select=id,description&id=in.({','.join(chunk)})", tries=1)
        if not dedupe._ok(resp):
            return descriptions, "read failed"
        descriptions.update((row["id"], row["description"]) for row in resp.json())
    return descriptions, None


def audit(db, now, days, budget):
    """Count incremental title evidence and show which dates were fully read."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    totals = Counter()
    windows, review = [], []
    for offset in range(days):
        lo = midnight + timedelta(days=offset)
        rows, missed, pages = dedupe.list_window(db, lo, lo + timedelta(days=1), now, budget)
        pairs = dedupe.candidate_pairs(rows)
        by_id = {row["id"]: row for row in rows}
        exact = [(x, y) for x, y in pairs if by_id[x]["title"] != by_id[y]["title"]
                 and _exact_slot(by_id[x], by_id[y]) and not dedupe.two_venues(by_id[x], by_id[y])]
        window = {"day": lo.date().isoformat(), "rows": len(rows), "pairs": len(pairs), "pages": pages,
                  "missed": missed, "missing_descriptions": 0}
        windows.append(window)
        totals.update(rows=len(rows), candidate_pairs=len(pairs), listing_pages=pages)
        ids = {i for pair in exact for i in pair}
        descriptions, description_issue = _read_descriptions(db, ids, budget)
        if description_issue:
            window["description_issue"] = description_issue
            continue
        window["missing_descriptions"] = len(ids - descriptions.keys())
        for i, description in descriptions.items():
            by_id[i].update(description=description, link=canonical_link(description))
        for x, y in exact:
            if x not in descriptions or y not in descriptions:
                continue
            short, long = sorted((by_id[x], by_id[y]), key=lambda row: len(row["title"]))
            _, reason = dedupe._decide(short, long, {})
            if reason in {"same slot, a booking platform's two sessions", "same slot, two levels"}:
                totals["booking_or_level_guard_pairs"] += 1
            if any(seller_key(row.get("link")) != "ticketmaster" for row in (short, long)):
                continue
            totals["ticketmaster_pairs"] += 1
            short_words, long_words = (set(_ident_words(r["title"]).split()) for r in (short, long))
            if not short_words < long_words or not all(w.isdigit() for w in long_words - short_words):
                continue
            evidence, verdict = alias_evidence(short, long, reason)
            totals.update(numeric_title_pairs=1, corroborated=int(bool(evidence)))
            review.append({
                "ids": [short["id"], long["id"]], "titles": [short["title"], long["title"]],
                "starts_at": short["starts_at"], "venue": long["place_name"],
                "ticketmaster_urls": [link_url(row["description"]) for row in (short, long)],
                "existing_reason": reason, "verdict": verdict, "seatgeek_url": evidence,
            })
    totals["incomplete_windows"] = sum(bool(w["missed"] or w["missing_descriptions"] or w.get("description_issue"))
                                       for w in windows)
    return {"as_of": now.isoformat(), "totals": dict(totals), "windows": windows,
            "reviews": review, "requests": dict(db.calls)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=14, help="Number of UTC dates including today.")
    parser.add_argument("--max-seconds", type=int, default=1200, help="Time budget in seconds for starting reads.")
    parser.add_argument("--report", type=Path, help="Optional path for the complete JSON evidence.")
    args = parser.parse_args(argv)
    if args.days < 1 or args.max_seconds < 1:
        parser.error("--days and --max-seconds must be positive.")
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_ANON_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not (url and key):
        parser.error("Set SUPABASE_URL and SUPABASE_ANON_KEY or SUPABASE_SERVICE_ROLE_KEY.")
    with requests.Session() as session:
        db = dedupe.Db(url, key, SimpleNamespace(get=session.get))
        started = dedupe._clock()
        report = audit(db, dedupe._now(), args.days, lambda: dedupe._clock() - started > args.max_seconds)
    output = json.dumps(report, indent=2, default=str)
    if args.report:
        args.report.write_text(output + "\n", encoding="utf-8")
        print(f"Report saved to {args.report}")
    print(json.dumps(report["totals"], indent=2) if args.report else output)
    return int(bool(report["totals"]["incomplete_windows"]))


if __name__ == "__main__":
    raise SystemExit(main())
