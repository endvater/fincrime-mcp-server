"""Exercise the actual HTTP and SQLite boundaries without contacting any provider."""

import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from functools import partial

import httpx
import pytest

from fincrime_mcp import sources
from fincrime_mcp.alerts import FRAUD_URL
from fincrime_mcp.sanctions import OFAC_URL, UN_URL
from fincrime_mcp.sources import REDIRECTS, TTL, Store, download

WARNING = b"""<rss><channel><item><title>Example</title>
<link>https://www.fca.org.uk/news/warnings/example</link>
</item></channel></rss>"""
STAMP = datetime(2026, 8, 6, 7, tzinfo=UTC)


@pytest.fixture
def network(monkeypatch):
    requests, responses = [], []

    def serve(request):
        requests.append(str(request.url))
        if not responses:
            pytest.fail("Unexpected upstream request")
        return responses.pop(0)

    client = partial(httpx.Client, transport=httpx.MockTransport(serve))
    monkeypatch.setattr(sources.httpx, "Client", client)
    monkeypatch.setattr(sources, "now", lambda: STAMP)
    return requests, responses


def test_snapshot_survives_restart_and_expires_at_six_hours(network, tmp_path, monkeypatch):
    requests, responses = network
    responses.append(httpx.Response(200, content=WARNING))
    first, rows = Store("live", tmp_path).load("fraud")
    assert first.origin == "live" and first.records == 1 and first.fetched_at == STAMP

    monkeypatch.setattr(sources, "now", lambda: STAMP + timedelta(hours=5, minutes=59))
    cached, old = Store("live", tmp_path).load("fraud")
    assert cached.origin == "cache" and cached.warning is None and old == rows

    monkeypatch.setattr(sources, "now", lambda: STAMP + timedelta(hours=6))
    expired, offline = Store("offline", tmp_path).load("fraud")
    assert expired.origin == "cache" and expired.warning and offline == rows
    assert expired.fetched_at == STAMP

    responses.append(httpx.Response(200, content=WARNING.replace(b"Example", b"New")))
    refreshed, new = Store("live", tmp_path).load("fraud")
    assert refreshed.origin == "live" and new[0]["title"] == "New"
    assert requests == [FRAUD_URL, FRAUD_URL]


def test_offline_miss_has_warning_and_makes_no_request(network, tmp_path):
    info, rows = Store("offline", tmp_path).load("un")
    assert info.origin == "unavailable" and info.records == 0 and not rows
    assert info.warning and "--refresh" in info.warning
    assert not network[0]


def test_failed_refresh_does_not_replace_valid_snapshot(network, tmp_path, monkeypatch):
    _, responses = network
    responses.extend([httpx.Response(200, content=WARNING), httpx.Response(200, content=b"bad")])
    store = Store("live", tmp_path)
    _, original = store.load("fraud")
    failed, rows = store.load("fraud", refresh=True)
    assert failed.origin == "unavailable" and failed.warning and not rows
    monkeypatch.setattr(sources, "now", lambda: STAMP + TTL)
    stale, cached = Store("offline", tmp_path).load("fraud")
    assert stale.warning and cached == original


@pytest.mark.parametrize("payload", ["[]", "null", "{}", "bad json", "[{}]"])
def test_corrupt_cache_cannot_masquerade_as_a_clean_result(network, tmp_path, payload):
    network[1].append(httpx.Response(200, content=WARNING))
    store = Store("live", tmp_path)
    store.load("fraud")
    with closing(sqlite3.connect(tmp_path / "public-v1.sqlite")) as db, db:
        db.execute("UPDATE feeds SET payload=?", (payload,))
    info, rows = Store("offline", tmp_path).load("fraud")
    assert info.origin == "unavailable" and info.warning and not rows


@pytest.mark.parametrize("url", [UN_URL, OFAC_URL])
def test_one_redirect_to_expected_distribution_host(network, url):
    requests, responses = network
    target = f"https://{REDIRECTS[url]}/list.xml?sig=example"
    responses.extend(
        [
            httpx.Response(302, headers={"Location": target}),
            httpx.Response(200, content=b"payload"),
        ]
    )
    assert download(url) == b"payload"
    assert requests == [url, target]


@pytest.mark.parametrize(
    "target",
    [
        "https://unexpected.example/",
        f"http://{REDIRECTS[UN_URL]}/",
        f"https://user@{REDIRECTS[UN_URL]}/",
        f"https://{REDIRECTS[OFAC_URL]}/",
        "https://example.invalid:bad/path",
    ],
)
def test_invalid_redirect_is_not_followed(network, tmp_path, target):
    requests, responses = network
    responses.append(httpx.Response(302, headers={"Location": target}))
    info, rows = Store("live", tmp_path).load("un")
    assert info.origin == "unavailable" and info.warning and not rows
    assert requests == [UN_URL]


@pytest.mark.parametrize("status", [302, 503])
def test_second_redirect_or_failure_does_not_expose_signed_url(network, tmp_path, status):
    requests, responses = network
    target = f"https://{REDIRECTS[UN_URL]}/list.xml?sig=private-test-value"
    responses.extend(
        [
            httpx.Response(302, headers={"Location": target}),
            httpx.Response(status, headers={"Location": target}),
        ]
    )
    info, rows = Store("live", tmp_path).load("un")
    assert info.origin == "unavailable" and info.warning and not rows
    assert "private-test-value" not in info.model_dump_json()
    assert requests == [UN_URL, target]


@pytest.mark.parametrize("source", ["ofac", "un"])
def test_unknown_xml_encoding_becomes_unavailable(network, tmp_path, source):
    network[1].append(httpx.Response(200, content=b'<?xml version="1.0" encoding="invalid"?><x/>'))
    info, rows = Store("live", tmp_path).load(source)
    assert info.origin == "unavailable" and info.warning and not rows
