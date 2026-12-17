"""Render both versions of the four-way comparison from reference or fresh fits."""

import csv
import sys
from pathlib import Path

import matplotlib as mpl
import numpy as np
from matplotlib.lines import Line2D

from fly_heading_dynamics.reporting import subplots

OUT = Path("outputs/periodic")


def draw(rows, freq, stem):
    fig, axes = subplots(1, 2, figsize=(14, 6))
    fig.set_layout_engine(None)
    fig.subplots_adjust(left=0.055, right=0.987, bottom=0.13, top=0.74, wspace=0.13)
    mpl.rcParams["pdf.fonttype"] = 42
    groups = [
        ("fly", "果蝇实测", "#535991"),
        ("original", "2017 原模型", "#b34e26"),
        ("tuned", "调参模型", "#00796a"),
        ("N6_JE4", "2024 单环模型（6 单元，$J_E=4$）", "#a33785"),
    ]
    fig.text(0.5, 0.945, "同一批转速轨迹下的周期性误差", fontsize=18, ha="center", weight="bold")
    fig.text(
        0.5,
        0.885,
        "10 只果蝇，每只按左右转向分别统计，每组 20 个点，横线表示中位数",
        ha="center",
        fontsize=11,
        color="#465363",
    )
    fig.legend(
        handles=[Line2D([], [], marker="o", ls="", color=c, label=l, ms=7) for _, l, c in groups],
        loc="center",
        bbox_to_anchor=(0.5, 0.833),
        ncol=4,
        frameon=False,
        fontsize=11,
        handletextpad=0.3,
    )
    for ax, key, title in zip(
        axes, ["amplitude_dps", "r2"], ["速度残差的正弦振幅（°/s）", "正弦拟合解释的方差比例 $R^2$"]
    ):
        ax.axvspan(freq.index(9) - 0.44, freq.index(9) + 0.44, color="#f7f0de", zorder=-2)
        for j, (name, label, color) in enumerate(groups):
            for k, f in enumerate(freq):
                values = np.array(
                    [
                        float(row[key])
                        for row in rows
                        if row["source"] == name and int(row["cycles"]) == f
                    ]
                )
                if len(values) != 20:
                    raise ValueError(f"Expected 20 observations for {name} at {f}")
                x = k + (j - 1.5) * 0.211
                ax.scatter(
                    x + np.linspace(-0.061, 0.061, 20),
                    values,
                    s=14,
                    alpha=0.55,
                    color=color,
                    linewidths=0,
                    clip_on=False,
                )
                ax.hlines(
                    np.median(values),
                    x - 0.084,
                    x + 0.084,
                    lw=2.6,
                    color=color,
                    zorder=4,
                    clip_on=False,
                )
        ax.set(
            xlim=(-0.53, len(freq) - 0.47),
            ylim=(0, max(float(row[key]) for row in rows if int(row["cycles"]) in freq) * 1.06),
        )
        ax.set_xticks(range(len(freq)), freq)
        ax.grid(axis="y", alpha=0.22)
        ax.set_axisbelow(True)
        ax.set_title(title, loc="left", fontsize=12, pad=8)
        ax.set_xlabel("每圈重复次数", fontsize=11)
    for suffix in [".png", ".pdf"]:
        fig.savefig(OUT / (stem + suffix), dpi=220)


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("results")
    OUT.mkdir(parents=True, exist_ok=True)
    with (folder / "fly_comparison/fits.csv").open() as file:
        rows = [
            row for row in csv.DictReader(file) if row["source"] in ("fly", "original", "tuned")
        ]
    with (folder / "noorman_replay/fits_40.csv").open() as file:
        rows.extend(row for row in csv.DictReader(file) if row["source"] == "N6_JE4")
    rows.sort(key=lambda row: (int(row["fly"]), row["direction"]))
    draw(rows, [8, 9, 16, 18], "comparison")
    draw(rows, [6, 8, 9, 12, 16, 18], "extended")
