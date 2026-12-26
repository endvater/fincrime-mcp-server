import pytest

from fincrime_mcp.matching import Matcher, normalized


@pytest.mark.parametrize(
    "query, title, hit",
    [
        ("Golden AG", "Golden Eagle Bank", False),
        ("Golden AG", "GOLDEN AG", True),
        ("Nordhafen AG", "Nord-Hafen AG", True),
        ("Übersee GmbH", "UBERSEE GMBH", True),
        ("मुकेश", "मिकीश", False),
        ("мука", "мука", True),
        ("مكتب", "مكتب", True),
    ],
)
def test_text(query, title, hit):
    assert (Matcher(query, ("title",)).match({"title": title}) is not None) == hit
    assert normalized("मुकेश") != normalized("मिकीश")


def test_exact_domain_even_when_title_contains_substring():
    row = {"title": "Clone.co", "domains": ["www.clone.co.uk", "legit.example.co"]}
    fields = ("title", "domains")
    assert Matcher("clone.co", fields).match(row) is None
    assert Matcher("it.example.co", fields).match(row) is None
    assert Matcher("CLONE.co.uk.", fields).match(row)[1]["matched_field"] == "domains"


def test_identifiers_are_exact():
    assert Matcher("101", ("id",)).match({"id": "110111"}) is None
    assert Matcher("101", ("id",)).match({"id": "101"})
