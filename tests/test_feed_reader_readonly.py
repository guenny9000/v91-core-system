"""Pinned tests for the read-only feed candidate adapter."""
from __future__ import annotations

import hashlib
import urllib.error
from unittest.mock import patch

from controller import feed_reader_readonly as feed


RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Test</title><item>
<title>Humanitaerer Korridor vereinbart</title>
<link>https://news.un.org/story/1</link>
<pubDate>Sun, 13 Dec 2026 20:00:00 +0000</pubDate>
</item></channel></rss>"""


class DummyResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def read(self, size=-1):
        return self.payload[:size]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class DummyOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error

    def open(self, request, timeout):
        if self.error:
            raise self.error
        return self.response


def config(**overrides):
    value = {
        "id": "un_news",
        "url": "https://news.un.org/feed/subscribe/en/news/all/rss.xml",
        "kategorie": "FRIEDEN_HINT_NICHT_VERBINDLICH",
        "zweck": "weltlage",
    }
    value.update(overrides)
    return value


def test_online_feed_is_candidate_not_verified_claim():
    opener = DummyOpener(DummyResponse(RSS))
    with patch.object(feed.urllib.request, "build_opener", return_value=opener):
        result = feed.fetch_verified_feed(config())
    item = result["eintraege"][0]
    expected = hashlib.sha256(
        b"Humanitaerer Korridor vereinbart|https://news.un.org/story/1|"
        b"Sun, 13 Dec 2026 20:00:00 +0000"
    ).hexdigest()
    assert result["datenfeed"] == "VERFUEGBAR_READONLY"
    assert result["echte_meldungen"] == "KANDIDATEN_NICHT_BEWERTET"
    assert item["sha256"] == expected
    assert item["status"] == "UNGEPRUEFTER_KANDIDAT"
    assert "kategorie" not in item
    assert "pruefstatus" not in item
    assert "ereignis_datum" not in item


def test_offline_is_fail_closed_without_fabricated_items():
    opener = DummyOpener(error=urllib.error.URLError("offline"))
    with patch.object(feed.urllib.request, "build_opener", return_value=opener):
        result = feed.fetch_verified_feed(config())
    assert result["datenfeed"] == "NICHT_VERFUEGBAR"
    assert result["echte_meldungen"] == "NICHT_GEPRUEFT"
    assert result["eintraege"] == []
    assert result["fehler"] == "URLError"


def test_unapproved_or_plain_http_host_rejected_before_network():
    for url in ("http://news.un.org/feed.xml",
                "https://example.org/feed.xml",
                "https://user:pass@news.un.org/feed.xml",
                "https://news.un.org:444/feed.xml",
                "https://[invalid/feed.xml",
                "https://news.un.org/\nfeed.xml"):
        with patch.object(feed.urllib.request, "build_opener") as opener:
            result = feed.collect_monitor_snapshot([config(url=url)])
        assert result["datenfeed"] == "NICHT_VERFUEGBAR"
        opener.assert_not_called()


def test_redirects_are_disabled():
    handler = feed._NoRedirect()
    assert handler.redirect_request(None, None, 302, "Found", {}, "https://example.org/") is None


def test_dtd_and_entity_declarations_rejected():
    payload = b'<!DOCTYPE rss [<!ENTITY x "boom">]><rss><channel/></rss>'
    try:
        feed._parse_items(payload, "x", "https://news.un.org/rss", 5)
    except feed.FeedReaderError as exc:
        assert "DTD/entity" in str(exc)
    else:
        raise AssertionError("DTD/entity input must be rejected")


def test_oversized_feed_rejected():
    try:
        feed._parse_items(b"x" * (feed.MAX_FEED_BYTES + 1), "x",
                          "https://news.un.org/rss", 5)
    except feed.FeedReaderError as exc:
        assert "size limit" in str(exc)
    else:
        raise AssertionError("oversized feed must be rejected")


def test_empty_feed_list_is_unknown_and_no_network():
    with patch.object(feed.urllib.request, "build_opener") as opener:
        result = feed.collect_monitor_snapshot([])
    opener.assert_not_called()
    assert result["datenfeed"] == "NICHT_VERFUEGBAR"
    assert result["echte_meldungen"] == "NICHT_GEPRUEFT"
    assert result["aktive_quellen"] == "0/0"


def test_atom_feed_is_supported():
    atom = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<title>Restoration update</title><link href="https://www.unep.org/story/2"/>
<updated>2026-12-13T20:00:00Z</updated></entry></feed>"""
    items = feed._parse_items(atom, "unep", "https://www.unep.org/rss", 5)
    assert len(items) == 1
    assert items[0]["titel"] == "Restoration update"
    assert items[0]["veroeffentlichungszeit_utc"] == "2026-12-13T20:00:00+00:00"


