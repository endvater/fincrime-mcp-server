from collections import Counter
from datetime import date

import pycountry
import pytest

from fincrime_mcp.countries import get_country_risk, get_fatf_status


@pytest.mark.parametrize(
    ("country", "code", "action"),
    [
        (" IRN ", "IR", "countermeasures"),
        ("Nordkorea", "KP", "countermeasures"),
        ("Myanmar", "MM", "enhanced_due_diligence"),
    ],
)
def test_fatf_call_for_action(country, code, action):
    (row,) = get_fatf_status(country)
    assert row["country_code"] == code
    assert row["status"] == "call_for_action"
    assert row["fatf_action"] == action
    assert "call-for-action" in row["url"]


def test_monitoring_exits_do_not_imply_eu_delisting():
    fatf, eu = get_country_risk("Côte d’Ivoire")
    assert fatf["country_code"] == "CI"
    assert fatf["status"] == "not_listed"
    assert fatf["change"] == "removed_from_increased_monitoring"
    assert eu["status"] == "high_risk_third_country"
    assert eu["pending_change_at_snapshot"] == "removal"
    assert eu["pending_change_url"].startswith("https://finance.ec.europa.eu/")


def test_announced_addition_does_not_change_snapshot():
    fatf, eu = get_country_risk("Kuwait")
    assert fatf["status"] == "increased_monitoring"
    assert eu["status"] == "not_listed"
    assert eu["pending_change_at_snapshot"] == "addition"
    assert "fatf_action" not in fatf


@pytest.mark.parametrize("country", ["", " ", "Atlantis", "ZZ", "Kongo", "Korea", "DE/IR"])
def test_unknown_or_ambiguous_country_rejected(country):
    with pytest.raises(ValueError):
        get_country_risk(country)


def test_english_german_and_code_agree():
    rows = get_country_risk("Österreich")
    assert rows == get_country_risk("Austria") == get_country_risk("at")
    for row in rows:
        assert row["status"] == "not_listed"
        assert row["limitation"]
        assert row["url"].startswith("https://")
        date.fromisoformat(row["as_of"])
    assert len(rows[0]["checked_urls"]) == 2


def test_snapshot_coverage_across_iso_codes():
    statuses = Counter()
    for country in pycountry.countries:
        fatf, eu = get_country_risk(country.alpha_3)
        assert fatf["country_code"] == eu["country_code"] == country.alpha_2
        statuses[fatf["status"]] += 1
        statuses[eu["status"]] += 1
        if "pending_change_at_snapshot" in eu:
            statuses[eu["pending_change_at_snapshot"]] += 1
    assert statuses["increased_monitoring"] == 18
    assert statuses["call_for_action"] == 3
    assert statuses["high_risk_third_country"] == 26
    assert statuses["addition"] == 3
    assert statuses["removal"] == 5
