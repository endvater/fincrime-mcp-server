import json

import httpx
import pytest

from fincrime_mcp import research, sources
from fincrime_mcp.research import lookup, report, search
from fincrime_mcp.sources import GLEIF, Store

LEI = "529900T8BM49AURSDO55"


@pytest.fixture
def store(tmp_path):
    return Store("live", tmp_path)


@pytest.fixture
def gleif(monkeypatch):
    calls = []
    response = {
        "meta": {"pagination": {"total": 1}, "goldenCopy": {"publishDate": "2026-03-01T00:00:00Z"}},
        "data": [
            {
                "id": LEI,
                "attributes": {
                    "entity": {
                        "legalName": {"name": "Example"},
                        "legalAddress": {"country": "DE"},
                        "status": "ACTIVE",
                    },
                    "registration": {"status": "ISSUED"},
                },
            }
        ],
    }

    def get(url, params):
        calls.append((url, params))
        return json.dumps(response).encode()

    monkeypatch.setattr(sources, "download", get)
    return calls, response


def test_gleif_query_fields_and_truncation(store, gleif):
    calls, data = gleif
    result = lookup(store, LEI.lower(), None, 1)
    assert result.records[0]["lei"] == LEI
    assert result.records[0]["as_of"] == "2026-03-01"
    assert calls == [(GLEIF, {"filter[lei]": LEI, "page[size]": 1})]
    data["meta"]["pagination"]["total"] = 42
    result = lookup(store, None, "Example", 1)
    assert result.matches == 42 and result.truncated and len(result.records) == 1
    assert calls[-1][1]["filter[entity.legalName]"] == "Example"
    assert not list(store.directory.iterdir())


@pytest.mark.parametrize(
    "lei,name",
    [
        (None, None),
        (LEI, "Test"),
        (LEI[:-1] + "0", None),
        ("DEMO00MUSTERBANKXX67", None),
        (None, "   "),
    ],
)
def test_bad_lookup_never_leaves_machine(store, gleif, lei, name):
    with pytest.raises(ValueError):
        lookup(store, lei, name, 5)
    assert not gleif[0]


def test_empty_result_and_failed_lookup_are_different(store, gleif):
    _, data = gleif
    data["data"] = []
    assert lookup(store, LEI, None, 1).status == "unavailable"
    data["meta"]["pagination"]["total"] = 0
    assert lookup(store, LEI, None, 1).status == "no_matches"
    data.clear()
    assert lookup(store, LEI, None, 1).status == "unavailable"


def test_report_sends_only_explicit_lei(monkeypatch, store):
    calls = []

    def fail(url, params=None):
        calls.append((url, params))
        raise httpx.ReadTimeout("Private URL details must not appear in output")

    monkeypatch.setattr(sources, "download", fail)
    result = report(store, "Sensitive subject", "DE", LEI, "TBML", 1)
    assert result.status == "partial" and result.sections[-1].truncated
    assert "Private URL details" not in result.model_dump_json()
    assert len(calls) == 5
    assert "Sensitive" not in str(calls) and "TBML" not in str(calls)
    assert (GLEIF, {"filter[lei]": LEI, "page[size]": 1}) in calls
    assert {url for url, params in calls if params is None} == {
        f.url for f in sources.FEEDS.values()
    }


def test_one_missing_list_makes_empty_results_partial(store, monkeypatch):
    def load(key):
        coverage = sources.Coverage(source=key, url="https://example.invalid", origin="unavailable")
        if key == "un":
            return coverage, []
        coverage.origin = "live"
        return coverage, [{"title": "Übersee Ölhandel", "aliases": ["A.B.C.", "Different Name"]}]

    monkeypatch.setattr(store, "load", load)
    result = search(store, "search_sanctions", "olhandel ubersee", 1)
    assert result.status == "partial" and result.matches == 1
    assert search(store, "search_sanctions", "Ubersee different", 1).matches == 0
    assert search(store, "search_sanctions", "unmatched", 1).status == "partial"


def test_bundled_typologies_do_not_access_network(store, gleif):
    data = search(store, "search_aml_typologies", "TBML", 1)
    assert not gleif[0] and data.truncated and data.matches >= 2
    assert data.records[0]["review"]
    assert research.normalized("Straße") == "strasse"
