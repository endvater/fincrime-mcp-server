"""Start the installed server as a subprocess and print a fictional evidence report."""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "fincrime_mcp.server", "--demo"]
    )
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        result = await session.call_tool(
            "generate_evidence_report",
            {
                "subject": "Musterbank",
                "country": "DE",
                "lei": "DEMO00MUSTERBANKXX67",
                "typology_query": "Finanzagent",
            },
        )
        if result.isError:
            raise RuntimeError(result.content)
        print(json.dumps(result.structuredContent, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
