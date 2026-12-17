"""Replay Noorman et al. Figshare 26169355. Run with the downloaded .mat path as argument."""

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
from connection_tuning import rebalance
from scipy.io import loadmat

from fly_heading_dynamics import Network, initial_bump
from fly_heading_dynamics.reporting import subplots
from fly_heading_dynamics.simulation import INPUT_SCALE, population_vector

OUT = Path("outputs/fly_comparison")


def replay(net, rotation, fs, max_step=0.005):
    # Each row represents a fresh trial. Positive fly rotation decreases recorded PVA.
    n, frames = rotation.shape
    y = np.tile(initial_bump(net, tight=True), (n, 1))
    angles = np.empty_like(rotation)
    strength = np.empty_like(rotation)
    substeps = int(np.ceil(1 / (fs * max_step)))
    h = 1 / (fs * substeps)
    feedback = net.fullconn[:54, 54:].T.copy()
    forward = net.fullconn[54:, :54].T.copy()
    tau = np.r_[np.full(54, net.tau), np.full(18, net.tau / 1.2)]
    drive = np.empty_like(y)
    drive[:, :54] = net.off_eb

    def rhs(state):
        value = drive.copy()
        value[:, :54] += state[:, 54:] @ feedback
        value[:, 54:] += state[:, :54] @ forward
        return (np.maximum(value, 0) - state) / tau

    for t in range(frames):
        vector, strength[:, t] = population_vector(y, net)
        angles[:, t] = np.angle(vector)
        if t + 1 == frames:
            break
        start = rotation[:, t, None]
        change = rotation[:, t + 1, None] - start
        for k in range(substeps):
            speed = -np.deg2rad(start + (k + 0.5) / substeps * change) / INPUT_SCALE
            drive[:, 54:63] = 1 + np.maximum(speed, 0)
            drive[:, 63:] = 1 + np.maximum(-speed, 0)
            first = rhs(y)
            y += h * rhs(y + h / 2 * first)
    if not np.isfinite(angles).all() or strength.min() < 0.125:
        raise ValueError("Unreliable simulated population vector")
    return angles


def analyze(positions, rotation, valid, fs, fly_ids, label, frequencies=(6, 8, 9, 12, 16, 18)):
    rows = []
    for fly in np.unique(fly_ids):
        trial = fly_ids == fly
        phase = positions[trial].ravel()
        speed = rotation[trial].ravel()
        step = -np.rad2deg(np.diff(np.unwrap(phase))) * fs
        velocity = (np.r_[step, 0] + np.r_[0, step]) / 2
        for direction, sign in [("left", -1), ("right", 1)]:
            keep = valid[trial].ravel() & (sign * speed > 5) & (sign * speed < 300)
            x, y = speed[keep], velocity[keep]
            gain, intercept = np.polyfit(x, y, 1)
            residual = sign * (y - gain * x - intercept)
            hd = phase[keep]
            bins = np.floor((hd + np.pi) * 64 / (2 * np.pi)).astype(int) % 64
            counts = np.bincount(bins, minlength=64)
            if not counts.all():
                raise ValueError(f"Empty position bin for {label} {fly} {direction}")
            centers = np.bincount(bins, weights=hd) / counts
            curve = np.bincount(bins, weights=residual) / counts
            for freq in frequencies:
                design = np.column_stack(
                    [np.sin(freq * centers), np.cos(freq * centers), np.ones(64)]
                )
                coef = np.linalg.lstsq(design, curve, rcond=None)[0]
                r2 = 1 - np.var(curve - design @ coef) / np.var(curve)
                rows.append(
                    {
                        "source": label,
                        "fly": int(fly),
                        "direction": direction,
                        "cycles": freq,
                        "n": len(x),
                        "gain": gain,
                        "amplitude_dps": np.hypot(*coef[:2]),
                        "r2": r2,
                        "curve_sd_dps": np.std(curve),
                    }
                )
    return rows


def save(rows):
    with (OUT / "fits.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for label in dict.fromkeys(row["source"] for row in rows):
        for freq in [8, 9, 16, 18]:
            match = [row for row in rows if row["source"] == label and row["cycles"] == freq]
            print(
                label,
                freq,
                *[
                    round(float(np.median([row[key] for row in match])), 4)
                    for key in ["gain", "amplitude_dps", "r2", "curve_sd_dps"]
                ],
                flush=True,
            )


def draw(rows):
    fig, axes = subplots(1, 2, figsize=(10, 4.5))
    groups = [
        ("fly", "果蝇实测", "#535991"),
        ("original", "原模型", "#a74b26"),
        ("tuned", "调参模型", "#007765"),
    ]
    for axis, key, title in zip(
        axes,
        ["amplitude_dps", "r2"],
        ["速度残差的正弦振幅 (°/s)", "正弦拟合解释的方差比例 R²"],
        strict=True,
    ):
        for index, (source, name, color) in enumerate(groups):
            for pos, freq in enumerate([8, 9, 16, 18]):
                values = [
                    row[key] for row in rows if row["source"] == source and row["cycles"] == freq
                ]
                center = pos + (index - 1) * 0.23
                axis.scatter(
                    center + np.linspace(-0.065, 0.065, len(values)),
                    values,
                    color=color,
                    alpha=0.55,
                    s=13,
                    label=name if pos == 0 else None,
                )
                axis.hlines(np.median(values), center - 0.09, center + 0.09, color=color, lw=3)
        axis.set_xticks(range(4), ["8", "9", "16", "18"])
        axis.set_xlabel("每圈重复次数")
        axis.set_title(title, loc="left")
        axis.set_ylim(bottom=0)
        axis.grid(axis="y", alpha=0.2)
        axis.axvspan(0.57, 1.43, color="#f6f1df", zorder=-1)
    axes[0].legend(loc="upper right", frameon=False)
    fig.suptitle("同一批转速轨迹下的周期性误差  |  每点为一只果蝇的一个转向，横线为中位数")
    fig.savefig(OUT / "comparison.png", dpi=155)


def main(path):
    OUT.mkdir(parents=True, exist_ok=True)
    with path.open("rb") as file:
        if hashlib.file_digest(file, "md5").hexdigest() != "bd38869687de1198d480c14b6b686890":
            raise ValueError("Expected Figshare file 47507636")
    data = loadmat(path, simplify_cells=True)["DarkData"]
    fs = float(np.ravel(data["TwoP_Fs"])[0])
    speed = data["FlyRotate_w2p"].astype(float)
    fly_ids = data["Fly"].ravel()
    valid = data["BumpR"] > 0.125
    print(fs, speed.shape, np.unique(fly_ids), np.isfinite(speed).mean(), flush=True)
    rows = analyze(data["BumpPosition"], speed, valid, fs, fly_ids, "fly_published_protocol")
    # Mask artificial jumps between independent trials for all three sources.
    valid[:, [0, -1]] = False
    rows += analyze(data["BumpPosition"], speed, valid, fs, fly_ids, "fly")
    for label, net in [("original", Network(1.0)), ("tuned", rebalance())]:
        angles = replay(net, speed, fs)
        rows += analyze(angles, speed, valid, fs, fly_ids, label)
    save(rows)
    draw(rows)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
