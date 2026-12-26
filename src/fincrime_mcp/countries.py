"""Offline lookups of independently dated FATF and EU AML/CFT list snapshots."""

import gettext
import json
from functools import cache
from importlib.resources import files

import pycountry

_LISTS = json.loads(
    files("fincrime_mcp").joinpath("data/countries.json").read_text(encoding="utf-8")
)
_CAUTION = (
    "Historical list snapshot only. Verify the current official source. "
    "Absence from a list does not imply low risk."
)


@cache
def _country_index() -> dict[str, str]:
    de = gettext.translation("iso3166-1", pycountry.LOCALES_DIR, languages=["de"])
    index = {}
    for entry in pycountry.countries:
        for field in ("alpha_2", "alpha_3", "name", "common_name", "official_name"):
            if name := getattr(entry, field, None):
                index[name.casefold()] = entry.alpha_2
                if len(name) > 3:
                    index[de.gettext(name).casefold()] = entry.alpha_2
    index.update(
        {
            "north korea": "KP",
            "nordkorea": "KP",
            "dprk": "KP",
            "south korea": "KR",
            "südkorea": "KR",
            "uae": "AE",
            "vae": "AE",
            "uk": "GB",
            "british virgin islands": "VG",
            "russia": "RU",
            "russland": "RU",
            "iran": "IR",
            "syria": "SY",
            "laos": "LA",
            "vietnam": "VN",
            "ivory coast": "CI",
            "elfenbeinküste": "CI",
            "democratic republic of the congo": "CD",
            "dr congo": "CD",
            "dr kongo": "CD",
            "republic of the congo": "CG",
            "republik kongo": "CG",
        }
    )
    for ambiguous in ("congo", "kongo", "korea"):
        index.pop(ambiguous, None)
    return index


def _resolve(country: str) -> str:
    if isinstance(country, str):
        key = " ".join(country.split()).casefold().replace("’", "'")
        if code := _country_index().get(key):
            return code
    raise ValueError("Unknown or ambiguous country. Use an ISO 3166-1 alpha-2 code.")


def _fatf(code: str) -> dict:
    data = _LISTS["fatf"]
    status = "not_listed"
    detail = {}
    if code in data["call_for_action"]:
        status = "call_for_action"
        detail["fatf_action"] = data["call_for_action"][code]
    elif code in data["increased_monitoring"]:
        status = "increased_monitoring"
    elif code in data["removed_from_monitoring"]:
        detail["change"] = "removed_from_increased_monitoring"

    return {
        "title": f"{code} — FATF {status.replace('_', ' ')}",
        "source": "FATF",
        "url": data["action_url"] if status == "call_for_action" else data["monitoring_url"],
        "as_of": data["as_of"],
        "country_code": code,
        "status": status,
        "checked_urls": [data["monitoring_url"], data["action_url"]],
        "limitation": _CAUTION,
        **detail,
    }


def get_fatf_status(country: str) -> list[dict]:
    """Look up one ISO code or country name in the two dated FATF statements."""
    return [_fatf(_resolve(country))]


def get_country_risk(country: str) -> list[dict]:
    """Compare FATF and EU high-risk third-country list membership separately."""
    code = _resolve(country)
    data = _LISTS["eu"]
    listed = code in data["high_risk_third_countries"]
    eu = {
        "title": f"{code} — EU AML high-risk third-country list ({'listed' if listed else 'absent'})",
        "source": "European Commission",
        "url": data["url"],
        "consolidated_url": data["consolidated_url"],
        "as_of": data["as_of"],
        "country_code": code,
        "status": "high_risk_third_country" if listed else "not_listed",
        "limitation": _CAUTION,
    }
    for change in ("addition", "removal"):
        if code in data["pending"][change]:
            eu["pending_change_at_snapshot"] = change
            eu["pending_change_url"] = data["pending"]["url"]
    return [_fatf(code), eu]
