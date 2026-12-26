"""Invented exercises using names from the AML Synthetic Banks benchmark."""


def _row(title, **fields):
    return {
        "title": title,
        "source": "Fictional exercise",
        "url": "https://example.invalid/",
        "as_of": "2026-01-01",
        **fields,
    }


DATA = {
    "ofac": [_row("Fictional Export Company", id="DEMO-1", aliases=["Musterbank Trading"])],
    "un": [_row("Synthetic Shipping Example", id="DEMO-2", aliases=["Nordhafen Shipping"])],
    "fraud": [
        _row(
            "Musterbank AG (fictional clone)",
            domains=["musterbank.example"],
            warning_type="Simulated impersonation",
        )
    ],
    "enforcement": [_row("Sparkasse Nordhafen", matter_number="DEMO-3", institution_type="Bank")],
    "gleif": [
        _row(
            "Musterbank AG",
            lei="DEMO00MUSTERBANKXX67",
            country="DE",
            registration_status="SYNTHETIC",
        )
    ],
}
