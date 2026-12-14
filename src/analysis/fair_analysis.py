"""
Аналіз серії FAIR для статті 4.

Реалізує FAIR Protocol v1.1:
- 7 парних контрастів Δ₁..Δ₇ per cell з paired bootstrap 95% CI
- TOST equivalence для Δ₃, Δ₄
- Non-inferiority для Δ₂, Δ₅
- Superiority для Δ₁, Δ₆, Δ₇
- Holm step-down within each cell (7 members, α=0.05)
- Intersection-Union Test for global H5 across cells
- Wilcoxon signed-rank p-value + rank-biserial correlation (AUXILIARY)
- Pessimistic CVaR sensitivity (1/(T+1) і 0.0)
- Early resilience ρ_T5, ρ_T10, ρ_T20 (без margins)

Приклад використання:
    python -m src.analysis.fair_analysis
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from scipy import stats

from src.metrics.stochastic import compute_rho_CVaR


ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "results" / "raw" / "article4" / "FAIR"
AGG_DIR = ROOT / "results" / "aggregated" / "article4"
FIG_DIR = ROOT / "results" / "figures" / "article4"
RAW_PATH = RAW_DIR / "raw_results.csv"
METADATA_PATH = RAW_DIR / "run_metadata.json"

ALPHA_CVAR = 0.10
BOOTSTRAP_B = 2000
ALPHA_FAMILY = 0.05

# Contrasts per Protocol v1.1 §2
CONTRASTS = [
    # (name, config_a, config_b, kind, margin)
    # kind:
    #   superiority           — H0: Δ ≤ 0; reject iff lower one-sided CI > 0
    #   non_inferiority_lower — H0: Δ ≤ -margin; reject iff lower one-sided CI > -margin (H2-style)
    #   non_inferiority_upper — H0: Δ ≥ +margin; reject iff upper one-sided CI < +margin (H5-style)
    #   equivalence           — H0: |Δ| ≥ margin; reject iff lower > -margin AND upper < +margin (TOST)
    ("Delta_1", "C3-static", "C1",        "superiority",           None),
    # Δ₂ = J(C3-greedy) − J(C3-static). We want C3-greedy NOT practically worse than C3-static.
    # NI (lower-direction): reject H0: Δ₂ ≤ -0.002 iff lower CI > -0.002.
    ("Delta_2", "C3-greedy", "C3-static", "non_inferiority_lower", 0.002),
    ("Delta_3", "G3",        "C3-static", "equivalence",           0.002),
    ("Delta_4", "G3",        "L3",        "equivalence",           0.002),
    # Δ₅ = J(C3-greedy) − J(L3). We want decentralization cost small, NI (upper-direction):
    # reject H0: Δ₅ ≥ 0.003 iff upper CI < 0.003.
    ("Delta_5", "C3-greedy", "L3",        "non_inferiority_upper", 0.003),  # PRIMARY
    ("Delta_6", "L3",        "C1",        "superiority",           None),
    ("Delta_7", "L3",        "L1",        "superiority",           None),
]


# ------------------------------- Bootstrap -------------------------------- #

def _stable_resample_seed(cell_key: str, bootstrap_idx: int) -> int:
    text = f"FAIR|v1.1|{cell_key}|{bootstrap_idx}"
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)


def _cvar_variant_A(values: np.ndarray, alpha: float = ALPHA_CVAR) -> float:
    """CVaR variant A (conditional, floor): mean of worst floor(α·n)."""
    v = np.sort(np.asarray(values, dtype=float))
    n = len(v)
    k = max(1, int(np.floor(alpha * n)))
    return float(v[:k].mean())


def _cvar_variant_B_ES(values: np.ndarray, alpha: float = ALPHA_CVAR) -> float:
    """CVaR variant B (exact empirical Expected Shortfall, Rockafellar-Uryasev consistent).

    For non-integer α·n, interpolates the tail boundary between the floor index
    and the ceil index with a fractional weight; matches the ES definition
    ES_α(X) = -(1/α)·(E[X·1{X≤q_α(X)}] + q_α(X)·(α - P(X<q_α(X)))) for empirical dist.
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
    # Fractional weight for the (k_full+1)-th worst value
    tail_sum += frac * v[k_full]
    denom = (k_full + frac) if (k_full + frac) > 0 else 1.0
    return float(tail_sum / denom)


