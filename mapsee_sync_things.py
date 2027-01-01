"""Sync reviewed public giveaways and sales to Things. Stdlib, dry by default.

Source files are evidence, never input text for listings. A changed application
notice, inventory or rules sheet removes the round from view pending review.
A failed probe cannot renew availability or turn an outage into a sale.
Akishima publishes a complete offers table alongside a separate wanted table.
Only the reviewed offers can renew. Never publish new rows automatically.
"""
import argparse
import gzip
import hashlib
import html
import io
import json
import os
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree

from mapsee_standing import ACCEPT_GZIP, rest_text
from robots_txt import Robots

ROUNDS = Path(__file__).with_name("things_rounds.json")
CITY = "https://www.city.yokohama.lg.jp/"
POLICY = CITY + "aboutweb/sitepolicy.html"
AKISHIMA = "https://www.city.akishima.lg.jp/"
BOARD = AKISHIMA + "kurashi/sumai/1001857.html"
BOARD_POLICY = AKISHIMA + "about/1006647.html"
CARDS = {AKISHIMA + f"kurashi/sumai/1001689/1001744/{number}.html": number
         for number in ("1001745", "1001746")}
MORETON = "https://www.moretonbay.qld.gov.au/"
NURSERIES = MORETON + "Services/Environment/Community-Nurseries"
NURSERIES_POLICY = MORETON + "Council/Governance/Copyright"
DDOT = "https://ddot.dc.gov/"
SEATS = DDOT + "freecarseat"
HELMETS = DDOT + "page/bicycle-program"
MPD = "https://mpdc.dc.gov/"
DISTRICTS = MPD + "book/telephone-and-contact-directory/telephone-and-contact-directory-3"
DC_ARTICLES = {SEATS: b"480952", HELMETS: b"474622", DISTRICTS: b"201652"}
DC_POLICY = "https://dc.gov/page/terms-and-conditions-use"
PARKS = "https://www.nps.gov/"
PARK_POLICY = PARKS + "aboutus/disclaimer.htm"
# One notice confirms no activity fee and names the participating desks.
# Each park's own fee and pickup notices still have to match. Publisher
# checks identical documents only once, even across different parks.
CAPITAL_RANGERS = PARKS + "thingstodo/nace-junior-ranger.htm"
PARK_PICKUPS = {
    PARKS + "klse/learn/kidsyouth/junior-ranger.htm": (
        ("klse",), PARKS + "thingstodo/klondike-gold-rush-junior-ranger-program.htm",
        PARKS + "klse/planyourvisit/fees.htm"),
    PARKS + "klse/planyourvisit/walking-tours.htm": (
        ("klse-map",), PARKS + "thingstodo/trail-to-treasure-walking-tour.htm",
        PARKS + "klse/planyourvisit/fees.htm"),
    # Printed information is available to all. The four free passes have
    # eligibility rules and stay in their original separate listing.
    PARKS + "places/outdoor-recreation-information-center.htm": (
        ("seattle-passes", "seattle-guides"),),
    PARKS + "thingstodo/junior-ranger-booklet-free.htm": (
        ("gree",), PARKS + "gree/planyourvisit/fees.htm"),
    PARKS + "wotr/learn/kidsyouth/junior-ranger.htm": (
        ("wotr",), PARKS + "wotr/planyourvisit/fees.htm"),
    PARKS + "frde/planyourvisit/basicinfo.htm": (
        ("frde-maps",), PARKS + "frde/planyourvisit/fees.htm"),
    # The same booklet is also distributed at Minidoka in Idaho.
    # Require the Washington station, the free booklet and the local fee notice.
    PARKS + "miin/learn/historyculture/bainbridgeisland.htm": (
        ("bainbridge",), PARKS + "miin/learn/kidsyouth/beajuniorranger.htm",
        PARKS + "miin/planyourvisit/visiting-the-bainbridge-island-memorial.htm"),
    # The booklet belongs to Glen Echo, but its weekday counter is in Virginia.
    PARKS + "glec/learn/kidsyouth/beajuniorranger.htm": (
        ("glec",), PARKS + "gwmp/learn/management/staffandoffices.htm",
        PARKS + "gwmp/planyourvisit/fees.htm"),
    # Same desk, different book. Share both office and access checks.
    PARKS + "gwmp/learn/kidsyouth/beajuniorranger.htm": (
        ("gwmp",), PARKS + "gwmp/learn/management/staffandoffices.htm",
        PARKS + "gwmp/planyourvisit/fees.htm"),
    CAPITAL_RANGERS: (("fowa",), PARKS + "fowa/planyourvisit/fees.htm"),
    PARKS + "keaq/planyourvisit/ranger-programs.htm": (
        ("keaq",), CAPITAL_RANGERS, PARKS + "keaq/planyourvisit/fees.htm"),
    PARKS + "mamc/learn/kidsyouth/beajuniorranger.htm": (
        ("mamc",), CAPITAL_RANGERS, PARKS + "mamc/planyourvisit/fees.htm"),
    PARKS + "oxhi/learn/kidsyouth/beajuniorranger.htm": (
        ("oxhi",), CAPITAL_RANGERS, PARKS + "oxhi/planyourvisit/fees.htm"),
    # Frederick Douglass lists both programs. The series notice confirms
    # the Civil War to Civil Rights cards are free at participating sites.
    PARKS + "frdo/learn/kidsyouth/index.htm": (
        ("frdo", "frdo-cards"), CAPITAL_RANGERS, PARKS + "frdo/planyourvisit/fees.htm",
        PARKS + "ande/learn/kidsyouth/tradingcards.htm"),
}
PARK_PAGES = set(PARK_PICKUPS).union(*(pages[1:] for pages in PARK_PICKUPS.values()))
UA = "MapseeAggregator/1.0 (+https://mapsee.me; events@mapsee.me) Things"
LEASE = timedelta(hours=48)
RENEW = timedelta(hours=24)
MAX_BYTES = 2_000_000


