# Country indicators

Use `get_fatf_status` for one FATF result. Use `get_country_risk` to compare that
result with the EU AML/CFT high-risk third-country list. Both work offline.
Supply one ISO 3166-1 alpha-2 or alpha-3 code, or a recognized English or German
country name. Use explicit codes for ambiguous names, e.g. `CD` or `CG` for
the two Congos.

## Interpreting a result

Each row has its own `as_of` date. For example, `{"country":"MC"}` illustrates
why the dates matter. FATF removed Monaco from increased monitoring in
October 2026. The Commission still listed Monaco in its December snapshot,
with a removal pending. Check the original sources before using these findings.

| Snapshot | Coverage |
| --- | --- |
| FATF, 30 October 2026 | 18 jurisdictions under [increased monitoring](https://www.fatf-gafi.org/en/publications/High-risk-and-other-monitored-jurisdictions/increased-monitoring-october-2026.html), plus four exits recorded in that statement |
| FATF, 30 October 2026 | Three jurisdictions subject to a [call for action](https://www.fatf-gafi.org/en/publications/High-risk-and-other-monitored-jurisdictions/call-for-action-october-2026.html). The `fatf_action` field distinguishes enhanced due diligence from countermeasures. |
| EU, 7 December 2026 | 26 entries in the [Commission's table](https://finance.ec.europa.eu/financial-crime/anti-money-laundering-and-countering-financing-terrorism-international-level_en) based on the [consolidation of 29 January 2026](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:02016R1675-20260129). Three additions and five removals [announced on 7 December](https://finance.ec.europa.eu/news/commission-updates-list-high-risk-third-countries-support-international-fight-against-financial-2026-12-07_en) are marked separately as pending at the snapshot date. |

`not_listed` means that the exact country code was absent from the relevant
list at the stated date. It does not imply low risk. These tools do not
evaluate a customer, infer a territory's status from a parent state, check
sanctions, determine applicable legal obligations or assign a risk score.

## Updating the snapshots

1. Compare both [FATF statements](https://www.fatf-gafi.org/en/topics/high-risk-and-other-monitored-jurisdictions.html)
   after each plenary. Distinguish current entries from exits in the body.
   The page's country tags may include both.
2. Check the Commission's table and the effective date of each amendment
   in the Official Journal. Keep pending announcements separate.
3. Edit [countries.json](../src/fincrime_mcp/data/countries.json) using ISO
   alpha-2 codes. Update the corresponding dates and links, this page and
   the expected counts and examples in [the tests](../tests/test_countries.py).
4. Run `uv run pytest tests/test_countries.py` and review each changed code
   against its source. Ship an updated package to distribute the snapshots.
