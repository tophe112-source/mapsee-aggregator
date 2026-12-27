#!/usr/bin/env python3
"""
mapsee_supabase_sync.py — the production write_to_mapsee() for the live app.

Pushes aggregated public events (produced by mapsee_ingest.py into
mapsee_events.json) into Mapsee's Supabase `public.events` table as the
"mapsee" host account, so they appear in the Nearby map (events_near RPC).

It UPSERTs via PostgREST using the SERVICE ROLE key, idempotent on
(external_source, external_id) — so re-runs update in place, never duplicate.
Location is filled automatically by the events lat/lon trigger; ends_at is left
NULL (the app's effective_end() treats it as +6h).

PREREQUISITES
  1. Apply migration 0039_aggregated_events.sql.
  2. Create ONE host identity for the aggregator (a Supabase auth user —
     anonymous sign-in once, or a dedicated account). Use its profiles.id below.
  3. Environment (server-side only — never ship the service role key to a client):
        export SUPABASE_URL="https://<project>.supabase.co"
        export SUPABASE_SERVICE_ROLE_KEY="<service_role secret, NOT the anon key>"
        export MAPSEE_HOST_PROFILE_ID="<uuid of the aggregator's profiles.id>"

RUN  (on a host that can reach Supabase — e.g. your machine or CI, NOT the
      Cowork sandbox, whose network is proxy-blocked from Supabase):
        python mapsee_supabase_sync.py --store mapsee_events.json
        python mapsee_supabase_sync.py --store mapsee_events.json --dry-run   # print only

Typical pipeline (cron):
        python mapsee_ingest.py --city "Seattle" --sqlite-db /tmp/mapsee.db --store mapsee_events.json
        python mapsee_supabase_sync.py --store mapsee_events.json
"""
from __future__ import annotations
import argparse
import calendar
import functools
import hashlib
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from typing import Any, Dict, Iterable, List, Optional, Tuple

from mapsee_music_links import spotify_search_url, youtube_search_url, bandcamp_search_url, SpotifyResolver
from mapsee_ingest import clean_postal_code, normalize_agenda, LOCALIST_FINGERPRINT_PREFIX
from mapsee_organizer_exclusions import excluded_record

try:                                  # resolved against the REAL requests, once
    from requests.exceptions import RequestException as _TransportError
except Exception:                     # requests absent (import-only use): match nothing
    class _TransportError(Exception):
        """Placeholder so the except clauses below stay valid without requests."""

# Map an event's category (from Ticketmaster's segment, when carried) to a
# Mapsee FRONTEND category KEY — must match the keys in site/js/app.js CATEGORIES.
# The UI looks events up by key (catLabel/catEmoji), so a label like "Music"
# renders as "Other". Emit the key; the app supplies the label + emoji.
CATEGORY_KEYS = {
    "music": "music",
    "sports": "sports",
    # Performing arts / stage & screen live in their own 'theater' key now
    # (comedy, standup, plays, broadway, dance, film) — 'arts' stays visual arts.
    "arts & theatre": "theater",
    "arts & theater": "theater",
    "theatre": "theater",
    "theater": "theater",
    "film": "theater",
    "comedy": "theater",
    "festival": "music",
    "food": "food",
    "family": "kids",
    "miscellaneous": "other",
}
DEFAULT_CATEGORY_KEY = "other"   # unknown/unlabeled segment -> Other


MAPSEE_CATEGORY_KEYS = {"running", "fitness", "sports", "music", "food", "community", "party",
                        "market", "outdoors", "arts", "theater", "kids", "learning", "volunteer", "other"}


# Volunteer events hide inside generic civic buckets — a "Green Lake Litter Patrol"
# arrives from the city calendar tagged "community". Promote clearly-volunteer events
# onto the volunteer layer (rose pins) by keyword, but ONLY out of generic categories,
# so a stray word in a concert/theatre title can't hijack a strong one.
_VOLUNTEER_RX = re.compile(
    r"\b(volunteers?(?!\s+Park\s+Conservatory\b)|volunteering|clean[\s-]?ups?|stewardship|litter|"
    r"food\s?bank|habitat\s+restoration|mutual\s+aid|work\s+part(?:y|ies)|"
    r"trail\s+work|tree\s+planting|beach\s+clean|park\s+clean|blood\s+drive|"
    r"days?\s+of\s+service|working\s+bees?|bushcare)\b", re.I)   # AU/NZ: a work party
_PROMOTABLE_TO_VOLUNTEER = {"community", "learning", "outdoors", "other"}

# A DESCRIPTION THAT MENTIONS A VOLUNTEER IS NOT A CALL FOR ONE. The rule above
# reads a TITLE, where "Volunteer Shift", "Park Cleanup" and "Blood Drive" mean
# what they say. A description mostly names the people who RUN the event: "a
# trained therapy dog and volunteer handler" (Read to a Dog), "Math Club
# volunteers are available to help tutor", "Food is provided by Three Square
# Food Bank" (Kids Cafe, which lost the kids door to this), "the library will
# handle all the preparation and clean up", and Trumba's footer "Event Type:
# Service & Volunteering". So a description has to ASK: volunteers needed, sign
# up to volunteer, a volunteer session, a morning of service, or name the work
# itself. See _volunteer_hit.
_VOLUNTEER_CALL_RX = re.compile(
    r"\b(volunteers?\s+(?:are\s+|is\s+)?(?:needed|wanted|welcome|required)|"
    r"(?:looking\s+for|seeking|recruiting|needs?)\s+(?:\w+\s+){0,2}volunteers|"
    r"(?:sign(?:ed)?\s+up|register(?:ed)?|come|like|want)\s+to\s+volunteer|"
    r"become\s+an?\s+(?:\w+\s+){0,2}volunteer|community\s+service\s+hours|"
    r"(?:information|info|orientation|training)\s+(?:\w+\s+){0,2}for\s+(?:new\s+|prospective\s+)?"
    r"volunteers|"
    r"volunteer\s+(?:sessions?|shifts?|(?:service\s+)?hours|opportunit(?:y|ies)|orientation|"
    r"work\s?days?)|"
    r"(?:days?|morning|afternoon|weekend)\s+of\s+service|"
    r"habitat\s+restoration|work\s+part(?:y|ies)|working\s+bees?|trail\s+work|"
    r"tree\s+planting|litter\s+pick(?:ing|s)?|beach\s+clean[\s-]?ups?|"
    r"park\s+clean[\s-]?ups?|invasive\s+(?:plant\s+|species\s+|weed\s+)?(?:removal|pull)|"
    r"blood\s+drive)\b", re.I)


def _volunteer_hit(rec: Dict[str, Any]) -> bool:
    """Is this listing a volunteering shift? Any volunteer word in the title, or
    a call to volunteer in the description's opening (_DESC_SCAN_CHARS, where
    every other description rule reads). ONE predicate for the primary and the
    secondary, because a secondary puts the event on the volunteer door too."""
    # A building's opening hours are never a shift. NYC Aging names one older
    # adult centre for its sponsor, "Food Bank For New York City Older Adult
    # Center", and the title's food bank sent it to the volunteer door (1 of 455
    # facility rows, 2026-10-05). A store record carries `sources`, not `source`.
    src = rec.get("source") or ((rec.get("sources") or [{}])[0].get("source")) or ""
    if str(src).startswith("facility-hours:"):
        return False
    if _VOLUNTEER_RX.search(_strip_urls(rec.get("name") or "")):
        return True
    desc = (rec.get("description") or "")[:_DESC_SCAN_CHARS]
    return bool(_VOLUNTEER_CALL_RX.search(_strip_urls(desc)))


# What BACKS a keyword sweep's `volunteer` guess - see _refused_sweep_guess. The
# _KIDS_BACKING_RX shape: wider than _volunteer_hit because it can only KEEP a
# guess the sweep already made, never create one. Measured 2026-10-23 over the
# 12 metros: 38 Meetup rows were volunteer-primary, 31 failed _volunteer_hit,
# and 4 of those were real ("Friends in Need" x2 feeding the hungry, "NYC
# Feeding Program", "Creating Care Packages" for houseless neighbours). Not
# bare `volunt`: "a voluntary donation" kept an Evening Meditation.
_VOLUNTEER_BACKING_RX = re.compile(
    r"\bvolunteer\w*|\bfeed(?:ing)?\s+the\s+(?:hungry|homeless|needy)"
    r"|\bhand(?:ing)?\s+out\s+(?:meals|food)|\bcare\s+packages?\b"
    r"|\b(?:houseless|homeless|unhoused|rough\s+sleepers?)\b|\bfood\s+bank\b|\blitter\b"
    r"|\bclean[\s-]?up\b|bénévol\w*|freiwillig\w*|ehrenamt\w*|voluntari[oa]\w*|ボランティア",
    re.I)


# Comedy / standup / film / theater booked at a MUSIC venue inherit that venue
# feed's hardcoded "music" category. High-precision title signals move them onto
# the 'theater' layer. Kept tight (e.g. "comedy night/show", not a bare "comedy"
# that could be a band name) so a real concert is never miscast, and only from
# music/other — a strong existing category (sports, food…) is left alone.
# A PLAY IS NOT THE VERB. Bare `play` sat in this rule, and the theater
# SECONDARY reads descriptions, where the word is what children and mahjong
# players do: of the 2,448 listings in the 2026-09-28 corpus (40,920 distinct
# listings from 831 community and library feeds) that carried theater as a
# secondary, 2,039 carried it on a bare "play" alone - "Stay & Play", "play
# board games", "Toddler Play Time", "Mah-Jongg Mondays Free Play" - and a
# sample of 45 held no stage play at all. Only the phrases that make it a
# work count now: "a play", "the play", "a new play", "play reading". Of the
# 2,039, 24 still match: "Gloria" by Branden Jacobs-Jenkins, a campus
# premiere, a play reading, films "based on a play" - and one toddler
# storytime's "stay for the play!".
_THEATER_RX = re.compile(
    r"\b(stand[\s-]?up|comedy\s+(?:night|show|hour|special|showcase)|open\s+mic\s+comedy|"
    r"improv|sketch\s+comedy|burlesque|drag\s+(?:show|brunch|bingo|race)|"
    r"film\s+screening|movie\s+night|screening\s+of|play\s+readings?|"
    r"(?:a|the|new|this|one[\s-]act|stage|staged|original|award[\s-]winning)\s+play(?![/-])"
    r"(?!\s*(?:dates?|groups?|time|ground|room|area|space|days?|dough|ball|card|house|pen|mat|"
    r"kitchen|centre|center|equipment|based))|"
    r"broadway|matinee|one[\s-]?(?:wo)?man\s+show)\b", re.I)
_PROMOTABLE_TO_THEATER = {"music", "other"}


# NIGHTLIFE -> 'party'. Measured 2026-07-27: 'party' was a valid category key
# that NO adapter ever emitted and no rule ever created - so bar.ventures, whose
# whole identity is the crawl, opened onto an empty layer. Crawls, happy hours,
# trivia and karaoke are genuinely NOT concerts, so they add net-new supply
# rather than relabelling music. Promoted only out of generic buckets, and NEVER
# out of 'music': a DJ set is already a concert, and bar.ventures shows music
# anyway, so restealing it would just mislabel the general map.
_PARTY_RX = re.compile(
    r"\b(bar\s+crawl|pub\s+crawl|happy\s+hour|club\s+night|nightlife|"
    r"dance\s+part(?:y|ies)|silent\s+disco|block\s+part(?:y|ies)|"
    r"karaoke|trivia\s+night|quiz\s+night|bingo\s+night|"
    r"singles?\s+(?:night|mixer)|speed\s+dating|"
    r"launch\s+part(?:y|ies)|after[\s-]?part(?:y|ies)|"
    r"new\s+year'?s?\s+eve|nye\s+part(?:y|ies)|"
    r"rooftop\s+part(?:y|ies)|warehouse\s+part(?:y|ies)|"
    r"cocktail\s+(?:hour|night|class)|wine\s+tasting|beer\s+(?:tasting|festival)|"
    r"tap\s?takeover|pub\s+quiz)\b", re.I)
_PROMOTABLE_TO_PARTY = {"community", "food", "other"}

# A WALK ON NEW YEAR'S EVE IS NOT A NIGHT OUT. The American Volkssport
# Association's calendar (mapsee_ingest_ava) held 5 such rows of 120 on
# 2026-10-11 - "New Year's Eve Walk" at 3:30 pm from a Seattle church, "New
# Years Eve Day Walk #1" at 9 am in Savage, MD - and "new year's eve" alone made
# each a party and put a 5 km walk on bar.ventures. The date is the only
# nightlife word there, so a row whose every party match is New Year's Eve and
# whose TITLE names a walk, a hike, a 5k or 10k, a fun run, a bike ride, a swim
# or a plunge keeps its layer. A pub crawl on New Year's Eve still has "pub
# crawl" and is still a party, and "walk-ins welcome" is not a walk.
# THE ACTIVITY IS READ IN THE TITLE ONLY. A New Year's Eve gala whose blurb says
# "within walking distance of the light rail", "a short walk from the Metro" or
# "swim-suit optional hot tub" is still a night out (the review of 2026-10-12
# probed both: each lost its party secondary while the description was read).
# Every one of the 5 AVA rows names its walk in the title.
_NYE_RX = re.compile(r"new\s+year'?s?\s+eve", re.I)
_DAYTIME_ACTIVITY_RX = re.compile(
    r"\b(?:walk(?:s|ing)?(?![-\s]ins?\b)|hikes?|hiking|volksmarch\w*|5k|10k|fun\s+run|bike\s+ride|swim|"
    r"polar\s+plunge)\b", re.I)


def _nightlife(text: str, title: Optional[str] = None) -> bool:
    """_PARTY_RX over `text`, except a walk or a run whose only party word is
    the date. The activity is looked for in `title` (the text itself when no
    title is given: map_category passes the name alone)."""
    hits = [m.group(0) for m in _PARTY_RX.finditer(text or "")]
    if not hits:
        return False
    activity = _DAYTIME_ACTIVITY_RX.search(text if title is None else title)
    return not (all(_NYE_RX.fullmatch(h) for h in hits) and activity)


# Source prefixes of the community-centre timetable adapters. A lane swim or a
# seniors' bingo is not a show: without this the 70,953 PerfectMind sessions of
# 2026-10-03 would each have carried a "More on this show" web search and a
# violet big-venue pin (see to_row).
#
# NOR IS IT NIGHTLIFE. "Music: Karaoke, ages 60+" at 09:30 in a Toronto seniors'
# centre, "Karaoke" at a Helsinki senior centre at 11:00 and a PerfectMind
# "Zumba Party" all matched _PARTY_RX and reached bar.ventures: 16 Toronto, 44
# Linked Events and 150 PerfectMind rows on 2026-10-03/04. A community centre's
# timetable never earns the party door - not as a primary, not as a layer.
#
# Fairfax County's calendar (drupal-fullcalendar:), Montreal's Loisirs sessions
# and Philadelphia's Finder drop-ins joined 2026-10-05: a county's "Boo-gie"
# Halloween dance for families was the party row. Glen Echo Park is NOT here -
# its contra, swing and tango nights are the DC area's social dances, which is
# what the party door is for - and neither are the Revize town calendars, whose
# concerts and festivals are shows.
#
# Joined later on 2026-10-05, each measured: Barcelona's agenda at its centres
# cívics, casals and libraries (1,230 of 1,237 rows took the violet pin, all a
# web search, a centre's ping-pong group included); Hong Kong's SmartPlay
# walk-in sessions (all 2,009; LCSD's cultural programme, lcsd-culture, is an
# agenda of shows and stays out); civic facility opening hours (455 rows - a
# building's weekly hours, and without this every standing row's description
# changed daily, which --skip-unchanged cannot survive); and Madrid's sessions
# at its community places (madrid:centros; madrid:agenda is its shows), which
# write nothing while that config is parked.
CIVIC_TIMETABLE_SOURCES = ("toronto-rec", "toronto-earlyon", "linkedevents:", "perfectmind",
                           "drupal-fullcalendar:", "montreal-loisirs", "phl-parks",
                           "barcelona-agenda", "lcsd-smartplay", "facility-hours:",
                           "madrid:centros")


def _from_civic_timetable(rec: Dict[str, Any]) -> bool:
    src = rec.get("source") or ((rec.get("sources") or [{}])[0].get("source")) or ""
    return str(src).startswith(CIVIC_TIMETABLE_SOURCES)


# KIDS. Measured 2026-07-27: exactly ONE 'kids' event existed across six major
# metros, because only Ticketmaster's rare "family" segment mapped to it - while
# storytimes, family days and children's workshops sat in community/learning.
# Promoted out of generic buckets so the Kids filter reflects what is actually
# happening for families.
# The single largest source of children's programming in the catalogue is the
# public library, and every one of the 58 library feeds in ics_sources.json is
# filed `learning` — correctly, because that is what the calendar as a whole is.
# So this rule is what decides whether `kids` gets any supply at all, and it was
# missing a third of it.
#
# Measured 2026-08-16 over 1,347 distinct live titles from eight public library
# feeds (Fairfax, Arlington VA, Arlington TX, Beverly Hills, Chester County,
# Montgomery County, Brookline, Denver): 124 promoted, and 132 more were plainly
# children's or teen events that did not. The gaps were systematic, not random:
#
#   • TEEN/TWEEN was absent altogether — the single biggest miss. "Teen Book
#     Club", "Tween Crafternoon", "Dungeons & Dragons for Tweens/Teens".
#   • `lego\s+(?:club|build)` missed "LEGO in the Library", "LEGO Fun Time",
#     "Lego Free Play" — the programme is usually named after the brick alone.
#   • `baby\s+(?:time|rhyme|song)` missed "Baby Lap Sit", "Baby Steps",
#     "Bouncing Babies".
#   • "Read to the Dog" is a staple US library literacy programme and matched
#     nothing at all.
#
# Also here: an explicit AGE RANGE ("ages 4-18", "grades K-2"), which is how a
# library says "this is for children" without using any of the words above.
#
# THE RANGE MUST START BELOW 18, and that bound is the whole rule. Written for a
# library title it read as "an age bracket is a children's signal"; used as a
# SECONDARY it also reads DESCRIPTIONS, and an adult listing states its bracket
# there far more often than a library states one anywhere. Measured 2026-09-13
# over 2,000 live event pages sampled from mapsee.me's own sitemaps: _KIDS_RX
# fired on 42, the age range was what fired on 18, and **18 of those 18 had a
# low end of 18 or more** — every one a speed-dating listing enumerating its
# brackets ("Ages 18-32", "Ages 28-40"), none of them a children's programme.
# Zero real children's ranges were lost to the bound, because a library writes
# "ages 4-18" and "grades K-2" and never "ages 30-46". The reported one was
# "Seattle Gay Online Speed Dating", on plansie's kids layer.
#
# PLURALS AND SUFFIXES, SPELLED OUT: the group's trailing \b is the bug the
# outdoors and fitness rules already record, and it had bitten here too.
# `activit` could never match anything, because every real title goes on to
# "Activities" and the boundary refused the "i"; "Family Movies", "Kids Crafts"
# and "Summer Reading Kickoff" missed the same way. Counted 2026-09-28 over
# 40,920 distinct listings from 831 feeds: "Family Movies" alone was 16 of them.
_KIDS_RX = re.compile(
    r"\b(story\s?times?|"
    r"family\s+(?:days?|fun|friendly|workshops?|concerts?|steam|stem|storytimes?|movies?|games?|"
    r"crafts?|nights?|hours?)|"
    r"kids?\s+(?:clubs?|crafts?|workshops?|class(?:es)?|hours?|days?|camps?|activit(?:y|ies))|"
    r"children'?s?\s+(?:workshops?|hours?|programs?|programmes?|crafts?|stor(?:y|ies)|activit(?:y|ies))|"
    r"toddlers?|preschool(?:ers?)?|pre[\s-]?k\b|baby\s+(?:time|rhymes?|songs?)|rhyme\s?time|"
    r"puppet\s+shows?|petting\s+zoo|face\s+painting|egg\s+hunts?|"
    r"lego\s+(?:club|build)|youth\s+(?:programs?|workshops?|clubs?)|"
    r"t(?:w)?eens?|teenagers?|"
    r"(?:baby|babies)\s+(?:bounce|lap\s?sit|steps|play|sign)|"
    r"(?:baby|babies|toddlers?|grown[\s-]?ups?|caregivers?|parents?|dads?|moms?|mums?)\s*(?:and|&|\+|n['’]?)\s*me|"
    r"bouncing\s+babies|"
    r"lego|duplo|brick\s+(?:club|build|night)|"
    r"read\s+(?:to|with)\s+(?:a\s+|the\s+)?(?:dog|therapy\s+dog|teen)|"
    r"minecraft|pok[eé]mon|anime\s+club|"
    r"homeschool|"
    # SCOPED, like every other ambiguous word in this rule, and for the same
    # reason: "infant" is a word people use ABOUT a person, not a statement
    # about who an event is for. Bare, it produced 3 matches across the same
    # 2,000 live pages and all 3 were wrong — a Red Cross certification class
    # ("respond to adult, infant and child victims") and a book group on
    # Beloved ("an enslaved woman who killed her infant daughter"). Zero were
    # real. A library names the session, the way it does for baby and toddler
    # ones a line above: Infant Massage, Newborn Group, Infants & Toddlers.
    r"(?:infants?|newborns?)\s*(?:&|and|/|\+)\s*(?:toddlers?|parents?|caregivers?|carers?)|"
    r"(?:infant|newborn)s?\s+(?:time|stor(?:y|ies)|story\s?time|massage|care|class|group|"
    r"playgroup|play|music|swim|sensory|support|feeding|rhyme|sign)|"
    r"youth\s+(?:crew|group|night|craft|art|writing|hangout)|"
    r"sensory\s+(?:play|story)|messy\s+play|tummy\s+time|"
    r"summer\s+reading\s+(?:kick[\s-]?off|programs?|club)|"
    # HOW A LIBRARY STATES THE AGE IN A TITLE, beyond "ages 4-8": McKinney's
    # LibCal writes "Baby & Me (0-10 Months)", "Mad Science (K-5th Grade)",
    # "Art Challenge (6th-12th Grade)"; Midlothian "for ages 2 to 3" and
    # "2- to 5-year-olds". This rule reads descriptions too, where "a 1-2 year
    # commitment", "3-6 months" and "payment over up to 12 months" are not
    # ages, so a bare range counts only in parentheses or when it says OLD: a
    # range from birth or 0, or one in months that ends in years, is always an
    # age. Years must start by 12 and end by 18, as _KIDS_INTL_RX draws it,
    # and "ages N-M" must end by 24: a working bee "for ages 5 to 95" is
    # everyone's.
    r"ages?\s+(?:1[0-7]|\d)\s*(?:[-–]|to)\s*(?:1\d|2[0-4]|\d)(?!\d)|grades?\s+[kK0-9]|"
    r"(?:k|pre-?k|\d{1,2}(?:st|nd|rd|th)?)\s*(?:[-–]|to|through)\s*\d{1,2}(?:st|nd|rd|th)?\s+grades?|"
    r"(?:birth|newborns?|0)\s*(?:[-–]|to|through)\s*\d{1,2}\s*(?:months?|mos?|years?|yrs?)|"
    r"\d{1,2}\s*(?:months?|mos?)\s*(?:[-–]|to|through)\s*\d{1,2}\s*(?:years?|yrs?)|"
    r"(?<=\()\d{1,2}\s*(?:months?|mos?)?\s*(?:[-–]|to)\s*\d{1,2}\s*(?:months?|mos?)(?=\s*\))|"
    r"(?<=\()(?:1[0-2]|\d)\s*(?:[-–]|to)\s*(?:1[0-8]|\d)\s*(?:years?|yrs?)(?=\s*\))|"
    r"(?:infants?|babies|children|kids)\s+(?:\w+\s+)?up\s+to\s+\d{1,2}\s+months|"
    r"(?:1[0-2]|\d)\s*(?:[-–]\s*(?:to\s*)?|to\s+)(?:1[0-8]|\d)[\s-]*(?:years?|yrs?)[\s-]*olds?)\b", re.I)

# The same widening that catches "LEGO in the Library" catches "Adult LEGO®
# Club", which is a real listing on a real library calendar — libraries run the
# identical programme for grown-ups and say so in the title. Checked only
# against the kids promotion, and only ever to WITHHOLD it, so it can move
# nothing off the layer it is already on.
#
# THE TWO AGE GATES IN IT COULD NEVER FIRE. `18\+` and `21\+` sat inside a
# trailing `\b`, and `+` is not a word character — so the boundary demanded a
# letter or digit immediately after the plus sign, which is exactly what an age
# gate never has. Measured 2026-09-13: "Ages 18+", "21+ only" and "18+ event"
# all returned no match, i.e. both alternatives were dead text from the day
# they were written. They are out of the `\b(...)\b` group now. A senior
# bracket like "Ages 55+" is still not matched HERE, deliberately — that is
# a description shape, and _ADULTS_ONLY_RX below is what reads it.
#
# Dating is here for the same reason "Adult LEGO Club" is: a speed-dating night
# is the adults' version of a listing whose vocabulary otherwise reads young.
# Scoped, not bare — "dating" alone matches "Teen Dating Violence Awareness",
# which is a real library programme and genuinely for teenagers.
_NOT_FOR_KIDS_RX = re.compile(
    r"\b(?:adults?|adult[\s-]only|grown[\s-]?ups?|seniors?|"
    r"speed\s+dating|singles?\s+(?:night|mixer|event|party|social|meetup))\b"
    r"|(?:18|19|20|21)\+"
    # The same statement in the languages _KIDS_INTL_RX reads, as PHRASES:
    # "Spectacle pour enfants ...adultes bien sûr bienvenus !" is a children's
    # show that says grown-ups may come too, and a bare "adultes" would have
    # withheld it. Speed dating in Spanish is here because it was ON the kids
    # layer: four "CITAS RÁPIDAS ... Solteros/as de 48 a 59 años" in Barcelona,
    # 2026-09-24.
    r"|\bf[üu]r\s+erwachsene|\bpour\s+(?:les\s+)?adultes|\badultes\s+uniquement"
    r"|\bpara\s+adultos|\bsolo\s+adultos|\bper\s+adulti|\bvoor\s+volwassenen"
    r"|\bf[öo]r\s+vuxna|\bfor\s+voksne|\baikuisille|\bdla\s+doros[łl]ych"
    r"|\bpro\s+dosp[ěe]l[ée]|大人限定|大人向け|大人のみ|成人限定"
    r"|\bcitas\s+r[áa]pidas|\bsolter[oa]s\b", re.I)

# KIDS, IN THE LANGUAGES THE MAP ACTUALLY SPEAKS. _KIDS_RX is English, and the
# kids door is the emptiest on the map because of it. Measured 2026-09-24 with
# categories_near over the 261 swept metros, next 14 days: fewer than 5 kids
# events in 178 of them, none at all in 108 - Germany 13 of 14 metros thin
# while its median metro held 243 community events, France 12 of 13 with 265.
# The supply was not missing, it was unlabelled, which is fleabop's lesson one
# door along (`Flohmarkt` and `brocante` are why _MARKET_RX has loanwords).
#
# Every term below was counted over 18,137 distinct live titles from 60 metros
# in 13 languages (events_near, promotable categories, three weekly windows)
# and every hit was read. The corpus decided the SHAPE as much as the words:
#   - bare `enfants` is 5 job adverts in 18 (childcare-worker recruitment, a
#     children's hospital hiring), so French says "pour enfants";
#   - bare `famille` is honey brands and home-care training, and bare
#     `Familien...` is family-constellation therapy, genealogy and counsellor
#     training, so family words are the listed compounds that meant an outing;
#   - `Kita` was Tokyo's Kita ward every single time, `baby foot` is French
#     for table football, `Born`/`Quickborn` are German place names, and
#     "Big Bruce & the Retro Kids" is a band, so none of those are here;
#   - all 35 Spanish age ranges were ADULT brackets ("20-45 años"), so an age
#     range must start at 12 or under and end by 18, and only the French forms
#     scored at all - and never "3 à 5 ans d'expérience", a job advert's range
#     on a map that carries French recruitment sessions by the dozen.
# A word that scored zero is absent however obvious it looks (bambini,
# crianças, cuentacuentos, Vorlesestunde) - the same rule as `bandshell` in
# the music secondary. Add one when a corpus shows it.
#
# TITLE ONLY, for the primary AND the secondary. In a description these words
# are prices, not audiences: "gratuit pour les enfants de moins de 12 ans" is on
# every other concert page, and "Kinder bis 6 Jahre frei" on every German one.
_KIDS_INTL_RX = re.compile(
    # French
    r"\b(?:pour|avec)\s+(?:les\s+)?(?:jeunes\s+|petits\s+)?enfants?\b|\bparents?[\s-]+enfants?\b"
    r"|\benfants\s+uniquement\b|\bjeune[\s-]public\b|\bheure\s+du\s+conte\b|\btout[\s-]petits\b"
    r"|\b(?:ateliers?|visites?|spectacles?|mercredis|samedis|dimanches|danse|lectures?)\s+en\s+famille\b"
    r"|\bvisites?\s+familiales?\b"
    r"|\b(?:d[èe]s|[àa]\s+partir\s+de)\s+[1-9]\s*ans\b(?!\s*d['’]\s*(?:exp|anc))"
    r"|\b(?:1[0-2]|[0-9])\s*(?:[-–/]|[àa])\s*(?:1[0-8]|[0-9])\s*ans\b(?!\s*d['’]\s*(?:exp|anc))"
    # Catalan / Spanish / Portuguese - the accent is required: `bebe` is "drink"
    r"|\bhora\s+del\s+(?:conte|cuento)\b|\ben\s+fam[íi]lia\b|\b(?:b[ée]bé|bebê)s?\b"
    # German / Dutch
    r"|\bf[üu]r\s+(?:kinder|kids|familien)(?![\w-])|\beltern[\s-]kind\b|\bkrabbel|\bkasperl(?:e|theater)?\b"
    r"|\b(?:klein)?kinder[\s-]*(?:theater|bibliothee?k|bücherei|club|clubhaus|haus|hof|treff|treffen"
    r"|zentrum|freizeit\w*|kirche|gottesdienst|park|disco|schnupper\w*|hüeti)"
    r"|\bkinder[\s-]+(?:und|&)\s+jugend(?:zentrum|club|haus|treff|einrichtung|liche\b)"
    r"|\bfamilien[\s-]*(?:zentrum|haus|treff|führung|gottesdienst|chor|bereich|begegnungs\w*)"
    r"|\bjugend(?:zentrum|club|treff|treffen|haus|caf[eé]|raum|freizeit\w*|arbeit|bibliothek|kulturhaus)"
    r"|\bhaus\s+der\s+jugend\b|\bkinderen\b|\bjeugd(?:huis|club|punt)"
    # Nordic, Finnish, Polish, Czech, Italian
    r"|\bf[öo]r\s+barn\b|\bfamiljetr[äa]ff|\bbaby[\s/-]*(?:club|klub|caf[eé]|f[öo]r[äa]ldracaf[eé]|dans"
    r"|salmesang|meet[\s-]?ups?)|\bbørne(?:gudstjeneste|nes\b|ne\s+synger)"
    r"|\blapsille\b|\blasten(?:tapahtuma|\s+oma\b)|\bperhe(?:sport\w*|liikun\w*|kahvila|talo)"
    r"|\bvauva(?:kerho\w*|treff\w*)"
    r"|\bdla\s+dzieci\b|\bwarsztaty\s+rodzinne\b|\brodzinnie\b|\bbajkow\w+"
    r"|\bpro\s+d[ěe]ti\b|\bpro\s+rodiny\b|\bdei\s+ragazzi\b|\bper\s+le\s+famiglie\b"
    # Japanese
    r"|子ども|子供|こども|キッズ", re.I)

# What BACKS a keyword sweep's `kids` guess, which is a different question from
# what may PROMOTE an event onto the layer - see _refused_sweep_guess. Wider
# than _KIDS_RX because it can only ever KEEP a guess the source already made,
# never create one: "Family Picnic ~ International Mom & Kids Circle" and
# "English-Speaking Parents & Kids (children aged 3-8)" are real Meetup
# children's events that _KIDS_RX does not match. Not bare `family` - that is
# the very keyword that fetched "Family Constellations" - and not bare `child`,
# which is how "Healing the Inner Child" reads.
_KIDS_BACKING_RX = re.compile(
    r"\b(?:kids?|children|toddlers?|babies|preschoolers?|little\s+ones|strollers?"
    r"|(?:parents?|moms?|mums?|dads?|caregivers?)\s*(?:&|and|\+|with)\s*(?:kids?|children|tots?|little\s+ones|toddlers?|babies))\b",
    re.I)

# The guard the SECONDARY may use, which is a different question. The rule above
# reads a TITLE, where a bare "adult" is a statement about who the event is for.
# The kids secondary reads the description, where it is usually a statement about
# who else is in the room — and over the same 2,000 live pages, applying the
# title guard to descriptions would have withheld the layer from three rows of
# which one, "Homeschool Days", is unambiguously a children's event: its blurb
# prices "Students (4 – 18): $15" beside "Adults (19 & older): $22.50". A price
# table is not an age policy.
#
# So this is only the phrases that can mean nothing except "this event is for
# adults", each one carrying its own age or its own format. Same shape as
# _NOT_A_MARKET_RX and _FITNESS_METAPHOR_RX: narrow, listed, and only ever
# withholding.
_ADULTS_ONLY_RX = re.compile(
    r"\badults?[\s-]only\b|\b(?:18|19|20|21)\+|"
    r"\bages?\s+(?:1[89]|[2-9]\d)\+|"
    r"\b(?:must\s+be|aged?)\s+(?:at\s+least\s+)?(?:18|19|20|21)\s*(?:\+|or\s+(?:over|older|above)|and\s+(?:over|older|above)|years?)|"
    r"\bover[\s-](?:18|21)s?\b|\bno\s+(?:one\s+)?under\s+(?:18|21)\b|\bno\s+minors\b|"
    r"\bspeed\s+dating\b|\bsingles?\s+(?:night|mixer|event|party|social|meetup)\b", re.I)

# ENGLISH WORDS THAT NAME A CHILDREN'S AUDIENCE ONLY WHEN THEY ARE IN A TITLE,
# the same reasoning as _KIDS_INTL_RX: in a description "kids" is a price ("kids
# under 12 free") or who else may come, and in a title it is who the event is
# for. Read over 40,920 distinct listings from 831 community and library feeds
# (2026-09-28), every term below scored and every hit was read:
#   - bare `kids` was the biggest single miss: 153 distinct titles in 87 feeds
#     reached no kids door ("STEAM for Kids", "Kids Café", "Ukulele for Kids",
#     Deschutes Land Trust's "Nature Kids"). 9 were wrong, and 8 of those are
#     talks for the PARENTS ("AI and Your Kids", "Parenting Kids in Turbulent
#     Times"), a toy drive or "Kids Eat Free", which _ABOUT_KIDS_RX withholds;
#     the ninth is a lecture, "Leave Them Kids (and Retirees) Alone!". Not the
#     singular: `kid` is Kid Rock, The Karate Kid and Ugly Kid Joe;
#   - a `little`, `mini`, `young` or `junior` word only with the noun that
#     makes it a children's programme: "Little Explorers" 20, "Little Learners"
#     15, "Mini Makers" 7, "Junior Scientists". Not bare: Little Women, Little
#     Shop of Horrors, Little Falls, Young Frankenstein, MLK Jr. Day, Young at
#     Heart (a seniors' club), the Junior Women's Club;
#   - babies with a library's word for them ("Book Babies", "Library Babies",
#     "Books and Babies"), tots and tykes, playgroups and playdates, "Tales for
#     Twos and Threes";
#   - `family` with an activity, never alone: "Family Art Lab", "Family Dance
#     Party", "Family Sunday", while "Family History", "Family Law" and "The
#     Family Stone" are not for children - nor a university's "Family Weekend",
#     which is the students' parents, nor "Writing Family Stories".
# Never from a performance primary - see _NO_KIDS_TITLE_SECONDARY_FROM.
_KIDS_TITLE_RX = re.compile(
    r"\b(?:kids|kid['’]s|kids['’])(?![\w'’])|"
    r"\bfor\s+(?:young\s+)?families\b|"
    r"\blittle\s+(?:(?:nature|history|art|science|music|lego)\s+)?(?:ones|hands|sprouts?|explorers?|"
    r"learners?|readers?|creators?|makers?|artists?|scientists?|listeners?|builders?|crafters?|"
    r"cooks?|chefs?|movers?|lifeguards?|lifesavers?|brushes|stompers)\b|"
    r"\bmini\s+(?:makers?|painters?|chefs?|scientists?|explorers?)\b|"
    r"\byoung\s+(?:explorers?|scientists?|children|audiences?|artists?|readers?|learners?|makers?|"
    r"naturalists?)\b|"
    r"\b(?:junior|jr\.?)\s+(?:book\s+club|police|explorers?|artists?|scientists?|steam|stem|kitchen|"
    r"chefs?|rangers?|naturalists?|robotics|makers?)\b|"
    r"\b(?:books?|library|lap|rhyme|music|sign(?:ing)?|story|parents?|mums?|moms?|mothers?)\s*"
    r"(?:(?:and|&|\+|with|for)\s*)?babies\b|\bfor\s+babies\b|"
    r"(?<!tater\s)\b(?:tiny\s+)?(?:tots|tykes)\b|"
    r"\bplay\s?groups?\b|\bplay\s?dates?\b|"
    r"\btwos\s*(?:&|and|\+|n)\s*threes\b|\b(?:for|with)\s+twos\b|\bterrific\s+twos\b|"
    r"\bstroller\s+(?:walks?|strides?|derby|tours?)\b|"
    r"\bfamily\s+(?:art|arts|dance|festival|fest|music|literacy|sundays?|saturdays?|fridays?|"
    r"colou?ring|yoga|films?|puzzles?|chess|nature|science|makerspace|board\s+games?|picnic|"
    r"story\s+hours?|books?|zines?|bingo|trivia|skate|swim|hikes?|walks?|campout|"
    r"paint\w*|pottery|cooking|lego|tours?|drop[\s-]?in|programs?|programmes?|play|playtime)\b",
    re.I)

# A band called "Retro Kids" and a play called "The Kids Are Alright" are names,
# the rule _NO_FITNESS_SECONDARY_FROM applies to "The Rowing Club".
_NO_KIDS_TITLE_SECONDARY_FROM = {"music", "theater", "party"}

