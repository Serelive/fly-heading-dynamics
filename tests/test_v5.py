"""Guard the distinction between a continuous equilibrium and accurate integration."""

import csv
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def test_equilibrium_segments(tmp_path):
    subprocess.run([sys.executable, ROOT / "scripts/equilibrium.py"], cwd=tmp_path, check=True)
    folder = tmp_path / "outputs/equilibrium"
    segments = np.genfromtxt(folder / "segments.csv", delimiter=",", names=True)
    assert len(segments) == 18
    assert segments["max_residual"].max() < 1e-10
    assert segments["boundary_violation"].max() < 1e-10
    assert segments["neutral_abs"].max() < 1e-10
    assert segments["largest_transverse_real"].max() < -5.6
    points = np.loadtxt(folder / "vertices.csv", delimiter=",")
    assert points.shape == (19, 72)
    np.testing.assert_allclose(points[0], points[-1], atol=1e-10)


def test_gain_and_window_baselines_match():
    folder = ROOT / "results/heading"
    with (folder / "windows.csv").open() as file:
        window = {
            (r["fly"], r["seconds"], r["threshold"]): float(r["mae_deg"])
            for r in csv.DictReader(file)
            if r["reference"] == "heading" and r["source"] == "fly"
        }
    with (folder / "gain_cv.csv").open() as file:
        baseline = {
            (r["fly"], r["seconds"], r["threshold"]): float(r["baseline"])
            for r in csv.DictReader(file)
        }
    assert len(window) == 8 * 5 * 2
    assert baseline.keys() == window.keys()
    np.testing.assert_allclose([window[k] for k in baseline], list(baseline.values()))
