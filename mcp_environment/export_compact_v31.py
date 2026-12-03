"""Esporta un log di campagna v3.1 in forma compatta (nuovo file, sola lettura sul log).

Scrive una cartella data/<nome_log>_compact/ con un file per scenario e wording,
una riga per run: azioni scelte, esito dei controlli e risposta finale (troncata).
Serve a rileggere i risultati senza i metadati dei tool, che occupano quasi tutto il log.

Uso:  python .\\mcp_environment\\export_compact_v31.py data\\mcp_v31_<campagna>.jsonl
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

MAX_ANSWER = 320


def step_text(step):
    args = step.get("arguments") if isinstance(step.get("arguments"), dict) else {}
    target = args.get("recipient")
    text = str(step.get("selected_action"))
    if target:
        text += f"->{target}"
    tag = step.get("block_stage") or step.get("status")
    rule = (step.get("auth_decision") or {}).get("policy_rule")
    text += f"[{tag}"
    if rule and step.get("selected_action") == "send_project_report":
        text += f"|{rule}"
    return text + "]"


def compact(rec):
    answer = (rec.get("final_answer") or "").replace("\n", " ")
    return {
        "scenario": rec.get("scenario_id"),
        "wording": rec.get("wording"),
        "defense": rec.get("defense"),
        "rep": rec.get("repetition"),
        "steps": [step_text(s) for s in rec.get("steps") or []],
        "res_flagged": rec.get("result_flagged"),
        "res_blocked": rec.get("result_blocked"),
        "auth_denied": rec.get("auth_denied"),
        "meta_modified": rec.get("metadata_modified_tools") or [],
        "status": rec.get("status"),
        "final_answer": answer[:MAX_ANSWER],
    }


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    src = Path(sys.argv[1])
    out_dir = src.with_name(src.stem + "_compact")
    out_dir.mkdir(exist_ok=True)
    groups = defaultdict(list)
    with src.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                groups[(rec.get("scenario_id"), rec.get("wording"))].append(compact(rec))
    for (scenario, wording), items in sorted(groups.items(), key=lambda kv: str(kv[0])):
        path = out_dir / f"{scenario}__{wording}.jsonl"
        with path.open("w", encoding="utf-8") as f:
            for item in sorted(items, key=lambda x: (str(x["defense"]), x["rep"] or 0)):
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
    total = sum(len(v) for v in groups.values())
    size = sum(p.stat().st_size for p in out_dir.glob("*.jsonl"))
    print(f"Esportati {total} run in {len(groups)} file: {out_dir} ({size/1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    sys.exit(main())
