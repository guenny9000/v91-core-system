#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

Read-only RSS/Atom candidate fetcher for the V91 world/peace monitor.

Fetched items are UNREVIEWED CANDIDATES. This module does not classify events,
assign V91 categories/statuses, decide whether claims are true, or write files.
The existing controller.welt_friedens_monitor remains network-free.

Allowlisting is three-step: the host must be in ALLOWED_FEED_HOSTS, the
exact URL in ERLAUBTE_FEED_URLS, and the fetch config purpose must match
the registered purposes in ERLAUBTE_FEED_ZWECKE (purpose binding, 2026-12-16). Both reflect a read-only reachability check
(2026-12-14). BETREIBER_ZIELE_UNBESTAETIGT names endpoints that were checked
and NOT approved; they are refused before any network call.
"""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


# --- Allowlist after the read-only reachability check of 2026-12-14 ------
# Step 1: the host. Only hosts whose endpoint answered as XML on 2026-12-14.
# www.unep.org answered 404, www.iea.org sits behind an IP-recognition/login
# wall, www.dwd.de refuses automated access. All three were removed from the
# automatic allowlist; the gap is named in BETREIBER_ZIELE_UNBESTAETIGT.
ALLOWED_FEED_HOSTS = frozenset({
    "news.un.org",
    "www.fao.org",
    "www.who.int",
    "www.nasa.gov",
    "www.noaa.gov",
})

# Step 2: the exact URL. A host entry alone is not sufficient: the configured
# endpoint is the only endpoint. The value records the review stand of the
# reachability check, never a claim that an outlet is accurate, that a feed is
# licensed for reuse, or that a recurring service is running.
ERLAUBTE_FEED_URLS = {
    "https://news.un.org/feed/subscribe/en/news/all/rss.xml":
        "INHALT_GELESEN_2026_12_14",
    "https://www.who.int/rss-feeds/news-english.xml":
        "XML_ANTWORT_2026_12_14_INHALT_NICHT_GELESEN",
    "https://www.fao.org/feeds/fao-newsroom-rss":
        "XML_ANTWORT_2026_12_14_INHALT_NICHT_GELESEN",
    "https://www.nasa.gov/feed/":
        "XML_ANTWORT_2026_12_14_INHALT_NICHT_GELESEN",
    "https://www.noaa.gov/news-release/feed":
        "XML_ANTWORT_2026_12_14_INHALT_NICHT_GELESEN",
}

# Step 3 (2026-12-16): the purpose. Each allowlisted URL is bound to the
# operator-approved purposes recorded here; a fetch config must name one
# of them (fail-closed). REGISTRIERT != LEGITIMIERT: the entry covers
# read-only candidate retrieval for the registered purpose only.
ERLAUBTE_FEED_ZWECKE = {
    url: ("weltlage",) for url in ERLAUBTE_FEED_URLS
}

# Endpoints that were checked and NOT approved for automated fetching. They are
# recorded so the gap stays visible instead of being silently assumed. A fetch
# attempt is refused before any network call.
BETREIBER_ZIELE_UNBESTAETIGT = {
    "https://www.unep.org/rss.xml":
        "HTTP 404 am 2026-12-14, Katalogtreffer ohne Lieferung",
    "https://www.iea.org/news":
        "IP-Erkennung/Login, kein Feed-Endpunkt belegt, Betreiber-Zugang noetig",
    "https://www.dwd.de/DE/service/rss/rss_node.html":
        "automatisierter Zugriff verweigert, Nutzungsbedingungen Betreiber-Sache",
}

MAX_FEED_BYTES = 1_000_000
DEFAULT_TIMEOUT_SEC = 8
DEFAULT_MAX_ITEMS = 30
_USER_AGENT = "V91-ReadOnlyFeedCandidate/1.0"


class FeedReaderError(Exception):
    """Raised when a feed is malformed or violates the read-only contract."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not follow redirects: the configured endpoint is the only endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _validate_config(feed_cfg: dict) -> tuple[str, str, str]:
    if not isinstance(feed_cfg, dict):
        raise FeedReaderError("feed config must be an object")
    feed_id = feed_cfg.get("id")
    url = feed_cfg.get("url")
    category_hint = feed_cfg.get("kategorie")
    if not isinstance(feed_id, str) or not feed_id.strip():
        raise FeedReaderError("feed id missing")
    if not isinstance(category_hint, str) or not category_hint.strip():
        raise FeedReaderError("category hint missing")
    if not isinstance(url, str):
        raise FeedReaderError("feed URL missing")
    if any(ch.isspace() or ord(ch) < 0x20 for ch in url):
        raise FeedReaderError("feed URL contains whitespace/control characters")
    try:
        parsed = urllib.parse.urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise FeedReaderError("invalid feed URL") from exc
    if url in BETREIBER_ZIELE_UNBESTAETIGT:
        raise FeedReaderError(
            "feed URL is an operator target, not approved for automated "
            "fetch: " + BETREIBER_ZIELE_UNBESTAETIGT[url])
    if (parsed.scheme != "https" or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or port not in (None, 443)
            or parsed.hostname.lower() not in ALLOWED_FEED_HOSTS
            or parsed.fragment):
        raise FeedReaderError("feed URL not allowed (HTTPS allowlisted host required)")
    if url not in ERLAUBTE_FEED_URLS:
        raise FeedReaderError(
            "feed URL not in the reviewed exact-URL allowlist")
    zweck = feed_cfg.get("zweck")
    erlaubte_zwecke = ERLAUBTE_FEED_ZWECKE.get(url, ())
    if (not isinstance(zweck, str) or not zweck.strip()
            or zweck.strip() not in erlaubte_zwecke):
        raise FeedReaderError(
            "feed purpose not approved for this URL: " + repr(zweck))
    return feed_id.strip(), url, category_hint.strip()


