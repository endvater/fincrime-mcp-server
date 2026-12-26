import json
from datetime import date
from importlib.resources import files
from urllib.parse import urlsplit


def load_typologies():
    resource = files("fincrime_mcp").joinpath("data/typologies.json")
    return json.loads(resource.read_text(encoding="utf-8"))


def test_typology_evidence():
    rows = load_typologies()
    assert len({row["title"] for row in rows}) == len(rows) >= 12
    for row in rows:
        for field in ("title", "source", "summary", "review"):
            assert row[field].strip()
        assert row["review"].endswith("?")
        url = urlsplit(row["url"])
        assert url.scheme == "https"
        assert url.hostname in {"www.fatf-gafi.org", "www.fincen.gov"}
        assert url.path.strip("/")
        assert date.fromisoformat(row["as_of"]).isoformat() == row["as_of"]
        for field in ("indicators", "keywords"):
            items = row[field]
            assert isinstance(items, list)
            unique = {item.strip().casefold() for item in items if item.strip()}
            assert len(unique) == len(items) >= 2


def test_german_and_english_keywords_share_a_record():
    terms = [{k.casefold() for k in row["keywords"]} for row in load_typologies()]
    for pair in [
        {"tbml", "überfakturierung"},
        {"mule account", "finanzagent"},
        {"structuring", "stückelung"},
        {"crypto", "kryptowährungen"},
    ]:
        assert any(pair <= words for words in terms)