def park_digest(body):
    """Check the reviewed pickup or fee notice, excluding navigation and analytics."""
    start = b'<div id="main" role="main" class="MainContent">'
    if body.count(start) != 1 or body.count(b"Last updated:") != 1:
        return None
    main, _, footer = body.partition(start)[2].partition(b"Last updated:")
    # A video embed at Bainbridge adds a modal heading. Still reject a
    # second page title, duplicate document, or a modal without a title.
    headings = main.count(b"<h1") - main.count(b'<h1 class="modal-title"')
    if b"</html>" not in footer or headings != 1:
        return None
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", main.decode("utf-8"))
    text = " ".join(html.unescape(re.sub(r"<[^>]*>", " ", text)).split())
    return hashlib.sha256(text.encode()).hexdigest() if text else None


def district_digest(body, url):
    """Read the full reviewed DC article. No per-station fetch or contact storage."""
    start = b'<div id="content-start">'
    if body.count(start) != 1 or body.count(b"</article>") != 1:
        return None
    main, _, footer = body.partition(start)[2].partition(b"</article>")
    marker = b'<article data-history-node-id="' + DC_ARTICLES[url] + b'"'
    if (b"</html>" not in footer or main.count(marker) != 1 or main.count(b"<article ") != 1
            or main.count(b'<h1 ') != 1 or b'field-name-body' not in main
            or (url == SEATS and (main.count(b"<table") != 1 or main.count(b"</table>") != 1))):
        return None
    # Email masking and the site's navigation change on each request.
    # Only the visible text is evidence. Never retain the contact information.
    text = " ".join(html.unescape(re.sub(r"<[^>]*>", " ", main.decode("utf-8"))).split())
    return hashlib.sha256(text.encode()).hexdigest() if text else None


def voucher_status(body, doc):
    """Check the whole council offer including eligibility, application and pickup sites."""
    # The surrounding page includes a different telemetry script on every
    # request. The council confirms a voucher, never individual plant stock.
    start, end = b"<!--normalTemplateStart-->", b"<!--normalTemplateEnd-->"
    if body.count(start) != 1 or body.count(end) != 1 or b"</html>" not in body:
        return "deferred"
    content, marker, tail = body.partition(start)[2].partition(end)
    if not marker or b"</html>" not in tail:
        return "deferred"
    if (b"free native plant voucher" not in content
            or hashlib.sha256(content).hexdigest() != doc["sha256"]):
        return "changed"
    return "verified"


def card_stock(body, doc):
    """A distribution pause can end. Hold until the reviewed offer returns."""
    page = body.decode("utf-8", "replace")
    start = '<article id="content">'
    if start not in page or "</article>" not in page or "</html>" not in page:
        return "deferred"
    article = page.partition(start)[2].partition("</article>")[0]
    # The site rebuilds daily. Omit its update stamp, but include the intro,
    # where a special closure could precede the otherwise normal stock table.
    rules, end, _ = article.partition("<!-- ▲▲▲ END box ▲▲▲ --></div>")[2].partition("<h3>デザイン</h3>")
    if (not end or page.count(start) != 1 or rules.count("<h3>在庫状況</h3>") != 1
            or "<h3>在庫状況</h3>\n<p>在庫あり</p><h3>配布にあたって</h3>" not in rules
            or hashlib.sha256(rules.encode()).hexdigest() != doc["rules_sha256"]):
        return "changed"
    return "verified"