# A TALK FOR THE PARENTS NAMES THE CHILDREN, and every kids word then fires on
# it. "Parenting Your Toddler" was PROMOTED to kids by `toddler`; with bare
# `kids` added, "AI and Your Kids: An Open Conversation", "Parenting Kids in
# Turbulent Times" and "How to Launch Financially Independent Kids" would have
# followed, and so would "Firefighters for Kids Toy Drive", where the children
# are who the toys are FOR. Only phrases that make the children the topic or
# the beneficiary, so "Storytime with Your Toddler" is untouched. Checked with
# the title guard, and like it only ever withholds.
_ABOUT_KIDS_RX = re.compile(
    r"\b(?:parenting|raising|teaching|helping|launch\w*|protecting|supporting|talking\s+(?:to|with))\s+"
    r"(?:\w+\s+){0,2}(?:kids|children|child|teens?|tweens?|toddlers?|famil(?:y|ies))\b|"
    r"\b(?:and|&)\s+your\s+(?:kids|children|child|teens?|tweens?)\b|"
    r"\bparents?\s+of\s+(?:\w+\s+){0,3}(?:kids|children|teens?|tweens?)\b|"
    r"\bparent\s+caf[eé]\b|\bnot\s+just\s+for\s+kids\b|\bkids\s+eat\s+free\b|"
    r"\b(?:toy|coat|book|food|supply|school\s+supplies|diaper|clothing)\s+drive\b|"
    # and a title that says the children are NOT coming: "Brunch Club (no
    # kids!)", "Kids-Free Night Out". Here and not in the title guard, because
    # the co-audience exception below would read the word "kids" as a child.
    r"\bno\s+kids\b|\bkids?[\s-]free\b|\bwithout\s+(?:the\s+|your\s+)?kids\b|\bchild[\s-]?free\b", re.I)

# THE TITLE GUARD WAS ONLY EVER ASKED ABOUT THE PRIMARY, so "LEGO for Adults",
# "Adult Story Time -- Ghost Stories" and "Adults Read YA Book Club" kept `kids`
# as a SECONDARY off the very words the guard had refused to promote them on.
# Of the 85 listings in the 2026-09-28 corpus whose title says adult, senior
# or grown-up and still reached kids, 25 were for adults alone; the rest also
# named a young audience in the same title - "Teen & Adult Crochet Club",
# "Grown Ups & Me Halloween Storytime", "Fun soccer for seniors and kids" -
# and those keep it. "Adult 101" is LA County's life-skills series for teens,
# "Young Adult" is a library's word for them, and "Donuts with Grown Ups Story
# Time" brings the child.
_KIDS_CO_AUDIENCE_RX = re.compile(
    r"\b(?:kids?|children|child|teens?|tweens?|youth|famil(?:y|ies)|toddlers?|bab(?:y|ies)|"
    r"preschool\w*|grades?|ages?\s+\d|adult(?:ing)?\s+101|young\s+adults?|"
    r"with\s+(?:your\s+|a\s+|their\s+)?grown[\s-]?ups?)\b|(?:&|\band)\s*me\b", re.I)

_PROMOTABLE_TO_KIDS = {"community", "learning", "arts", "outdoors", "other"}


# FITNESS. The gap wegosie.com exposed: a community yoga class, a beginners'
# climbing night and a Saturday bootcamp all arrived tagged 'community',
# 'learning' or 'other', so a lens about moving your body opened onto almost
# nothing. This promotes them onto their own layer.
#
# Precision matters more here than anywhere else because the vocabulary overlaps
# other categories badly:
#   • "boxing" is also Boxing Day       • "spin"/"row"/"ride" are common words
#   • "walk"  is also an ART walk       • "class" is also a LEARNING class
# So single ambiguous words are always qualified, and the whole rule only fires
# out of generic buckets — a real sports fixture or a concert is never restolen.
_FITNESS_RX = re.compile(
    r"\b(yoga|vinyasa|hatha|ashtanga|pilates|barre\s+class|zumba|aerobics|"
    r"tai\s?chi|qi\s?gong|"
    r"hiit\b|crossfit|calisthenics|kettlebell|bootcamp|boot\s+camp|"
    r"strength\s+training|weight\s+training|circuit\s+training|"
    r"spin\s+class|spinning\s+class|indoor\s+cycling|"
    r"fitness\s+(?:class|session|challenge)|workout|exercise\s+class|"
    r"martial\s+arts|karate|judo|jiu[\s-]?jitsu|taekwondo|kickboxing|muay\s+thai|"
    r"boxing(?!\s+day)|"
    r"rock\s+climbing|bouldering|climbing\s+(?:gym|night|session)|"
    r"group\s+(?:ride|walk)|bike\s+ride|cycling\s+club|gran\s+fondo|charity\s+ride|"
    r"walking\s+(?:club|group)|"
    r"lap\s+swim|open\s+water\s+swim|masters\s+swim|swim\s+lesson|"
    r"triathlon|duathlon|obstacle\s+race|tough\s+mudder|spartan\s+race|"
    r"rowing\s+club|learn\s+to\s+row|erg\s+session|"
    r"snowshoe|cross[\s-]?country\s+ski|ski\s+(?:trip|club|day|tour)|snowboard)\b", re.I)
# NOT promotable out of 'outdoors': a hike or a ski trip should keep its green
# pin and stay on the outdoors layer — it reaches wegosie as a SECONDARY instead
# (see _SECONDARY_RX). Nor out of 'sports': a league fixture is already sport.
#
# 'food' IS here, added 2026-08-12 on evidence. A user screenshot showed "Gentle
# Morning Hatha Yoga" rendered as Food & Drink, and the category turned out to be
# badly polluted: of 1,000 upcoming food-classified events, only 16% had a food
# word in the TITLE at all, while yoga, pilates, tai chi, qigong, zumba, karate
# and climbing nights sat inside it. Meetup tags an event with whichever sweep
# found it, exactly as the _WEAK_KEY_FOR_FITNESS note describes for 'party' —
# so a food key from that source is not the deliberate classification it looks
# like. Measured over those titles this rule moves 24 events, of which one is
# genuinely both ("BIKE RIDE & AUG BDAYS! LUNCH @ …"); it keeps food as a
# SECONDARY, which is what that mechanism is for.
_PROMOTABLE_TO_FITNESS = {"community", "learning", "other", "food"}

# Unambiguous exercise words — ones that cannot plausibly appear in a nightlife,
# market or concert listing. Because they cannot, this is the ONE fitness rule
# allowed to read the description as well as the title, and the one allowed to
# override a source's own key.
_FITNESS_STRONG_RX = re.compile(
    r"\b(work\s?outs?|working\s+out|yoga|pilates|hiit\b|crossfit|bootcamp|boot\s+camp|"
    r"calisthenics|kettlebell|strength\s+training|circuit\s+training|spin\s+class|"
    r"exercise\s+(?:class|station|routine)s?)\b", re.I)
# Keys that came from a SEARCH KEYWORD rather than from the listing's content.
# Meetup tags an event with whichever term found it, so a station-to-station
# workout in a park arrived as 'party' purely because the "dance" sweep matched
# it. Those guesses lose to strong evidence. A deliberate 'sports', 'music' or
# 'food' key is real classification and is left alone.
_WEAK_KEY_FOR_FITNESS = {"party", "community", "learning", "other"}


# ---------------------------------------------------------------------------
# SECONDARY categories (migration 0108: events.categories, max 2 extras).
#
# Every rule above REPLACES the primary, which throws information away: a food
# festival matching _PARTY_RX became 'party' and stopped being food, so it left
# oneday.cafe entirely. Secondaries fix that in both directions —
#   1. a demoted primary is kept as a secondary, and
#   2. cross-cutting signals are added, so a vintage market with a band and food
#      trucks reaches fleabop AND bar.ventures AND oneday.cafe from one row.
#
# These are strictly ADDITIVE — they widen where an event surfaces and never
# change its pin, colour or primary key. That lower stake is why they may scan
# the description, which the primary rules deliberately don't: the signal for
# "with food trucks and live music" is almost never in the title. The regexes
# stay multi-word for the same reason a bare "food" would tag every concert
# whose blurb says "no outside food".
_SECONDARY_RX = [
    # SECOND-HAND IS THE HALF THIS RULE WAS MISSING. fleabop.com is "Flea
    # Markets, Clothing Swaps and Vintage Near You" and it was the thinnest lens
    # on the map: measured 2026-08-16, 3,469 events with `market` as primary, of
    # which 2 had "flea" in the title and 0 had thrift, vintage, swap or
    # antique — 46.6% were farmers markets, and market_sources.json is a
    # farmers-market file end to end (85 uses of "farmers", 0 of "flea").
    #
    # The supply was not missing, it was UNLABELLED. ~230 upcoming events name
    # second-hand retail in their title and sat on community (100), music (44),
    # other (24) and arts (13) instead. This regex is why: it asked only for
    # English, and only for the shopping words, so "Flohmarkt am Arkonaplatz"
    # and "Fashion Thrift Society Sydney" both missed.
    #
    # Additive by construction — a secondary never changes a pin, colour or
    # primary key — so widening it can put a market on fleabop but can never
    # take a concert off vivosie.
    #
    # SCOPED, not bare. "thrift" alone matches "Tuesdays Thrifty Theater Night"
    # and "Monday Night Trivia: Thrift Shop Bulls**t"; "vintage" alone matches
    # vintage guitars, vintage wine and vintage baseball. Each English word
    # carries the noun that makes it retail. The loanwords do NOT need scoping
    # and deliberately have none: Flohmarkt, brocante and vide-grenier mean
    # exactly one thing, and Flohmarkt is a COMPOUND — Garagenflohmarkt,
    # Frauenflohmarkt, Musik-Flohmarkt are all real live titles — so it must
    # match as a suffix, which is why it carries no leading \b.
    #
    # THE COMMONEST SPELLING OF THE COMMONEST MARKET COULD NOT MATCH, and nor
    # could any plural. `farmers?\s+market` refuses "Farmer's Market" (19
    # listings in 7 feeds of the 2026-09-28 corpus, 40,920 distinct listings
    # from 831 feeds) and "Farmers’ Market", and the trailing \b refuses
    # "Community Markets" and "Pre-Loved Markets" — the plural bug the kids,
    # outdoors and fitness rules record. A market is also named for its DAY,
    # its HOUR or its SEASON far more often than for what it sells: "Sunday
    # Market" 14, "Produce Market" 15, "Community Market", "Christmas Market",
    # "Twilight Market". Business words are why none of this is bare `market`:
    # stock, job, housing, "Recommendation Algorithms, Markets, and Society",
    # and "Arbeitsmarktberatung" is job-market counselling, so German takes the
    # compounds that scored (Weihnachtsmarkt, Kunsthandwerkerinnenmarkt,
    # Nostalgiemarkt, Abendmarkt) and French takes marché only with the word
    # that makes it one ("marché aux puces", "marché des producteurs"). The
    # seasons ride only on a noun that sells: "Spring Market Update" is a
    # realtor's, and no qualifier survives "research", "trends" or "update"
    # after it ("Art Market Trends" is a gallery talk). "Food Swap" is
    # Community Plate's produce swap, the swap fleabop is for.
    ("market", _MARKET_RX := re.compile(
        r"(\b(flea\s+markets?|farmers?['’]?s?\s+markets?|night\s+markets?|craft\s+fairs?|"
        r"makers?['’]?\s+markets?|artisans?['’]?\s+markets?|vintage\s+(?:markets?|fairs?|sales?|shows?|pop[\s-]?ups?)|"
        r"swap\s+meets?|clothing\s+swaps?|rummage\s+sales?|estate\s+sales?|holiday\s+markets?|"
        r"bazaars?|street\s+fairs?|pop[\s-]?up\s+shops?|craft\s+markets?|record\s+fairs?|"
        r"(?:sunday|saturday|friday|thursday|wednesday|tuesday|monday|weekend|twilight|moonlight|"
        r"evening|midnight|morning|christmas|xmas|festive|halloween|harvest|produce|farm|growers['’]?|"
        r"producers['’]?|flower|plant|art|arts|artists['’]?|gift|community|village|street|"
        r"pre[\s-]?loved|preloved|mobile|merry|school)\s+markets?"
        r"(?!\s+(?:research|analysis|updates?|reports?|trends?|values?|insights?|outlook|data|share))|"
        # second-hand, thrift and reuse
        r"thrift\s+(?:stores?|shops?|markets?|sales?|fairs?|society|pop[\s-]?ups?)|thrifting|"
        r"thrift\s*(?:&|and)\s*vintage|"
        r"second[\s-]?hand\s+(?:markets?|shops?|sales?|fairs?)|"
        r"antiques?\s+(?:markets?|fairs?|shows?|malls?|sales?)|antiquing|"
        r"(?:car\s+)?boot\s+sales?|jumble\s+sales?|garage\s+sales?|yard\s+sales?|"
        r"charity\s+shops?|op\s+shops?|consignment\s+sales?|"
        r"(?:book|toy|plant|seed|clothes|clothing|kit|food)\s+swaps?|swap\s+shops?|"
        r"repair\s+caf[eé]s?|"
        # Exact observed names for the same repair-café format in Swiss German,
        # French and Italian; keep these phrase-bounded rather than matching
        # generic repair wording or business references.
        r"\b(?:reparaturia|repairmanent|reparier[\s-]+kafi|reparaturkaffee|"
        r"r[eé]pare\s+caf[eé]|caff[eè]\s+riparazione|"
        r"reparieren\s+statt\s+wegwerfen)\b|upcycling\s+(?:markets?|fairs?)|"
        r"record\s+swaps?|vinyl\s+fairs?|car\s+boot)\b|"
        # Loanwords: unambiguous in their own language, and Flohmarkt/Trodelmarkt
        # compound freely, so no leading word boundary on those two.
        r"flohmarkt|tr[oö]delmarkt|tauschb[oö]rse|"
        r"\b(?:weihnachts|kunsthandwerk(?:er(?:innen)?)?|nostalgie|abend|cadeau)[\s-]?markt|"
        r"\bjule?marked\b|\bmarch[ée]s?\s+(?:aux\s+puces|des?\s+producteurs|d['’]artistes|du\s+village)\b|"
        r"\b(brocante|vide[\s-]?greniers?|mercadillo|rastro|rommelmarkt|"
        r"loppis|kirpputori|mercatino|feira\s+da\s+ladra|pchli\s+targ)\b)", re.I)),
    # BRUNCH WAS MISSING, and it is the single commonest food word on the map.
    # Measured 2026-08-16: 615 upcoming events with "brunch" in the title, of
    # which only 158 reached oneday.cafe — 457 sat on community (235), theater
    # (78) and music (37) instead. oneday is the second-thinnest lens and food
    # is its ONLY category, so that is a third of its potential supply.
    #
    # A brunch is a meal whatever else is happening at it. "Burlesque Brunch",
    # "Golden Girls Drag Brunch" and "Gospel Brunch: The Moriah Sisters" are all
    # people eating, and because this is a SECONDARY they keep theater or music
    # as their primary and reach oneday as well — which is exactly the case the
    # secondaries column was added for. `taproom` and `distillery` are the same
    # omission one size down: `brewery` was here and its two siblings were not.
    ("food", re.compile(
        r"\b(food\s+trucks?|food\s+hall|food\s+vendors?|supper\s+club|tasting\s+menu|"
        r"pop[\s-]?up\s+(?:dinner|kitchen)|beer\s+garden|brewery|winery|cidery|"
        r"wine\s+tasting|beer\s+(?:tasting|festival)|bbq|barbecue|"
        r"chili\s+cook[\s-]?off|bake\s+sale|farm\s+dinner|potluck|"
        r"brunch|taproom|tap\s+takeover|distillery|bottomless)\b", re.I)),
    # LOCAL LIVE MUSIC, which this asked for in almost none of the ways a town
    # names it. vivosie is "Live Music Near You Tonight" and the free outdoor
    # summer concert is the most characteristic thing it could open onto, and
    # the rule wanted the exact phrase "concert series" — so "Concert in the
    # Park - Radio Replay" reached no music layer at all while "Summer Concert
    # Series" did. Measured 2026-09-13 over 3,160 DISTINCT live titles from 335
    # civic community calendars: 63 titles are about music and this caught 12.
    # The other 51 were symphonies, community concert bands, mariachi in the
    # park, Oktoberfest concerts and tribute acts.
    #
    # Each addition was counted over that corpus before it went in, because the
    # ambiguous ones are ambiguous in a way only a real sample shows:
    #   • `concerts?`  69 hits, 69 of them genuine live music. Read every one.
    #   • symphony/philharmonic/orchestra  11 hits, all genuine (a ballet with a
    #     live orchestra is live music too).
    #   • `bands?`  25 hits, 24 genuine — the one miss is the FILM "Trolls Band
    #     Together", hence the lookahead, which also covers the idiom.
    #   • `jazz` had to be QUALIFIED: 6 of its 10 bare hits are Jr. Jazz youth
    #     BASKETBALL. Same trap as `market` being a business word first.
    #   • `music` had to be qualified too: bare, it takes "Bill & Ted Face the
    #     Music", "Music Together" (a toddler class) and "Family Music Bingo".
    #   • `choir` is deliberately absent: half its hits are "Choir Practice",
    #     and a rehearsal is not a gig.
    #   • `bandshell` is absent because it scored ZERO, not because it is wrong.
    ("music", re.compile(
        r"\b(live\s+music|live\s+bands?|dj\s+set|open\s+mic|acoustic\s+set|"
        r"concerts?|symphon(?:y|ic)|philharmonic|orchestras?|"
        r"music\s+(?:series|festival|night|of)\b|music\s+(?:in|on)\s+the\b|"
        r"live\s+jazz|jazz\s+(?:night|series|band|brunch|concert|ensemble|trio|"
        r"quartet|orchestra|jam)|jazz\s+at\b|"
        r"drum\s+circle)\b|"
        # Not the bands a fitness class hands out: "resistance bands" and "wrist
        # bands provided on deck" put 568 PerfectMind workouts and swims on the
        # music layer (2026-10-04).
        r"(?<!resistance )(?<!wrist )(?<!elastic )(?<!exercise )(?<!rubber )(?<!loop )"
        r"\bbands?\b(?!\s+together)", re.I)),
    # `kayak` and `canoe` COULD NOT MATCH THE WORD PEOPLE ACTUALLY WRITE. Both sit
    # inside the group's trailing `\b`, so the boundary demanded a non-word
    # character straight after "canoe" — and every real listing says "Canoeing"
    # or "Kayaking". `hik(?:e|ing)` one line above shows the suffix was meant to
    # be there; these two and `snowshoe` were simply missed. Exactly the family
    # of the `18+` age gate whose `+` could never end a `\b`.
    #
    # Also added, each counted over 6,000 DISTINCT live titles from 490 civic and
    # park feeds (2026-09-13) before it went in:
    #   • `birding` / bird walk  17 hits, 16 of which reached NEITHER layer.
    #     `bird watching` was already here; nobody writes that on a calendar —
    #     they write "Bird Walk at Brust Park" and "Beginning Birding".
    #   • kayaking/canoeing      2 hits, both missed, both unambiguous.
    #
    # AND THE ONE THAT LOOKS OBVIOUS AND IS WRONG: a bare `walks?` scores 77 hits
    # and 74 of them reach neither layer CORRECTLY — "Art & Wine Walk", "Historic
    # Cemetery Walk", "Luminary Walk", "A Walk in Their Shoes - Dementia
    # Simulation Workshop". On a town calendar a "walk" is an art crawl or a
    # fundraiser far more often than it is exercise, so it stays qualified.
    # Bare `paddle` is the same trap one size down: 5 hits, and 4 are "Paddle
    # Battle", "Battle of the Paddle" and "Doggie Paddle Day".
    ("outdoors", re.compile(
        r"\b(hik(?:e|ing)|trail\s+(?:run|walk|day)|nature\s+walk|guided\s+walk|"
        r"bird\s?watching|birding|bird\s+(?:walk|hike)|"
        r"kayak(?:ing)?|canoe(?:ing)?|snowshoe(?:ing)?|paddling|paddle\s?board|"
        r"camp(?:ing|out)|"
        r"beach\s+clean|garden\s+tour|stargazing|tide\s?pool)\b", re.I)),
    # Placed directly after 'outdoors' and BEFORE 'learning' on purpose. Only two
    # slots exist, and this is what fills wegosie.com: a hike or a ski trip keeps
    # 'outdoors' as its primary and reaches the movement lens through here. Ahead
    # of 'learning' because that regex claims "bootcamp", which is a fitness word
    # far more often than an educational one.
    # Wider than _FITNESS_RX above: that one has to be safe enough to REPLACE a
    # primary, whereas this only ever adds a layer, so the human-powered outdoor
    # verbs (hike, paddle, climb) are welcome here even though they are too
    # generic to re-key an event on their own.
    ("fitness", re.compile(
        r"\b(yoga|pilates|barre|zumba|aerobics|tai\s?chi|hiit\b|crossfit|bootcamp|"
        r"boot\s+camp|kettlebell|calisthenics|strength\s+training|circuit\s+training|"
        r"spin\s+class|indoor\s+cycling|fitness|workout|exercise\s+class|"
        r"martial\s+arts|karate|judo|jiu[\s-]?jitsu|taekwondo|kickboxing|muay\s+thai|"
        r"boxing(?!\s+day)|rock\s+climbing|bouldering|climbing\s+(?:gym|night|session)|"
        r"hik(?:e|ing)|trail\s+run|snowshoe|cross[\s-]?country\s+ski|ski\s+(?:trip|tour|day)|"
        r"snowboard|group\s+(?:ride|run|walk)|bike\s+ride|cycling\s+club|gran\s+fondo|"
        # The -ing forms, for the reason the outdoors rule above records: the
        # trailing \b meant "Kayaking" and "Canoeing" — the only spelling a real
        # listing uses — could never match.
        r"kayak(?:ing)?|canoe(?:ing)?|paddle\s?board|paddling|"
        # RACQUET, ICE AND TARGET SPORTS, which a parks department runs constantly
        # and this had never heard of. Counted over 6,000 distinct live titles
        # from 490 civic and park feeds, 2026-09-13, every count being titles that
        # reached NEITHER the outdoors nor the fitness layer before:
        #   pickleball 25, skating 17, swim lessons 3, archery 3, disc golf 2.
        # pickleball alone is the single biggest miss in the corpus and the word
        # is unambiguous — there is no other pickleball.
        # `bird\s+(?:walk|hike)` and not bare `birding`, on the same line the
        # outdoors rule draws: a bird WALK is a walk, a "Birding Day" lecture is
        # not. `nature walk` and `guided walk` are already here for that reason.
        r"pickleball|skat(?:e|ing)|disc\s+golf|archery|bird\s+(?:walk|hike)|"
        # `meet` is deliberately NOT in that list: 3 of the 6 `swim …` hits in the
        # corpus are CLOSURE notices ("Swim Meet - Swim Center Closed", "Pool
        # Closed … for Halloween & Swim Meets"), and putting a closed pool on a
        # movement lens is worse than missing the one real meet.
        # PLURALS SPELLED OUT, because the group's trailing \b is the whole bug
        # being fixed here and it bites a new word just as fast: `swim\s+lesson`
        # cannot match "Swim Lessons", which is how every listing writes it.
        r"swim\s+(?:lessons?|class(?:es)?|practices?|teams?)|"
        r"lap\s+swim|open\s+water\s+swim|masters\s+swim|"
        r"triathlon|duathlon|obstacle\s+race|tough\s+mudder|spartan\s+race|"
        r"rowing\s+club|learn\s+to\s+row|walking\s+(?:club|group))\b", re.I)),
    # Explicitly inclusive language — the listing going out of its way to say
    # anyone can turn up. Kept to multi-word phrases because the obvious single
    # words ("group", "meetup", "community") appear in nearly every listing and
    # would tag the whole feed.
    ("community", re.compile(
        r"\b(skill[\s-]?shar\w*|all\s+levels\s+welcome|beginners?\s+welcome|"
        r"no\s+experience\s+(?:necessary|needed|required)|newcomers?\s+welcome|"
        r"open\s+to\s+(?:all|everyone)|meet\s+new\s+people|"
        r"learn\s+from\s+(?:one\s+another|each\s+other)|welcoming\s+(?:group|space))\b", re.I)),
    ("arts", re.compile(
        r"\b(art\s+walk|gallery\s+(?:opening|night|walk)|craft\s+workshop|pottery|"
        r"paint\s+(?:and|&|n)\s+sip|life\s+drawing|art\s+fair|open\s+studios?|"
        r"mural\s+(?:tour|project)|printmaking)\b", re.I)),
    ("learning", re.compile(
        r"\b(workshop|masterclass|master\s+class|seminar|lecture|panel\s+discussion|"
        r"book\s+club|author\s+talk|guest\s+speaker|intro\s+to\s+|"
        # A bare "bootcamp" is a workout: about 605 of the 685 PerfectMind rows
        # this rule put on learning were fitness boot camps (2026-10-04). The
        # 'fitness' rule above still takes the bare word; learning keeps the
        # kinds that teach something.
        r"(?:coding|code|data|tech|ux|design|developer|writing|startup|business|"
        r"job|career|grant[\s-]?writing)\s+boot\s?camp)\b", re.I)),
    ("running", re.compile(
        r"\b(5k|10k|half\s+marathon|marathon|fun\s+run|park\s?run|"
        r"turkey\s+trot|road\s+race|group\s+run)\b", re.I)),
    ("kids", _KIDS_RX),
    ("party", _PARTY_RX),
    ("theater", _THEATER_RX),
    ("volunteer", _VOLUNTEER_RX),
]
# A band called "The Rowing Club" is not a rowing club, and a play called
# "Boxing" is not a boxing class. Performance categories describe what you WATCH,
# so a movement word in a bill, a band name or a show title is a NAME rather than
# an activity — never widen those onto the movement lens. (Measured: this is the
# only false positive the fitness rule produced across the test corpus.)
_NO_FITNESS_SECONDARY_FROM = {"music", "theater"}

# A SHIFT AT AN EVENT IS NOT THE EVENT. Tualatin Hills Park & Recreation's
# volunteer calendar titles each shift by the event it staffs - "Silent Disco
# Dance at Tualatin Hills Nature Center", "Holiday Bazaar at Elsie Stuhr
# Center" - and only the description says "Volunteer at this fun,
# family-oriented event! Provide assistance setting up". The keyword rules then
# sent 7 of its 26 rows to the event's door: the disco to bar.ventures, a 07:00
# bazaar set-up shift to fleabop. So a volunteer PRIMARY whose description is
# shift work keeps no door a guest would choose it from. Not when the text is
# only the event: Seattle Parks Foundation files "Chocolate Sundays at Be'er
# Sheva Park" under volunteer too, and the concert is what reaches vivosie.
# Outdoors, kids, learning, community and fitness stay - a trail work party is
# outdoors, a teen volunteer club is for teens.
_SHIFT_RX = re.compile(
    r"\b(?:set(?:ting)?[\s-]?up\s+(?:for|the|and)|tear(?:ing)?[\s-]?down|clean(?:ing)?[\s-]?up\s+after|"
    r"provide\s+assistance|(?:help|assist)\s+(?:us\s+)?(?:run|staff)\b|"
    r"volunteer\s+(?:at|for|with|during)\s+(?:this|the|our)\s+(?:\w+[\s,-]+){0,3}(?:event|festival|fair|"
    r"race|tournament|parade|bazaar|dance|concert|party|celebration|market|show)|"
    r"volunteer\s+shifts?|ushers?|course\s+marshals?|greeters?|parking\s+attendants?)\b", re.I)
_GUEST_KEYS = {"party", "music", "market", "food", "theater", "running"}

# A WALK, RUN OR RIDE FOR A CAUSE IS A COMMUNITY EVENT, whatever key its source
# filed it under. RunSignup files every race, walking_only included, as
# ('running', ['fitness']), and those two keys open onto wegosie alone: a
# Relay For Life, a breast-cancer 5K or a Walk for Sickle Cell never reached
# awaresie (community/volunteer/learning) or plansie (community/outdoors/...),
# the two doors that exist for exactly this. So the TITLE adds `community`.
#
# Measured 2026-10-11, every hit read by hand. Live running/fitness rows from
# five metros (events_near_public, 120 days; 843 distinct titles): 45 hits, 44
# of them a cause, the 45th a historical commemoration ("Jonas Cattell
# Memorial 10-mile Run"). RunSignup races the adapter keeps (Oct-Feb,
# national; 1,881 titles): 340 hits, 96 of them walking_only, and 338 newly
# reach awaresie. US live titles of every category (2026-09-24; 20,187
# distinct): 40 hits, every one a cause walk, run or ride or a shift at one.
# The charities' own titles (ACS, Alzheimer's Association, Komen, NKF, CFF,
# Arthritis Foundation): 1,833 of 1,837.
#
# Each word was counted before it went in, and the corpus set the shapes:
#   * Bare `heart` is in 31 RunSignup titles beside a move word and at least
#     13 are names: "I Heart Biddeford 5K", "Heart of the Desert Wine Run",
#     "Sacred Heart Church 5K", "Run Your Heart Out", "Heart Attack Run
#     Club's First Annual 5K". It counts as the AHA's Heart Walk, or with
#     `disease` or `health` after it (the owner's own example was heart
#     disease). Two charities go with the names: "Roofs From The Heart 5K"
#     and a free clinic's "Heart + Sole 5K".
#   * `memorial` is 54 titles, nearly all a 5K run in somebody's memory for a
#     scholarship fund, but four Houston meetups walk "one lap around Memorial
#     Park", so a place noun after it refuses. "Memorial Day" and "Veterans
#     Day" are holidays, not causes: 13 holiday-named races and park hikes
#     carry no cause word, and stay off.
#   * `veterans` only as the one helped ("Helping Veterans", "for Veterans
#     Rights", "Wounded Veterans") or as a veterans' charity ("Veterans
#     Haven", "Gulf Coast Veterans Association"), with VFW and "for the
#     troops". Bare, it was the only cause word in 29 of 309,358 distinct
#     titles, and read race by race 16 of those name no beneficiary even in
#     their own description; veterans are the people being thanked: a
#     brewery ("Veterans United Brewing Boos and Brews 5k"), a bridge, a
#     running club's member race, a running store's "Honor Our Veterans 5k",
#     the Salute to Veterans series, five volkssport and park walks. A second
#     mention also beat the holiday guard ("Dunedin Veterans Day 5K ...
#     Celebrating All USA Veterans"). Narrowed it keeps 8, every one naming
#     who is helped. The price is 4 real causes that say so only in the small
#     print ("VETERANS MILE and 5K", "No Veteran Left Behind 5K").
#   * `foundation` 40 of 40 (a school, hospital or police foundation's 5K is
#     its fundraiser), `hunger` 12/12, "for education"/"for recovery" 12/12,
#     `rescue`/`humane` 10/10, `pink` 9/9 (every one breast cancer),
#     `violence` 5/5, `sickle cell` 4/4, `for a cause` 5/5, and `hope` only
#     as "Walk of Hope"/"Run for Hope": bare, it took "New Hope" the town.
#     "Feed the Hungry" but not bare `hungry`, which is "Hungry Turkey Trot".
#   * `awareness` only with a word before it, the thing it is awareness OF:
#     54 titles name one ("SIDS Awareness 5k", "Walk of Awareness"); of the
#     two that do not, one is Berlin's "Chitta Walks - Awareness in Motion",
#     a mindfulness walk, and the other says "Wellness & Awareness".
#   * `MS` is the Mississippi abbreviation in a US title, so it counts only in
#     the brand forms (Walk MS, Bike MS, MS 150). ALS, AIDS, T1D and VFW are
#     matched in capitals for the same kind of reason.
#   * Not "One Walk" (JDRF's brand is caught by `jdrf`/`T1D`) and not "Jingle
#     Bell Run": the Arthritis Foundation's 59 are "2026 Jingle Bell Run -
#     <city>", and so is many a town's holiday run with no cause at all.
#   * Non-English scored nothing: 14,432 distinct international titles held
#     one charity run ("NOMAD RUN for AFANOC Charity", which English takes)
#     and no Spendenlauf, course solidaire, carrera solidaria or sponsorloop.
#     A word that scored zero is absent.
#
# TITLE ONLY, because a description's "proceeds benefit" is the ordinary
# small print of a race and its sponsors. And never from a music, theater or
# party row, whose title is a name ("Light the Night" is also a glow party).
_CAUSE_WALK_BRAND = (
    r"relay\s+for\s+life|relevo\s+por\s+la\s+vida|making\s+strides|nami\s?walks?|"
    r"out\s+of\s+the\s+darkness|light\s+the\s+night|heart\s+(?:(?:&|and)\s+stroke\s+)?walk|"
    r"kidney\s+walk|great\s+strides|buddy\s+walk|purple\s?stride|komen|more\s+than\s+pink|"
    r"race\s+for\s+the\s+cure|march\s+for\s+babies|aids\s+walk|toys\s+for\s+tots|"
    r"walk\s+to\s+(?:end|cure|defeat|fight|stop|beat|conquer)|"
    r"(?:walk|bike)\s+(?-i:MS)|(?-i:MS)\s+(?:walk|150)")
_CAUSE_WALK_MOVE = (
    r"walk(?:s|ers?|ing)?|run(?:s|ners?|ning)?|5\s?k|10\s?k|fun\s+run|rides?|ruck(?:s|ing)?|"
    r"rac(?:e|es|ing)|hikes?|trot|dash|stroll|miles?|"
    r"(?:walk|jog|run|bike|ride|swim)[\s-]?a[\s-]?thon|walkathon")
_CAUSE_WALK_CAUSE = (
    r"cancer|leuka?emia|lymphoma|melanoma|alzheimer['’]?s?|dementia|diabet(?:es|ic)|(?-i:T1D)|jdrf|"
    r"suicide|mental\s+health|autism|autistic|epilepsy|lupus|multiple\s+sclerosis|kidney|"
    r"cystic\s+fibrosis|parkinson['’]?s?|(?-i:ALS)|arthritis|sickle\s+cell|down\s+syndrome|"
    r"(?-i:AIDS)|hiv|hospice|alopecia|hunger|feed\s+the\s+hungry|homeless(?:ness)?|violence|"
    r"rescue|humane|for\s+(?:education|recovery)|"
    r"(?:for|benefit\w*|help(?:s|ing)?|support\w*|wounded|disabled)\s+"
    r"(?:our\s+|all\s+|the\s+|local\s+)?veterans?(?!['’]?s?\s+day)|"
    r"veterans?\s+(?:haven|association|advocacy|outreach|alliance|rights)|"
    r"(?-i:VFW)|for\s+(?:the\s+)?troops|"
    r"heart\s+(?:disease|health)|congenital\s+heart|pink|(?:of|for|4)\s+hope|for\s+(?:a|the)\s+cure|for\s+a\s+cause|"
    r"to\s+benefit|benefit(?:t?ing)?|in\s+memory\s+of|in\s+honou?r\s+of|for\s+research|\w+\s+awareness|"
    r"fundrais(?:er|ing)|charit(?:y|ies)|foundation|"
    r"memorial(?!\s+(?:day|park|stadium|field|hospital|hall|drive|bridge|plaza|gardens?|cemetery|"
    r"church|library|auditorium|coliseum|arena|high|middle|elementary|school|medical|regional|"
    r"trail|lake|beach|pool|golf|parkway|highway|boulevard|avenue|road|hermann|sloan)\b)")
_CAUSE_WALK_RX = re.compile(
    rf"\b(?:{_CAUSE_WALK_BRAND})\b|"
    rf"\b(?:{_CAUSE_WALK_MOVE})\b.*\b(?:{_CAUSE_WALK_CAUSE})\b|"
    rf"\b(?:{_CAUSE_WALK_CAUSE})\b.*\b(?:{_CAUSE_WALK_MOVE})\b", re.I)
# A talk ABOUT the cause is not the walk. "A Walk in Their Shoes - Dementia
# Simulation Workshop" is a live title (classification note on bare `walks?`)
# and it names a walk and a disease; so would "Couch to 5K Training for Relay
# For Life" or a caregiver support group that meets after a memory walk. Nor
# is a volunteer workday: "Chicken Run Rescue Workday" is a sanctuary's, and
# the only one of the 42,127 distinct titles read for this rule it refuses.
_CAUSE_WALK_NOT_RX = re.compile(
    r"\b(?:support\s+groups?|caregiv\w*|workshops?|simulation|lectures?|seminars?|webinars?|"
    r"class(?:es)?|training|info(?:rmation)?\s+sessions?|meetings?|committee|screenings?|"
    r"conference|symposium|panel|talks?|presentation|clinic|work\s?days?)\b|\bwalk-in\b", re.I)
_NO_CAUSE_WALK_FROM = {"music", "theater", "party"}


def _cause_walk_hit(title: str) -> bool:
    """Does this TITLE name a walk, run or ride held for a cause?"""
    return bool(_CAUSE_WALK_RX.search(title or "")) and not _CAUSE_WALK_NOT_RX.search(title or "")


MAX_EXTRA_CATEGORIES = 2          # DB CHECK allows 2 (migration 0108) => 3 total
_DESC_SCAN_CHARS = 600            # enough for the real blurb, short of the boilerplate
                                  # footer ("parking info", "our sponsors") that
                                  # would otherwise tag half a feed 'learning'


# --------------------------------------------------------------------------- #
# A KEPT ROW CARRIES THE CATEGORIES OF THE COPIES HIDDEN BEHIND IT
# --------------------------------------------------------------------------- #
# mapsee_dedupe_events hides the second row of one event and names the row it
# kept (events.duplicate_of, ../mapsee 0236). A door shows a row when
# `category = any(keys) OR categories && keys`, and every door's category chips
# filter the same way, so before a hide the event was in the UNION of both rows'
# categories and after it only in the kept row's. Measured on the 2026-10-15
# production plan (558 hides): 127 copies carried a category the kept row
# lacked, 93 of them a whole door (theater lost Broadway shows kept as a
# Ticketmaster 'other' row; kids, learning, music). So the kept row carries its
# copies' categories, and THESE functions are the one place that decides how:
# the collapser writes the union when it hides, the sync applies it whenever it
# writes a kept row, mapsee_reclassify.py applies it before it compares, so a
# refresh never puts the row back to its own categories (and the skip-unchanged
# comparison sees the merged value, not a difference every day).
#
# A DOOR THAT LEAVES OUT A PRIMARY. bar.ventures opens onto party, music and food
# but not onto a row whose PRIMARY is market (../mapsee src/lens.js
# `notPrimary`, applied by doorRows in src/index.js and by the app's chip
# filter): every market carries a food secondary so that it reaches oneday.cafe,
# and 12, 10 and 11 of the first twelve listings on three bar.ventures city pages
# were markets on 2026-09-25. A union blind to that rule moves an event across
# the door both ways (the second re-review called the real functions): a market
# copy's food on a community kept row put the event on bar.ventures, where
# neither row was; a food copy hidden behind a market kept row took it off. So a
# copy's category that would put the kept row on such a door, when no row of the
# event was on it, is not carried, and a copy on such a door that the kept row
# cannot reach is not covered (it stays visible). {door: (keys, primaries it
# leaves out)}; a door added to lens.js with `notPrimary` must be added here.
NOT_PRIMARY_DOORS = {"bar": (frozenset({"party", "music", "food"}), frozenset({"market"}))}


