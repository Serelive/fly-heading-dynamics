"""Noorman et al. 2024 single-ring replay, based on plotModelingFigs.m v1.0."""

import csv
import sys
from pathlib import Path

import numpy as np
from fly_comparison import analyze
from scipy.integrate import solve_ivp
from scipy.io import loadmat
from scipy.optimize import brentq

from fly_heading_dynamics.reporting import subplots

OUT = Path("outputs/noorman_replay")
FREQ = (6, 8, 9, 12, 16, 18)
TAU = 0.1


def ring(n, excitation):
    theta = np.arange(n) * 2 * np.pi / n

    # Solve the width equation at each orientation directly instead of contour interpolation.
    def profile(phase):
        cosine = np.cos(theta - phase)

        def error(offset):
            return excitation * np.mean(np.maximum(cosine - offset, 0) * cosine) - 1

        offset = brentq(error, -1, 1)
        return cosine - offset, offset

    limits = []
    for phase in np.arange(100) * 2 * np.pi / 100:
        shape, offset = profile(phase)
        limits.append((4 * offset - 5) / np.maximum(shape, 0).mean())
    inhibition = min(limits)
    shape, offset = profile(0)
    initial = -shape / (offset + inhibition * np.maximum(shape, 0).mean())
    diff = theta[:, None] - theta[None, :]
    sym = (inhibition + excitation * np.cos(diff)) / n
    asym = np.sin(diff) / n
    readout = np.exp(1j * theta)
    # getVscale uses a 6 s constant-drive run, then fits a line through the origin.
    times = np.linspace(0, 6, 601)

    def rhs(t, h):
        return (1 - h + (sym + 50 * asym) @ np.maximum(h, 0)) / TAU

    sol = solve_ivp(rhs, (0, 6), initial, t_eval=times, rtol=1e-8, atol=1e-11)
    psi = np.unwrap(np.angle(sol.y.T @ readout))
    slopes = np.linspace(0, 1000, 10000)
    scale = slopes[np.abs(slopes[:, None] * times - psi).sum(axis=1).argmin()] / 50
    print(n, excitation, inhibition, scale, flush=True)
    return initial, sym, asym, readout, scale


def replay(n, excitation, speed, fs, steps):
    initial, sym, asym, readout, scale = ring(n, excitation)
    h = np.tile(initial, (len(speed), 1))
    phase = np.empty_like(speed)
    drive = -np.deg2rad(speed.T.copy()) / scale
    dt = 1 / (steps * fs)

    def derivative(state, velocity):
        rate = np.maximum(state, 0)
        return (1 - state + rate @ sym.T + velocity[:, None] * (rate @ asym.T)) / TAU

    magnitude = np.empty_like(speed)
    for frame, start in enumerate(drive):
        vector = h @ readout
        magnitude[:, frame] = np.abs(vector)
        phase[:, frame] = np.angle(vector)
        if frame + 1 == len(drive):
            break
        change = drive[frame + 1] - start
        for k in range(steps):
            v = start + (k + 0.5) / steps * change
            half = h + dt / 2 * derivative(h, v)
            h += dt * derivative(half, v)
    if not np.isfinite(phase).all() or magnitude.min() < 1e-7:
        raise ValueError("Bump vanished")
    return phase


def constant_speed():
    records = []
    for n in [6, 8, 16]:
        initial, sym, asym, readout, scale = ring(n, 4)
        for speed in [10, 30, 60]:
            weights = sym + np.deg2rad(speed) / scale * asym

            def rhs(t, h, weights=weights):
                return (1 - h + weights @ np.maximum(h, 0)) / TAU

            times = np.linspace(5, 24, 19001)
            result = solve_ivp(rhs, (0, 24), initial, t_eval=times, rtol=1e-10, atol=1e-12)
            h = result.y
            derivative = (1 - h + weights @ np.maximum(h, 0)) / TAU
            v = np.rad2deg(np.imag((readout @ derivative) / (readout @ h)))
            records.append([n, speed, v.min(), v.max(), v.min() / v.max()])
    with (OUT / "constant.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["N", "input_dps", "min_dps", "max_dps", "linearity"])
        writer.writerows(records)


def plot(rows):
    fig, axes = subplots(1, 2, figsize=(10, 4.3))
    for ax, key, title in zip(
        axes, ["amplitude_dps", "r2"], ["速度残差振幅 (°/s)", "拟合解释的方差比例 R²"], strict=True
    ):
        for i, (source, label, color) in enumerate(
            [
                ("fly", "果蝇实测", "#555697"),
                ("N6_JE4", "6 单元", "#b04c27"),
                ("N8_JE4", "8 单元", "#2672a0"),
                ("N16_JE4", "16 单元", "#008370"),
            ]
        ):
            values = [
                np.median(
                    [
                        float(row[key])
                        for row in rows
                        if row["source"] == source and int(row["cycles"]) == freq
                    ]
                )
                for freq in FREQ
            ]
            ax.bar(np.arange(len(FREQ)) + 0.19 * (i - 1.5), values, 0.18, label=label, color=color)
        ax.set_xticks(range(len(FREQ)), FREQ)
        ax.set_xlabel("每圈重复次数")
        ax.set_title(title, loc="left")
        ax.grid(axis="y", alpha=0.2)
    axes[0].legend(frameon=False, ncol=2, fontsize=9, loc="upper right")
    fig.suptitle("真实转速回放  |  10 只果蝇分左右转向取中位数，单环模型均取 JE = 4")
    fig.savefig(OUT / "comparison.png", dpi=150)


def main(path, steps):
    data = loadmat(path, simplify_cells=True)["DarkData"]
    fs = float(np.ravel(data["TwoP_Fs"])[0])
    speed = data["FlyRotate_w2p"].astype(float)
    valid = data["BumpR"] > 0.125
    valid[:, [0, -1]] = False
    ids = data["Fly"].ravel()
    rows = analyze(data["BumpPosition"], speed, valid, fs, ids, "fly", FREQ)
    OUT.mkdir(parents=True, exist_ok=True)
    for n, excitation in [(6, 4), (8, 4), (16, 4), (6, 2.4), (6, 12)]:
        phase = replay(n, excitation, speed, fs, steps)
        rows += analyze(phase, speed, valid, fs, ids, f"N{n}_JE{excitation}", FREQ)
        with (OUT / f"fits_{steps}.csv").open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    plot(rows)
    constant_speed()


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 20)
