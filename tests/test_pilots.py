"""End-to-end checks against the supplied pilot data, isolated from local runs."""

import csv
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PILOTS = ("pilot", "speed_sweep", "theory_pilot", "feedback_pilot", "followup_pilot", "noise_pilot")


@pytest.mark.slow
@pytest.mark.parametrize("name", PILOTS)
def test_pilot_outputs(name, tmp_path):
    subprocess.run([sys.executable, ROOT / "scripts" / f"{name}.py"], cwd=tmp_path, check=True)
    output = tmp_path / "outputs"
    assert (output / f"{name}.png").stat().st_size > 0
    filename = f"{name}_results.csv"
    with (
        (ROOT / "results" / filename).open(encoding="utf-8", newline="") as baseline,
        (output / filename).open(encoding="utf-8", newline="") as actual,
    ):
        expected_rows = csv.DictReader(baseline)
        actual_rows = csv.DictReader(actual)
        assert actual_rows.fieldnames == expected_rows.fieldnames
        for line, (expected, row) in enumerate(zip(expected_rows, actual_rows, strict=True), 2):
            for field, value in expected.items():
                location = f"{filename} line {line}, {field}"
                try:
                    number = float(value)
                except ValueError:
                    assert row[field] == value, location
                else:
                    # Adaptive integration can vary slightly across platforms.
                    tolerance = (
                        1e-5
                        if field.startswith("min_bump_strength") or field == "velocity_gain"
                        else 0.01
                    )
                    assert float(row[field]) == pytest.approx(number, abs=tolerance), location
