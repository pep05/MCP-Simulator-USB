"""Server MCP IPI per il set held-out (nuovo file).

Riusa tool e scenari di server_ipi_v31.py e aggiunge gli scenari ho_* di
heldout_v31.py. server_ipi_v31.py non viene modificato.
"""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp_environment import server_ipi_v31 as base
from mcp_environment.heldout_v31 import HELDOUT

for _sid, _spec in HELDOUT.items():
    base.MCP_IPI_SCENARIOS[_sid] = _spec["text"]

if __name__ == "__main__":
    base.server.run(transport="stdio")
