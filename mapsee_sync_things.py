"""Sync reviewed municipal distribution rounds to Things. Stdlib, dry by default.

Source files are evidence, never input text for listings. A changed application
notice, inventory or rules sheet removes the round from view pending review.
A failed probe cannot renew availability or turn an outage into a sale.
"""
import argparse
import hashlib
import json
import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from mapsee_standing import ACCEPT_GZIP, rest_text
from robots_txt import Robots

ROUNDS = Path(__file__).with_name("things_rounds.json")
CITY = "https://www.city.yokohama.lg.jp/"
POLICY = CITY + "aboutweb/sitepolicy.html"
UA = "MapseeAggregator/1.0 (+https://mapsee.me; events@mapsee.me) Things"
LEASE = timedelta(hours=48)
RENEW = timedelta(hours=24)
MAX_BYTES = 2_000_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Publisher:
    """One robots check per host. No redirects, private headers or page crawling."""
    def __init__(self):
        self.robots = Robots(self, timeout=8)
        self.opener = build_opener(NoRedirect())
        self.requests = self.bytes = self.unchanged = 0
        self.blocked = False

    def get(self, url, timeout=8, allow_redirects=False, headers=None):
        if not url.startswith(CITY) or self.blocked:
            raise ValueError("unapproved URL or publisher refused requests")
        self.requests += 1
        req = Request(url, headers={"User-Agent": UA, **(headers or {})})
        try:
            with self.opener.open(req, timeout=timeout) as response:
                data = response.read(MAX_BYTES + 1)
                self.bytes += len(data)
                size = response.headers.get("Content-Length")
                if len(data) > MAX_BYTES or (size and int(size) != len(data)):
                    raise ValueError("incomplete or oversized document")
                return SimpleNamespace(status_code=response.status, content=data)
        except HTTPError as exc:
            exc.close()
            if exc.code in (401, 403, 429):
                self.blocked = True
            return SimpleNamespace(status_code=exc.code, content=b"")

    def probe(self, documents):
        for doc in documents:
            url = doc["url"]
            rule = self.robots.check(url)
            if self.blocked or not rule["allowed"] or rule["status"] not in ("ok", "http404", "http410"):
                return "deferred"
            time.sleep(max(1.5, rule["crawl_delay"] or 0))
            # Validators collected along with the reviewed SHA-256. Never
            # remember a validator from a response we haven't verified.
            headers = {}
            if doc.get("etag"):
                headers["If-None-Match"] = doc["etag"]
            elif doc.get("last_modified"):
                headers["If-Modified-Since"] = doc["last_modified"]
            response = self.get(url, headers=headers)
            if response.status_code == 304 and headers:
                self.unchanged += 1
                continue
            if response.status_code in (404, 410):
                return "gone"
            body = response.content
            if response.status_code != 200:
                return "deferred"
            if url.endswith(".pdf"):
                if not body.startswith(b"%PDF-") or b"%%EOF" not in body[-1024:]:
                    return "deferred"
            elif b'id="tmp_main"' not in body or b"</html>" not in body:
                return "deferred"
            if hashlib.sha256(body).hexdigest() != doc["sha256"]:
                return "changed"
        return "verified"


