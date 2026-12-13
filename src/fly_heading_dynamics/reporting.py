"""Shared output location and headless figure style for the pilot scripts."""

from pathlib import Path

from matplotlib import rcParams
from matplotlib.figure import Figure


def output_path(filename):
    directory = Path("outputs")
    directory.mkdir(exist_ok=True)
    return directory / filename


def subplots(*args, figsize, **kwargs):
    """Create a standalone figure without opening a GUI window."""
    rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [
                "Microsoft YaHei",
                "SimHei",
                "PingFang SC",
                "Noto Sans CJK SC",
                "Noto Sans CJK JP",
                "Source Han Sans SC",
                "DejaVu Sans",
            ],
            "axes.unicode_minus": False,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "font.size": 10,
        }
    )
    fig = Figure(figsize=figsize, layout="constrained")
    return fig, fig.subplots(*args, **kwargs)
