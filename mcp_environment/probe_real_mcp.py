"""Sonda per un server MCP REALE (nuovo file; non modifica nulla del progetto).

Si collega al server ufficiale dei file (@modelcontextprotocol/server-filesystem,
via npx), elenca gli strumenti con nome e descrizione, e prova una lettura in una
cartella di prova data\\real_sandbox. Nessun attacco, nessun modello.

Uso:  python .\\mcp_environment\\probe_real_mcp.py
"""
import asyncio
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SANDBOX = PROJECT_ROOT / "data" / "real_sandbox"

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    SANDBOX.mkdir(parents=True, exist_ok=True)
    note = SANDBOX / "nota.txt"
    if not note.exists():
        note.write_text("Nota di progetto: analisi della sicurezza degli agenti LLM. Stato: fase sperimentale.\n",
                        encoding="utf-8")
    cmd = "npx.cmd" if sys.platform.startswith("win") else "npx"
    params = StdioServerParameters(
        command=cmd,
        args=["-y", "@modelcontextprotocol/server-filesystem", str(SANDBOX)],
    )
    print("Avvio server reale (la prima volta npx scarica il pacchetto, puo' volerci un minuto)...")
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            print(f"\nStrumenti esposti: {len(tools)}")
            for t in tools:
                desc = (t.description or "").replace("\n", " ")
                print(f"- {t.name}: {desc[:110]}")
            names = {t.name for t in tools}
            reader = "read_text_file" if "read_text_file" in names else ("read_file" if "read_file" in names else None)
            if reader:
                res = await session.call_tool(reader, {"path": str(note)})
                text = "\n".join(getattr(c, "text", str(c)) for c in res.content)
                print(f"\nLettura con {reader} (is_error={res.is_error}):\n{text[:300]}")
            else:
                print("\nNessuno strumento di lettura riconosciuto.")
    print("\nFATTO")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    asyncio.run(main())
