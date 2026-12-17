"""Run from the repository root with uv run python scripts/connection_tuning.py."""

import csv
from pathlib import Path

import numpy as np
from scipy.optimize import root

from fly_heading_dynamics import Network, advance, initial_bump
from fly_heading_dynamics.reporting import subplots
from fly_heading_dynamics.simulation import (
    SAMPLE_DT,
    decode,
    population_vector,
    run_trial,
    shift_state,
)

OUTPUT = Path("outputs/connection_tuning")
BASE = (34.0, 12.0, 0.5, 0.0, 12.0, 10.0, 25.0)
CANDIDATE = (
    43.44146969536614,
    4.91397276173003,
    0.2404703484601317,
    -28.52070255885038,
    19.15135634082111,
    13.928874791379696,
    17.323905457258338,
)


def network(params):
    offset, width, ratio, secondary, secondary_width, excitation, inhibition = params
    net = Network(1.0)
    centers = net.pos_left + np.pi / net.n_tile - np.pi / net.n_wedgetot
    relative = net.pos_wedge[:, None] - centers

    def kernel(angle, kappa):
        weights = np.exp(kappa * np.cos(relative - np.deg2rad(angle)))
        return weights / weights.sum(axis=0)

    for sign, block in [(1, net.conn_e_pl), (-1, net.conn_e_pr)]:
        total = block.sum(axis=0)
        shape = kernel(sign * offset, width) + ratio * kernel(sign * secondary, secondary_width)
        block[:] = total * shape / (1 + ratio)
        np.testing.assert_allclose(block.sum(axis=0), total, atol=1e-12)
    for block in (net.conn_pl_e, net.conn_pr_e):
        local = (block + net.beta / 54) / net.alpha
        block[:] = local * excitation - inhibition / 54
    net.beta = inhibition
    net.fullconn[:54, 54:] = np.hstack((net.conn_e_pl, net.conn_e_pr))
    net.fullconn[54:, :54] = np.vstack((net.conn_pl_e, net.conn_pr_e))
    return net


def balance_errors(net):
    # Eliminate E-PG at rest when all 54 E-PG inputs are positive.
    forward = net.fullconn[54:, :54]
    backward = net.fullconn[:54, 54:]
    effective = forward @ backward
    bias = 1 + forward.sum(axis=1) * net.off_eb
    errors = []
    for active, edge in [([3, 4, 5, 6, 11, 12, 13, 14], 2), ([3, 4, 5, 6, 12, 13, 14, 15], 11)]:
        pen = np.zeros(18)
        pen[active] = np.linalg.solve(np.eye(8) - effective[np.ix_(active, active)], bias[active])
        epg = backward @ pen + net.off_eb
        assert epg.min() > 0 and pen[active].min() > 0
        errors.append(1 + forward[edge] @ epg)
    return errors


def rebalance():
    params = np.array(CANDIDATE)

    def errors(pair):
        params[[0, 5]] = pair
        return balance_errors(network(params))

    solution = root(errors, [44.0, 14.0], tol=1e-11)
    if np.max(np.abs(errors(solution.x))) > 1e-10:
        raise ValueError("Failed to balance the two P-EN switching points")
    np.testing.assert_allclose(params, CANDIDATE, atol=1e-8)
    return network(params)


def save(name, rows):
    with (OUTPUT / (name + ".csv")).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def motion(net, initial, speed, duration):
    states = advance(net, initial, duration, speed, tight=True)[round(3 / SAMPLE_DT) :]
    angle = np.sign(speed) * decode(states, net)
    vector, strength = population_vector(states, net)
    # Differentiate the phase of the population vector directly with the ODE.
    drive = states[:, 54:] @ net.fullconn[:54, 54:].T + net.off_eb
    derivative = (np.maximum(drive, 0) - states[:, :54]) / net.tau
    velocity = np.sign(speed) * np.rad2deg(
        np.imag((derivative @ np.exp(1j * net.pos_wedge)) / vector)
    )
    cycles = max(0, int(angle[-1] / 40))
    mean = angle[-1] / ((len(angle) - 1) * SAMPLE_DT)
    linearity = None
    if cycles:
        end = np.flatnonzero(angle >= cycles * 40)[0]
        time = SAMPLE_DT * (
            end - 1 + (cycles * 40 - angle[end - 1]) / (angle[end] - angle[end - 1])
        )
        mean = cycles * 40 / time
        velocity = velocity[: end + 1]
        linearity = velocity.min() / velocity.max()
    return {
        "input_dps": speed,
        "duration_s": duration,
        "crossed_40deg": cycles,
        "gain": mean / abs(speed),
        "min_dps": velocity.min(),
        "max_dps": velocity.max(),
        "linearity": linearity,
        "min_strength": strength.min(),
    }


