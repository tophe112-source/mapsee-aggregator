#!/usr/bin/env python3
"""Report existing imported organizer opt-outs and their exact identities.

Run on the authorized aggregator host with its existing server-side environment:
    python mapsee_retire_organizer_exclusions.py
Use the catalog maintenance API for audited visibility changes. A failed or
incomplete read fails closed.
"""
import argparse
import os
import requests
from mapsee_organizer_exclusions import MEETUP_EXCLUSIONS, excluded_stored_row

PAGE = 200
FIELDS = "id,title,description,catalog_source_url,source_details,claimed_at,hidden_at"

def candidates(session, endpoint):
    found = {}
    for slug in sorted(MEETUP_EXCLUSIONS):
        # Server predicates only narrow the search. Exact parsed URLs decide.
        # Case-insensitive to cover legacy capitalization.
        filters = [
            ("description", f"ilike.*meetup.com/*{slug}/events/*"),
            ("catalog_source_url", f"ilike.*meetup.com/*{slug}/events/*"),
            ("source_details->organizer->>url", f"ilike.*meetup.com/*{slug}*"),
        ]
        for field, predicate in filters:
            cursor = None
            while True:
                params = {"external_source": "eq.mapsee", "hidden_at": "is.null", "is_private": "eq.false",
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

def run(session, endpoint):
    rows = candidates(session, endpoint)
    claimed = [r for r in rows.values() if r.get("claimed_at")]
    print(f"Visible exact matches: {len(rows)}; claimed (manual review): {len(claimed)}")
    for rid, row in sorted(rows.items()):
        print(f"  {rid}: {row.get('title')!r}" + (" [claimed]" if row.get("claimed_at") else ""))
    return 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.apply:
        parser.error("Use the audited Catalog Maintenance organizer operation for writes.")
    url = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    with requests.Session() as session:
        session.headers.update({"apikey": key, "Authorization": "Bearer " + key})
        return run(session, url + "/rest/v1/events")

if __name__ == "__main__":
    raise SystemExit(main())
