"""Publisher opt-outs, keyed by exact source group identifiers (not names)."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, unquote

_SLUG = re.compile(r"[a-z0-9][a-z0-9_-]*")
_LOCALE = re.compile(r"[a-z]{2}(?:-[a-z]{2})?")
_PATH = Path(__file__).with_name("organizer_exclusions.json")

def load_exclusions():
    data = json.loads(_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"meetup"}:
        raise ValueError("Invalid organizer exclusion configuration")
    entries = data["meetup"]
    if not isinstance(entries, list) or any(
        not isinstance(s, str) or not _SLUG.fullmatch(s) for s in entries
    ) or len(set(entries)) != len(entries):
        raise ValueError("Invalid or duplicate Meetup exclusion slug")
    return frozenset(entries)

MEETUP_EXCLUSIONS = load_exclusions()

def meetup_slug(url, *, event_only=False):
    if not isinstance(url, str):
        return None
    try:
        p = urlsplit(url)
        if p.scheme.lower() not in {"https", "http"} or p.hostname not in {"meetup.com", "www.meetup.com"}:
            return None
        if p.username or p.password or p.port is not None:
            return None
        parts = [unquote(s).casefold() for s in p.path.strip("/").split("/")]
    except ValueError:
        return None
    # Only actual group/event paths, never a redirect or query-string mention.
    if len(parts) == 1 and not event_only:
        slug = parts[0]
    elif len(parts) == 2 and not event_only and _LOCALE.fullmatch(parts[0]):
        slug = parts[1]
    elif len(parts) == 3 and parts[1] == "events" and parts[2].isdigit():
        slug = parts[0]
    elif (len(parts) == 4 and _LOCALE.fullmatch(parts[0])
          and parts[2] == "events" and parts[3].isdigit()):
        slug = parts[1]
    else:
        return None
    return slug if _SLUG.fullmatch(slug) else None

def excluded_meetup(slug=None, event_url=None):
    field = slug.strip().casefold() if isinstance(slug, str) else None
    groups = {group for group in (field, meetup_slug(event_url, event_only=True))
              if group and _SLUG.fullmatch(group)}
    return len(groups) == 1 and groups <= MEETUP_EXCLUSIONS

def _organizer_urls(rec):
    details = rec.get("source_details") or {}
    organizer = details.get("organizer") if isinstance(details, dict) else None
    if isinstance(organizer, dict):
        yield meetup_slug(organizer.get("url"))
    for key in ("catalog_source_url", "ticket_url", "source_url", "url"):
        yield meetup_slug(rec.get(key), event_only=True)
    # The first URL is the sync's primary URL. Later links are evidence only
    # when their stored provider is Meetup, including across cache merges.
    primary = True
    for source in rec.get("sources") or []:
        if not isinstance(source, dict) or not source.get("url"):
            continue
        if primary or source.get("source") == "meetup":
            yield meetup_slug(source["url"], event_only=True)
        primary = False


def _excluded_identity(groups):
    known = {group for group in groups if group}
    return len(known) == 1 and known <= MEETUP_EXCLUSIONS


def excluded_record(rec):
    return _excluded_identity(_organizer_urls(rec))

def excluded_stored_row(row):
    # Legacy imports may lack source_details; the sync appends this exact marker.
    links = [] if row.get("catalog_source_url") else re.findall(
        r"^Tickets / info: (https?://\S+)[ \t\r]*$", row.get("description") or "", re.M)
    return _excluded_identity([*_organizer_urls(row), *(meetup_slug(link, event_only=True) for link in links)])
