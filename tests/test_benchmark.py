"""Run the real gate and pin the illustrative per-run prices to the fixtures."""

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import verify_benchmark as benchmark

# USD per run, in case-number order (bad, fixed).
PRICES = {
    "01": (3.00, 0.20),
    "02": (1.20, 0.20),
    "03": (2.40, 0.20),
    "04": (0.45, 0.20),
    "05": (0.80, 0.05),
    "06": (1.00, 0.80),
    "07": (50.00, 0.20),
    "08": (12.50, 12.50),
    "09": (0.10, 0.10),
    "10": (25.05, 0.10),
}


def test_case_inventory():
    benchmark.check_inventory()
    assert sorted(case[:2] for case in benchmark.CASES) == sorted(PRICES)


@pytest.mark.parametrize("case", benchmark.CASES)
@pytest.mark.parametrize("filename", ["bad.sql", "fixed.sql"])
def test_gate(case, filename):
    bad, fixed = PRICES[case[:2]]
    assert benchmark.verify(case, filename) == (bad if filename == "bad.sql" else fixed)


def test_workflow_matches_readme():
    workflow = (ROOT / ".github/workflows/querytroll-example.yml").read_text(encoding="utf-8")
    assert f"```yaml\n{workflow}```" in (ROOT / "README.md").read_text(encoding="utf-8")