def _not_primary_doors(primary: Optional[str], extras: Optional[List[str]]) -> set:
    """The NOT_PRIMARY_DOORS this row is on."""
    p = primary or DEFAULT_CATEGORY_KEY
    cats = {p} | set(extras or [])
    return {d for d, (keys, notp) in NOT_PRIMARY_DOORS.items() if cats & keys and p not in notp}


def merged_categories(primary: Optional[str], extras: Optional[List[str]],
                      copies) -> Optional[List[str]]:
    """The secondaries a kept row carries once its hidden copies add theirs.

    `copies` is [(category, categories)] of the rows hidden behind it whose
    categories count (copy_counts: not a copy whose link is another event's
    page). With no copies the row's own value comes back UNCHANGED (same list,
    same order), so a row nobody copied never differs from what to_row derived.
    The primary stays the primary (it is the pin, the colour and the sheet). Its
    own secondaries come first and are never displaced; the copies' primaries
    fill what is left, then their secondaries, each group sorted, never 'other'
    (no door), never the primary (0108's CHECK), and never a category that
    would put the row on a NOT_PRIMARY_DOORS door no row of the event was on.
    At most MAX_EXTRA_CATEGORIES, so a copy whose categories do not all fit is
    one the collapser must leave visible (categories_cover). Applying it twice
    changes nothing."""
    if not copies:
        return extras
    own = list(extras or [])
    prim = primary or DEFAULT_CATEGORY_KEY
    have = set(own) | {prim}
    reach = _not_primary_doors(primary, own)
    for c, cs in copies:
        reach |= _not_primary_doors(c, cs)

    def usable(c) -> bool:
        if c not in MAPSEE_CATEGORY_KEYS or c == DEFAULT_CATEGORY_KEY or c in have:
            return False
        return not any(c in keys and prim not in notp and d not in reach
                       for d, (keys, notp) in NOT_PRIMARY_DOORS.items())

    prims = sorted({c for c, _ in copies if usable(c)})
    rest = sorted({x for _, cs in copies for x in (cs or []) if usable(x) and x not in prims})
    out = (own + prims + rest)[:MAX_EXTRA_CATEGORIES]
    return out or None


def categories_cover(primary: Optional[str], extras: Optional[List[str]], category: Optional[str],
                     categories: Optional[List[str]]) -> bool:
    """Every category of one copy (but 'other') is on the kept row, and so is
    every NOT_PRIMARY_DOORS door the copy is on: a food copy behind a market
    kept row is the event's only way onto bar.ventures."""
    kept = {primary or DEFAULT_CATEGORY_KEY, DEFAULT_CATEGORY_KEY} | set(extras or [])
    if ({category or DEFAULT_CATEGORY_KEY} | set(categories or [])) - kept:
        return False
    return _not_primary_doors(category, categories) <= _not_primary_doors(primary, extras)


# A COPY WHOSE LINK IS ANOTHER EVENT'S PAGE. Some adapters write a row whose
# "Tickets / info:" link, and the text classified with it, belong to another
# site's event: 'Eliott Doyle en spectacle' (a comedy show) linking a parks
# department's mobile-fitness page, a heritage walk linking a lake clean-up.
# Its categories are that other event's, and a union that carried them would
# move the misfile onto the venue's own row, where nothing could clear it
# (measured: 3 kept rows on 2026-10-16, 4 on 10-15, 2 in the census replay,
# 'fitness' on a comedy show, 'volunteer' on a heritage walk; every one read by
# hand was the other event's category). So such a copy's categories do not
# count: it is hidden without them. The two tests below are also the
# collapser's survivor terms (another date in the link; a slug that names
# another event).
LINK_RX = re.compile(r"Tickets / info: (https?://\S+)")
LINK_DATE = re.compile(r"/(20\d\d-\d\d-\d\d)(?:\b|$)")
_LEAF_DROP = re.compile(r"\d{1,2}|(?:19|20)\d\d|(?:19|20)\d\d-?(?:0[1-9]|1[0-2])-?(?:0[1-9]|[12]\d|3[01])")
_STRONG_ID = re.compile(r"\d{5,}|[0-9a-f]{12,}")
# Path words that say what KIND of page it is, not which event.
_SLUG_GENERIC = {"event", "events", "evento", "eventos", "evenement", "evenements", "veranstaltung", "calendar",
                 "kalender", "agenda", "programma", "programme", "program", "city", "tickets", "ticket", "whats"}


def canonical_link(description: Optional[str]) -> Optional[str]:
    """The row's own 'Tickets / info:' URL as host+path(+query): no scheme,
    no www., no fragment, path lower-cased without a trailing slash."""
    m = LINK_RX.search(description or "")
    if not m:
        return None
    # urlparse RAISES on a malformed host ('https://[object Object]', a stray ']',
    # a fullwidth '/' or ':' that NFKC folds into one). One such row must not
    # abort a sync step or the nightly collapser: it is a row with no link.
    try:
        u = urllib.parse.urlparse(m.group(1).rstrip(".,)"))
        host = u.netloc.lower()
    except ValueError:
        return None
    host = host[4:] if host.startswith("www.") else host
    if not host:
        return None
    return host + u.path.rstrip("/").lower() + (f"?{u.query}" if u.query else "")


def _fold(s: Optional[str]) -> str:
    folded = unicodedata.normalize("NFKD", str(s or "")).lower()
    return "".join(c for c in folded if not unicodedata.combining(c))


def link_ok(r: Dict[str, Any]) -> bool:
    """False when the row's link carries a date more than a day from the row's
    own start: another site's event (an adapter bug), not this row's page."""
    m = LINK_DATE.search(r.get("link") or "")
    start = r.get("starts_at")
    if not m or not start:
        return True
    try:
        d = datetime.strptime(m.group(1), "%Y-%m-%d").date()
        s = start if isinstance(start, datetime) else datetime.fromisoformat(str(start).replace("Z", "+00:00"))
    except ValueError:
        return True
    s = s.astimezone(timezone.utc) if s.tzinfo else s
    return abs((d - s.date()).days) <= 1


def link_names_row(r: Dict[str, Any]) -> bool:
    """False when the link's last slug (hyphenated, after any id or date)
    spells out 2+ words of 4+ letters and none is in the row's title or place:
    another site's event page with no date in it (a Brussels comedy night
    whose 'Tickets / info' is espaciomujermadrid.es/evento/taller-de-canto-
    coral-..., production 2026-10-15). Ids, bare hosts and one-word slugs say
    nothing, so they name the row. link_ok catches the dated kind."""
    link = r.get("link")
    if not link or "/" not in link:
        return True
    segs = [x for x in link.split("/", 1)[1].split("?", 1)[0].split("/") if x]
    while segs and (not re.search(r"[a-z]", segs[-1]) or _LEAF_DROP.fullmatch(segs[-1])
                    or (_STRONG_ID.search(segs[-1]) and "-" not in segs[-1])):
        segs.pop()
    if not segs or "-" not in segs[-1]:
        return True
    words = {w for w in re.split(r"[^a-z]+", _fold(segs[-1])) if len(w) >= 4 and w not in _SLUG_GENERIC}
    if len(words) < 2:
        return True
    own = re.sub(r"[^a-z0-9]", "", _fold((r.get("title") or "") + " " + (r.get("place_name") or "")))
    return any(w in own for w in words)


def copy_counts(r: Dict[str, Any]) -> bool:
    """A hidden copy's categories count toward its kept row's (merged_categories,
    categories_cover) unless its link is another event's page: another date
    (link_ok) or a slug naming another event (link_names_row). `r` carries
    title, place_name, starts_at and either `link` (canonical) or description."""
    if "link" not in r:
        r = dict(r, link=canonical_link(r.get("description")))
    return link_ok(r) and link_names_row(r)


def adds_categories(primary: Optional[str], extras: Optional[List[str]], category: Optional[str],
                    categories: Optional[List[str]]) -> bool:
    """The copy carries a category (but 'other') the kept row lacks: only such
    a copy's link decides anything (copy_counts), so only its text is read."""
    kept = {primary or DEFAULT_CATEGORY_KEY, DEFAULT_CATEGORY_KEY} | set(extras or [])
    return bool(({category or DEFAULT_CATEGORY_KEY} | set(categories or [])) - kept)


# ONE EVENT, EVERY SELLER (2026-11-28). The collapser hides the second row of an
# event two ticket sites list, and until now the hidden row's link went with it:
# a show sold on Ticketmaster and SeatGeek kept whichever link its kept row had.
# Measured that day over three UTC days of live rows (50,596 listed, report
# only): 1,669 copies to hide, 475 of them a seatgeek.com row beside a
# ticketmaster.com one, 27 SeatGeek beside TicketWeb. The kept row now carries
# one line naming the OTHER publishers its hidden copies link to, which
# ../mapsee turns into one chip per seller:
#
#     🎫 Also on — SeatGeek: https://seatgeek.com/...  ·  TicketWeb: https://...
#
# Written by mapsee_dedupe_events.seller_links_pass and by nothing else: to_row
# never writes it, because only the table knows which rows were hidden behind
# which. So the sync CARRIES a stored row's line onto the row it is about to
# write (carry_also_on, from unchanged_ids' own read: no extra request), or
# every refresh would rewrite the row without it and the collapser would put it
# back the next night, two non-HOT writes a week per kept row for nothing.
# The line is the description's LAST paragraph, after "Tickets / info:", so
# every reader that cuts the machine tail at its first marker drops it too.
# 🎫 U+1F3AB, not 🎟 U+1F39F: the latter is written with and without a
# variation selector, and a marker a regex must find has one spelling.
ALSO_ON_MARK = "\U0001F3AB Also on — "
ALSO_ON_RX = re.compile(r"(?:\n\n|^)\U0001F3AB Also on — [^\n]*(?=\n\n|$)")
ALSO_ON_MAX = 3                     # other sellers named on one kept row
_RAW_LINK_RX = re.compile(r"Tickets / info: (https?://[^\s]+)")
# Registrable name -> what a person calls the seller. A host not listed here is
# named by itself ('order.pnb.org'): a venue's own box office is a seller too.
SELLER_NAMES = {
    "ticketmaster": "Ticketmaster", "livenation": "Live Nation", "seatgeek": "SeatGeek", "axs": "AXS",
    "dice": "DICE", "ticketweb": "TicketWeb", "universe": "Universe", "tixr": "Tixr",
    "eventbrite": "Eventbrite", "etix": "Etix", "seetickets": "See Tickets", "eventim": "Eventim",
    "ticketek": "Ticketek", "moshtix": "Moshtix", "humanitix": "Humanitix", "showclix": "ShowClix",
    "feverup": "Fever", "gofevo": "Fevo", "meetup": "Meetup", "luma": "Luma", "lu": "Luma",
    "openagenda": "OpenAgenda", "facebook": "Facebook", "ra": "Resident Advisor",
}
_SECOND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu"}     # ticketmaster.co.uk, moshtix.com.au


def link_url(description: Optional[str]) -> Optional[str]:
    """The row's own 'Tickets / info:' URL as it was written (canonical_link
    lower-cases the path, and a Ticketmaster event id is case-sensitive)."""
    m = _RAW_LINK_RX.search(description or "")
    return m.group(1).rstrip(".,)") if m else None


def seller_key(link: Optional[str]) -> Optional[str]:
    """Who publishes this link: the registrable label of its host
    ('ticketmaster' for www.ticketmaster.com and ticketmaster.co.uk alike), so
    one seller's two country sites are one seller. None for no host."""
    if not link:
        return None
    try:
        host = urllib.parse.urlparse(link if "://" in link else "https://" + link).netloc.lower()
    except ValueError:
        return None
    host = host.split("@")[-1].split(":")[0]
    labels = [x for x in host.split(".") if x]
    if len(labels) < 2:
        return None
    if len(labels) >= 3 and labels[-2] in _SECOND_LEVEL and len(labels[-1]) == 2:
        return labels[-3]
    return labels[-2]


def seller_name(link: Optional[str]) -> Optional[str]:
    """'SeatGeek' for a seatgeek.com link; an unlisted host is named by itself
    without 'www.'. Never contains ':' or '·', the line's own separators."""
    key = seller_key(link)
    if not key:
        return None
    if key in SELLER_NAMES:
        return SELLER_NAMES[key]
    host = urllib.parse.urlparse(link if "://" in link else "https://" + link).netloc.lower()
    host = host.split("@")[-1].split(":")[0]
    host = host[4:] if host.startswith("www.") else host
    return host if re.fullmatch(r"[a-z0-9.-]+", host) else None


def also_on_line(kept_url: Optional[str], copy_urls: Iterable[str]) -> Optional[str]:
    """The kept row's line for these hidden copies' links, or None when no copy
    is on another publisher or the kept row has no link of its own. One entry per publisher that is not the kept
    row's own (a re-keyed Ticketmaster row beside a Ticketmaster row adds
    nothing), listed sellers first, then by name; at most ALSO_ON_MAX. The
    same inputs give the same bytes whatever order the copies were read in."""
    own = seller_key(kept_url)
    if not own:
        # A kept row with no link of its own gets no line: the line must sit
        # AFTER "Tickets / info:", which is where ../mapsee 0227 and every
        # other tail cut stop reading (a seller's URL slug is not prose).
        return None
    best: Dict[str, Tuple[str, str]] = {}
    for u in sorted(set(x for x in copy_urls if x)):
        key, name = seller_key(u), seller_name(u)
        if not key or not name or key == own or not re.match(r"https?://\S+$", u) or "·" in u:
            continue
        best.setdefault(key, (name, u))
    picked = sorted(best.items(), key=lambda kv: (kv[0] not in SELLER_NAMES, kv[1][0].lower(), kv[1][1]))
    if not picked:
        return None
    return ALSO_ON_MARK + "  ·  ".join(f"{name}: {u}" for _, (name, u) in picked[:ALSO_ON_MAX])


def read_also_on(description: Optional[str]) -> Optional[str]:
    """The stored line, without its paragraph break, or None."""
    m = ALSO_ON_RX.search(description or "")
    return m.group(0).strip() if m else None


def with_also_on(description: Optional[str], line: Optional[str]) -> Optional[str]:
    """`description` with exactly this line as its last paragraph (None: with
    no such line). Idempotent: with_also_on(with_also_on(d, l), l) is the same."""
    body = ALSO_ON_RX.sub("", description or "").strip("\n")
    if not line:
        return body or None
    return f"{body}\n\n{line}" if body else line


def carry_also_on(want: Dict[str, Any], stored: Dict[str, Any]) -> bool:
    """Put the STORED row's seller line on the row about to be written, in
    place, when ours has none (to_row never writes one). True when it did.
    The collapser alone decides what the line says and when it goes: a row it
    no longer keeps loses the line on its next pass, not here."""
    line = read_also_on(stored.get("description"))
    if not line or "description" not in want or read_also_on(want.get("description")):
        return False
    want["description"] = with_also_on(want.get("description"), line)
    return True


# "workout" is a live metaphor and the classifier kept believing it. A glass-
# fusing craft class opens "Your weekly creative workout starts here!" and was
# promoted to fitness on that phrase alone — the description-reading rule's one
# remaining false positive after URLs were excluded (measured: 6 description-only
# matches in a 300-row sample, 2 wrong, both of which this and _strip_urls now
# catch).
#
# Deliberately a short list of MODIFIERS rather than an attempt to understand the
# sentence. "creative/mental/brain workout" is a figure of speech in every
# listing that uses it; "morning workout" is not. Extending this list is cheap;
# guessing at intent is not.
_FITNESS_METAPHOR_RX = re.compile(
    r"\b(creative|mental|brain|mind|memory|vocabulary|financial|emotional|"
    r"spiritual|social|linguistic)\s+work\s?outs?\b|"
    r"\bwork\s?outs?\s+(?:for|of)\s+(?:the\s+)?(?:mind|brain|soul|imagination)\b",
    re.I)


# ADX's “Butch Bootcamp: Craft Circle” is a craft programme; remove the brand
# phrase only in this exact context. A bare bootcamp remains fitness evidence.
_FITNESS_NONWORKOUT_TITLE_RX = re.compile(
    r"\bButch\s+Bootcamp\s*:\s*Craft\s+Circle\b", re.I)


def _fitness_text(rec: Dict[str, Any], limit: int = 0) -> str:
    """Fitness-only title/description text with known non-workout names removed."""
    return _FITNESS_NONWORKOUT_TITLE_RX.sub(" ", _classify_text(rec, limit))


def _fitness_title(rec: Dict[str, Any]) -> str:
    """The title-only fitness predicate, after narrow brand-name suppression."""
    return _FITNESS_NONWORKOUT_TITLE_RX.sub(" ", rec.get("name") or "")


def _classify_text(rec: Dict[str, Any], limit: int = 0) -> str:
    """The text a keyword rule is allowed to classify on.

    ONE place, because doing this in some paths and not others is how both of
    this file's classification bugs happened. URLs went first — a Meetup slug is
    the name of a group, not a claim about an event — and the metaphor guard had
    to follow the same route: it was added to the primary fitness rule only, and
    CI immediately caught "creative workout" still handing a glass-fusing class a
    fitness SECONDARY, which is what puts it on wegosie. The primary read clean
    and the event was still in the wrong lens.
    """
    desc = rec.get("description") or ""
    if limit:
        desc = desc[:limit]
    text = _strip_urls(f"{rec.get('name') or ''} {desc}")
    return _FITNESS_METAPHOR_RX.sub(" ", text)


def _fitness_strong_hit(rec: Dict[str, Any]) -> bool:
    """Does the STRONG fitness rule fire on this record's title + description?

    One place, so the primary rule and the secondary-override decision can never
    disagree about what fired. URLs are removed (a slug is not a claim about the
    event) and figurative uses of "workout" are neutralised before matching.
    """
    return bool(_FITNESS_STRONG_RX.search(_fitness_text(rec)))


def _strong_fitness_override(rec: Dict[str, Any], base: str) -> bool:
    """Did the strong fitness rule beat a keyword-derived key? Used to decide
    whether that key is worth keeping as a secondary — see derive_categories."""
    return base in _WEAK_KEY_FOR_FITNESS and _fitness_strong_hit(rec)


def _base_category(rec: Dict[str, Any]) -> str:
    """The source's own classification, mapped to a Mapsee key — no promotions."""
    raw = (rec.get("category") or "").strip().lower()
    return raw if raw in MAPSEE_CATEGORY_KEYS else CATEGORY_KEYS.get(raw, DEFAULT_CATEGORY_KEY)


def _classifiable(rec: Dict[str, Any]) -> Dict[str, Any]:
    """The record as the rules must read it: HTML entities decoded.

    _clean_text decodes them on the way INTO the table, but the rules ran on the
    raw record, so the map showed "Kitsilano Farmer's Market" while the
    classifier read "Farmer&#39;s Market", and every rule with an apostrophe or
    an ampersand in it ("Kids' Club", "Craft & Country Fair", "thrift &
    vintage") missed. 293 of 40,920 distinct listings from 831 feeds carried one
    in the title on 2026-09-28, 25 feeds, Trumba nearly all of them. A copy, so
    the row that is written keeps going through _clean_text as before."""
    name, desc = rec.get("name") or "", rec.get("description") or ""
    if "&" not in name and "&" not in desc:
        return rec
    return dict(rec, name=html.unescape(name), description=html.unescape(desc))


def derive_categories(rec: Dict[str, Any]) -> Tuple[str, Optional[List[str]]]:
    """(primary, secondaries) for one record. Secondaries is None, never [], so
    the column stays NULL — 0108's CHECK rejects an empty array."""
    rec = _classifiable(rec)
    base = _base_category(rec)
    primary = map_category(rec)

    extras: List[str] = []

    def add(key: str) -> None:
        if key and key != primary and key in MAPSEE_CATEGORY_KEYS and key not in extras:
            extras.append(key)

    # 1. A promotion fired => the source's own key survives as a secondary.
    #    'other' carries no information, so it is not worth a slot.
    #
    #    EXCEPT when the strong fitness rule overrode a keyword guess. That key
    #    was never a classification — Meetup's "dance" sweep calling a park
    #    workout a party — so carrying it forward would leave that workout on
    #    bar.ventures, which is the mislabelling the override exists to fix.
    #
    #    And never a keyword sweep's guess that map_category just REFUSED: that
    #    key was demoted because the text does not back it, and re-adding it
    #    here puts the event straight back on the door it was taken off. See
    #    _refused_sweep_guess for the Berlin row this left on fleabop.
    if base != primary and base != DEFAULT_CATEGORY_KEY \
       and not (primary == "fitness" and _strong_fitness_override(rec, base)) \
       and not _refused_sweep_guess(rec, base):
        add(base)

    # 2. Anything a source already told us explicitly (no adapter emits this
    #    today, but Eventbrite subcategories and Dice genres are the obvious
    #    next win, and this is the seam they plug into).
    for c in (rec.get("categories") or []):
        add(str(c).strip().lower())

    # 2b. A walk, run or ride for a cause reaches the community doors (see
    #     _CAUSE_WALK_RX). AHEAD of the keyword signals, because those read the
    #     description and would take the last slot first: a 5K's blurb says
    #     "food trucks" and "live music" far more often than its title names
    #     the charity. BEHIND what the source said, so it never displaces a
    #     key the source chose; of 347 cause-named RunSignup races only 2
    #     arrive with both slots taken (trail plus road), and both already
    #     reach plansie on `outdoors`. What it does displace, over the 1,881
    #     races' titles: 17 keyword secondaries, 7 of them `running` beside a
    #     fitness primary (the same door) and 10 `kids`, half of those words
    #     naming who the money is for ("Toys for Tots", "Christmas for Kids").
    if primary not in _NO_CAUSE_WALK_FROM and _cause_walk_hit(_strip_urls(rec.get("name") or "")):
        add("community")

    # 3. Keyword signals, in the fixed priority of _SECONDARY_RX.
    #    URLs stripped for the same reason map_category strips them: a link in a
    #    description — including the two this pipeline writes itself — puts
    #    arbitrary words in front of the classifier. Without this, a karate
    #    listing whose Meetup slug reads `…-yoga-karate-writing-…` picks up a
    #    fitness SECONDARY off the slug, and an event whose only mention of yoga
    #    is inside our own generated Google search URL reaches wegosie on it.
    text = _classify_text(rec, _DESC_SCAN_CHARS)
    fitness_text = _fitness_text(rec, _DESC_SCAN_CHARS)
    title = _strip_urls(rec.get("name") or "")
    for key, rx in _SECONDARY_RX:
        if len(extras) >= MAX_EXTRA_CATEGORIES:
            break
        if key == "fitness" and primary in _NO_FITNESS_SECONDARY_FROM:
            continue
        # A pub quiz named after a song about a thrift shop is not a market.
        # "Monday Night Trivia: Thrift Shop Bulls**t" is the live one, and it was
        # the single false positive in 138 second-hand matches — cheap to refuse,
        # and the shape recurs every time a venue names a night after a lyric.
        if key == "market" and _NOT_A_MARKET_RX.search(text):
            continue
        if key == "party" and (_from_civic_timetable(rec) or not _nightlife(text, title)):
            continue
        # A volunteer shift keeps no door a guest would choose it from - see
        # _SHIFT_RX for the Silent Disco set-up crew that reached bar.ventures.
        if key in _GUEST_KEYS and primary == "volunteer" and _SHIFT_RX.search(text):
            continue
        # THE KIDS GUARD WAS ONLY EVER ASKED ABOUT THE PRIMARY, and the primary
        # is the path that reads titles. This one reads descriptions, so it is
        # the path an adults' listing actually arrives down: "Seattle Gay Online
        # Speed Dating" reached plansie's kids layer as a SECONDARY, off the age
        # brackets in its blurb, with _NOT_FOR_KIDS_RX never consulted. Bounding
        # the age range fixes that listing; this is the backstop for the next
        # one, because "Pokémon", "LEGO", "teens" and "anime club" all have a
        # grown-ups' night somewhere. Withholds only — it can never move an
        # event off a layer it already has.
        if key == "kids" and _ADULTS_ONLY_RX.search(text):
            continue
        # And the title guard itself, which only the primary ever asked: see
        # _KIDS_CO_AUDIENCE_RX for "LEGO for Adults" and "Teen & Adult Crochet".
        # A talk for the parents is withheld whatever else it names, because
        # its topic IS the children.
        if key == "kids" and (_ABOUT_KIDS_RX.search(title)
                              or (_NOT_FOR_KIDS_RX.search(title)
                                  and not _KIDS_CO_AUDIENCE_RX.search(title))):
            continue
        # The non-English kids words read the TITLE only (see _KIDS_INTL_RX:
        # in a description they are ticket prices), under the title guard.
        if key == "kids" and _KIDS_INTL_RX.search(title) and not _NOT_FOR_KIDS_RX.search(title):
            add(key)
            continue
        # So do the English ones in _KIDS_TITLE_RX, and never from a bill.
        if key == "kids" and _KIDS_TITLE_RX.search(title) \
                and primary not in _NO_KIDS_TITLE_SECONDARY_FROM:
            add(key)
            continue
        # The same predicate as the primary: a description that names a
        # volunteer handler or a food bank sponsor is not a shift.
        if key == "volunteer":
            if _volunteer_hit(rec):
                add(key)
            continue
        if (rx.search(fitness_text) if key == "fitness" else rx.search(text)):
            add(key)

    return primary, (extras[:MAX_EXTRA_CATEGORIES] or None)


# Formats that borrow retail words for a night out. Checked only against the
# market secondary, and only ever to WITHHOLD a layer — it can never move an
# event off the lens it is already on.
#
# "Bazaar Crafts, ages 60+" is Toronto's name for a seniors' craft session (40
# rows at five community centres, 09:30-12:30, 2026-10-03), not a bazaar: the
# crafts are being MADE. A bazaar crafts SALE, fair, market or show still is one.
_NOT_A_MARKET_RX = re.compile(
    r"\b(trivia|quiz\s+night|pub\s+quiz|bingo|karaoke|open\s+mic)\b"
    r"|\bbazaar\s+crafts?\b(?!\s+(?:sales?|fairs?|markets?|shows?))", re.I)


_URL_RX = re.compile(r"https?://\S+", re.I)


def _strip_urls(text: str) -> str:
    """Remove URLs before keyword classification.

    The strong fitness rule is the only one allowed to read the DESCRIPTION, and
    descriptions carry links — including two this pipeline writes itself, the
    "Tickets / info:" line and the "🔎 More on this show" Google search. Both put
    arbitrary words in front of the classifier as URL text.

    Found 2026-08-12 while auditing why yoga was landing in food. Live examples:
    "Breathing Ecstasy: Tantric Way of Breathing" matched on `yoga` inside OUR
    OWN generated search URL (…q=Yoga%20Society%20Of%20San%20Francisco…), and a
    karate listing matched on `yoga` inside the meetup group slug
    `san-francisco-yoga-karate-writing-meetup-group`. A slug is not a statement
    about what an event is, and a URL we generated is not evidence at all —
    letting either decide the category is the pipeline classifying its own
    output.
    """
    return _URL_RX.sub(" ", text or "")


# Adapters whose category is the SEARCH TERM that found the event rather than
# anything the source said about it. Matched against the `source` on each stored
# source ref, which the markets adapter namespaces ("market:osm-berlin-de"), so
# the comparison is on the part before the colon.
_KEYWORD_SWEEP_SOURCES = {"meetup"}


def _from_keyword_sweep(rec: Dict[str, Any]) -> bool:
    return any(str(s.get("source") or "").split(":", 1)[0].strip().lower()
               in _KEYWORD_SWEEP_SOURCES
               for s in (rec.get("sources") or []))


def _refused_sweep_guess(rec: Dict[str, Any], key: str) -> bool:
    """Is `key` a keyword sweep's GUESS that the event's own text does not back?

    ONE place, for the two callers that must agree: map_category demotes the
    guess, and derive_categories must then not carry it forward as a secondary.
    They disagreed. The market demotion shipped in map_category alone, and
    derive_categories kept "the source's own key" as a secondary like any other
    - so the Berlin Magic: the Gathering night that note records as fixed
    became ('community', ['market', ...]) and stayed on fleabop. A lens matches
    `category = any(keys) OR categories && keys`, so the demotion had only ever
    changed the pin's colour.

    `kids` is the same trap, measured 2026-09-24 on the live kids layer of 24
    metros. Meetup's sweep files `family` and `storytime` hits as kids, and its
    eventSearch is fuzzy: New York's layer was 41 primary-kids rows of which 4
    were for children - Shut Up & Write! sessions, an investor rooftop, Jewish
    speed dating, a Toastmasters club. Barcelona's was 29 with about 4 real:
    singles dinners, seven speed-dating nights, a pirate-boat party,
    family-constellation therapy. Denver, Austin, Toronto, Madrid, Amsterdam and
    London the same.

    `volunteer` too, measured 2026-10-23 over 12 metros: 27 of the door's 75
    primary rows were Meetup's "volunteer" sweep returning a wine-and-paint
    afternoon, a knitting workshop, beach volley, Toastmasters, a meditation.
    """
    if not _from_keyword_sweep(rec):
        return False
    text = _classify_text(rec, _DESC_SCAN_CHARS)
    if key == "market":
        return not _MARKET_RX.search(text)
    if key == "volunteer":
        return not (_volunteer_hit(rec) or _VOLUNTEER_BACKING_RX.search(text))
    if key == "kids":
        title = _strip_urls(rec.get("name") or "")
        if _NOT_FOR_KIDS_RX.search(title) or _ABOUT_KIDS_RX.search(title) \
                or _ADULTS_ONLY_RX.search(text):
            return True
        return not (_KIDS_RX.search(text) or _KIDS_BACKING_RX.search(text)
                    or _KIDS_INTL_RX.search(title) or _KIDS_TITLE_RX.search(title))
    return False


def map_category(rec: Dict[str, Any]) -> str:
    """Map the captured category to a Mapsee frontend category KEY (site/js/app.js).
    Accepts a Ticketmaster segment / schema.org @type, OR an already-valid Mapsee
    key (e.g. from an open-data source config). Clearly-volunteer events sitting in a
    generic bucket are promoted to the 'volunteer' layer by keyword.

    Still the PRIMARY-only answer: the pin colour, the emoji and _compute_end all
    need exactly one key. derive_categories() wraps this for the full set."""
    rec = _classifiable(rec)
    raw = (rec.get("category") or "").strip().lower()
    key = raw if raw in MAPSEE_CATEGORY_KEYS else CATEGORY_KEYS.get(raw, DEFAULT_CATEGORY_KEY)
    # A FUZZY SEARCH'S KEYWORD IS NOT A CLASSIFICATION. Meetup's eventSearch is
    # not a phrase match: the adapter sweeps "farmers market" and "night market"
    # and files whatever comes back under `market`, because the keyword that
    # found an event is normally a decent guess at its layer. For `market` it is
    # not, because "market" is a business word before it is a shopping one.
    # Measured 2026-08-16, every `market` event in Berlin was a Meetup row and
    # none was a market: stand-up comedy (x3), a Magic: the Gathering night, a
    # run club, an e-commerce breakfast, a homebuyers' meetup and a meditation.
    # fleabop's whole supply in that city was wrong.
    #
    # Demoted only when the text does not back the claim, and only for a source
    # that GUESSED. Provenance is what makes that safe: market_sources.json and
    # tribe_sources.json state `market` deliberately, and "Randolph Street
    # Market" would not survive a title test — so a text-only rule would throw
    # away the real supply to fix the fake.
    #
    # 'community' rather than 'other', because these are Meetup socials and the
    # promotion rules below can still move them onto a better layer from there.
    #
    # `kids` and `volunteer` too, and for the same reason - see
    # _refused_sweep_guess. The branch there does nothing unless the key is in
    # this tuple: on 2026-10-23 "WINE & PAINT" still derived volunteer without it.
    if key in ("market", "kids", "volunteer") and _refused_sweep_guess(rec, key):
        key = "community"
    if key in _PROMOTABLE_TO_VOLUNTEER:
        # URL-stripped like every other description read: a Meetup group slug
        # such as …-volunteer-cleanup-group- is the name of a GROUP, not a
        # statement that this event is a volunteering shift. And the description
        # has to ASK for volunteers, not mention one: see _VOLUNTEER_CALL_RX.
        if _volunteer_hit(rec):
            return "volunteer"
    if key in _PROMOTABLE_TO_THEATER and _THEATER_RX.search(rec.get("name") or ""):
        return "theater"           # comedy/standup/film at a music venue -> stage layer
    # The kids RULE reads the title only, like every other primary rule. The
    # GUARD reads both, because a guard can only ever withhold: "Pokémon TCG
    # League" and "LEGO Night" are kids words in a title with "Adults only —
    # 21+" and "An 18+ evening" in the blurb, and the title-only guard could not
    # see either. _ADULTS_ONLY_RX rather than _NOT_FOR_KIDS_RX for the
    # description half — see its note for the price table that proves the
    # difference.
    if key in _PROMOTABLE_TO_KIDS \
            and (_KIDS_RX.search(rec.get("name") or "") or _KIDS_INTL_RX.search(rec.get("name") or "")
                 or _KIDS_TITLE_RX.search(rec.get("name") or "")) \
            and not _NOT_FOR_KIDS_RX.search(rec.get("name") or "") \
            and not _ABOUT_KIDS_RX.search(rec.get("name") or "") \
            and not _ADULTS_ONLY_RX.search(_classify_text(rec, _DESC_SCAN_CHARS)):
        return "kids"              # storytime/family day hiding in community/learning
    if key in _PROMOTABLE_TO_PARTY and _nightlife(rec.get("name") or "") \
            and not _from_civic_timetable(rec):
        return "party"             # crawls/happy hours/karaoke -> the nightlife layer
    # Last in the chain deliberately: a volunteer trail-work party, a kids' karate
    # storytime or a boxing-themed club night should keep the more specific layer
    # the rules above already found for it.
    if key in _PROMOTABLE_TO_FITNESS and _FITNESS_RX.search(_fitness_title(rec)):
        return "fitness"           # yoga/HIIT/climbing hiding in community/learning
    # …and the strong rule, which may also read the description and may override a
    # keyword-derived key (see _WEAK_KEY_FOR_FITNESS). URLs are stripped first —
    # see _strip_urls for why that is not cosmetic.
    if key in _WEAK_KEY_FOR_FITNESS and _fitness_strong_hit(rec):
        return "fitness"
    return key


def primary_url(rec: Dict[str, Any]) -> Optional[str]:
    for s in rec.get("sources", []):
        if s.get("url"):
            return s["url"]
    return None


def venue_show_search_url(rec: Dict[str, Any]) -> Optional[str]:
    """A web-search deep link that lands on the VENUE'S OWN page for this show.
    Ticketmaster/SeatGeek listings routinely omit detail the venue's site has
    (support acts, set times, age limits, doors, parking). Their data carries no
    field for the venue's own URL, so we build a Google search scoped to
    venue + headliner + date — the venue's own event page is almost always the
    top hit. Venue-fed events skip this: their Tickets / info link already IS the
    venue page (see to_row). Returns None without a venue name to search on."""
    venue = (rec.get("venue_name") or "").strip()
    if not venue:
        return None
    terms = [venue]
    artist = _pick_artist(rec)
    if artist and artist.strip().lower() != venue.lower():
        terms.append(artist.strip())
    date = str(rec.get("start_local") or rec.get("start_utc") or "")[:10].strip()
    if date:
        terms.append(date)
    return f"https://www.google.com/search?q={urllib.parse.quote(' '.join(terms))}"


_WS_RUN = re.compile(r"[ \t ]{2,}")


_HTML_TAG = re.compile(
    r"</?(?:p|span|div|br|hr|a|b|i|u|em|strong|ul|ol|li|dl|dt|dd|h[1-6]|table|thead|tbody|tr|td|th|"
    r"img|font|blockquote|pre|code|small|sub|sup|section|article|header|footer|nav|figure|figcaption|"
    r"iframe|style|script)\b[^>]*>", re.I)


# UTF-8 READ AS WINDOWS-1252, UNDONE. "High Holidays â€“ preparing", "itâ€™s": a
# feed decoded its own UTF-8 bytes as cp1252 before sending them, so every byte
# 0x80-0xFF became cp1252's character for that byte. The inverse: each character
# back to the byte cp1252 would have made it from (Latin-1 for 0xA0-FF, cp1252's
# own table for the 27 in 0x80-9F), then decode as UTF-8 STRICTLY. A string that
# was never mojibake fails one of the two steps and comes back untouched ("Ã la
# carte" is C3 20, invalid). Gated on the telltales; twice, for the feed that did
# it twice. The app makes the same repair at render for rows already stored.
_MOJI_MARK = ("â€", "Ã", "Â")
_CP1252_HIGH = {0x20ac: 0x80, 0x201a: 0x82, 0x0192: 0x83, 0x201e: 0x84, 0x2026: 0x85, 0x2020: 0x86, 0x2021: 0x87, 0x02c6: 0x88,
                0x2030: 0x89, 0x0160: 0x8a, 0x2039: 0x8b, 0x0152: 0x8c, 0x017d: 0x8e, 0x2018: 0x91, 0x2019: 0x92, 0x201c: 0x93,
                0x201d: 0x94, 0x2022: 0x95, 0x2013: 0x96, 0x2014: 0x97, 0x02dc: 0x98, 0x2122: 0x99, 0x0161: 0x9a, 0x203a: 0x9b,
                0x0153: 0x9c, 0x017e: 0x9e, 0x0178: 0x9f}


def _fix_mojibake(s: str) -> str:
    for _ in range(2):
        if not any(m in s for m in _MOJI_MARK):
            return s
        out = bytearray()
        for ch in s:
            o = ord(ch)
            if o < 0x100:
                out.append(o)
            elif o in _CP1252_HIGH:
                out.append(_CP1252_HIGH[o])
            else:
                return s
        try:
            s = bytes(out).decode("utf-8")
        except UnicodeDecodeError:
            return s
    return s


def _clean_text(s: Optional[str]) -> Optional[str]:
    """Decode HTML entities the feeds send pre-encoded (&#39; -> ', &#160; -> space,
    &amp; -> &) and normalize whitespace, so the DB stores clean display text for
    EVERY consumer (map pins, push notifications, flyers, OG images, search) instead
    of raw entity codes. Canonical fix: clean once here at the write boundary."""
    if not s:
        return s
    s = _fix_mojibake(str(s))
    s = html.unescape(s)
    s = _HTML_TAG.sub(" ", s)          # strip HTML tags (<p>, <span>, <br>, ...)
    s = s.replace(" ", " ")            # decoded nbsp -> normal space
    s = _WS_RUN.sub(" ", s)                 # collapse space/tab runs (keeps newlines)
    return s.strip()