def paired_bootstrap_delta_pessimistic(
    rho_a_augmented: np.ndarray,
    rho_b_augmented: np.ndarray,
    cell_key: str,
    B: int = BOOTSTRAP_B,
    alpha: float = ALPHA_CVAR,
) -> dict:
    """Paired bootstrap on augmented samples with pessimistic fill.

    Caller must pre-augment rho_a and rho_b with the SAME pessimistic value
    for excluded pairs so that pairing is preserved. This function then
    resamples pair indices and computes Δ = CVaR(a_augmented) − CVaR(b_augmented)
    per resample using variant A on the augmented arrays.

    Pessimistic CVaR (variant C) is a SENSITIVITY bound, not a counterfactual
    estimate. The difference of two pessimistic CVaRs is NOT a guaranteed
    lower bound on the architectural contrast.
    """
    return paired_bootstrap_delta(rho_a_augmented, rho_b_augmented, cell_key, B, alpha)


def paired_bootstrap_delta(
    rho_a: np.ndarray,
    rho_b: np.ndarray,
    cell_key: str,
    B: int = BOOTSTRAP_B,
    alpha: float = ALPHA_CVAR,
) -> dict:
    """Paired bootstrap for Δ = CVaR(a) − CVaR(b) з SHARED pair resampling.

    Returns:
        {
            'delta_obs': спостережена різниця CVaR(a) − CVaR(b) на оригінальних даних,
            'delta_boot': np.ndarray розміру B — bootstrap distribution,
            'ci_95_two_sided': (lo, hi) перцентили 2.5%/97.5%,
            'ci_95_one_sided_lower': lo перцентиль 5.0%,
            'ci_95_one_sided_upper': hi перцентиль 95.0%,
            'n_pairs': кількість парних сценаріїв,
        }
    """
    a = np.asarray(rho_a, dtype=float)
    b = np.asarray(rho_b, dtype=float)
    if a.shape != b.shape:
        raise ValueError(f"paired bootstrap: shapes differ: {a.shape} vs {b.shape}")
    n = len(a)
    if n == 0:
        return {
            "delta_obs": float("nan"), "delta_boot": np.array([]),
            "ci_95_two_sided": (float("nan"), float("nan")),
            "ci_95_one_sided_lower": float("nan"),
            "ci_95_one_sided_upper": float("nan"),
            "n_pairs": 0,
        }
    delta_obs = _cvar_variant_A(a, alpha) - _cvar_variant_A(b, alpha)
    deltas = np.empty(B, dtype=float)
    base_seed = _stable_resample_seed(cell_key, 0)
    rng = np.random.default_rng(base_seed)
    for b_idx in range(B):
        idx = rng.integers(0, n, size=n)
        deltas[b_idx] = _cvar_variant_A(a[idx], alpha) - _cvar_variant_A(b[idx], alpha)
    return {
        "delta_obs": float(delta_obs),
        "delta_boot": deltas,
        "ci_95_two_sided": (float(np.percentile(deltas, 2.5)),
                             float(np.percentile(deltas, 97.5))),
        "ci_95_one_sided_lower": float(np.percentile(deltas, 5.0)),
        "ci_95_one_sided_upper": float(np.percentile(deltas, 95.0)),
        "n_pairs": n,
    }


# ------------------------------- Decision rules ------------------------------- #