def test_monitor_module_remains_network_free():
    from pathlib import Path
    monitor = Path(__file__).resolve().parents[1] / "controller" / "welt_friedens_monitor.py"
    source = monitor.read_text(encoding="utf-8")
    for forbidden in ("import urllib", "import requests", "import socket", "import http.client"):
        assert forbidden not in source


def test_exact_url_allowlist_contains_only_reviewed_endpoints():
    assert set(feed.ERLAUBTE_FEED_URLS) == {
        "https://news.un.org/feed/subscribe/en/news/all/rss.xml",
        "https://www.who.int/rss-feeds/news-english.xml",
        "https://www.fao.org/feeds/fao-newsroom-rss",
        "https://www.nasa.gov/feed/",
        "https://www.noaa.gov/news-release/feed",
    }
    assert feed.ALLOWED_FEED_HOSTS == frozenset({
        "news.un.org", "www.fao.org", "www.who.int",
        "www.nasa.gov", "www.noaa.gov"})


def test_every_allowed_url_is_https_and_on_an_allowed_host():
    for url in feed.ERLAUBTE_FEED_URLS:
        parsed = feed.urllib.parse.urlsplit(url)
        assert parsed.scheme == "https"
        assert parsed.hostname in feed.ALLOWED_FEED_HOSTS


def test_operator_targets_are_separate_from_the_allowlist():
    assert set(feed.BETREIBER_ZIELE_UNBESTAETIGT).isdisjoint(feed.ERLAUBTE_FEED_URLS)
    assert "https://www.iea.org/news" in feed.BETREIBER_ZIELE_UNBESTAETIGT


def test_operator_target_is_refused_before_network():
    for url in feed.BETREIBER_ZIELE_UNBESTAETIGT:
        with patch.object(feed.urllib.request, "build_opener") as opener:
            result = feed.collect_monitor_snapshot([config(url=url)])
        opener.assert_not_called()
        assert result["datenfeed"] == "NICHT_VERFUEGBAR"
        assert result["echte_meldungen"] == "NICHT_GEPRUEFT"
        assert "operator target" in result["feeds"][0]["fehler"]


def test_other_path_on_allowed_host_is_refused_before_network():
    with patch.object(feed.urllib.request, "build_opener") as opener:
        result = feed.collect_monitor_snapshot(
            [config(url="https://news.un.org/feed.xml")])
    opener.assert_not_called()
    assert "exact-URL allowlist" in result["feeds"][0]["fehler"]


def test_removed_hosts_are_no_longer_automatically_allowed():
    for host in ("www.unep.org", "www.iea.org", "www.dwd.de"):
        assert host not in feed.ALLOWED_FEED_HOSTS


def test_wrong_purpose_is_refused_before_network():
    with patch.object(feed.urllib.request, "build_opener") as opener:
        result = feed.collect_monitor_snapshot([config(zweck="lobby_arbeit")])
    opener.assert_not_called()
    assert "purpose" in result["feeds"][0]["fehler"]


def test_missing_purpose_is_refused_before_network():
    cfg = config()
    cfg.pop("zweck")
    with patch.object(feed.urllib.request, "build_opener") as opener:
        result = feed.collect_monitor_snapshot([cfg])
    opener.assert_not_called()
    assert "purpose" in result["feeds"][0]["fehler"]


def test_every_allowlisted_url_has_a_registered_purpose():
    assert set(feed.ERLAUBTE_FEED_ZWECKE) == set(feed.ERLAUBTE_FEED_URLS)
    assert all(v == ("weltlage",) for v in feed.ERLAUBTE_FEED_ZWECKE.values())


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))
