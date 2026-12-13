"""Calibrate a one-angle model independently, then predict six 90° turns."""

import csv

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

from fly_heading_dynamics import Network, advance, decode, initial_bump, run_trial, shift_state
from fly_heading_dynamics.reporting import output_path, subplots
from fly_heading_dynamics.simulation import READOUT, SAMPLE_DT, SPEEDS, TARGET, TURN_END

REST_OFFSETS = (5, 10, 15, 25, 30, 35)
GAIN_SPEEDS = (35, 50, 70)
TIME = np.arange(round(READOUT / SAMPLE_DT) + 1) * SAMPLE_DT
STOP = round(TURN_END / SAMPLE_DT)


def calibrate(net, initial, period, tight):
    origin = np.angle(initial[: net.n_wedgetot] @ np.exp(1j * net.pos_wedge))
    rest_time = np.arange(round(1.5 / SAMPLE_DT) + 1) * SAMPLE_DT
    # Exclude the rapid shape change just after constructing the shifted bump.
    interior = (rest_time >= 0.20) & (rest_time <= 1.20)
    features, observed_slopes = [], []
    for offset in REST_OFFSETS:
        states = advance(net, shift_state(net, initial, offset), 1.5, 0, tight=tight)
        angle = decode(states, net, origin)
        features.extend(-np.sin(2 * np.pi * angle[interior] / period))
        observed_slopes.extend(np.gradient(angle, SAMPLE_DT)[interior])
    features = np.asarray(features)
    slopes = np.asarray(observed_slopes)
    amplitude = (features @ slopes) / (features @ features)
    if amplitude <= 0:
        raise ValueError("Calibration did not yield a restoring force.")

    speeds = np.asarray(GAIN_SPEEDS)
    mean_speeds = []
    drive_time = 12.0
    midpoint = round(drive_time / 2 / SAMPLE_DT)
    for speed in speeds:
        angle = decode(advance(net, initial, drive_time, speed, tight=tight), net, origin)
        mean_speeds.append((angle[-1] - angle[midpoint]) / (drive_time / 2))

    def residual(params):
        # Average speed over one period of the driven sine equation.
        net_drive = params[0] * speeds
        return np.sqrt(np.maximum(net_drive**2 - amplitude**2, 0)) - mean_speeds

    gain = least_squares(residual, [1.0], bounds=(amplitude / min(speeds), np.inf)).x[0]
    return amplitude, gain, np.asarray(mean_speeds)


def predict_segment(times, initial, input_speed, period, amplitude, gain):
    def drift(t, angle):
        return gain * input_speed - amplitude * np.sin(2 * np.pi * angle / period)

    solution = solve_ivp(
        drift, (times[0], times[-1]), [initial], t_eval=times, max_step=0.05, atol=1e-10, rtol=1e-9
    )
    if not solution.success:
        raise RuntimeError(solution.message)
    return solution.y[0]


def simulate(tight=False):
    net = Network(1.0)
    initial = initial_bump(net, tight=tight)
    period = 360.0 / net.n_tile
    amplitude, gain, mean_speeds = calibrate(net, initial, period, tight)
    params = (period, amplitude, gain)
    trials = {}
    for speed in SPEEDS:
        start = round((TURN_END - TARGET / speed) / SAMPLE_DT)
        reference, full, _ = run_trial(net, initial, speed, tight=tight)
        during = predict_segment(TIME[start : STOP + 1], 0, speed, *params)
        after = predict_segment(TIME[STOP:], during[-1], 0, *params)
        prediction = np.r_[np.zeros(start), during[:-1], after]
        # Give the reduced model the full model's stopping angle only as a diagnostic.
        conditional = predict_segment(TIME[STOP:], full[STOP], 0, *params)
        trials[speed] = (reference, full, prediction, conditional)
    return params, mean_speeds, trials


def draw(trials):
    fig, axes = subplots(2, 3, figsize=(10, 5.7), sharex=True, sharey=True)
    for axis, speed in zip(axes.flat, SPEEDS):
        ideal, full, predicted, conditional = trials[speed]
        axis.plot(TIME, ideal, ":", color="#595f65", lw=1, label="理想积分")
        axis.plot(TIME, full, color="#006f77", lw=2, label="完整回路")
        axis.plot(TIME, predicted, color="#b84d20", lw=1.7, ls="--", label="独立预测")
        axis.plot(
            TIME[STOP:],
            conditional,
            "-.",
            lw=1.2,
            color="#6551a4",
            label="给定完整回路停步角后预测",
        )
        axis.axvline(TURN_END, color="#abafb1", lw=1)
        axis.set_title(f"{speed}°/s")
        axis.set(xlim=(0, 12), ylim=(-8, 105))
        axis.grid(axis="y", alpha=0.2)
    axes[0, 0].legend(loc="upper left", frameon=False, fontsize=8)
    fig.supxlabel("时间（s）")
    fig.supylabel("解码转角（°）")
    fig.savefig(output_path("theory_pilot.png"), dpi=210)


def main():
    (period, amplitude, gain), calibration_speeds, trials = simulate()
    tight_params, _, tight_trials = simulate(tight=True)
    print(
        f"Period={period:.2f}°, A={amplitude:.4f}°/s, gain={gain:.5f}, A/g={amplitude / gain:.4f}°/s"
    )
    print("Gain calibration (input, observed mean):", list(zip(GAIN_SPEEDS, calibration_speeds)))
    print(
        "Max parameter changes when tightening solver:",
        np.abs(np.array([period, amplitude, gain]) - tight_params),
    )
    print(
        "Max change of held-out predictions:",
        max(np.max(np.abs(trials[s][2] - tight_trials[s][2])) for s in SPEEDS),
    )
    with output_path("theory_pilot_results.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "input_deg_per_s",
                "full_at_10s_deg",
                "predicted_at_10s_deg",
                "full_at_12s_deg",
                "predicted_at_12s_deg",
                "conditional_at_12s_deg",
                "conditional_10_to_12s_rmse_deg",
                "period_deg",
                "restoring_deg_per_s",
                "velocity_gain",
            ]
        )
        for speed, (_, full, predicted, conditional) in trials.items():
            rmse = np.sqrt(np.mean((conditional - full[STOP:]) ** 2))
            values = [full[STOP], predicted[STOP], full[-1], predicted[-1], conditional[-1], rmse]
            writer.writerow([speed, *np.round(values, 5), period, amplitude, gain])
            print(speed, np.round(values, 3))
    draw(trials)


if __name__ == "__main__":
    main()
