"""Measure how often flocking boats point into the wind, and still get driven forward.

Runs the real SwarmSwIM/behaviors/flocking_nav.py headless, once per seed, and
takes one sample per boat and timestep:

  1. upwind:          heading within 30 degrees of dead upwind
  2. upwind + driven: 1 is true, and the sail physics moves the boat forward
                      faster than 0.01 m/s

Usage, from the repo root:
    .venv/bin/python scripts/upwind_share.py
    .venv/bin/python scripts/upwind_share.py --seeds 1 2 3 --t-max 60

SWARM_* environment variables reach flocking_nav.py as usual (and are printed),
except the seed, duration, headless flag and metrics file, which are set here.

How it measures: SimplifiedSailingMechanics.calculate_speed is wrapped in memory,
no simulator file is changed. Each call is one sample. The forward speed is the
position change made inside that call, projected on the heading, divided by Dt.
Drift, boundary clamping and wrap-around happen elsewhere and are not counted.
A sail model that moves the boat outside calculate_speed would be missed.

Angles are in degrees, 0 = +x (east), counter-clockwise positive. The wind vector
points where the wind blows to, so dead upwind is the wind direction + 180. The
wind is the true wind at the boat, as passed to the physics.
"""

import argparse
import json
import math
import os
import runpy
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
UPWIND_HALF_WIDTH = 30.0  # degrees either side of dead upwind
MIN_FORWARD_SPEED = 0.01  # m/s
SET_HERE = {"SWARMSWIM_SEED", "SWARM_T_MAX", "SWARM_HEADLESS", "SWARM_METRICS_FILE"}


def angle_off_upwind(psi, true_wind):
    """Angle between heading and dead upwind, in [0, 180] degrees."""
    upwind = math.degrees(math.atan2(true_wind[1], true_wind[0])) + 180.0
    return abs((psi - upwind + 180.0) % 360.0 - 180.0)


def run_worker(out_file):
    """Run flocking_nav.py in this process and write the sample counts to out_file."""
    from SwarmSwIM.sail_extension.physics import SimplifiedSailingMechanics

    counts = {"samples": 0, "upwind": 0, "driven": 0}
    original = SimplifiedSailingMechanics.calculate_speed

    def measured(agent, true_wind):
        psi = float(agent.psi)
        x, y = float(agent.pos[0]), float(agent.pos[1])
        result = original(agent, true_wind)

        counts["samples"] += 1
        has_wind = math.hypot(true_wind[0], true_wind[1]) > 0.0
        if has_wind and angle_off_upwind(psi, true_wind) <= UPWIND_HALF_WIDTH:
            counts["upwind"] += 1
            dx, dy = float(agent.pos[0]) - x, float(agent.pos[1]) - y
            rad = math.radians(psi)
            forward = (dx * math.cos(rad) + dy * math.sin(rad)) / agent.Dt
            if forward > MIN_FORWARD_SPEED:
                counts["driven"] += 1
        return result

    SimplifiedSailingMechanics.calculate_speed = staticmethod(measured)
    runpy.run_module("SwarmSwIM.behaviors.flocking_nav", run_name="__main__")
    Path(out_file).write_text(json.dumps(counts))


def run_seed(seed, t_max, tmp):
    """Run one seed in its own process, because flocking_nav reads its settings on import."""
    out_file = Path(tmp) / f"counts_{seed}.json"
    env = dict(
        os.environ,
        SWARMSWIM_SEED=str(seed),
        SWARM_T_MAX=str(t_max),
        SWARM_HEADLESS="1",
        SWARM_METRICS_FILE=str(Path(tmp) / f"metrics_{seed}.csv"),  # keep results/ untouched
        MPLBACKEND="Agg",
        PYTHONHASHSEED="0",  # agent noise seeds use hash(name)
        PYTHONPATH=str(REPO),
    )
    proc = subprocess.run(
        [sys.executable, __file__, "--worker", str(out_file)],
        cwd=REPO, env=env, capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"seed {seed} failed:\n{proc.stderr}")
    counts = json.loads(out_file.read_text())
    if counts["samples"] == 0:
        raise RuntimeError(f"seed {seed}: no samples, is SimplifiedSailingMechanics still in use?")
    return counts


def percent(part, whole):
    return f"{100.0 * part / whole:.2f}%" if whole else "n/a"


def print_row(label, c):
    print(f"{label:>6} {c['samples']:>10} {percent(c['upwind'], c['samples']):>10} "
          f"{percent(c['driven'], c['samples']):>18} {percent(c['driven'], c['upwind']):>20}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 11)))
    parser.add_argument("--t-max", type=float, default=300.0, help="simulated seconds per run")
    parser.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--worker", metavar="OUT_FILE", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.worker:
        run_worker(args.worker)
        return

    overrides = {k: v for k, v in sorted(os.environ.items())
                 if k.startswith("SWARM") and k not in SET_HERE}
    print(f"flocking_nav.py, {args.t_max:g} s per seed, overrides: {overrides or 'none'}")
    print(f"upwind = within {UPWIND_HALF_WIDTH:g} deg of dead upwind, "
          f"driven = sail physics moves the boat forward > {MIN_FORWARD_SPEED:g} m/s\n")

    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(lambda s: run_seed(s, args.t_max, tmp), args.seeds))

    print(f"{'seed':>6} {'samples':>10} {'1. upwind':>10} {'2. upwind+driven':>18} "
          f"{'driven, if upwind':>20}")
    for seed, counts in zip(args.seeds, results):
        print_row(seed, counts)
    print_row("all", {k: sum(c[k] for c in results) for k in results[0]})


if __name__ == "__main__":
    main()
