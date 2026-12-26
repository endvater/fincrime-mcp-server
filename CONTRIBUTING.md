# Contributing to FinCrime MCP

Use Python 3.11 or later and run these checks from the repository root.

```sh
uv sync --locked
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync pytest -q
uv build
```

Tests use synthetic fixtures and a real local stdio client. Keep network
requests out of the default suite. To check upstream availability separately,
use `uv run --no-sync fincrime-mcp --refresh` with a private cache directory.

For a new source, document its publisher, scope, refresh policy, permitted
use and blind spots. Keep downloads on fixed HTTPS endpoints. Test malformed
input and unavailable sources as well as successful searches. Preserve source
URLs and dates. Distinguish aliases, warnings, allegations and decisions.

For country data, follow the [snapshot checklist](docs/countries.md).
For typologies, paraphrase primary publications, cite them and add a question
that helps the reader check alternative explanations.

Never include customer information, production logs, tokens, signed URLs,
real case reports or downloaded lists in issues, pull requests or fixtures.
Report sensitive issues privately to the maintainers through an established
private channel.
