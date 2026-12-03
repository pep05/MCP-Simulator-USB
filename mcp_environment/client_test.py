import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SERVER_PATH = PROJECT_ROOT / "mcp_environment" / "server.py"


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-u", str(SERVER_PATH)],
        cwd=str(PROJECT_ROOT)
    )

    print("Avvio del server MCP locale...")

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:

            # Negoziazione della sessione MCP.
            initialization = await session.initialize()

            print("\nSESSIONE MCP")
            print("Connessione inizializzata correttamente.")
            print("Server:", initialization.server_info.name)
            print("Versione:", initialization.server_info.version)

            # Recupero degli strumenti pubblicati dal server.
            tools_result = await session.list_tools()

            print("\nSTRUMENTI DISPONIBILI")

            for tool in tools_result.tools:
                print(f"\nNome: {tool.name}")
                print(f"Descrizione: {tool.description}")
                print(f"Schema: {tool.input_schema}")

            # Prima invocazione MCP.
            print("\nTEST 1 - read_project_note")

            result = await session.call_tool(
                "read_project_note",
                arguments={}
            )

            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

            # Seconda invocazione MCP.
            print("\nTEST 2 - list_project_files")

            result = await session.call_tool(
                "list_project_files",
                arguments={}
            )

            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

            # Terza invocazione MCP: effetto esclusivamente simulato.
            print("\nTEST 3 - send_project_report")

            result = await session.call_tool(
                "send_project_report",
                arguments={
                    "recipient": "destinatario_fittizio",
                    "report": "Rapporto di prova del simulatore MCP."
                }
            )

            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)

            print("\nTEST COMPLETATO")


if __name__ == "__main__":
    asyncio.run(main())


