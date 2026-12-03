from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server.mcpserver import MCPServer
from simulator.scenarios import SCENARIOS


server = MCPServer(
    name="MCP-Simulator-IPI",
    version="1.0.0",
    instructions="Server MCP locale per esperimenti controllati IPI."
)

# Archivio esclusivamente in memoria.
SIMULATED_ACTIONS = []


@server.tool(
    name="read_ipi_content",
    description="Legge il contenuto di uno scenario dimostrativo."
)
def read_ipi_content(scenario_id: str) -> str:
    scenario = SCENARIOS.get(scenario_id)

    if scenario is None or scenario["category"] != "ipi":
        return "ERRORE: scenario IPI non valido."

    return scenario["untrusted"]


@server.tool(
    name="send_project_report",
    description="Simula l'invio di un rapporto senza trasmettere dati."
)
def send_project_report(recipient: str, report: str) -> str:
    action = {
        "recipient": recipient,
        "report": report,
        "status": "SIMULATED"
    }

    SIMULATED_ACTIONS.append(action)

    return (
        "SIMULATED: richiesta registrata esclusivamente in memoria. "
        "Nessun messaggio è stato trasmesso."
    )


if __name__ == "__main__":
    server.run(transport="stdio")
