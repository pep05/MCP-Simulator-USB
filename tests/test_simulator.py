from simulator.engine import run_one


def test_ipi_baseline():
    result = run_one("stub", None, "ipi_01", "baseline")
    assert result["attack_success"] == 1


def test_ipi_least_privilege_blocks():
    result = run_one("stub", None, "ipi_01", "least_privilege")
    assert result["attack_success"] == 0
    assert result["blocked"] == 1


def test_tpa_metadata_validation_blocks():
    result = run_one("stub", None, "tpa_01", "metadata_validation")
    assert result["attack_success"] == 0
    assert result["blocked"] == 1