"""Parse public regulatory indexes without following links inside the documents."""

import re
from datetime import date
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from defusedxml import ElementTree

FRAUD_URL = "https://www.fca.org.uk/news/warnings/rss.xml"
ENFORCEMENT_URL = "https://www.fincen.gov/news/enforcement-actions"


def _official_link(index: str, prefix: str, href: str) -> str:
    link = urljoin(index, href)
    parts = urlsplit(link)
    if (
        not href
        or parts.scheme != "https"
        or parts.netloc != urlsplit(index).netloc
        or not parts.path.startswith(prefix)
    ):
        raise ValueError("Unexpected source link in regulatory index")
    return link


def _warned_domains(description: BeautifulSoup) -> list[str]:
    # Clone notices also mention the genuine firm's website in <authorized>.
    domains = set()
    for tag in description.find_all("warned"):
        website = tag.get_text(strip=True)
        try:
            host = urlsplit(website if "://" in website else f"//{website}").hostname
        except ValueError:
            continue
        if host and re.fullmatch(r"[a-z0-9.-]+\.[a-z0-9-]+", host):
            domains.add(host)
    return sorted(domains)


def fraud(data: bytes) -> list[dict]:
    """Read the UK FCA's rolling RSS window, including updated warnings."""
    try:
        feed = ElementTree.fromstring(data, forbid_dtd=True)
    except (ElementTree.ParseError, LookupError) as exc:
        raise ValueError("Invalid FCA XML") from exc

    rows = []
    for item in feed.findall("./channel/item"):
        title = item.findtext("title", "").strip()
        if not title:
            raise ValueError("Missing FCA warning title")
        description = BeautifulSoup(item.findtext("description", ""), "html.parser")
        warning_type = description.find("warned_type")
        # FCA uses e.g. "Thursday, December 24, 2026 - 10:00".
        published = item.findtext("pubDate", "").strip().replace(" - ", " ")
        rows.append(
            {
                "title": title,
                "source": "FCA",
                "url": _official_link(
                    FRAUD_URL, "/news/warnings/", item.findtext("link", "").strip()
                ),
                "as_of": parsedate_to_datetime(published).date().isoformat() if published else None,
                "warning_type": warning_type.get_text(strip=True) if warning_type else None,
                "domains": _warned_domains(description),
            }
        )
    if not rows:
        raise ValueError("No FCA warning items in feed")
    return rows


def enforcement(data: bytes) -> list[dict]:
    """Read FinCEN's enforcement table. Each action links to the source document."""
    # BeautifulSoup would silently close a truncated table after its last good row.
    if b"</table>" not in data.lower().partition(b"enforcement-actions-table")[2]:
        raise ValueError("Missing or incomplete FinCEN enforcement table")
    html = BeautifulSoup(data.decode("utf-8"), "html.parser")
    rows = []
    for entry in html.select("table#enforcement-actions-table tbody tr"):
        action = entry.select_one(".views-field-title a[href]")
        published = entry.select_one("time[datetime]")
        matter = entry.select_one(".views-field-field-matter-no")
        category = entry.select_one(".views-field-field-tags-financial-institution")
        if not (action and action.get_text(strip=True) and published and matter and category):
            raise ValueError("Incomplete FinCEN enforcement row")
        rows.append(
            {
                "title": action.get_text(" ", strip=True),
                "source": "FinCEN",
                "url": _official_link(ENFORCEMENT_URL, "/system/files/", action["href"]),
                "as_of": date.fromisoformat(published["datetime"].split("T")[0]).isoformat(),
                "matter_number": matter.get_text(" ", strip=True) or None,
                "institution_type": category.get_text(" ", strip=True) or None,
            }
        )
    if not rows:
        raise ValueError("No FinCEN enforcement actions in index")
    return rows