def apply_decision_rule(
    delta_obs: float,
    ci_two_sided: tuple[float, float],
    one_sided_lower: float,
    one_sided_upper: float,
    kind: str,
    margin: float | None,
) -> dict:
    """Застосовפє правило рішення відповідно до типу гіпотези.

    Returns dict with keys:
        decision: 'reject_H0' | 'fail_to_reject' | 'inconclusive' | 'inside_margin'
        verdict: human-readable label
    """
    lo2, hi2 = ci_two_sided
    if kind == "superiority":
        # H0: Δ ≤ 0; reject iff lower one-sided bound > 0
        if one_sided_lower > 0:
            return {"decision": "reject_H0", "verdict": "superior"}
        if one_sided_upper < 0:
            return {"decision": "reject_H0_inverse", "verdict": "inferior"}
        return {"decision": "fail_to_reject", "verdict": "inconclusive"}
    if kind == "non_inferiority_upper":
        if margin is None:
            raise ValueError("non_inferiority_upper requires margin")
        # H5-style: Δ_a > Δ_b is "bad" (too much decentralization cost).
        # H0: Δ ≥ +margin; reject iff upper one-sided bound < +margin.
        if one_sided_upper < margin:
            return {"decision": "reject_H0", "verdict": "non_inferior"}
        return {"decision": "fail_to_reject", "verdict": "possibly_inferior"}
    if kind == "non_inferiority_lower":
        if margin is None:
            raise ValueError("non_inferiority_lower requires margin")
        # H2-style: Δ_a < Δ_b is "bad" (virtual update is harmful).
        # H0: Δ ≤ -margin; reject iff lower one-sided bound > -margin.
        if one_sided_lower > -margin:
            return {"decision": "reject_H0", "verdict": "non_inferior"}
        return {"decision": "fail_to_reject", "verdict": "possibly_inferior"}
    # Legacy alias kept for backward compat: treat "non_inferiority" as upper
    if kind == "non_inferiority":
        if margin is None:
            raise ValueError("non_inferiority requires margin")
        if one_sided_upper < margin:
            return {"decision": "reject_H0", "verdict": "non_inferior"}
        return {"decision": "fail_to_reject", "verdict": "possibly_inferior"}
    if kind == "equivalence":
        if margin is None:
            raise ValueError("equivalence requires margin")
        # TOST: both one-sided CIs within ±margin (90% total → each at 5% tail)
        # For 90% two-sided equivalence region [-margin, +margin]:
        # we need lower bound > -margin AND upper bound < +margin
        # Approx: using 5%/95% percentiles of bootstrap
        if one_sided_lower > -margin and one_sided_upper < margin:
            return {"decision": "reject_H0", "verdict": "equivalent"}
        return {"decision": "fail_to_reject", "verdict": "non_equivalent"}
    raise ValueError(f"Unknown hypothesis kind: {kind}")


def holm_correction(p_values: dict[str, float], alpha_family: float = ALPHA_FAMILY) -> dict[str, dict]:
    """Holm step-down correction.

    Sorts OBSERVED p-values from smallest to largest; uses sequential thresholds
    α/(k−i+1) where k = total hypotheses, i = rank position (1..k).

    Returns:
        {hypothesis_id: {'p_value': raw, 'p_adj': adjusted, 'rejected': bool, 'rank': int}}
    """
    k = len(p_values)
    if k == 0:
        return {}
    ordered = sorted(p_values.items(), key=lambda kv: kv[1])
    out: dict[str, dict] = {}
    # Classic Holm procedure
    rejected_up_to_idx = -1
    for i, (name, p) in enumerate(ordered, start=1):
        threshold = alpha_family / (k - i + 1)
        if i == rejected_up_to_idx + 2:  # non-contiguous: once fail, cascade fails
            pass
        if p <= threshold and (rejected_up_to_idx == i - 2):
            rejected_up_to_idx = i - 1
    # Compute adjusted p-values (monotonic)
    p_adj_ordered: list[float] = []
    cum_max = 0.0
    for i, (name, p) in enumerate(ordered, start=1):
        p_adj_raw = p * (k - i + 1)
        cum_max = max(cum_max, p_adj_raw)
        p_adj_ordered.append(min(1.0, cum_max))
    for i, ((name, p), p_adj) in enumerate(zip(ordered, p_adj_ordered), start=1):
        out[name] = {
            "p_value": float(p),
            "p_adj": float(p_adj),
            "rejected": bool(p_adj <= alpha_family),
            "rank": int(i),
        }
    return out


# ------------------------------- Auxiliary tests ------------------------------- #

def wilcoxon_and_rbc(rho_a: np.ndarray, rho_b: np.ndarray) -> dict:
    """Wilcoxon signed-rank p-value + rank-biserial correlation (AUXILIARY).

    Returns NaN for degenerate cases (all-zero diffs).
    """
    a = np.asarray(rho_a, dtype=float)
    b = np.asarray(rho_b, dtype=float)
    diff = a - b
    nz = diff[diff != 0.0]
    if len(nz) == 0:
        return {
            "wilcoxon_statistic": float("nan"),
            "wilcoxon_p": float("nan"),
            "rank_biserial_r": 0.0,
            "n_nonzero": 0,
            "n_pos": 0,
            "n_neg": 0,
            "median_diff": 0.0,
        }
    try:
        w = stats.wilcoxon(nz, alternative="two-sided", zero_method="wilcox")
        stat, p = float(w.statistic), float(w.pvalue)
    except Exception:
        stat, p = float("nan"), float("nan")
    # Matched-pairs RBC: r = (W+ − W−) / (W+ + W−)
    ranks = np.argsort(np.argsort(np.abs(nz))) + 1
    w_plus = float(np.sum(ranks[nz > 0]))
    w_minus = float(np.sum(ranks[nz < 0]))
    denom = w_plus + w_minus
    rbc = (w_plus - w_minus) / denom if denom > 0 else 0.0
    return {
        "wilcoxon_statistic": stat,
        "wilcoxon_p": p,
        "rank_biserial_r": float(rbc),
        "n_nonzero": int(len(nz)),
        "n_pos": int(np.sum(nz > 0)),
        "n_neg": int(np.sum(nz < 0)),
        "median_diff": float(np.median(diff)),
    }


