"""Screen two follow-up questions using the same deterministic compass model."""

import csv

import numpy as np

from fly_heading_dynamics import Network, advance, initial_bump, run_phases, shift_state
from fly_heading_dynamics.reporting import output_path, subplots
from fly_heading_dynamics.simulation import SAMPLE_DT, TURN_END

AFTER_STOP = 12.0
OFFSETS = range(0, 41, 5)


def simulate(net, initial, phases, origin, *, tight):
    ideal, decoded, _ = run_phases(
        net, initial, (*phases, (AFTER_STOP, 0)), origin=origin, tight=tight
    )
    return ideal, decoded


def run(tight=False):
    net = Network(1.0)
    state = initial_bump(net, tight=tight)
    origin = np.angle(state[: net.n_wedgetot] @ np.exp(1j * net.pos_wedge))
    orders = {
        "slow_then_fast": ((4, 0), (3, 10), (3, 20)),
        "fast_then_slow": ((4, 0), (3, 20), (3, 10)),
    }
    trials = {}
    for name, phases in orders.items():
        trials[name, 0] = simulate(net, state, phases, origin, tight=tight)
    aligned = advance(net, state, 5.5, 0, tight=tight)[-1]
    for offset in OFFSETS:
        shifted = shift_state(net, aligned, offset)
        # Apply the shift at turn onset so the new state cannot settle first.
        for name, speed in [("start_angle", 20), ("zero_input", 0)]:
            trials[name, offset] = simulate(
                net,
                shifted,
                ((4.5, speed),),
                origin,
                tight=tight,
            )
    return trials


def draw(trials, readouts):
    fig, (left, right) = subplots(1, 2, figsize=(9.5, 3.95))
    colors = ("#006f77", "#b84d20")
    for name, label, color in zip(
        ("slow_then_fast", "fast_then_slow"), ("先慢后快", "先快后慢"), colors
    ):
        ideal, decoded = trials[name, 0]
        time = np.arange(len(ideal)) * SAMPLE_DT
        left.plot(time, decoded, color=color, lw=2, label=label)
        left.plot(time, ideal, color=color, lw=1, ls=":")
    for boundary in (4, 7, 10):
        left.axvline(boundary, color="#b1b7b9", lw=0.8, ls="--")
    left.set(
        xlim=(3.5, 15), ylim=(-4, 101), title="转速顺序", xlabel="时间（s）", ylabel="角度（°）"
    )
    left.legend(frameon=False, loc="upper left", title="点线为理想积分")
    turned = [readouts["start_angle", offset] for offset in OFFSETS]
    starts = np.array([row[0] for row in turned])
    right.plot(starts, starts + 90, ":", color="#535d62", label="理想转过 90°")
    right.plot(starts, [row[2] for row in turned], "o-", color=colors[0], label="刚停步")
    right.plot(starts, [row[4] for row in turned], "s--", color=colors[1], label="停步 12 秒后")
    right.set(
        title="活动峰起始位置", xlabel="转动开始时的角度（°）", ylabel="相对共同原点的角度（°）"
    )
    right.legend(frameon=False, loc="best")
    for axis in (left, right):
        axis.grid(axis="y", alpha=0.2)
    fig.savefig(output_path("followup_pilot.png"), dpi=210)


def main():
    trials = run()
    tight_trials = run(tight=True)
    readouts = {}
    max_delta = 0
    for (name, offset), (ideal, decoded) in trials.items():
        duration = TURN_END if name in ("slow_then_fast", "fast_then_slow") else 4.5
        stop_index = round(duration / SAMPLE_DT)
        second_index = stop_index + round(2 / SAMPLE_DT)
        target = 0 if name == "zero_input" else 90
        if not np.isclose(ideal[stop_index] - ideal[0], target):
            raise ValueError(f"Incorrect commanded angle for {name}.")
        indices = [0, stop_index, second_index, len(decoded) - 1]
        max_delta = max(
            max_delta, np.max(np.abs(decoded[indices] - tight_trials[name, offset][1][indices]))
        )
        readouts[name, offset] = (
            decoded[0],
            ideal[-1],
            decoded[stop_index],
            decoded[second_index],
            decoded[-1],
        )
    _, phase_zero = trials["start_angle", 0]
    _, phase_period = trials["start_angle", 40]
    print(f"Max readout solver difference: {max_delta:.7f} deg")
    print(f"Max trajectory shift check: {np.max(np.abs(phase_period - phase_zero - 40)):.7f} deg")
    with output_path("followup_pilot_results.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "condition",
                "requested_start_deg",
                "decoded_start_deg",
                "ideal_final_deg",
                "at_stop_deg",
                "after_stop_2s_deg",
                "after_stop_12s_deg",
            ]
        )
        for (name, offset), row in readouts.items():
            values = [round(float(value), 5) for value in row]
            writer.writerow([name, offset, *values])
            print(name, offset, *values)
    draw(trials, readouts)


if __name__ == "__main__":
    main()