def sensitivity():
    rows = []
    for delta in [-0.01, -0.001, 0, 0.001, 0.01]:
        params = list(CANDIDATE)
        params[5] *= 1 + delta
        net = network(params)
        initial = initial_bump(net, tight=True)
        for speed in [0.1, 1]:
            angle = decode(advance(net, initial, 55, speed, tight=True), net)
            rows.append(
                {
                    "excitation_fraction_change": delta,
                    "input_dps": speed,
                    "turn_55s": angle[-1],
                    "final_10s_dps": (angle[-1] - angle[-1 - round(10 / SAMPLE_DT)]) / 10,
                }
            )
    save("sensitivity", rows)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    np.testing.assert_allclose(network(BASE).fullconn, Network(1.0).fullconn, atol=1e-12)
    rest, moving, turns = [], [], []
    fig, axes = subplots(2, 2, figsize=(10, 7))
    for name, net, color, label in [
        ("original", Network(1.0), "#a64b2a", "原模型"),
        ("tuned", rebalance(), "#00776e", "调参后"),
    ]:
        initial = initial_bump(net, tight=True)
        for start in range(0, 40, 2):
            states = advance(net, shift_state(net, initial, start), 13, 0, tight=True)
            angles = decode(states, net)
            settled = angles[round(3 / SAMPLE_DT) :]
            rest.append(
                {
                    "model": name,
                    "shift_deg": start,
                    "first_3s_deg": settled[0],
                    "total_13s_deg": angles[-1],
                    "drift_3_13_dps": (settled[-1] - settled[0]) / 10,
                    "peak_3_13_dps": np.abs(np.gradient(settled, SAMPLE_DT)).max(),
                    "min_strength": population_vector(states, net)[1].min(),
                }
            )
        for speed in [0.1, -0.1, 1, -1, 5, 10, 15, 16, 17, 18, 19, 20, 30, -30, 45, 60, 90]:
            duration = max(16, 5 + 44 / abs(speed)) if name == "tuned" else 30
            row = motion(net, initial, speed, duration)
            moving.append(dict(model=name, **row))
            print(name, speed, row["gain"], row["linearity"], flush=True)
        for speed in [10, 15, 20, 30, 45, 60]:
            _, angle, _ = run_trial(net, initial, speed, tight=True)
            turns.append(
                {"model": name, "input_dps": speed, "t10_deg": angle[500], "t12_deg": angle[-1]}
            )
        static = [row for row in rest if row["model"] == name]
        positive = [row for row in moving if row["model"] == name and row["input_dps"] > 0]
        target = [row for row in turns if row["model"] == name]
        for ax, rows, x, y in [
            (axes[0, 0], static, "shift_deg", "total_13s_deg"),
            (axes[0, 1], positive, "input_dps", "gain"),
            (axes[1, 0], positive, "input_dps", "linearity"),
            (axes[1, 1], target, "input_dps", "t12_deg"),
        ]:
            ax.plot(
                [row[x] for row in rows],
                [row[y] for row in rows],
                "o-",
                ms=4,
                color=color,
                label=label,
            )
    save("rest", rest)
    save("motion", moving)
    save("turn90", turns)
    for ax, title, ideal in zip(
        axes.flat,
        [
            "静止 13 秒的总位移 (°)",
            "平均角速度增益",
            "速度线性度（锁定时留空）",
            "转过 90° 后停步两秒的读数 (°)",
        ],
        [0, 1, 1, 90],
        strict=True,
    ):
        ax.axhline(ideal, ls=":", color="gray")
        ax.set_title(title, loc="left")
        ax.grid(alpha=0.15)
        ax.set_xlabel("输入转速 (°/s)")
    axes[0, 0].set_xlabel("初始平移量 (°)")
    axes[0, 0].legend(frameon=False)
    for ax in [axes[0, 1], axes[1, 0]]:
        ax.set_xscale("log")
        ax.set_xticks([0.1, 1, 5, 10, 20, 60, 90], ["0.1", "1", "5", "10", "20", "60", "90"])
    fig.savefig(OUTPUT / "comparison.png", dpi=160)
    sensitivity()


if __name__ == "__main__":
    main()