def board_offers(body, doc):
    """Return ID -> row digest only for a complete, reviewed Akishima table.

    The site rebuilds daily. Its Last-Modified is not the board revision.
    A stale edition, changed rules or unexpected structure cannot close a lot.
    """
    page = body.decode("utf-8", "replace")
    if '<article id="content">' not in page or "</article>" not in page or "</html>" not in page:
        return "deferred"
    revision = re.search(r'<meta name="modified_date" content="(\d{4})年(\d{1,2})月(\d{1,2})日">', page)
    if not revision or tuple(map(int, revision.groups())) < tuple(doc["reviewed_date"]):
        return "deferred"
    article = page.split('<article id="content">', 1)[1].split("</article>", 1)[0]
    heading, wanted = "<h2>ゆずります（無償）</h2>", "<h2>ゆずってください（無償）</h2>"
    if article.count(heading) != 1 or article.count(wanted) != 1:
        return "changed"
    rules, _, rest = article.partition(heading)
    rules = rules.partition("<h2>利用するには</h2>")[2]
    table, marker, _ = rest.partition(wanted)
    if not marker or hashlib.sha256(rules.encode()).hexdigest() != doc["rules_sha256"]:
        return "changed"
    # Parse only the small, well-formed table. Reject directives, hidden
    # rows and new layouts rather than treating a partial match as removal.
    if "<!" in table or "<?" in table or len(table) > 100_000:
        return "changed"
    try:
        root = ElementTree.fromstring(table.strip().replace("&times;", "×"))
    except ElementTree.ParseError:
        return "changed"
    if (root.tag != "table" or [x.tag for x in root] != ["thead", "tbody"]
            or [x.text for x in root.findall("thead/tr/th/p")] != ["番号", "品名", "寸法等"]):
        return "changed"
    offers = {}
    for row in root.find("tbody"):
        if (row.tag != "tr" or [x.tag for x in row] != ["td"] * 3
                or any(x.attrib or x.tag not in ("tr", "td", "p") for x in row.iter())):
            return "changed"
        cells = [" ".join("".join(cell.itertext()).split()) for cell in row]
        number = cells[0]
        if not all(cells) or number in offers or not re.fullmatch(r"\d{1,2}-\d+", number):
            return "changed"
        offers[number] = hashlib.sha256("\n".join(cells).encode()).hexdigest()
    return offers or "changed"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Publisher:
    """One robots check per host. No redirects, private headers or page crawling."""
    def __init__(self):
        # Moreton Bay serves 659,317 bytes of rules. At 500 KiB an unrelated
        # project rule was cut to /Serv. Parse the whole bounded response,
        # including any later refusals. get() rejects larger files outright.
        self.robots = Robots(self, timeout=8, max_bytes=MAX_BYTES)
        self.opener = build_opener(NoRedirect())
        self.requests = self.bytes = self.unchanged = 0
        self.blocked = set()

    def get(self, url, timeout=8, allow_redirects=False, headers=None):
        host = urlsplit(url).netloc
        moreton = url in (NURSERIES, MORETON + "robots.txt")
        park = url in PARK_PAGES or url == PARKS + "robots.txt"
        district = url in DC_ARTICLES or url in (DDOT + "robots.txt", MPD + "robots.txt")
        if (not (url.startswith(CITY) or url in (BOARD, AKISHIMA + "robots.txt") or url in CARDS or moreton or park or district)
                or host in self.blocked):
            raise ValueError("unapproved URL or publisher refused requests")
        self.requests += 1
        req = Request(url, headers={"User-Agent": UA, **(headers or {})})
        if url == BOARD or url in CARDS or moreton or park or district:
            req.add_header(*ACCEPT_GZIP)
        try:
            with self.opener.open(req, timeout=timeout) as response:
                data = response.read(MAX_BYTES + 1)
                self.bytes += len(data)
                size = response.headers.get("Content-Length")
                if len(data) > MAX_BYTES or (size and int(size) != len(data)):
                    raise ValueError("incomplete or oversized document")
                # Count wire bytes above. Limit decompressed bytes separately,
                # including the case where a single short response expands too far.
                encoding = response.headers.get("Content-Encoding", "").strip().lower()
                if encoding == "gzip":
                    with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
                        data = stream.read(MAX_BYTES + 1)
                    if not data or len(data) > MAX_BYTES:
                        raise ValueError("empty or oversized compressed document")
                elif encoding not in ("", "identity"):
                    raise ValueError("unexpected content encoding")
                return SimpleNamespace(status_code=response.status, content=data)
        except HTTPError as exc:
            exc.close()
            if exc.code in (401, 403, 429):
                self.blocked.add(host)
            return SimpleNamespace(status_code=exc.code, content=b"")

    def probe(self, documents, checked=None):
        # Two sellers can share a stock notice but have different pickup rules.
        # Share just the verdict for identical evidence during this sync.
        if checked is None:
            checked = {}
        for doc in documents:
            key = json.dumps(doc, sort_keys=True)
            if key not in checked:
                checked[key] = "deferred"  # don't retry a failed request within this run
                checked[key] = self._probe_document(doc)
            if checked[key] != "verified":
                return checked[key]
        return "verified"

    def _probe_document(self, doc):
        url = doc["url"]
        rule = self.robots.check(url)
        if (urlsplit(url).netloc in self.blocked or not rule["allowed"]
                or rule["status"] not in ("ok", "http404", "http410")):
            return "deferred"
        time.sleep(max(1.5, rule["crawl_delay"] or 0))
        # Validators collected along with the reviewed SHA-256. Never
        # remember a validator from a response we haven't verified.
        headers = {}
        if doc.get("etag"):
            headers["If-None-Match"] = doc["etag"]
            # The ward gives the compressed and identity representations
            # different ETags. Send the encoding reviewed with this validator.
            if doc.get("encoding") == "gzip":
                headers.update([ACCEPT_GZIP])
        elif doc.get("last_modified"):
            headers["If-Modified-Since"] = doc["last_modified"]
        response = self.get(url, headers=headers)
        if response.status_code == 304 and headers:
            self.unchanged += 1
            return "verified"
        if response.status_code in (404, 410):
            # A removed program page pauses pickup until the same program
            # is verified again. It isn't evidence of a completed sale.
            if url in PARK_PAGES or url in DC_ARTICLES:
                return "changed"
            return "gone"
        body = response.content
        if response.status_code != 200:
            return "deferred"
        if url == BOARD:
            return board_offers(body, doc)
        if url in CARDS:
            return card_stock(body, doc)
        if url == NURSERIES:
            return voucher_status(body, doc)
        if url in DC_ARTICLES:
            digest = district_digest(body, url)
            if not digest:
                return "deferred"
            return "verified" if digest == doc["notice_sha256"] else "changed"
        if url in PARK_PAGES:
            digest = park_digest(body)
            if not digest:
                return "deferred"
            if digest != doc["notice_sha256"]:
                print("Park notice differs", url, digest)
                return "changed"
            return "verified"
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
    board = source["source_url"] == BOARD
    if (not docs or docs[0]["url"] != source["source_url"]
            or not all(len(d["sha256"]) == 64 for d in docs)
            or not 1 <= len(source["items"]) <= 40):
        raise ValueError("check reviewed round and evidence")
    if source["source_url"] in PARK_PICKUPS:
        codes, *extra = PARK_PICKUPS[source["source_url"]]
        if ([d["url"] for d in docs[1:]] != extra or source["source_license_url"] != PARK_POLICY
                or any(len(d["notice_sha256"]) != 64 for d in docs)
                or source["currency"] != "USD" or tuple(i["id"] for i in source["items"]) != codes
                or any(i["price_cents"] != 0 for i in source["items"])):
            raise ValueError("check free park pickups and admission evidence")
    elif source["source_url"] in (SEATS, HELMETS):
        helmets = source["source_url"] == HELMETS
        codes = tuple(f"mpd-{n}d" for n in range(1, 8)) if helmets else ("dmv", "mpd")
        if ([d["url"] for d in docs] != ([HELMETS, DISTRICTS] if helmets else [SEATS])
                or source["source_license_url"] != DC_POLICY or source["currency"] != "USD"
                or any(len(d["notice_sha256"]) != 64 for d in docs)
                or tuple(i["id"] for i in source["items"]) != codes
                or any(i["price_cents"] != 0 for i in source["items"])):
            raise ValueError("check DDOT free distribution sites and eligibility")
    elif source["source_url"] == NURSERIES:
        if (len(docs) != 1 or source["source_license_url"] != NURSERIES_POLICY
                or len(source["items"]) != 1 or source["currency"] != "AUD"
                or source["items"][0]["id"] != "native-plant-voucher"
                or source["items"][0]["price_cents"] != 0):
            raise ValueError("check Moreton Bay voucher evidence")
    elif source["source_url"] in CARDS:
        if (len(docs) != 1 or source["source_license_url"] != BOARD_POLICY
                or len(docs[0]["rules_sha256"]) != 64 or len(source["items"]) != 1
                or source["items"][0]["id"] != CARDS[source["source_url"]]
                or source["items"][0]["price_cents"] != 0):
            raise ValueError("check Akishima card evidence")
    elif board:
        if (len(docs) != 1 or source["source_license_url"] != BOARD_POLICY
                or len(docs[0]["rules_sha256"]) != 64 or len(docs[0]["reviewed_date"]) != 3
                or any(i["price_cents"] != 0 or len(i["row_sha256"]) != 64 for i in source["items"])):
            raise ValueError("check Akishima offer evidence")
    elif (len(docs) < 2 or source["source_license_url"] != POLICY
          or not all(d["url"].startswith(CITY) for d in docs)):
        raise ValueError("check Yokohama round and evidence")
    location = {"address", "lat", "lon"}
    shared = bool(location.intersection(source))
    result = {}
    for item in source["items"]:
        key = "#".join((source["source_url"], source["edition"], item["id"]))
        uid = str(uuid.uuid5(uuid.NAMESPACE_URL, key))
        price = item["price_cents"]
        state = item.get("state", "available")
        if (uid in result or not item["id"] or type(price) is not int or price < 0
                or state not in ("available", "sold", "removed")):
            raise ValueError("bad listing identity, price or state")
        if state != "available":
            result[uid] = None
            continue
        # A municipal round can name one desk for the entire batch or one
        # public pickup location per item. Never splice two partial locations.
        if shared and location.intersection(item):
            raise ValueError("ambiguous pickup location")
        pickup = source if shared else item
        if (not location.issubset(pickup) or not isinstance(pickup["address"], str)
                or not pickup["address"].strip()
                or type(pickup["lat"]) not in (float, int) or not -90 <= pickup["lat"] <= 90
                or type(pickup["lon"]) not in (float, int) or not -180 <= pickup["lon"] <= 180):
            raise ValueError("check reviewed pickup location")
        # Match the public Things grid (migration 0246) before any HTTP
        # calls. Keep the reviewed pickup counter in the address.
        if any(pickup[k] != round(pickup[k], 3) for k in ("lat", "lon")):
            raise ValueError("review pickup coordinates on the three-decimal Things grid")
        result[uid] = dict(
            kind="give" if price == 0 else "sell", price_cents=price, currency=source["currency"],
            title=item["title"], category=item["category"], condition=None,
            description=item["details"] + "\n" + source["notes"],
            place_name=(pickup["address"] if source["source_url"] in (NURSERIES, SEATS, HELMETS) or source["source_url"] in PARK_PICKUPS
                        else source["source_name"] + "（" + pickup["address"] + "）"),
            lat=pickup["lat"], lon=pickup["lon"])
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


