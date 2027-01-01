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
            return [{k: r[k] for k in filters["select"].split(",")} for r in selected]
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

    def test_robots_refusal_only_closes_reviewed_lots(self):
        self.run_check()
        now = NOW + timedelta(days=1)  # the other lots would normally renew
        ids = list(self.rows)
        for item, state in zip(self.source["items"], ("sold", "removed", "sold", "removed", "sold")):
            item["state"] = state
        self.rows[ids[2]]["hidden_at"] = NOW.isoformat()
        self.rows[ids[3]]["status"] = "reserved"
        self.rows[ids[4]]["source_checked_at"] = (now + timedelta(minutes=5)).isoformat()
        self.source["items"][5]["price_cents"] = 300
        del self.rows[ids[6]]
        before = copy.deepcopy(self.rows)
        self.assertEqual(self.run_check("deferred", now, apply=False)["close"], 2)
        self.assertEqual(self.calls, ["GET"])
        self.assertEqual(self.rows, before)

        reader = things.Publisher()
        reader.robots.check = Mock(return_value={"allowed": False})
        reader.get = Mock()
        db = Mock(side_effect=self.db)
        self.calls.clear()
        self.assertEqual(things.sync([self.source], True, reader, db, now), 0)
        reader.get.assert_not_called()
        self.assertEqual(self.calls, ["GET", "PATCH"])
        self.assertEqual(db.call_args_list[0].args[1]["id"], things.ids(ids[:5]))
        for uid in ids[:2]:
            before[uid].update(status="closed", updated_at=now.isoformat(), source_checked_at=now.isoformat())
        self.assertEqual(self.rows, before)
        self.assertEqual(self.run_check("deferred", now)["close"], 0)
        self.assertEqual(self.calls, ["GET"])

    def test_probe_exception_still_reports_failure_and_closes_only_reviewed_lots(self):
        self.run_check()
        self.calls.clear()
        reader = things.Publisher()
        reader.probe = Mock(side_effect=TimeoutError())
        self.assertEqual(things.sync([self.source], True, reader, self.db, NOW), 1)
        self.assertFalse(self.calls)
        self.source["items"][0]["state"] = "removed"
        self.assertEqual(things.sync([self.source], True, reader, self.db, NOW), 1)
        self.assertEqual(self.calls, ["GET", "PATCH"])
        self.assertEqual([r["status"] for r in self.rows.values()], ["closed"] + ["available"] * 9)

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
        self.source["items"][0]["state"] = "sold"
        for when in (deadline, things.instant(self.source["application_start"]) - timedelta(seconds=1)):
            things.sync([self.source], True, reader, db, when)
        reader.probe.assert_not_called()
        db.assert_not_called()

    def test_bad_manifest_never_touches_database(self):
        self.source["items"].append(self.source["items"][0])
        with self.assertRaises(ValueError):
            self.run_check()
        self.assertFalse(self.calls)

    @staticmethod
    def board(rows):
        return ('<html><meta name="modified_date" content="2026年12月3日">'
                '<article id="content"><h2>利用するには</h2>rules<h2>ゆずります（無償）</h2>'
                '<table><thead><tr><th><p>番号</p></th><th><p>品名</p></th><th><p>寸法等</p></th>'
                '</tr></thead><tbody>' + rows + '</tbody></table><h2>ゆずってください（無償）</h2>'
                '<table><tr><td>12-1</td><td>自転車</td><td>大人用</td></tr></table></article></html>').encode()

    def set_board(self):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["source_url"] == things.BOARD))
        self.source["items"] = [i for i in self.source["items"] if i["id"] in ("10-2", "12-1")]
        self.doc = self.source["documents"][0]
        self.doc["rules_sha256"] = hashlib.sha256(b"rules").hexdigest()
        self.stone = '<tr><td>10-2</td><td>漬物石</td><td>（直径25センチメートル&times;高さ10センチメートル）</td></tr>'
        self.table = '<tr><td>12-1</td><td><p>座卓</p></td><td>（縦93センチメートル&times;横153センチメートル&times;高さ36.5センチメートル）</td></tr>'

    @patch("mapsee_sync_things.time.sleep")
    def test_board_ignores_wanted_and_unreviewed_rows(self, sleep):
        self.set_board()
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=None))
        reader.get = Mock(return_value=SimpleNamespace(status_code=200, content=self.board(self.stone+self.table)))
        def probe():
            return reader.probe([self.doc])
        self.assertEqual(self.run_check(probe())["add"], 2)
        self.assertEqual(self.run_check(probe())["add"], 0)
        self.assertEqual(self.calls, ["GET"])
        ids = list(self.rows)
        reader.get.return_value.content = self.board(self.stone + self.table.replace("12-1", "12-2"))
        # ID 12-1 still appears on the page, but only in wanted ads.
        result = self.run_check(probe(), NOW + timedelta(hours=25))
        self.assertEqual((result["close"], result["renew"], result["add"]), (1, 1, 0))
        self.assertEqual(self.rows[ids[1]]["status"], "closed")
        reader.get.return_value.content = self.board(self.stone.replace("25", "30")+self.table)
        self.assertEqual(self.run_check(probe(), NOW + timedelta(hours=26))["hold"], 1)
        self.assertEqual(self.rows[ids[1]]["status"], "closed")
        self.assertEqual(len(self.rows), 2)
        self.rows.clear()
        self.assertEqual(self.run_check(probe())["add"], 1)
        self.assertNotIn(ids[0], self.rows)

    def test_board_ambiguous_changes_never_confirm_removal(self):
        self.set_board()
        self.run_check()
        for body in [self.board(self.stone)[:-20], self.board(self.stone).replace(b"rules", b"new"),
                     self.board(self.stone).replace("12月3日".encode(), "11月2日".encode()),
                     self.board(""), self.board(self.stone*2), self.board(self.stone.replace("td", "th")),
                     self.board(self.stone.replace("<tr>", "<tr hidden='hidden'>"))]:
            evidence = things.board_offers(body, self.doc)
            self.assertIn(evidence, ("deferred", "changed"))
            self.assertFalse(self.run_check(evidence, NOW + timedelta(hours=25)).get("close"))
        self.assertTrue(all(r["status"] == "available" for r in self.rows.values()))

    @patch("mapsee_sync_things.time.sleep")
    def test_card_pause_and_restock_preserve_seller_and_moderation_state(self, sleep):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["source_url"] in things.CARDS))
        now = things.instant(self.source["application_start"])
        doc = self.source["documents"][0]
        rules = "<p>One per visitor</p><h3>在庫状況</h3>\n<p>在庫あり</p><h3>配布にあたって</h3>"
        doc["rules_sha256"] = hashlib.sha256(rules.encode()).hexdigest()
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        reader.get = Mock()

        def probe(section):
            page = ('<html><article id="content"><!-- ▲▲▲ END box ▲▲▲ --></div>'
                    + section + '<h3>デザイン</h3></article></html>')
            reader.get.return_value = SimpleNamespace(status_code=200, content=page.encode())
            return reader.probe([doc])

        self.assertEqual(self.run_check(probe(rules), now)["add"], 1)
        self.assertEqual(self.run_check(probe(rules), now)["add"], 0)
        self.assertEqual(self.calls, ["GET"])
        row, = self.rows.values()
        for changed in [rules.replace("在庫あり", "在庫なし"), rules.replace("在庫あり", ""),
                        "Distribution suspended" + rules, rules.replace("One", "Two")]:
            self.assertEqual(probe(changed), "changed")
        self.assertEqual(things.card_stock(b"<html>", doc), "deferred")
        now += timedelta(hours=2)
        self.assertEqual(self.run_check(probe(rules.replace("在庫あり", "配布休止")), now)["hold"], 1)
        self.assertEqual(row["status"], "available")
        self.assertEqual(things.instant(row["expires_at"]), now)
        self.assertEqual(self.run_check(probe(rules), now + timedelta(hours=1))["renew"], 1)
        row["hidden_at"] = now.isoformat()
        self.assertEqual(self.run_check(probe(rules), now + timedelta(hours=27))["renew"], 0)
        self.assertEqual(self.calls, ["GET"])
        self.source["items"][0]["price_cents"] = 100
        with self.assertRaises(ValueError):
            self.run_check("verified", now)

    @patch("mapsee_sync_things.time.sleep")
    def test_yokohama_retail_needs_both_price_list_and_stock_notice(self, sleep):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["edition"] == "izumi"))
        now = things.instant(self.source["application_start"])
        docs = self.source["documents"]
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        reader.get = Mock()
        same = SimpleNamespace(status_code=304, content=b"")

        def check(*responses):
            reader.get.side_effect = responses
            return self.run_check(reader.probe(docs), now)

        self.assertEqual(check(same, same)["add"], 1)
        row, = self.rows.values()
        self.assertEqual((row["kind"], row["price_cents"], row["currency"]), ("sell", 40000, "JPY"))
        self.assertEqual([c.args[0] for c in reader.get.call_args_list], [d["url"] for d in docs])
        now += timedelta(hours=25)
        before = row.copy()
        check(same, SimpleNamespace(status_code=503, content=b""))
        self.assertEqual(self.calls, [])
        self.assertEqual(row, before)
        for index, change in enumerate(["sold out", "price changed"]):
            page = ('<html><main id="tmp_main">' + change + '</main></html>').encode()
            response = SimpleNamespace(status_code=200, content=page)
            self.assertEqual(check(*([same] * index + [response]))["hold"], 1)
            self.assertEqual(things.instant(row["expires_at"]), now)
            self.assertEqual(row["status"], "available")
            now += timedelta(minutes=1)
            self.assertEqual(check(same, same)["renew"], 1)
        self.assertEqual(check(same, SimpleNamespace(status_code=410, content=b""))["close"], 1)
        check(same, same)
        self.assertEqual((row["status"], self.calls), ("closed", ["GET"]))

    def test_one_notice_multiple_pickups_and_one_withdrawal(self):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["edition"] == "2026-03-13"))
        now = things.instant(self.source["application_start"])
        self.assertEqual(self.run_check(now=now)["add"], 9)
        self.assertEqual(len({(r["lat"], r["lon"]) for r in self.rows.values()}), 9)
        for item, row in zip(self.source["items"], self.rows.values()):
            self.assertIn(item["address"], row["place_name"])
            self.assertEqual((row["lat"], row["lon"]), (item["lat"], item["lon"]))
        self.assertEqual(self.run_check(now=now)["add"], 0)
        self.assertEqual(self.calls, ["GET"])
        first, second, *rest = self.rows.values()
        self.source["items"][0]["state"] = "removed"
        second["status"] = "reserved"
        now += timedelta(hours=1)
        counts = self.run_check("changed", now)
        self.assertEqual((counts["close"], counts["hold"]), (1, 7))
        self.assertEqual((first["status"], second["status"]), ("closed", "reserved"))
        self.assertTrue(all(things.instant(r["expires_at"]) == now for r in rest))
        self.assertEqual(self.run_check(now=now + timedelta(minutes=1))["renew"], 7)
        self.assertEqual(self.run_check(now=things.instant(self.source["expires_at"])), {})
        item = self.source["items"][1]
        for key, value in (("address", ""), ("lon", 181), ("lat", None)):
            with patch.dict(item, {key: value}), self.assertRaises(ValueError):
                things.records(self.source)
        with patch.dict(self.source, {"lat": 35}), self.assertRaises(ValueError):
            things.records(self.source)

    @patch("mapsee_sync_things.time.sleep")
    def test_city_counter_shares_prices_but_keeps_withdrawals_scoped(self, sleep):
        sources = {s["edition"]: s for s in ROUNDS}
        books = sources["yokohama-library-sales"]
        self.source = copy.deepcopy(sources["yokohama-port-transit-goods"])
        now = things.instant("2026-12-23T17:00:00Z")
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        reader.get = Mock(return_value=SimpleNamespace(status_code=304, content=b""))
        checked = {}
        self.assertEqual(reader.probe(books["documents"], checked), "verified")
        evidence = reader.probe(self.source["documents"], checked)
        self.assertEqual(reader.get.call_count, 3)
        self.assertEqual(self.run_check(evidence, now)["add"], 12)
        self.assertTrue(set(self.rows).isdisjoint(things.records(books)))
        self.run_check(evidence, now)
        self.assertEqual(self.calls, ["GET"])
        # A failed check leaves prices and deadlines alone. Explicit,
        # reviewed withdrawals still apply to only their original IDs.
        snapshot = copy.deepcopy(self.rows)
        self.run_check("deferred", now + timedelta(hours=25))
        self.assertEqual(self.rows, snapshot)
        self.source["items"][0]["state"] = "sold"
        self.source["items"][1]["state"] = "removed"
        self.assertEqual(self.run_check("deferred", now + timedelta(hours=25))["close"], 2)
        self.assertEqual([u for u, r in self.rows.items() if r["status"] == "closed"], list(snapshot)[:2])

    @patch("mapsee_sync_things.time.sleep")
    def test_second_edition_waits_for_release_and_shares_the_first_editions_checks(self, sleep):
        first, second = [s for s in ROUNDS if s["source_url"].endswith("rekikencard.html")]
        self.assertEqual(first["documents"], second["documents"])
        self.assertTrue(set(things.records(first)).isdisjoint(things.records(second)))
        start = things.instant("2026-12-24T00:30:00Z")
        self.assertEqual(things.instant(second["application_start"]), start)
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        reader.get = Mock(return_value=SimpleNamespace(status_code=304, content=b""))
        self.source = second
        self.assertEqual(things.sync([second], True, reader, self.db, start - timedelta(seconds=1)), 0)
        self.assertEqual((reader.get.call_count, self.calls), (0, []))
        self.assertEqual(things.sync([first, second], True, reader, self.db, start), 0)
        self.assertEqual((reader.get.call_count, len(self.rows)), (2, 14))
        page, pdf = reader.get.call_args_list
        self.assertEqual(page.kwargs["headers"], {
            "If-None-Match": first["documents"][0]["etag"], **dict([things.ACCEPT_GZIP])})
        self.assertEqual(pdf.kwargs["headers"], {"If-None-Match": first["documents"][1]["etag"]})
        self.calls.clear()
        self.assertEqual(things.sync([first, second], True, reader, self.db, start), 0)
        self.assertEqual((reader.get.call_count, self.calls), (4, ["GET", "GET"]))

    @patch("mapsee_sync_things.time.sleep")
    def test_compressed_ward_notice_still_checks_the_full_content(self, sleep):
        doc = dict(next(s for s in ROUNDS if s["edition"] == "2026-12-24")["documents"][0])
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        page = b'<html><main id="tmp_main">Free cards available</main></html>'
        doc["sha256"] = hashlib.sha256(page).hexdigest()
        for body, verdict in ((page, "verified"), (page.replace(b"available", b"ended"), "changed"),
                              (page[:-8], "deferred")):
            response = io.BytesIO(gzip.compress(body))
            response.headers = {"Content-Encoding": "gzip"}
            response.status = 200
            reader.opener = Mock()
            reader.opener.open.return_value = response
            self.assertEqual(reader.probe([doc]), verdict)
            req = reader.opener.open.call_args.args[0]
            self.assertEqual(req.get_header("Accept-encoding"), "gzip")
            self.assertEqual(req.get_header("If-none-match"), doc["etag"])

    @patch("mapsee_sync_things.time.sleep")
    def test_shared_stock_check_expires_between_runs_and_keeps_desk_evidence(self, sleep):
        sources = [s for s in ROUNDS if s["edition"] in ("izumi", "izumi-ward-shop")]
        city, ward = sources
        self.assertTrue(set(things.records(city)).isdisjoint(things.records(ward)))
        self.assertEqual([r["price_cents"] for r in things.records(ward).values()],
                         [60000, 120000, 140000])
        now = max(things.instant(s["application_start"]) for s in sources)
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        same = SimpleNamespace(status_code=304, content=b"")
        updated = SimpleNamespace(status_code=200, content=b'<html id="tmp_main">sold out</html>')
        reader.get = Mock(side_effect=[same, same, updated, updated, TimeoutError()])
        with patch.object(things, "reconcile", return_value={}) as apply:
            for expected, error in [(("verified", "changed"), 0), (("changed", "changed"), 0),
                                    (("deferred", "deferred"), 1)]:
                self.assertEqual(things.sync(sources, publisher=reader, now=now), error)
                self.assertEqual(tuple(call.args[1] for call in apply.call_args_list), expected)
                apply.reset_mock()
        self.assertEqual([call.args[0] for call in reader.get.call_args_list],
                         [city["source_url"], city["documents"][1]["url"], ward["documents"][1]["url"],
                          city["source_url"], city["source_url"]])
        # A new reviewed hash on the same URL is independent evidence.
        cache = {}
        doc = city["documents"][0]
        reader.get.side_effect = [same, updated]
        self.assertEqual(reader.probe([doc], cache), "verified")
        self.assertEqual(reader.probe([dict(doc, sha256="a" * 64)], cache), "changed")

    @patch("mapsee_sync_things.time.sleep")
    def test_voucher_tracks_one_program_across_nurseries(self, sleep):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["source_url"] == things.NURSERIES))
        now = things.instant(self.source["application_start"])
        docs = self.source["documents"]
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        offer = b"one free native plant voucher. Apply online. Pine Rivers."
        docs[0]["sha256"] = hashlib.sha256(offer).hexdigest()
        body = b"<!--normalTemplateStart-->" + offer + b"<!--normalTemplateEnd--></html>"
        response = SimpleNamespace(status_code=200, content=body)
        reader.get = Mock(return_value=response)

        def probe():
            return reader.probe(docs)

        self.assertEqual(probe(), "verified")
        self.assertEqual(self.run_check(probe(), now)["add"], 1)
        listing, = self.rows.values()
        self.assertEqual((listing["kind"], listing["price_cents"], listing["currency"]), ("give", 0, "AUD"))
        response.content = b"<script>analytics()</script>" + body
        self.assertEqual(self.run_check(probe(), now)["add"], 0)
        self.assertEqual(self.calls, ["GET"])
        for incomplete in (body[:-10], body + body, b"maintenance"):
            response.content = incomplete
            self.assertEqual(probe(), "deferred")
            self.assertEqual(self.run_check(probe(), now), {})
            self.assertEqual(self.calls, [])
        for changed in (body.replace(b"one free", b"no free"),
                        body.replace(b"Pine Rivers", b"Closed"), body.replace(offer, b"")):
            response.content = changed
            self.assertEqual(probe(), "changed")
        self.assertEqual(self.run_check(probe(), now)["hold"], 1)
        self.assertEqual(listing["status"], "available")
        self.assertEqual(things.instant(listing["expires_at"]), now)
        response.status_code = 503
        self.assertEqual(probe(), "deferred")
        response.status_code = 410
        self.assertEqual(self.run_check(probe(), now)["close"], 1)
        self.assertEqual(self.run_check("verified", now)["renew"], 0)
        self.assertEqual(listing["status"], "closed")

    @patch("mapsee_sync_things.time.sleep")
    def test_park_pickup_and_admission_must_still_match(self, sleep):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["items"][0]["id"] == "gree"))
        now = things.instant(self.source["application_start"])
        docs = self.source["documents"]
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        template = (b'<html><div id="main" role="main" class="MainContent">'
                    b'<h1>Park</h1>%s<p>Last updated: Dec 23</p></div></html>')
        pickup, fees = [template % text for text in (b"Free booklet at station", b"Free entry")]
        for doc, body in zip(docs, (pickup, fees)):
            doc["notice_sha256"] = things.park_digest(body)

        def probe(first=pickup, second=fees, status=200):
            reader.get = Mock(side_effect=[SimpleNamespace(content=first, status_code=200),
                                           SimpleNamespace(content=second, status_code=status)])
            return reader.probe(docs)

        self.assertEqual(self.run_check(probe(), now)["add"], 1)
        listing, = self.rows.values()
        self.assertEqual((listing["price_cents"], listing["kind"]), (0, "give"))
        self.assertEqual(self.run_check(probe(b"<!--nav-->" + pickup), now)["add"], 0)
        self.assertEqual(self.calls, ["GET"])
        for verdict in (probe(first=pickup[:-8]), probe(first=pickup + pickup), probe(status=503)):
            self.assertEqual(verdict, "deferred")
            self.assertEqual(self.run_check(verdict, now + timedelta(hours=30)), {})
            self.assertEqual(self.calls, [])
            self.assertEqual(things.instant(listing["expires_at"]), now + things.LEASE)
        for verdict in (probe(first=template % b"Out of stock"), probe(second=template % b"Entry $5"),
                        probe(status=404), probe(status=410)):
            self.assertEqual(verdict, "changed")
            self.assertEqual(self.run_check(verdict, now)["hold"], 1)
            self.assertEqual(listing["status"], "available")
            self.assertEqual(things.instant(listing["expires_at"]), now)
            self.assertEqual(self.run_check(probe(), now)["renew"], 1)
        listing["status"] = "sold"
        self.assertEqual(self.run_check(probe(), now + timedelta(hours=30))["renew"], 0)
        self.assertEqual(self.calls, ["GET"])

    def test_park_video_title_is_not_a_second_notice(self):
        template = (b'<div id="main" role="main" class="MainContent">%s'
                    b'Last updated: Dec 2026</div></html>')
        page = b'<h1 class="page-title">Memorial</h1>'
        modal = b'<h1 class="modal-title" id="video">Embed</h1>'
        self.assertTrue(things.park_digest(template % (page + modal)))
        self.assertIsNone(things.park_digest(template % modal))
        self.assertIsNone(things.park_digest(template % (page + modal + page)))

    @patch("mapsee_sync_things.time.sleep")
    def test_one_ddot_notice_for_two_walk_in_sites(self, sleep):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["source_url"] == things.SEATS))
        now = things.instant(self.source["application_start"])
        docs = self.source["documents"]
        body = (b'<div id="content-start"><h1 class="title">DDOT</h1>'
                b'<article data-history-node-id="480952"><div class="field-name-body">'
                b'<table>DMV and MPD</table></div></article></div></html>')
        docs[0]["notice_sha256"] = things.district_digest(body, things.SEATS)
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))

        def probe(content=body, status=200):
            reader.get = Mock(return_value=SimpleNamespace(content=content, status_code=status))
            verdict = reader.probe(docs)
            reader.get.assert_called_once_with(things.SEATS, headers={})
            return verdict

        self.assertEqual(self.run_check(probe(), now)["add"], 2)
        first, second = self.rows.values()
        self.assertNotEqual(first["place_name"], second["place_name"])
        self.assertTrue(all(r["kind"] == "give" and "CC BY" in r["description"] for r in self.rows.values()))
        self.assertEqual(self.run_check(probe(b'<!--nav-->' + body), now)["add"], 0)
        self.assertEqual(self.calls, ["GET"])
        for verdict in (probe(body[:-9]), probe(body + body), probe(status=503), probe(status=403)):
            self.assertEqual(verdict, "deferred")
            self.assertEqual(self.run_check(verdict, now + timedelta(hours=26)), {})
            self.assertEqual(self.calls, [])
        second["status"] = "reserved"
        for verdict in (probe(body.replace(b"DMV", b"Closed")), probe(status=404), probe(status=410)):
            self.assertEqual(verdict, "changed")
            self.assertEqual(self.run_check(verdict, now)["hold"], 1)
            self.assertEqual(self.run_check(probe(), now)["renew"], 1)
            self.assertEqual(second["status"], "reserved")
        with self.assertRaises(ValueError):
            things.records(dict(self.source, source_license_url=things.POLICY))
        with self.assertRaises(ValueError):
            things.Publisher().get(things.SEATS + "?other")

    @patch("mapsee_sync_things.time.sleep")
    def test_helmet_program_and_directory_must_both_match(self, sleep):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["source_url"] == things.HELMETS))
        now = things.instant(self.source["application_start"])
        docs = self.source["documents"]
        reader = things.Publisher()
        reader.robots.check = Mock(return_value=dict(status="ok", allowed=True, crawl_delay=0))
        template = (b'<div id="content-start"><h1 class="title">DC</h1>'
                    b'<article data-history-node-id="%s"><div class="field-name-body">'
                    b'%s</div></article></div></html>')
        notice = template % (b"474622", b"Child helmets")
        stations = template % (b"201652", b"Station directory")
        for doc, body in zip(docs, [notice, stations]):
            doc["notice_sha256"] = things.district_digest(body, doc["url"])

        def probe(first=notice, last=stations, status=200):
            reader.get = Mock(side_effect=[SimpleNamespace(content=first, status_code=200),
                                           SimpleNamespace(content=last, status_code=status)])
            return reader.probe(docs)

        self.assertEqual(self.run_check(probe(), now)["add"], 7)
        self.assertEqual(reader.get.call_count, 2)
        self.assertEqual(len({r["place_name"] for r in self.rows.values()}), 7)
        self.assertEqual(self.run_check(probe(), now)["add"], 0)
        self.assertEqual(self.calls, ["GET"])
        for v in (probe(last=stations[:-9]), probe(last=notice), probe(status=503)):
            self.assertEqual(v, "deferred")
            self.assertEqual(self.run_check(v, now + timedelta(hours=28)), {})
            self.assertEqual(self.calls, [])
        next(iter(self.rows.values()))["status"] = "reserved"
        for v in (probe(first=notice.replace(b"Child", b"Ended")), probe(status=410),
                  probe(last=stations.replace(b"Station", b"Moved"))):
            self.assertEqual(v, "changed")
            self.assertEqual(self.run_check(v, now)["hold"], 6)
            self.assertEqual(self.run_check(probe(), now)["renew"], 6)
        with self.assertRaises(ValueError):
            things.records(dict(self.source, documents=docs[:1]))
        with self.assertRaises(ValueError):
            reader = things.Publisher()
            reader.get(things.MPD + "other")

    def test_park_pickups_require_exact_evidence_and_free_price(self):
        sources = [s for s in ROUNDS if s["source_url"] in things.PARK_PICKUPS]
        self.assertEqual({s["source_url"] for s in sources}, set(things.PARK_PICKUPS))
        for src in sources:
            for change in (lambda s: s["documents"].pop(),
                           lambda s: s["items"][0].update(price_cents=100),
                           lambda s: s["documents"][-1].update(url=things.PARK_POLICY)):
                draft = copy.deepcopy(src)
                change(draft)
                with self.assertRaises(ValueError):
                    things.records(draft)
        with self.assertRaises(ValueError):
            things.Publisher().get(things.PARKS + "other.htm")

    def test_same_desk_different_items_keep_separate_lifecycles(self):
        self.source = copy.deepcopy(next(s for s in ROUNDS if s["items"][0]["id"] == "frdo"))
        now = things.instant(self.source["application_start"])
        self.assertEqual(self.run_check(now=now)["add"], 2)
        booklet, cards = things.records(self.source)
        self.assertNotEqual(booklet, cards)
        self.assertFalse(any(self.run_check(now=now).values()))
        for change in ({"id": "another-card"}, {"price_cents": 1}):
            draft = copy.deepcopy(self.source)
            draft["items"][1].update(change)
            with self.assertRaises(ValueError):
                things.records(draft)
        # A reviewed withdrawal wins even if the other offer cannot be checked.
        self.source["items"][1]["state"] = "removed"
        previous = self.rows[booklet].copy()
        self.assertEqual(self.run_check("deferred", now)["close"], 1)
        self.assertEqual(self.rows[booklet], previous)
        self.assertEqual(self.rows[cards]["status"], "closed")
        self.source["items"][1].pop("state")
        self.assertEqual(self.run_check("verified", now + timedelta(hours=30))["renew"], 1)
        self.assertEqual(self.rows[cards]["status"], "closed")

    def test_shared_park_evidence_checked_once_per_run(self):
        groups = [s["documents"] for s in ROUNDS if any(
            d["url"] == things.CAPITAL_RANGERS for d in s["documents"])]
        self.assertGreaterEqual(len(groups), 5)
        reader = things.Publisher()
        for status in ("verified", "changed", "deferred"):
            checked = {}
            def probe(doc):
                return status if doc["url"] == things.CAPITAL_RANGERS else "verified"
            with patch.object(reader, "_probe_document", side_effect=probe) as fetch:
                for docs in groups:
                    self.assertEqual(reader.probe(docs, checked), status)
                urls = [call.args[0]["url"] for call in fetch.call_args_list]
                self.assertEqual(urls.count(things.CAPITAL_RANGERS), 1)
                if status == "verified":
                    self.assertCountEqual(urls, {d["url"] for docs in groups for d in docs})

    def test_verified_parks_share_only_the_read(self):
        parks = [s for s in ROUNDS if s["source_url"] in things.PARK_PICKUPS]
        by_url = {"eq." + s["source_url"]: s for s in parks}
        now = max(things.instant(s["application_start"]) for s in parks)
        for self.source in parks:
            self.run_check(now=now)
        reader = things.Publisher()
        reader.probe = Mock(return_value="verified")
        mode = "full"
        sold, hidden, newer = list(self.rows.values())[:3]
        sold["status"] = "sold"
        hidden["hidden_at"] = now.isoformat()
        later = now + timedelta(hours=26)
        newer["source_checked_at"] = (later + timedelta(hours=1)).isoformat()
        protected = copy.deepcopy([sold, hidden, newer])

        def db(method, filters, data=None):
            if method == "GET" and "source_url" not in filters:
                self.calls.append("batch")
                self.assertEqual(filters["owner_id"], "is.null")
                self.assertEqual(filters["source_license_url"], "eq." + things.PARK_POLICY)
                self.assertEqual(filters["source_name"], "eq." + parks[0]["source_name"])
                self.assertEqual(filters["id"], things.ids(self.rows))
                if mode == "offline":
                    raise TimeoutError()
                result = [{k: row[k] for k in filters["select"].split(",")} for row in self.rows.values()]
                if mode == "partial":
                    result[0]["source_url"] = parks[-1]["source_url"]
                    result.pop()
                return result
            self.source = by_url[filters["source_url"]]
            return self.db(method, filters, data)

        for mode, reread in (("full", 0), ("partial", 2), ("offline", len(parks))):
            self.calls.clear()
            self.assertEqual(things.sync(parks, True, reader, db, later), 0)
            self.assertEqual(self.calls.count("batch"), 1)
            self.assertEqual(self.calls.count("GET"), reread)
            self.assertEqual([sold, hidden, newer], protected)
            if mode == "full":
                self.assertTrue(self.calls.count("PATCH"))
                self.assertTrue(all(r["source_checked_at"] == later.isoformat()
                                    for r in list(self.rows.values())[3:]))
            else:
                self.assertNotIn("PATCH", self.calls)
            self.assertNotIn("POST", self.calls)
        reader.probe.return_value = "deferred"
        self.calls.clear()
        self.assertEqual(things.sync(parks, True, reader, db, later), 0)
        self.assertEqual(self.calls, [])

    def test_all_public_pickups_fit_the_database_grid(self):
        for src in ROUNDS:
            things.records(src)
        src = copy.deepcopy(next(s for s in ROUNDS if s["items"][0]["id"] == "glec"))
        self.assertEqual((src["lat"], src["lon"]), (38.961, -77.146))
        for field, value in (("lat", 38.9611426), ("lon", -77.1463997)):
            with self.assertRaisesRegex(ValueError, "three-decimal"):
                things.records(dict(src, **{field: value}))

    def test_complete_council_rules_include_refusals_after_500_kib(self):
        prefix = b"User-agent: *\n#"
        rule = b"\nDisallow: /Serv"
        body = prefix + b"x" * (512_000 - len(prefix + rule)) + rule
        body += b"ices/Projects/Construction\nDisallow: /Services/Restricted\n"
        reader = things.Publisher()
        reader.get = Mock(return_value=SimpleNamespace(status_code=200, content=body))
        self.assertTrue(reader.robots.check(things.NURSERIES)["allowed"])
        for path in ("Services/Projects/Construction", "Services/Restricted"):
            self.assertFalse(reader.robots.check(things.MORETON + path)["allowed"])
        self.assertEqual(reader.get.call_count, 1)

    def test_voucher_cannot_become_a_shop_or_crawl_the_application(self):
        src = next(s for s in ROUNDS if s["source_url"] == things.NURSERIES)
        item, = src["items"]
        for items in ([dict(item, price_cents=1)], [dict(item, id="tree")], [item, item]):
            with self.assertRaises(ValueError):
                things.records(dict(src, items=items))
        with self.assertRaises(ValueError):
            things.records(dict(src, source_license_url=things.POLICY))
        with self.assertRaises(ValueError):
            things.Publisher().get(things.NURSERIES + "/apply")

    @patch("mapsee_sync_things.MAX_BYTES", 256)
    def test_publisher_gzip_bounds_and_accounting(self):
        reader = things.Publisher()
        reader.opener = Mock()
        def fetch(body, encoding="gzip", length=None):
            response = io.BytesIO(body)
            response.status = 200
            response.headers = {"Content-Encoding": encoding, "Content-Length": length or len(body)}
            reader.opener.open.return_value = response
            return reader.get(things.BOARD, headers={"If-None-Match": '"old"'})

        original = b"a" * 256
        packed = gzip.compress(original)
        self.assertEqual(fetch(packed).content, original)
        self.assertEqual(reader.bytes, len(packed))
        request = reader.opener.open.call_args.args[0]
        self.assertEqual(request.get_header("Accept-encoding"), "gzip")
        self.assertEqual(request.get_header("If-none-match"), '"old"')
        self.assertEqual(fetch(original, "identity").content, original)
        for args in [(packed[:-3],), (b"error",), (b"",), (packed, "br"),
                     (gzip.compress(original + b"b"),), (original + b"b", "identity"),
                     (packed, "gzip", len(packed) + 1)]:
            with self.assertRaises((ValueError, EOFError, gzip.BadGzipFile)):
                fetch(*args)

    def test_publisher_isolation(self):
        reader = things.Publisher()
        reader.blocked.add("www.city.yokohama.lg.jp")
        reader.opener = Mock()
        for url in (things.CITY, things.AKISHIMA + "other", things.BOARD + "?redirect=1"):
            with self.assertRaises(ValueError):
                reader.get(url)
        reader.opener.open.assert_not_called()
        reader.opener.open.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            reader.get(things.BOARD)
        self.set_board()
        self.source["source_license_url"] = things.POLICY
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
