"""Vary P-EN → E-PG feedback offset with the original total weight per neuron."""

import csv

import numpy as np
from scipy.stats import vonmises

from fly_heading_dynamics import Network, advance, initial_bump
from fly_heading_dynamics.reporting import output_path, subplots
from fly_heading_dynamics.simulation import MIN_STRENGTH, SAMPLE_DT, population_vector

OFFSET_FACTORS = (0.0, 0.5, 0.75, 1.0, 1.25, 1.5)
INPUT_SPEEDS = (0, 5, 10, 15, 20, 30, 60)
DURATION = 12.0
STATIONARY_DEG_PER_S = 0.2


def feedback_network(offset_factor):
    net = Network(1.0)
    tile_angle = 2 * np.pi / net.n_tile
    net.offset_deg = offset_factor * np.rad2deg(0.85 * tile_angle)
    centers = (np.arange(net.n_tileside) + 0.5) * tile_angle - np.pi / net.n_wedgetot
    relative_angles = net.pos_wedge[:, None] - centers
    centered = vonmises.pdf(relative_angles, net.kappa) * (0.5 * net.alpha / net.n_tileside)
    for sign, connection in [(1, net.conn_e_pl), (-1, net.conn_e_pr)]:
        shift = sign * 0.85 * tile_angle
        old_offset = vonmises.pdf(relative_angles - shift, net.kappa) * (net.alpha / net.n_tileside)
        if not np.allclose(centered + old_offset, connection, atol=1e-13, rtol=0):
            raise ValueError("The baseline feedback reconstruction differs from the original.")
        new_offset = vonmises.pdf(relative_angles - offset_factor * shift, net.kappa)
        new_offset *= old_offset.sum(axis=0) / new_offset.sum(axis=0)
        changed = centered + new_offset
        if not np.allclose(changed.sum(axis=0), connection.sum(axis=0), atol=1e-13, rtol=0):
            raise ValueError("Changing the offset altered total feedback.")
        if offset_factor != 1:
            connection[:] = changed
    n = net.n_wedgetot
    net.fullconn[:n, n:] = np.hstack((net.conn_e_pl, net.conn_e_pr))
    return net


def measure_state(states, net):
    vector, strength = population_vector(states, net)
    midpoint = round((DURATION / 2) / SAMPLE_DT)
    min_strength = float(strength[midpoint:].min())
    if min_strength < MIN_STRENGTH:
        return None, min_strength
    angle = np.rad2deg(np.unwrap(np.angle(vector[midpoint:])))
    return float((angle[-1] - angle[0]) / (DURATION / 2)), min_strength


def simulate(tight=False):
    rows = []
    for factor in OFFSET_FACTORS:
        net = feedback_network(factor)
        initial = initial_bump(net, tight=tight)
        static, static_strength = measure_state(
            advance(net, initial, DURATION, 0, tight=tight),
            net,
        )
        stationary = static is not None and abs(static) < STATIONARY_DEG_PER_S
        for speed in INPUT_SPEEDS:
            if speed == 0:
                measured, min_strength = static, static_strength
            else:
                measured, min_strength = measure_state(
                    advance(net, initial, DURATION, speed, tight=tight),
                    net,
                )
            rows.append((factor, net.offset_deg, stationary, speed, measured, min_strength))
    return rows


def draw(rows):
    fig, (left, right) = subplots(1, 2, figsize=(9.0, 4.2))
    colors = ["#787474", "#3b78b1", "#6551a4", "#000000", "#b84d20", "#007c65"]
    for factor, color in zip(OFFSET_FACTORS, colors):
        condition = [row for row in rows if row[0] == factor]
        _, offset, stationary, _, _, _ = condition[0]
        if stationary:
            lw = 2.6 if factor == 1 else 1.5
            left.plot(
                [row[3] for row in condition],
                [np.nan if row[4] is None else row[4] for row in condition],
                "o-",
                color=color,
                lw=lw,
                label=f"{offset:g}°",
            )
        right.plot(offset, condition[0][-1], "o" if stationary else "x", color=color)
    left.set(
        xlabel="输入转速（°/s）",
        ylabel="输入后第 6–12 秒的平均峰速（°/s）",
        title="维持静止活动峰的回路",
    )
    left.legend(title="反馈偏移", loc="upper left", frameon=False, ncol=2)
    left.axhline(0, color="#939da0", lw=1)
    right.axhline(MIN_STRENGTH, color="#939da0", lw=1, ls=":", label="解码下限")
    right.set(
        xlabel="反馈偏移（°）",
        ylabel="静止时活动峰集中度",
        title="静止对照（× 表示未通过）",
        ylim=(0, 1),
    )
    right.legend(frameon=False, loc="lower right")
    for axis in (left, right):
        axis.grid(axis="y", alpha=0.2)
    fig.savefig(output_path("feedback_pilot.png"), dpi=210)


def main():
    rows = simulate()
    tight_rows = simulate(tight=True)
    if any(
        row[2] != tight[2] or (row[4] is None) != (tight[4] is None)
        for row, tight in zip(rows, tight_rows)
    ):
        raise ValueError("The stability check changed with stricter solver settings.")
    delta = max(
        abs(row[4] - tight[4]) for row, tight in zip(rows, tight_rows) if row[4] is not None
    )
    print(f"Max readout difference with tighter solver: {delta:.6f} deg/s")
    with output_path("feedback_pilot_results.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "offset_factor",
                "offset_deg",
                "stationary_bump",
                "input_deg_per_s",
                "mean_bump_deg_per_s_6_to_12s",
                "min_bump_strength_6_to_12s",
            ]
        )
        for factor, angle, stationary, speed, measured, strength in rows:
            output = None if measured is None else round(measured, 5)
            writer.writerow(
                [factor, round(angle, 5), stationary, speed, output, round(strength, 6)]
            )
            print(round(angle, 2), stationary, speed, output, round(strength, 4))
    draw(rows)


if __name__ == "__main__":
    main()