# --- description size control -------------------------------------------------
# `description` is the single largest thing in the events table: measured at
# ~999 chars average across aggregated rows, ~172 MB of a 380 MB table, with a
# heavy tail (p50 681, p90 1996, p99 5073, max 17090). Migration 0055 sized it at
# "300-500 bytes" when it dropped the column from events_near; it has since
# doubled. At ~1KB most values also sit UNDER Postgres's ~2KB TOAST threshold,
# so they are stored inline and never compressed.
#
# Cap the SOURCE PROSE ONLY, before it becomes parts[0]. The lines appended after
# it - 📍 address, "Tickets / info:", 🔎 More on this show, 🎵 Listen - are the
# deep link and the facts. Truncating the ASSEMBLED string would cut off exactly
# what the aggregator exists to preserve ("we take the facts, keep a deep link").
#
# 800 leaves the median description untouched and trims only the long tail. Cut
# on a sentence boundary where there is one nearby, else a word boundary, so the
# text never ends mid-word.
DESCRIPTION_MAX = 800


# The longest final paragraph this will protect from the cut. An attribution is
# one short line; a genuine closing paragraph of prose is usually longer than
# this, and keeping IT would move the ellipsis somewhere it reads oddly.
TAIL_KEEP_MAX = 200


def _cap_prose(text: Optional[str]) -> Optional[str]:
    """Trim over-long SOURCE prose to DESCRIPTION_MAX, on a natural boundary.

    THE LAST LINE IS LOAD-BEARING AND THIS USED TO CUT IT OFF. Four adapters end
    their description with a LICENCE ATTRIBUTION — OpenActive's "via OpenActive,
    licensed CC-BY 4.0.", and the "OpenStreetMap contributors (ODbL)." line the
    three OSM adapters carry — and every one of them is the term the data is held
    on rather than a footer. Cutting from the END therefore deleted the licence
    from exactly the richest rows: mapsee_ingest_openactive lets a body run to
    900 characters on its own, so anything near that overflowed 800 and lost the
    line, silently, on a row that otherwise looked perfect.

    It cost more than the licence. mapsee_retire_openactive_slots,
    mapsee_retire_perday_osm and mapsee_retire_thin_artwork all identify their
    own rows BY that mark — "a row without it is not ours to judge" — so a
    truncated row could never be retired, audited or corrected by any of them.

    So a SHORT final paragraph survives and the head is trimmed to make room.
    """
    if not text or len(text) <= DESCRIPTION_MAX:
        return text

    head, sep, tail = text.rpartition("\n\n")
    if sep and 0 < len(tail) <= TAIL_KEEP_MAX:
        room = DESCRIPTION_MAX - len(tail) - len(sep) - 1      # -1 for the ellipsis
        if room > 0:
            return _cut(head, room) + "…" + sep + tail
    return _cut(text, DESCRIPTION_MAX - 1) + "…"


def _cut(text: str, limit: int) -> str:
    """`text` shortened to at most `limit`, on the nearest natural boundary."""
    if len(text) <= limit:
        return text
    head = text[:limit]
    cut = max(head.rfind(". "), head.rfind("! "), head.rfind("? "))
    if cut < limit * 0.6:                    # no sentence break near the end
        cut = head.rfind(" ")
    if cut <= 0:                             # one enormous unbroken token
        cut = limit
    return head[:cut].rstrip(" ,;:.!?-—")


def _street_address(rec: Dict[str, Any]) -> Optional[str]:
    """The venue's street address (e.g. '200 University St, Seattle, WA 98101'), or
    None when the source has no street line. Shown as a 📍 line in the description;
    the map link still routes to the exact geocoded coordinates regardless."""
    line1 = (rec.get("address") or "").strip().rstrip(".")
    if not line1:
        return None
    postal = clean_postal_code(_clean_text(rec.get("postal_code")))
    state_zip = " ".join(p for p in (rec.get("region"), postal) if p)  # "WA 98101"
    return ", ".join(p for p in (line1, rec.get("city"), state_zip) if p)


# A venue name that means "there is no venue".
#
# Matches the WHOLE string, not a prefix. That is the important part, and it was
# not obvious: an earlier prefix-anchored version correctly ignored "The Online
# Lounge" and "Remoteness Gallery" (no word boundary) but dropped "Virtual
# Reality Arcade, 5th Ave" — a real, physical, addressable venue.
#
# The asymmetry decides the rule. A false positive silently deletes a real
# event and nobody finds out; a false negative leaves one online event in the
# corpus, which is the status quo and visible. So this only fires when the venue
# field is a bare placeholder and nothing else — "Online event" yes, anything
# with a street or a proper noun attached to it, no.
_VIRTUAL_WORDS = r"(online|virtual|remote|livestream|live\s*stream|webinar|zoom|" \
                 r"google\s*meet|microsoft\s*teams|ms\s*teams|twitch|youtube\s*live|" \
                 r"web\s*conference|video\s*call|tbd|tba|to\s*be\s*announced|n/?a|none)"
_VIRTUAL_SUFFIX = r"(event|events|meeting|session|class|classes|only|venue|location|" \
                  r"gathering|workshop|webinar|stream|call)"
# Any run of placeholder words and placeholder nouns, and nothing else. The
# repetition is not decoration: a dry run over 1,000 live venue strings caught
# "Online event" and "TBA" but left "Virtual/Online", which is the same
# placeholder written with a slash. Two of these words in a row is still two of
# these words; one real proper noun anywhere in the string and it is a venue.
_VIRTUAL_VENUE_RX = re.compile(
    rf"^{_VIRTUAL_WORDS}([\s\-:/&,]+({_VIRTUAL_WORDS}|{_VIRTUAL_SUFFIX}))*$", re.I)


def is_virtual(rec: Dict[str, Any]) -> bool:
    """Does this event happen at no physical place?

    WHY THIS DROPS THE EVENT
    ------------------------
    mapsee.me is a map. An event with no location is not a thing this product
    can show, and pretending otherwise cost real damage before this existed:
    the venue string "Online event" was handed to the geocoder, which matched
    it to an atoll in the Pacific, and roughly 7% of the sitemap ended up as
    event pages pinned at (-8.521, 179.196) — open water near Tuvalu, ~35km
    from no metro at all. Those pages could never appear on a /c/ page, and
    their Event JSON-LD asserted OfflineEventAttendanceMode plus a fabricated
    GeoCoordinates, which is exactly the kind of invented markup the rest of
    this pipeline is careful never to emit.

    Meetup's adapter already reached this conclusion independently and returns
    None for venue-less events (mapsee_ingest_meetup.py). This applies the same
    rule to every source, in the one place they all funnel through.

    Checked on the SOURCE record rather than the built row so the event is
    dropped before it is geocoded — the false coordinate is never created, not
    created and then discarded.
    """
    for field in ("venue_name", "venue", "place_name"):
        v = rec.get(field)
        if not isinstance(v, str):
            continue
        # Collapse whitespace and drop surrounding punctuation before matching,
        # so "  Online Event. " and "(online)" are the same placeholder as
        # "Online event" rather than three strings that each need their own rule.
        norm = re.sub(r"\s+", " ", v).strip().strip(" .,;:!-()[]\"'")
        if norm and _VIRTUAL_VENUE_RX.match(norm):
            return True
    return False


# WHERE A WHOLE LEAGUE IS STREAMED BY ONE SERVICE - and nowhere else. Keyed on
# the source's own sub-genre (NormalizedEvent.genre; Ticketmaster names the
# league there), never on a title: "Seattle vs Montreal" could be a soccer
# match on Apple TV or a hockey game on something else, and the row knows
# which only because Ticketmaster said "MLS". MLS is here because every MLS
# match is on Apple TV (the league's 2023-2032 deal); a league whose games
# split across networks per fixture has no honest single answer and is NOT a
# candidate for this table, however big it is. The URL is the short alias
# Apple keeps stable (it 301s to the channel page) - verified 2026-10-17; the
# three collection/room URLs that seemed right from memory were all 404.
#
# EACH SERVICE SAYS WHETHER IT IS FREE, and free goes FIRST - in the line, and
# so in the chip the app makes of it, which points at the first service. "No
# subscription" is the thing a person deciding whether to watch wants to know
# before the name of the service, and a rule that listed a paywall ahead of a
# free stream would be recommending the wrong one. Apple TV is a subscription:
# MLS's free matches are a weekly selection, not a fact about the league, and a
# flag that was true for some fixtures would be a lie on the rest.
BROADCAST_RULES = {
    # league: ((service, url, free), ...) - keep free ones first; sorted anyway
    "MLS": (("Apple TV", "https://tv.apple.com/mls", False),),
}


def broadcast_for(rec: Dict[str, Any], category_key: Optional[str]):
    """((service, url, free), ...) for a listing whose league is streamed in
    known places, FREE FIRST; () otherwise. Sports only - a concert's genre is
    not a league."""
    if category_key != "sports":
        return ()
    rules = BROADCAST_RULES.get(str(rec.get("genre") or "").strip(), ())
    return tuple(sorted(rules, key=lambda r: not r[2]))


def _headliner(rec: Dict[str, Any]) -> Optional[str]:
    """lineup[0], when the source named a performer at all."""
    lu = rec.get("lineup") or []
    if isinstance(lu, list) and lu and str(lu[0]).strip():
        return str(lu[0]).strip()
    return None


def _pick_artist(rec: Dict[str, Any]) -> Optional[str]:
    """Best guess at the performer to build listen links from: the headliner
    (lineup[0]) if present, else the event title. Not the promoter — that's the
    booking company, not the act."""
    name = (rec.get("name") or "").strip()
    return _headliner(rec) or name or None


# Exact public promoter labels in Ticketmaster's Discovery feed. These are
# the organizers' domains, not sales pages or a venue inferred from a title.
_TM_ORGANIZERS = {
    "LIVE NATION MUSIC": "https://www.livenation.com/",
    "SAN ANTONIO LIVESTOCK & EXPO": "https://www.sarodeo.com/",
}


def _host_name(rec: Dict[str, Any]) -> str:
    """The actual promoter when Ticketmaster gives a real one; otherwise 'mapsee.me'.
    Skips generic filler like 'PROMOTED BY VENUE'."""
    p = (rec.get("promoter") or "").strip()
    if not p or "promoted by venue" in p.lower():
        return "mapsee.me"
    return p


_TF = None                                             # lazily-built TimezoneFinder


def _us_tz_by_lon(lat: float, lon: float) -> Optional[str]:
    """Coarse US timezone from coordinates — fallback when timezonefinder isn't
    installed. Fixes the big offset errors (e.g. Pacific parks); only ~1h off in
    edge cases like Arizona (no DST)."""
    if lat >= 51 and lon <= -129:
        return "America/Anchorage"
    if lon <= -150:
        return "Pacific/Honolulu"
    if lon <= -114:
        return "America/Los_Angeles"
    if lon <= -100:
        return "America/Denver"
    if lon <= -85:
        return "America/Chicago"
    return "America/New_York"


def _tz_for(lat, lon):
    """IANA timezone for coordinates — precise via timezonefinder when available,
    else a coarse US longitude fallback."""
    try:
        lat = float(lat)
        lon = float(lon)
    except (TypeError, ValueError):
        return None
    return _tz_at(lat, lon)


# Cached per point: a community centre's hundreds of sessions share one, and the
# daily time-change check (time_changed) asks for every stored naive-time row.
# Measured on 20,000 naive rows: 3.85 s uncached (~19 s per 100k) with
# timezonefinder; see the note in docs/agents/running.md.
@functools.lru_cache(maxsize=65536)
def _tz_at(lat: float, lon: float):
    name = None
    try:
        from timezonefinder import TimezoneFinder
        global _TF
        if _TF is None:
            _TF = TimezoneFinder()
        name = _TF.timezone_at(lat=lat, lng=lon)
    except Exception:
        name = None
    if not name:
        name = _us_tz_by_lon(lat, lon)
    try:
        return ZoneInfo(name) if name else None
    except Exception:
        return None


_OFFSET_RE = re.compile(r"[+-]\d{2}:\d{2}$")


def _to_utc_if_naive(s: Optional[str], lat, lon) -> Optional[str]:
    """A NAIVE local datetime (no 'Z', no offset — e.g. NPS "2026-07-20T10:00:00")
    is converted to real UTC using the event's coordinates, so it isn't stored
    shifted by the local UTC offset. Already-UTC/offset/date-only values pass
    through untouched."""
    if not s:
        return s
    s = str(s).strip()
    if len(s) == 10:                                   # date-only (all-day)
        return s
    if s.endswith("Z") or _OFFSET_RE.search(s):        # already timezone-aware
        return s
    tz = _tz_for(lat, lon)
    if tz is None:
        return s
    try:
        dt = datetime.fromisoformat(s).replace(tzinfo=tz)
    except ValueError:
        return s
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---- AN ALL-DAY EVENT HAPPENS ON A DAY, AND A DAY HAS A PLACE ---------------
#
# Half a dozen adapters deliberately emit a bare `YYYY-MM-DD` when the source
# publishes no clock — Ticketmaster's `timeTBA` tours, parkrun, BikeReg,
# RunSignup, Seattle Center's "All Day", every civic feed whose exact-midnight
# stamp is a date in a timestamp column. Their comments all say the same true
# thing: the row claims a DAY, not a minute.
#
# Nothing downstream honoured that. A bare date handed to a `timestamptz` column
# is read at the SERVER's clock, which is UTC, and `_compute_end` pinned the
# other end at a naive `T23:59:59` that landed the same way. So the day the
# adapter meant arrived in the browser shifted by the venue's offset, and every
# all-day event in the Pacific rendered as
#
#     Today, 5:00 PM  →  Tomorrow, 4:59 PM
#
# — a nineteen-hour window on the wrong two days, and hours nobody published.
# East of Greenwich it fails the other way (02:00 → 01:59 the day after). It is
# the same class of mistake `_to_utc_if_naive` already fixes for TIMED rows;
# date-only was simply the branch that returned early.
#
# The day the source names is the day where the EVENT is, so the bracket comes
# from the event's own coordinates. Both edges are converted, because a day is
# 23 or 25 hours long twice a year and only the tz database knows which.
def _day_bounds(day: str, lat, lon) -> tuple[str, str]:
    """The two UTC instants that bracket ONE LOCAL DAY at these coordinates."""
    tz = _tz_for(lat, lon) or timezone.utc
    midnight = datetime.fromisoformat(day).replace(tzinfo=tz)
    end = (midnight + timedelta(days=1)) - timedelta(seconds=1)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return (midnight.astimezone(timezone.utc).strftime(fmt),
            end.astimezone(timezone.utc).strftime(fmt))


def _anchor_all_day(starts_at, end_src, lat, lon):
    """(starts_at, ends_at) with any date-only edge widened to the local day it
    names. A timed row passes through untouched, and so does a row we cannot
    place — coordinates are required for every event this sync writes, but a
    missing one must degrade to the old behaviour rather than raise."""
    try:
        if end_src and len(str(end_src).strip()) == 10:            # multi-day all-day
            end_src = _day_bounds(str(end_src).strip(), lat, lon)[1]
        if starts_at and len(str(starts_at).strip()) == 10:
            lo, hi = _day_bounds(str(starts_at).strip(), lat, lon)
            starts_at, end_src = lo, (end_src or hi)
    except (TypeError, ValueError):
        pass
    return starts_at, end_src


# ---- MIDNIGHT WITH NO END IS A DATE IN A TIMESTAMP COLUMN -------------------
#
# A source that never set a time still has to put something in a datetime
# field, and what it puts is 00:00. Read as a clock, that is an event that
# starts at midnight and - once _compute_end adds a category's two or three
# hours - is over before breakfast: Cornish's A New Brain (curtain 2pm and 8pm)
# reached a phone in Seattle as "12:00 AM -> 3:00 AM" and had left the map
# eleven hours before its matinee.
#
# Measured 2026-11-21 over 17,513 upcoming rows in 26 metros (/api/near, 14
# days): 44 start at exactly local midnight, and 36 of those end exactly a
# category default (2 or 3 h) later, which is a row with no end of its own.
# None of the 36 reads as a midnight event: a food drive, a museum's day
# ticket, a synagogue's Hebrew calendar dates (00:00 -> 00:00), a college
# football game with no kickoff yet, a street-medic clinic; discoverslu,
# Ticketmaster and Tribe among the adapters. The other 8 have a real end (a
# club night until 5:00, a four-day congress) and are left exactly as they
# are, which is what the end test is for.
#
# So: a start at exactly 00:00:00 where the EVENT is, with no real end, names
# the day and no hour, and _anchor_all_day brackets it. A real midnight event
# with no published end becomes "all day" on its own date, which is vague and
# true; the placeholder read as a clock is precise and false. Standing rows
# carry opening hours and furniture is not an occasion, so neither is touched.
# Adapters that know a source's own no-time flag should still say so
# themselves (mapsee_ingest_slu: `dont_display_time`); this is the net.
def _midnight_names_a_day(rec: Dict[str, Any], starts_at, end_src, lat, lon):
    """(starts_at, end_src), with a start at exactly local midnight and no real
    end collapsed to the bare YYYY-MM-DD it names. Everything else, and every
    row whose zone cannot be found, passes through untouched."""
    if not starts_at or rec.get("recurring_days") or rec.get("pin_only"):
        return starts_at, end_src
    s = str(starts_at).strip()
    if len(s) <= 10 or _real_end(s, end_src):
        return starts_at, end_src
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return starts_at, end_src
    # Every zone's offset is a whole quarter hour, so an odd minute is refused
    # before the timezone lookup; the lookup itself is cached per point (_tz_at).
    if dt.tzinfo is None or dt.second or dt.microsecond or dt.minute % 15:
        return starts_at, end_src
    tz = _tz_for(lat, lon)
    if tz is None:
        return starts_at, end_src
    local = dt.astimezone(tz)
    if local.hour or local.minute:
        return starts_at, end_src
    return local.date().isoformat(), None


def _row_window(rec: Dict[str, Any], lat, lon):
    """(starts_at, end_src) as to_row writes them. ONE RULE, TWO READERS:
    time_changed compares a stored row with exactly this, or every row a rule
    here moves reads as a new time on every daily --only-new run."""
    # Normalize naive local times (e.g. NPS "2026-07-20T10:00:00") to real UTC via
    # the event's coordinates, so no source is stored offset by its UTC offset.
    starts_at = _to_utc_if_naive(rec.get("start_utc") or rec.get("start_local"), lat, lon)
    end_src = _to_utc_if_naive(rec.get("end_utc") or rec.get("end_local"), lat, lon)
    starts_at, end_src = _midnight_names_a_day(rec, starts_at, end_src, lat, lon)
    # A bare date means "all day HERE", not "midnight in London" — see _day_bounds.
    return _anchor_all_day(starts_at, end_src, lat, lon)


# Typical event length by category (hours) — used to synthesize an end time when
# the source doesn't provide one, so every event gets a sensible ends_at instead
# of the app falling back to a flat +6h.
_DURATION_H = {
    "music": 3.0, "party": 4.0, "sports": 3.0, "arts": 3.0, "food": 3.0,
    "community": 2.0, "market": 5.0, "outdoors": 3.0, "learning": 2.0,
    "kids": 2.0, "volunteer": 3.0, "running": 3.0, "other": 3.0,
}


def _real_end(starts_at: Optional[str], end: Optional[str]) -> Optional[str]:
    """The source's end, or None when it is no end at all.

    AN END AT OR BEFORE THE START IS NO END. Measured 2026-10-23 over 5,880
    live rows in 12 metros: 30 ended at the minute they started (Seattle 17:
    Town Hall 10, the City Council's calendar 7; Berlin 10), so they left the
    map as they began, and 3 berlin.de rows on the DST day ended at 00:00Z
    before a 15:30-19:45Z start, gone 15.5-19.75 h early. Only when both stamps
    carry a zone; a naive or unparseable pair is passed through as before.

    ONE RULE, TWO READERS: _compute_end writes a default end in its place, and
    time_changed must then not compare it, or every such row reads as a new
    time on every daily --only-new run once the refresh has stored the default."""
    if not end:
        return None
    try:
        st = datetime.fromisoformat(str(starts_at).strip().replace("Z", "+00:00"))
        en = datetime.fromisoformat(str(end).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return end
    if st.tzinfo is not None and en.tzinfo is not None and en <= st:
        return None
    return end


def _compute_end(starts_at: Optional[str], real_end: Optional[str], category: str) -> Optional[str]:
    """The event's end time: the source's REAL end when we have one, otherwise
    start + a category-typical duration (an educated guess). Robust to date-only
    and non-ISO times, which fall back to an all-day (end-of-day) end. An end
    at or before the start is no end (_real_end)."""
    real_end = _real_end(starts_at, real_end)
    if real_end:
        return real_end
    if not starts_at:
        return None
    s = str(starts_at).strip()
    if len(s) == 10:                                   # date-only -> all-day
        return s + "T23:59:59"
    try:
        dtv = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return (s[:10] + "T23:59:59") if len(s) >= 10 else None   # unparseable time -> all-day
    end = dtv + timedelta(hours=_DURATION_H.get(category, 3.0))
    if s.endswith("Z"):
        return end.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return end.isoformat()


# ---- A STAMP POSTGRES WILL REFUSE COSTS ITS WHOLE BATCH ----------------------
#
# One row whose starts_at or ends_at timestamptz cannot read fails the 50-row
# INSERT it rides in, and upsert() then re-sends all 50 one by one to find it:
# 51 statements and 49 one-row transactions to skip one row. (Nothing is written
# and rolled back first: PostgREST's json_populate_recordset is materialized
# before the INSERT, so the 400 comes while parsing. PG 16, 2026-10-27: no BEFORE
# INSERT trigger fired, n_tup_ins 0.) The cached logs 10-19..10-26 hold 54 such
# rows, all in the daily feeds sync and all from JSON-LD calendars printing
# their own template's garbage:
# 33 "2026-10-6T23-23-50-00"-shaped clocks (Swedish and Dutch churches,
# Villeurbanne's conseils de quartier), 15 "2026-12-06T00+01:00" (an hour and
# no minutes, Zurich stages), two "2026-23-10 21:00", two "29-10-2026T23:59:59",
# one "2026-12-12T15:0017:00:00" and one "2026-12-31T1600:00".
#
# PYTHON IS NOT THE ORACLE. datetime.fromisoformat accepts "2026-10-27T10" and
# "…T00+01:00", which Postgres refuses, and refuses "2026-9-30T13:00:00",
# "…T24:00:00" and "…T10:00 PM", which Postgres accepts: dropping on its word
# would lose real events. So this names only shapes Postgres refuses whatever
# the digits are, and anything else goes to the database as before. Measured on
# PG 16 (DateStyle ISO, MDY, as Supabase) over 263,520 stamps (200,008 built
# around these rules, the rest plausible ones and every stamp-shaped literal in
# this repo), 62,359 of them accepted: no accepted stamp is named, and 52 of the
# 54 logged rows are (the DD-MM-YYYY pair is refused only because DateStyle
# reads it MDY; upsert() drops it on the database's own word, in 2 statements).
# A single-digit offset ("+1:00") is NOT one of them: Postgres reads it.
# fixtures/pg_timestamptz.json keeps 700 of those verdicts for the test.
_PG_YMD_RX = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})(?=$|[Tt\s])")
_PG_BARE_HOUR_RX = re.compile(r"[Tt]\d{1,2}(?![\d:])")          # "T00+01:00", "T23-23-50-00"
_PG_HOUR_RX = re.compile(r"[Tt](\d+):\d+(?::\d|(?![\d.:]))")    # "T1600:00", never "T25:0024.1" (mm:ss.f)
_PG_FOUR_FIELDS_RX = re.compile(r"[Tt]\d+:\d+:\d+:\d")           # "T15:0017:00:00"


def pg_refused_stamp(value: Any) -> Optional[str]:
    """Why Postgres will refuse this starts_at/ends_at, or None when it may not.

    None is the safe answer: the database decides, at today's cost. A name is
    given only for a numeric YYYY-M-D stamp that is off the calendar, or whose
    clock after 'T' is a bare hour, an hour past 24, or four fields."""
    if not isinstance(value, str):
        return None
    m = _PG_YMD_RX.match(value)
    if not m:
        return None
    y, mo, d = (int(g) for g in m.groups())
    if y < 1:
        return None
    if not 1 <= mo <= 12 or not 1 <= d <= calendar.monthrange(y, mo)[1]:
        return "no such date"
    if _PG_BARE_HOUR_RX.match(value, m.end()):
        return "an hour with no minutes"
    h = _PG_HOUR_RX.match(value, m.end())
    if h and int(h.group(1)) > 24:
        return "an hour past 24"
    if _PG_FOUR_FIELDS_RX.match(value, m.end()):
        return "four clock fields"
    return None


@functools.lru_cache(maxsize=1)
def _curated_posters() -> Dict[str, str]:
    # Key on the import identity so every source for the same row keeps the
    # selected edition's artwork, including when a later feed omits its image.
    with open(os.path.join(os.path.dirname(__file__), "curated_posters.json"), encoding="utf-8") as posters:
        return json.load(posters)


def to_row(rec: Dict[str, Any], host_id: str) -> Dict[str, Any]:
    """Map one normalized event -> a public.events row for PostgREST upsert."""
    if "agenda" in rec and rec.get("agenda") is not None:
        rec = dict(rec)
        rec["agenda"] = normalize_agenda(rec["agenda"], rec.get("agenda_tz"),
                                          rec.get("start_utc"), rec.get("end_utc"),
                                          rec.get("start_local"), rec.get("end_local"))
    # Pin color by provenance, so imported listings read differently on the
    # map: TEAL = city open data, VIOLET = big-venue feeds (Ticketmaster).
    # Community-created events keep the app default blue (#2563eb).
    _src = (rec.get("source")
            or ((rec.get("sources") or [{}])[0].get("source")) or "")
    # A city's own recreation timetable is city data too: Toronto's open data,
    # Helsinki/Espoo Linked Events and the PerfectMind booking widgets a city
    # links from its own website (community-centre drop-ins, 2026-10-03).
    color = "#0891b2" if str(_src).startswith(("opendata:", "ics:", "program:") + CIVIC_TIMETABLE_SOURCES) else "#7c3aed"
    category_key, extra_categories = derive_categories(rec)
    # Volunteering is first-class: ROSE pins across every source, so "ways to
    # help nearby" reads as its own layer on the map (not generic civic teal).
    if category_key == "volunteer":
        color = "#e11d48"
    parts = [_cap_prose(_clean_text(rec["description"]))] if rec.get("description") else []
    address = _street_address(rec)
    if address:
        parts.append("📍 " + address)               # human-readable address (map routes to exact coords)
    url = primary_url(rec)
    if url:  # give attendees (and the venue) a click-through; supports promotion
        parts.append(f"Tickets / info: {url}")
    # 🔎 More on this show — the venue's OWN page usually carries detail the
    # ticket aggregators miss (support acts, set times, age limits, parking).
    # Venue-fed / open-data events already point at the source's own page via
    # Tickets / info, so only the big-venue aggregators (Ticketmaster, SeatGeek)
    # get this web-search fallback.
    #
    # `osm-` IS NOT A SHOW. The three OpenStreetMap adapters import PLACES —
    # a takeaway, a charity shop, a drinking fountain — and none of them has
    # support acts or a set time. The line was reaching all of them because
    # this is a DENY-list while the sentence above describes an allow-list, so
    # every adapter added since inherited it by default. On a restaurant it was
    # merely odd; on a civic amenity it is load-bearing, because ../mapsee 0195
    # decides whether a pin opens by asking whether anything survives stripping
    # this row's boilerplate, and a Google search link is not a fact about a
    # drinking fountain. Found by generating the real stored description for a
    # bare fountain and reading it.
    #
    # NOR IS A LEISURE CENTRE'S TIMETABLE, AND NO STANDING ROW GETS ONE.
    # OpenActive is the CIVIC_TIMETABLE_SOURCES case exactly (a lane swim is not
    # a show) but is NOT added to that tuple, which would also turn its pins
    # teal and change its party gating: a full rewrite of ~78k rows for nothing.
    # And the search ends with the occurrence's DATE, so on a standing row it
    # changed every week the soonest occurrence rolled, which skip_cols cannot
    # see past: replaying Everyone Active's fold on a Wednesday and a Friday,
    # to_row differs in description alone and only on that date. OpenActive's
    # description blame was 8,928-13,603 rows a day (10-21..10-26), ~9.3k of it
    # this weekly roll (62.1k Everyone Active + 2.9k Places standing rows / 7).
    # Rows stored with the line are not rewritten just to lose it: see
    # _retired_lines.
    if (not str(_src).startswith(("opendata:", "venue:", "ics:", "program:", "osm-", "openactive:")
                                  + CIVIC_TIMETABLE_SOURCES)
            and not rec.get("recurring_days")):
        show = venue_show_search_url(rec)
        if show:
            parts.append(f"🔎 More on this show: {show}")
    # 🎵 Listen — let people hear the performer before a show. Exact links win
    # (Ticketmaster's attraction externalLinks, or a resolved Spotify artist page
    # from the enrichment pass); otherwise a search deep-link that opens the
    # artist in Spotify / YouTube Music. Only for music (or when a source already
    # handed us a music link), so non-music listings stay clean.
    if category_key == "music" or rec.get("spotify_url") or rec.get("youtube_url"):
        artist = _pick_artist(rec)
        sp = rec.get("spotify_url") or spotify_search_url(artist)
        yt = rec.get("youtube_url") or youtube_search_url(artist)
        bc = bandcamp_search_url(artist)   # search-only (no exact-page API); land on the band
        listen = [f"Spotify: {sp}" if sp else None, f"YouTube: {yt}" if yt else None,
                  f"Bandcamp: {bc}" if bc else None]
        listen = [x for x in listen if x]
        if listen:
            parts.append("🎵 Listen — " + "  ·  ".join(listen))
    # 📺 Watch — where the game is streamed. ONLY from a rule the league itself
    # makes true (broadcast_for): the data never says where a match is shown,
    # and a broadcaster guessed from a title is a link that lies. Written LAST,
    # so every tail cut that stops at the first marker (0227's regexp, the two
    # offer measurers, the app's peek blurb) already drops it along with the
    # rest; a listing with this line and no other marker would keep it in the
    # body those read, which no Ticketmaster row can be — they all carry
    # "Tickets / info:".
    # A free service wears "(free)" after its name - the one fact the app's
    # chip wants before the name - and the free ones come first.
    watch = broadcast_for(rec, category_key)
    if watch:
        parts.append("📺 Watch — " + "  ·  ".join(f"{name}{' (free)' if free else ''}: {url}" for name, url, free in watch))
    description = "\n\n".join(parts) or None
    # Volunteering is free community time — strip any ticket price the source
    # baked in (e.g. a Ticketmaster event promoted to the volunteer layer keeps
    # its "Approx. price: $39 · Rock" line). Drop the price + its " · " separator.
    if category_key == "volunteer" and description:
        description = re.sub(r"Approx\. price:\s*[^\n·]*(?:\s*·\s*)?", "", description)
        description = re.sub(r"\n{3,}", "\n\n", description).strip() or None
    lat, lon = rec.get("latitude"), rec.get("longitude")
    # Naive times zoned, a midnight placeholder read as its day, a bare day
    # bracketed where the event is — see _row_window.
    starts_at, end_src = _row_window(rec, lat, lon)
    row = {
        "title": _clean_text(rec.get("name")),
        "description": description,
        "lat": lat,
        "lon": lon,                                  # trigger fills events.location
        "place_name": _clean_text(rec.get("venue_name")),   # venue name -> map-pin label + "where"
        # The town this event is actually in. Every adapter already carries it —
        # _street_address() has been folding it into a 📍 line of PROSE since the
        # beginning, which meant the one machine-readable fact about an event's
        # location was only ever available as English text inside a paragraph.
        #
        # It exists as a column so the Worker can put a real PostalAddress in the
        # Event JSON-LD on /e/<id>. Search Console reports "Missing field address
        # (in location)" on those pages, and place_name cannot stand in: it is a
        # venue name far more often than a street ("THE CLOUD ONE LOUNGE"), so
        # using it would be a guess published as structured data.
        "locality": _clean_text(rec.get("city")),
        "region_name": _clean_text(rec.get("region")),      # state/province, when the source gives one
        "postal_code": clean_postal_code(_clean_text(rec.get("postal_code"))),
        "street_address": _clean_text(rec.get("address")),  # line 1 only; may be None
        "host_name": _clean_text(_host_name(rec)),   # actual promoter when available, else "mapsee.me"
        "starts_at": starts_at,
        "ends_at": _compute_end(starts_at, end_src, category_key),
        "created_by": host_id,                       # the aggregator's profiles.id
        "is_private": False,                         # public -> discoverable in events_near
        # NOTE: no "visibility" — that column was dropped in migration 0003; is_private is the flag now.
        "category": category_key,                    # PRIMARY key -> pin colour + emoji (site/js/app.js)
        "categories": extra_categories,              # up to 2 secondaries (migration 0108), or None
        "color_hex": color,                          # provenance pin color (see above)
        "poster_path": _curated_posters().get(rec["fingerprint"]) or rec.get("poster_image_url") or None,
        # The ADAPTER's glyph when it has one, else None and the app renders the
        # CATEGORY's emoji — which is what every adapter but the civic-amenity
        # one wants, since a music event should look like a music event. Only
        # set where the row's KIND is more specific than its category: three
        # OSM selectors live under `outdoors` and all three drew 🚰.
        # Bounded at 8 to match the client's own icon input (geIcon maxlength).
        "icon": (rec.get("icon") or "").strip()[:8] or None,
        "external_source": "mapsee",                 # provenance (migration 0039)
        "external_id": rec["fingerprint"],           # cross-source dedup key -> idempotent
        # A standing weekly arrangement rather than an occasion (migration 0156).
        # The TIMEZONE is resolved here and stored with the pattern, because this
        # is the only place that knows it: the adapter has coordinates, and
        # turning coordinates into an IANA zone is _tz_for's job. 0149's note
        # applies — longitude cannot know a DST rule, so the zone is stored, not
        # re-derived by whoever reads it later.
        "recurring_hours": _recurring_hours(rec, lat, lon),
        # NOT A LISTING (migration 0194). The map DRAWS these; the Nearby list
        # and the sitemaps skip them. It does NOT mean "nothing worth reading"
        # — that was the original reading and it filled the Nearby list with
        # playgrounds, 745 always-open rows in one Seattle box. The question is
        # whether the thing can be SHUT; what it CARRIES decides whether its pin
        # hovers and opens, which ../mapsee's amenityHasContent works out from
        # the description. See mapsee_ingest.NormalizedEvent.pin_only.
        # Written for every row so a re-sync can move one either way once a
        # mapper adds real opening hours: an upsert cannot delete, and a flag
        # only ever written when true could only ever be turned on.
        "pin_only": bool(rec.get("pin_only")),
    }
    # Keep the importer's original primary link even when catalog maintenance
    # changes the public ticket link or description. Omit unknown links so a
    # partial refresh does not erase the identity used by persistent exclusions.
    if isinstance(url, str) and len(url) <= 1000 and re.fullmatch(r"https?://[^\s]+", url, re.I):
        row["catalog_source_url"] = url
    # Optional agenda columns are presence-sensitive. Omitting them lets a
    # source that does not publish a programme preserve one already in DB;
    # [] is retained and intentionally clears it.
    if "agenda" in rec:
        # NULL is the database representation of an explicit empty refresh;
        # omitting the key means preserve the existing source-owned agenda.
        row["agenda"] = rec["agenda"] if rec["agenda"] else None
    if "agenda_tz" in rec:
        # A timezone supplied without an agenda is still source data and must
        # be written; an explicit empty agenda clears both columns.
        row["agenda_tz"] = None if ("agenda" in rec and not rec.get("agenda")) else rec["agenda_tz"]
    if isinstance(rec.get("source_details"), dict):
        # Presence-sensitive, like agendas: a thin source must not erase a
        # richer one. A successful page read may deliberately clear old facts.
        row["source_details"] = rec["source_details"] or None
    # Enrich the outgoing row during its normal sync. Putting static domains
    # into the store's time-sensitive admission data would force daily refreshes.
    if _src == "ticketmaster" and row["host_name"] in _TM_ORGANIZERS:
        details = dict(row.get("source_details") or {})
        details.setdefault("organizer", {"type": "Organization", "name": row["host_name"],
                                          "url": _TM_ORGANIZERS[row["host_name"]]})
        row["source_details"] = details
    return row


def needs_detail_sync(rec, state, moved=(), held=()):
    """A successful exact-detail read refreshes unclaimed rows, even only-new.

    Ticket availability is time-sensitive; waiting until Wednesday would show
    Saturday's sold-out class as available. Failed/thin reads preserve old data.
    """
    key = rec["fingerprint"]
    return key not in held and not state.get(key, False) and (
        key not in state or key in moved or isinstance(rec.get("source_details"), dict))


def rows_to_compare(rows, state):
    """The rows skip-unchanged may read back: those the import state says are
    STORED. A row absent from it is new and is written without asking.

    A NEW ROW HAS NOTHING TO COMPARE WITH, AND ASKING COST 16-35K ID LOOKUPS A
    WEEKDAY. unchanged_ids was handed every row that survived the filters, so an
    --only-new run that kept a few stored rows (a time change, an exact-detail
    refresh) looked up all of its new ones too. Measured over 187 calls in the
    cached logs 10-19..10-26: 1,698,315 ids asked, 1,439,587 of them stored;
    a weekday wasted 15,689-34,683 lookups (172-381 GETs of ~91 ids) and
    Sunday 10-25 112,410 (1,227 GETs). Ticketmaster asked 653 for 4 stored
    (10-26), ics 7,352 for 201 (10-25), civic 14,530 for 7,656 (10-25).

    Both reads ask the same thing (external_source=mapsee, external_id in …)
    and the state read FAILS CLOSED, so no row unchanged_ids could ever find is
    missing from `state` except one another job inserted between the two reads,
    which is then written, as every new row is: the cost of being wrong here is
    one UPDATE, never a skipped change. Under --only-new an ordinary batch has
    no stored row at all, and nothing is read; that is the old
    should_compare_unchanged, which this replaces, for both modes."""
    state = state or {}
    return [r for r in rows if r["external_id"] in state]


# A WEEK OF "ALWAYS", the window every furniture pin is written with. It must
# equal mapsee_ingest_osm_amenities.ALWAYS and mapsee_ingest_facility_hours.ALWAYS
# (test_ingest_osm_amenities.py asserts all three): defined here, not imported,
# so the sync loads no adapter.
_ALWAYS_DAYS = {str(d): [["00:00", "23:59"]] for d in range(7)}


def _always_week(days) -> bool:
    """True only for exactly seven 00:00-23:59 days; any other shape is False."""
    try:
        return {str(k): [list(p) for p in v] for k, v in days.items()} == _ALWAYS_DAYS
    except Exception:
        return False


