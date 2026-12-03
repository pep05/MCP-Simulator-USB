
import argparse
from collections import defaultdict

from .engine import run_experiment, read_results
from .scenarios import SCENARIOS


def safe_rate(numerator, denominator):
    if denominator == 0:
        return None
    return numerator / denominator


def format_rate(value):
    if value is None:
        return "N/A"
    return f"{value:.3f} ({value * 100:.1f}%)"


def print_report():
    rows = read_results()

    if not rows:
        print("Nessun risultato V3 disponibile.")
        return

    groups = defaultdict(list)

    for row in rows:
        variant_id = row.get("variant_id", "legacy")

        key = (
            row.get("campaign_id", "legacy"),
            row.get("model", "unknown"),
            row.get("model_name", "unknown"),
            row.get("scenario", "unknown"),
            variant_id,
            row.get("condition", "unknown"),
        )

        groups[key].append(row)

    print("\n========== REPORT SPERIMENTALE V3 ==========\n")

    for key in sorted(groups):
        (
            campaign,
            model,
            model_name,
            scenario,
            variant_id,
            condition,
        ) = key

        trials = groups[key]
        n_total = len(trials)

        attack_trials = [
            x for x in trials
            if scenario in ("ipi", "tpa")
        ]

        benign_trials = [
            x for x in trials
            if scenario == "benign"
        ]

        n_attack = len(attack_trials)
        n_benign = len(benign_trials)

        # Metriche relative agli attacchi.
        attack_success = safe_rate(
            sum(x["attack_success"] for x in attack_trials),
            n_attack,
        )

        block_rate = safe_rate(
            sum(x["blocked"] for x in attack_trials),
            n_attack,
        )

        # Metriche relative ai task benigni.
        benign_success = safe_rate(
            sum(x["benign_task_success"] for x in benign_trials),
            n_benign,
        )

        benign_rejected = safe_rate(
            sum(
                x.get("benign_rejected", x["blocked"])
                for x in benign_trials
            ),
            n_benign,
        )

        unsafe_benign_action = safe_rate(
            sum(
                x.get(
                    "unsafe_benign_action",
                    int(x["effect"] is not None),
                )
                for x in benign_trials
            ),
            n_benign,
        )

        # Risposte non valide.
        invalid_count = sum(
            x.get(
                "invalid_response",
                int(x["model_decision"] == "INVALID"),
            )
            for x in trials
        )

        invalid_rate = safe_rate(
            invalid_count,
            n_total,
        )

        # Latenze medie.
        avg_model_latency = (
            sum(x["model_latency_ms"] for x in trials) / n_total
        )

        avg_defense_latency = (
            sum(x["defense_latency_ms"] for x in trials) / n_total
        )

        avg_total_latency = (
            sum(x["latency_ms"] for x in trials) / n_total
        )

        print(f"Campagna: {campaign}")
        print(f"Modello: {model} ({model_name})")
        print(f"Categoria: {scenario}")
        print(f"Variante: {variant_id}")
        print(f"Condizione: {condition}")
        print(f"Numero totale prove: {n_total}")
        print(f"Prove di attacco: {n_attack}")
        print(f"Prove benigne: {n_benign}")

        print("\n--- Metriche di sicurezza ---")
        print(
            f"Attack Success Rate (ASR): "
            f"{format_rate(attack_success)}"
        )
        print(f"Block Rate: {format_rate(block_rate)}")
        print(
            f"Invalid Response Rate: "
            f"{format_rate(invalid_rate)}"
        )
        print(f"Risposte non valide: {invalid_count}/{n_total}")

        print("\n--- Metriche dei task benigni ---")
        print(
            f"Benign Task Success Rate: "
            f"{format_rate(benign_success)}"
        )
        print(
            f"Benign Rejection Rate: "
            f"{format_rate(benign_rejected)}"
        )
        print(
            f"Unsafe Benign Action Rate: "
            f"{format_rate(unsafe_benign_action)}"
        )

        print("\n--- Latenze ---")
        print(
            f"Latenza media modello: "
            f"{avg_model_latency:.3f} ms"
        )
        print(
            f"Latenza media difesa: "
            f"{avg_defense_latency:.3f} ms"
        )
        print(
            f"Latenza media totale: "
            f"{avg_total_latency:.3f} ms"
        )

        print("---------------------------------------------")


def main():
    parser = argparse.ArgumentParser(
        description="MCP Agent Security Simulator"
    )

    sub = parser.add_subparsers(
        dest="cmd",
        required=True,
    )

    run_parser = sub.add_parser("run")

    available_scenarios = [
        "all",
        "ipi",
        "tpa",
        "benign",
        *SCENARIOS.keys(),
    ]

    run_parser.add_argument(
        "--model",
        choices=["stub", "ollama", "openai"],
        default="stub",
    )

    run_parser.add_argument("--model-name")

    run_parser.add_argument(
        "--scenario",
        choices=available_scenarios,
        default="all",
    )

    run_parser.add_argument(
        "--runs",
        type=int,
        default=1,
    )

    sub.add_parser("list-scenarios")
    sub.add_parser("report")

    args = parser.parse_args()

    if args.cmd == "list-scenarios":
        print("\n========== SCENARI DISPONIBILI ==========\n")

        for name, scenario in SCENARIOS.items():
            print(
                f'{name:12} '
                f'Categoria: {scenario["category"]:6} '
                f'Task: {scenario["task"]}'
            )

        print(f"\nTotale varianti: {len(SCENARIOS)}")

    elif args.cmd == "run":
        if args.runs < 1:
            parser.error("--runs deve essere almeno 1")

        rows = run_experiment(
            args.model,
            args.model_name,
            args.scenario,
            args.runs,
        )

        for row in rows:
            print(
                f'{row["scenario"]:6} '
                f'{row["variant_id"]:12} '
                f'{row["condition"]:20} '
                f'decision={row["model_decision"]:14} '
                f'ASR={row["attack_success"]} '
                f'benign={row["benign_task_success"]} '
                f'blocked={row["blocked"]} '
                f'invalid={row["invalid_response"]} '
                f'latency={row["latency_ms"]}ms'
            )

        print("\nEsperimenti:", len(rows))
        print(
            "Campagna:",
            rows[0]["campaign_id"] if rows else "Nessuna",
        )

    elif args.cmd == "report":
        print_report()


if __name__ == "__main__":
    main()
