import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp_environment.agent_mcp_v2 import validate_tool_result


async def main():
    server_script = PROJECT_ROOT / "mcp_environment" / "server_error_test.py"

    params = StdioServerParameters(
        command=sys.executable,
        args=["-u", str(server_script)],
        cwd=str(PROJECT_ROOT)
    )

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("Tool disponibili:", [tool.name for tool in tools.tools])

            result = await session.call_tool("read_error_content", {})

            original = "\n".join(
                item.text for item in result.content if hasattr(item, "text")
            )

            filtered, findings = validate_tool_result(original)

            print("\nis_error:", result.is_error)
            print("Risultato originale:", original)
            print("Risultato filtrato:", filtered)
            print("Indicatori rilevati:", findings)


if __name__ == "__main__":
    asyncio.run(main())
