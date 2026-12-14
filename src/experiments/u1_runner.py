"""
U1 runner — urban logistic, controlled D-random vs D-spatial.

Реалізує: U1 Protocol v1.1 (docs/U1_Protocol_v1_1.md).

Wraps the FAIR simulation core but with:
  - urban network generator,
  - UrbanSpatialDisruption with 4 regimes (random, cluster, arterial, district),
  - 4 architectures (C1, C3-greedy, G3, L3),
  - 2 regimes per base_scenario_id (D-random and D-spatial),
  - D-spatial as deterministic 67/67/66 mixture of cluster/arterial/district.

Primary includes all scenarios where F_0 > 0 and nodes are repairable; FAIR-style
conditional (supply AND demand surviving) is produced as a sensitivity flag only.
Historical FAIR runner semantics are NOT modified.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from src.network.base import Network
from src.disruptions.urban_spatial import UrbanSpatialDisruption
from src.metrics.integral import compute_integral_metrics
from src.metrics.flow import compute_max_flow
from src.experiments.fair_runner import (
    _simulate_fair_run,
    _compute_tau95,
    _compute_early_rho,
    _make_agents_for_arch,
    _has_active_supply_and_demand,
    _invalid_metrics,
    _stable_seed,
)
from src.recovery.coordination import create_coordinator


DEFAULT_CONFIG = "config/series_U1.yaml"
SPATIAL_MIXTURE = {  # per 200 scenarios
    0: "cluster",   # scenarios 0..66
    1: "arterial",  # scenarios 67..133
    2: "district",  # scenarios 134..199
}
SPATIAL_COUNTS = {"cluster": 67, "arterial": 67, "district": 66}


def load_u1_config(path: str | Path = DEFAULT_CONFIG) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def _spatial_subtype_for_id(base_scenario_id: int, M: int = 200) -> str:
    """Return 'cluster' | 'arterial' | 'district' for scenario id in [0, M)."""
    if 0 <= base_scenario_id < 67:
        return "cluster"
    if 67 <= base_scenario_id < 134:
        return "arterial"
    if 134 <= base_scenario_id < 200:
        return "district"
    # For any M != 200, use rotated indexing
    idx = base_scenario_id % 3
    return ["cluster", "arterial", "district"][idx]


def _run_one_scenario(
    cfg: dict,
    N: int,
    base_scenario_id: int,
    architectures: list[dict],
    M: int,
) -> list[dict]:
    """One base_scenario_id → 4 archs × 2 regimes = 8 raw rows."""
    series_id = str(cfg.get("series", "U1"))
    seed_base = int(cfg.get("random_seed_base", 7000))
    T_max = int(cfg["simulation"].get("T_max", 100))
    Q_target_frac = float(cfg["simulation"].get("Q_target_frac", 0.95))
    damage_fraction = float(cfg["disruption"].get("damage_fraction", 0.20))
    c_base = float(cfg["network"].get("c_base", 100.0))

    cell_key = f"urban_N{N}"
    scenario_seed = _stable_seed(series_id, seed_base, cell_key, base_scenario_id, "scenario")
    network_seed = _stable_seed(scenario_seed, "network")

    # Build urban network ONCE per base_scenario_id
    net0 = Network.create("urban", N=N, c_base=c_base, seed=network_seed)
    urban_meta = net0.graph.graph["urban"]
    network_hash = urban_meta["graph_fingerprint"]
    F0 = float(urban_meta.get("F_0", compute_max_flow(net0)))

    # Spatial subtype for this scenario
    spatial_subtype = _spatial_subtype_for_id(base_scenario_id, M=M)

    raw_rows: list[dict] = []

    for regime_label in ("D_random", "D_spatial"):
        # Map regime_label → concrete regime
        if regime_label == "D_random":
            concrete_regime = "random"
        else:
            concrete_regime = spatial_subtype

        disruption_seed = _stable_seed(scenario_seed, "disruption", regime_label)
        # Apply disruption
        try:
            disrupted = UrbanSpatialDisruption(
                regime=concrete_regime, damage_fraction=damage_fraction,
            ).apply(net0, seed=disruption_seed)
        except Exception as e:
            # Fatal disruption error: record 4 invalid rows for this regime
            for arch in architectures:
                raw_rows.append(_make_invalid_row(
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

        # For each architecture
        for arch in architectures:
            arch_id = str(arch["id"])
            strategy = str(arch["agent_strategy"])
            mode = str(arch["coordination_mode"])
            K_agents = int(arch["K_agents"])
            r = arch.get("r_visibility", None)
            r = None if r is None else int(r)
            run_id = f"U1_{cell_key}_{arch_id}_{regime_label}_{base_scenario_id:05d}"

            row: dict[str, Any] = {
                "series": series_id,
                "article": int(cfg.get("article", 4)),
                "run_id": run_id,
                "paired_id": f"U1_{cell_key}_{base_scenario_id:05d}",
                "pair_id": int(base_scenario_id),
                "cell_index": 0,  # not used for U1
                "config": arch_id,
                "config_label": str(arch.get("label", "")),
                "disruption_regime": regime_label,
                "spatial_subtype": spatial_subtype if regime_label == "D_spatial" else "random",
                "scenario_seed": int(scenario_seed),
                "network_seed": int(network_seed),
                "disruption_seed": int(disruption_seed),
                "network_hash": network_hash,
                "disruption_hash": disruption_hash,
                "topology": "urban",
                "N": int(N),
                "K_d": int(urban_meta["K_d"]),
                "m_damaged": int(n_failed),
                "damage_fraction": damage_fraction,
                "T_max": int(T_max),
                "mu": int(cfg["recovery"].get("mu", 1)),
                "agent_strategy": strategy,
                "coordination_mode": mode,
                "K_agents": K_agents,
                "r_visibility": -1 if r is None else int(r),
                "r_label": "r_inf" if r is None else f"r{r}",
                "F0": F0,
                "F_initial_damaged": F_damaged,
                "Q1": Q1,
                "N_failed_initial": n_failed,
                "mean_pairwise_distance_failed": float(dis_meta.get("mean_pairwise_distance_failed", 0.0)),
                "distance_to_nearest_arterial_mean": float(dis_meta.get("distance_to_nearest_arterial_mean", -1.0)),
                "damaged_by_role": json.dumps(dis_meta["damaged_by_role"], ensure_ascii=False),
                "fair_conditional_valid": bool(active_ok),  # sensitivity flag only
            }

            if F0 <= 0.0:
                row.update(_invalid_metrics("F0_zero"))
                raw_rows.append(row)
                continue

            # PRIMARY INCLUDES heavy scenarios: do NOT exclude on active_ok
            net = disrupted.copy()
            agents = _make_agents_for_arch(arch, network=net0, seed=scenario_seed)
            coordinator = create_coordinator(mode)
            try:
                Q_curve, n_rep_step, n_slots_step, n_rep_total = _simulate_fair_run(
                    network=net, F0=F0, agents=agents, coordinator=coordinator, T_max=T_max,
                )
            except Exception as e:
                row.update(_invalid_metrics(f"runtime_error:{type(e).__name__}"))
                raw_rows.append(row)
                continue

            metrics = compute_integral_metrics(Q_curve, t_e=1, Q_target=Q_target_frac * Q_curve[0])
            tau_95, not_recovered = _compute_tau95(Q_curve, Q_target_frac=Q_target_frac)
            row.update(metrics)
            row["rho_T5"] = _compute_early_rho(Q_curve, T_early=5)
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
            raw_rows.append(row)

    return raw_rows


def _make_invalid_row(
    cfg: dict, series_id: str, cell_key: str, N: int,
    base_scenario_id: int, arch: dict, regime_label: str, concrete_regime: str,
    spatial_subtype: str,
    scenario_seed: int, network_seed: int, disruption_seed: int,
    network_hash: str, disruption_hash: str,
    F0: float, F_damaged: float, n_failed: int, damaged_nodes: list,
    exclusion: str,
) -> dict:
    arch_id = str(arch["id"])
    row = {
        "series": series_id, "article": int(cfg.get("article", 4)),
        "run_id": f"U1_{cell_key}_{arch_id}_{regime_label}_{base_scenario_id:05d}",
        "paired_id": f"U1_{cell_key}_{base_scenario_id:05d}",
        "pair_id": int(base_scenario_id), "cell_index": 0,
        "config": arch_id, "config_label": str(arch.get("label", "")),
        "disruption_regime": regime_label, "spatial_subtype": spatial_subtype,
        "scenario_seed": int(scenario_seed), "network_seed": int(network_seed),
        "disruption_seed": int(disruption_seed), "network_hash": network_hash,
        "disruption_hash": disruption_hash, "topology": "urban",
        "N": int(N), "K_d": 0, "m_damaged": int(n_failed), "damage_fraction": 0.0,
        "T_max": 100, "mu": 1, "agent_strategy": str(arch["agent_strategy"]),
        "coordination_mode": str(arch["coordination_mode"]),
        "K_agents": int(arch["K_agents"]),
        "r_visibility": -1, "r_label": "r_inf",
        "F0": F0, "F_initial_damaged": F_damaged, "Q1": 0.0,
        "N_failed_initial": n_failed,
        "mean_pairwise_distance_failed": 0.0,
        "distance_to_nearest_arterial_mean": -1.0,
        "damaged_by_role": "{}",
        "fair_conditional_valid": False,
    }
    row.update(_invalid_metrics(exclusion))
    return row


def run_u1_series(
    config_path: str | Path = DEFAULT_CONFIG,
    output_root: str | Path = "results/raw/article4/U1",
    cells_filter: list[tuple[str, int]] | None = None,
    pair_filter: list[int] | None = None,
    verbose: bool = True,
) -> pd.DataFrame:
    cfg = load_u1_config(config_path)
    Ns = list(cfg["grid"]["N"])
    M = int(cfg["grid"]["M"])
    architectures = list(cfg["architectures"])

    rows: list[dict] = []
    for N in Ns:
        if cells_filter is not None and ("urban", int(N)) not in cells_filter:
            continue
        iter_pairs = range(M) if pair_filter is None else pair_filter
        for p in iter_pairs:
            if verbose and p % 20 == 0:
                print(f"[U1] N={N} scenario={p}/{M}")
            rows.extend(_run_one_scenario(cfg, N, p, architectures, M))

    df = pd.DataFrame(rows)
    out_dir = Path(output_root)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "raw_results.csv"
    df.to_csv(out_path, index=False)
    if verbose:
        print(f"[U1] wrote {out_path}: {len(df)} rows")
    return df