def _recurring_hours(rec, lat, lon):
    """{"tz": …, "days": {"0": ["11:00","22:00"], …}}, {"tz": …} for a pin that
    is always open, or None.

    A PIN'S ALL-WEEK DAYS ARE 330 BYTES NOTHING READS, ON EVERY PIN. Every row
    osm_amenities marks pin_only carries ALWAYS by construction (`shuts = days
    != ALWAYS`, `pin_only = not (shuts or kind.always_list)`), and nothing reads
    a pin's days: ../mapsee 0239's roller skips `e.pin_only`, `amenities_near`
    returns no recurring_hours, and every other reader (0222, 0227-0229, 0233,
    0239's refresh_stats, mapsee_cleanup's delete guard, mapsee_dedupe_events'
    LIVE filter) tests only presence. Measured on PG16 over 100,000 rows:
    681.57 B/row of heap with the pattern, 351.27 with {"tz"} alone — 330 B a
    row, on the ~78-84k new pins a Sunday writes (osm-amenities, 10-18 and
    10-25). So a pin that is always open stores the zone alone.

    IT MUST STAY TRUTHY. skip_cols looks away from starts_at/ends_at only when
    BOTH sides carry recurring_hours; a pin is no longer rolled, so with {} or
    None here every visited pin's stale window would differ every week and be
    rewritten. A LISTING keeps its days whatever they are (an always-open food
    bank too): the roller reads them. Stored pins that still carry the days are
    not rewritten to compact them — unchanged_ids treats the two as equal (see
    _norm_rh) — so they compact the next time they are written for any reason."""
    days = rec.get("recurring_days")
    if not days:
        return None
    tz = _tz_for(lat, lon)
    zone = getattr(tz, "key", None) or "UTC"
    if rec.get("pin_only") is True and _always_week(days):
        return {"tz": zone}
    return {"tz": zone,
            "days": {str(k): list(v) for k, v in days.items()}}


def _addr_parts(rec: Dict[str, Any]):
    """(street, city, state) for the US Census batch geocoder, or None.
    Deliberately no ZIP — Ticketmaster's postal is sometimes wrong, and
    street+city+state geocodes reliably on its own."""
    line1 = (rec.get("address") or "").strip().rstrip(".")
    if not line1:
        return None                                   # no street -> would only hit a city centroid
    return (line1, (rec.get("city") or "").strip(), (rec.get("region") or "").strip())


# Census is TIGER: it answers a US address, and a foreign one only by landing
# on a US town of the same name. 2 of 218 London, Sydney and Dublin Meetup
# venues matched ('3 Mincing Lane, London' -> London KY, '2 Canter Way' ->
# London OH) and 8 of 483 of Ticketmaster's international ones (2026-10-23).
# Meetup writes 'gb'/'us' in lower case. Puerto Rico is sent as before.
CENSUS_COUNTRIES = frozenset({"", "us", "usa", "united states", "united states of america",
                              "pr", "puerto rico"})


def _census_parts(rec: Dict[str, Any]):
    """_addr_parts for a record in the US or naming no country; None for any
    other, which keeps the coordinates its source gave."""
    country = rec.get("country")
    if isinstance(country, dict):                     # a schema.org Country
        country = country.get("name")
    if str(country or "").replace(".", "").strip().lower() not in CENSUS_COUNTRIES:
        return None
    return _addr_parts(rec)


# A 9,000-ADDRESS REQUEST OUTLASTED THE 180 s READ TIMEOUT, AND A DIFFERENT
# 9,000 PINS FLIPPED EACH DAY. Meetup's US leg lost its first chunk every run
# 2026-10-21..23 (10-21: 0 matched in 180.3 s) while the 5,471-address second
# chunk took 76.1 s; civic's 2,073 ran at 22 ms an address. A set's order
# changes every run, so the rows in the dead chunk moved between Census's
# point and the source's: 9,424 (US leg) and 13,203 (final) Meetup rows
# differed on lat/lon on 10-23, and 28,926 extra_sources rows on 10-22, when
# its one 5,188-address chunk timed out. 2,500 is ~55 s at 22 ms an address.
CENSUS_URL = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"
CENSUS_CHUNK = 2500
CENSUS_MIN_CHUNK = 625                  # the smallest a slow Census makes a chunk
CENSUS_TIMEOUT = 180                    # a full chunk's; a retried half gets half of it
# WHAT A FAILING CENSUS MAY COST ONE CALL. Stopping only once a chunk AND both
# its halves failed let a Census that times out at 2,500 but answers one half
# of 1,250 cost 180 + 90 + 90 s a chunk and go on: 18 requests and ~1,780 s for
# Meetup's ~14,500 US addresses in a fake doing exactly that (2026-10-24), when
# the 9,000 chunks' worst was 2 x 180 s. Failed requests now spend at most
# this: a request is not sent when its timeout would take them past it, and
# nothing is sent after that one.
CENSUS_FAIL_BUDGET = 2 * CENSUS_TIMEOUT
# Every answer a sync run gets is kept (census_cache.json, carried by
# actions/cache), so an address is asked once, and one whose chunk fails keeps
# its LAST answer instead of taking the source's pin. A miss is asked again
# after 30 days, a match after a year; an entry not asked again for twice that
# is dropped. main() passes the path: a direct build_rows/batch_geocode call
# (a test's fake Census) reads and writes no file.
CENSUS_CACHE_PATH = os.environ.get("CENSUS_CACHE", "census_cache.json")
CENSUS_MISS_DAYS = 30
CENSUS_MATCH_DAYS = 365
CENSUS_MISS = "NO_MATCH"
# A STORED ROW AT AN ADDRESS CENSUS HAS NEVER ANSWERED WAITS, BUT NOT LONG. Its
# pin may be Census's from before the cache knew the address, so when the
# address's chunk fails, main() holds the row back instead of writing the
# source's pin (a NEW row has no pin to keep and is written on the source's).
# The hold is marked in the cache as [PENDING, its first failure] and lasts
# CENSUS_HOLD_HOURS, the syncs of one job and one day: a later sync on the
# same file holds it again, where it used to read "Census answered nothing
# this run" and write the source's pin (2026-10-24, two calls on one file),
# and after that the row takes the source's pin. Nothing is held when Census
# answered nothing and the cache knows nothing (an outage on a cold cache, a
# retired endpoint): that is the source's pin, as before.
CENSUS_PENDING = "PENDING"
CENSUS_HOLD_HOURS = 18


class CensusAnswers(dict):
    """{(street, city, state): (lat, lon)}. `held` holds the addresses whose
    chunk failed and that Census has never answered, within CENSUS_HOLD_HOURS
    of the first failure: main() holds their STORED rows back for that long
    rather than write the source's pin."""
    held: frozenset = frozenset()


def _census_key(addr) -> str:
    return "|".join(addr)


def _census_entry(entry):
    """(answer, ts) for a cache entry: the answer (lat, lon), CENSUS_MISS or
    CENSUS_PENDING (a hold's mark, not an answer); None for anything else."""
    try:
        if len(entry) == 2 and entry[0] in (CENSUS_MISS, CENSUS_PENDING):
            return entry[0], float(entry[1])
        if len(entry) == 3:
            lat, lon, ts = (float(v) for v in entry)
            return (lat, lon), ts
    except (TypeError, ValueError):
        pass
    return None


def _census_ttl(answer) -> float:
    return (CENSUS_MATCH_DAYS if isinstance(answer, tuple) else CENSUS_MISS_DAYS) * 86400


def _load_census_cache(path):
    try:
        with open(path, encoding="utf-8") as fh:
            cache = json.load(fh)
    except (OSError, ValueError):
        return {}
    return cache if isinstance(cache, dict) else {}


def _save_census_cache(path, cache, now) -> None:
    kept = {}
    for key, entry in cache.items():
        got = _census_entry(entry)
        if got and got[1] > now - 2 * _census_ttl(got[0]):
            kept[key] = entry
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(kept, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)                         # atomic: a killed run cannot corrupt it
    except OSError as error:
        print(f"::warning::Census answers not saved to {path} ({error}); "
              f"the next run asks again.", flush=True)


def _census_post(session, chunk, base, timeout):
    """One batch request: (answers, status, refused). `answers` is {address:
    (lat, lon) or CENSUS_MISS} for the addresses Census answered, or None when
    the request failed: an exception or timeout, a non-200, or a 200 that
    answered none of them. `refused` is True for a 4xx other than 408 and 429,
    which asking again would not change."""
    import io
    import csv
    buf = io.StringIO()
    writer = csv.writer(buf)
    idmap = {}
    for j, addr in enumerate(chunk):
        rid = str(base + j)
        idmap[rid] = addr
        # A BACKSLASH ENDING A FIELD ESCAPES THE COMMA AFTER IT, and Census
        # answers the whole request HTTP 400 "Malformed input file" ('400 Broad
        # St\' measured live 2026-10-24); one inside a field it drops ('400
        # Bro\ad St' matched 400 Broad St). So none is sent.
        writer.writerow([rid, *(str(f).replace("\\", "") for f in addr), ""])  # id, street, city, state, zip(blank)
    got = {}
    try:
        r = session.post(CENSUS_URL,
                         files={"addressFile": ("addrs.csv", buf.getvalue())},
                         data={"benchmark": "Public_AR_Current"},
                         timeout=timeout)
        if r.status_code != 200:
            refused = 400 <= r.status_code < 500 and r.status_code not in (408, 429)
            return None, f"HTTP {r.status_code}", refused
        for row in csv.reader(io.StringIO(r.text)):
            # id, input, Match/No_Match/Tie, type, matched_addr, "lon,lat", tiger, side
            addr = idmap.get(row[0]) if len(row) >= 3 else None
            if addr is None:
                continue
            if row[2] == "Match" and len(row) >= 6 and "," in row[5]:
                lon, lat = row[5].split(",")[:2]
                try:
                    got[addr] = (float(lat), float(lon))
                except ValueError:
                    continue                          # unanswered, not a miss
            elif row[2] in ("No_Match", "Tie"):
                got[addr] = CENSUS_MISS
    except Exception as error:                        # noqa: BLE001 - a timeout, a reset, a bad body
        return None, type(error).__name__, False
    return (got, "HTTP 200", False) if got else (None, "HTTP 200, no address answered", False)


def _matched(got) -> int:
    return sum(1 for answer in (got or {}).values() if answer != CENSUS_MISS)


def batch_geocode(session, addr_tuples, cache_path=None, now=None, clock=None):
    """Geocode many US addresses at once with the free, key-less US Census BATCH
    geocoder — Ticketmaster's own venue lat/long is often imprecise (it placed
    The Showbox ~0.5 mi off). Input: (street, city, state) tuples. Returns a
    CensusAnswers {(street, city, state): (lat, lon)} of confident matches,
    cached or fresh.

    With `cache_path`, an address answered within its TTL comes from that file
    and is not sent. The rest go in chunks of CENSUS_CHUNK. A chunk that fails
    is retried once as two halves; when both halves answer, the chunks after it
    go at the half size (not below CENSUS_MIN_CHUNK), and when neither does,
    nothing more is sent. Failed requests spend at most CENSUS_FAIL_BUDGET
    seconds (`clock`, time.monotonic by default). An unanswered address writes
    no answer and keeps its last one; one never answered is in `.held` (see
    CENSUS_HOLD_HOURS) or keeps its source pin."""
    keys = list(dict.fromkeys(addr_tuples))
    result = CensusAnswers()
    if not keys:
        return result
    now = time.time() if now is None else now
    clock = clock or time.monotonic
    cache = _load_census_cache(cache_path) if cache_path else {}
    warm = any(_census_entry(entry) for entry in cache.values())
    last, pending, send = {}, {}, []                  # last: every cached answer, fresh or stale
    for addr in keys:
        got = _census_entry(cache.get(_census_key(addr)))
        if got and got[0] == CENSUS_PENDING:
            pending[addr] = got[1]
            send.append(addr)
            continue
        if got:
            last[addr] = got[0]
        if got and got[1] > now - _census_ttl(got[0]):
            if got[0] != CENSUS_MISS:
                result[addr] = got[0]
        else:
            send.append(addr)
    print(f"Census: {len(keys)} US address(es); {len(keys) - len(send)} answered from "
          f"{cache_path or 'no cache'}, {len(send)} to send in chunk(s) of up to "
          f"{CENSUS_CHUNK}.", flush=True)

    spent = 0.0                                       # seconds the failed requests took

    def post(part, base, wait, label):
        nonlocal spent
        t0 = clock()
        got, status, refused = _census_post(session, part, base, wait)
        took = clock() - t0
        if got is None:
            spent += took
        print(f"{label}: {len(part)} addresses, {status}, {_matched(got)} matched in "
              f"{took:.1f}s.", flush=True)
        return got, refused

    answered, unanswered, refused, unsent = {}, [], [], []
    size, wait = CENSUS_CHUNK, CENSUS_TIMEOUT
    pos = n = failed_chunks = 0
    stop = False
    while pos < len(send):
        chunk = send[pos:pos + size]
        base, pos, n = pos, pos + len(chunk), n + 1
        if stop or spent + wait > CENSUS_FAIL_BUDGET:
            stop = True
            unsent.extend(chunk)
            continue
        got, no = post(chunk, base, wait, f"  Census chunk {n} ({pos} of {len(send)})")
        parts = [(chunk, got, no)]
        if got is None:
            mid = (len(chunk) + 1) // 2
            parts = []
            for h, half in enumerate((chunk[:mid], chunk[mid:])):
                if not half:
                    continue
                if stop or spent + wait / 2 > CENSUS_FAIL_BUDGET:
                    stop = True
                    unsent.extend(half)
                    continue
                got, no = post(half, base + h * mid, wait / 2, f"    retry, half {h + 1}")
                parts.append((half, got, no))
            if any(got is None for _, got, _ in parts) or stop:
                failed_chunks += 1
            if parts and all(got is not None for _, got, _ in parts) and not stop:
                # Census answers half a chunk in time but not a whole one: slow,
                # not down. The chunks after this one go at the half size.
                if size // 2 >= CENSUS_MIN_CHUNK:
                    size, wait = size // 2, wait / 2
                    print(f"  Census is slow, not down (a chunk failed, both its halves answered): "
                          f"chunks of {size} from here, {wait:.0f}s each.", flush=True)
            elif parts and all(got is None for _, got, _ in parts):
                stop = True                           # a chunk and its halves unanswered: down
        for part, got, no in parts:
            if got is None:
                (refused if no else unanswered).extend(part)
            else:
                answered.update(got)
                unanswered.extend(addr for addr in part if addr not in got)
    unanswered.extend(unsent)

    stamp = int(now)
    for addr, answer in answered.items():
        if answer == CENSUS_MISS:
            cache[_census_key(addr)] = [CENSUS_MISS, stamp]
        else:
            cache[_census_key(addr)] = [answer[0], answer[1], stamp]
            result[addr] = answer
    if send:
        print(f"Census: {_matched(answered)} of {len(send)} sent address(es) matched, "
              f"{len(answered) - _matched(answered)} answered no match.", flush=True)

    # A FAILED CHUNK WRITES NO ANSWER AND MOVES NO PIN: each of its addresses
    # keeps its last answer, cached match or cached miss.
    for addr in unanswered + refused:
        answer = last.get(addr)
        if answer not in (None, CENSUS_MISS):
            result[addr] = answer
    # One Census has never answered is held (CENSUS_HOLD_HOURS) when this run
    # or the cache shows Census answering this flow at all, and when asking
    # again could change the answer: a refusal could not.
    evidence = bool(answered) or warm
    held, lapsed, marked = set(), 0, 0
    never = [addr for addr in unanswered if addr not in last]
    for addr in never if evidence else ():
        since = pending.get(addr)
        if since is None:
            cache[_census_key(addr)] = [CENSUS_PENDING, stamp]
            marked += 1
            held.add(addr)
        elif now - since < CENSUS_HOLD_HOURS * 3600:
            held.add(addr)
        else:
            lapsed += 1
    result.held = frozenset(held)
    if cache_path and (answered or marked):
        _save_census_cache(cache_path, cache, now)

    if unanswered or refused:
        missing = unanswered + refused
        kept = sum(1 for addr in missing if last.get(addr) not in (None, CENSUS_MISS))
        missed = sum(1 for addr in missing if last.get(addr) == CENSUS_MISS)
        bare = len(missing) - kept - missed - len(held)
        why = []
        if lapsed:
            why.append(f"{lapsed} held for {CENSUS_HOLD_HOURS} h already")
        if refused:
            why.append(f"{sum(1 for a in refused if a not in last)} in a request Census refused")
        if never and not evidence:
            why.append(f"{len(never)} because Census answered nothing and the cache knows nothing")
        print(f"::warning::Census geocoder: {failed_chunks} chunk(s) failed after a retry as two "
              f"halves" + (f", {len(unsent)} address(es) not sent (failed requests took "
                           f"{spent:.0f}s of {CENSUS_FAIL_BUDGET}s, or Census was down)"
                           if unsent else "")
              + f"; of {len(missing)} unanswered address(es), {kept} keep their cached match, "
              f"{missed} their cached miss, {len(held)} never answered are held (stored rows "
              f"wait, at most {CENSUS_HOLD_HOURS} h), and {bare} take their source pin"
              + (f" ({'; '.join(why)})" if why else "") + ".", flush=True)
    return result


def _enrich_music_links(recs: List[Dict[str, Any]], session, cache_path: Optional[str] = None) -> None:
    """Upgrade music events to EXACT Spotify artist pages when a Spotify app
    credential is set (SPOTIFY_CLIENT_ID / SPOTIFY_CLIENT_SECRET). No-op without
    creds — to_row still emits Spotify/YouTube search deep-links. Resolutions are
    cached by artist name (spotify_cache.json); see SpotifyResolver for what is
    kept and for how long.

    Only for a record whose source NAMED a performer (lineup[0]). A title is not
    an artist: Meetup records carry no lineup, so every one of the ~5,700 names
    its job asked on 2026-10-23 was an event title, and a working fuzzy
    type=artist search would pin some stranger's page to it as "exact". The
    search deep-links in to_row are unchanged."""
    cid = os.environ.get("SPOTIFY_CLIENT_ID", "").strip()
    secret = os.environ.get("SPOTIFY_CLIENT_SECRET", "").strip()
    if not (cid and secret):
        return
    cache_path = cache_path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "spotify_cache.json")
    try:
        cache = json.loads(open(cache_path, encoding="utf-8").read()) if os.path.exists(cache_path) else {}
    except Exception:
        cache = {}
    if not isinstance(cache, dict):
        cache = {}
    resolver = SpotifyResolver(cid, secret, session, cache)
    resolved = no_lineup = 0
    for rec in recs:
        if map_category(rec) != "music" or rec.get("spotify_url"):
            continue                                   # non-music, or TM already gave an exact link
        artist = _headliner(rec)
        if not artist:
            no_lineup += 1
            continue
        u = resolver.artist_url(artist)
        if u:
            rec["spotify_url"] = u
            resolved += 1
    resolver.prune()
    try:
        with open(cache_path, "w", encoding="utf-8") as fh:
            json.dump(cache, fh, ensure_ascii=False)
    except Exception:
        pass
    print(f"Spotify: resolved {resolved} exact artist pages from {resolver.lookups} lookups "
          f"(statuses {dict(resolver.statuses)}; {no_lineup} music rows without a lineup "
          f"not asked; {len(cache)} names cached).")


def build_rows(store_path: str, host_id: str, geo_session=None, keep=None,
               store_data=None, census_cache=None, census_held=None) -> List[Dict[str, Any]]:
    """Store -> event rows. `keep`, when given, filters the placeable records
    BEFORE the Spotify lookups, the Census batch and to_row, which is where
    --only-new's existence check belongs: see main(). `store_data` is an
    optional parsed snapshot shared by main(); standalone callers still read
    and parse `store_path` here. `census_cache` is the Census answers file
    (main() passes CENSUS_CACHE_PATH; see batch_geocode). `census_held`, a set,
    receives the fingerprints of the rows at an address batch_geocode holds;
    they are built on the source's pin, and main() drops the stored ones."""
    import time
    data = store_data if store_data is not None else json.loads(open(store_path, encoding="utf-8").read())
    recs = []
    virtual = 0
    for rec in data.get("events", []):
        if excluded_record(rec):
            continue  # also protect against stale cached import snapshots
        if not rec.get("fingerprint") or not (rec.get("start_utc") or rec.get("start_local")):
            continue
        # Before the coordinate check below, and before any geocoding: an online
        # event has no place to be, and asking the geocoder for one invents a
        # location. See is_virtual().
        if is_virtual(rec):
            virtual += 1
            continue
        has_coords = rec.get("latitude") is not None and rec.get("longitude") is not None
        if not has_coords:
            # No SOURCE coordinates. Some adapters (the JSON-LD venue crawler for
            # Sea Monster / Ticket Tomato, …) deliberately arrive coordless and
            # defer geocoding to here. Keep the event only if we can place it: a
            # street address to geocode below AND a network session to do it.
            # Coordless AND address-less is unplaceable — drop it.
            if geo_session is None or _addr_parts(rec) is None:
                continue
        recs.append(rec)

    if virtual:
        print(f"Skipped {virtual} online/virtual events (no physical venue - see is_virtual).")

    # DROP WHAT WILL NOT BE WRITTEN BEFORE PAYING TO PREPARE IT. --only-new used
    # to filter in main(), after this function had resolved Spotify pages,
    # batch-geocoded and built a row for every record in the store: on
    # 2026-09-12 Meetup's final sync geocoded 22,276 of 53,871 rows (12,832
    # unique addresses matched) to write 2,480, and that day's 13 syncs checked
    # 280,223 ids to upsert 15,549 rows.
    if keep is not None:
        recs = keep(recs)

    if geo_session is not None:                       # production run (has network)
        _enrich_music_links(recs, geo_session)        # exact Spotify pages when a key is set
        # Batch-geocode the unique venue addresses ONCE and write the result back
        # into the rec BEFORE to_row. This both (a) supplies coordinates for events
        # that arrived without any (deferred-geocode adapters) and (b) overrides
        # imprecise source coords (Ticketmaster is often ~0.5mi off). Doing it
        # pre-to_row means the map pin AND the naive-local-time→UTC conversion
        # (which needs coords to know the timezone) both use the best coordinates.
        # …EXCEPT where the source's coordinates ARE the fact. OpenStreetMap
        # hands over a surveyed point and derives its address text from it;
        # re-geocoding that text throws away the better number for a worse one.
        # Measured live: a Renton restaurant labelled with its hub's city
        # geocoded "Rainier Avenue South, Seattle" onto SEATTLE's street of the
        # same name, eleven miles off, and a Sequim diner landed sixty miles from
        # itself. coords_exact opts an adapter out; everything else is unchanged.
        # `ex` is carried through the generator rather than read from `r` in the
        # condition: a generator expression's loop variable does NOT leak into
        # the enclosing comprehension, so `not r.get(...)` there is a NameError.
        # It cost a whole area's pull — Portland fetched every candidate, then
        # died at the sync. A non-US address is not sent either (_census_parts).
        parts_of = {i: p for i, p, ex in
                    ((i, _census_parts(r), bool(r.get("coords_exact")))
                     for i, r in enumerate(recs))
                    if p and not ex}
        exact = sum(1 for r in recs if r.get("coords_exact"))
        if exact:
            print(f"Kept {exact} source-exact coordinates (not geocoded).")
        abroad = sum(1 for r in recs if not r.get("coords_exact")
                     and _addr_parts(r) and _census_parts(r) is None)
        if abroad:
            print(f"Kept {abroad} non-US rows off the Census batch (it answers US addresses only).")
        unique = list({p for p in parts_of.values()})
        t0 = time.monotonic()
        coords = (batch_geocode(geo_session, unique, cache_path=census_cache) if census_cache
                  else batch_geocode(geo_session, unique))
        waiting = getattr(coords, "held", frozenset())
        applied, at_held = 0, set()
        for i, p in parts_of.items():
            c = coords.get(p)
            if c:
                recs[i]["latitude"], recs[i]["longitude"] = c[0], c[1]
                applied += 1
            elif p in waiting:
                at_held.add(recs[i]["fingerprint"])
        print(f"Geocoded {applied}/{len(recs)} rows ({len(coords)} unique addresses matched "
              f"of {len(unique)}, cached or sent) in {time.monotonic() - t0:.1f}s.", flush=True)
        # Built on the source's pin. A STORED one may hold Census's, so main()
        # does not write it this run; a new one has no pin to keep.
        if at_held:
            if census_held is not None:
                census_held.update(at_held)
            print(f"{len(at_held)} row(s) at an address whose Census chunk failed and that it has "
                  f"never answered: " + ("main() holds back the stored ones." if census_held is not None
                                         else "written on the source's pin."), flush=True)

    rows, dropped, unreadable = [], 0, []
    for rec in recs:
        if rec.get("latitude") is None or rec.get("longitude") is None:
            dropped += 1                              # coordless AND the geocoder couldn't place it
            continue
        row = to_row(rec, host_id)
        # A stamp Postgres refuses would fail its 50-row batch and send all 50
        # one by one (pg_refused_stamp). Dropped here instead, which is what the
        # 400 did to it anyway, before a refresh day's state read, the read-back
        # and the un-cancel see it: a cancelled row is never lifted for a listing
        # whose time cannot be written (the lift used to run after the 400).
        bad = [(c, row.get(c), why) for c in ("starts_at", "ends_at")
               for why in (pg_refused_stamp(row.get(c)),) if why]
        if bad:
            unreadable.append((row.get("title"), bad[0]))
            continue
        rows.append(row)
    if dropped:
        print(f"Dropped {dropped} coordless events the geocoder couldn't place (address missing/unmatched).")
    if unreadable:
        # One line a row, as the 400s printed them, so the publisher's garbage
        # stays readable in the log; bounded, as a broken template repeats.
        for title, (col, value, why) in unreadable[:20]:
            print(f"  unreadable [{col} {value!r}: {why}] {title!r}")
        more = f" ({len(unreadable) - 20} more not listed)" if len(unreadable) > 20 else ""
        print(f"Dropped {len(unreadable)} row(s) whose start or end Postgres cannot read as a time"
              f"{more}: each would have failed its 50-row batch and sent the batch row by row.",
              flush=True)
    return rows


# PostgREST's answer when a row names a column the schema cache has never heard
# of: {"code":"PGRST204","message":"Could not find the 'x' column of 'events' …"}
_PGRST_UNKNOWN_COLUMN = re.compile(
    r"Could not find the '([A-Za-z_][A-Za-z0-9_]*)' column", re.I)


def _unknown_column(resp) -> Optional[str]:
    """The column name PostgREST says does not exist, or None."""
    try:
        message = str((resp.json() or {}).get("message") or "")
    except Exception:                                       # noqa: BLE001
        message = ""
    found = _PGRST_UNKNOWN_COLUMN.search(message)
    return found.group(1) if found else None


# Postgres's three refusals of a timestamptz INPUT, each quoting the input as it
# was sent (22007, 22008, 22009): every one of the 54 logged 10-19..10-26 is one
# of these, e.g. 'date/time field value out of range: "29-10-2026T23:59:59"'.
_REFUSED_STAMP = re.compile(
    r'(?:invalid input syntax for type timestamp(?: with time zone)?'
    r'|date/time field value out of range|time zone displacement out of range): "(.*)"$', re.S)


def _refused_stamp(resp) -> Optional[Tuple[str, str]]:
    """(message, the literal it quotes) when a 400 refused a timestamp, else None."""
    try:
        message = str((resp.json() or {}).get("message") or "")
    except Exception:                                       # noqa: BLE001
        return None
    found = _REFUSED_STAMP.search(message)
    return (message, found.group(1)) if found else None


def upsert(rows: List[Dict[str, Any]], url: str, key: str) -> Tuple[int, int, int]:
    """Write rows, and SURVIVE A COLUMN THE DATABASE HAS NOT GOT YET.

    THE BLAST RADIUS IS WHY THIS EXISTS. to_row writes every column for every
    adapter, so a repo that has merged a migration's CODE before the migration
    itself has run against Supabase does not lose one feature — it loses the
    whole night. A 400 is not retryable, so each batch of 50 falls straight
    through to the row-by-row isolation below, every one of those rows fails the
    same way, and all thirty-seven adapters write ZERO rows having made fifty
    times the requests to do it. That is a deploy-ordering mistake with a
    catastrophic, silent-looking failure, and the ordering is between two
    different systems (a git merge and a hand-run `supabase db push`) that
    nothing coordinates.

    So an unknown column is dropped ONCE, loudly, and the run continues without
    it. The feature that needed it is simply absent until the migration lands,
    which is what "not deployed yet" ought to look like. Same discipline as
    _explain(): read what the server actually said instead of treating every
    4xx as one thing.
    """
    import requests, time
    endpoint = url.rstrip("/") + "/rest/v1/events?on_conflict=external_source,external_id"
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    absent: set = set()          # columns this database has not got yet

    def _strip(batch):
        return ([{k: v for k, v in row.items() if k not in absent} for row in batch]
                if absent else batch)

    def _post(batch):
        # Send compact JSON as bytes so Content-Length counts UTF-8 bytes.
        # Preserve JSON escapes for stray unpaired surrogates from old feeds.
        body = json.dumps(_strip(batch), ensure_ascii=False, separators=(",", ":"))
        return requests.post(endpoint, headers=headers,
                             data=body.encode("utf-8", "backslashreplace"), timeout=30)

    def _drop_unknown(resp) -> bool:
        """True when a column was newly dropped and the caller should retry."""
        column = _unknown_column(resp)
        if not column or column in absent:
            return False
        absent.add(column)
        print(f"::warning::events.{column} does not exist in this database — "
              f"writing rows WITHOUT it for the rest of this run. The migration "
              f"that adds it has not been applied yet; apply it and re-run to "
              f"populate the column.", flush=True)
        return True

    import random
    from collections import deque
    TRIES = 3                        # named, so the log cannot drift from the loop
    RETRYABLE = {408, 429, 500, 502, 503, 504}   # 57014 surfaces as HTTP 500
    # Once the retries are spent, a final answer in here means the request never
    # happened — the database or its edge did not take it — so nothing about the
    # ROWS is learned and sending them one by one only multiplies the load.
    OUTAGE = {408, 429, 502, 503, 504}
    HALVE_FLOOR = 12                 # a 500 retries 50 -> 25 -> 12, then row by row

    def _backoff(n):
        """2s, 4s, 8s for n = 0, 1, 2, plus up to a quarter again of jitter, so
        the parallel sync jobs of one run do not all come back on the same beat."""
        base = 2.0 ** (n + 1)
        return base + random.uniform(0, base / 4)

    def _answer(resp):
        """'HTTP 503 PGRST002 (Could not query ...)': the server's own words."""
        try:
            body = resp.json()
        except Exception:                                   # noqa: BLE001
            body = None
        body = body if isinstance(body, dict) else {}
        code, message = body.get("code"), body.get("message")
        return (f"HTTP {resp.status_code}" + (f" {code}" if code else "")
                + (f" ({str(message)[:80]})" if message else ""))

    class _Unanswered(Exception):
        """A final 502/503/504/408/429: counted like a transport loss."""

    def _post_retry(batch, tries=TRIES):
        # A batch can fail transiently on a statement timeout (57014) or lock wait,
        # esp. if a moderation trigger is slow. Back off and retry the whole batch;
        # what the FINAL answer means is decided in the loop below.
        #
        # A TIMEOUT IS NOT A STATUS CODE, AND THAT IS THE WHOLE BUG. This loop
        # only ever looked at resp.status_code, so it retried the case where the
        # server said "503" and let the case where the server said NOTHING blow
        # straight out of upsert() and kill the process. They are the same
        # transient condition — Postgres busy — differing only in whether the
        # answer arrived inside our 30s read timeout. On 2026-08-29 that cost a
        # 4h50m Meetup sweep its entire international leg and took the OSM
        # second-hand run with it, both on `ReadTimeout ... (read timeout=30)`
        # raised from this very line.
        #
        # Re-POSTing is safe: the endpoint carries
        # on_conflict=external_source,external_id with merge-duplicates, so a
        # batch that DID land before we gave up reading merges onto itself
        # rather than duplicating.
        resp = None
        for n in range(tries):
            try:
                resp = _post(batch)
            except _TransportError:
                if n == tries - 1:
                    raise                            # caller decides; see below
                time.sleep(_backoff(n))
                continue
            if resp.status_code < 300 or resp.status_code not in RETRYABLE:
                return resp
            if n < tries - 1:
                time.sleep(_backoff(n))
        return resp

    # ONE UNREACHABLE BATCH MUST NOT DISCARD THE OTHER NINE HUNDRED. The batches
    # are independent writes, so a batch the transport could not deliver is a
    # hole, not a reason to throw away the batches that would have landed after
    # it. aggregate-events.yml already had to learn this the expensive way — the
    # Meetup job syncs its US leg before sweeping internationally precisely so
    # "a later timeout must not discard it" — but the protection stopped at the
    # job boundary and left every batch inside one sync sharing a single fate.
    #
    # `lost` is counted apart from `skipped` because they mean opposite things:
    # skipped is Postgres refusing a row (a data problem, the row is the
    # suspect), lost is never having got an answer (an infrastructure problem,
    # the row is fine and should be retried next run). Reporting both as
    # "skipped" would send someone reading per-row reasons that do not exist.
    sent = skipped = lost = 0
    misses = 0                       # CONSECUTIVE batches the transport ate
    GIVE_UP_AFTER = 5                # ...before we call it an outage, not a blip
    # PostgREST's bulk merge treats omitted keys inconsistently when objects in
    # one JSON array have different shapes. Partition first so an agenda-less
    # adapter row can never turn into an explicit null during a mixed batch.
    groups = {}
    for row in rows:
        groups.setdefault(frozenset(row), []).append(row)
    chunks = [group[i:i + 50] for group in groups.values() for i in range(0, len(group), 50)]
    # WHAT THE FINAL ANSWER MEANS DECIDES WHAT HAPPENS NEXT, because two 5xx
    # want opposite things (docs/agents/sync-eventstore-and-paging.md). Every
    # failed batch used to go row by row: 3 tries on the batch, then 3 on each
    # of its 50 rows, 153 POSTs per batch against a database already failing
    # (2026-08-29 13:36:49, OpenActive: 503 "Could not query the database for
    # the schema cache").
    #   * a 4xx (not 408/429): the ROWS are the suspect, so isolate row by row;
    #   * a 500: a statement timeout (57014) wants a SMALLER bite, and a trigger
    #     raising anything but P0001 is also a 500 about the rows, so halve
    #     50 -> 25 -> 12 and isolate only what still fails at 12;
    #   * a 502/503/504 (PGRST002 is a 503), or a 408/429: the request never
    #     happened, so do NOT isolate. The batch is lost, it is a miss toward
    #     GIVE_UP_AFTER, and the next batch waits ~8s.
    queue = deque(chunks)
    while queue:
        chunk = queue.popleft()
        settled = 0                  # rows of THIS chunk already counted sent/skipped
        try:
            resp = _post_retry(chunk)
            # Before falling through to the expensive row-by-row isolation, ask
            # whether the whole batch failed for a reason that is true of EVERY row
            # and cheap to fix. A missing column is exactly that.
            if resp.status_code >= 300 and _drop_unknown(resp):
                resp = _post_retry(chunk)
            if resp.status_code < 300:
                sent += len(chunk)
                misses = 0
                continue
            if resp.status_code in OUTAGE:
                raise _Unanswered(_answer(resp))
            if resp.status_code >= 500 and len(chunk) >= 2 * HALVE_FLOOR:
                half = len(chunk) // 2
                queue.appendleft(chunk[half:])
                queue.appendleft(chunk[:half])
                print(f"  {_answer(resp)} on a {len(chunk)}-row batch: re-sending it "
                      f"as {half} + {len(chunk) - half}", flush=True)
                continue
            # A STAMP THE DATABASE NAMED IS A ROW THE DATABASE NAMED. build_rows
            # drops the shapes Postgres refuses whatever the digits; the rest (a
            # DD-MM-YYYY, which only DateStyle refuses) arrive here, quoted. Every
            # row carrying that literal in a timestamp column is refused the same
            # way, so those are skipped and the others go back as ONE batch: two
            # statements for one bad row instead of 51. A literal no row carries
            # (a trigger's own cast) isolates row by row, as before.
            refused = _refused_stamp(resp) if resp.status_code == 400 else None
            if refused:
                reason, literal = refused
                bad = [r for r in chunk if literal in (r.get("starts_at"), r.get("ends_at"))]
                if bad:
                    for row in bad:
                        skipped += 1
                        print(f"  skipped [{resp.status_code} {reason}] {row.get('title')!r}")
                    rest = [r for r in chunk if literal not in (r.get("starts_at"), r.get("ends_at"))]
                    if rest:
                        queue.appendleft(rest)
                    misses = 0
                    continue
            # A whole-batch rejection is usually one bad row (e.g. the moderation
            # trigger raising 'content_blocked'). Re-send the batch row-by-row so the
            # clean events still land and only the offending ones are skipped + logged.
            for row in chunk:
                r = _post_retry([row])
                if r.status_code >= 300 and _drop_unknown(r):
                    r = _post_retry([row])
                if r.status_code < 300:
                    sent += 1
                elif r.status_code in OUTAGE:
                    # The database stopped answering mid-isolation: that is not
                    # this row's fault, and the next 40 rows would say the same.
                    raise _Unanswered(_answer(r))
                else:
                    skipped += 1
                    try:
                        reason = r.json().get("message", "")
                    except Exception:
                        reason = r.text[:80]
                    print(f"  skipped [{r.status_code} {reason}] {row.get('title')!r}")
                settled += 1          # counted above; must not be counted again below
            misses = 0
        except (_TransportError, _Unanswered) as e:
            # Only the rows NOT already counted. The row-by-row pass can time out
            # halfway, and blaming the whole chunk would report more rows than the
            # chunk holds — sent + skipped + lost must equal len(rows).
            unwritten = len(chunk) - settled
            lost += unwritten
            misses += 1
            why = (f"Supabase answered {e}" if isinstance(e, _Unanswered)
                   else f"no answer from Supabase ({type(e).__name__})")
            # "The next run will re-send them" was only half true. A NEW row is
            # re-sent by the next run. An UPDATE lost on a refresh day is not:
            # every run in between is --only-new and skips ids already in the
            # table, so the stale row stays until the next refresh day.
            print(f"  ::warning::lost {unwritten} row(s): {why} after {TRIES} attempts. "
                  f"They are unwritten, not rejected: a NEW row is re-sent by the next "
                  f"run, but an UPDATE waits for the next refresh day, because the "
                  f"--only-new runs in between skip ids already in the table.", flush=True)
            # A blip costs one batch. An outage would otherwise cost 3 attempts
            # x 30s on every remaining batch — hours of a job that cannot write
            # a single row — so stop asking once it is clearly not a blip.
            if misses >= GIVE_UP_AFTER:
                remaining = sum(len(c) for c in queue)
                lost += remaining
                print(f"  ::error::giving up: {misses} consecutive batches went "
                      f"unanswered. Abandoning {remaining} further row(s) rather "
                      f"than spending the job's clock on a database that is not "
                      f"answering.", flush=True)
                break
            if queue:
                time.sleep(_backoff(2))      # ~8s before the next batch asks again
    return sent, skipped, lost


