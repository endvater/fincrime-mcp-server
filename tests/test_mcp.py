"""Contract tests over real MCP stdio, without third-party network access."""

import asyncio
import sys
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from fincrime_mcp.server import NAME, VERSION

CASES = {
    "lookup_lei": {"lei": "DEMO00MUSTERBANKXX67"},
    "search_sanctions": {"query": "Musterbank"},
    "get_fatf_status": {"country": "DE"},
    "get_country_risk": {"country": "Monaco"},
    "search_fraud_warnings": {"query": "musterbank.example"},
    "search_enforcement": {"query": "Nordhafen"},
    "search_aml_typologies": {"query": "Überfakturierung"},
    "generate_evidence_report": {
        "subject": "Musterbank",
        "country": "DE",
        "lei": "DEMO00MUSTERBANKXX67",
        "typology_query": "Finanzagent",
    },
}


@asynccontextmanager
async def connect(*args):
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "fincrime_mcp.server", *args]
    )
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        hello = await client.initialize()
        assert hello.serverInfo.name == NAME and hello.serverInfo.version == VERSION
        yield client


def test_demo_all_eight_tools(tmp_path):
    async def run():
        async with connect("--demo", "--cache-dir", str(tmp_path)) as client:
            tools = (await client.list_tools()).tools
            assert len(tools) == 8 and {t.name for t in tools} == CASES.keys()
            for tool in tools:
                assert tool.annotations.readOnlyHint and tool.outputSchema
                result = await client.call_tool(tool.name, CASES[tool.name])
                assert not result.isError, result.content
                data = result.structuredContent
                assert data["mode"] == "demo"
                if tool.name == "generate_evidence_report":
                    assert data["status"] == "complete"
                    assert len(data["sections"]) == 6
                    assert data["sections"][0]["records"][0]["matched_field"] == "aliases"
                else:
                    assert data["status"] == "ok" and data["matches"] > 0
                    assert data["records"][0]["url"] and data["coverage"]
            for name, args in (
                ("lookup_lei", {}),
                ("get_country_risk", {"country": "Kongo"}),
                ("search_sanctions", {"query": "test", "limit": 26}),
                ("search_enforcement", {"query": "..."}),
            ):
                assert (await client.call_tool(name, args)).isError

    asyncio.run(run())
    assert not list(tmp_path.iterdir())


def test_empty_cache_is_not_clearance(tmp_path):
    async def run():
        async with connect("--offline", "--cache-dir", str(tmp_path)) as client:
            result = await client.call_tool("generate_evidence_report", {"subject": "Example"})
            assert not result.isError
            report = result.structuredContent
            assert report["status"] == "unavailable"
            assert all(section["status"] == "unavailable" for section in report["sections"])

    asyncio.run(run())