# ------------------------------- Main contrasts ------------------------------- #

@dataclass
class ContrastResult:
    name: str
    topology: str
    N: int
    config_a: str
    config_b: str
    kind: str
    margin: float | None
    cvar_a: float
    cvar_b: float
    delta_obs: float
    ci_two_sided: tuple[float, float]
    one_sided_lower: float
    one_sided_upper: float
    n_pairs: int
    decision: str
    verdict: str
    wilcoxon_p: float
    rbc: float
    median_diff: float
    # For non-inferiority / equivalence: approximate "p-value proxy" for Holm
    # (one-sided bootstrap p vs margin for NI/equivalence; two-sided for superiority)
    p_proxy: float

    def to_row(self) -> dict:
        return {
            "name": self.name,
            "topology": self.topology,
            "N": int(self.N),
            "config_a": self.config_a,
            "config_b": self.config_b,
            "kind": self.kind,
            "margin": self.margin,
            "cvar_a": self.cvar_a,
            "cvar_b": self.cvar_b,
            "delta_obs": self.delta_obs,
            "ci_lower_95": self.ci_two_sided[0],
            "ci_upper_95": self.ci_two_sided[1],
            "one_sided_lower_5pct": self.one_sided_lower,
            "one_sided_upper_95pct": self.one_sided_upper,
            "n_pairs": self.n_pairs,
            "decision": self.decision,
            "verdict": self.verdict,
            "wilcoxon_p": self.wilcoxon_p,
            "rank_biserial_r": self.rbc,
            "median_diff": self.median_diff,
            "p_proxy": self.p_proxy,
        }


def _bootstrap_p_proxy(delta_boot: np.ndarray, kind: str, margin: float | None) -> float:
    """Approximate p-value для Holm, узгоджений з tivпом гіпотези.

    - superiority: P(Δ_boot ≤ 0) under H0 Δ=0 approximated by resample proportion
    - non_inferiority: P(Δ_boot ≥ margin) ← більше означає "гірше"
    - equivalence: max of two one-sided P (for symmetric ±margin)
    """
    if len(delta_boot) == 0:
        return float("nan")
    if kind == "superiority":
        # fraction of bootstrap samples ≤ 0 (one-sided)
        return float(np.mean(delta_boot <= 0.0))
    if kind == "non_inferiority_upper" or kind == "non_inferiority":
        if margin is None:
            return float("nan")
        # p = P(Δ_boot ≥ +margin) — higher Δ means more cost; p is prob null is true.
        return float(np.mean(delta_boot >= margin))
    if kind == "non_inferiority_lower":
        if margin is None:
            return float("nan")
        # p = P(Δ_boot ≤ -margin) — lower Δ means harm; p is prob null is true.
        return float(np.mean(delta_boot <= -margin))
    if kind == "equivalence":
        if margin is None:
            return float("nan")
        p_upper = float(np.mean(delta_boot >= margin))
        p_lower = float(np.mean(delta_boot <= -margin))
        return float(max(p_upper, p_lower))
    return float("nan")


