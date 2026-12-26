"""Conservative text matching. The returned evidence names the matched field and value."""

import re
import unicodedata


def normalized(value: str) -> str:
    # Preserve marks in other scripts, including vowels that are combining marks.
    parts = []
    latin = False
    for char in unicodedata.normalize("NFD", value.casefold()):
        if unicodedata.category(char).startswith("M"):
            if not latin:
                parts.append(char)
            continue
        latin = unicodedata.name(char, "").startswith("LATIN ")
        parts.append(char if char.isalnum() else " ")
    return unicodedata.normalize("NFC", " ".join("".join(parts).split()))


def validate_query(value: str) -> str:
    value = value.strip()
    if sum(c.isalnum() for c in value) < 2 or len(value) > 160:
        raise ValueError("Use 2–160 characters including at least two letters or digits.")
    return value


def _domain(value: str) -> str:
    return value.lower().rstrip(".").removeprefix("www.")


class Matcher:
    def __init__(self, query: str, fields: tuple[str, ...]):
        self.query = query
        self.needle = normalized(query)
        self.tokens = self.needle.split()
        self.fields = fields
        if "domains" in fields and re.fullmatch(r"(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\.?", query):
            self.fields = ("domains",)
            self.method = "Exact warned hostname, ignoring leading www. and trailing dot."
        else:
            self.method = (
                "One value per match. Exact IDs and domains. Text by normalized equality, "
                "compact equality or all terms (whole tokens for 1–3 characters). Fields: "
                + ", ".join(fields)
            )

    def rank(self, field: str, value: str) -> int | None:
        if field == "domains":
            return 0 if _domain(self.query) == _domain(value) else None
        if value.casefold() == self.query.casefold():
            return 0
        if field in {"id", "matter_number"}:
            return None
        text = normalized(value)
        if text == self.needle:
            return 1
        if text.replace(" ", "") == self.needle.replace(" ", ""):
            return 2
        words = text.split()
        if all(token in (words if len(token) <= 3 else text) for token in self.tokens):
            return 3 if self.needle in text else 4
        return None

    def match(self, row: dict):
        # Never combine two unrelated aliases to satisfy one query.
        best = None
        for field in self.fields:
            values = row.get(field)
            for value in values if isinstance(values, list) else [values]:
                if not value:
                    continue
                rank = self.rank(field, value)
                if rank is not None and (best is None or rank < best[0]):
                    best = (rank, {**row, "matched_field": field, "matched_value": value})
        return best
