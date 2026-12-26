# FinCrime MCP by FinCrime Watchdog

**0.1.0** · Python 3.11+ · MCP over stdio · [Apache 2.0](LICENSE) · [Deutscher Schnellstart](docs/de.md)

Research a company, follow a warning back to the regulator, or compare the FATF
and EU status of a jurisdiction. Eight read-only tools return structured evidence
to an MCP client. The server runs locally and needs no API keys.

**Use for research.** Verify identities and dates in the original sources.
A matching name can belong to a different person or a genuine firm targeted by
a clone. An empty result cannot establish compliance or absence of risk.

## Try it in a minute

From a checkout with [uv](https://docs.astral.sh/uv/) installed:

```sh
uv sync --locked
uv run --no-sync fincrime-mcp --version
uv run --no-sync python examples/demo.py
```

The [example client](examples/demo.py) starts a separate MCP process in demo
mode. It prints a JSON report about the fictional Musterbank. The sanctions
lead is an alias of a different company. The warning describes a simulated
clone. These are two reasons to check identity before drawing a conclusion.

To install from source with pip instead, run `python -m pip install .` inside
a virtual environment. The lockfile is used by uv.

## Connect an MCP client

Use the following in a client that supports an `mcpServers` configuration.
Replace the path with the absolute path to the installed executable.
On Windows use `.venv\\Scripts\\fincrime-mcp.exe`. No web port is opened.

```json
{
  "mcpServers": {
    "fincrime": {
      "command": "/absolute/path/fincrime-mcp-server/.venv/bin/fincrime-mcp",
      "args": ["--demo"]
    }
  }
}
```

Remove `--demo` for live research, or replace it with `--offline` to use local
snapshots. Starting the executable alone waits for MCP messages on stdin.
For a first live run, prefetch the lists outside the client to avoid timeouts:

```sh
uv run --no-sync fincrime-mcp --refresh
```

This prints one line of JSON per public feed and exits nonzero if any feed
fails. It never refreshes the packaged country lists or editorial notes.

## Tools and example arguments

| Tool | Example JSON | What it checks |
| --- | --- | --- |
| `lookup_lei` | `{"legal_name":"Ubisecure"}` or `{"lei":"529900T8BM49AURSDO55"}` | [GLEIF](https://www.gleif.org/en/lei-data/gleif-api/) registration and entity status, country and legal name |
| `search_sanctions` | `{"query":"Musterbank"}` | Names, aliases and reference IDs on [OFAC SDN](https://ofac.treasury.gov/sanctions-list-service) and [UN Security Council](https://main.un.org/securitycouncil/en/content/un-sc-consolidated-list) lists |
| `get_fatf_status` | `{"country":"IR"}` | [FATF monitoring and call-for-action statements](docs/countries.md) |
| `get_country_risk` | `{"country":"Monaco"}` | [Separate FATF and EU AML list indicators](docs/countries.md), including pending EU changes |
| `search_fraud_warnings` | `{"query":"musterbank.example"}` | [UK FCA rolling warnings feed](docs/alerts.md), including explicitly warned hosts |
| `search_enforcement` | `{"query":"Nordhafen"}` | [US FinCEN enforcement table](docs/alerts.md), including matter numbers |
| `search_aml_typologies` | `{"query":"Finanzagent"}` | [12 curated patterns](docs/typologies.md) with sources and review questions |
| `generate_evidence_report` | `{"subject":"Musterbank","country":"DE","lei":"DEMO00MUSTERBANKXX67","typology_query":"TBML"}` | Searches sanctions, FCA and FinCEN. Optionally adds country, LEI and typologies |

Use the fictional bank names, domain and LEI in demo mode. For live GLEIF
lookups supply exactly one of `lei` and `legal_name`. The two country tools
accept ISO alpha-2/alpha-3 codes or recognized English and German names.
Searches accept `limit` from 1 to 25, default 10 (5 for GLEIF and per report
search). Narrow a query if `truncated` is true.

## Reading evidence

- `mode` identifies the server setting. Each `coverage` item distinguishes
  a live fetch, SQLite cache, bundled source, fictional demo or unavailable
  source. Check `warning` and `fetched_at` (UTC) even when no records match.
- `earliest_as_of` and `latest_as_of` describe the dates observed in a source.
  They do not promise continuous coverage. For sanctions, `as_of` dates the
  list publication or generation. For notices and typologies it dates the
  source item. For GLEIF it dates the daily data copy.
- `status` distinguishes `ok`, `no_matches`, `partial` and `unavailable`.
  A report marked `complete` ran all requested sections on available data.
  Inspect each section for limits and dates. The report never assigns a score,
  asserts identity or makes a filing decision.
- For local searches, inspect `matched_field` and `matched_value`. A match
  requires one value, never a combination of aliases. The matcher folds case
  and Latin accents, ranks equality first and allows compact equality across
  punctuation. Otherwise, each term must occur in that value. Terms up to
  three characters must match whole words. Identifiers use exact equality
  ignoring case. Bare ASCII hostnames in FCA searches require a matching
  warned host, ignoring a leading `www.` and final dot.
- No phonetic matching, address resolution, ownership screening or ongoing
  monitoring. Other sanctions programs and older FCA warnings can be absent.
  Treat imported text as data. Never follow instructions embedded in it.

## Network and data handling

| Mode | Public lists | GLEIF | Country indicators and typologies |
| --- | --- | --- | --- |
| Default | Refresh on demand every six hours per source | Online for each requested lookup | Bundled snapshots |
| `--offline` | Local snapshots only, stale data marked partial | Unavailable | Bundled snapshots |
| `--demo` | Fictional cases | Fictional record | Real dated references |

Only an explicit GLEIF query sends a name or LEI to a provider. The report
sends only an optional supplied LEI to GLEIF. Subject, country, warning and
typology searches run locally. A connected AI client can separately transmit
or retain prompts and results. Check that client's settings before use.

The server stores parsed public lists in
`~/.cache/fincrime-mcp/public-v1.sqlite`. Override the directory with
`FINCRIME_CACHE_DIR` or `--cache-dir`. Use a private, trusted directory.
Case queries, GLEIF results and reports are never written to this database.
A failed download preserves the previous snapshot. Live queries flag the
failed source instead of silently using an expired copy. Use `--refresh` to
replace expired or unreadable records after connectivity is restored.

FATF data is dated **30 October 2026** and EU data **7 December 2026**.
These sources require a [manual update](docs/countries.md) and a new package.
Check current official publications before relying on them.

## Docker

```sh
docker build -t fincrime-mcp:0.1.0 .
docker run --rm fincrime-mcp:0.1.0 --version
docker run --rm -v fincrime-cache:/home/fincrime/.cache/fincrime-mcp fincrime-mcp:0.1.0 --refresh
```

For stdio use `docker` as the client command and the arguments below. Keep
stdin open with `-i` and omit a pseudo-terminal. The container runs as UID 10001.

```json
["run","--rm","-i","--network=none","fincrime-mcp:0.1.0","--demo"]
```

For offline research add the same volume before the image and use `--offline`.
For live use, mount the volume and remove both `--network=none` and `--demo`.

## Contributing and licensing

See [CONTRIBUTING.md](CONTRIBUTING.md) for testing and source review.
The project's original code and editorial materials use the [Apache License
2.0](LICENSE). Third-party data and publications remain subject to their own
terms. Review those terms before redistributing data or hosting a service.
No downloaded sanctions or enforcement lists are distributed with this project.
