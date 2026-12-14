"""
Runner серії FAIR статті 4.

Реалізує FAIR Protocol v1.1 (docs/FAIR_Protocol_v1_1.md):
- 10 (topology, N) клітинок × 6 архітектур × M=200 парних сценаріїв
- Усі 6 архітектур запускаються на ОДНАКОВОМУ (network, disruption) template
- Зберігається повна trajectory, τ95, repair-budget per step, fingerprints

Приклад використання:
    >>> from src.experiments.fair_runner import load_config, run_fair_series
    >>> cfg = load_config("FAIR")
    >>> run_fair_series(cfg, n_runs=3)  # smoke
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import yaml

from src.disruptions.node_failure import NodeFailureDisruption
from src.metrics.integral import compute_integral_metrics
from src.metrics.stochastic import compute_rho_CVaR, compute_rho_med
from src.network.base import Network
from src.network.flow import compute_max_flow
from src.recovery.agents import create_agent
from src.recovery.coordination import create_coordinator


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_DIR = ROOT / "config"
Q_TARGET_FRAC = 0.95


# ---------- Utilities (reused semantics from multi_agent_runner.py) ---------- #

def load_config(series: str = "FAIR", config_dir: str | Path = DEFAULT_CONFIG_DIR) -> dict:
    """Завантажує config/series_<SERIES>.yaml для FAIR серії."""
    path = Path(config_dir) / f"series_{series}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"Не знайдено config для {series}: {path}")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _stable_seed(*parts: object) -> int:
    """Стабільний seed з sha256."""
    text = "|".join(str(part) for part in parts)
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)


def _current_git_hash() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return "unknown"


def _network_hash(network: Network) -> str:
    payload = {
        "nodes": sorted(network.graph.nodes(), key=repr),
        "edges": sorted((repr(u), repr(v)) for u, v in network.graph.edges()),
        "base_capacities": sorted(
            (repr(u), repr(v), float(cap))
            for (u, v), cap in network._base_capacities.items()
        ),
        "suppliers": sorted(repr(node) for node in network.suppliers),
        "consumers": sorted(repr(node) for node in network.consumers),
        "base_supply": sorted((repr(node), float(value)) for node, value in network._base_supply.items()),
        "base_demand": sorted((repr(node), float(value)) for node, value in network._base_demand.items()),
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _disruption_hash(network: Network) -> str:
    payload = {
        "failed_nodes": sorted(repr(node) for node in network.failed_nodes),
        "irreversible_nodes": sorted(repr(node) for node in network.irreversible_nodes),
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def _has_active_supply_and_demand(network: Network) -> bool:
    active_suppliers = [node for node in network.suppliers if node not in network.failed_nodes]
    active_consumers = [node for node in network.consumers if node not in network.failed_nodes]
    return bool(active_suppliers) and bool(active_consumers)


def _create_network(cfg: dict, topology: str, N: int, seed: int) -> Network:
    net_cfg = dict(cfg["network"])
    net_cfg["N"] = int(N)
    common = {"N": int(N), "c_base": float(net_cfg.get("c_base", 100.0)), "seed": seed}
    if topology == "hierarchical":
        return Network.create("hierarchical", H=int(net_cfg.get("H", 4)),
                              b=int(net_cfg.get("b", 3)), **common)
    if topology == "reserved":
        return Network.create("reserved", H=int(net_cfg.get("H", 4)),
                              b=int(net_cfg.get("b", 3)),
                              K_res=int(net_cfg.get("K_res", 2)), **common)
    if topology == "hub":
        return Network.create("hub", h=int(net_cfg.get("h", 3)), **common)
    if topology == "dense":
        return Network.create("dense", k_avg=float(net_cfg.get("k_avg", 5.0)), **common)
    raise ValueError(f"FAIR: невідома topology {topology}")


def _make_agents_for_arch(arch: dict, network: Network, seed: int) -> list:
    """Створює K агентів заданої архітектури для одного прогону."""
    strategy = str(arch["agent_strategy"])
    K_agents = int(arch["K_agents"])
    r = arch.get("r_visibility", None)
    if r is not None:
        r = int(r)
    # offline_oracle ігнорує r, але для чистоти логу передаємо None
    agent_r = None if strategy == "offline_oracle" else r
    agents = []
    for agent_id in range(K_agents):
        rng = np.random.default_rng(
            _stable_seed(seed, strategy, agent_r, agent_id, arch["id"], "agent_rng")
        )
        agents.append(create_agent(strategy, agent_id=agent_id, r=agent_r,
                                   network=network, rng=rng))
    return agents


# ---------- Core simulation with per-step bookkeeping ---------- #

def _execute_actions(
    network: Network,
    actions: dict[int, object | None],
) -> tuple[int, int]:
    """Виконує repair-дії цього timestep.

    Returns:
        (n_unique_repairs, n_action_slots_used)

    n_unique_repairs: кількість унікальних вузлів, де дійсно виконано repair
      (вузол був у failed_nodes на момент виконання).
    n_action_slots_used: кількість агентів, які запропонували non-None action
      (включно з дублікатами/конфліктами, корисно для аудиту repair-budget).
    """
    unique_targets: set = set()
    slots_used = 0
    for agent_id, node in actions.items():
        if node is None:
            continue
        slots_used += 1
        unique_targets.add(node)
    repaired = 0
    for node in sorted(unique_targets):
        if node in network.failed_nodes:
            network.set_node_state(node, "active")
            repaired += 1
    return repaired, slots_used


def _simulate_fair_run(
    network: Network,
    F0: float,
    agents: list,
    coordinator,
    T_max: int,
) -> tuple[list[float], list[int], list[int], int]:
    """Симуляція одного FAIR прогону; повертає трайекторію і per-step метрики.

    Returns:
        Q_curve: [Q(0)=1.0, Q(1), ..., Q(T_max)], len T_max+1
        n_repaired_per_step: list length T_max; n_repaired_per_step[t-1] =
          кількість унікальних repairs на кроці t (0 для t=0, оскільки немає repair до першого timestep).
        n_slots_used_per_step: list length T_max; slots_used на кроці t.
        n_repaired_total: сума n_repaired_per_step.
    """
    Q_curve: list[float] = [1.0]
    n_repaired_per_step: list[int] = []
    n_slots_used_per_step: list[int] = []
    n_repaired_total = 0
    for t in range(1, T_max + 1):
        F_t = compute_max_flow(network)
        Q_curve.append(float(np.clip(F_t / F0 if F0 > 0.0 else 0.0, 0.0, 1.0)))
        if not network.failed_nodes:
            n_repaired_per_step.append(0)
            n_slots_used_per_step.append(0)
            continue
        actions = coordinator.allocate(agents, network, set(network.failed_nodes))
        repaired, slots_used = _execute_actions(network, actions)
        n_repaired_per_step.append(int(repaired))
        n_slots_used_per_step.append(int(slots_used))
        n_repaired_total += repaired
    return Q_curve, n_repaired_per_step, n_slots_used_per_step, n_repaired_total


def _compute_tau95(Q_curve: list[float], Q_target_frac: float = 0.95) -> tuple[float, bool]:
    """τ95 = first_post_disruption_threshold_index - 1.

    За конвенцією Q(0)=1: Q(0) завжди >= 0.95, тому шукаємо перший index
    у range(1, T+1), де Q(t) >= 0.95.
    Значення τ95 = (цей index) - 1, що дорівнює фактичній кількості
    repair-кроків до досягнення порогу.

    Returns:
        (tau_95 float or NaN, not_recovered_95 bool)
    """
    q_target = float(Q_target_frac) * Q_curve[0]  # under Q(0)=1 == Q_target_frac
    for t in range(1, len(Q_curve)):
        if Q_curve[t] >= q_target:
            return float(t - 1), False
    return float("nan"), True


def _compute_early_rho(Q_curve: list[float], T_early: int) -> float:
    """Інтегральна ρ_T за ранній горизонт [0, T_early]: mean(Q[0..T_early])."""
    if T_early < 0:
        raise ValueError(f"T_early має бути >=0, отримано {T_early}")
    if T_early >= len(Q_curve):
        return float(np.mean(Q_curve))
    return float(np.mean(Q_curve[:T_early + 1]))


# ---------- Per-scenario run with all 6 architectures ---------- #

def _invalid_metrics(reason: str) -> dict[str, object]:
    return {
        "valid": False,
        "exclusion_reason": reason,
        "non_recovered_95": True,
        "tau_95": float("nan"),
        "Q_final": float("nan"),
        "N_repaired_total": 0,
        "rho": float("nan"),
        "rho_T5": float("nan"),
        "rho_T10": float("nan"),
        "rho_T20": float("nan"),
        "rho_post_disruption": float("nan"),
        "L_T_cumulative_loss": float("nan"),
        "R_rb": float("nan"),
        "R_rp": float("nan"),
        "R_inf": float("nan"),
        "n_repaired_per_step": "[]",
        "n_slots_used_per_step": "[]",
    }


def _run_scenario_all_architectures(
    cfg: dict,
    topology: str,
    N: int,
    cell_index: int,
    pair_id: int,
    architectures: list[dict],
) -> tuple[list[dict], list[dict]]:
    """Виконує всі 6 архітектур на одному (network, disruption) template."""
    series_id = str(cfg["series"])
    seed_base = int(cfg.get("random_seed_base", cfg["constants"].get("random_seed_base", 10000)))

    # per-cell seed namespace, стабільно виводиться з (series, topology, N, pair_id)
    scenario_seed = _stable_seed(series_id, seed_base, topology, N, pair_id, "scenario")
    network_seed = _stable_seed(scenario_seed, "network")
    disruption_seed = _stable_seed(scenario_seed, "disruption")

    paired_id = f"FAIR_{topology}_N{N}_{pair_id:05d}"

    # Побудова ОДНОЇ base network + ОДНОГО disruption для всіх 6
    net0 = _create_network(cfg, topology=topology, N=N, seed=network_seed)
    network_hash = _network_hash(net0)
    F0 = compute_max_flow(net0)
    T_max = int(cfg["simulation"].get("T_max", 100))
    p_v = float(cfg["disruption"].get("p_v", 0.20))
    Q_target_frac = float(cfg["simulation"].get("Q_target_frac", 0.95))

    if F0 <= 0.0:
        disrupted_template = net0.copy()
        disruption_hash = ""
        F_initial_damaged = 0.0
        n_failed_initial = 0
        failed_nodes_initial: list = []
        active_ok = False
    else:
        disrupted_template = NodeFailureDisruption(p_v=p_v).apply(net0, seed=disruption_seed)
        disruption_hash = _disruption_hash(disrupted_template)
        F_initial_damaged = float(compute_max_flow(disrupted_template))
        n_failed_initial = int(len(disrupted_template.failed_nodes))
        failed_nodes_initial = sorted(repr(node) for node in disrupted_template.failed_nodes)
        active_ok = _has_active_supply_and_demand(disrupted_template)

    raw_rows: list[dict] = []
    q_rows: list[dict] = []

    for arch in architectures:
        arch_id = str(arch["id"])
        strategy = str(arch["agent_strategy"])
        mode = str(arch["coordination_mode"])
        K_agents = int(arch["K_agents"])
        r = arch.get("r_visibility", None)
        r = None if r is None else int(r)
        run_id = f"FAIR_{topology}_N{N}_{arch_id}_{pair_id:05d}"

        row = {
            "series": series_id,
            "article": int(cfg.get("article", 4)),
            "run_id": run_id,
            "paired_id": paired_id,
            "pair_id": int(pair_id),
            "cell_index": int(cell_index),
            "config": arch_id,
            "config_label": str(arch.get("label", "")),
            "scenario_seed": int(scenario_seed),
            "network_seed": int(network_seed),
            "disruption_seed": int(disruption_seed),
            "network_hash": network_hash,
            "disruption_hash": disruption_hash,
            "topology": topology,
            "N": int(N),
            "H": int(cfg["network"].get("H", 4)),
            "b": int(cfg["network"].get("b", 3)),
            "K_res": int(cfg["network"].get("K_res", 2)),
            "p_v": p_v,
            "T_max": T_max,
            "mu": int(cfg["recovery"].get("mu", 1)),
            "agent_strategy": strategy,
            "coordination_mode": mode,
            "K_agents": K_agents,
            "r_visibility": -1 if r is None else int(r),  # -1 == inf для CSV-friendliness
            "r_label": "r_inf" if r is None else f"r{r}",
            "F0": float(F0),
            "F_initial_damaged": float(F_initial_damaged),
            "N_failed_initial": int(n_failed_initial),
            "failed_nodes_initial": json.dumps(failed_nodes_initial, ensure_ascii=False),
        }

        if F0 <= 0.0:
            row.update(_invalid_metrics("F0_zero"))
            raw_rows.append(row)
            continue
        if not active_ok:
            row.update(_invalid_metrics("supply_or_demand_destroyed"))
            raw_rows.append(row)
            continue

        # КРИТИЧНО: кожна архітектура отримує свою копію
        net = disrupted_template.copy()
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
        row.update(metrics)  # rho, R_rb, R_rp, R_inf
        row["rho_T5"] = _compute_early_rho(Q_curve, T_early=5)
        row["rho_T10"] = _compute_early_rho(Q_curve, T_early=10)
        row["rho_T20"] = _compute_early_rho(Q_curve, T_early=20)
        # Post-disruption integral rho' = mean(Q[1..T]) per Protocol v1.2 sensitivity
        row["rho_post_disruption"] = float(np.mean(Q_curve[1:])) if len(Q_curve) > 1 else float("nan")
        # Cumulative normalized performance loss L_T = (T+1)(1 - rho_T) under Q(0)=1
        row["L_T_cumulative_loss"] = float((T_max + 1) * (1.0 - row["rho"]))
        row["tau_95"] = tau_95
        row["non_recovered_95"] = bool(not_recovered)
        row["valid"] = True
        row["exclusion_reason"] = ""
        row["Q_final"] = float(Q_curve[-1])
        row["N_repaired_total"] = int(n_rep_total)
        row["n_repaired_per_step"] = json.dumps(list(map(int, n_rep_step)), ensure_ascii=False)
        row["n_slots_used_per_step"] = json.dumps(list(map(int, n_slots_step)), ensure_ascii=False)
        # Санітарний invariant per-step: n_unique_repairs ≤ K_agents
        row["repair_budget_ok"] = bool(all(int(x) <= K_agents for x in n_rep_step))
        raw_rows.append(row)
        q_rows.extend(
            {
                "run_id": run_id,
                "paired_id": paired_id,
                "pair_id": int(pair_id),
                "topology": topology,
                "N": int(N),
                "config": arch_id,
                "t": t,
                "Q": float(Q),
            }
            for t, Q in enumerate(Q_curve)
        )

    # Паритетний санітарний check: усі 6 архітектур мають однакові fingerprints
    hashes_net = {row["network_hash"] for row in raw_rows}
    hashes_dis = {row["disruption_hash"] for row in raw_rows}
    if len(hashes_net) != 1 or len(hashes_dis) != 1:
        raise RuntimeError(
            f"FAIR pairing broken at {paired_id}: "
            f"network_hashes={hashes_net}, disruption_hashes={hashes_dis}"
        )

    return raw_rows, q_rows


# ---------- Aggregation ---------- #

def _es_variant_B(values: np.ndarray, alpha: float = 0.10) -> float:
    """CVaR variant B (Expected Shortfall, Rockafellar-Uryasev consistent).

    Interpolates fractional tail weight for non-integer alpha*n.
    """
    v = np.sort(np.asarray(values, dtype=float))
    n = len(v)
    if n == 0:
        return float("nan")
    k_float = alpha * n
    k_full = int(np.floor(k_float))
    frac = k_float - k_full
    if k_full >= n:
        return float(v.mean())
    tail_sum = v[:k_full].sum() if k_full > 0 else 0.0
    tail_sum += frac * v[k_full]
    denom = (k_full + frac) if (k_full + frac) > 0 else 1.0
    return float(tail_sum / denom)


def _pessimistic_cvar(
    rho_valid: np.ndarray,
    n_invalid: int,
    pessimistic_value: float,
    alpha: float = 0.10,
) -> float:
    """CVaR variant C: augment, resort, take mean of worst floor(α*n_total).

    Протокол v1.1 §5: правильна форма — повна вибірка з доданими
    pessimistic_value для виключених реалізацій, сортування, mean of worst.
    """
    if len(rho_valid) == 0 and n_invalid == 0:
        return float("nan")
    augmented = np.concatenate([
        np.asarray(rho_valid, dtype=float),
        np.full(int(n_invalid), float(pessimistic_value)),
    ])
    sorted_aug = np.sort(augmented)
    n_tail = max(1, int(np.floor(alpha * len(sorted_aug))))
    return float(sorted_aug[:n_tail].mean())


def _aggregate_fair(raw_df: pd.DataFrame, alpha: float, T_max: int) -> pd.DataFrame:
    """Per-cell × per-config агрегація з conditional + pessimistic CVaR."""
    pess_1_over_T = 1.0 / (T_max + 1)
    rows: list[dict[str, Any]] = []
    for (topology, N, config), group_all in raw_df.groupby(["topology", "N", "config"]):
        group = group_all[group_all["valid"]].copy()
        rho = group["rho"].astype(float).to_numpy()
        n_total = int(len(group_all))
        n_valid = int(len(group))
        n_invalid = n_total - n_valid
        row = {
            "topology": topology,
            "N": int(N),
            "config": config,
            "n_total": n_total,
            "n_valid": n_valid,
            "n_invalid": n_invalid,
            "exclusion_fraction": float(n_invalid / n_total) if n_total else float("nan"),
            "rho_mean": float(np.mean(rho)) if n_valid else float("nan"),
            "rho_med": compute_rho_med(pd.Series(rho)) if n_valid else float("nan"),
            "rho_CVaR_conditional": compute_rho_CVaR(pd.Series(rho), alpha=alpha) if n_valid else float("nan"),
            "rho_CVaR_ES_variant_B": _es_variant_B(rho, alpha) if n_valid else float("nan"),
            "rho_CVaR_pess_1_over_T": _pessimistic_cvar(rho, n_invalid, pess_1_over_T, alpha),
            "rho_CVaR_pess_0": _pessimistic_cvar(rho, n_invalid, 0.0, alpha),
            "rho_post_disruption_med": float(group["rho_post_disruption"].median()) if n_valid else float("nan"),
            "L_T_cumulative_loss_med": float(group["L_T_cumulative_loss"].median()) if n_valid else float("nan"),
            # early ρ_T descriptive medians
            "rho_T5_med": float(group["rho_T5"].median()) if n_valid else float("nan"),
            "rho_T10_med": float(group["rho_T10"].median()) if n_valid else float("nan"),
            "rho_T20_med": float(group["rho_T20"].median()) if n_valid else float("nan"),
            "tau_95_med": float(group["tau_95"].median()) if n_valid else float("nan"),
            "non_recovered_95_frac": float(group["non_recovered_95"].mean()) if n_valid else float("nan"),
        }
        rows.append(row)
    return pd.DataFrame(rows).sort_values(["topology", "N", "config"]).reset_index(drop=True)


# ---------- Output ---------- #

def _resolve_output_path(config_path: str | Path, output_dir: str | Path) -> Path:
    path = Path(config_path)
    if path.is_absolute():
        return path
    parts = path.parts
    if parts and parts[0] == "results":
        return Path(output_dir).joinpath(*parts[1:])
    return Path(output_dir) / path


def _save_outputs(
    cfg: dict,
    raw_df: pd.DataFrame,
    agg_df: pd.DataFrame,
    q_rows: list[dict],
    output_dir: str | Path,
    elapsed: float,
    M_actual: int | None = None,
) -> None:
    series_id = str(cfg["series"])
    raw_dir = _resolve_output_path(cfg["output"]["raw_dir"], output_dir)
    agg_dir = _resolve_output_path(cfg["output"]["aggregated_dir"], output_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    agg_dir.mkdir(parents=True, exist_ok=True)
    raw_df.to_csv(raw_dir / "raw_results.csv", index=False)
    if q_rows:
        pd.DataFrame(q_rows).to_parquet(raw_dir / "Q_curves.parquet", index=False)
    agg_df.to_csv(agg_dir / f"{series_id}_descriptive_statistics.csv", index=False)

    # Compact per-cell metadata
    cells_from_config = cfg.get("varying", {}).get("cells", [])
    architectures = [arch["id"] for arch in cfg.get("architectures", [])]
    metadata = {
        "article": int(cfg.get("article", 4)),
        "series_id": series_id,
        "description": cfg.get("description", ""),
        "protocol_version": cfg.get("protocol", {}).get("version", "1.1"),
        "protocol_file": cfg.get("protocol", {}).get("file", ""),
        "depends_on": cfg.get("depends_on", []),
        "paired_design": bool(cfg.get("paired_design", True)),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "git_commit_hash": _current_git_hash(),
        "python_version": sys.version.split()[0],
        "cells": cells_from_config,
        "architectures": architectures,
        "M_per_cell": int(M_actual) if M_actual is not None else int(cfg.get("n_runs", cfg["constants"].get("M", 200))),
        "T": int(cfg["simulation"].get("T_max", 100)),
        "alpha_cvar": float(cfg["metrics"].get("alpha_cvar", 0.10)),
        "bootstrap_B": int(cfg["metrics"].get("bootstrap_B", 2000)),
        "random_seed_base": int(cfg.get("random_seed_base", cfg["constants"].get("random_seed_base", 10000))),
        "p_v": float(cfg["disruption"].get("p_v", 0.20)),
        "pessimistic_cvar_default": cfg.get("protocol", {}).get("locks", {}).get(
            "pessimistic_cvar_default", "1_over_T_plus_1"),
        "pessimistic_cvar_extreme": cfg.get("protocol", {}).get("locks", {}).get(
            "pessimistic_cvar_extreme", 0.0),
        "n_rows_total": int(len(raw_df)),
        "n_rows_valid": int(raw_df["valid"].sum()) if "valid" in raw_df else -1,
        "elapsed_seconds": round(elapsed, 2),
    }
    metadata.update(cfg.get("metadata", {}))
    with open(raw_dir / "run_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)


# ---------- Main entry ---------- #

def run_fair_series(
    cfg: dict,
    n_runs: int | None = None,
    output_dir: str | Path = "results",
    topology_filter: str | None = None,
    N_filter: Iterable[int] | None = None,
    architecture_filter: Iterable[str] | None = None,
    smoke: bool = False,
    progress_interval: int = 10,
) -> pd.DataFrame:
    """Запускає FAIR серію: 10 клітинок × 6 архітектур × M парних сценаріїв.

    Args:
        cfg: FAIR config (див. config/series_FAIR.yaml).
        n_runs: якщо передано, перевизначає M (для smoke-тестів).
        output_dir: корінь results/, куди писати raw та aggregated.
        topology_filter: якщо передано, залишає тільки цю topology.
        N_filter: якщо передано, залишає тільки ці N значення.
        architecture_filter: якщо передано, залишає тільки ці архітектури.
        smoke: якщо True, M=3 (перевизначає n_runs).
        progress_interval: кожні скільки відсотків друкувати progress.
    """
    series_id = str(cfg["series"])
    cells: list[dict] = list(cfg.get("varying", {}).get("cells", []))
    architectures: list[dict] = list(cfg.get("architectures", []))
    if not cells:
        raise ValueError("FAIR config: varying.cells is empty")
    if not architectures:
        raise ValueError("FAIR config: architectures is empty")

    if topology_filter:
        cells = [c for c in cells if c["topology"] == topology_filter]
    if N_filter is not None:
        wanted = {int(x) for x in N_filter}
        cells = [c for c in cells if int(c["N"]) in wanted]
    if architecture_filter is not None:
        wanted_arch = {str(x) for x in architecture_filter}
        architectures = [a for a in architectures if str(a["id"]) in wanted_arch]
    if not cells or not architectures:
        raise ValueError("FAIR фільтри не залишили жодної клітинки.")

    if smoke:
        M = 3
    elif n_runs is not None:
        M = int(n_runs)
    else:
        M = int(cfg.get("n_runs", cfg["constants"].get("M", 200)))

    T_max = int(cfg["simulation"].get("T_max", 100))
    alpha = float(cfg["metrics"].get("alpha_cvar", 0.10))

    total_runs = len(cells) * len(architectures) * M
    print(f"\nСерія {series_id}: {len(cells)} cells × {len(architectures)} arch × {M} pairs "
          f"= {total_runs} total runs")
    start = time.perf_counter()

    raw_rows: list[dict] = []
    q_rows: list[dict] = []
    done = 0
    report_every = max(1, total_runs // max(1, progress_interval))
    for cell_index, cell in enumerate(cells):
        topology = str(cell["topology"])
        N = int(cell["N"])
        for pair_id in range(1, M + 1):
            scenario_raw, scenario_q = _run_scenario_all_architectures(
                cfg=cfg,
                topology=topology,
                N=N,
                cell_index=cell_index,
                pair_id=pair_id,
                architectures=architectures,
            )
            raw_rows.extend(scenario_raw)
            q_rows.extend(scenario_q)
            done += len(scenario_raw)
            if done % report_every == 0 or done >= total_runs:
                print(f"  progress: {done}/{total_runs}")

    raw_df = pd.DataFrame(raw_rows)
    agg_df = _aggregate_fair(raw_df, alpha=alpha, T_max=T_max)
    elapsed = time.perf_counter() - start
    _save_outputs(cfg, raw_df, agg_df, q_rows, output_dir=output_dir, elapsed=elapsed, M_actual=M)
    print(f"{series_id} complete in {elapsed:.1f}s; rows={len(raw_df)}, "
          f"valid={int(raw_df['valid'].sum())}")
    return raw_df


# Public exports ------------------------------------------------------ #

__all__ = [
    "load_config",
    "run_fair_series",
    "_compute_tau95",
    "_compute_early_rho",
    "_pessimistic_cvar",
    "_run_scenario_all_architectures",
]


if __name__ == "__main__":  # pragma: no cover
    import argparse
    p = argparse.ArgumentParser(description="FAIR series runner (Article 4)")
    p.add_argument("--smoke", action="store_true", help="Run M=3 smoke test")
    p.add_argument("--n-runs", type=int, default=None, help="Override M per cell")
    p.add_argument("--topology", type=str, default=None)
    p.add_argument("--N", type=int, nargs="*", default=None)
    p.add_argument("--arch", type=str, nargs="*", default=None)
    args = p.parse_args()
    cfg = load_config("FAIR")
    run_fair_series(
        cfg,
        n_runs=args.n_runs,
        smoke=args.smoke,
        topology_filter=args.topology,
        N_filter=args.N,
        architecture_filter=args.arch,
    )
