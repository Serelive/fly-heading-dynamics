"""Compare equal-angle turns at several speeds with the pilot circuit."""

import csv
from dataclasses import asdict, dataclass

import numpy as np

from fly_heading_dynamics import Network, initial_bump, run_trial
from fly_heading_dynamics.reporting import output_path, subplots
from fly_heading_dynamics.simulation import READOUT, SAMPLE_DT, SPEEDS, TARGET, TURN_END


@dataclass
class Result:
    input_deg_per_s: int
    turn_start_s: float | None
    target_deg: float
    decoded_at_10s_deg: float
    decoded_at_12s_deg: float
    shortfall_at_10s_deg: float | None
    shortfall_at_12s_deg: float | None
    change_in_shortfall_after_stop_deg: float | None


def simulate(tight=False):
    net = Network(1.0)
    initial = initial_bump(net, tight=tight)
    results = {}
    stop_index = round(TURN_END / SAMPLE_DT)
    for speed in (0, *SPEEDS, *(-speed for speed in SPEEDS)):
        direction = int(np.sign(speed))
        start = TURN_END - TARGET / abs(speed) if speed else None
        reference, decoded, _ = run_trial(net, initial, speed, tight=tight)
        if len(decoded) != round(READOUT / SAMPLE_DT) + 1 or not np.allclose(
            reference[[stop_index, -1]], direction * TARGET
        ):
            raise ValueError(f"Turn timing or total angle mismatch for {speed} deg/s.")
        stopped = float(decoded[stop_index])
        final = float(decoded[-1])
        results[speed] = Result(
            speed,
            start,
            direction * TARGET,
            stopped,
            final,
            TARGET - direction * stopped if speed else None,
            TARGET - direction * final if speed else None,
            direction * (stopped - final) if speed else None,
        )
    return results


def draw(results):
    positive = [results[speed] for speed in SPEEDS]
    fig, (top, bottom) = subplots(
        2,
        1,
        figsize=(7.3, 5.3),
        sharex=True,
        gridspec_kw={"height_ratios": [2.25, 1]},
    )
    fig.suptitle("同样转过 90°，模型少算了多少？", fontsize=17, color="#152f39")
    top.plot(
        SPEEDS,
        [row.shortfall_at_10s_deg for row in positive],
        "o-",
        color="#006f77",
        lw=2,
        label="转动结束（第 10 秒）",
    )
    top.plot(
        SPEEDS,
        [row.shortfall_at_12s_deg for row in positive],
        "s--",
        color="#b84d20",
        lw=1.7,
        label="停下 2 秒后（第 12 秒）",
    )
    top.axhline(0, color="#535d62", lw=1, label="理想积分器")
    top.set_ylabel("少算的转角（°）")
    top.legend(frameon=False, loc="upper right")
    bottom.bar(
        SPEEDS,
        [row.change_in_shortfall_after_stop_deg for row in positive],
        width=2.5,
        color="#70838f",
    )
    bottom.axhline(0, color="#535d62", lw=1)
    bottom.set(xlabel="输入角速度（°/s）", ylabel="停步后误差变化（°）", xticks=SPEEDS)
    for axis in (top, bottom):
        axis.set_axisbelow(True)
        axis.grid(axis="y", alpha=0.2)
    fig.savefig(output_path("speed_sweep.png"), dpi=210)


def main():
    results = simulate()
    tight_results = simulate(tight=True)
    max_numerical_delta = max(
        abs(getattr(row, field) - getattr(tight_results[speed], field))
        for speed, row in results.items()
        for field in ("decoded_at_10s_deg", "decoded_at_12s_deg")
    )
    max_direction_delta = max(
        abs(getattr(results[speed], field) + getattr(results[-speed], field))
        for speed in SPEEDS
        for field in ("decoded_at_10s_deg", "decoded_at_12s_deg")
    )
    print(f"Maximum solver difference: {max_numerical_delta:.6f} deg")
    print(f"Maximum left/right symmetry residual: {max_direction_delta:.6f} deg")
    rows = [asdict(row) for row in results.values()]
    with output_path("speed_sweep_results.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(
            {
                name: round(value, 5) if isinstance(value, float) else value
                for name, value in row.items()
            }
            for row in rows
        )
    draw(results)
    for row in results.values():
        print(
            f"{row.input_deg_per_s:3d}: {row.decoded_at_10s_deg:8.3f}"
            f" -> {row.decoded_at_12s_deg:8.3f} deg"
        )


if __name__ == "__main__":
    main()