STATE_COLUMNS = "id,status,hidden_at,expires_at,source_checked_at"
LISTING_COLUMNS = STATE_COLUMNS + ",kind,price_cents,currency,title,category,condition,description,place_name,lat,lon"


def _park_snapshot(pickups, db):
    """Share one read of verified park pickups. Writes remain scoped to each notice."""
    if len(pickups) < 2:
        return {}
    expected = {uid: src["source_url"] for src, _, items in pickups for uid in items}
    if len(expected) > 40 or len(expected) != sum(len(items) for _, _, items in pickups):
        return {}
    name = pickups[0][0]["source_name"]
    if any(src["source_name"] != name for src, _, _ in pickups):
        return {}
    try:
        rows = db("GET", dict(owner_id="is.null", source_name="eq." + name,
                              source_license_url="eq." + PARK_POLICY, id=ids(expected),
                              select=LISTING_COLUMNS + ",source_url"))
        return {row["id"]: row for row in rows
                if row["source_url"] == expected[row["id"]]}
    except Exception as exc:
        # A failed batch or a missing ID still gets the usual per-source read.
        print("Things park snapshot unavailable, reading individually", type(exc).__name__)
        return {}


def reconcile(source, evidence, now, apply=False, db=rest, *, snapshot=None):
    """Only mutate this edition's imported IDs. Never unhide or reopen a closed row."""
    rows = records(source)
    states = {}
    if isinstance(evidence, dict) and evidence and source["source_url"] == BOARD:
        for uid, item in zip(rows, source["items"]):
            digest = evidence.get(item["id"])
            if digest is None:
                states[uid] = "gone"
            elif digest != item["row_sha256"]:
                states[uid] = "changed"
        evidence = "verified"
    if evidence not in ("verified", "gone", "changed", "deferred"):
        raise ValueError("unknown probe result")
    if evidence == "deferred":
        # Only a reviewed sold/removed state is conclusive during an outage.
        # Leave every other listing and its existing lease alone.
        rows = {uid: None for uid, fields in rows.items() if fields is None}
        if not rows:
            return {}
    until = min(instant(source["expires_at"]), now + LEASE)
    if not instant(source["application_start"]) <= now < until:
        return {}
    origin = {k: source[k] for k in ("source_url", "source_name", "source_license_url")}
    scope = {k: "eq." + value for k, value in origin.items()}
    scope["owner_id"] = "is.null"
    if snapshot and evidence == "verified" and rows.keys() <= snapshot.keys():
        old = snapshot
    else:
        columns = LISTING_COLUMNS if evidence == "verified" else STATE_COLUMNS
        old = {r["id"]: r for r in db("GET", dict(scope, id=ids(rows), select=columns))}
    stamp = now.isoformat()
    renewal = dict(source_checked_at=stamp, updated_at=stamp, expires_at=until.isoformat())
    add, close, hold, renew, edits = [], [], [], [], []
    for uid, fields in rows.items():
        state = states.get(uid, evidence)
        row = old.get(uid)
        if not row:
            if fields and state == "verified":
                add.append(dict(fields, **origin, **renewal, id=uid))
            continue
        if (row["hidden_at"] or row["status"] != "available"
                or instant(row["source_checked_at"]) > now):
            continue
        expiry = instant(row["expires_at"])
        if fields is None or state == "gone":
            close.append(uid)
        elif state == "changed":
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
    checked = {}
    pickups = []
    for source in sources:
        check_at = now or datetime.now(timezone.utc)
        if not instant(source["application_start"]) <= check_at < instant(source["expires_at"]):
            continue  # the public queries already enforce expires_at, even offline
        label = source["source_url"] + " " + source["edition"]
        try:
            items = records(source)
            try:
                evidence = reader.probe(source["documents"], checked)
            except Exception as exc:
                # Preserve the failed check signal while honoring reviewed closures.
                print("::warning::Things probe failed", label, type(exc).__name__, getattr(exc, "code", ""))
                failures += 1
                evidence = "deferred"
            else:
                if isinstance(evidence, dict):
                    reviewed = {i["id"]: i["row_sha256"] for i in source["items"]}
                    if evidence != reviewed:
                        print("::warning::Things offers changed", label)
                elif evidence != "verified":
                    print("::warning::Things source needs review", label, evidence)
            # Never delay a withdrawal, a hold or a reviewed sale for a batch.
            if (evidence == "verified" and source["source_url"] in PARK_PICKUPS
                    and all(items.values())):
                pickups.append((source, check_at, tuple(items)))
                continue
            counts = reconcile(source, evidence, check_at, apply, db)
            verdict = "offers" if isinstance(evidence, dict) else evidence
            print("Things", "apply" if apply else "dry-run", label, verdict, counts)
        except Exception as exc:
            # Isolate publishers. Never print a response body, authorization or full request.
            print("::warning::Things check failed", label, type(exc).__name__, getattr(exc, "code", ""))
            failures += 1
    snapshot = _park_snapshot(pickups, db)
    for source, check_at, _ in pickups:
        label = source["source_url"] + " " + source["edition"]
        try:
            counts = reconcile(source, "verified", check_at, apply, db, snapshot=snapshot)
            print("Things", "apply" if apply else "dry-run", label, "verified", counts)
        except Exception as exc:
            print("::warning::Things check failed", label, type(exc).__name__, getattr(exc, "code", ""))
            failures += 1
    print("Publisher requests", reader.requests, "304s", reader.unchanged, "body bytes", reader.bytes)
    return int(failures > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write changes to reviewed imports")
    args = parser.parse_args()
    raise SystemExit(sync(json.loads(ROUNDS.read_text(encoding="utf-8")), args.apply))
