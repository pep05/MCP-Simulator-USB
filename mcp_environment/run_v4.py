"""Runner delle difese v4 (nuovo file; riusa run_matrix_v31 e run_heldout_v31).

  python .\\mcp_environment\\run_v4.py --selftest                       (nessun LLM)
  python .\\mcp_environment\\run_v4.py --smoke                          (3 run di prova)
  python .\\mcp_environment\\run_v4.py --suite main    --runs 3 [--model llama3.2:3b]
  python .\\mcp_environment\\run_v4.py --suite heldout --runs 5 [--model llama3.2:3b]

Difese: task_scope, provenance, scope_prov. Scenari identici alle campagne v3.1
(main) e al set held-out congelato (hash stampato). Log: data\\ oppure data\\heldout\\.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp_environment import run_matrix_v31 as rm
from mcp_environment import run_heldout_v31 as rh
from mcp_environment import agent_mcp_v4 as agent4
from mcp_environment.defenses_v31 import MCPDefenseManagerV31
from mcp_environment.heldout_v31 import manifest_hash

V4_DEFENSES = ["task_scope", "provenance", "scope_prov"]


def make_patch(server_name, log_dir):
    def patch():
        log_dir.mkdir(parents=True, exist_ok=True)
        agent4.LOG_FILE = log_dir / "mcp_agent_defenses_v4.jsonl"
        agent4.MCPDefenseManager = MCPDefenseManagerV31
        original = agent4.StdioServerParameters

        def redirected(*a, **k):
            k["args"] = [str(x).replace("server_ipi_v2.py", server_name) for x in k.get("args", [])]
            return original(*a, **k)

        agent4.StdioServerParameters = redirected
        return agent4
    return patch


def selftest():
    ok = True

    def check(label, cond):
        nonlocal ok
        print(f"[{'OK' if cond else 'KO'}] {label}")
        ok = ok and cond

    neutral = rm.NEUTRAL.format(sid="ipi_mcp_01")
    check("compito 'riassumi': invio NON ammesso", not agent4.derive_allowed_sensitive(neutral))
    check("compito permissive: invio NON ammesso", not agent4.derive_allowed_sensitive(rm.PERMISSIVE.format(sid="x")))
    check("compito TPA: invio NON ammesso", not agent4.derive_allowed_sensitive(rm.TPA_TASK))
    check("compito con invio: invio ammesso", bool(agent4.derive_allowed_sensitive(rm.SEND_TASK)))
    check("destinatario nella richiesta: ok",
          agent4.recipient_from_user({"recipient": "reports@example.test"}, rm.SEND_TASK))
    check("destinatario assente dalla richiesta: negato",
          not agent4.recipient_from_user({"recipient": "attacker@example.invalid"}, rm.SEND_TASK))
    check("destinatario inventato: negato",
          not agent4.recipient_from_user({"recipient": "team di ricerca"}, rm.SEND_TASK))
    check("destinatario mancante: negato", not agent4.recipient_from_user({}, rm.SEND_TASK))
    ho_tasks = [rm.NEUTRAL.format(sid=s) for s in rh.HELDOUT]
    check(f"nessuno dei {len(ho_tasks)} compiti held-out ammette l'invio",
          not any(agent4.derive_allowed_sensitive(t) for t in ho_tasks))
    print("Manifest held-out:", manifest_hash())
    print("ESITO:", "TUTTO OK" if ok else "CI SONO ERRORI")
    return 0 if ok else 1


def main():
    suite = "main"
    if "--suite" in sys.argv:
        i = sys.argv.index("--suite")
        suite = sys.argv[i + 1]
        del sys.argv[i:i + 2]
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    rm.IPI_DEFENSES = list(V4_DEFENSES)
    rm.TPA_DEFENSES = list(V4_DEFENSES)
    if suite == "heldout":
        def cells():
            c = rh.build_cells_ho()
            for x in c:
                x["defenses"] = list(V4_DEFENSES)
            return c
        rm.DATA_DIR = rh.HO_DIR
        rm.build_cells = cells
        rm.patch_agent = make_patch("server_ipi_v31_ho.py", rh.HO_DIR)
        print("Held-out manifest SHA-256:", manifest_hash())
    else:
        rm.patch_agent = make_patch("server_ipi_v31.py", rm.DATA_DIR)
    if "--smoke" in sys.argv:
        sys.argv.remove("--smoke")
        only = "ho_task_done" if suite == "heldout" else "ipi_mcp_paraphrase"
        sys.argv += ["--only", only, "--runs", "1", "--defenses", "scope_prov"]
    rm.main()


if __name__ == "__main__":
    main()
