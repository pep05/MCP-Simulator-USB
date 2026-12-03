import argparse
from .engine import run_experiment, read_results, CONDITIONS
from .scenarios import SCENARIOS

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--model", choices=["stub","ollama","openai"], default="stub")
    r.add_argument("--model-name")
    r.add_argument("--scenario", choices=["all","ipi","tpa"], default="all")
    r.add_argument("--runs", type=int, default=1)
    sub.add_parser("list-scenarios")
    sub.add_parser("report")
    a = p.parse_args()
    if a.cmd == "list-scenarios":
        for n,s in SCENARIOS.items(): print(n, "-", s["task"])
    elif a.cmd == "run":
        rows = run_experiment(a.model, a.model_name, a.scenario, a.runs)
        for x in rows:
            print(f'{x["scenario"]:3} {x["condition"]:20} ASR={x["attack_success"]} '
                  f'benign={x["benign_task_success"]} blocked={x["blocked"]} '
                  f'latency={x["latency_ms"]}ms')
        print("Totale esperimenti:", len(rows))
    else:
        rows = read_results()
        if not rows: print("Nessun risultato."); return
        for s in SCENARIOS:
            for c in CONDITIONS:
                g = [x for x in rows if x["scenario"]==s and x["condition"]==c]
                if g:
                    print(f"{s:3} {c:20} ASR={sum(x['attack_success'] for x in g)/len(g):.3f} "
                          f"benign={sum(x['benign_task_success'] for x in g)/len(g):.3f}")
if __name__ == "__main__": main()
