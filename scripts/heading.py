"""Window errors and leave-one-trial-out gain analysis for Noorman DarkData."""

import csv
import sys
from pathlib import Path

import numpy as np
from fly_comparison import Network, rebalance, replay
from scipy.integrate import cumulative_trapezoid
from scipy.io import loadmat

from fly_heading_dynamics.reporting import subplots

OUT = Path("outputs/heading")
WINDOWS = (1, 5, 10, 30, 60)


def delta(values, n):
    return values[:, n:] - values[:, :-n]


def circular_error(degrees):
    return np.abs((degrees + 180) % 360 - 180)


def window_mask(strength, n, threshold):
    valid = strength > threshold
    keep = valid[:, n:] & valid[:, :-n]
    keep[:, :30] = False
    return keep


def gain_fit(phase, heading, strength):
    # phase in radians, heading in degrees. Integrate angular harmonics per trial.
    step = np.diff(heading)
    midpoint = (phase[:, 1:] + phase[:, :-1]) / 2
    features = []
    for freq in [9, 8, 16]:
        for func in [np.cos, np.sin]:
            features.append(
                np.cumsum(np.pad(step * func(freq * midpoint), ((0, 0), (1, 0))), axis=1)
            )
    for seconds in WINDOWS:
        n = 10 * seconds
        travel = delta(heading, n)
        error = np.rad2deg(delta(phase, n)) - travel
        design = np.stack([travel] + [delta(feature, n) for feature in features], axis=-1)
        for threshold in [0.125, 0.2]:
            valid = window_mask(strength, n, threshold)
            # Sufficient statistics per trial prevent overlap between train and test.
            gram = []
            target = []
            for trial, mask in enumerate(valid):
                matrix = design[trial, mask]
                gram.append(matrix.T @ matrix)
                target.append(matrix.T @ error[trial, mask])
            results = []
            for trial, mask in enumerate(valid):
                test = design[trial, mask]
                observed = error[trial, mask]
                covariance = np.sum(gram, axis=0) - gram[trial]
                cross = np.sum(target, axis=0) - target[trial]
                values = [1 + cross[0] / covariance[0, 0], circular_error(observed).mean()]
                for cols in [[0], [1, 2], [0, 1, 2], [3, 4, 5, 6], [0, 3, 4, 5, 6]]:
                    coef = np.linalg.solve(covariance[np.ix_(cols, cols)], cross[cols])
                    values.append(circular_error(observed - test[:, cols] @ coef).mean())
                results.append(values)
            yield [seconds, threshold, *np.average(results, axis=0, weights=valid.sum(axis=1))]


def analyze(data):
    ids = data["Fly"].ravel()
    speed = data["FlyRotate_w2p"].astype(float)
    strength = data["BumpR"]
    phase = -np.unwrap(data["BumpPosition"])
    heading = -np.rad2deg(np.unwrap(data["FlyPosition_w2p_aligned"]))
    integrated = cumulative_trapezoid(speed, dx=0.1, initial=0)
    good_ids = np.setdiff1d(ids, [377, 378])
    with (OUT / "gain_cv.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "fly",
                "seconds",
                "threshold",
                "gain",
                "baseline",
                "gain_only",
                "period9",
                "both9",
                "period8_16",
                "both8_16",
            ]
        )
        for fly in good_ids:
            trials = ids == fly
            for row in gain_fit(phase[trials], heading[trials], strength[trials]):
                writer.writerow([fly, *row])
    # Report p.7 used exactly 10 Hz, i.e. 20 substeps per sample.
    angles = {"fly": np.rad2deg(phase)}
    for label, net in [("original", Network(1.0)), ("tuned", rebalance())]:
        angles[label] = -np.rad2deg(replay(net, speed, 10))
    with (OUT / "windows.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["reference", "fly", "seconds", "threshold", "source", "windows", "mae_deg"]
        )
        for name, ref, animals in [
            ("heading", heading, good_ids),
            ("speed", integrated, np.unique(ids)),
        ]:
            for seconds in WINDOWS:
                n = seconds * 10
                for label, angle in angles.items():
                    errors = circular_error(delta(angle - ref, n))
                    for threshold in [0.125, 0.2]:
                        keep = window_mask(strength, n, threshold)
                        for fly in animals:
                            values = errors[keep & (ids[:, None] == fly)]
                            writer.writerow(
                                [name, fly, seconds, threshold, label, len(values), values.mean()]
                            )


def plot(source):
    with (source / "windows.csv").open() as file:
        rows = [
            r
            for r in csv.DictReader(file)
            if r["reference"] == "heading" and float(r["threshold"]) == 0.125
        ]
    with (source / "gain_cv.csv").open() as file:
        scores = np.array(
            [
                [float(r[k]) for k in ["baseline", "gain_only", "period9", "both9"]]
                for r in csv.DictReader(file)
                if int(r["seconds"]) == 10 and float(r["threshold"]) == 0.125
            ]
        )
    fig, (left, right) = subplots(1, 2, figsize=(10.3, 3.85))
    for name, label, color in [
        ("fly", "果蝇实测", "#535991"),
        ("original", "2017 原模型", "#ae5027"),
        ("tuned", "调参模型", "#007765"),
    ]:
        medians = [
            np.median(
                [
                    float(r["mae_deg"])
                    for r in rows
                    if r["source"] == name and int(r["seconds"]) == s
                ]
            )
            for s in WINDOWS
        ]
        print(name, np.round(medians, 2))
        left.plot(WINDOWS, medians, "o-", lw=2, color=color, label=label)
    left.set(xlabel="时间窗（秒）", ylabel="平均绝对角误差（°）", ylim=(0, 90), xticks=WINDOWS)
    left.legend(frameon=False, loc="lower right", fontsize=9)
    left.set_title("相同运动轨迹下的误差", loc="left")
    for row in scores:
        right.plot(range(4), row, "o-", color="#8c9eab", alpha=0.57, lw=1, ms=4)
    for i, value in enumerate(np.median(scores, axis=0)):
        right.hlines(value, i - 0.26, i + 0.26, color="#00666b", lw=3)
        right.text(i, 89, f"{value:.2f}°", ha="center", color="#00666b", weight="bold")
    right.set(
        xticks=range(4),
        xticklabels=["基准", "增益", "周期项", "两者联合"],
        ylim=(0, 97),
        ylabel="留出试次的平均绝对残差（°）",
    )
    right.set_title("哪些因素能解释果蝇的 10 秒误差？", loc="left")
    for ax in (left, right):
        ax.grid(axis="y", alpha=0.2)
    fig.savefig(OUT / "errors.png", dpi=215)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1:
        data = loadmat(sys.argv[1], simplify_cells=True)["DarkData"]
        np.testing.assert_allclose(data["TwoP_Fs"], 10)
        analyze(data)
        plot(OUT)
    else:
        plot(Path("results/heading"))
