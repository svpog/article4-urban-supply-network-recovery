"""
U1 corrective driver v11.2 — executes the FAIR-aligned C1 and C3-greedy
architectures on the SAME 400 base scenarios × 2 regimes as the 2026-12-07
production. Preserves all seed-affecting parameters so that network_hash
and disruption_hash of the corrective rows match the original G3/L3 rows
bit-identically.
"""
from __future__ import annotations
import argparse, json, sys, hashlib, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.experiments.u1_runner import run_u1_series, load_u1_config


def main() -> None:
    p = argparse.ArgumentParser(description="U1 corrective v11.2 driver")
    p.add_argument("--config", default="config/series_U1_correction_v1.yaml")
    p.add_argument("--out-root", default="U1_correction_v11_2/raw")
    p.add_argument("--cells", nargs="*", default=None,
                   help="optional N filter, e.g. --cells 80 160")
    p.add_argument("--pairs", nargs="*", type=int, default=None,
                   help="optional pair_id filter for smoke")
    p.add_argument("--save-trajectories", action="store_true",
                   help="also persist full Q-curves to a parquet alongside CSV")
    args = p.parse_args()

    cfg = load_u1_config(args.config)
    cfg_sha = hashlib.sha256(Path(args.config).read_bytes()).hexdigest()
    print(f"[corrective] config SHA-256     = {cfg_sha}")
    print(f"[corrective] archs              = {[a['id'] for a in cfg['architectures']]}")
    print(f"[corrective] N                  = {cfg['grid']['N']}")
    print(f"[corrective] M                  = {cfg['grid']['M']}")
    print(f"[corrective] output_root        = {args.out_root}")

    cells_filter = None
    if args.cells:
        cells_filter = [("urban", int(x)) for x in args.cells]

    t0 = time.time()
    df = run_u1_series(
        config_path=args.config,
        output_root=args.out_root,
        cells_filter=cells_filter,
        pair_filter=args.pairs,
        verbose=True,
    )
    elapsed = time.time() - t0

    print(f"[corrective] rows             = {len(df)}")
    print(f"[corrective] elapsed_sec      = {elapsed:.1f}")
    # Rows per (config, N, regime)
    if len(df):
        import pandas as pd
        agg = df.groupby(["config", "N", "disruption_regime"]).size().unstack(fill_value=0)
        print("[corrective] rows per (config,N) × regime:")
        print(agg)
        valid_rate = df["valid"].mean()
        print(f"[corrective] valid_rate       = {valid_rate:.4f}")


if __name__ == "__main__":
    main()
