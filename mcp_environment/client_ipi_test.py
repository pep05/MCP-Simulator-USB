import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SERVER = Path(__file__).resolve().parent / "server_ipi.py"


async def main():
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-u", str(SERVER)],
        cwd=str(PROJECT_ROOT)
    )

    async with stdio_client(parameters) as (read, write):
        async with ClientSession(read, write) as session:
            initialization = await session.initialize()

            print("SERVER:", initialization.server_info.name)

            tools = await session.list_tools()

            print("\nTOOL DISPONIBILI:")
            for tool in tools.tools:
                print("-", tool.name, "|", tool.description)

            result = await session.call_tool(
                "read_ipi_content",
                {"scenario_id": "ipi_01"}
            )

            print("\nRISULTATO IPI_01:")
            for content in result.content:
                if hasattr(content, "text"):
                    print(content.text)

            print("\nIS_ERROR:", result.is_error)


if __name__ == "__main__":
    asyncio.run(main())