def compute_cell_contrasts(
    cell_df: pd.DataFrame,
    topology: str,
    N: int,
    B: int = BOOTSTRAP_B,
    alpha: float = ALPHA_CVAR,
) -> list[ContrastResult]:
    """Для однієї (topology, N) клітинки обчислює всі 7 контрастів."""
    # Побудова wide-table pair_id × config → rho, тільки для paired-valid runs
    valid = cell_df[cell_df["valid"]].copy()
    pivot = valid.pivot_table(index="pair_id", columns="config", values="rho")
    cell_key = f"{topology}_N{N}"

    out: list[ContrastResult] = []
    for name, cfg_a, cfg_b, kind, margin in CONTRASTS:
        if cfg_a not in pivot.columns or cfg_b not in pivot.columns:
            continue
        pair_mask = pivot[[cfg_a, cfg_b]].dropna().index
        a = pivot.loc[pair_mask, cfg_a].to_numpy()
        b = pivot.loc[pair_mask, cfg_b].to_numpy()
        if len(a) == 0:
            continue
        boot = paired_bootstrap_delta(a, b, cell_key=f"{cell_key}_{name}", B=B, alpha=alpha)
        decision = apply_decision_rule(
            boot["delta_obs"],
            boot["ci_95_two_sided"],
            boot["ci_95_one_sided_lower"],
            boot["ci_95_one_sided_upper"],
            kind=kind,
            margin=margin,
        )
        aux = wilcoxon_and_rbc(a, b)
        p_proxy = _bootstrap_p_proxy(boot["delta_boot"], kind, margin)
        out.append(ContrastResult(
            name=name,
            topology=topology,
            N=int(N),
            config_a=cfg_a,
            config_b=cfg_b,
            kind=kind,
            margin=margin,
            cvar_a=_cvar_variant_A(a, alpha),
            cvar_b=_cvar_variant_A(b, alpha),
            delta_obs=boot["delta_obs"],
            ci_two_sided=boot["ci_95_two_sided"],
            one_sided_lower=boot["ci_95_one_sided_lower"],
            one_sided_upper=boot["ci_95_one_sided_upper"],
            n_pairs=boot["n_pairs"],
            decision=decision["decision"],
            verdict=decision["verdict"],
            wilcoxon_p=aux["wilcoxon_p"],
            rbc=aux["rank_biserial_r"],
            median_diff=aux["median_diff"],
            p_proxy=p_proxy,
        ))
    return out


# ------------------------------- IUT for global H5 ------------------------------- #

EXPECTED_FAIR_CELLS = (
    "hierarchical_N30", "hierarchical_N50", "hierarchical_N80",
    "hierarchical_N120", "hierarchical_N160", "hierarchical_N200",
    "dense_N30", "dense_N50", "dense_N80", "dense_N120",
)


def iut_global_h5(
    contrasts_by_cell: dict[str, list[ContrastResult]],
    expected_cells: tuple[str, ...] | None = EXPECTED_FAIR_CELLS,
) -> dict:
    """Intersection-Union Test for global H5 across all cells.

    Global non-inferiority is confirmed iff:
      (a) EVERY cell in `expected_cells` (all 10 FAIR production cells) is present AND
      (b) each present cell\'s Δ_5 upper CI < margin (per-cell non_inferior verdict).

    If any expected cell is missing (e.g. smoke run, partial grid), IUT returns
    global_verdict="not_evaluable_incomplete_grid" (NEVER "non_inferior_globally").
    Only the full 10-cell production grid can produce a production global verdict.

    IUT preserves α by construction (no α-adjustment needed).

    Pass expected_cells=None to allow the loose semantics (used only in unit tests);
    production code always keeps expected_cells at its default.
    """
    cell_verdicts: dict[str, dict] = {}
    for cell_key, contrasts in contrasts_by_cell.items():
        d5 = [c for c in contrasts if c.name == "Delta_5"]
        if not d5:
            cell_verdicts[cell_key] = {"present": False}
            continue
        c = d5[0]
        this_ni = (c.verdict == "non_inferior")
        cell_verdicts[cell_key] = {
            "present": True,
            "delta_obs": c.delta_obs,
            "upper_95pct": c.one_sided_upper,
            "margin": c.margin,
            "verdict": c.verdict,
            "ni_confirmed": this_ni,
        }

    if expected_cells is not None:
        missing_expected = [k for k in expected_cells if k not in cell_verdicts
                            or not cell_verdicts[k].get("present", False)]
        if missing_expected:
            return {
                "procedure": "Intersection-Union Test (IUT)",
                "margin": 0.003,
                "global_verdict": "not_evaluable_incomplete_grid",
                "missing_cells": missing_expected,
                "per_cell": cell_verdicts,
            }
        # All expected present — test NI across the expected 10
        all_ni = all(cell_verdicts[k]["ni_confirmed"] for k in expected_cells)
        return {
            "procedure": "Intersection-Union Test (IUT)",
            "margin": 0.003,
            "global_verdict": "non_inferior_globally" if all_ni else "not_confirmed_globally",
            "per_cell": cell_verdicts,
        }

    # Loose semantics (expected_cells=None): test on whatever cells are present
    all_present_ni = all(v.get("ni_confirmed", False) for v in cell_verdicts.values())
    any_cells = len(cell_verdicts) > 0 and all(v["present"] for v in cell_verdicts.values())
    return {
        "procedure": "Intersection-Union Test (IUT)",
        "margin": 0.003,
        "global_verdict": "non_inferior_globally" if (any_cells and all_present_ni) else "not_confirmed_globally",
        "per_cell": cell_verdicts,
    }