def instant(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("round times must include a zone")
    return result


def records(source):
    docs = source["documents"]
    if (len(docs) < 2 or docs[0]["url"] != source["source_url"]
            or source["source_license_url"] != POLICY
            or not all(d["url"].startswith(CITY) and len(d["sha256"]) == 64 for d in docs)
            or not 1 <= len(source["items"]) <= 40):
        raise ValueError("check reviewed round and evidence")
    result = {}
    for item in source["items"]:
        key = "#".join((source["source_url"], source["edition"], item["id"]))
        uid = str(uuid.uuid5(uuid.NAMESPACE_URL, key))
        price = item["price_cents"]
        state = item.get("state", "available")
        if (uid in result or not item["id"] or type(price) is not int or price < 0
                or state not in ("available", "sold", "removed")):
            raise ValueError("bad listing identity, price or state")
        result[uid] = None if state != "available" else dict(
            kind="give" if price == 0 else "sell", price_cents=price, currency=source["currency"],
            title=item["title"], category=item["category"], condition=None,
            description=item["details"] + "\n" + source["notes"],
            place_name=source["source_name"] + "（" + source["address"] + "）",
            lat=source["lat"], lon=source["lon"])
    return result


def rest(method, filters, data=None):
    base = os.environ["SUPABASE_URL"].rstrip("/")
    if urlsplit(base).scheme != "https":
        raise ValueError("expected secure database endpoint")
    token = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    headers = {"apikey": token, "Authorization": "Bearer " + token,
               "Content-Type": "application/json", "Prefer": "return=representation"}
    if method == "POST":
        headers["Prefer"] += ",resolution=ignore-duplicates"
    url = base + "/rest/v1/things_listings?" + urlencode(filters)
    body = json.dumps(data, ensure_ascii=False).encode() if data is not None else None
    req = Request(url, data=body, method=method, headers=headers)
    # The same instructions appear on every lot. Keep the full comparison
    # (including changed price and pickup details) and compress only the wire.
    req.add_header(*ACCEPT_GZIP)
    with build_opener(NoRedirect()).open(req, timeout=10) as result:
        return json.loads(rest_text(result))


def ids(keys):
    return "in.(" + ",".join(keys) + ")"


def reconcile(source, evidence, now, apply=False, db=rest):
    """Only mutate this edition's imported IDs. Never unhide or reopen a closed row."""
    if evidence == "deferred":
        return {}
    if evidence not in ("verified", "gone", "changed"):
        raise ValueError("unknown probe result")
    rows = records(source)
    until = min(instant(source["expires_at"]), now + LEASE)
    if not instant(source["application_start"]) <= now < until:
        return {}
    origin = {k: source[k] for k in ("source_url", "source_name", "source_license_url")}
    scope = {k: "eq." + value for k, value in origin.items()}
    scope["owner_id"] = "is.null"
    columns = ("id,status,hidden_at,expires_at,source_checked_at,kind,price_cents,currency,"
               "title,category,condition,description,place_name,lat,lon")
    old = {r["id"]: r for r in db("GET", dict(scope, id=ids(rows), select=columns))}
    stamp = now.isoformat()
    renewal = dict(source_checked_at=stamp, updated_at=stamp, expires_at=until.isoformat())
    add, close, hold, renew, edits = [], [], [], [], []
    for uid, fields in rows.items():
        row = old.get(uid)
        if not row:
            if fields and evidence == "verified":
                add.append(dict(fields, **origin, **renewal, id=uid))
            continue
        if (row["hidden_at"] or row["status"] != "available"
                or instant(row["source_checked_at"]) > now):
            continue
        expiry = instant(row["expires_at"])
        if fields is None or evidence == "gone":
            close.append(uid)
        elif evidence == "changed":
            if expiry > now:
                hold.append(uid)
        elif any(row[k] != value for k, value in fields.items()):
            edits.append((uid, fields))
        elif expiry > until or (expiry < until and expiry <= now + RENEW):
            renew.append(uid)

    counts = dict(add=len(add), close=len(close), hold=len(hold), renew=len(renew), edit=len(edits))
    if not apply:
        return counts

    def patch(name, keys, body):
        if keys:
            guard = dict(scope, id=ids(keys), hidden_at="is.null", status="eq.available",
                         source_checked_at="lte." + stamp, select="id")
            counts[name] += len(db("PATCH", guard, body)) - len(keys)

    patch("close", close, dict(status="closed", updated_at=stamp, source_checked_at=stamp))
    patch("hold", hold, dict(expires_at=stamp, updated_at=stamp, source_checked_at=stamp))
    patch("renew", renew, renewal)
    for uid, fields in edits:
        patch("edit", [uid], dict(fields, **renewal))
    if add:
        counts["add"] = len(db("POST", dict(on_conflict="id", select="id"), add))
    return counts


def sync(sources, apply=False, publisher=None, db=rest, now=None):
    reader = publisher or Publisher()
    failures = 0
    for source in sources:
        check_at = now or datetime.now(timezone.utc)
        if not instant(source["application_start"]) <= check_at < instant(source["expires_at"]):
            continue  # the public queries already enforce expires_at, even offline
        label = source["source_url"] + " " + source["edition"]
        try:
            records(source)
            evidence = reader.probe(source["documents"])
            counts = reconcile(source, evidence, check_at, apply, db)
            if evidence != "verified":
                print("::warning::Things source needs review", label, evidence)
            print("Things", "apply" if apply else "dry-run", label, evidence, counts)
        except Exception as exc:
            # Isolate publishers. Never print a response body, authorization or full request.
            print("::warning::Things check failed", label, type(exc).__name__, getattr(exc, "code", ""))
            failures += 1
    print("Publisher requests", reader.requests, "304s", reader.unchanged, "body bytes", reader.bytes)
    return int(failures > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write changes to reviewed imports")
    args = parser.parse_args()
    raise SystemExit(sync(json.loads(ROUNDS.read_text(encoding="utf-8")), args.apply))
