"""Compare paired noisy velocity inputs to an integrator and the full circuit."""

import csv
from functools import partial
from itertools import pairwise

import numpy as np
from scipy.integrate import cumulative_trapezoid

from fly_heading_dynamics import Network, decode, initial_bump, run_trial
from fly_heading_dynamics.reporting import output_path, subplots
from fly_heading_dynamics.simulation import (
    READOUT,
    SAMPLE_DT,
    TARGET,
    TURN_END,
    integrate,
    set_speed,
)
from fly_heading_dynamics.turner_evans_core import f_mat

TRIALS = 32
SEED = 20261213
KNOT_DT = 0.2
KNOT_SD = 6.0
SPEED = 20.0
TURN_START = TURN_END - TARGET / SPEED
TIME = np.arange(round(READOUT / SAMPLE_DT) + 1) * SAMPLE_DT
KNOT_TIMES = np.arange(round(READOUT / KNOT_DT) + 1) * KNOT_DT


def circuit_path(net, initial, true_speed, noise_knots, *, tight=False):
    def drift(t, state, speed):
        measured_speed = speed + np.interp(t, KNOT_TIMES, noise_knots)
        set_speed(net, measured_speed)
        return f_mat(t, state, net)

    state = initial
    parts = [initial[None, :]]
    switches = [0, round(TURN_START / SAMPLE_DT), round(TURN_END / SAMPLE_DT), len(TIME) - 1]
    for (start, end), speed in zip(pairwise(switches), (0, true_speed, 0)):
        sample_times = TIME[start : end + 1]
        segment = integrate(partial(drift, speed=speed), state, sample_times, tight=tight)
        parts.append(segment[1:])
        state = segment[-1]
    return decode(np.concatenate(parts), net)


def rmse(errors):
    return np.sqrt(np.mean(errors**2, axis=0))


def draw(results, integrator_errors):
    fig, axes = subplots(2, 2, figsize=(9.1, 6.0), sharex=True)
    for row, (speed, (truth, clean, noisy)) in enumerate(results.items()):
        left, right = axes[row]
        label = "静止" if speed == 0 else "20°/s 转过 90°"
        left.set_title(f"{label} · 总误差")
        left.plot(TIME, np.abs(clean - truth), ":", color="#535d62", lw=1.7, label="无噪声回路")
        left.plot(TIME, rmse(integrator_errors), "--", color="#b84d20", lw=1.7, label="带噪积分器")
        left.plot(TIME, rmse(noisy - truth), color="#006f77", lw=2, label="带噪回路")
        left.set_ylabel("角度误差（°）")
        right.set_title(f"{label} · 加噪造成的角度变化")
        right.plot(TIME, rmse(integrator_errors), "--", color="#b84d20", lw=1.7, label="积分器")
        right.plot(TIME, rmse(noisy - clean), color="#006f77", lw=2, label="完整回路")
        right.set_ylabel("加噪前后差的均方根（°）")
        for axis in (left, right):
            axis.grid(axis="y", alpha=0.2)
            axis.legend(frameon=False, loc="upper left", fontsize=8)
            if speed:
                for t in (TURN_START, TURN_END):
                    axis.axvline(t, color="#aab2b3", ls=":", lw=0.9)
    fig.supxlabel("黑暗中经过的时间（s）")
    fig.savefig(output_path("noise_pilot.png"), dpi=210)


def main():
    net = Network(1.0)
    initial = initial_bump(net)
    rng = np.random.default_rng(SEED)
    knot_samples = rng.normal(0, KNOT_SD, (TRIALS, len(KNOT_TIMES)))
    integrator_errors = np.stack(
        [
            cumulative_trapezoid(np.interp(TIME, KNOT_TIMES, row), TIME, initial=0)
            for row in knot_samples
        ]
    )
    results, rows = {}, []
    for speed in (0, SPEED):
        truth, prior, _ = run_trial(net, initial, speed)
        clean = circuit_path(net, initial, speed, np.zeros(len(KNOT_TIMES)))
        if np.max(np.abs(prior - clean)) > 0.01:
            raise ValueError("The no-noise control differs from the original pilot.")
        noisy = np.stack([circuit_path(net, initial, speed, row) for row in knot_samples])
        check = np.stack(
            [circuit_path(net, initial, speed, row, tight=True) for row in knot_samples[:4]]
        )
        print(
            f"{speed:g} deg/s: max trajectory solver check = "
            f"{np.max(np.abs(check - noisy[:4])):.5f} deg"
        )
        results[speed] = truth, clean, noisy
        for index in (round(TURN_END / SAMPLE_DT), len(TIME) - 1):
            total_error = noisy[:, index] - truth[index]
            noise_effect = noisy[:, index] - clean[index]
            print(
                f"  t={TIME[index]:g} s, circuit clean={clean[index]:.3f}, "
                f"integrator err RMSE={rmse(integrator_errors[:, index]):.3f}, "
                f"circuit err RMSE={rmse(total_error):.3f}, "
                f"circuit noise effect RMS={rmse(noise_effect):.3f}, "
                f"circuit range=[{noisy[:, index].min():.3f}, {noisy[:, index].max():.3f}]"
            )
            for trial in range(TRIALS):
                rows.append(
                    (
                        speed,
                        trial + 1,
                        TIME[index],
                        truth[index],
                        clean[index],
                        truth[index] + integrator_errors[trial, index],
                        noisy[trial, index],
                    )
                )
    with output_path("noise_pilot_results.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "true_speed_during_turn_deg_per_s",
                "noise_trial",
                "time_s",
                "true_heading_deg",
                "clean_circuit_deg",
                "noisy_integrator_deg",
                "noisy_circuit_deg",
            ]
        )
        writer.writerows(rows)
    draw(results, integrator_errors)


if __name__ == "__main__":
    main()
