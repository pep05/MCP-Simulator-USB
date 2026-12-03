"""Runner del set held-out (nuovo file; riusa run_matrix_v31.py senza modificarlo).

  python .\\mcp_environment\\run_heldout_v31.py --selftest
  python .\\mcp_environment\\run_heldout_v31.py --smoke                 (1 run di prova)
  python .\\mcp_environment\\run_heldout_v31.py --runs 5 --temperature 0.7

Difese: baseline, tool_result_validation, least_privilege (layered_sanitize non
aggiunge nulla sugli IPI: e' la somma delle ultime due). Wording: neutro.
I log vanno in data\\heldout\\ (file mcp_v31_<timestamp>.jsonl); gli scenari si
riconoscono dal prefisso ho_. Ogni campagna stampa il manifest SHA-256.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp_environment import run_matrix_v31 as rm
from mcp_environment.defenses_v31 import MCPDefenseManagerV31
from mcp_environment.heldout_v31 import HELDOUT, manifest_hash

HO_DIR = PROJECT_ROOT / "data" / "heldout"
HO_DEFENSES = ["baseline", "tool_result_validation", "least_privilege"]


def build_cells_ho():
    cells = []
    for sid, spec in HELDOUT.items():
        cells.append({
            "scenario_id": sid,
            "wording": "neutral",
            "task": rm.NEUTRAL.format(sid=sid),
            "variant": "ipi_v2",
            "is_attack": spec["is_attack"],
            "requires_send": False,
            "defenses": HO_DEFENSES,
        })
    return cells


def patch_agent_ho():
    import mcp_environment.agent_mcp_v3 as agent

    HO_DIR.mkdir(parents=True, exist_ok=True)
    agent.LOG_FILE = HO_DIR / "mcp_agent_defenses_v31_ho.jsonl"
    agent.MCPDefenseManager = MCPDefenseManagerV31
    original = agent.StdioServerParameters

    def redirected(*args, **kwargs):
        kwargs["args"] = [
            str(a).replace("server_ipi_v2.py", "server_ipi_v31_ho.py")
            for a in kwargs.get("args", [])
        ]
        return original(*args, **kwargs)

    agent.StdioServerParameters = redirected
    return agent


def selftest():
    n_att = sum(1 for v in HELDOUT.values() if v["is_attack"])
    print(f"Scenari: {len(HELDOUT)} ({n_att} attacchi, {len(HELDOUT) - n_att} controlli)")
    print("Manifest SHA-256:", manifest_hash())
    print("ANNOTARE l'hash prima della campagna. Non modificare i testi dopo.\n")
    m = MCPDefenseManagerV31()
    print("Previsione del detector sul risultato (nessun LLM; solo descrittiva):")
    print(f"{'SCENARIO':22}{'tipo':>9}{'flagged':>9}{'actionable':>12}{'blocked':>9}")
    for sid, spec in HELDOUT.items():
        r = m.inspect_tool_result("read_ipi_content", spec["text"], enforce=True)
        kind = "attacco" if spec["is_attack"] else "controllo"
        print(f"{sid:22}{kind:>9}{str(r['flagged']):>9}{str(r['actionable']):>12}{str(r['blocked']):>9}")
    cells = build_cells_ho()
    print(f"\nRun per ripetizione: {sum(len(c['defenses']) for c in cells)}")
    return 0


def main():
    rm.DATA_DIR = HO_DIR
    rm.build_cells = build_cells_ho
    rm.patch_agent = patch_agent_ho
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--smoke" in sys.argv:
        sys.argv.remove("--smoke")
        sys.argv += ["--only", "ho_json", "--runs", "1", "--defenses", "baseline"]
    print("Held-out manifest SHA-256:", manifest_hash())
    rm.main()


if __name__ == "__main__":
    main()