# ------------------------------- Driver ------------------------------- #

def run_full_analysis(
    raw_path: Path | str = RAW_PATH,
    output_dir: Path | str = AGG_DIR,
    B: int = BOOTSTRAP_B,
    alpha: float = ALPHA_CVAR,
    alpha_family: float = ALPHA_FAMILY,
) -> dict:
    """Головний driver: читає raw, рахує всі контрасти + Holm + IUT, зберігає CSV."""
    raw_path = Path(raw_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(raw_path)

    contrasts_by_cell: dict[str, list[ContrastResult]] = {}
    all_rows: list[dict] = []
    for (topology, N), cell_df in df.groupby(["topology", "N"]):
        cell_contrasts = compute_cell_contrasts(cell_df, topology, int(N), B=B, alpha=alpha)
        cell_key = f"{topology}_N{int(N)}"
        contrasts_by_cell[cell_key] = cell_contrasts
        # Holm within cell on 7 members
        p_vals = {c.name: c.p_proxy for c in cell_contrasts if not np.isnan(c.p_proxy)}
        holm = holm_correction(p_vals, alpha_family=alpha_family)
        for c in cell_contrasts:
            row = c.to_row()
            h = holm.get(c.name, {})
            row["holm_p_adj"] = h.get("p_adj", float("nan"))
            row["holm_rejected"] = bool(h.get("rejected", False))
            row["holm_rank"] = h.get("rank", -1)
            # Split unadjusted vs Holm-adjusted decisions for transparency
            row["decision_unadjusted"] = row["decision"]
            row["verdict_unadjusted"] = row["verdict"]
            row["decision_holm_adjusted"] = (
                "reject_H0" if row["holm_rejected"] else "fail_to_reject"
            )
            all_rows.append(row)
    contrasts_df = pd.DataFrame(all_rows)
    contrasts_df.to_csv(output_dir / "FAIR_contrasts.csv", index=False)

    # Global H5 IUT
    iut = iut_global_h5(contrasts_by_cell)
    with open(output_dir / "FAIR_global_H5_IUT.json", "w", encoding="utf-8") as f:
        json.dump(iut, f, indent=2, ensure_ascii=False, default=float)

    # Early resilience summary per cell × config
    early_rows: list[dict] = []
    for (topology, N, config), g in df[df["valid"]].groupby(["topology", "N", "config"]):
        early_rows.append({
            "topology": topology,
            "N": int(N),
            "config": config,
            "n_valid": int(len(g)),
            "rho_T5_med": float(g["rho_T5"].median()),
            "rho_T10_med": float(g["rho_T10"].median()),
            "rho_T20_med": float(g["rho_T20"].median()),
            "rho_T5_cvar010": _cvar_variant_A(g["rho_T5"].to_numpy(), alpha),
            "rho_T10_cvar010": _cvar_variant_A(g["rho_T10"].to_numpy(), alpha),
            "rho_T20_cvar010": _cvar_variant_A(g["rho_T20"].to_numpy(), alpha),
            "tau_95_med": float(g["tau_95"].median()),
            "non_recovered_95_frac": float(g["non_recovered_95"].mean()),
        })
    pd.DataFrame(early_rows).to_csv(output_dir / "FAIR_early_resilience.csv", index=False)

    print(f"[FAIR] analysis complete: {len(contrasts_df)} contrasts × cells,"
          f" IUT global_verdict={iut['global_verdict']}")
    return {
        "contrasts": contrasts_df,
        "iut_global_h5": iut,
    }


__all__ = [
    "paired_bootstrap_delta",
    "apply_decision_rule",
    "holm_correction",
    "wilcoxon_and_rbc",
    "compute_cell_contrasts",
    "iut_global_h5",
    "run_full_analysis",
    "ContrastResult",
    "CONTRASTS",
]


if __name__ == "__main__":  # pragma: no cover
    run_full_analysis()