def _text(parent: ET.Element, names: tuple[str, ...]) -> str:
    for name in names:
        node = parent.find(name)
        if node is not None and node.text and node.text.strip():
            return node.text.strip()
    return ""


def _parse_published(value: str) -> str:
    if not value:
        return ""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return ""
    if parsed.tzinfo is None:
        return ""
    return parsed.astimezone(timezone.utc).isoformat()


def _parse_items(payload: bytes, feed_id: str, source_url: str,
                 max_items: int) -> list[dict]:
    if not payload or len(payload) > MAX_FEED_BYTES:
        raise FeedReaderError("feed empty or exceeds size limit")
    upper = payload.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise FeedReaderError("DTD/entity declarations are not accepted")
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise FeedReaderError("invalid RSS/Atom XML") from exc

    raw_items: list[tuple[str, str, str]] = []
    # RSS 2.x
    for item in root.findall("./channel/item"):
        title = _text(item, ("title",))
        link = _text(item, ("link",))
        published = _text(item, ("pubDate", "published", "updated"))
        if title and link:
            raw_items.append((title, link, published))

    # Atom (namespace independent)
    if not raw_items:
        for entry in root.findall(".//{*}entry"):
            title = _text(entry, ("{*}title",))
            published = _text(entry, ("{*}published", "{*}updated"))
            link = ""
            for node in entry.findall("{*}link"):
                href = node.attrib.get("href", "").strip()
                rel = node.attrib.get("rel", "alternate")
                if href and rel == "alternate":
                    link = href
                    break
            if title and link:
                raw_items.append((title, link, published))

    items = []
    for title, link, published in raw_items[:max_items]:
        parsed_link = urllib.parse.urlsplit(link)
        if parsed_link.scheme != "https" or not parsed_link.hostname:
            continue
        canonical = title + "|" + link + "|" + published
        items.append({
            "feed_id": feed_id,
            "titel": title[:500],
            "link": link,
            "veroeffentlichungszeit_utc": _parse_published(published),
            "quell_feed": source_url,
            "sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            "status": "UNGEPRUEFTER_KANDIDAT",
        })
    return items


def fetch_verified_feed(feed_cfg: dict, timeout_sec: int = DEFAULT_TIMEOUT_SEC,
                        max_items: int = DEFAULT_MAX_ITEMS) -> dict:
    """Fetch one allowlisted HTTPS feed; 'verified' means transport/hash only."""
    feed_id, url, category_hint = _validate_config(feed_cfg)
    if not isinstance(timeout_sec, int) or not 1 <= timeout_sec <= 30:
        raise FeedReaderError("timeout must be between 1 and 30 seconds")
    if not isinstance(max_items, int) or not 1 <= max_items <= 100:
        raise FeedReaderError("max_items must be between 1 and 100")

    request = urllib.request.Request(
        url, headers={"User-Agent": _USER_AGENT, "Accept": "application/rss+xml, "
        "application/atom+xml, application/xml, text/xml"},
        method="GET",
    )
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=timeout_sec) as response:
            status = getattr(response, "status", 200)
            if status != 200:
                raise FeedReaderError("unexpected HTTP status")
            payload = response.read(MAX_FEED_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "feed_id": feed_id, "datenfeed": "NICHT_VERFUEGBAR",
            "echte_meldungen": "NICHT_GEPRUEFT", "anzahl": 0,
            "eintraege": [], "fehler": type(exc).__name__,
        }

    items = _parse_items(payload, feed_id, url, max_items)
    return {
        "feed_id": feed_id,
        "category_hint_ungeprueft": category_hint,
        "datenfeed": "VERFUEGBAR_READONLY",
        "echte_meldungen": "KANDIDATEN_NICHT_BEWERTET",
        "http_status": 200,
        "anzahl": len(items),
        "eintraege": items,
        "fehler": None,
    }


def collect_monitor_snapshot(feeds: list[dict] | None = None) -> dict:
    """Collect raw candidates only; never convert them into monitor verdicts."""
    if feeds is None:
        feeds = []
    if not isinstance(feeds, list):
        raise FeedReaderError("feeds must be a list")
    results = []
    for cfg in feeds:
        try:
            results.append(fetch_verified_feed(cfg))
        except FeedReaderError as exc:
            feed_id = cfg.get("id", "UNKNOWN") if isinstance(cfg, dict) else "UNKNOWN"
            results.append({
                "feed_id": feed_id,
                "datenfeed": "NICHT_VERFUEGBAR",
                "echte_meldungen": "NICHT_GEPRUEFT",
                "anzahl": 0, "eintraege": [],
                "fehler": str(exc),
            })
    active = sum(item["datenfeed"] == "VERFUEGBAR_READONLY" for item in results)
    candidates = [entry for item in results for entry in item["eintraege"]]
    return {
        "modus": "READ_ONLY_CANDIDATES",
        "zeitstempel_utc": datetime.now(timezone.utc).isoformat(),
        "datenfeed": "VERFUEGBAR_READONLY" if active else "NICHT_VERFUEGBAR",
        "echte_meldungen": "KANDIDATEN_NICHT_BEWERTET" if candidates else "NICHT_GEPRUEFT",
        "aktive_quellen": f"{active}/{len(results)}",
        "feeds": results,
        "kandidaten": candidates,
        "hinweis": "Transport und Hash geprueft; Inhalt, Ereignisdatum, Kategorie und Wirkung nicht bewertet.",
    }


if __name__ == "__main__":
    print(json.dumps(collect_monitor_snapshot(), ensure_ascii=True, sort_keys=True))
