"""Squarespace meeting places apply only to explicitly matched events."""
from datetime import datetime, timezone
from unittest import TestCase, main

from mapsee_ingest import notice_fingerprint, strip_notice
from mapsee_ingest_squarespace import parse_articles, review_digest, to_event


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

    def test_touring_calendar_requires_complete_map_label_and_preserves_cancellations(self):
        self.site.pop("venue")
        address = "100 First St Example City, California, 94000 United States"
        meeting = self.site["meeting_places"]["Garden Workday"]
        meeting.pop("source_address")
        meeting["source_map_address"] = address
        card = f"""
            <article class="eventlist-event eventlist-event--upcoming">
            <a href="/garden" class="eventlist-title-link">Garden Workday</a>
            <a href="?dates=20990110T180000Z/20990110T200000Z">Calendar</a>
            <li class="eventlist-meta-address">Community Garden
              <a href="https://maps.google.com?q={address}">(map)</a></li>
            </article>"""
        past = card.replace("--upcoming", "--past")
        items = parse_articles(past + card, None)
        self.assertEqual(len(items), 1)
        self.assertEqual(len(parse_articles(past + card, None, upcoming_only=False)), 2)
        live = to_event(items[0], self.site, "America/Los_Angeles", self.base)
        self.assertEqual((live.city, live.latitude, live.longitude), ("Example City", 37.2, -122.2))
        for old, new in [(address, ""), ("100 First", "101 First"),
                         ("Example City", "Other City"), ("Community Garden", "Other Garden"),
                         ("Garden Workday", "Other Workday")]:
            item, = parse_articles(card.replace(old, new), None)
            self.assertIsNone(to_event(item, self.site, "America/Los_Angeles", self.base))
        notice, = parse_articles(card.replace("Garden Workday", "Cancelled - Garden Workday"), None)
        off = to_event(notice, self.site, "America/Los_Angeles", self.base)
        self.assertEqual(notice_fingerprint(off, strip_notice(off.name)), live.fingerprint)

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

    def test_review_follows_one_unchanged_listing_without_changing_identity(self):
        site = {"venue": self.site["venue"]}
        start = self.item["startDate"]
        item = dict(self.item, endDate=start + 3600000, body="<p>Meet by the pond</p>",
                    assetUrl="https://example.org/pond.jpg")
        plain = to_event(item, site, "America/Los_Angeles", self.base)
        site["reviewed_events"] = {plain.ticket_url: dict(
            digest=review_digest(item), address="150 First St", lat=37.3, lon=-122.4,
            end_ms=start + 7200000, category="volunteer", blurb="Meet by the pond.",
            admission={"price": 0, "priceCurrency": "USD"})}
        event = to_event(item, site, "America/Los_Angeles", self.base)
        self.assertEqual(event.fingerprint, plain.fingerprint)
        self.assertEqual(event.poster_image_url, plain.poster_image_url)
        self.assertEqual((event.latitude, event.longitude), (37.3, -122.4))
        self.assertEqual(event.end_local, "2099-01-10T12:00:00")
        self.assertTrue(event.coords_exact and event.source_details["free"])
        for delta in (dict(title="Cancelled"), dict(startDate=start + 1000), dict(location={}),
                      dict(endDate=start + 1000), dict(body="Admission $20"), dict(fullUrl="/other")):
            other = to_event(dict(item, **delta), site, "America/Los_Angeles", self.base)
            self.assertFalse(other.coords_exact)
            self.assertEqual(other.source_details, None if "fullUrl" in delta else {})
            self.assertEqual(other.admission_checked, "fullUrl" not in delta)

    def test_excerpt_keeps_meeting_instructions_without_navigation(self):
        for field in ("description", "excerpt"):
            page = f'''<article class="eventlist-event eventlist-event--upcoming">
                <a href="/garden" class="eventlist-title-link">Garden Workday</a>
                <a href="?dates=20990110T180000Z/20990110T200000Z">Calendar</a>
                <div class="eventlist-{field}"><p>Meet at the pond.</p></div>
                <a href="/garden" class="eventlist-button other">View Event</a></article>'''
            item, = parse_articles(page, self.site["venue"])
            event = to_event(item, {"venue": self.site["venue"]}, "America/Los_Angeles", self.base)
            self.assertEqual(event.description, "Meet at the pond.")


if __name__ == "__main__":
    main()