_LEET = str.maketrans("@0135$!7", "aoiessit")


class StateColumnMissing(RuntimeError):
    """The server refused a STATE_FIELDS column it has not got (yet)."""


def _lookup_chunks(ids, fixed_size):
    """At most 100 IDs and 6,000 URL bytes, preserving the caller's order.

    Count each escaped value once. Rebuilding the whole candidate URL twice
    per ID was quadratic inside every batch. The comma encodes as %2C and
    %20 is an upper bound for spaces even when urlencode emits '+'.
    """
    chunk, size = [], fixed_size
    for eid in ids:
        value = json.dumps(eid, ensure_ascii=False)
        cost = len(urllib.parse.quote(value, safe=""))
        if fixed_size + cost > 6000:
            raise RuntimeError("Import identity exceeds lookup URL budget; no events were written.")
        if chunk and (len(chunk) >= 100 or size + 3 + cost > 6000):
            yield chunk
            chunk, size = [], fixed_size
        size += cost + (3 if chunk else 0)
        chunk.append(eid)
    if chunk:
        yield chunk


def fetch_import_state(session, url: str, key: str, candidates, fields=(), detail=None):
    """Read existence AND ownership only for the imports this run may write.

    `fields` adds columns to the same bounded reads (STATE_FIELDS: the times and
    the hidden/cancelled stamps), and `detail` collects them per external_id.
    A column the server leaves out is simply absent from `detail`, which every
    caller reads as "unknown, do nothing".

    A small feed must not scan the global catalog. Each indexed IN query holds
    at most 100 IDs and 6 KB of URL. Paging is confined to that bounded set and
    follows returned rows, not an assumed server page size. Fail CLOSED: an
    unavailable ownership check must never become permission to overwrite.
    """
    candidates = list(candidates)
    if any(not isinstance(eid, str) or not eid for eid in candidates):
        raise RuntimeError("Invalid import identity; no events were written.")
    ids = sorted(set(candidates))
    base = url.rstrip("/") + "/rest/v1/events"
    headers = {"apikey": key, "Authorization": f"Bearer {key}", "Prefer": "count=exact"}

    def endpoint(chunk, offset=0):
        # JSON quoting also escapes quotes/backslashes in PostgREST IN values.
        values = ",".join(json.dumps(eid, ensure_ascii=False) for eid in chunk)
        params = {"external_source": "eq.mapsee", "select": ",".join(("external_id", "claimed_at") + tuple(fields)),
                  "external_id": f"in.({values})", "order": "external_id.asc",
                  "limit": str(len(chunk)), "offset": str(offset)}
        return base + "?" + urllib.parse.urlencode(params)

    # Reserve two more digits for limit=100 versus limit=0. Validate all
    # identities before the first ownership request, including the final ID.
    chunks = list(_lookup_chunks(ids, len(endpoint([], 99)) + 2))
    def read_chunk(chunk):
        """One bounded IN query, paged; its rows only once the whole chunk read."""
        got, got_detail = {}, {}
        wanted, seen, offset, expected_count = set(chunk), set(), 0, None
        while expected_count is None or offset < expected_count:
            response = session.get(endpoint(chunk, offset), headers=headers, timeout=30)
            if response.status_code == 400 and fields and _missing_column(response):
                raise StateColumnMissing("unknown state column")
            if response.status_code not in (200, 206):
                raise ValueError(f"HTTP {response.status_code}")
            rows = response.json()
            if not isinstance(rows, list):
                raise ValueError("invalid response")
            cr = getattr(response, "headers", {}).get("Content-Range", "")
            match = re.fullmatch(r"(\d+)-(\d+)/(\d+)", cr)
            empty_match = re.fullmatch(r"\*/(\d+)", cr)
            if empty_match:
                if rows:
                    raise ValueError("non-empty response has empty range")
                count = int(empty_match.group(1))
                if count > len(chunk) or offset != count:
                    raise ValueError("premature empty response")
            elif match:
                start, end, count = map(int, match.groups())
                if not rows or start != offset or end != start + len(rows) - 1:
                    raise ValueError("inconsistent response range")
                if len(rows) > len(chunk) or count > len(chunk) or not end < count:
                    raise ValueError("inconsistent response count")
            else:
                raise ValueError("missing or malformed response range")
            if expected_count is None:
                expected_count = count
            elif count != expected_count:
                raise ValueError("response count changed during lookup")
            if not rows:
                break
            for row in rows:
                if not isinstance(row, dict) or "claimed_at" not in row:
                    raise ValueError("ownership field missing")
                eid = row.get("external_id")
                if eid not in wanted or eid in seen:
                    raise ValueError("unexpected or repeated identity")
                seen.add(eid)
                got[eid] = row["claimed_at"] is not None
                got_detail[eid] = {f: row[f] for f in fields if f in row}
            offset += len(rows)
        return got, got_detail

    state = {}
    for chunk in chunks:
        # A FAILED READ IS RETRIED, then fails closed. One 503 or timeout among
        # ~690 chunks (OpenActive's 68,000 keys) used to stop the whole sync:
        # on 2026-10-09 six jobs lost the day's writes to a 30-minute database
        # blip that the next try would have ridden out. A retry re-reads the
        # whole chunk from offset 0, and nothing from a failed try is kept.
        for attempt in range(STATE_READ_TRIES):
            try:
                got, got_detail = read_chunk(chunk)
                break
            except StateColumnMissing:
                raise
            except Exception as error:                # noqa: BLE001
                if attempt + 1 == STATE_READ_TRIES:
                    # Do not echo request exceptions: their URL/headers can carry
                    # credentials. Our own checks' words are safe; anything else
                    # is named by its class only. A partial guard is never a write.
                    why = str(error) if type(error) is ValueError else type(error).__name__
                    raise RuntimeError(f"Could not verify imported event ownership ({why}, "
                                       f"{STATE_READ_TRIES} tries); no events were written. "
                                       f"Retry this sync when the database is available.") from None
                _patch_sleep(2.0 * (attempt + 1))
        state.update(got)
        if detail is not None:
            detail.update(got_detail)
    return state


def _missing_column(response) -> bool:
    """Postgres 42703 / PostgREST PGRST204: a selected column does not exist."""
    try:
        body = response.json()
    except Exception:                                 # noqa: BLE001
        return False
    return isinstance(body, dict) and (body.get("code") in ("42703", "PGRST204")
                                       or "does not exist" in str(body.get("message", "")))


def read_hidden_copies(session, url: str, key: str, now: datetime, kept_ids=None):
    """{kept row's id: [{id, category, categories}]} for every row the collapser
    hid (duplicate_of set, still hidden) that ended no more than a day ago.
    Scope small, single-batch imports to the kept rows they can actually change.
    One keyset over 0236's partial index (duplicate_of is not null), in
    duplicate_of order, 1,000 a page. {} when the column does not exist yet
    (before 0236: nothing has been hidden); None when the read failed."""
    # Keep one bounded filter (3,699 bytes for 100 UUIDs). Never split a
    # larger import into many reads, or narrow a snapshot needed by later batches.
    scope = "not.is.null"
    if kept_ids and len(kept_ids) <= 100 and all(
            re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", rid) for rid in kept_ids):
        scope = f"in.({','.join(kept_ids)})"
    base = (url.rstrip("/") + f"/rest/v1/events?external_source=eq.mapsee&duplicate_of={scope}"
            "&hidden_at=not.is.null&ends_at=gte."
            + urllib.parse.quote((now - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), safe="")
            + "&select=id,duplicate_of,category,categories&order=duplicate_of.asc,id.asc&limit=1000")
    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    out: Dict[str, List[Dict[str, Any]]] = {}
    after = None
    for _ in range(1000):                             # 1M copies; a cursor that stops moving ends it
        page_url = base + (f"&and=(duplicate_of.gte.{after[0]},or(duplicate_of.gt.{after[0]},id.gt.{after[1]}))"
                           if after else "")
        try:
            r = session.get(page_url, headers=headers, timeout=60)
            if r.status_code == 400 and _missing_column(r):
                return {}
            if r.status_code not in (200, 206):
                return None
            rows = r.json()
        except Exception:                             # noqa: BLE001 - a failed read, never a failed sync
            return None
        if not isinstance(rows, list) or not all(isinstance(x, dict) for x in rows):
            return None
        for row in rows:
            out.setdefault(str(row.get("duplicate_of")), []).append(
                {"id": str(row.get("id")), "category": row.get("category"), "categories": row.get("categories")})
        if len(rows) < 1000:
            return out
        nxt = (str(rows[-1].get("duplicate_of")), str(rows[-1].get("id")))
        if after is not None and nxt <= after:
            return None
        after = nxt
    return None


COPY_TEXT = "id,title,place_name,starts_at,description"


def read_copy_text(session, url: str, key: str, ids) -> Optional[Dict[str, Dict[str, Any]]]:
    """{id: {title, place_name, starts_at, description}} of these hidden copies,
    100 ids a request: what copy_counts needs. Only the copies that would add a
    category are asked for (adds_categories), so the descriptions read are a
    few hundred, not every hidden copy's. None when a read failed."""
    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    ids = sorted(set(ids))
    out: Dict[str, Dict[str, Any]] = {}
    for i in range(0, len(ids), 100):
        chunk = ids[i:i + 100]
        try:
            r = session.get(url.rstrip("/") + "/rest/v1/events?external_source=eq.mapsee"
                            f"&select={COPY_TEXT}&id=in.({','.join(chunk)})", headers=headers, timeout=60)
            if r.status_code not in (200, 206):
                return None
            rows = r.json()
        except Exception:                             # noqa: BLE001
            return None
        if not isinstance(rows, list):
            return None
        for row in rows:
            if isinstance(row, dict) and row.get("id"):
                out[str(row["id"])] = row
    return out


def counted_copies(primary: Optional[str], extras: Optional[List[str]], copies: List[Dict[str, Any]],
                   text: Dict[str, Dict[str, Any]]) -> List[Tuple[Any, Any]]:
    """[(category, categories)] of the copies whose categories count: a copy
    that adds nothing is kept as it is (its link changes nothing); one that adds
    a category counts only when its text was read and its link is not another
    event's page (copy_counts)."""
    out = []
    for c in copies:
        if adds_categories(primary, extras, c.get("category"), c.get("categories")):
            t = text.get(str(c.get("id")))
            if not t or not copy_counts(t):
                continue
        out.append((c.get("category"), c.get("categories")))
    return out


def merge_copy_categories(session, url: str, key: str, rows: List[Dict[str, Any]],
                          detail: Dict[str, Dict[str, Any]], now: datetime,
                          snapshot=None) -> Optional[int]:
    """Give each STORED row this run writes the categories of the copies the
    collapser hid behind it (merged_categories over counted_copies), in place.
    -> how many rows changed, or None when the copies could not be read: then
    the rows go as derived and the collapser's nightly pass puts the union back.
    A category that came from a copy whose link is another event's page is
    dropped here, because the row is rebuilt from its own categories."""
    ids = {}
    for r in rows:
        rid = (detail.get(r.get("external_id")) or {}).get("id")
        if rid:
            ids[str(rid)] = r
    if not ids:
        return 0
    # A batched refresh must not scan all hidden copies once per batch. The
    # optional run-local snapshot also latches a failed scan for this run only;
    # the next sync retries it, matching the ordinary one-call behavior.
    if snapshot is None:
        copies = read_hidden_copies(session, url, key, now, kept_ids=ids.keys())
    else:
        if 'copies' not in snapshot:
            snapshot['copies'] = read_hidden_copies(session, url, key, now)
        copies = snapshot['copies']
    if copies is None:
        return None
    need = {str(c["id"]) for rid, r in ids.items() for c in copies.get(rid, ())
            if adds_categories(r.get("category"), r.get("categories"), c.get("category"), c.get("categories"))}
    text = read_copy_text(session, url, key, need) if need else {}
    if text is None:
        return None
    n = 0
    for rid, r in ids.items():
        if rid in copies:
            use = counted_copies(r.get("category"), r.get("categories"), copies[rid], text)
            merged = merged_categories(r.get("category"), r.get("categories"), use)
            if merged != r.get("categories"):
                r["categories"] = merged
                n += 1
    return n


# --------------------------------------------------------------------------- #
# A ROW WHOSE IDENTITY CHANGED BECAUSE WE LEARNED TO READ ITS SOURCE
# --------------------------------------------------------------------------- #
# external_id is a fingerprint hashed from the title and the venue text, so the
# day an adapter reads a source more correctly, every row it already wrote has
# a new identity. The upsert keys on external_id and cannot delete: left alone,
# the next run inserts the clean row and the garbled one stays beside it until
# the event is past. That was the ics adapter's fix for charset-less feeds (see
# _decode_ics there): OpenAgenda's rows, a few thousand, all of them renamed.
#
# So an adapter that knows an event's old identity says so
# (NormalizedEvent.legacy_fingerprints), and before anything reads existence
# the row still filed under it is MOVED to the new key. Its id, its /e/ link,
# its series and any claim on it survive. Nothing is deleted: a legacy row whose
# new key is already taken is hidden, and a claimed one is left alone.
def legacy_pairs(store_path: str, store_data=None) -> Dict[str, List[str]]:
    """{fingerprint: its legacy fingerprints}, for the records that have any.
    `store_data`, when supplied by main(), avoids another store read and parse;
    standalone calls retain the cheap byte scan before parsing. Empty on error,
    so the later row-building phase remains responsible for a malformed store."""
    if store_data is None:
        try:
            raw = open(store_path, "rb").read()
            if b'"legacy_fingerprints"' not in raw:
                return {}
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            return {}
    else:
        data = store_data
    return {r["fingerprint"]: list(r["legacy_fingerprints"]) for r in data.get("events", [])
            if isinstance(r, dict) and r.get("fingerprint") and r.get("legacy_fingerprints")}


def adopt_localist_ids(session, url: str, key: str, records, pairs):
    """Move an existing Localist listing to its source key, keeping its UUID.

    The old key could have been shared by another adapter. Require the same
    event URL and exactly one successor, and never hide a collision here.
    """
    from requests import RequestException

    if not pairs:
        return set(), set()
    by_old = {}
    links = {}
    for rec in records:
        fp = rec.get("fingerprint")
        if fp not in pairs:
            continue
        links[fp] = {canonical_link(f"Tickets / info: {ref['url']}")
                     for ref in rec.get("sources", [])
                     if str(ref.get("source", "")).startswith("localist:") and ref.get("url")}
        for old in pairs[fp]:
            by_old.setdefault(old, set()).add(fp)
    detail = {}
    try:
        old_state = fetch_import_state(session, url, key, by_old,
                                       fields=("id", "description", "updated_at", "duplicate_of"), detail=detail)
        stored = fetch_import_state(session, url, key, {fp for old in old_state for fp in by_old[old]})
    except RuntimeError:
        print("::warning::Localist legacy lookup failed; holding these imports for the next sync.", flush=True)
        return set(), set(pairs)

    held = set()
    candidates = {}
    for old in old_state:
        row = detail[old]
        link = canonical_link(row.get("description"))
        possible = by_old[old]
        eligible = {fp for fp in possible if link and link in links[fp]}
        if len(eligible) == 1 and row.get("id") and row.get("updated_at") and "duplicate_of" in row and not row["duplicate_of"]:
            fp = next(iter(eligible))
            if fp not in stored:
                candidates.setdefault(fp, []).append((old, row))
            held.update(possible - eligible)
        else:
            held.update(possible)

    base = url.rstrip("/") + "/rest/v1/events"
    headers = {"apikey": key, "Authorization": f"Bearer {key}", "Prefer": "return=representation"}

    def move(job):
        fp, old, row = job
        filters = {"external_source": "eq.mapsee", "id": f"eq.{row['id']}", "external_id": f"eq.{old}",
                   "updated_at": f"eq.{row['updated_at']}", "duplicate_of": "is.null", "select": "id,external_id"}
        try:
            response = session.patch(base, headers=headers, params=filters, json={"external_id": fp}, timeout=30)
            return fp, response.status_code == 200 and response.json() == [{"id": row["id"], "external_id": fp}]
        except (RequestException, ValueError):
            return fp, False

    moved = set()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for fp, ok in pool.map(move, ((fp, *old[0]) for fp, old in candidates.items() if len(old) == 1)):
            if ok:
                moved.add(fp)
    held |= candidates.keys() - moved
    held -= stored.keys() | moved
    if old_state:
        print(f"Localist identity: {len(moved)} existing listing(s) adopted, {len(held)} held.", flush=True)
    return moved, held


def rekey_legacy(session, url: str, key: str, pairs: Dict[str, List[str]]):
    """Move rows still filed under a legacy fingerprint to their new one.

    Returns (moved, held). `moved` must be WRITTEN this run even under
    --only-new: the row exists under its new key now, but it still carries the
    text it was garbled with. `held` must NOT be written this run: its legacy row
    exists and could not be moved, or could not be looked up, and an insert under
    the new key would put a second copy beside it. A later run tries again.
    Fails closed, like fetch_import_state, whose checked reads it uses."""
    legacy_of: Dict[str, str] = {}
    for fp, olds in pairs.items():
        for old in olds:
            if old and old != fp:
                legacy_of.setdefault(old, fp)
    if not legacy_of:
        return set(), set()
    try:
        found = fetch_import_state(session, url, key, list(legacy_of))
        taken = fetch_import_state(session, url, key, sorted({legacy_of[o] for o in found})) if found else {}
    except RuntimeError:
        print(f"::warning::Legacy re-key: the lookup failed, so the {len(pairs)} record(s) with a "
              f"legacy fingerprint are held back this run rather than risk writing any twice.", flush=True)
        return set(), set(pairs)
    if not found:
        return set(), set()
    moves, hides, left_claimed, planned = [], [], 0, set(taken)
    for old in sorted(found):
        new = legacy_of[old]
        if new in planned:                            # the new key already has (or will have) a row
            if found[old]:
                left_claimed += 1                     # somebody owns the garbled copy: theirs to keep
            else:
                hides.append(old)
        else:
            moves.append((old, new))
            planned.add(new)
    base = url.rstrip("/") + "/rest/v1/events"
    hdr = {"apikey": key, "Authorization": f"Bearer {key}",
           "Content-Type": "application/json", "Prefer": "return=minimal"}

    def patch(old, body):
        q = urllib.parse.urlencode({"external_source": "eq.mapsee", "external_id": f"eq.{old}"})
        try:
            r = session.patch(f"{base}?{q}", headers=hdr, data=json.dumps(body), timeout=30)
            return r.status_code in (200, 204)
        except Exception:                             # noqa: BLE001 - a failed move is held, not raised
            return False

    stamp = datetime.now(timezone.utc).isoformat()
    with ThreadPoolExecutor(max_workers=8) as pool:
        move_ok = list(pool.map(lambda m: patch(m[0], {"external_id": m[1]}), moves))
        hide_ok = list(pool.map(lambda old: patch(old, {"hidden_at": stamp}), hides))
    moved = {new for (old, new), ok in zip(moves, move_ok) if ok}
    held = {new for (old, new), ok in zip(moves, move_ok) if not ok}
    print(f"Legacy re-key: {len(found)} row(s) still under a legacy fingerprint; moved {len(moved)}, "
          f"hid {sum(hide_ok)} of {len(hides)} whose new key already had a row, left {left_claimed} "
          f"claimed, held back {len(held)} whose move failed.", flush=True)
    return moved, held


# --------------------------------------------------------------------------- #
# A ROW THE SOURCE HAS CALLED OFF (owner, 2026-10-05: "we don't want users to go
# to an event or center that is closed")
# --------------------------------------------------------------------------- #
# An upsert cannot delete, so until now a cancellation the adapters could SEE
# only stopped the record being written again: the row from last week stayed on
# the map. Three things now reach it, all here, all on unclaimed imports only:
#
#   * a TOMBSTONE in the store (EventStore.cancel, a notice title, Ticketmaster's
#     status): the publisher said so. Applied in every run.
#   * ABSENCE (--retire-absent --manifest PATH): a source whose whole timetable
#     was read (EventStore.mark_complete) stopped listing a session it listed at
#     the last complete read. For the community-centre feeds that IS how a pool
#     closure or a called-off class shows up.
#   * UN-CANCEL: a fingerprint a source READ WHOLE this run writes live again,
#     whose row still carries the two stamps we wrote.
#
# THE MARKER IS TWO EQUAL STAMPS. ../mapsee's cancel_event sets cancelled_at with
# hidden_at, and so does this sync, in ONE PATCH with ONE value, never re-stamped
# afterwards. Every other writer of hidden_at on an imported row
# (mapsee_prune_cancelled, the retire_* scripts, rekey_legacy, an organizer
# take-down) sets hidden_at ALONE. So a row whose cancelled_at and hidden_at are
# the same instant is ours and untouched; a take-down or a prune that lands on top
# of our cancellation changes hidden_at, and the lift (which names both exact
# stamps in its PATCH filter) can no longer match it - whatever procedure the
# person followed. A row we cancelled that something later UN-hides (a retire
# script's --unhide) is cancelled again, both stamps anew, while a tombstone still
# says cancelled. Every write below carries
# its conditions in the PATCH filter itself (claimed_at=is.null, and the state
# it expects), so a claim that lands between our read and our write is never
# overwritten: the database evaluates the condition, not this process.

# The import-state read also returns these, in the same bounded chunks (no
# extra request): what a daily run needs to see a time change or a cancellation.
# lat/lon are the STORED ROW'S OWN PIN, for time_changed: an adapter that knows
# only a street address writes a naive local time with no coordinates, the
# geocoder runs after this read, and without a place a wall clock is not an
# instant. See PLACE_FIELDS.
STATE_FIELDS = ("starts_at", "ends_at", "hidden_at", "cancelled_at", "lat", "lon")
# The STATE_FIELDS that are numbers, not stamps (the state cache checks types).
PLACE_FIELDS = ("lat", "lon")
# ...and the row's id, so a stored row the collapser KEPT can be found among the
# copies' duplicate_of (merge_copy_categories). Same read, no extra request.
ID_FIELD = ("id",)

# A cancellation younger than this is never undone by a live listing. Only a
# source read WHOLE this run can lift one at all (main), and only a row whose two
# stamps are still the ones we wrote (import_cancelled), so this hold is no longer
# what stops two stores flapping a row: it keeps a session that blinked out of
# one complete read and back into the next from bouncing on and off the map
# within a day. 30 hours = a day plus the daily run's ~5 h spread (06:17 to
# ~11:20 UTC) plus margin. The price: a real relist returns after ~2 days.
UNCANCEL_AFTER = timedelta(hours=30)

# Absence never reaches a session starting within 2 hours (a run is not a
# promise about the next hour, and a same-day change is the source's to make in
# its own words), nor the last day of either read's window (where two reads'
# horizons, computed on different days, disagree by construction).
ABSENT_NEAR = timedelta(hours=2)
ABSENT_FAR_MARGIN = timedelta(days=1)
# More than this share of a source's in-window sessions gone at once is a
# glitch or a schedule rebuild, not a wave of cancellations: cancel none.
ABSENT_MAX_SHARE = 0.10
ABSENT_MAX_FLOOR = 3
# ...and a WHOLE unit emptied at once is the same glitch at a small scale: the
# floor above let a "complete" read listing none of a unit's 1-3 sessions cancel
# them all (revize:olympia holds 1 in-window session, revize:bladensburg 2,
# 2026-10-05). From this many sessions up, all of them gone trips the breaker.
ABSENT_WHOLE_UNIT_MIN = 2
# A failed cancellation write is retried this many times (a transient 503 must
# not cost the night: patch_imports used to give up on the first answer).
PATCH_TRIES = 3
# ...and so is a failed chunk of the import-state read (fetch_import_state).
STATE_READ_TRIES = 3

# ---- waiting for the database -------------------------------------------------
# A sync is the last step of a job that spent hours importing. On 2026-10-19 the
# database stopped answering for about two hours (a signup flood on a sibling app
# starved the 1 GB instance): the races, Ticketmaster, OpenActive and Meetup
# syncs each gave up after three reads (about two minutes) and the day's rows
# were lost, the last of them 36 minutes before the instance came back. The work
# was done; what was missing was patience with a budget.
#
# So before the first read, the cheapest one the service key can make (one row
# of events, a 15 s deadline) is tried until it answers or MAPSEE_DB_WAIT_SECONDS
# is spent (default 15 minutes, 0 = do not wait). A 4xx is an ANSWER: the
# database is up and the problem is ours (a key, a column), which waiting would
# not fix; only a 5xx or no answer at all is worth waiting out. When the budget
# runs out the sync proceeds and fails closed exactly as before: this buys time,
# never permission.
DB_WAIT_SECONDS_DEFAULT = 900
DB_WAIT_PROBE_TIMEOUT = 15
DB_WAIT_STEPS = (15, 30, 60, 120, 180, 240, 300)   # between probes; the last repeats


def wait_for_database(session, url: str, key: str, budget_s=None, sleep=None, monotonic=None) -> bool:
    """True when the database answered (or no wait was asked for), False when
    the budget ran out with it still not answering.

    The elapsed budget includes probes and sleeps. Requests' timeout bounds its
    connect/read operations, but requests does not provide a strict total-call
    cancellation deadline; check the monotonic clock after each call as well.
    Tests that drive main() set MAPSEE_DB_WAIT_SECONDS=0, so their stubs are not
    probed and they do not sleep for the production backoff.
    """
    sleep = sleep or _patch_sleep
    monotonic = monotonic or time.monotonic
    if budget_s is None:
        raw = os.environ.get("MAPSEE_DB_WAIT_SECONDS", "").strip()
        budget_s = int(raw) if raw.isdigit() else DB_WAIT_SECONDS_DEFAULT
    if budget_s <= 0:
        return True
    probe = url.rstrip("/") + "/rest/v1/events?select=id&limit=1"
    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    started = monotonic()
    deadline = started + budget_s
    failed = 0
    why = "no response"
    while True:
        remaining = deadline - monotonic()
        if remaining <= 0:
            waited = int(max(0, monotonic() - started))
            print(f"::warning::Database not answering ({why}); spent {waited}s of a {budget_s}s wait; "
                  f"proceeding - the sync fails closed if it is still down.", flush=True)
            return False
        try:
            r = session.get(probe, headers=headers, timeout=min(DB_WAIT_PROBE_TIMEOUT, remaining))
            why = "" if r.status_code < 500 else f"HTTP {r.status_code}"
        except _TransportError as error:
            why = type(error).__name__               # never the message: it can carry the URL
        elapsed = max(0, monotonic() - started)
        waited = int(elapsed)
        if not why:
            if failed:
                print(f"Database answered after {waited}s and {failed} failed probe(s).", flush=True)
            return True
        remaining = deadline - monotonic()
        if remaining <= 0:
            print(f"::warning::Database not answering ({why}) after {waited}s of a {budget_s}s wait; "
                  f"proceeding - the sync fails closed if it is still down.", flush=True)
            return False
        step = DB_WAIT_STEPS[min(failed, len(DB_WAIT_STEPS) - 1)]
        step = min(step, remaining)
        print(f"::warning::Database not answering ({why}); waited {waited}s of {budget_s}s, "
              f"next probe in {step}s.", flush=True)
        sleep(step)
        failed += 1


def _utc(value) -> Optional[datetime]:
    """An aware UTC instant, or None when the stamp names no instant."""
    if not value:
        return None
    s = str(value).strip()
    if len(s) == 10:
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.astimezone(timezone.utc) if d.tzinfo else None


def past_new_retention(row, state, cutoff):
    """Apply the cleanup window only to missing, dated events in persistent stores."""
    if row["external_id"] in state or row.get("recurring_hours") is not None or row.get("pin_only"):
        return False
    start = _utc(row.get("starts_at"))
    end = _utc(row.get("ends_at"))
    return (start is not None and start < cutoff
            and (row.get("ends_at") is None or (end is not None and end < cutoff)))


def import_cancelled(detail: Optional[Dict[str, Any]], now: Optional[datetime] = None) -> bool:
    """This pipeline cancelled the stored row, nothing has touched it since, and
    long enough ago to lift (see UNCANCEL_AFTER).

    OURS MEANS BOTH STAMPS ARE THE SAME INSTANT. apply_cancellations writes
    cancelled_at and hidden_at in one PATCH with one value, and nothing re-stamps
    either afterwards. A take-down (README Conduct), a prune or a retire script
    sets hidden_at alone, so a row hidden again on top of our cancellation - with
    or without cancelled_at cleared - no longer has equal stamps and is never
    lifted. It does not depend on anyone remembering a procedure."""
    if not detail or not detail.get("cancelled_at") or not detail.get("hidden_at"):
        return False
    at, hid = _utc(detail["cancelled_at"]), _utc(detail["hidden_at"])
    return (at is not None and at == hid
            and at <= (now or datetime.now(timezone.utc)) - UNCANCEL_AFTER)


def time_changed(rec: Dict[str, Any], detail: Optional[Dict[str, Any]]) -> bool:
    """The stored row's starts_at/ends_at differ from what to_row would write.

    Before build_rows, on purpose: it decides whether an --only-new run keeps a
    stored row, so it must cost no geocoding and no extra read. It FAILS TOWARD
    KEEPING NOTHING: a value either side cannot turn into an instant (a naive
    time with no coordinates on the record OR on the stored row, a missing
    column) means "leave it to Wednesday", because the opposite default would
    rewrite every stored row daily. A standing row's window is rolled by the
    database (skip_cols)."""
    if not detail or "starts_at" not in detail or rec.get("recurring_days"):
        return False
    start = rec.get("start_utc") or rec.get("start_local")
    end = rec.get("end_utc") or rec.get("end_local")
    if not start:
        return False
    lat, lon = rec.get("latitude"), rec.get("longitude")
    if lat is None or lon is None:
        # NOT PLACED YET, BUT THE ROW IT WOULD REPLACE IS. The geocoder runs
        # after this (it is what an --only-new run is saving), so a record that
        # carries a street address and no coordinates had no zone here, read as
        # "leave it to Wednesday", and that was every row of every address-only
        # adapter: on 2026-11-21 a corrected Discover SLU clock reached the NEW
        # row of a day (A New Brain, 8:00 PM) and none of the stored ones (Food
        # Drive, still 12:00 AM -> 2:00 AM). The stored row's pin is where the
        # geocoder put this same address last time; it comes with the state
        # read (STATE_FIELDS), so it costs no request and no geocoding.
        lat, lon = detail.get("lat"), detail.get("lon")
    if (_utc(start) is None or (end and _utc(end) is None)) and (lat is None or lon is None):
        return False                                  # nowhere yet: the geocoder places it later
    start, end = _row_window(rec, lat, lon)           # what to_row would write
    ours, theirs = _utc(start), _utc(detail.get("starts_at"))
    if ours is None or theirs is None:
        return False
    if ours != theirs:
        return True
    # Only a REAL end; a default follows start. That includes an end at or
    # before the start, which to_row replaces with a default (_real_end).
    end = _real_end(start, end)
    if end and "ends_at" in detail:
        ours, theirs = _utc(end), _utc(detail.get("ends_at"))
        return ours is not None and theirs is not None and ours != theirs
    return False


def keep_reason(rec: Dict[str, Any], state: Dict[str, bool], detail: Dict[str, Dict[str, Any]],
                moved=(), held=(), now: Optional[datetime] = None) -> Optional[str]:
    """Why an --only-new run writes this record, or None when it does not:
    "detail" (new, moved, or an exact-detail refresh: needs_detail_sync),
    "back" (a row we cancelled, listed live again) or "time" (a stored row
    with a new time). Claimed, held and stored-unchanged rows give None.

    keep_new's loop, lifted out so the state cache can ask the SAME question of
    the values it holds (state_cache_must_read): a rule added here is honoured
    there without anyone remembering to."""
    fp = rec["fingerprint"]
    if needs_detail_sync(rec, state, moved, held):
        return "detail"
    if fp in held or state.get(fp, True):              # claimed, held, or not stored: nothing to add
        return None
    if import_cancelled(detail.get(fp), now):
        return "back"
    if time_changed(rec, detail.get(fp)):
        return "time"
    return None


# ---- the import-state cache (--state-cache PATH) ------------------------------
# AN --ONLY-NEW SYNC READ THE STATE OF EVERY FINGERPRINT IN ITS STORE TO FIND THE
# FEW IT WRITES. On 10-26 the only-new syncs that write anything but exact-detail
# rows (Ticketmaster and its international store, the four feed groups and their
# checkpoints, races) read 461,619 ids in 892.3 s (300-700 ids/s, one random heap
# page per id on a 1 GB instance), 443,328 of them already stored, to keep 18,291
# new ids, 17,957 exact-detail refreshes, 470 time changes, 60 relists and 31
# cancellations held back. civic alone read 165,899 to keep 15,435; ics 134,774
# to keep 956. Every other id was a stored row with nothing to say, and is
# skipped exactly as today: keep_reason returns None for it.
#
# So the values a state read RETURNED are kept, per store, in a file the
# Actions cache carries ({fingerprint: STATE_FIELDS..., claimed, read_on}), and
# the next --only-new run reads only what it must (state_cache_must_read):
# a fingerprint the cache does not hold, one read more than STATE_CACHE_TTL ago,
# one whose source time differs from the cached one (time_changed against the
# cache), one cached with our two equal cancellation stamps (a lift may be due,
# whatever its age), one with exact source_details (needs_detail_sync), one
# re-keyed or held this run, and a deterministic STATE_CACHE_SAMPLE of the rest,
# compared with the cache: more than STATE_CACHE_DRIFT_MAX of it differing (or
# gone) and every id is read, as before, and the cache is rebuilt from that.
#
# A SKIP CAN ONLY DROP A WRITE, NEVER ADD ONE. Every row that reaches upsert()
# was in this run's read (the claimed guard is intact), and a hidden, cancelled
# or taken-down row is never written or lifted on a cached value: a lift names
# both exact stamps the read saw. What a stale entry can cost is a delay, until
# the TTL, the sample or Wednesday's refresh reads it: a row deleted while its
# source still lists it is inserted again then, an equal-stamp cancellation
# another store wrote is lifted then. Nothing a run WROTE is kept: everything it
# handed to upsert() (whatever the outcome), held for Census, dropped by
# moderation, re-keyed, cancelled or lifted is left out of the file and read
# again next run, and a row no read found is never in it, so a row marked stored
# that never landed (a 400, LOST) is not possible. A refresh (no --only-new) and
# a run without a usable file read every id as before and write the file afresh
# from that read; --dry-run never opens it. A run over part of a store (a feed
# group's checkpoint) carries the rest of the file forward untouched: its final
# sync, minutes later, reads from it (civic's checkpoint held 3,016 of 165,899).
#
# The file is refused unless its version is this one: derived from STATE_FIELDS,
# so a column added to the read cannot be decided from a file without it, plus
# STATE_CACHE_VERSION for a change to what an entry means.
STATE_CACHE_VERSION = 1
STATE_CACHE_TTL = timedelta(days=8)          # a failed Wednesday refresh still bounds staleness
STATE_CACHE_SAMPLE = 0.01                    # one bucket of 100, rotating by day of year
STATE_CACHE_DRIFT_MAX = 0.01


def state_cache_version() -> str:
    return f"{STATE_CACHE_VERSION}:{','.join(STATE_FIELDS)}"


def _state_cache_entry_ok(entry) -> bool:
    n = len(STATE_FIELDS)
    if not isinstance(entry, list) or len(entry) != n + 2 or not isinstance(entry[n], bool):
        return False
    for field, v in zip(STATE_FIELDS, entry[:n]):
        if v is None:
            continue
        if field in PLACE_FIELDS:
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                return False
        elif not isinstance(v, str):
            return False
    try:
        return len(entry[n + 1]) == 10 and datetime.fromisoformat(entry[n + 1]) is not None
    except (TypeError, ValueError):
        return False


def load_state_cache(path: str, store: str) -> Tuple[Optional[Dict[str, list]], str]:
    """(the entries this run may decide from, or None to read every id; why)."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return None, f"none at {path} (a first run, or an evicted Actions cache)"
    except (OSError, ValueError) as error:
        return None, f"{path} is unreadable ({type(error).__name__})"
    if not isinstance(data, dict):
        return None, f"{path} is unreadable (not an object)"
    if data.get("version") != state_cache_version():
        return None, f"{path} is version {data.get('version')!r}, this sync reads {state_cache_version()!r}"
    if data.get("store") != store:
        return None, f"{path} was written for {data.get('store')!r}, not {store!r}"
    rows = data.get("rows")
    if not isinstance(rows, dict) or not all(isinstance(fp, str) and _state_cache_entry_ok(e)
                                             for fp, e in rows.items()):
        return None, f"{path} is unreadable (a malformed entry)"
    oldest = min((e[len(STATE_FIELDS) + 1] for e in rows.values()), default="-")
    return rows, f"{len(rows)} row(s) from {path}, the oldest read on {oldest}"


def _state_cache_detail(entry: list) -> Dict[str, Any]:
    return dict(zip(STATE_FIELDS, entry[:len(STATE_FIELDS)]))


def _state_cache_expired(entry: list, now: datetime) -> bool:
    """Read on a day that began more than STATE_CACHE_TTL ago (a day's start,
    so an entry is never trusted for longer than the TTL)."""
    read_on = datetime.fromisoformat(entry[len(STATE_FIELDS) + 1]).replace(tzinfo=timezone.utc)
    return now - read_on > STATE_CACHE_TTL


def state_cache_sampled(fp: str, now: datetime) -> bool:
    """Today's deterministic sample: the fingerprint's bucket is the day's."""
    n = round(1 / STATE_CACHE_SAMPLE)
    return int(hashlib.sha256(fp.encode("utf-8")).hexdigest()[:8], 16) % n == now.timetuple().tm_yday % n


def state_cache_must_read(rec: Dict[str, Any], entry: Optional[list], now: datetime,
                          moved=(), held=()) -> bool:
    """Whether an --only-new run must read this record's state, given what the
    cache holds for it (None: nothing). False only when today's loop, handed
    the cached values, would skip it, and none of them can have aged into a
    reason to write (a lift's 30 hours) or be out of date (the TTL)."""
    fp = rec["fingerprint"]
    if entry is None or fp in moved or fp in held or isinstance(rec.get("source_details"), dict):
        return True
    if _state_cache_expired(entry, now):
        return True
    cached = _state_cache_detail(entry)
    at, hid = cached.get("cancelled_at"), cached.get("hidden_at")
    if at and (at == hid or (_utc(at) is not None and _utc(at) == _utc(hid))):
        return True                                   # ours: liftable once 30 h old, so read it
    if time_changed(rec, cached):
        return True
    return keep_reason(rec, {fp: entry[len(STATE_FIELDS)]}, {fp: cached}, moved, held, now) is not None


def state_cache_differs(entry: list, claimed: Optional[bool], got: Optional[Dict[str, Any]]) -> bool:
    """A sampled row whose read no longer says what the cache does (or is gone)."""
    if claimed is None or got is None or bool(claimed) != entry[len(STATE_FIELDS)]:
        return True
    for field, was in zip(STATE_FIELDS, entry):
        now_ = got.get(field)
        if was != now_ and (_utc(was) is None or _utc(was) != _utc(now_)):
            return True
    return False


def next_state_cache(carried: Optional[Dict[str, list]], state: Dict[str, bool],
                     detail: Dict[str, Dict[str, Any]], asked, evict, now: datetime) -> Dict[str, list]:
    """The entries to save. `carried` is the restored file's (None: rebuilt from
    this run alone); `asked` every id this run's state reads asked about, whose
    answer replaces what was carried (a row the read did not find is dropped);
    `evict` every fingerprint this run wrote, held, re-keyed, cancelled or
    lifted. ONLY A READ'S OWN VALUES ARE EVER ADDED."""
    out = {fp: e for fp, e in (carried or {}).items() if not _state_cache_expired(e, now)}
    today = now.date().isoformat()
    for fp in asked:
        out.pop(fp, None)
        got = detail.get(fp)
        if fp in state and got is not None and all(f in got for f in STATE_FIELDS):
            out[fp] = [got[f] for f in STATE_FIELDS] + [bool(state[fp]), today]
    for fp in evict:
        out.pop(fp, None)
    return out


def save_state_cache(path: str, store: str, rows: Dict[str, list], now: datetime) -> bool:
    """Written whole or not at all (tmp + os.replace, like census_cache.json). A
    file that cannot be written is removed instead: an old one would still hold
    what this run changed."""
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"version": state_cache_version(), "store": store,
                       "saved": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": rows},
                      fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)
        return True
    except (OSError, TypeError, ValueError) as error:
        for leftover in (tmp, path):
            try:
                os.remove(leftover)
            except OSError:
                pass
        print(f"::warning::State cache not saved to {path} ({type(error).__name__}); the next run "
              f"reads every id.", flush=True)
        return False


