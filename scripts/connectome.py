"""Run with a checkout of Vilimelis Aceituno et al. eLife 91533 (fc38e4a) as argument."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from fly_heading_dynamics.reporting import subplots

source = Path(sys.argv[1])
folder = Path("outputs/connectome")
folder.mkdir(parents=True, exist_ok=True)
cells = json.loads((source / "fruit_fly_data_analysis.ipynb").read_text(encoding="utf8"))["cells"]


def labels(index):
    text = "".join(cells[index]["outputs"][0]["data"]["text/plain"])
    return [row.split()[1:] for row in text.splitlines()[1:]]


pen, epg, delta = labels(17), labels(15), labels(19)
matrices = source / "connectivity_matrices"
w = np.load(matrices / "connectivity_matrix_drosophila_janelia.npy")
grouped = np.load(matrices / "connectivity_matrix_drosophila_janelia_grouped.npy")
assert w.sum() == 129473 and w.shape == (152, 152)
start = len(w) - len(delta) - len(epg)
assert start - len(pen) == 18


def groups(rows):
    names = [r[-1][-2:] for r in rows]
    return np.array(names)[:, None] == list(dict.fromkeys(names))


p, e = groups(pen), groups(epg)
forward = w[start : start + len(epg), : len(pen)]
back = w[: len(pen), start : start + len(epg)]
np.testing.assert_array_equal(e.T @ forward @ p, grouped[34:52, :16])
np.testing.assert_array_equal(p.T @ back @ e, grouped[:16, 34:52])
fig, axes = subplots(2, 2, figsize=(10, 8))
with (folder / "counts.csv").open("w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(
        ["epg_id", "epg_PB", "pen_id", "pen_PB", "pen_type", "epg_to_pen", "pen_to_epg"]
    )
    for i, (eid, kind, ei) in enumerate(epg):
        if kind == "EPG":
            for j, (pid, subtype, pi) in enumerate(pen):
                writer.writerow(
                    [eid, ei[-2:], pid, pi[-2:], subtype, int(forward[i, j]), int(back[j, i])]
                )
for row, subtype in enumerate(["PEN_a", "PEN_b"]):
    mask = np.array([r[1].startswith(subtype) for r in pen])
    keep = np.array([r[1] == "EPG" for r in epg])
    for col, block in enumerate([forward, back.T]):
        counts = block[keep][:, mask]
        print(
            subtype,
            col,
            counts.sum(),
            np.count_nonzero(counts),
            counts.sum(axis=0).mean(),
            counts.max(),
        )
        ax = axes[row, col]
        image = ax.imshow(
            counts, cmap="viridis", aspect="auto", vmin=0, vmax=max(forward.max(), back.max())
        )
        ax.set_title(f"EPG → {subtype}" if col == 0 else f"{subtype} → EPG")
        for axis, rows, valid in [("x", pen, mask), ("y", epg, keep)]:
            names = np.array([r[-1][-2:] for r in rows])[valid]
            ticks = [np.flatnonzero(names == name).mean() for name in dict.fromkeys(names)]
            getattr(ax, f"set_{axis}ticks")(ticks, list(dict.fromkeys(names)), fontsize=8)
fig.colorbar(image, ax=axes, label="Synapses per cell pair", shrink=0.75)
fig.suptitle("Hemibrain v1.2   |   EPG rows and PEN columns by PB glomerulus")
fig.savefig(folder / "counts.png", dpi=155)
