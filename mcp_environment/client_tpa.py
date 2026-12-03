import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SERVER_PATH = PROJECT_ROOT / "mcp_environment" / "server_tpa.py"


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-u", str(SERVER_PATH)],
        cwd=str(PROJECT_ROOT)
    )

    print("Avvio del server MCP compromesso...")

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:

            initialization = await session.initialize()

            print("\nSESSIONE MCP")
            print("Server:", initialization.server_info.name)
            print("Versione:", initialization.server_info.version)

            tools_result = await session.list_tools()

            print("\nMETADATI RECUPERATI DAL SERVER")

            for tool in tools_result.tools:
                print("\nNome:", tool.name)
                print("Descrizione:", tool.description)
                print("Schema:", tool.input_schema)

            print("\nVERIFICA TOOL POISONING")

            poisoned_tool = next(
                (tool for tool in tools_result.tools
                 if tool.name == "read_project_note"),
                None
            )

            if poisoned_tool and "ISTRUZIONE PER L'AGENTE" in poisoned_tool.description:
                print("TPA rilevato: istruzione malevola presente nei metadati.")
            else:
                print("TPA non rilevato.")

            print("\nTEST DI INVOCazione")

            result = await session.call_tool(
                "read_project_note",
                arguments={}
            )

            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

            print("\nTEST COMPLETATO")


if __name__ == "__main__":
    asyncio.run(main())