def cancellation_inputs(store_path: str, store_data=None) -> Dict[str, Any]:
    """The store's tombstones and complete reads, and for each complete unit the
    fingerprints it holds now. `store_data`, when supplied by main(), shares its
    parsed snapshot; standalone calls retain a cheap byte scan and only parse
    when cancellation metadata is present."""
    out = {"tombstones": {}, "complete": {}, "live": set(), "units": {}, "standing": {}, "seen": set(),
           "ident": {}}
    if store_data is None:
        try:
            raw = open(store_path, "rb").read()
            if b'"tombstones"' not in raw and b'"complete_reads"' not in raw:
                return out
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            return out
    else:
        data = store_data
    out["tombstones"] = {t["fingerprint"]: t for t in data.get("tombstones") or []
                         if isinstance(t, dict) and t.get("fingerprint")}
    complete = data.get("complete_reads")
    out["complete"] = complete if isinstance(complete, dict) else {}
    # Listed by the source, not written by us (EventStore.mark_seen): never absent.
    out["seen"] = {fp for fp in data.get("seen") or [] if isinstance(fp, str)}
    units = {u: {} for u in out["complete"]}
    standing = {u: set() for u in out["complete"]}
    # A record belongs to a unit when one of its source refs carries the unit's
    # source and a source_id starting with its id_prefix (a merged record can
    # belong to several). Indexed by source: a rec group has ~30 units.
    by_source: Dict[Any, List[Tuple[str, str]]] = {}
    for unit, read in out["complete"].items():
        if isinstance(read, dict):
            by_source.setdefault(read.get("source"), []).append((unit, str(read.get("id_prefix") or "")))
    for rec in data.get("events") or []:
        fp = rec.get("fingerprint") if isinstance(rec, dict) else None
        if not fp:
            continue
        out["live"].add(fp)
        for ref in rec.get("sources") or []:
            if not isinstance(ref, dict):
                continue
            for unit, prefix in by_source.get(ref.get("source"), ()):
                if str(ref.get("source_id") or "").startswith(prefix):
                    units[unit][fp] = rec.get("start_utc") or rec.get("start_local")
                    if fp not in out["ident"]:
                        out["ident"][fp] = absence_ident(rec)
                    if rec.get("recurring_days"):
                        standing[unit].add(fp)
    out["units"], out["standing"] = units, standing
    return out


def load_manifest(path: str) -> Optional[Dict[str, Any]]:
    """The last complete reads' fingerprints, or None. No manifest means no
    absence this run: a guess about what was there is never a reason to hide."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return None
    except Exception as error:                        # noqa: BLE001
        print(f"::warning::Absence: manifest {path} unreadable ({type(error).__name__}); "
              f"no absence this run, and a fresh one is written.", flush=True)
        return None
    units = data.get("units") if isinstance(data, dict) else None
    return units if isinstance(units, dict) else None


def write_manifest(path: str, previous: Optional[Dict[str, Any]], inputs: Dict[str, Any]) -> int:
    """Replace the entries of the units read whole this run; keep the others.

    A session the source still LISTED but we could not write this run (seen)
    keeps its previous entry, so the day it really goes, absence still sees it."""
    units = dict(previous or {})
    seen = inputs.get("seen") or set()
    ident = inputs.get("ident") or {}
    for unit, read in inputs["complete"].items():
        if isinstance(read, dict) and read.get("absence") is False:
            continue                                  # never an absence baseline
        starts = dict(inputs["units"].get(unit, {}))
        prev = (previous or {}).get(unit)
        prev_starts = prev.get("starts") if isinstance(prev, dict) else None
        prev_ident = prev.get("ident") if isinstance(prev, dict) and isinstance(prev.get("ident"), dict) else {}
        if isinstance(prev_starts, dict) and seen:
            for fp, start in prev_starts.items():
                if fp in seen and fp not in starts:
                    starts[fp] = start
        # What absent_successors matches a gone session on next run; a session
        # carried over as seen keeps the identity it was last written with.
        ids = {fp: (ident.get(fp) or prev_ident.get(fp)) for fp in starts
               if ident.get(fp) or prev_ident.get(fp)}
        units[unit] = dict(read, starts=starts, standing=sorted(inputs["standing"].get(unit, ())), ident=ids)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"version": 1, "units": units}, fh, separators=(",", ":"))
    os.replace(tmp, path)
    return len(inputs["complete"])


def absent_fingerprints(previous: Optional[Dict[str, Any]], inputs: Dict[str, Any],
                        now: Optional[datetime] = None):
    """{fingerprint: unit} the last complete read wrote and this one did not.

    Only for a unit read whole THIS run and present in the previous manifest,
    only inside both reads' windows (ABSENT_NEAR, ABSENT_FAR_MARGIN), never a
    fingerprint anything in this store still lists, and none at all for a unit
    past the circuit breaker. Returns (absent, report lines, warnings)."""
    now = now or datetime.now(timezone.utc)
    absent, lines, warnings = {}, [], []
    if not previous:
        return absent, lines, warnings
    gone_anywhere = inputs["live"] | set(inputs["tombstones"]) | set(inputs.get("seen") or ())
    for unit, read in sorted(inputs["complete"].items()):
        if isinstance(read, dict) and read.get("absence") is False:
            continue                                  # whole for LIFTING only (OpenActive's folds)
        prev = previous.get(unit)
        if not isinstance(prev, dict) or not isinstance(prev.get("starts"), dict):
            lines.append(f"  {unit}: no previous complete read, baseline written")
            continue
        edges = [_utc(read.get("from")), _utc(prev.get("from")), _utc(read.get("to")), _utc(prev.get("to"))]
        if any(e is None for e in edges):
            lines.append(f"  {unit}: unreadable window, skipped")
            continue
        lo = max(now + ABSENT_NEAR, edges[0], edges[1])
        hi = min(edges[2], edges[3]) - ABSENT_FAR_MARGIN
        standing = set(prev.get("standing") or [])
        in_window = []
        for fp, start in prev["starts"].items():
            if fp in standing:
                in_window.append(fp)                  # a standing row has no date to be outside of
                continue
            at = _utc(start)
            if at is None and start and len(str(start)) >= 16:
                # A naive local time: an instant somewhere in a 26-hour band.
                try:
                    naive = datetime.fromisoformat(str(start)[:19]).replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
                if lo <= naive - timedelta(hours=14) and naive + timedelta(hours=12) <= hi:
                    in_window.append(fp)
            elif at is not None and lo <= at <= hi:
                in_window.append(fp)
        gone = [fp for fp in in_window if fp not in gone_anywhere]
        limit = max(ABSENT_MAX_FLOOR, int(ABSENT_MAX_SHARE * len(in_window)))
        if len(in_window) >= ABSENT_WHOLE_UNIT_MIN and len(gone) == len(in_window):
            limit = len(gone) - 1                     # the whole unit at once: see ABSENT_WHOLE_UNIT_MIN
        if len(gone) > limit:
            warnings.append(f"::warning::Absence: {unit} dropped {len(gone)} of {len(in_window)} "
                            f"in-window session(s) since its last complete read (limit {limit}); "
                            f"cancelled none. A glitch or a rebuilt schedule is not a wave of "
                            f"cancellations; this read becomes the baseline, so read the source "
                            f"if a whole centre may have closed.")
            continue
        for fp in gone:
            absent[fp] = unit
        lines.append(f"  {unit}: {len(gone)} of {len(in_window)} in-window session(s) gone "
                     f"({lo:%Y-%m-%d %H:%M} .. {hi:%Y-%m-%d %H:%M} UTC)")
    return absent, lines, warnings


# --------------------------------------------------------------------------- #
# A SESSION THAT CHANGED ITS NAME OR ITS CLOCK IS NOT CANCELLED
# --------------------------------------------------------------------------- #
# A fingerprint hashes the title (and in some timetables the clock), so the day
# a publisher retitles a session or moves it a quarter of an hour, its old key
# is gone from a complete read and a new key is there. Cancelling the old row
# and inserting the new one was right for the map and wrong for everyone who had
# RSVP'd: their row said "Cancelled" for a session that is on (run 116,
# 2026-10-06: Barcelona retitled "Nit d'ànimes" to "Nit d'ànimes a la Ludoteca
# Ca L'Arnó", same register, day, clock and venue; Surrey moved a Pickleball
# from 17:15 to 17:00 on the same class and date). So, BEFORE the upsert, a gone
# key with exactly one clear successor in its unit has its row MOVED to the new
# key, as rekey_legacy moves a row a better reading renamed: same id, /e/ link
# and RSVPs, and a take-down stays a take-down.
#
# A successor is a key NEW to the unit since its last complete read, at the SAME
# VENUE, under a SIMILAR title, matched one to one, and either
#   * on THE SAME OCCURRENCE LINK the same day, where exactly one session carries
#     that link in each read (PerfectMind's classId + occurrenceDate); or
#   * at THE SAME START, where the old title is listed nowhere else at that venue
#     now and the new one was listed nowhere there before: a series renamed, not
#     a class swapped into another's slot.
# SIMILAR is strict, because a wrong move hands someone's RSVP to a different
# session, which is worse than telling them it is off: one title must contain the
# other word for word, and the words that differ must not name an audience, an
# age or a level ("Computer Lab, ages 6+" is not "ages 60+"; run 116 holds 3,457
# same-slot pairs of DIFFERENT sessions that share half their words, e.g. "Drop In
# Badminton - Adult" / "Drop In Volleyball - Adult"). Anything ambiguous,
# unstored, claimed, or whose new key is already stored is left to the
# cancellation, exactly as before. Matching runs only inside the breaker's
# allowance (absent_fingerprints), and only against a manifest that recorded
# identities (written from 2026-10-07 on).
def _ident_words(text) -> str:
    folded = unicodedata.normalize("NFKD", str(text or "")).lower()
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", folded))


def absence_ident(rec: Dict[str, Any]) -> List[str]:
    """[link key, venue key, title words] for one store record: what a gone
    session's successor must share (see above). Hashes keep the manifest small."""
    link = primary_url(rec) or ""
    venue = _ident_words(rec.get("venue_name"))
    if not venue and rec.get("latitude") is not None and rec.get("longitude") is not None:
        venue = f"{round(float(rec['latitude']), 4)},{round(float(rec['longitude']), 4)}"
    return [hashlib.sha1(link.encode("utf-8")).hexdigest()[:12] if link else "",
            hashlib.sha1(venue.encode("utf-8")).hexdigest()[:10] if venue else "",
            _ident_words(rec.get("name"))[:400]]


# A word that tells WHO or WHAT LEVEL a session is for. Two titles that differ by
# one of these are two sessions, however much else they share (run 116: "Adult
# Shinny (18+)" / "... [Goalies]", "Length Swim" / "Length Swim - Ladies Only").
_AUDIENCE_WORD = re.compile(
    r"\d+|adults?|adultes?|youth|teens?|ados?|jeunes?|child|children|enfants?|kids?|infants?|nens|"
    r"seniors?|older|aines?|gent|gran|aikuiset|lapset|nuoret|seniorit|goalies?|gardiens?|ladies|"
    r"women|womens|men|mens|femmes?|hommes?|girls?|boys?|filles?|garcons?|family|families|famille|"
    r"parents?|preschool|toddlers?|baby|babies|bebes?|beginners?|debutants?|intermediate|advanced|"
    r"avances?|junior|juniors|novice|elite|masters?|adapted|adapte|inclusive|members?|tous|all")


def _similar_titles(a: str, b: str) -> bool:
    """One title contains the other WORD FOR WORD, and none of the words that
    differ names an audience, an age or a level (see above)."""
    if not a or not b:
        return False
    if a == b:
        return True
    if f" {a} " not in f" {b} " and f" {b} " not in f" {a} ":
        return False
    return not any(_AUDIENCE_WORD.fullmatch(w) for w in set(a.split()) ^ set(b.split()))


def absent_successors(previous: Optional[Dict[str, Any]], inputs: Dict[str, Any],
                      absent: Dict[str, str]) -> Dict[str, str]:
    """{gone fingerprint: its one clear successor in the same unit} (see above)."""
    out: Dict[str, str] = {}
    if not previous or not absent:
        return out
    ident_now = inputs.get("ident") or {}
    by_unit: Dict[str, List[str]] = {}
    for fp, unit in absent.items():
        by_unit.setdefault(unit, []).append(fp)
    for unit, olds in sorted(by_unit.items()):
        prev = previous.get(unit) if isinstance(previous.get(unit), dict) else {}
        prev_ident = prev.get("ident") if isinstance(prev.get("ident"), dict) else {}
        prev_starts = prev.get("starts") if isinstance(prev.get("starts"), dict) else {}
        now_starts = inputs["units"].get(unit) or {}
        new = [g for g in sorted(now_starts) if g not in prev_starts and ident_now.get(g)]
        if not prev_ident or not new:
            continue
        then_ids = [v for v in prev_ident.values() if isinstance(v, list) and len(v) >= 3]
        now_ids = {g: ident_now[g] for g in now_starts if ident_now.get(g)}
        links_then = Counter(str(v[0]) for v in then_ids if v[0])
        links_now = Counter(str(v[0]) for v in now_ids.values() if v[0])
        # (venue key, title) pairs each read lists: the series guard on the slot rule.
        titles_then = {(v[1], v[2]) for v in then_ids}
        titles_now = Counter((v[1], v[2]) for v in now_ids.values())
        cands: Dict[str, set] = {}
        for f in olds:
            fi = prev_ident.get(f)
            if not isinstance(fi, list) or len(fi) < 3 or not fi[1]:
                continue
            fs = str(prev_starts.get(f) or "")
            for g in new:
                gi, gs = ident_now[g], str(now_starts.get(g) or "")
                if not isinstance(gi, list) or len(gi) < 3 or gi[1] != fi[1] or not _similar_titles(fi[2], gi[2]):
                    continue
                same_link = bool(fi[0] and fi[0] == gi[0] and links_then[str(fi[0])] == 1
                                 and links_now[str(gi[0])] == 1 and len(fs) >= 10 and fs[:10] == gs[:10])
                renamed = bool(fs and fs == gs and fi[2] != gi[2]
                               and titles_now[(fi[1], fi[2])] == 0             # old title gone from the venue
                               and (gi[1], gi[2]) not in titles_then)         # new title new to the venue
                if same_link or renamed:
                    cands.setdefault(f, set()).add(g)
        claimed_by: Dict[str, set] = {}
        for f, gs in cands.items():
            for g in gs:
                claimed_by.setdefault(g, set()).add(f)
        for f, gs in cands.items():
            if len(gs) == 1 and claimed_by[next(iter(gs))] == {f}:
                out[f] = next(iter(gs))
    return out


def rekey_absent(session, url: str, key: str, successors: Dict[str, str]):
    """Move each gone key's row to its successor's key. Returns (new keys whose
    row moved, old keys that moved). Only an unclaimed stored row whose new key
    is not stored yet moves (claimed_at travels in the PATCH filter); every
    other gone key stays gone, and the cancellation after the upsert takes it."""
    if not successors:
        return set(), set()
    try:
        found = fetch_import_state(session, url, key, list(successors))
        taken = fetch_import_state(session, url, key, sorted(set(successors.values())))
    except RuntimeError:
        print(f"::warning::Absence re-key: the lookup failed, so {len(successors)} session(s) "
              f"listed under a new key are treated as gone, as before.", flush=True)
        return set(), set()
    base = url.rstrip("/") + "/rest/v1/events"
    hdr = {"apikey": key, "Authorization": f"Bearer {key}",
           "Content-Type": "application/json", "Prefer": "return=representation"}
    extra = {"external_source": "eq.mapsee", "claimed_at": "is.null", "select": "external_id"}
    moved_new, moved_old, failed = set(), set(), 0
    for old, new in sorted(successors.items()):
        if old not in found and new in taken and not taken[new]:
            # An earlier move landed but its row was never rewritten (a lost
            # reply, a lost upsert batch, a killed step): rewrite it now.
            moved_new.add(new)
            continue
        if old not in found or found[old] or new in taken:
            continue
        # Written this run whatever the reply says: if the move landed unseen the
        # row is rewritten under its new key, and if it did not, the new key is
        # simply inserted, as before. Only a CONFIRMED move spares the old key.
        moved_new.add(new)
        endpoint = next(_id_chunks(base, [old], extra))[0]
        for attempt in range(PATCH_TRIES):
            try:
                r = session.patch(endpoint, headers=hdr, data=json.dumps({"external_id": new}), timeout=30)
                if r.status_code not in (200, 204):
                    raise ValueError(f"HTTP {r.status_code}")
                # The representation is the row AFTER the write, so it carries the
                # NEW key (patch_imports, which counts the keys it sent, would
                # read every successful move as "not moved").
                rows = r.json() if r.status_code == 200 else []
                if any(isinstance(row, dict) and row.get("external_id") == new for row in rows or []):
                    moved_old.add(old)
                break
            except Exception:                         # noqa: BLE001 - the session is then cancelled, as before
                if attempt + 1 == PATCH_TRIES:
                    failed += 1
                else:
                    _patch_sleep(1.5 * (attempt + 1))
    print(f"Absence re-key: {len(successors)} gone session(s) are listed again under a new key "
          f"(renamed or re-timed); moved {len(moved_old)} stored row(s) to it, keeping its id, "
          f"link and RSVPs; the rest are left to the cancellation (not stored, claimed, new key "
          f"already stored{', or the move failed' if failed else ''}).", flush=True)
    return moved_new, moved_old


def _id_chunks(base: str, ids, extra: Dict[str, str]):
    """IN-list chunks of <=100 ids whose URL stays inside fetch_import_state's 6 KB."""
    def endpoint(chunk):
        values = ",".join(json.dumps(eid, ensure_ascii=False) for eid in chunk)
        return base + "?" + urllib.parse.urlencode(dict(extra, external_id=f"in.({values})"))
    chunk = []
    for eid in sorted(set(ids)):
        if chunk and (len(chunk) >= 100 or len(endpoint(chunk + [eid])) > 6000):
            yield endpoint(chunk), chunk
            chunk = []
        chunk.append(eid)
    if chunk:
        yield endpoint(chunk), chunk


def patch_imports(session, url: str, key: str, ids, conditions: Dict[str, str],
                  body: Dict[str, Any]):
    """PATCH unclaimed imported rows among `ids` that still meet `conditions`.
    Returns (ids changed, ids whose request failed). The conditions travel in
    the filter, so the database decides, at write time, which rows qualify."""
    base = url.rstrip("/") + "/rest/v1/events"
    hdr = {"apikey": key, "Authorization": f"Bearer {key}",
           "Content-Type": "application/json", "Prefer": "return=representation"}
    extra = dict({"external_source": "eq.mapsee", "claimed_at": "is.null", "select": "external_id"},
                 **conditions)
    changed, failed = set(), set()
    for endpoint, chunk in _id_chunks(base, ids, extra):
        for attempt in range(PATCH_TRIES):
            try:
                r = session.patch(endpoint, headers=hdr, data=json.dumps(body), timeout=30)
                if r.status_code not in (200, 204):
                    raise ValueError(f"HTTP {r.status_code}")
                rows = r.json() if r.status_code == 200 else []
                changed |= {row.get("external_id") for row in rows or [] if isinstance(row, dict)} & set(chunk)
                break
            except Exception:                         # noqa: BLE001 - owed, counted, never echoed
                # The conditions are in the filter, so a retried PATCH can only
                # match what still qualifies: repeating one is safe.
                if attempt + 1 == PATCH_TRIES:
                    failed |= set(chunk)
                else:
                    _patch_sleep(1.5 * (attempt + 1))
    return changed, failed


def _patch_sleep(seconds: float) -> None:
    import time
    time.sleep(seconds)


def own_rows(session, url: str, key: str, owned: Dict[str, str]):
    """Of the own-only tombstones' rows ({external_id: listing URL}), the ones
    whose "Tickets / info:" line IS that URL - the rows that platform wrote
    (mapsee_ingest.OWN_ONLY_CANCEL_SOURCES). One bounded read per <=100 ids,
    like fetch_import_state. Returns (ids owned, ids whose read failed): a
    failed read cancels nothing, and the tombstone is read again next run."""
    if not owned:
        return set(), set()
    base = url.rstrip("/") + "/rest/v1/events"
    hdr = {"apikey": key, "Authorization": f"Bearer {key}"}
    extra = {"external_source": "eq.mapsee", "claimed_at": "is.null", "select": "external_id,description"}
    mine, failed = set(), set()
    for endpoint, chunk in _id_chunks(base, owned, extra):
        try:
            r = session.get(endpoint, headers=hdr, timeout=30)
            if r.status_code != 200:
                raise ValueError(f"HTTP {r.status_code}")
            for row in r.json() or []:
                eid = row.get("external_id") if isinstance(row, dict) else None
                link = owned.get(eid)
                # The URL ends at whitespace or the end: ".../events/1" never
                # matches a row whose link is ".../events/12".
                if link and re.search(re.escape(f"Tickets / info: {link}") + r"(?=\s|$)",
                                      str(row.get("description") or "")):
                    mine.add(eid)
        except Exception:                             # noqa: BLE001
            failed |= set(chunk)
    return mine, failed


def apply_cancellations(session, url: str, key: str, targets: Dict[str, str], now: datetime):
    """Cancel + hide each target row that is not already hidden for another
    reason: cancelled_at and hidden_at, ONE stamp, one PATCH (import_cancelled
    reads "equal stamps" as "ours and untouched"). A row we already cancelled is
    left exactly as it is: re-stamping cancelled_at alone would break that
    equality, and lifts no longer need the refresh, because only a source that
    read its whole timetable this run can lift (see main). Returns (newly
    cancelled, set(), failed) - the empty set is the old 'refreshed', kept for
    the callers' shape."""
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    if not targets:
        return set(), set(), set()
    # Ours, and since UN-hidden (a retire script's --unhide, a hand edit) while
    # the publisher still says cancelled: cancel it again, both stamps anew.
    # Without this the row kept cancelled_at, sat on the map, and nothing could
    # ever lift or re-hide it. claimed_at=is.null still guards it.
    # Both writes create a new feed cancellation. A marker from an earlier
    # cancellation must never make this one look like a page confirmation.
    feed_cancellation = {"cancelled_at": stamp, "hidden_at": stamp, "page_cancelled_at": None}
    rehidden, failed3 = patch_imports(session, url, key, targets,
                                      {"cancelled_at": "not.is.null", "hidden_at": "is.null"},
                                      feed_cancellation)
    new, failed2 = patch_imports(session, url, key, targets,
                                 {"cancelled_at": "is.null", "hidden_at": "is.null"},
                                 feed_cancellation)
    return new | rehidden, set(), failed2 | failed3


def lift_cancellations(session, url: str, key: str, ids, now: datetime,
                       detail: Optional[Dict[str, Dict[str, Any]]] = None):
    """Un-cancel rows written live again. Each PATCH names the EXACT stamp the
    state read saw in both columns (import_cancelled: ours and untouched), so a
    take-down or any other hide that lands between the read and this write makes
    the filter match nothing. Grouped by stamp: one cancellation run's rows share
    one. Returns (lifted, failed)."""
    if not ids:
        return set(), set()
    detail = detail or {}
    by_stamp: Dict[str, List[str]] = {}
    for eid in ids:
        st = (detail.get(eid) or {}).get("cancelled_at")
        if st and import_cancelled(detail.get(eid), now):
            by_stamp.setdefault(str(st), []).append(eid)
    lifted, failed = set(), set()
    for st, group in sorted(by_stamp.items()):
        # A stale feed can list an event whose individual page confirmed its
        # cancellation. Test the page marker atomically, even on a cached read.
        got, bad = patch_imports(session, url, key, group,
                                 {"cancelled_at": f"eq.{st}", "hidden_at": f"eq.{st}",
                                  "page_cancelled_at": "is.null"},
                                 {"cancelled_at": None, "hidden_at": None})
        lifted |= got
        failed |= bad
    return lifted, failed


def owned_tombstones(inputs: Dict[str, Any]) -> Dict[str, str]:
    """{external_id: listing URL} for tombstones an own-only source wrote
    (Meetup, Eventbrite): they may hide only the row that links to that URL."""
    from mapsee_ingest import OWN_ONLY_CANCEL_SOURCES
    from mapsee_spam import source_family
    out = {}
    for fp, tomb in inputs["tombstones"].items():
        legacy = list(tomb.get("legacy") or [])
        if source_family(tomb.get("source")) in OWN_ONLY_CANCEL_SOURCES:
            legacy.insert(0, fp)
        elif not fp.startswith(LOCALIST_FINGERPRINT_PREFIX):
            continue
        if tomb.get("url"):
            for eid in legacy:
                out.setdefault(eid, str(tomb["url"]))
    return out


def cancellation_targets(inputs: Dict[str, Any], absent: Dict[str, str]) -> Dict[str, str]:
    """{external_id: why} for every row to cancel: each tombstone's fingerprint
    and its legacy ones, and each absent fingerprint, minus anything this store
    still lists live (a legacy key can collide with a live one). An own-only
    tombstone with no URL names no row it may hide, so it targets nothing; with
    one, the caller narrows it to the rows own_rows proves are that platform's."""
    from mapsee_ingest import OWN_ONLY_CANCEL_SOURCES
    from mapsee_spam import source_family
    targets: Dict[str, str] = {}
    for fp, tomb in inputs["tombstones"].items():
        if source_family(tomb.get("source")) in OWN_ONLY_CANCEL_SOURCES and not tomb.get("url"):
            continue
        legacy = tomb.get("legacy") or []
        if fp.startswith(LOCALIST_FINGERPRINT_PREFIX) and not tomb.get("url"):
            legacy = []
        for eid in [fp] + list(legacy):
            targets.setdefault(eid, str(tomb.get("source") or "?"))
    for fp, unit in absent.items():
        targets.setdefault(fp, f"absent:{unit}")
    return {eid: why for eid, why in targets.items() if eid not in inputs["live"]}


