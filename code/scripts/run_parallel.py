"""Parallel experiment launcher.

The models are tiny and batch=32 (paper-fixed) leaves a 3090 ~85% idle per run,
so we fill the GPU by running several independent runs concurrently instead of
raising the batch size (which would change the optimization). Each run writes its
own ``results/runs/<tag>.csv`` (see exp_lnhf), so concurrent writes never clash;
``aggregate.py`` merges them into ``results/metrics.csv`` at the end.

Examples:
    python scripts/run_parallel.py --site alice_springs --jobs 5 \
        --models LNHF DLinear PatchTST iTransformer
    python scripts/run_parallel.py --site alice_springs --jobs 3 \
        --models Autoformer                      # heavier model, fewer in flight
    python scripts/run_parallel.py --site alice_springs --jobs 5 \
        --models LNHF_NO_CORR LNHF_NO_HIST LNHF_NO_FUT LNHF_CONCAT --horizons 48
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS_DIR = os.path.join(ROOT, "results", "runs")
LOG_DIR = os.path.join(ROOT, "results", "runs_logs")


def run_one(model: str, site: str, H: int, seed: int, epochs: int) -> tuple:
    tag = f"{model}_{site}_H{H}_s{seed}"
    done = os.path.join(RUNS_DIR, f"{tag}.csv")
    if os.path.exists(done):
        return tag, "skip", 0.0
    env = dict(os.environ, OMP_NUM_THREADS="2", MKL_NUM_THREADS="2")
    cmd = [sys.executable, "-m", "exp.exp_lnhf", "--site", site,
           "--model", model, "--pred_len", str(H), "--seed", str(seed),
           "--epochs", str(epochs)]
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
                    default=["LNHF", "DLinear", "PatchTST", "iTransformer"])
    ap.add_argument("--horizons", nargs="+", type=int, default=[24, 48, 96])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--jobs", type=int, default=5, help="concurrent runs")
    ap.add_argument("--epochs", type=int, default=50)
    args = ap.parse_args()

    os.makedirs(RUNS_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
    jobs = [(m, args.site, H, s)
            for m in args.models for H in args.horizons for s in args.seeds]
    print(f"[parallel] {len(jobs)} runs, {args.jobs} concurrent, "
          f"site={args.site} models={args.models}", flush=True)

    t0, done, failed = time.time(), 0, []
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(run_one, m, s, H, sd, args.epochs): (m, H, sd)
                for (m, s, H, sd) in jobs}
        for fut in as_completed(futs):
            tag, status, dt = fut.result()
            done += 1
            if status == "FAIL":
                failed.append(tag)
            print(f"[parallel] ({done}/{len(jobs)}) {status:4s} {tag} "
                  f"({dt:.0f}s, elapsed {time.time()-t0:.0f}s)", flush=True)

    print(f"[parallel] finished in {time.time()-t0:.0f}s; "
          f"{len(failed)} failed: {failed}", flush=True)
    # aggregate per-run files into results/metrics.csv
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts",
                    "aggregate.py")], cwd=ROOT)


if __name__ == "__main__":
    main()
