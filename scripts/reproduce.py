"""Run V5 from the repository root, keeping all new outputs separate from references."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(name, *args):
    print(f"Running {name}", flush=True)
    subprocess.run([sys.executable, ROOT / "scripts" / f"{name}.py", *args], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode", choices=["quick", "models", "data", "all"], nargs="?", default="quick"
    )
    parser.add_argument("--mat", type=Path, help="Noorman Figshare file 47507636")
    parser.add_argument("--connectome", type=Path, help="Upstream connectome checkout at fc38e4a")
    args = parser.parse_args()
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    if args.mode in ("data", "all") and (not args.mat or not args.mat.is_file()):
        parser.error("data and all require --mat pointing to the downloaded experiment file")
    if args.mode in ("quick", "models", "all"):
        run("equilibrium")
    if args.mode in ("models", "all"):
        for name in (
            "pilot",
            "speed_sweep",
            "theory_pilot",
            "feedback_pilot",
            "followup_pilot",
            "noise_pilot",
            "connection_tuning",
        ):
            run(name)
    if args.mode in ("data", "all"):
        mat = args.mat.resolve()
        run("fly_comparison", mat)
        run("noorman_replay", mat, "40")
        run("periodic", "outputs")
        run("heading", mat)
    else:
        run("periodic")
        run("heading")
    if args.connectome:
        run("connectome", args.connectome.resolve())


if __name__ == "__main__":
    main()