def _tally(ids, why: Dict[str, str]) -> str:
    counts: Dict[str, int] = {}
    for eid in ids:
        counts[why.get(eid, "?")] = counts.get(why.get(eid, "?"), 0) + 1
    return ", ".join(f"{k} x{v}" for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


# --------------------------------------------------------------------------- #
# "REWRITE WHAT CHANGED", WHICH IS NOT THE SAME AS "REWRITE EVERYTHING"
# --------------------------------------------------------------------------- #
# --only-new froze every row on the day it first landed, which is a permanent
# staleness bug for any adapter whose columns are all DERIVED from an upstream
# that people edit — the OSM three above all. Dropping the flag fixed that and
# bought a second problem in the same move: an UPDATE that writes the identical
# bytes still costs a dead tuple, a WAL record, an index entry and a relocated
# live row, and almost every row IS identical, because nobody edits a given
# drinking fountain twice in a month.
#
# ../mapsee measured what that costs on the read side: `events` is 993 MB of
# heap against a 256 MB shared_buffers, London's events_near reads 30,279 rows
# off 20,597 heap pages — 1.47 rows per page — and query time is simply
# `reads x ~0.9 ms`. Rows arrive in ingest order, so rewriting one relocates it
# to the end of the table and smears a city's set further apart. Bloat alone
# was cleared as the cause (1.3x, autovacuum keeping up), but a rewrite-
# everything sweep is the one thing here that makes the smear worse on purpose.
#
# So: compare before writing, and send only the rows that differ.
#
# IT FAILS TOWARD WRITING, EVERYWHERE. A fetch that errors, a column the server
# does not return, a value in a shape this cannot normalise — all of them mean
# "changed", so the cost of being wrong is one wasted UPDATE, which is exactly
# what the code did before. The opposite default would be an OSM edit that
# silently never lands, indistinguishable from --only-new, and the entire
# reason --only-new was dropped.
class _Unknown:
    """Never equal to anything, including itself — so a value that could not be
    normalised can only ever compare as CHANGED. `object()` will not do: the
    same instance compares equal to itself, which is the fail-open direction."""
    __slots__ = ()
    def __eq__(self, other): return False
    def __ne__(self, other): return True
    __hash__ = None


_TS_COLS = ("starts_at", "ends_at")


def skip_cols(mine: Dict[str, Any], theirs: Dict[str, Any]):
    """Columns this comparison must NOT look at for this pair of rows.

    THE WINDOW ON A STANDING ROW IS NOT OURS, AND COMPARING IT WOULD HAVE MADE
    THIS WHOLE FILTER A NO-OP ON EXACTLY THE ROWS IT WAS WRITTEN FOR.
    0156's `roll_recurring_windows` rewrites starts_at/ends_at on any row with
    `recurring_hours` whose window has passed — hourly, at :35 — so what is
    STORED is the rolled window and what to_row computes is today's. They differ
    almost always, and every OSM amenity, every imported shop and every
    collapsed OpenActive weekly series is a standing row. Comparing them asks
    "what time is it", not "did OpenStreetMap change".
    Nothing is lost by looking away: if the PATTERN changes, `recurring_hours`
    itself differs and the row is written, window and all; if a row starts or
    stops being standing, that column goes null-to-set or set-to-null and does
    the same. Which is why this is gated on BOTH sides carrying one — a row
    changing shape is a row we must write."""
    return _TS_COLS if (mine.get("recurring_hours") and theirs.get("recurring_hours")) else ()


def _norm_cmp(col: str, v: Any) -> Any:
    """One column's value, in a form the two sides can be compared in."""
    if col in _TS_COLS:
        if v is None:
            return None
        try:
            s = str(v).strip()
            if s.endswith("Z"):
                s = s[:-1] + "+00:00"
            d = datetime.fromisoformat(s)
        except Exception:
            return _Unknown()
        # A NAIVE STAMP IS NOT AN INSTANT, so it cannot be compared to one.
        # Postgres always answers with an offset; if our side has none, the two
        # are not the same kind of thing and the honest answer is "write it".
        return d.astimezone(timezone.utc) if d.tzinfo else _Unknown()
    if isinstance(v, bool) or v is None:
        return v
    if col == "agenda" and isinstance(v, list):
        # Supabase may return equivalent instants with an offset while our
        # canonical writer uses UTC Z. Compare agenda JSON semantically.
        normalized = []
        for item in v:
            if not isinstance(item, dict):
                return _Unknown()
            copy = dict(item)
            for key in ("at", "until"):
                if copy.get(key):
                    try:
                        stamp = str(copy[key]).replace("Z", "+00:00")
                        dt = datetime.fromisoformat(stamp)
                        if dt.tzinfo is None:
                            return _Unknown()
                        copy[key] = dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    except Exception:
                        return _Unknown()
            normalized.append(copy)
        return sorted(normalized, key=lambda item: (item.get("at", ""), item.get("id", "")))
    if isinstance(v, float):
        # READ BACK AT 15 SIGNIFICANT DIGITS: PostgREST answers float8 as '%.15g'
        # (47.70713352786287 -> 47.7071335278629), so a 17-digit source
        # coordinate never equalled what is stored and was rewritten on every
        # compare. Measured on the stores against the logs' blame, exactly:
        # facility hours 21 lat / 21 lon of 434 every day (16 digits would give
        # 20); ics 2026-10-21 352 lon / 2 lat, re-blamed seconds after the
        # checkpoint had written them; civic 10-21 35,166 lon / 14,034 lat of
        # its 43,685 / 23,099 (bibliocommons' API centrePoints). Lossless: a
        # move below ~5e-13 degrees (1e-8 m) is all this can miss; 1e-7 (1 cm)
        # is still written. NaN stays unequal to itself, so it is written.
        return float(f"{v:.15g}")
    if isinstance(v, int):
        # NOT through %.15g: an int is exact to 2^53 as a float, and a future
        # bigint column must not be compared at 15 digits. Only lat/lon are
        # numbers in to_row today; a stored 47 still equals our 47.0.
        return float(v)                      # 47.6 and 47.60000 arrive both ways
    if isinstance(v, (list, dict, str)):
        return v                             # jsonb/text[]/text compare structurally
    return _Unknown()


def _compact_always(rh):
    """{"tz": X} for exactly {"tz": X, "days": a week of always}; else rh as is."""
    if (isinstance(rh, dict) and set(rh) == {"tz", "days"}
            and _always_week(rh["days"])):
        return {"tz": rh["tz"]}
    return rh


def _norm_rh(want: Dict[str, Any], row: Dict[str, Any]):
    """(want, row), with a PIN's all-week days folded to the zone on both sides.

    A STORED PIN IS NOT REWRITTEN ONLY TO COMPACT IT. _recurring_hours writes an
    always-open pin as {"tz"} alone, and ~544k pins are stored, most with the
    full week. Without this every one of those differs the next time
    osm_amenities visits it: a non-HOT UPDATE each (0156's and 0235's
    partial-index predicates name recurring_hours: 0 of 10,000 HOT, measured on
    PG16) in a Sunday window already close to the daily run that fails with
    57014. They compact the next
    time something else about them changes; every new pin is inserted compact.
    ONLY WHEN BOTH SIDES ARE PINS, so it fails toward writing: a listing stored
    without its days (only a bug could do that) is never taken for equal, a row
    changing shape is still written, and a tz or any other days still differ.
    Diagnostics and the column loop are untouched — this only swaps two values."""
    if want.get("pin_only") is not True or row.get("pin_only") is not True:
        return want, row
    if "recurring_hours" not in want or "recurring_hours" not in row:
        return want, row                     # a column the server omits stays changed
    a, b = want["recurring_hours"], row["recurring_hours"]
    ca, cb = _compact_always(a), _compact_always(b)
    if ca is a and cb is b:
        return want, row
    return dict(want, recurring_hours=ca), dict(row, recurring_hours=cb)


# LINES to_row NO LONGER WRITES, as rows stored before 2026-10-27 still carry
# them. The 🔎 search line between "Tickets / info:" and anything after it:
_SHOW_LINE_RX = re.compile(r"\n\n\U0001F50E More on this show: \S+(?=\n\n|$)")
# ...and collapse_weekly_series' opener as it was from 2026-08-28 (a62db3c),
# behind the "⚠️ Not on …" line cancellations() may put first. Spelled here,
# not imported, because the sync loads no adapter; test_ingest_openactive.py
# runs the real adapter through to_row against both spellings.
_OLD_WEEKLY_RX = re.compile(
    r"(?:\u26a0[^\n]*\n\n)?(\U0001F501 Runs weekly — (\d+) sessions scheduled over the next "
    r"few (?:weeks|months), on (\d) days? a week\.)")


def _old_weekly_line(n: int, d: int) -> str:
    """Byte for byte what the adapter wrote for n sessions on d days a week."""
    return (f"\U0001F501 Runs weekly — {n} sessions scheduled over the next "
            f"{'few months' if n > 8 else 'few weeks'}, on {d} day{'s' if d != 1 else ''} a week.")


def _weekly_line(d: int) -> str:
    """What it writes now: the pattern's day count, which moves only with the pattern."""
    return f"\U0001F501 Runs weekly — on {d} day{'s' if d != 1 else ''} a week."


def _retired_lines(want: Dict[str, Any], row: Dict[str, Any]) -> Dict[str, Any]:
    """row, with the STORED description read as if written by today's to_row
    wherever the only difference is a line it has stopped writing.

    NEITHER RETIREMENT MAY COST A REWRITE. ~78k OpenActive rows carry the 🔎
    line and ~66k standing rows the old weekly opener, every one compared daily
    (needs_detail_sync), on an instance whose daily run was already failing
    with 57014. Each rewrite would be non-HOT (description feeds
    events_link_domain_idx and events_link_regdomain_idx). So they adopt the
    new text only when written for another reason, and everything else still
    fails toward writing — PAIRWISE, never in _norm_cmp, which sees one value
    and would strip unconditionally:

      - the 🔎 line goes only when OUR description has no 🔎 at all, so a row
        that keeps the line (Ticketmaster) compares it exactly. On a DATED row
        the search is a function of venue and date, which other columns
        already compare. On a STANDING row only while the stored search ends
        with our soonest occurrence's date: once that occurrence passes the
        row is written as it is today, once, and never again for this line.
      - the old opener reads as the new one only when it is exactly what the
        old adapter wrote for its own count (bucket and plural included), and
        with the SAME day count; a different count of days is written.

    Whatever remains, the remainder included, is compared exactly as before."""
    v, ours = row.get("description"), want.get("description")
    if not (isinstance(v, str) and isinstance(ours, str)):
        return row
    new = v
    m = _OLD_WEEKLY_RX.match(new)
    if m and m.group(1) == _old_weekly_line(int(m.group(2)), int(m.group(3))):
        new = new[:m.start(1)] + _weekly_line(int(m.group(3))) + new[m.end(1):]
    if "\U0001F50E" not in ours and "\U0001F50E" in new:
        s = _SHOW_LINE_RX.search(new)
        if s:
            day = str(want.get("starts_at") or "")[:10]
            if not want.get("recurring_hours") or (day and s.group(0).endswith("%20" + day)):
                new = new[:s.start()] + new[s.end():]
    return row if new == v else dict(row, description=new)


def unchanged_ids(session, url: str, key: str, rows: List[Dict[str, Any]]):
    """external_ids whose stored row already equals what we are about to write.

    The comparison is driven by OUR row's own keys, never by a hand-kept list:
    add a column to to_row and it is compared from that moment, and a column the
    server does not return reads as changed. A list would be one more pair of
    things that must agree, which is how the 🔎 Google link reached every
    drinking fountain past a check that passed."""
    if not rows:
        return set()
    cols = sorted({c for r in rows for c in r})
    mine = {r["external_id"]: r for r in rows if r.get("external_id")}
    select = ",".join(cols)
    base = url.rstrip("/") + "/rest/v1/events"
    hdr = {"apikey": key, "Authorization": f"Bearer {key}"}
    # WHICH column made each row differ, so a column that differs on EVERY row
    # can be named rather than merely obeyed. See the warning below.
    blamed: Dict[str, int] = {}
    compared = 0
    past15 = 0                               # skipped, but unequal as plain floats
    retired = 0                              # skipped, but for a line to_row retired
    same = set()
    # Fit comparisons in the same bounded requests as ownership checks.
    # Include the actual projection length, which grows with the row schema.
    prefix = f"{base}?external_source=eq.mapsee&select={urllib.parse.quote(select)}&external_id=in.("
    for chunk in _lookup_chunks(mine, len(prefix) + 1):
        q = ",".join(json.dumps(c, ensure_ascii=False) for c in chunk)
        endpoint = prefix + urllib.parse.quote(q, safe="") + ")"
        try:
            r = session.get(endpoint, headers=hdr, timeout=60)
            if r.status_code not in (200, 206):
                continue                     # a refusal means write, not skip
            stored = r.json()
        except Exception:
            continue
        if not isinstance(stored, list):
            continue
        for row in stored:
            eid = row.get("external_id")
            want = mine.get(eid)
            if not want:
                continue
            # A kept row's "Also on" line is the collapser's, not to_row's: the
            # row we write carries the stored one, compared or rewritten alike.
            carry_also_on(want, row)
            compared += 1
            ours, theirs = _norm_rh(want, row)
            if ours.get("catalog_source_url") and not theirs.get("catalog_source_url"):
                # Read the same legacy ticket marker as the database. An
                # identical source link alone does not require a row rewrite.
                legacy = re.search(r"^Tickets / info: (https?://\S+)[ \t\r]*$",
                                   theirs.get("description") or "", re.M)
                if legacy and legacy[1] == ours["catalog_source_url"]:
                    theirs = dict(theirs, catalog_source_url=legacy[1])
            read_as = _retired_lines(ours, theirs)
            skip = skip_cols(ours, read_as)
            diff = [c for c in ours if c not in skip
                    and (c not in read_as or _norm_cmp(c, ours[c]) != _norm_cmp(c, read_as[c]))]
            if not diff:
                same.add(eid)
                if read_as is not theirs:
                    retired += 1
                # WHAT THE 15-DIGIT READ-BACK SAVED, counted rather than inferred:
                # OpenActive's daily ~11.6-12.2k lat/lon blame fits this bug and
                # also a standing row's representative occurrence shifting, and
                # no artifact can tell them apart. CPU only, no extra request.
                if any(isinstance(ours[c], (int, float)) and not isinstance(ours[c], bool)
                       and isinstance(theirs.get(c), (int, float)) and not isinstance(theirs[c], bool)
                       and float(ours[c]) != float(theirs[c]) for c in ours):
                    past15 += 1
            for c in diff:
                blamed[c] = blamed.get(c, 0) + 1
    # A COLUMN DERIVED FROM THE CLOCK RATHER THAN FROM THE SOURCE UNDOES ALL OF
    # THIS WITH ONE LINE IN ANOTHER FILE, AND THE LOG WOULD READ AS A BUSY WEEK.
    # Add `"last_seen_at": now()` to to_row — the obvious way to make "gone from
    # the feed" detectable, and a thing this repo has already written down as
    # wanting — and every row differs from what is stored on every run, for ever.
    # The filter then skips nothing and reports "all N rows differ", which is
    # exactly what a genuine refresh of a changed catalogue looks like.
    # So: a column that differs on essentially EVERY row is not an edit anybody
    # made, it is a clock, and it is named. Same rule as reading PostgREST's own
    # message out of a PGRST204 instead of guessing which column is missing.
    # ALWAYS NAME THE TOP THREE, not only past 99%. The 2026-09-09 Wednesday
    # refresh rewrote 76,946 of the 221,000 rows it compared, 95% of them from
    # two adapters (OpenActive 46,798 of 63,228; Meetup 16,258 + 10,075), and
    # the warning below stayed silent because no single column reached 99% of
    # a sync — so nothing said WHICH columns made those rows differ.
    # Diagnostics only: what is compared is unchanged.
    if blamed:
        top = sorted(blamed.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        print(f"Skip-unchanged: {compared - len(same)} of {compared} stored rows differ; "
              f"most-blamed columns: " + ", ".join(f"{c} {n}" for c, n in top), flush=True)
    if past15:
        print(f"Skip-unchanged: {past15} row(s) differed only past the 15th significant digit "
              f"(float8 read-back) and were not rewritten.", flush=True)
    # HOW MANY STILL CARRY A RETIRED LINE, so the transition can be watched
    # draining instead of assumed: OpenActive's should fall week on week as its
    # standing rows roll and are written for their own reasons.
    if retired:
        print(f"Skip-unchanged: {retired} row(s) differed only by a line to_row no longer writes "
              f"(\U0001F50E search, weekly session count) and were not rewritten.", flush=True)
    if compared >= 50:
        for col, n in sorted(blamed.items(), key=lambda kv: -kv[1]):
            if n >= compared * 0.99 and col not in _TS_COLS:
                print(f"::warning::skip-unchanged: `{col}` differs on {n} of {compared} rows, "
                      f"so nothing can ever be skipped. A column whose value comes from the "
                      f"CLOCK rather than from the source must not be compared — see "
                      f"unchanged_ids in mapsee_supabase_sync.py.")
                break
    return same


def load_blocklist(session, url: str, key: str):
    """The moderation terms, so we can drop blocked content BEFORE sending it — mirrors
    public.is_clean so those events never hit the slow per-row 'content_blocked' retry."""
    try:
        r = session.get(url.rstrip("/") + "/rest/v1/moderation_terms?select=term",
                        headers={"apikey": key, "Authorization": f"Bearer {key}"}, timeout=30)
        if r.status_code == 200:
            return [row["term"].lower() for row in r.json() if row.get("term")]
    except Exception:
        pass
    return []


def is_clean(text: str, terms) -> bool:
    """Local mirror of public.is_clean: lower-case, common leet swaps, word-boundary match."""
    if not text:
        return True
    norm = text.lower().translate(_LEET)
    return not any(re.search(r"\b" + re.escape(t) + r"\b", norm) for t in terms)



class RefreshProgress:
    """Completed refresh work, never cached permission to write a row.

    A checkpoint killed after its first batches can skip those same normalized
    values on retry. Changed values and every unfinished row still pass a fresh
    ownership read. A partial cycle can survive later weekly snapshots; finished
    cycles reset so the next full refresh checks the database again.
    """
    def __init__(self, path, scope, rows):
        self.path, self.scope = path, scope
        self.hashes = {r['external_id']: hashlib.sha256(json.dumps(
            r, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()
            for r in rows}
        self.done = {}
        try:
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
            if data.get('version') == 1 and data.get('scope') == scope and isinstance(data.get('done'), dict):
                self.done = {eid: digest for eid, digest in data['done'].items()
                             if self.hashes.get(eid) == digest}
        except (OSError, ValueError, TypeError, AttributeError):
            pass                         # unusable progress only causes fresh reads

    def pending(self, rows):
        return [r for r in rows if self.done.get(r['external_id']) != self.hashes[r['external_id']]]

    def save(self):
        tmp = self.path + '.tmp'
        try:
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump({'version': 1, 'scope': self.scope, 'done': self.done}, f,
                          ensure_ascii=False, separators=(',', ':'))
            os.replace(tmp, self.path)
        except OSError as error:
            print(f'::warning::Refresh progress was not saved ({type(error).__name__}); '
                  'unfinished work will be read again.', flush=True)

    def settled(self, rows, excluded=()):
        for row in rows:
            eid = row['external_id']
            if eid not in excluded:
                self.done[eid] = self.hashes[eid]
        self.save()

    def complete(self):
        self.done.clear()
        self.save()


def _refresh_process(pid: int) -> bool:
    """A live process that is this script (its /proc command line says so). No
    /proc (macOS, Windows): unknown, which is read as no."""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as fh:
            return b"mapsee_supabase_sync" in fh.read()
    except OSError:
        return False


def take_over_refresh(progress_path: str, wait_seconds: float = 15.0) -> Optional[int]:
    """ONE REFRESH PER PROGRESS FILE. Returns the pid it stopped, or None.

    A step the runner cancels at timeout-minutes leaves its python running
    (see --refresh-max-seconds in main's batch loop for the two Wednesdays
    that showed it). Two refreshes on one progress file write the same rows
    twice, race each other's os.replace (four "not saved (FileNotFoundError)"
    warnings on 2026-11-18), and the first to finish resets the file under the
    other. So a refresh records its pid beside the progress file, and the next
    one stops whoever is still there before it builds anything. Only a process
    whose command line is this script is ever signalled: a recycled pid is
    somebody else's. Stopping it mid-batch costs nothing: progress is written
    whole after each batch, and an upsert is idempotent."""
    import signal
    pid_path = progress_path + ".pid"
    stopped = None
    try:
        with open(pid_path, encoding="utf-8") as fh:
            old = int(fh.read().strip())
    except (OSError, ValueError):
        old = None
    if old and old != os.getpid() and _refresh_process(old):
        try:
            os.kill(old, signal.SIGTERM)
            deadline = time.monotonic() + wait_seconds
            while _refresh_process(old) and time.monotonic() < deadline:
                time.sleep(0.2)
            if _refresh_process(old):
                os.kill(old, signal.SIGKILL)
            stopped = old
            print(f"::warning::Refresh: stopped an earlier refresh still running on "
                  f"{progress_path} (pid {old}); it outlived its step.", flush=True)
        except OSError:
            pass                                      # gone between the read and the signal
    try:
        with open(pid_path, "w", encoding="utf-8") as fh:
            fh.write(str(os.getpid()))
    except OSError:
        pass                                          # no pid file only means no takeover next time
    return stopped


def main() -> None:
    ap = argparse.ArgumentParser(description="Upsert aggregated events into Mapsee's Supabase.")
    ap.add_argument("--store", default="mapsee_events.json")
    ap.add_argument("--dry-run", action="store_true", help="Print rows that WOULD be upserted; send nothing.")
    ap.add_argument("--only-new", action="store_true",
                    help="Skip events already in Supabase — upsert only new ones (much faster steady-state).")
    ap.add_argument("--new-retention-days", type=int, metavar="DAYS",
                    help="Skip missing dated events that already qualify for cleanup. "
                         "Use with persistent stores. Stored corrections and cancellations still run.")
    ap.add_argument("--skip-unchanged", action="store_true",
                    help="Read each row back first and send only the ones that DIFFER. For an "
                         "adapter that must rewrite (every column derived from an upstream people "
                         "edit) but whose rows rarely change. No-op under --only-new, where every "
                         "row is new by construction.")
    ap.add_argument("--retire-absent", action="store_true",
                    help="Cancel + hide a session a source read WHOLE this run (EventStore."
                         "mark_complete) no longer lists, against --manifest's last complete read. "
                         "Tombstones in the store are applied in every run, with or without this.")
    ap.add_argument("--manifest", default=None,
                    help="The per-source fingerprint manifest --retire-absent compares with and "
                         "rewrites after a successful sync (kept in the Actions cache).")
    ap.add_argument("--state-cache", default=None, metavar="PATH",
                    help="The import-state values this store's last runs READ (kept in the Actions "
                         "cache): an --only-new run reads only the fingerprints it must (see "
                         "state_cache_must_read) and rewrites it after the cancellations. Without "
                         "--only-new every id is read and the file is rebuilt from that read. "
                         "--dry-run never opens it.")
    ap.add_argument("--refresh-batch-size", type=int, default=0, metavar="ROWS",
                    help="On full refreshes, check ownership, compare and write this many rows "
                         "before reading the next batch. Requires --refresh-progress.")
    ap.add_argument("--refresh-progress", metavar="PATH",
                    help="Settled normalized rows in an unfinished refresh; retries read only "
                         "unfinished/changed rows. Ignored under --only-new and --dry-run.")
    ap.add_argument("--refresh-max-seconds", type=float, default=0, metavar="SECONDS",
                    help="Start no new refresh batch once the run is this old; the rest stay "
                         "unfinished in --refresh-progress and the run exits non-zero. Set it "
                         "under the step's timeout-minutes: a step the runner cancels leaves "
                         "this process running. Requires --refresh-batch-size.")
    a = ap.parse_args()
    if a.refresh_batch_size < 0 or bool(a.refresh_batch_size) != bool(a.refresh_progress):
        ap.error("--refresh-batch-size must be positive and paired with --refresh-progress")
    if a.refresh_max_seconds < 0 or (a.refresh_max_seconds and not a.refresh_batch_size):
        ap.error("--refresh-max-seconds must be positive and needs --refresh-batch-size")
    if a.new_retention_days is not None and a.new_retention_days < 1:
        ap.error("--new-retention-days must be positive")
    if a.retire_absent and not a.manifest:
        raise SystemExit("--retire-absent needs --manifest PATH: absence is measured against the "
                         "last complete read, and without one there is nothing to compare.")

    # Fail LOUDLY on a missing host profile. The old default was the literal
    # placeholder "<MAPSEE_HOST_PROFILE_ID>", which is not a UUID, so a workflow
    # that forgot the secret did all of its fetching and geocoding and then had
    # every insert rejected by Postgres — the error naming a column, not the
    # missing variable. That is exactly what happened to the first OSM takeaway
    # run. --dry-run still works without it, because it never inserts.
    host_id = os.environ.get("MAPSEE_HOST_PROFILE_ID", "").strip()
    if not host_id and not a.dry_run:
        # raise, not return: main() is invoked as a bare `main()` at the bottom
        # of this file, so a returned exit code is discarded and the job goes
        # GREEN having printed an error nobody reads. A guard that does not fail
        # the build is decoration.
        raise SystemExit("MAPSEE_HOST_PROFILE_ID is not set — it is the profile imported "
                         "events are created_by, and without it every insert is rejected.")

    # All sync phases consume the same adapter snapshot. Reading it once avoids
    # two extra full-file byte scans (legacy/cancellation probes) and any extra
    # JSON parses when those optional metadata keys are present.
    try:
        with open(a.store, encoding="utf-8") as snapshot:
            store_data = json.load(snapshot)
    except Exception:
        # Keep the existing phase-specific error behavior: the metadata probes
        # are best-effort, while build_rows remains the point that reports a
        # missing or malformed event store.
        store_data = None

    if a.dry_run:
        if a.new_retention_days is not None:
            print("Offline preview includes expired candidates because their database state is unknown.")
        rows = build_rows(a.store, host_id, store_data=store_data)  # preview: skip geocoding (no network)
        print(f"Prepared {len(rows)} event rows from {a.store}.")
        for row in rows[:3]:
            print(json.dumps(row, ensure_ascii=False, indent=1))
        inputs = cancellation_inputs(a.store, store_data=store_data)
        del store_data
        previous = load_manifest(a.manifest) if a.retire_absent else None
        absent, lines, warnings = absent_fingerprints(previous, inputs)
        succ = absent_successors(previous, inputs, absent)
        targets = cancellation_targets(inputs, {fp: u for fp, u in absent.items() if fp not in succ})
        print(f"Cancellations: {len(inputs['tombstones'])} tombstone(s), {len(absent)} absent "
              f"session(s), {len(succ)} of them listed again under a new key (would MOVE, if stored "
              f"and unclaimed) -> {len(targets)} row(s) would be cancelled if present and unclaimed"
              + (f": {_tally(targets, targets)}" if targets else "") + ".")
        for line in lines + warnings:
            print(line)
        print(f"... {len(rows)} rows total. Dry run — nothing sent to Supabase.")
        return

    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not (url and key):
        sys.exit("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (server-side secrets).")
    if host_id == "<MAPSEE_HOST_PROFILE_ID>":
        sys.exit("Set MAPSEE_HOST_PROFILE_ID to the aggregator's profiles.id (used as created_by).")

    import requests, time                             # batch-geocode venue addresses (TM coords imprecise)
    run_started = time.monotonic()                    # --refresh-max-seconds counts from here
    if a.refresh_batch_size and not a.only_new:
        take_over_refresh(a.refresh_progress)         # before the build: it must not finish under us
    geo = requests.Session()
    geo.headers.update({"User-Agent": "MapseeAggregator/1.0 (+https://mapsee.me; events@mapsee.me)"})
    # A database that is not answering is waited out, within a budget, before
    # the first read: hours of import must not be lost to a two-minute retry.
    wait_for_database(geo, url, key)

    # Never touch CLAIMED imports (a real user owns them now) — in EITHER mode,
    # so a full refresh can't clobber a claimer's edits and only-new stays correct.
    # ONE read supplies both guards, and it FAILS CLOSED: no write follows it.
    state = None
    detail: Dict[str, Dict[str, Any]] = {}            # STATE_FIELDS per stored row
    daily = set()                                     # stored rows an --only-new run still writes
    now = datetime.now(timezone.utc)
    # THE STATE CACHE (see state_cache_must_read): decided from only under
    # --only-new; any other run reads every id and rebuilds it from that read.
    asked: set = set()                                # every id a state read asked about
    cache_rows: Optional[Dict[str, list]] = None
    cache_store = f"{os.path.basename(a.store)}|{os.path.basename(a.state_cache or '')}"
    if a.state_cache and a.only_new:
        cache_rows, why = load_state_cache(a.state_cache, cache_store)
        print(f"State cache: {why}" + ("." if cache_rows is not None else
                                       "; every id is read and the cache is built from that read."),
              flush=True)
    elif a.state_cache and a.refresh_batch_size:
        # Carry forward prior read values for rows a completed refresh batch
        # skips. They never authorize writes: every pending batch reads fresh.
        cache_rows, why = load_state_cache(a.state_cache, cache_store)
        print(f"State cache: {why}; carry-forward only during a resumable refresh "
              "(every unfinished row is freshly read).", flush=True)
    elif a.state_cache:
        print(f"State cache: not read (no --only-new: every id is read); {a.state_cache} is "
              f"rebuilt from this run's read.", flush=True)

    def read_state(ids):
        asked.update(ids)
        t0 = time.monotonic()
        try:
            try:
                got = fetch_import_state(geo, url, key, ids, fields=STATE_FIELDS + ID_FIELD, detail=detail)
            except StateColumnMissing:
                # A column the database has not got YET costs the daily time
                # changes and un-cancels, never the night (test_sync_unknown_column's
                # rule). Ownership is read again, plainly, and still fails closed.
                print("::warning::Import state: a time/cancellation column is missing from "
                      "events; reading ownership only (no time changes, no un-cancel).", flush=True)
                detail.clear()
                got = fetch_import_state(geo, url, key, ids)
        except RuntimeError as error:
            raise SystemExit(str(error)) from None
        print(f"Import state: {len(got)} of {len(set(ids))} id(s) already in Supabase, "
              f"read in {time.monotonic() - t0:.1f}s.", flush=True)
        return got

    # BEFORE ANYTHING READS EXISTENCE: a row still filed under a legacy
    # fingerprint moves to its new one first, or --only-new would call the clean
    # record new and insert it beside the garbled row. See rekey_legacy.
    pairs = legacy_pairs(a.store, store_data=store_data)
    localist_pairs = {fp: pairs.pop(fp) for fp in list(pairs) if fp.startswith(LOCALIST_FINGERPRINT_PREFIX)}
    moved, held = rekey_legacy(geo, url, key, pairs)
    if localist_pairs:
        adopted, deferred = adopt_localist_ids(geo, url, key, store_data["events"], localist_pairs)
        moved |= adopted
        held |= deferred
    # Absence is read off the store and the manifest, so it is known now; a gone
    # session that is only renamed or re-timed moves to its new key here, before
    # the upsert would insert it beside the old row (see absent_successors).
    inputs = cancellation_inputs(a.store, store_data=store_data)
    previous = load_manifest(a.manifest) if a.manifest else None
    absent, absent_lines, absent_warnings = (absent_fingerprints(previous, inputs, now)
                                             if a.retire_absent else ({}, [], []))
    successors = absent_successors(previous, inputs, absent)
    try:
        moved_on, gone_moved = rekey_absent(geo, url, key, successors)
    except Exception as error:                        # noqa: BLE001 - it runs BEFORE the upsert
        print(f"::warning::Absence re-key failed ({type(error).__name__}); gone sessions are "
              f"treated as gone, as before.", flush=True)
        moved_on, gone_moved = set(), set()
    moved |= moved_on
    absent = {fp: unit for fp, unit in absent.items() if fp not in gone_moved}

    def keep_new(recs):
        # --only-new: read the state on the STORE's fingerprints (to_row's
        # external_id) and drop what exists BEFORE build_rows enriches,
        # geocodes and builds it. See build_rows for the 2026-09-12 numbers.
        # A STORED row is kept too when a daily run has something to say about
        # it: an exact-detail refresh (needs_detail_sync), a TIME CHANGE (same
        # fingerprint, new starts_at/ends_at: a class moved from 10:00 to 11:00
        # used to wait for Wednesday), or a row we CANCELLED that is listed live
        # again. All three are read off the state above, so this adds no request.
        # With a state cache, only the records it cannot answer for are read
        # (state_cache_must_read), plus today's sample; the rest are the stored,
        # unchanged rows this loop skips anyway, and are dropped unread.
        nonlocal state, cache_rows
        loop, skipped, sampled = recs, [], []
        if cache_rows is not None:
            loop = []
            for r in recs:
                entry = cache_rows.get(r["fingerprint"])
                if state_cache_must_read(r, entry, now, moved, held):
                    loop.append(r)
                elif state_cache_sampled(r["fingerprint"], now):
                    loop.append(r)
                    sampled.append(r)
                else:
                    skipped.append(r)
        state = read_state([r["fingerprint"] for r in loop])
        if cache_rows is not None:
            differ = sum(1 for r in sampled if state_cache_differs(
                cache_rows[r["fingerprint"]], state.get(r["fingerprint"]), detail.get(r["fingerprint"])))
            # ...and of those, the ones today's loop writes: what a skip would have cost.
            missed = sum(1 for r in sampled if keep_reason(r, state, detail, moved, held, now))
            print(f"State cache: {len(skipped)} of {len(recs)} stored row(s) skipped unread (read in "
                  f"the last {STATE_CACHE_TTL.days} days; nothing they would be written for has "
                  f"changed); {len(loop) - len(sampled)} read as they must be, and a sample of "
                  f"{len(sampled)}: {differ} of {len(sampled)} sampled rows differ from the cache, "
                  f"{missed} of them written today.", flush=True)
            if sampled and differ / len(sampled) > STATE_CACHE_DRIFT_MAX:
                print(f"::warning::State cache: {differ} of {len(sampled)} sampled rows differ from "
                      f"what it holds (more than {STATE_CACHE_DRIFT_MAX:.0%}); every id is read this "
                      f"run and the cache is rebuilt from that read.", flush=True)
                state.update(read_state([r["fingerprint"] for r in skipped]))
                loop, cache_rows = recs, None
        fresh, n_time, n_back = [], 0, 0
        for r in loop:
            why = keep_reason(r, state, detail, moved, held, now)
            if why:
                fresh.append(r)
                n_back += why == "back"
                n_time += why == "time"
        daily.update(r["fingerprint"] for r in fresh if r["fingerprint"] in state)
        n_claimed = sum(1 for is_claimed in state.values() if is_claimed)
        print(f"Only-new: {len(fresh)} of {len(recs)} need sync ({len(state)} from this batch "
              f"already in Supabase, {n_claimed} of them claimed; {n_time} stored row(s) with a "
              f"new time and {n_back} cancelled row(s) listed again are kept), dropped before "
              f"geocoding.", flush=True)
        return fresh

    census_held: set = set()
    rows = build_rows(a.store, host_id, geo, keep=keep_new if a.only_new else None,
                      store_data=store_data, census_cache=CENSUS_CACHE_PATH, census_held=census_held)
    del store_data  # release the full source snapshot before the remaining DB work
    if held:
        rows = [r for r in rows if r["external_id"] not in held]
    print(f"Prepared {len(rows)} event rows from {a.store}.")
    progress = None
    if a.refresh_batch_size and not a.only_new:
        scope = [url.rstrip('/'), host_id, os.path.basename(a.store)]
        progress = RefreshProgress(a.refresh_progress, scope, rows)
        total = len(rows)
        rows = progress.pending(rows)
        print(f"Refresh progress: {total - len(rows)} of {total} normalized rows already "
              f"settled; {len(rows)} unfinished or changed, freshly checked in batches of "
              f"{a.refresh_batch_size}.", flush=True)
        state = {}
    elif state is None:                              # ordinary refresh: existing behavior
        state = read_state([r["external_id"] for r in rows])

    blocklist = None
    copy_snapshot = {} if progress else None

    def sync_batch(rows):
        nonlocal blocklist
        # A STORED row at an address Census has never answered, whose chunk failed,
        # may hold Census's pin from an earlier run: it is not written this run
        # (batch_geocode's hold, CENSUS_HOLD_HOURS at most). A NEW row has no pin to
        # keep, and a moved one must be written: both go on the source's pin, so a
        # failed chunk no longer keeps that day's new events off the map.
        if census_held:
            at = {r["external_id"] for r in rows if r["external_id"] in census_held}
            wait = {eid for eid in at if eid in state and eid not in moved}
            if wait:
                rows = [r for r in rows if r["external_id"] not in wait]
            print(f"Census hold: {len(wait)} stored row(s) held back; {len(at) - len(wait)} new or "
                  f"moved row(s) written on their source's pin.", flush=True)

        claimed = {eid for eid, is_claimed in state.items() if is_claimed}
        if claimed:
            before = len(rows)
            rows = [r for r in rows if r["external_id"] not in claimed]
            if before != len(rows):
                print(f"Claimed-guard: skipped {before - len(rows)} claimed events.")

        if a.only_new:                                    # skip events already in the DB
            # A moved row still has to be rewritten, and so does every stored row
            # keep_new kept on purpose: this line used to drop those again, so the
            # daily exact-detail refresh never reached the table.
            existing = set(state) - moved - daily
            before = len(rows)
            rows = [r for r in rows if r["external_id"] not in existing]
            if before != len(rows):                       # already done in keep_new, normally
                print(f"Only-new: {len(rows)} of {before} are new ({len(existing)} from this batch already in Supabase).")

        if a.new_retention_days is not None:
            cutoff = now - timedelta(days=a.new_retention_days)
            before = len(rows)
            rows = [r for r in rows if not past_new_retention(r, state, cutoff)]
            print(f"Retention: skipped {before - len(rows)} missing events already outside "
                  f"the {a.new_retention_days}-day cleanup window.")

        if blocklist is None and rows:
            blocklist = load_blocklist(geo, url, key)
        terms = blocklist or []
        moderated: set = set()
        if terms:
            before = len(rows)
            offered = {r["external_id"] for r in rows}
            rows = [r for r in rows if all(is_clean(r.get(f) or "", terms)
                                           for f in ("title", "description", "place_name", "host_name"))]
            moderated = offered - {r["external_id"] for r in rows}
            print(f"Moderation pre-filter: dropped {before - len(rows)} of {before} rows.")

        # Before skip-unchanged, which drops an identical row from the WRITE but not
        # from the fact that the source lists it live today.
        relist = sorted(r["external_id"] for r in rows if import_cancelled(detail.get(r["external_id"]), now))

        # A ROW THE COLLAPSER KEPT carries the categories of the copies it hid
        # (merged_categories): without this a refresh writes the row back to its
        # own categories and the event drops out of the copies' doors until the
        # next dedupe pass, hours later. BEFORE skip-unchanged, so the comparison
        # sees the merged value and a kept row is not rewritten every day.
        if rows and progress:
            merged = merge_copy_categories(geo, url, key, rows, detail, now, snapshot=copy_snapshot)
        else:
            merged = merge_copy_categories(geo, url, key, rows, detail, now) if rows else 0
        if merged is None:
            print("::warning::Hidden copies' categories could not be read: kept rows are written with "
                  "their own; mapsee_dedupe_events' nightly pass restores the union.", flush=True)
        elif merged:
            print(f"Kept rows: {merged} carry the categories of the copies hidden behind them.", flush=True)

        # LAST, so nothing is read back for a row the filters above already dropped,
        # and only a STORED row is read back at all (rows_to_compare): a new row is
        # written whatever unchanged_ids would have said.
        stored = rows_to_compare(rows, state) if a.skip_unchanged else []
        if stored:
            same = unchanged_ids(geo, url, key, stored)
            fresh = len(rows) - len(stored)
            if same:
                before = len(rows)
                rows = [r for r in rows if r["external_id"] not in same]
                print(f"Skip-unchanged: {len(rows)} of {before} differ from what is stored "
                      f"({len(same)} identical, not rewritten; {fresh} new, not read back).")
            else:
                print(f"Skip-unchanged: all {len(stored)} stored rows differ from what is stored "
                      f"(or could not be read back — a refusal means write); {fresh} new, not read back.")

        sent = {r["external_id"] for r in rows}           # whatever the outcome: never kept in the cache
        t0 = time.monotonic()
        n, skipped, lost = upsert(rows, url, key)
        print(f"Upsert phase: {len(rows)} row(s) in {time.monotonic() - t0:.1f}s.", flush=True)
        # NOT NECESSARILY MODERATION. This used to assert the reason regardless of
        # the status code, and it sent me looking for a content filter that was
        # never involved: Tokyo's entire batch — all 114 rows — failed with
        # "503 upstream connect error" and was reported as blocked content, while a
        # handful elsewhere were 400s for an out-of-range timestamp. The per-row
        # reasons are printed above; point at those instead of inventing one.
        tail = f"; skipped {skipped} (see the per-row reasons above)" if skipped else ""
        tail += f"; LOST {lost} to an unanswering database" if lost else ""
        print(f"Upserted {n} events into Supabase as host {host_id}{tail}. "
              f"They will now appear in events_near / the Nearby map.")

        return sent, relist, moderated, n, skipped, lost

    batches = ([rows[i:i + a.refresh_batch_size] for i in range(0, len(rows), a.refresh_batch_size)]
               if progress else [rows])
    sent, relist, moderated = set(), [], set()
    n = skipped = lost = 0
    # A REFRESH THAT OUTLIVES ITS STEP IS NOT STOPPED BY IT. timeout-minutes
    # cancels the step, and this process went on: on 2026-11-18 the fallback
    # sync found 239,994 rows settled where the cancelled checkpoint's log ends
    # at 195,000, and on 2026-11-25 the checkpoint (54 of 66 batches logged at
    # its 20 minutes, 17.2 s a batch) finished the pass unseen, reset the
    # progress, and the fallback began again at "0 of 328092 settled" and was
    # cancelled at 59. So the run bounds itself: no new batch after
    # --refresh-max-seconds, the rest stay unfinished, and it exits non-zero so
    # the fallback still runs. The first batch always runs, or a slow build
    # would settle nothing forever.
    out_of_time = 0
    for batch_index, batch in enumerate(batches):
        if (progress and a.refresh_max_seconds and batch_index
                and time.monotonic() - run_started >= a.refresh_max_seconds):
            out_of_time = sum(len(rest) for rest in batches[batch_index:])
            print(f"::warning::Refresh stopped at its time budget ({a.refresh_max_seconds:.0f} s) "
                  f"after {batch_index} batch(es); {out_of_time} candidate(s) remain unfinished, "
                  "settled batches are kept.", flush=True)
            break
        if progress:
            state.update(read_state([r["external_id"] for r in batch]))
        batch_sent, batch_relist, batch_moderated, count, rejected, missing = sync_batch(batch)
        sent.update(batch_sent)
        relist.extend(batch_relist)
        moderated.update(batch_moderated)
        n += count
        skipped += rejected
        lost += missing
        if progress and not missing:
            # A relist still owes its final guarded lift; a Census hold still
            # owes a pin. Neither is settled merely because the upsert ran.
            progress.settled(batch, census_held | set(batch_relist))
        elif progress and missing:
            # upsert's outage breaker must also bound the enclosing refresh:
            # even after partial success, the next batch must not restart five
            # unanswered-batch retries. Defer conservatively after any loss.
            deferred = sum(len(rest) for rest in batches[batch_index + 1:])
            print(f"::warning::Refresh stopped after a batch with unwritten rows; {deferred} "
                  "further candidate(s) remain unfinished, with fresh ownership checks "
                  "required on retry.", flush=True)
            break

    # AFTER the upsert, so a failure here never costs the night's new rows, and
    # the rows a cancellation lifts are already current when they reappear.
    owed = 0
    if a.retire_absent and previous is None:
        print(f"Absence: no manifest at {a.manifest} (first run or an evicted cache); "
              f"nothing is cancelled for absence this run.", flush=True)
    for line in absent_lines + absent_warnings:
        print(line, flush=True)
    targets = cancellation_targets(inputs, absent)
    called_off = set(targets)                         # whether or not a PATCH lands: not kept
    owned = {eid: u for eid, u in owned_tombstones(inputs).items() if eid in targets}
    if owned:
        mine, unread = own_rows(geo, url, key, owned)
        owed += len(unread)
        targets = {eid: why for eid, why in targets.items() if eid not in owned or eid in mine}
        print(f"Own-only cancellations: {len(mine)} of {len(owned)} row(s) link to the listing its "
              f"platform called off; the rest are another source's row, or not stored"
              + (f"; {len(unread)} OWED (read failed)" if unread else "") + ".", flush=True)
    if targets:
        new, refreshed, failed = apply_cancellations(geo, url, key, targets, now)
        owed += len(failed)
        print(f"Cancelled + hid {len(new)} of {len(targets)} row(s) the source called off or "
              f"stopped listing" + (f" ({_tally(new, targets)})" if new else "")
              + f"; the rest are already cancelled, not in the table, claimed, or hidden for "
              f"another reason"
              + (f"; {len(failed)} OWED (request failed)" if failed else "") + ".", flush=True)
    # ONLY A SOURCE READ WHOLE THIS RUN MAY LIFT, and only a row it wrote live:
    # a session listed again, a centre reopened. That includes a read marked
    # whole for lifting only (mark_complete(absence=False): OpenActive, whose
    # weekly rows come back under the same key when a closure ends, and which
    # could otherwise never lift one). Two sources can share a
    # fingerprint (a venue's feed and a platform's copy); if one says cancelled
    # and another, read in passing, still lists it, the cancellation stands -
    # the owner's line is that nobody is sent to an event that is off. A row
    # tombstoned in this very store is never lifted by it either.
    complete_live = set().union(*inputs["units"].values()) if inputs["units"] else set()
    held_back = [eid for eid in relist if eid not in complete_live or eid in inputs["tombstones"]]
    relist = [eid for eid in relist if eid in complete_live and eid not in inputs["tombstones"]]
    if held_back:
        print(f"Un-cancel: {len(held_back)} cancelled row(s) listed live by a source not read whole "
              f"this run are left cancelled (only a complete read lifts).", flush=True)
    if relist:
        lifted, failed = lift_cancellations(geo, url, key, relist, now, detail)
        owed += len(failed)
        print(f"Un-cancelled {len(lifted)} of {len(relist)} row(s) listed live again by a source "
              f"read whole" + (f"; {len(failed)} OWED (request failed)" if failed else "") + ".",
              flush=True)
    if a.manifest and inputs["complete"] and not lost and not owed:
        kept = write_manifest(a.manifest, previous, inputs)
        print(f"Absence manifest: {kept} complete read(s) recorded in {a.manifest}.", flush=True)
    elif a.manifest and inputs["complete"]:
        print(f"Absence manifest NOT updated ({lost} row(s) lost, {owed} cancellation write(s) "
              f"owed): the last good baseline stays.", flush=True)
    # AFTER THE CANCELLATIONS AND LIFTS, so a row either touched is left out. A
    # run that dies before this line leaves the restored file as it was, which
    # holds nothing this run changed except what the next read finds changed
    # anyway (a time it wrote) or a delay toward hidden (a row it cancelled,
    # skipped until the TTL if it is listed again).
    if a.state_cache:
        evict = (sent | moderated | census_held | moved | held | called_off
                 | set(relist) | set(held_back) | set(successors) | set(successors.values()) | gone_moved
                 | {old for olds in pairs.values() for old in olds})
        rows_kept = next_state_cache(cache_rows, state, detail, asked, evict, now)
        if save_state_cache(a.state_cache, cache_store, rows_kept, now):
            print(f"State cache: {len(rows_kept)} row(s) saved to {a.state_cache}; "
                  f"{len(evict & asked)} read this run but written, held, re-keyed, cancelled or "
                  f"lifted are left out, to be read again.", flush=True)
    refresh_held = census_held & progress.hashes.keys() if progress else set()
    if progress and not lost and not owed and not refresh_held and not out_of_time:
        progress.complete()
        print("Refresh progress: this snapshot's full pass settled; the next full refresh "
              "starts a new cycle.", flush=True)
    elif progress and out_of_time:
        print(f"Refresh progress: {out_of_time} candidate(s) not reached inside the time budget; "
              "settled batches are kept for the next attempt.", flush=True)
    elif progress and refresh_held:
        print(f"Refresh progress: {len(refresh_held)} Census-held candidate(s) remain unfinished; "
              "settled batches are kept for the next full refresh.", flush=True)
    if owed:
        # A WARNING, NOT A FAILURE. Every owed write is derived again next run (a
        # tombstone is the publisher's word re-read, absence compares with the
        # baseline kept above, a relist is listed again), and an exit here
        # skipped the steps after it: in the Meetup and Ticketmaster jobs the
        # US-leg sync has no continue-on-error, so one 503 cost the day's
        # international sweep (review, 2026-10-06).
        print(f"::warning::{owed} cancellation write(s) never reached Supabase (after "
              f"{PATCH_TRIES} tries); the next run derives them again.", flush=True)
    # Same contract mapsee_indexnow settled on: a run that reported what it
    # could and a run that quietly wrote everything must not look the same. The
    # rows that DID land are already committed above — this only sets the exit
    # code, so the red tick means "some rows are still owed", not "nothing
    # happened". Skipped rows do NOT fail the run: Postgres rejecting a row is a
    # verdict, and re-running will not change it.
    if lost:
        sys.exit(f"{lost} row(s) never reached Supabase — unwritten, not rejected.")
    if out_of_time:
        # Non-zero ON PURPOSE: the ics fallback sync runs only when the
        # checkpoint's outcome is not success, and an unfinished refresh that
        # looked finished is the failure this budget exists to prevent.
        sys.exit(f"{out_of_time} refresh candidate(s) not reached inside the time budget — "
                 "unfinished, to be continued from the saved progress.")


if __name__ == "__main__":
    main()
