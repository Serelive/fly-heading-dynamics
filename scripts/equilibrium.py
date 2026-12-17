"""Reproduce the V5 equilibrium checks and the 90 degree demonstration."""

import csv
import itertools
from pathlib import Path

import numpy as np
from connection_tuning import rebalance

from fly_heading_dynamics import Network, advance, decode, initial_bump, run_trial, shift_state
from fly_heading_dynamics.reporting import subplots
from fly_heading_dynamics.simulation import SAMPLE_DT, population_vector
from fly_heading_dynamics.turner_evans_core import f_mat

OUT = Path("outputs/equilibrium")


def vertices(net):
    forward = net.fullconn[54:, :54]
    feedback = net.fullconn[:54, 54:]
    effective = forward @ feedback
    bias = 1 + forward.sum(axis=1) * net.off_eb
    pair = []
    for active in [[3, 4, 5, 6, 11, 12, 13, 14], [3, 4, 5, 6, 12, 13, 14, 15]]:
        pen = np.zeros(18)
        pen[active] = np.linalg.solve(np.eye(8) - effective[np.ix_(active, active)], bias[active])
        pair.append(np.r_[feedback @ pen + net.off_eb, pen])
    return np.array([shift_state(net, point, 40 * i) for i in range(10) for point in pair][:19])


def check_segments(net, points):
    bias = np.r_[np.full(54, net.off_eb), np.ones(18)]
    rates = np.r_[np.ones(54), np.full(18, 1.2)] / net.tau
    phase = np.rad2deg(np.unwrap(np.angle(population_vector(points, net)[0])))
    np.testing.assert_allclose(points[0], points[-1], atol=1e-12)
    np.testing.assert_allclose(np.diff(phase), 20, atol=1e-10)
    for index, (start, end) in enumerate(itertools.pairwise(points)):
        active = (start + end) > 0
        jacobian = (active[:, None] * net.fullconn - np.eye(72)) * rates[:, None]
        eigen = np.linalg.eigvals(jacobian)
        neutral = np.argmin(abs(eigen))
        violation = 0
        for point in (start, end):
            drive = net.fullconn @ point + bias
            violation = max(violation, -drive[active].min(), drive[~active].max())
        residual = max(abs(f_mat(0, point, net)).max() for point in np.linspace(start, end, 101))
        yield {
            "segment": index + 1,
            "start_deg": phase[index] - phase[0],
            "end_deg": phase[index + 1] - phase[0],
            "max_residual": residual,
            "boundary_violation": violation,
            "neutral_abs": abs(eigen[neutral]),
            "largest_transverse_real": np.delete(eigen, neutral).real.max(),
        }


def draw(net, points):
    fig, axes = subplots(1, 2, figsize=(9.6, 3.2))
    for model, color, label in [
        (Network(1.0), "#ac4c27", "2017 原模型"),
        (net, "#00756e", "调参后"),
    ]:
        initial = initial_bump(model, tight=True)
        ref, angle, _ = run_trial(model, initial, 10, tight=True)
        times = np.arange(len(angle)) * SAMPLE_DT
        if model is not net:
            axes[0].plot(times, ref, "--", color="#354457", label="理想积分")
        axes[0].plot(times, angle, color=color, lw=2, label=label)
        states = advance(model, initial, 8, 30, tight=True)
        velocity = np.gradient(decode(states, model), SAMPLE_DT)
        axes[1].plot(np.arange(len(velocity)) * SAMPLE_DT, velocity, color=color, lw=2)
    axes[0].axvline(10, color="gray", ls=":")
    axes[0].set(
        xlabel="试次时间 (s)",
        ylabel="解码转角 (°)",
        title="慢转 90° 后，记住了多少？",
        xlim=(0, 12),
    )
    axes[0].legend(frameon=False, fontsize=9)
    axes[1].axhline(30, color="#354457", ls="--")
    axes[1].set(
        xlabel="持续转动时间 (s)",
        ylabel="活动峰速度 (°/s)",
        title="匀速输入 30°/s，峰也匀速吗？",
        xlim=(3, 7),
        ylim=(0, 51),
    )
    fig.savefig(OUT / "intro.png", dpi=210)
    fig, axes = subplots(1, 2, figsize=(9.3, 3.5), gridspec_kw={"width_ratios": [1, 1.5]})
    vector = population_vector(points, net)[0]
    vector *= np.exp(-1j * np.angle(vector[0]))
    axes[0].plot(vector.real, vector.imag, "o-", color="#00756e", ms=4)
    axes[0].set_aspect("equal")
    axes[0].set(xlabel="群体向量实部", ylabel="群体向量虚部", title="18 段平衡状态的投影")
    for start in (0, 10, 18, 30):
        angle = decode(advance(net, shift_state(net, initial, start), 8, 0, tight=True), net)
        axes[1].plot(np.arange(len(angle)) * SAMPLE_DT, angle, label=f"平移 {start}°")
    axes[1].set(
        xlabel="零输入持续时间 (s)",
        ylabel="相对初始读数的位移 (°)",
        title="人工平移后先调整，再维持",
        ylim=(-1.9, 1.6),
    )
    axes[1].legend(ncol=2, loc="lower right", fontsize=9, frameon=False)
    fig.savefig(OUT / "manifold.png", dpi=200)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    net = rebalance()
    points = vertices(net)
    rows = list(check_segments(net, points))
    with (OUT / "segments.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    np.savetxt(OUT / "vertices.csv", points, delimiter=",")
    draw(net, points)
    print("18 segments, max residual:", max(row["max_residual"] for row in rows))
