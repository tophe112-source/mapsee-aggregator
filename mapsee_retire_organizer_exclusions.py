#!/usr/bin/env python3
"""Report or hide existing imported organizer opt-outs; never delete/cancel.

Run on the authorized aggregator host with its existing server-side environment:
    python mapsee_retire_organizer_exclusions.py
    python mapsee_retire_organizer_exclusions.py --apply
    python mapsee_retire_organizer_exclusions.py  # verify zero remaining
Claimed rows are reported, never mutated. A failed/incomplete read fails closed.
"""
import argparse
import os
from datetime import datetime, timezone
import requests
from mapsee_organizer_exclusions import MEETUP_EXCLUSIONS, excluded_stored_row

PAGE = 200
FIELDS = "id,title,description,source_details,claimed_at,hidden_at"

def candidates(session, endpoint):
    found = {}
    for slug in sorted(MEETUP_EXCLUSIONS):
        # Server predicates only narrow the search. Exact parsed URLs decide.
        # Case-insensitive to cover legacy capitalization.
        filters = [
            ("description", f"ilike.*meetup.com/{slug}/events/*"),
            ("source_details->organizer->>url", f"ilike.*meetup.com/{slug}*"),
        ]
        for field, predicate in filters:
            cursor = None
            while True:
                params = {"external_source": "eq.mapsee", "hidden_at": "is.null",
                          "select": FIELDS, field: predicate, "order": "id.asc",
                          "limit": PAGE}
                if cursor:
                    params["id"] = f"gt.{cursor}"
                response = session.get(endpoint, params=params, timeout=60)
                response.raise_for_status()
                rows = response.json()
                if not isinstance(rows, list):
                    raise ValueError("Unexpected candidate response")
                if not rows:
                    break
                for row in rows:
                    if excluded_stored_row(row):
                        found[row["id"]] = row
                if rows[-1]["id"] == cursor:
                    raise RuntimeError("Candidate pagination stalled")
                cursor = rows[-1]["id"]
                if len(rows) < PAGE:
                    break
    return found

def run(session, endpoint, apply=False):
    rows = candidates(session, endpoint)
    claimed = [r for r in rows.values() if r.get("claimed_at")]
    print(f"Visible exact matches: {len(rows)}; claimed (manual review): {len(claimed)}")
    for rid, row in sorted(rows.items()):
        print(f"  {rid}: {row.get('title')!r}" + (" [claimed]" if row.get("claimed_at") else ""))
    if not apply:
        return 0
    stamp = datetime.now(timezone.utc).isoformat()
    for rid, row in sorted(rows.items()):
        if row.get("claimed_at"):
            continue
        params = {"id": f"eq.{rid}", "external_source": "eq.mapsee",
                  "hidden_at": "is.null", "claimed_at": "is.null"}
        # Re-read at write time; only an exact matching unclaimed row is eligible.
        response = session.get(endpoint, params={**params, "select": FIELDS}, timeout=60)
        response.raise_for_status()
        fresh = response.json()
        if len(fresh) != 1 or not excluded_stored_row(fresh[0]):
            continue
        response = session.patch(endpoint, params={**params, "select": "id"},
                                 json={"hidden_at": stamp},
                                 headers={"Prefer": "return=representation"}, timeout=60)
        response.raise_for_status()
        if response.json() != [{"id": rid}]:
            raise RuntimeError(f"Unverified hide for {rid}")
    remaining = candidates(session, endpoint)
    print(f"Verified visible exact matches remaining: {len(remaining)}; hide stamp: {stamp}")
    return 1 if remaining else 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    url = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    with requests.Session() as session:
        session.headers.update({"apikey": key, "Authorization": "Bearer " + key})
        return run(session, url + "/rest/v1/events", args.apply)

if __name__ == "__main__":
    raise SystemExit(main())
