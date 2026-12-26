# Regulatory alerts

## UK fraud warnings

`search_fraud_warnings` covers the current [FCA warnings feed](https://www.fca.org.uk/news/warnings/rss.xml).
The feed contains a rolling selection of new and updated notices. Check the
[full FCA Warning List](https://www.fca.org.uk/consumers/warning-list-unauthorised-firms)
for older entries. An empty search cannot establish that a firm is authorised.

Each result preserves the notice title, the FCA link and the RSS publication date
(`as_of`, when available). For updated notices the original publication date
can predate the change. The optional `warning_type` comes from the FCA.
The `domains` field extracts hostnames from explicit `<warned>` tags only.
Clone notices can mention the genuine firm's name. Check the precise identity and
contact details against the notice before drawing conclusions. A warning alone
does not establish fraud.

## US enforcement actions

`search_enforcement` covers the US [FinCEN enforcement index](https://www.fincen.gov/news/enforcement-actions).
Results include the action title, date (`as_of`), matter number and institution
type where given, with a link to the original document. The search covers table
metadata only. Read the underlying document for any findings, penalties, dates
and other terms. Other indexes, including the separate list for money services
businesses that failed to register, fall outside this scope.

## Data handling

The parsers extract metadata from the two fixed endpoints. They do not visit
domains named in warnings or download linked enforcement documents. Both
parsers reject empty responses and unexpected source links. Upstream changes
may require updating the parsers. Test fixtures use synthetic examples.
