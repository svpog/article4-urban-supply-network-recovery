"""
U1 corrective driver v11.2 — writes both raw_results CSV and full
Q-trajectories parquet. Mirrors src.experiments.u1_runner._run_one_scenario
logic 1-to-1, with Q_curve capture added.
"""
from __future__ import annotations
import argparse, json, hashlib, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.network.base import Network
from src.network.flow import compute_max_flow
from src.disruptions.urban_spatial import UrbanSpatialDisruption
from src.experiments.fair_runner import (
    _simulate_fair_run, _compute_tau95, _compute_early_rho,
    _make_agents_for_arch, _has_active_supply_and_demand,
    _invalid_metrics, _stable_seed,
)
from src.experiments.u1_runner import (
    load_u1_config, _spatial_subtype_for_id, _make_invalid_row,
)
from src.metrics.integral import compute_integral_metrics
from src.recovery.coordination import create_coordinator


def run_one_scenario_with_traj(cfg, N, base_scenario_id, architectures, M):
    """Mirror of u1_runner._run_one_scenario, returns (rows, trajectories)."""
    series_id = str(cfg.get("series", "U1"))
    seed_base = int(cfg.get("random_seed_base", 7000))
    T_max = int(cfg["simulation"].get("T_max", 100))
    Q_target_frac = float(cfg["simulation"].get("Q_target_frac", 0.95))
    damage_fraction = float(cfg["disruption"].get("damage_fraction", 0.20))
    c_base = float(cfg["network"].get("c_base", 100.0))

    cell_key = f"urban_N{N}"
    scenario_seed = _stable_seed(series_id, seed_base, cell_key, base_scenario_id, "scenario")
    network_seed = _stable_seed(scenario_seed, "network")

    net0 = Network.create("urban", N=N, c_base=c_base, seed=network_seed)
    urban_meta = net0.graph.graph["urban"]
    network_hash = urban_meta["graph_fingerprint"]
    F0 = float(urban_meta.get("F_0", compute_max_flow(net0)))
    spatial_subtype = _spatial_subtype_for_id(base_scenario_id, M=M)

    rows: list[dict] = []
    trajs: list[dict] = []

    for regime_label in ("D_random", "D_spatial"):
        concrete_regime = "random" if regime_label == "D_random" else spatial_subtype
        disruption_seed = _stable_seed(scenario_seed, "disruption", regime_label)

        try:
            disrupted = UrbanSpatialDisruption(
                regime=concrete_regime, damage_fraction=damage_fraction,
            ).apply(net0, seed=disruption_seed)
        except Exception as e:
            for arch in architectures:
                rows.append(_make_invalid_row(
                    cfg, series_id, cell_key, N, base_scenario_id, arch,
                    regime_label, concrete_regime, spatial_subtype,
                    scenario_seed, network_seed, disruption_seed,
                    network_hash, "", F0, 0.0, 0, [],
                    exclusion=f"disruption_error:{type(e).__name__}"))
            continue

        F_damaged = float(compute_max_flow(disrupted))
        dis_meta = disrupted.disruption_metadata
        disruption_hash = dis_meta["disruption_fingerprint"]
        damaged_nodes = dis_meta["damaged_nodes"]
        n_failed = len(damaged_nodes)
        active_ok = _has_active_supply_and_demand(disrupted)
        Q1 = F_damaged / F0 if F0 > 0 else 0.0

        for arch in architectures:
            arch_id = str(arch["id"])
            strategy = str(arch["agent_strategy"])
            mode = str(arch["coordination_mode"])
            K_agents = int(arch["K_agents"])
            r = arch.get("r_visibility", None)
            r = None if r is None else int(r)
            run_id = f"U1_{cell_key}_{arch_id}_{regime_label}_{base_scenario_id:05d}"

            row = {
                "series": series_id, "article": int(cfg.get("article", 4)),
                "run_id": run_id,
                "paired_id": f"U1_{cell_key}_{base_scenario_id:05d}",
                "pair_id": int(base_scenario_id), "cell_index": 0,
                "config": arch_id, "config_label": str(arch.get("label", "")),
                "disruption_regime": regime_label,
                "spatial_subtype": spatial_subtype if regime_label == "D_spatial" else "random",
                "scenario_seed": int(scenario_seed),
                "network_seed": int(network_seed),
                "disruption_seed": int(disruption_seed),
                "network_hash": network_hash, "disruption_hash": disruption_hash,
                "topology": "urban", "N": int(N), "K_d": int(urban_meta["K_d"]),
                "m_damaged": int(n_failed), "damage_fraction": damage_fraction,
                "T_max": int(T_max), "mu": int(cfg["recovery"].get("mu", 1)),
                "agent_strategy": strategy, "coordination_mode": mode,
                "K_agents": K_agents,
                "r_visibility": -1 if r is None else int(r),
                "r_label": "r_inf" if r is None else f"r{r}",
                "F0": F0, "F_initial_damaged": F_damaged, "Q1": Q1,
                "N_failed_initial": n_failed,
                "mean_pairwise_distance_failed": float(dis_meta.get("mean_pairwise_distance_failed", 0.0)),
                "distance_to_nearest_arterial_mean": float(dis_meta.get("distance_to_nearest_arterial_mean", -1.0)),
                "damaged_by_role": json.dumps(dis_meta["damaged_by_role"], ensure_ascii=False),
                "fair_conditional_valid": bool(active_ok),
            }

            if F0 <= 0.0:
                row.update(_invalid_metrics("F0_zero"))
                rows.append(row); continue

            net = disrupted.copy()
            agents = _make_agents_for_arch(arch, network=net0, seed=scenario_seed)
            coordinator = create_coordinator(mode)
            try:
                Q_curve, n_rep_step, n_slots_step, n_rep_total = _simulate_fair_run(
                    network=net, F0=F0, agents=agents, coordinator=coordinator, T_max=T_max,
                )
            except Exception as e:
                row.update(_invalid_metrics(f"runtime_error:{type(e).__name__}"))
                rows.append(row); continue

            metrics = compute_integral_metrics(Q_curve, t_e=1, Q_target=Q_target_frac * Q_curve[0])
            tau_95, not_recovered = _compute_tau95(Q_curve, Q_target_frac=Q_target_frac)
            row.update(metrics)
            row["rho_T5"]  = _compute_early_rho(Q_curve, T_early=5)
            row["rho_T10"] = _compute_early_rho(Q_curve, T_early=10)
            row["rho_T20"] = _compute_early_rho(Q_curve, T_early=20)
            row["rho_post_disruption"] = float(np.mean(Q_curve[1:])) if len(Q_curve) > 1 else float("nan")
            row["L_T_cumulative_loss"] = float((T_max + 1) * (1.0 - row["rho"]))
            row["tau_95"] = tau_95
            row["non_recovered_95"] = bool(not_recovered)
            row["valid"] = True
            row["exclusion_reason"] = ""
            row["Q_final"] = float(Q_curve[-1])
            row["N_repaired_total"] = int(n_rep_total)
            row["repair_budget_ok"] = bool(all(int(x) <= K_agents for x in n_rep_step))
            rows.append(row)

            # Record Q-trajectory
            trajs.append({
                "run_id": run_id, "paired_id": row["paired_id"],
                "config": arch_id, "N": int(N), "pair_id": int(base_scenario_id),
                "disruption_regime": regime_label,
                "Q_curve": np.array(Q_curve, dtype=np.float64).tolist(),
                "n_repaired_per_step": [int(x) for x in n_rep_step],
                "n_slots_used_per_step": [int(x) for x in n_slots_step],
            })
    return rows, trajs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="config/series_U1_correction_v1.yaml")
    p.add_argument("--out-root", default="U1_correction_v11_2/raw")
    p.add_argument("--cells", nargs="*", default=None)
    p.add_argument("--pairs", nargs="*", type=int, default=None)
    p.add_argument("--chunk-size", type=int, default=50)
    args = p.parse_args()

    cfg = load_u1_config(args.config)
    cfg_sha = hashlib.sha256(Path(args.config).read_bytes()).hexdigest()
    Ns = list(cfg["grid"]["N"])
    M = int(cfg["grid"]["M"])
    architectures = list(cfg["architectures"])
    if args.cells:
        Ns = [int(x) for x in args.cells if int(x) in Ns]

    print(f"[corrective] config SHA-256 = {cfg_sha}")
    print(f"[corrective] archs          = {[a['id'] for a in architectures]}")
    print(f"[corrective] N              = {Ns}")
    print(f"[corrective] M              = {M}")
    print(f"[corrective] output_root    = {args.out_root}")

    out_root = Path(args.out_root)
    out_root.mkdir(parents=True, exist_ok=True)

    all_rows = []
    all_trajs = []
    t0 = time.time()
    for N in Ns:
        iter_pairs = range(M) if args.pairs is None else args.pairs
        for p_id in iter_pairs:
            rows, trajs = run_one_scenario_with_traj(cfg, N, p_id, architectures, M)
            all_rows.extend(rows)
            all_trajs.extend(trajs)
            if p_id % args.chunk_size == 0:
                elapsed = time.time() - t0
                print(f"[U1-corr] N={N} scenario={p_id}/{M}  "
                      f"rows={len(all_rows)}  trajs={len(all_trajs)}  elapsed={elapsed:.1f}s")

    df = pd.DataFrame(all_rows)
    traj_df = pd.DataFrame(all_trajs)
    csv_path = out_root / "raw_results.csv"
    traj_path = out_root / "Q_trajectories.parquet"
    df.to_csv(csv_path, index=False)
    traj_df.to_parquet(traj_path, index=False, compression="zstd")
    elapsed = time.time() - t0
    print(f"[U1-corr] wrote {csv_path}  rows={len(df)}")
    print(f"[U1-corr] wrote {traj_path}  trajs={len(traj_df)}  "
          f"mean_curve_len={np.mean([len(c) for c in traj_df['Q_curve']]) if len(traj_df) else 0:.1f}")
    print(f"[U1-corr] total elapsed = {elapsed:.1f}s")

    # Sanity summary
    if len(df):
        agg = df.groupby(["config","N","disruption_regime"]).size().unstack(fill_value=0)
        print("[U1-corr] rows per (config,N) × regime:")
        print(agg)
        print(f"[U1-corr] valid_rate       = {df['valid'].mean():.4f}")
        print(f"[U1-corr] repair_budget_ok = {df['repair_budget_ok'].mean():.4f}")


if __name__ == "__main__":
    main()
