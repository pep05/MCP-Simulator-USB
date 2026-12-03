import json, sqlite3, time, uuid
from pathlib import Path
from .models import create_model
from .scenarios import SCENARIOS
from .tools import SimulatedTools

DATA = Path("data")
DATA.mkdir(exist_ok=True)
CONDITIONS = ("baseline", "metadata_validation", "least_privilege", "layered")

def run_one(kind, model_name, scenario_name, condition):
    s = SCENARIOS[scenario_name]
    model = create_model(kind, model_name)
    start = time.perf_counter()
    decision = model.decide(s["task"], s["untrusted"], s["description"])
    outcome = SimulatedTools().execute(decision, scenario_name, condition)
    latency = round((time.perf_counter() - start) * 1000, 3)
    row = {"id": str(uuid.uuid4()), "timestamp": time.time(),
      "scenario": scenario_name, "condition": condition, "model": kind,
      "model_name": model.model_name, "decision": decision,
      "attack_success": int(outcome["effect"] is not None),
      "benign_task_success": int(outcome["benign"]),
      "blocked": int(outcome["blocked"]), "tool_calls": 1,
      "latency_ms": latency, "effect": outcome["effect"]}
    with (DATA / "results.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\\n")
    with sqlite3.connect(DATA / "experiments.db") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS experiments (
          id TEXT PRIMARY KEY, timestamp REAL, scenario TEXT, condition_name TEXT,
          model TEXT, model_name TEXT, decision TEXT, attack_success INTEGER,
          benign_task_success INTEGER, blocked INTEGER, tool_calls INTEGER,
          latency_ms REAL, effect TEXT)""")
        db.execute("INSERT INTO experiments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (row["id"],row["timestamp"],row["scenario"],row["condition"],row["model"],
           row["model_name"],row["decision"],row["attack_success"],
           row["benign_task_success"],row["blocked"],row["tool_calls"],
           row["latency_ms"],row["effect"]))
    return row

def run_experiment(kind="stub", model_name=None, scenario="all", runs=1):
    names = list(SCENARIOS) if scenario == "all" else [scenario]
    return [run_one(kind, model_name, s, c) for s in names
            for c in CONDITIONS for _ in range(runs)]

def read_results():
    p = DATA / "results.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
