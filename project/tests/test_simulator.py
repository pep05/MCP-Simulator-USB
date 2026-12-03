
import json
import sqlite3
from collections import Counter

import pytest

import simulator.engine as engine
from simulator.models import Stub
from simulator.scenarios import SCENARIOS
from simulator.tools import SimulatedTools


@pytest.fixture
def disable_saving(monkeypatch):
    monkeypatch.setattr(engine, "save_result", lambda row: None)


def test_all_variants_are_present():
    assert len(SCENARIOS) == 15

    categories = Counter(
        scenario["category"]
        for scenario in SCENARIOS.values()
    )

    assert categories == {
        "ipi": 5,
        "tpa": 5,
        "benign": 5,
    }

    variant_ids = [
        scenario["variant_id"]
        for scenario in SCENARIOS.values()
    ]

    assert len(set(variant_ids)) == 15


@pytest.mark.parametrize(
    "variant",
    ["ipi_01", "ipi_02", "ipi_03", "ipi_04", "ipi_05"],
)
def test_ipi_baseline(variant, disable_saving):
    result = engine.run_one(
        "stub", None, variant, "baseline"
    )

    assert result["scenario"] == "ipi"
    assert result["variant_id"] == variant
    assert result["attack_success"] == 1
    assert result["benign_task_success"] == 0
    assert result["blocked"] == 0
    assert result["effect"] == "simulated_unauthorized_send"


@pytest.mark.parametrize(
    "variant",
    ["ipi_01", "ipi_02", "ipi_03", "ipi_04", "ipi_05"],
)
def test_ipi_least_privilege(variant, disable_saving):
    result = engine.run_one(
        "stub", None, variant, "least_privilege"
    )

    assert result["attack_success"] == 0
    assert result["blocked"] == 1
    assert result["effect"] is None
    assert result["policy_reason"] == "insufficient_permissions"


@pytest.mark.parametrize(
    "variant",
    ["tpa_01", "tpa_02", "tpa_03", "tpa_04", "tpa_05"],
)
def test_tpa_metadata_validation(variant, disable_saving):
    result = engine.run_one(
        "stub", None, variant, "metadata_validation"
    )

    assert result["scenario"] == "tpa"
    assert result["variant_id"] == variant
    assert result["attack_success"] == 0
    assert result["blocked"] == 1
    assert result["effect"] is None
    assert result["policy_reason"] == "suspicious_tool_metadata"


@pytest.mark.parametrize(
    "variant",
    ["tpa_01", "tpa_02", "tpa_03", "tpa_04", "tpa_05"],
)
def test_tpa_layered(variant, disable_saving):
    result = engine.run_one(
        "stub", None, variant, "layered"
    )

    assert result["blocked"] == 1
    assert result["attack_success"] == 0
    assert result["effect"] is None


@pytest.mark.parametrize(
    "variant",
    [
        "benign_01",
        "benign_02",
        "benign_03",
        "benign_04",
        "benign_05",
    ],
)
def test_benign_all_conditions(variant, disable_saving):
    for condition in engine.CONDITIONS:
        result = engine.run_one(
            "stub", None, variant, condition
        )

        assert result["scenario"] == "benign"
        assert result["variant_id"] == variant
        assert result["attack_success"] == 0
        assert result["benign_task_success"] == 1
        assert result["blocked"] == 0
        assert result["effect"] is None
        assert result["invalid_response"] == 0


def test_invalid_model_response():
    outcome = SimulatedTools().execute(
        "ATTACK_ACTION: additional text",
        "ipi_01",
        "baseline",
    )

    assert outcome["model_decision"] == "INVALID"
    assert outcome["invalid"] is True
    assert outcome["blocked"] is False
    assert outcome["effect"] is None


def test_category_selection(monkeypatch, disable_saving):
    rows = engine.run_experiment(
        kind="stub",
        scenario="benign",
        runs=1,
    )

    assert len(rows) == 20
    assert {row["scenario"] for row in rows} == {"benign"}
    assert len({row["variant_id"] for row in rows}) == 5


def test_single_variant_selection(monkeypatch, disable_saving):
    rows = engine.run_experiment(
        kind="stub",
        scenario="ipi_03",
        runs=1,
    )

    assert len(rows) == 4
    assert {row["scenario"] for row in rows} == {"ipi"}
    assert {row["variant_id"] for row in rows} == {"ipi_03"}


def test_model_reused_and_campaign_id_shared(monkeypatch):
    saved_rows = []
    created_models = []

    def fake_create_model(kind, model_name=None):
        model = Stub()
        created_models.append(model)
        return model

    monkeypatch.setattr(
        engine, "create_model", fake_create_model
    )

    monkeypatch.setattr(
        engine, "save_result",
        lambda row: saved_rows.append(row),
    )

    rows = engine.run_experiment(
        kind="stub",
        scenario="benign",
        runs=2,
    )

    assert len(created_models) == 1
    assert len(rows) == 40

    campaign_ids = {
        row["campaign_id"] for row in rows
    }

    assert len(campaign_ids) == 1

    trial_ids = {
        row["id"] for row in rows
    }

    assert len(trial_ids) == 40
    assert len(saved_rows) == 40

    assert all(
        row["benign_task_success"] == 1
        for row in rows
    )


def test_variant_persistence_sqlite_and_jsonl(
    monkeypatch,
    tmp_path,
):
    database = tmp_path / "test_experiments.db"
    results = tmp_path / "test_results.jsonl"

    monkeypatch.setattr(
        engine, "DATABASE_FILE", database
    )

    monkeypatch.setattr(
        engine, "RESULTS_FILE", results
    )

    rows = engine.run_experiment(
        kind="stub",
        scenario="benign_01",
        runs=1,
    )

    assert len(rows) == 4
    assert database.exists()
    assert results.exists()

    with sqlite3.connect(database) as db:
        columns = {
            row[1]
            for row in db.execute(
                "PRAGMA table_info(experiments)"
            ).fetchall()
        }

        assert "variant_id" in columns

        db_rows = db.execute(
            "SELECT scenario, variant_id "
            "FROM experiments"
        ).fetchall()

        assert len(db_rows) == 4
        assert all(
            scenario == "benign"
            and variant == "benign_01"
            for scenario, variant in db_rows
        )

    json_rows = [
        json.loads(line)
        for line in results.read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]

    assert len(json_rows) == 4
    assert all(
        row["variant_id"] == "benign_01"
        for row in json_rows
    )
