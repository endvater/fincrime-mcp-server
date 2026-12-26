# AML typologies

`search_aml_typologies` searches a [local collection](../src/fincrime_mcp/data/typologies.json)
of twelve research notes. Each covers a pattern of activity or a related fraud
that may generate illicit proceeds. The collection is selective and updates
with the package.

| English search | German search | Topic |
|---|---|---|
| TBML | Überfakturierung | Trade invoices |
| mule account | Finanzagent | Movement of fraud proceeds |
| structuring | Stückelung | Cash deposits |
| mixer | Kryptowerte | Virtual asset flows |
| nominee director | Strohmann | Beneficial ownership |
| real estate | Immobilien | Property purchases |

Use the `indicators` to identify questions for further research. Each `review`
question invites corroboration or an alternative explanation. For example,
when a third party receives settlement of an invoice, a factoring agreement
could explain the payment. A search result establishes no link between a
specific customer and a criminal offence.

## Reading the sources

The `as_of` field dates the cited publication. The summaries, search terms,
example indicators and review questions are editorial interpretations by
FinCrime Watchdog. Follow each record’s `url` for context. The sources cover
different jurisdictions and publication years and may predate current law.

The collection draws on FATF publications on
[trade](https://www.fatf-gafi.org/en/publications/Methodsandtrends/Trade-based-money-laundering-indicators.html),
[ownership](https://www.fatf-gafi.org/content/fatf-gafi/en/publications/Methodsandtrends/Concealment-beneficial-ownership.html),
[cyber-enabled fraud](https://www.fatf-gafi.org/content/fatf-gafi/en/publications/Methodsandtrends/illicit-financial-flows-cyber-enabled-fraud.html),
[virtual assets](https://www.fatf-gafi.org/en/publications/methodsandtrends/documents/virtual-assets-red-flag-indicators.html),
[real estate](https://www.fatf-gafi.org/en/publications/fatfrecommendations/documents/guidance-rba-real-estate-sector.html)
and [art](https://www.fatf-gafi.org/content/fatf-gafi/en/publications/Methodsandtrends/Money-Laundering-Terrorist-Financing-Art-Antiquities-Market.html).
FinCEN advisories cover
[payment diversion](https://www.fincen.gov/resources/statutes-regulations/guidance/advisory-financial-institutions-e-mail-compromise-fraud/)
and [cash pooling](https://www.fincen.gov/system/files/advisory/2019-08-21/Fentanyl%20Advisory%20FINAL%20508.pdf#page=10).
