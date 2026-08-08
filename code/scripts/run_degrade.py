"""Controlled NWP-degradation sweep launcher (revision experiment).

Trains the LNHF family under a sweep of NWP degradation levels to produce the
"NWP error level vs module contribution" curve (see plan_degrade.md). Only the
LNHF variants are needed -- module contribution is the ablation gap
(NO_HIST - full, NO_CORR - full) -- so baselines are not re-run.

Each run writes results/runs_degrade/<tag>.csv (tag carries the noise level),
fully isolated from the main experiment's results/runs/. Already-finished runs
are skipped, so the sweep is resumable.

Minimal grid (default): 1 site x H96 x 3 configs x 3 seeds x 5 noise levels
(>0; the 0-anchor reuses the main results) = 45 runs; ~20 min/run,
5 concurrent -> ~3 h on a 3090.

    python scripts/run_degrade.py                 # full minimal grid
    python scripts/run_degrade.py --jobs 5
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS_DIR = os.path.join(ROOT, "results", "runs_degrade")
LOG_DIR = os.path.join(ROOT, "results", "runs_degrade_logs")


def run_one(model: str, site: str, H: int, seed: int, noise: float,
            epochs: int) -> tuple:
    tag = f"{model}_{site}_H{H}_s{seed}_n{noise}"
    done = os.path.join(RUNS_DIR, f"{tag}.csv")
    if os.path.exists(done):
        return tag, "skip", 0.0
    env = dict(os.environ, OMP_NUM_THREADS="2", MKL_NUM_THREADS="2")
    cmd = [sys.executable, "-m", "exp.exp_lnhf", "--site", site,
           "--model", model, "--pred_len", str(H), "--seed", str(seed),
           "--epochs", str(epochs), "--nwp_noise", str(noise)]
    t0 = time.time()
    with open(os.path.join(LOG_DIR, f"{tag}.log"), "w") as lf:
        rc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=lf,
                            stderr=subprocess.STDOUT).returncode
    dt = time.time() - t0
    return tag, ("ok" if rc == 0 and os.path.exists(done) else "FAIL"), dt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="alice_springs")
    ap.add_argument("--models", nargs="+",
                    default=["LNHF", "LNHF_NO_HIST", "LNHF_NO_CORR"])
    ap.add_argument("--horizons", nargs="+", type=int, default=[96])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    # noise=0 anchor is taken from the existing main results/runs (identical,
    # the >0 guard means zero injection) -> the sweep runs only levels > 0.
    ap.add_argument("--noise", nargs="+", type=float,
                    default=[0.5, 1.0, 1.5, 2.0, 3.0])
    ap.add_argument("--jobs", type=int, default=5, help="concurrent runs")
    ap.add_argument("--epochs", type=int, default=50)
    args = ap.parse_args()

    os.makedirs(RUNS_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
    jobs = [(m, args.site, H, s, n)
            for m in args.models for H in args.horizons
            for s in args.seeds for n in args.noise]
    print(f"[degrade] {len(jobs)} runs, {args.jobs} concurrent, "
          f"site={args.site} models={args.models} noise={args.noise}",
          flush=True)

    t0, done, failed = time.time(), 0, []
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(run_one, m, s, H, sd, n, args.epochs):
                (m, H, sd, n) for (m, s, H, sd, n) in jobs}
        for fut in as_completed(futs):
            tag, status, dt = fut.result()
            done += 1
            if status == "FAIL":
                failed.append(tag)
            print(f"[degrade] ({done}/{len(jobs)}) {status:4s} {tag} "
                  f"({dt:.0f}s, elapsed {time.time()-t0:.0f}s)", flush=True)

    print(f"[degrade] finished in {time.time()-t0:.0f}s; "
          f"{len(failed)} failed: {failed}", flush=True)


if __name__ == "__main__":
    main()
