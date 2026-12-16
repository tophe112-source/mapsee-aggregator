"""Offline contracts for the scheduled Things source checks."""
import copy
import gzip
import hashlib
import io
import json
import unittest
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

import mapsee_sync_things as things

NOW = things.instant("2026-12-15T21:00:00Z")
ROUNDS = json.loads(things.ROUNDS.read_text(encoding="utf-8"))


class ThingsTest(unittest.TestCase):
    def setUp(self):
        self.source = copy.deepcopy(ROUNDS[0])
        self.rows = {}
        self.calls = []

    def db(self, method, filters, data=None):
        self.calls.append(method)
        if method == "POST":
            self.assertEqual(filters["on_conflict"], "id")
            for row in data:
                self.assertNotIn(row["id"], self.rows)
                self.rows[row["id"]] = dict(row, status="available", hidden_at=None)
            return data
        self.assertEqual(filters["owner_id"], "is.null")
        for k in ("source_name", "source_url", "source_license_url"):
            self.assertEqual(filters[k], "eq." + self.source[k])
        selected = [r for uid, r in self.rows.items() if uid in filters["id"]]
        if method == "GET":
            return copy.deepcopy(selected)
        self.assertEqual(method, "PATCH")
        self.assertEqual(filters["hidden_at"], "is.null")
        self.assertEqual(filters["status"], "eq.available")
        self.assertEqual(filters["source_checked_at"], "lte." + data["source_checked_at"])
        for row in selected:
            row.update(data)
        return selected

    def run_check(self, evidence="verified", now=NOW, apply=True):
        self.calls.clear()
        return things.reconcile(self.source, evidence, now, apply, self.db)

    @patch.dict("os.environ", SUPABASE_URL="https://db.example", SUPABASE_SERVICE_ROLE_KEY="test")
    @patch("mapsee_sync_things.build_opener")
    def test_rest_accepts_compressed_and_plain_lot_details(self, opener):
        rows = list(things.records(self.source).values())
        data = json.dumps(rows, ensure_ascii=False).encode()
        for encoding, body in [("gzip", gzip.compress(data)), ("identity", data)]:
            response = io.BytesIO(body)
            response.headers = {"Content-Encoding": encoding}
            opener.return_value.open.return_value = response
            self.assertEqual(things.rest("GET", {"owner_id": "is.null"}), rows)
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(request.get_header("Accept-encoding"), "gzip")
            self.assertIn("owner_id=is.null", request.full_url)

    def test_reviewed_inventory(self):
        self.assertEqual([len(things.records(s)) for s in ROUNDS[:2]], [10, 4])
        for s in ROUNDS:
            self.assertLess(things.instant(s["application_start"]), things.instant(s["expires_at"]))
            for fields in things.records(s).values():
                if fields:
                    self.assertEqual(fields["kind"], "give" if fields["price_cents"] == 0 else "sell")
                    self.assertNotIn("image_path", fields)
                    self.assertNotIn("@", fields["description"])
                    self.assertIsNone(fields["condition"])
                    self.assertLessEqual(len(fields["title"]), 100)
                    self.assertLessEqual(len(fields["description"]), 4000)
        original = set(things.records(self.source))
        self.source["edition"] = "2027-01"
        self.assertTrue(original.isdisjoint(things.records(self.source)))

    def test_repeat_is_read_only_and_renewal_is_batched(self):
        self.assertEqual(self.run_check(apply=False)["add"], 10)
        self.assertEqual(self.calls, ["GET"])
        self.assertEqual(self.run_check()["add"], 10)
        self.assertEqual(self.calls, ["GET", "POST"])
        self.run_check(now=NOW + timedelta(hours=12))
        self.assertEqual(self.calls, ["GET"])
        self.assertEqual(self.run_check(now=NOW + timedelta(days=1))["renew"], 10)
        self.assertEqual(self.calls, ["GET", "PATCH"])
        self.assertEqual(len(self.rows), 10)

    def test_sold_and_removed_lots_close_once_and_replay_cannot_reopen(self):
        self.source["items"][0]["price_cents"] = 50000
        self.run_check()
        first = next(iter(self.rows.values()))
        self.assertEqual(first["kind"], "sell")
        self.source["items"][0]["price_cents"] = 40000
        self.assertEqual(self.run_check()["edit"], 1)
        self.assertEqual(first["price_cents"], 40000)
        self.source["items"][0]["state"] = "sold"
        self.source["items"][1]["state"] = "removed"
        self.assertEqual(self.run_check()["close"], 2)
        self.assertEqual(self.calls, ["GET", "PATCH"])
        self.source = copy.deepcopy(ROUNDS[0])
        self.run_check()
        self.assertEqual(self.calls, ["GET"])
        self.assertEqual(sum(r["status"] == "closed" for r in self.rows.values()), 2)

    def test_no_overwriting_moderation_reserved_or_newer_reads(self):
        self.run_check()
        a, b, c = list(self.rows.values())[:3]
        a["hidden_at"] = NOW.isoformat()
        b["status"] = "reserved"
        c["source_checked_at"] = (NOW + timedelta(minutes=5)).isoformat()
        self.assertEqual(self.run_check("gone")["close"], 7)
        self.assertEqual([a["status"], b["status"], c["status"]], ["available", "reserved", "available"])

    def test_changed_sheet_holds_instead_of_claiming_sold(self):
        self.run_check()
        self.assertEqual(self.run_check("changed")["hold"], 10)
        self.assertTrue(all(r["status"] == "available" and things.instant(r["expires_at"]) == NOW
                            for r in self.rows.values()))
        self.run_check("changed")
        self.assertEqual(self.calls, ["GET"])
        self.assertEqual(self.run_check()["renew"], 10)

    def test_failure_does_not_renew_and_deadline_stops_both_networks(self):
        self.run_check()
        self.run_check("deferred", NOW + timedelta(days=1))
        self.assertFalse(self.calls)
        self.assertTrue(all(things.instant(r["expires_at"]) == NOW + timedelta(hours=48)
                            for r in self.rows.values()))
        deadline = things.instant(self.source["expires_at"])
        self.run_check(now=deadline - timedelta(minutes=12))
        self.assertTrue(all(things.instant(r["expires_at"]) == deadline for r in self.rows.values()))
        reader = Mock()
        db = Mock()
        for when in (deadline, things.instant(self.source["application_start"]) - timedelta(seconds=1)):
            things.sync([self.source], True, reader, db, when)
        reader.probe.assert_not_called()
        db.assert_not_called()

    def test_bad_manifest_never_touches_database(self):
        self.source["items"].append(self.source["items"][0])
        with self.assertRaises(ValueError):
            self.run_check()
        self.assertFalse(self.calls)

    @patch("mapsee_sync_things.time.sleep")
    def test_validator_hash_status_and_refusal(self, sleep):
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=3))
        reader.get = Mock()
        doc = self.source["documents"][1]
        data = b"%PDF-1.5\nreviewed\n%%EOF"
        doc["sha256"] = hashlib.sha256(data).hexdigest()
        for status, body, verdict in [(304, b"", "verified"), (200, data, "verified"),
                                      (200, b"%PDF-1.5\nwithdrawn\n%%EOF", "changed"),
                                      (200, data[:8], "deferred"), (200, b"captcha", "deferred"),
                                      (404, b"", "gone"), (410, b"", "gone"), (302, b"", "deferred"),
                                      (403, b"", "deferred"), (429, b"", "deferred"), (503, b"", "deferred")]:
            reader.get.return_value = SimpleNamespace(status_code=status, content=body)
            self.assertEqual(reader.probe([doc]), verdict)
            reader.get.assert_called_with(doc["url"], headers={"If-None-Match": doc["etag"]})
        sleep.assert_called_with(3)
        reader.get.reset_mock()
        reader.robots.check.return_value["allowed"] = False
        self.assertEqual(reader.probe([doc]), "deferred")
        reader.get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
