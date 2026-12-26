"""Fixed upstreams and a local SQLite cache of public lists. Never store case queries."""

import json
import sqlite3
import time
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Lock
from typing import Literal
from xml.etree.ElementTree import ParseError

import httpx
from pydantic import BaseModel

from . import alerts, sanctions

Mode = Literal["live", "offline", "demo"]
TTL = timedelta(hours=6)
GLEIF = "https://api.gleif.org/api/v1/lei-records"
REDIRECTS = {
    sanctions.UN_URL: "unsolprodfiles.blob.core.windows.net",
    sanctions.OFAC_URL: "wc2h-sls-prod-public-published.s3.us-gov-west-1.amazonaws.com",
}


def now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


class Coverage(BaseModel):
    source: str
    url: str
    origin: Literal["live", "cache", "bundled", "demo", "unavailable"]
    fetched_at: datetime | None = None
    records: int = 0
    earliest_as_of: str | None = None
    latest_as_of: str | None = None
    warning: str | None = None

    def describe(self, rows: list[dict]):
        self.records = len(rows)
        dates = [r["as_of"] for r in rows if r.get("as_of")]
        self.earliest_as_of = min(dates, default=None)
        self.latest_as_of = max(dates, default=None)
        return self


@dataclass(frozen=True)
class Feed:
    label: str
    url: str
    parse: Callable[[bytes], list[dict]]


FEEDS = {
    "ofac": Feed("OFAC SDN", sanctions.OFAC_URL, sanctions.ofac),
    "un": Feed("UN Security Council", sanctions.UN_URL, sanctions.un),
    "fraud": Feed("FCA", alerts.FRAUD_URL, alerts.fraud),
    "enforcement": Feed("FinCEN", alerts.ENFORCEMENT_URL, alerts.enforcement),
}


def download(url: str, params: dict | None = None) -> bytes:
    """Only allow the two expected signed redirects. Never expose signed URLs."""
    started = time.monotonic()
    with httpx.Client(
        timeout=20, headers={"User-Agent": "FinCrime-MCP/0.1 (FinCrime Watchdog)"}
    ) as client:
        request = client.build_request("GET", url, params=params)
        for hop in range(2):
            response = client.send(request, stream=True)
            try:
                if hop == 0 and url in REDIRECTS and response.next_request:
                    request = response.next_request
                    if (
                        request.url.userinfo
                        or request.url.scheme != "https"
                        or request.url.netloc != REDIRECTS[url].encode()
                    ):
                        raise ValueError("Unexpected redirect")
                    continue
                response.raise_for_status()
                body = bytearray()
                for chunk in response.iter_bytes(chunk_size=65536):
                    if len(body) + len(chunk) > 64 * 1024**2 or time.monotonic() - started > 60:
                        raise ValueError("Source exceeds download limits")
                    body.extend(chunk)
                return bytes(body)
            finally:
                response.close()
    raise ValueError("Too many redirects")


class Store:
    def __init__(self, mode: Mode, directory: Path):
        self.mode = mode
        self.directory = directory
        self.locks = {key: Lock() for key in FEEDS}

    def _connect(self):
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        db = sqlite3.connect(self.directory / "public-v1.sqlite")
        db.execute(
            "CREATE TABLE IF NOT EXISTS feeds (key TEXT PRIMARY KEY, fetched TEXT, payload TEXT)"
        )
        return db

    def load(self, key: str, refresh: bool = False) -> tuple[Coverage, list[dict]]:
        feed = FEEDS[key]
        if self.mode == "demo":
            from .demo import DATA

            rows = DATA[key]
            return Coverage(
                source=feed.label,
                url="https://example.invalid/",
                origin="demo",
                records=len(rows),
                warning="Fictional data for demonstration only.",
            ).describe(rows), rows
        info = Coverage(source=feed.label, url=feed.url, origin="unavailable")
        with self.locks[key]:
            try:
                with closing(self._connect()) as db:
                    cached = db.execute(
                        "SELECT fetched,payload FROM feeds WHERE key=?", (key,)
                    ).fetchone()
                if cached and not refresh:
                    stamp = datetime.fromisoformat(cached[0])
                    fresh = timedelta(0) <= now() - stamp < TTL
                    if fresh or self.mode == "offline":
                        rows = json.loads(cached[1])
                        if (
                            not isinstance(rows, list)
                            or not rows
                            or not all(
                                isinstance(r, dict) and r.get("title") and r.get("url")
                                for r in rows
                            )
                        ):
                            raise ValueError("Invalid snapshot")
                        info.origin, info.fetched_at = "cache", stamp
                        if not fresh:
                            info.warning = "Offline snapshot outside the six-hour refresh interval."
                        return info.describe(rows), rows
                if self.mode == "offline":
                    info.warning = "No offline snapshot. Run fincrime-mcp --refresh while online."
                    return info, []
                rows = feed.parse(download(feed.url))
                stamp = now()
                with closing(self._connect()) as db, db:
                    db.execute(
                        "INSERT OR REPLACE INTO feeds VALUES (?,?,?)",
                        (key, stamp.isoformat(), json.dumps(rows, ensure_ascii=False)),
                    )
                info.origin, info.fetched_at = "live", stamp
                return info.describe(rows), rows
            except (OSError, sqlite3.Error):
                info.warning = "Local snapshot storage failed. Check FINCRIME_CACHE_DIR."
            except (
                httpx.HTTPError,
                httpx.InvalidURL,
                ParseError,
                ValueError,
                LookupError,
                TypeError,
            ):
                info.warning = "Download or validation failed. Check the original source."
            return info, []
