#!/usr/bin/env python3
"""Exact organizer checks for cached records and historical imports."""
from mapsee_organizer_exclusions import MEETUP_EXCLUSIONS, excluded_meetup, excluded_record, excluded_stored_row

for slug in sorted(MEETUP_EXCLUSIONS):
    host = "https://www.meetup.com/"
    url = f"{host}es-es/{slug}/events/12345/?ref=test"
    other = f"{host}{slug}-adjacent/events/98765/"
    assert excluded_meetup(slug.upper(), url)
    assert not excluded_meetup(slug, other)
    assert excluded_record({"sources": [
        {"source": "calendar", "url": "https://example.org/calendar/12345"},
        {"source": "meetup", "url": url},
    ], "fingerprint": "changed"})
    assert not excluded_record({"sources": [
        {"source": "meetup", "url": other}, {"source": "meetup", "url": url},
    ]})
    assert excluded_record({"catalog_source_url": "https://example.org/new-url", "source_details": {
        "organizer": {"url": f"{host}es-es/{slug}/"},
    }})
    assert excluded_stored_row({"description": "Imported\nTickets / info: " + url})
    assert not excluded_stored_row({"catalog_source_url": other, "description": "Tickets / info: " + url})
    assert not excluded_stored_row({"description": "An unrelated event that mentions " + url})
    assert not excluded_record({"url": url.replace("www.meetup.com", "www.meetup.com.example.org")})
    assert not excluded_record({"url": f"https://example.org/?group={url}"})
    print(f"ok {slug}: exact group, changed provenance, cached reimport, conflicts and lookalikes")
