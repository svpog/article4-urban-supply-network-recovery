"""
U1 chunk runner — writes to local scratch (not a network share) to avoid SMB latency
locking; incremental per-scenario writes with open-append-close pattern.
"""
from __future__ import annotations
import argparse, json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "u1_correction_v11_2"))

import numpy as np
import pandas as pd
from run_corrective_with_traj import run_one_scenario_with_traj
from src.experiments.u1_runner import load_u1_config


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="config/series_U1_correction_v1.yaml")
    p.add_argument("--scratch-root",
                   default=str(Path(os.environ["HOME"]) / "U1_corr_scratch"))
    p.add_argument("--N", type=int, required=True)
    p.add_argument("--pair-start", type=int, required=True)
    p.add_argument("--pair-end", type=int, required=True)
    args = p.parse_args()

    cfg = load_u1_config(args.config)
    architectures = list(cfg["architectures"])
    M = int(cfg["grid"]["M"])

    out = Path(args.scratch_root); out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "raw_results.csv"
    traj_path = out / f"Q_trajectories_N{args.N}.jsonl"
    checkpoint_path = out / "checkpoint.json"

    done_pairs = set()
    if checkpoint_path.exists():
        done_pairs = set(tuple(x) for x in json.loads(checkpoint_path.read_text())["done"])

    t0 = time.time(); chunk_rows = 0; chunk_trajs = 0
    csv_header = not csv_path.exists()

    for p_id in range(args.pair_start, args.pair_end):
        key = (args.N, int(p_id))
        if key in done_pairs:
            continue
        rows, trajs = run_one_scenario_with_traj(cfg, args.N, p_id, architectures, M)
        df = pd.DataFrame(rows)
        with open(csv_path, "a") as f:
            df.to_csv(f, index=False, header=csv_header)
        csv_header = False
        with open(traj_path, "a") as tf:
            for tr in trajs:
                tf.write(json.dumps(tr) + "\n")
        chunk_rows += len(rows); chunk_trajs += len(trajs)
        done_pairs.add(key)
        checkpoint_path.write_text(json.dumps({"done": sorted(list(done_pairs))}))

    elapsed = time.time() - t0
    total_rows = sum(1 for _ in open(csv_path)) - 1
    print(f"[chunk] N={args.N} pairs=[{args.pair_start}..{args.pair_end}) "
          f"new_rows={chunk_rows} new_trajs={chunk_trajs} elapsed={elapsed:.1f}s "
          f"total_rows_so_far={total_rows}")


if __name__ == "__main__":
    main()
