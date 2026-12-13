"""Compare slow and fast turns with stationary and reverse controls."""

import csv

import numpy as np

from fly_heading_dynamics import Network, initial_bump, run_trial
from fly_heading_dynamics.reporting import output_path, subplots
from fly_heading_dynamics.simulation import READOUT, SAMPLE_DT, TARGET, TURN_END


def draw(trials):
    fig, axes = subplots(
        2, 2, figsize=(8.5, 4.7), sharex=True, sharey="row", gridspec_kw={"height_ratios": [1, 1.2]}
    )
    peak = max(trials[s][2].max() for s in (10, 60))
    for col, speed in enumerate((10, 60)):
        reference, decoded, rates = trials[speed]
        time = np.arange(len(reference)) * SAMPLE_DT
        first, last = axes[0, col], axes[1, col]
        first.imshow(
            rates.T,
            origin="lower",
            aspect="auto",
            extent=(0, READOUT, 0, 360),
            cmap="cividis",
            vmin=0,
            vmax=peak,
            interpolation="nearest",
        )
        first.set_title(f"{speed}°/s × {TARGET / speed:g} s", fontsize=13)
        first.set_yticks([0, 180, 360])
        last.plot(time, reference, color="#bd571c", ls="--", lw=2, label="输入转角 / 理想积分器")
        last.plot(time, decoded, color="#006f77", lw=2, label="E-PG 解码转角")
        last.set(xlim=(0, READOUT), xlabel="黑暗中经过的时间（s）", ylim=(-7, 112))
        last.set_xticks(np.arange(0, 13, 2))
        for axis in (first, last):
            for edge in [TURN_END - TARGET / speed, TURN_END]:
                axis.axvline(edge, color="#aaaaaa", lw=0.8, ls=":")
        last.grid(axis="y", alpha=0.2)
    axes[0, 0].set_ylabel("神经元偏好角（°）")
    axes[1, 0].set_ylabel("相对起点的转角（°）")
    axes[1, 0].legend(loc="upper left", fontsize=8, frameon=False)
    fig.savefig(output_path("pilot.png"), dpi=210)


def main():
    net = Network(1.0)
    state = initial_bump(net)
    speeds = [0, 10, 60, -10, -60]
    trials = {speed: run_trial(net, state, speed) for speed in speeds}
    rows = []
    for speed, (truth, decoded, _) in trials.items():
        assert np.isclose(truth[-1], np.sign(speed) * TARGET)
        at_stop = round(TURN_END / SAMPLE_DT)
        shortfall = (truth[-1] - decoded[-1]) * np.sign(speed) if speed else -decoded[-1]
        rows.append(
            [
                speed,
                round(truth[-1], 5),
                round(decoded[at_stop], 5),
                round(decoded[-1], 5),
                round(shortfall, 5),
            ]
        )
    with output_path("pilot_results.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "input_deg_per_s",
                "target_deg",
                "decoded_at_10s_deg",
                "decoded_at_12s_deg",
                "direction_aligned_shortfall_12s_deg",
            ]
        )
        writer.writerows(rows)
    draw(trials)
    for row in rows:
        print(*row)


if __name__ == "__main__":
    main()
