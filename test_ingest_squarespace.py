"""Squarespace meeting places apply only to explicitly matched events."""
from datetime import datetime, timezone
from unittest import TestCase, main

from mapsee_ingest_squarespace import to_event


class MeetingPlaceTests(TestCase):
    def setUp(self):
        self.base = "https://example.org"
        self.item = {
            "title": "Garden Workday",
            "startDate": int(datetime(2099, 1, 10, 18, tzinfo=timezone.utc).timestamp() * 1000),
            "fullUrl": "/events/garden-workday",
            "location": {"addressTitle": "Community Garden", "addressLine1": "100 First St"},
        }
        self.site = {
            "venue": {"city": "Example City", "region": "CA", "lat": 37.1, "lon": -122.1},
            "meeting_places": {
                "Garden Workday": {
                    "source_venue": "Community Garden",
                    "source_address": "100 First St",
                    "name": "Community Garden entrance",
                    "address": "200 Second St",
                    "city": "Example City",
                    "region": "CA",
                    "lat": 37.2,
                    "lon": -122.2,
                },
            },
        }

    def test_matching_event_uses_exact_meeting_point(self):
        event = to_event(self.item, self.site, "America/Los_Angeles", self.base)
        self.assertEqual((event.latitude, event.longitude), (37.2, -122.2))
        self.assertEqual(event.address, "200 Second St")
        self.assertTrue(event.coords_exact)
        self.assertEqual(event.ticket_url, self.base + "/events/garden-workday")

    def test_changed_or_unlisted_events_do_not_inherit_a_pin(self):
        for item in (
            {**self.item, "title": "Private Garden Tour"},
            {**self.item, "location": {}},
            {**self.item, "location": {**self.item["location"], "addressLine1": "300 Third St"}},
            {**self.item, "location": {**self.item["location"], "addressTitle": "Another Garden"}},
        ):
            with self.subTest(item=item):
                self.assertIsNone(to_event(item, self.site, "America/Los_Angeles", self.base))

    def test_legacy_site_keeps_its_fallback(self):
        site = {"venue": self.site["venue"]}
        event = to_event(self.item, site, "America/Los_Angeles", self.base)
        self.assertEqual((event.latitude, event.longitude), (37.1, -122.1))
        self.assertEqual(event.address, "100 First St")
        self.assertFalse(event.coords_exact)


if __name__ == "__main__":
    main()
