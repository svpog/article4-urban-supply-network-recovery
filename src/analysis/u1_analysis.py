"""U1 analysis — Γ_4, Γ_5 with stratified paired bootstrap.

Реалізує: U1 Protocol v1.1 §4.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ALPHA_CVAR = 0.10
BOOTSTRAP_B = 2000


def cell_seed(cell_key: str, name: str, suffix: str = "bootstrap_v1_1") -> int:
    h = hashlib.sha256(f"{cell_key}|{name}|{suffix}".encode()).digest()
    return int.from_bytes(h[:4], "big")


def cvar_conditional(x: np.ndarray, alpha: float = ALPHA_CVAR, floor: float = 0.0) -> float:
    if len(x) == 0:
        return float("nan")
    y = np.maximum(np.asarray(x, dtype=float), floor)
    k = max(1, int(np.floor(alpha * len(y))))
    return float(np.mean(np.sort(y)[:k]))


def es_variant_b(x: np.ndarray, alpha: float = ALPHA_CVAR) -> float:
    if len(x) == 0:
        return float("nan")
    y = np.sort(np.asarray(x, dtype=float))
    n = len(y)
    pos = alpha * n
    k_full = int(np.floor(pos))
    frac = pos - k_full
    if k_full == 0:
        return y[0]
    return float((y[:k_full].sum() + frac * y[k_full]) / pos)


def _get_arm(
    df: pd.DataFrame, N: int, config: str, regime: str, horizon_col: str,
) -> pd.DataFrame:
    """Return sorted (by pair_id) arm dataframe with columns [pair_id, spatial_subtype, rho]."""
    m = df[(df["N"] == N) & (df["config"] == config) & (df["disruption_regime"] == regime)]
    m = m[m["valid"] == True].sort_values("pair_id").reset_index(drop=True)
    return m[["pair_id", "spatial_subtype", horizon_col]].rename(columns={horizon_col: "rho_T"})


def compute_delta_per_regime(
    df: pd.DataFrame, N: int, horizon: int, cfg_a: str, cfg_b: str, regime: str,
    agg_fn=cvar_conditional,
) -> dict:
    """Δ(D, T) = CVaR(A, D, T) − CVaR(B, D, T) — point only, no CI here."""
    hcol = "rho" if horizon == 100 else f"rho_T{horizon}"
    a = _get_arm(df, N, cfg_a, regime, hcol)
    b = _get_arm(df, N, cfg_b, regime, hcol)
    common = np.intersect1d(a["pair_id"], b["pair_id"])
    a = a[a["pair_id"].isin(common)].sort_values("pair_id").reset_index(drop=True)
    b = b[b["pair_id"].isin(common)].sort_values("pair_id").reset_index(drop=True)
    return {
        "N": N, "horizon_T": horizon, "cfg_a": cfg_a, "cfg_b": cfg_b, "regime": regime,
        "n_pairs": len(common),
        "cvar_a": agg_fn(a["rho_T"].to_numpy()),
        "cvar_b": agg_fn(b["rho_T"].to_numpy()),
        "delta_obs": agg_fn(a["rho_T"].to_numpy()) - agg_fn(b["rho_T"].to_numpy()),
    }


def _stratified_resample_indices(
    subtypes: np.ndarray, rng: np.random.Generator,
) -> np.ndarray:
    """Return a resampled index array of same length, drawn stratified by subtype."""
    n = len(subtypes)
    idx_out = np.empty(n, dtype=int)
    for st in np.unique(subtypes):
        mask = np.where(subtypes == st)[0]
        picks = rng.choice(mask, size=len(mask), replace=True)
        idx_out[mask] = picks
    return idx_out


def compute_gamma(
    df: pd.DataFrame, N: int, horizon: int, cfg_a: str, cfg_b: str,
    B: int = BOOTSTRAP_B, agg_fn=cvar_conditional,
    contrast_name: str = "Gamma",
) -> dict:
    """Γ(T) = Δ(D-spatial, T) − Δ(D-random, T) with stratified paired bootstrap."""
    hcol = "rho" if horizon == 100 else f"rho_T{horizon}"

    # Build aligned arm arrays over common pair_ids present in BOTH regimes
    def get_valid(cfg, regime):
        m = df[(df["N"] == N) & (df["config"] == cfg) & (df["disruption_regime"] == regime)
               & (df["valid"] == True)].sort_values("pair_id").reset_index(drop=True)
        return m

    arms = {}
    for cfg in (cfg_a, cfg_b):
        for regime in ("D_random", "D_spatial"):
            arms[(cfg, regime)] = get_valid(cfg, regime)

    # Common pair_ids present across all 4 arms
    common_ids = set(arms[(cfg_a, "D_random")]["pair_id"])
    for key, arm in arms.items():
        common_ids &= set(arm["pair_id"])
    common_ids = np.array(sorted(common_ids))
    n_common = len(common_ids)
    if n_common == 0:
        return {
            "contrast": contrast_name, "N": N, "horizon_T": horizon,
            "cfg_a": cfg_a, "cfg_b": cfg_b,
            "n_pairs": 0, "gamma_obs": float("nan"),
            "ci_lower_95": float("nan"), "ci_upper_95": float("nan"),
            "one_sided_upper_95pct": float("nan"), "one_sided_lower_5pct": float("nan"),
        }

    # Align rows by common_ids in deterministic order
    def align(arm):
        arm_sorted = arm[arm["pair_id"].isin(common_ids)].sort_values("pair_id").reset_index(drop=True)
        return arm_sorted[hcol].to_numpy()

    rho_a_random = align(arms[(cfg_a, "D_random")])
    rho_a_spatial = align(arms[(cfg_a, "D_spatial")])
    rho_b_random = align(arms[(cfg_b, "D_random")])
    rho_b_spatial = align(arms[(cfg_b, "D_spatial")])

    # Subtypes for D-spatial arm (identifies stratum per pair_id)
    subtypes_df = arms[(cfg_a, "D_spatial")][arms[(cfg_a, "D_spatial")]["pair_id"].isin(common_ids)].sort_values("pair_id").reset_index(drop=True)
    subtypes = subtypes_df["spatial_subtype"].to_numpy()

    def gamma_from_arrays(ra_r, ra_s, rb_r, rb_s):
        d_random = agg_fn(ra_r) - agg_fn(rb_r)
        d_spatial = agg_fn(ra_s) - agg_fn(rb_s)
        return d_spatial - d_random, d_spatial, d_random

    gamma_obs, d_spatial_obs, d_random_obs = gamma_from_arrays(
        rho_a_random, rho_a_spatial, rho_b_random, rho_b_spatial)

    rng = np.random.default_rng(cell_seed(f"urban_N{N}", f"{contrast_name}_T{horizon}"))
    gammas = np.empty(B)
    d_spatials = np.empty(B)
    d_randoms = np.empty(B)
    for i in range(B):
        idx = _stratified_resample_indices(subtypes, rng)
        g, ds, dr = gamma_from_arrays(
            rho_a_random[idx], rho_a_spatial[idx], rho_b_random[idx], rho_b_spatial[idx])
        gammas[i] = g
        d_spatials[i] = ds
        d_randoms[i] = dr

    ci_lo, ci_hi = np.quantile(gammas, [0.025, 0.975])
    os_lo, os_hi = np.quantile(gammas, [0.05, 0.95])
    return {
        "contrast": contrast_name, "N": N, "horizon_T": horizon,
        "cfg_a": cfg_a, "cfg_b": cfg_b,
        "n_pairs": n_common,
        "gamma_obs": float(gamma_obs),
        "delta_spatial_obs": float(d_spatial_obs),
        "delta_random_obs": float(d_random_obs),
        "ci_lower_95": float(ci_lo), "ci_upper_95": float(ci_hi),
        "one_sided_lower_5pct": float(os_lo),
        "one_sided_upper_95pct": float(os_hi),
    }


def run_full_analysis(
    raw_path: str | Path = "results/raw/article4/U1/raw_results.csv",
    output_dir: str | Path = "results/aggregated/article4",
    B: int = BOOTSTRAP_B,
) -> None:
    raw = pd.read_csv(raw_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # ------- Descriptive statistics per (N, config, regime) -------
    desc_rows = []
    for N in sorted(raw["N"].unique()):
        for cfg in ("C1", "C3-greedy", "G3", "L3"):
            for regime in ("D_random", "D_spatial"):
                m = raw[(raw["N"] == N) & (raw["config"] == cfg) & (raw["disruption_regime"] == regime)]
                m_v = m[m["valid"] == True]
                desc_rows.append({
                    "N": N, "config": cfg, "regime": regime,
                    "n_total": len(m), "n_valid": len(m_v),
                    "exclusion_fraction": 1 - len(m_v) / len(m) if len(m) else 0,
                    "rho_mean": float(m_v["rho"].mean()) if len(m_v) else float("nan"),
                    "rho_med": float(m_v["rho"].median()) if len(m_v) else float("nan"),
                    "rho_CVaR_conditional": cvar_conditional(m_v["rho"].to_numpy()) if len(m_v) else float("nan"),
                    "rho_CVaR_ES_B": es_variant_b(m_v["rho"].to_numpy()) if len(m_v) else float("nan"),
                    "rho_T5_cvar010": cvar_conditional(m_v["rho_T5"].to_numpy()) if len(m_v) else float("nan"),
                    "rho_T10_cvar010": cvar_conditional(m_v["rho_T10"].to_numpy()) if len(m_v) else float("nan"),
                    "rho_T20_cvar010": cvar_conditional(m_v["rho_T20"].to_numpy()) if len(m_v) else float("nan"),
                    "Q1_mean": float(m_v["Q1"].mean()) if len(m_v) else float("nan"),
                    "tau_95_med": float(m_v["tau_95"].median()) if len(m_v) else float("nan"),
                    "non_recovered_95_frac": float(m_v["non_recovered_95"].mean()) if len(m_v) else float("nan"),
                    "L_T_med": float(m_v["L_T_cumulative_loss"].median()) if len(m_v) else float("nan"),
                    "fair_conditional_valid_frac": float(m["fair_conditional_valid"].mean()) if len(m) else float("nan"),
                    "mean_pairwise_distance_failed_mean": float(m_v["mean_pairwise_distance_failed"].mean()) if len(m_v) else float("nan"),
                    "distance_to_nearest_arterial_mean": float(m_v["distance_to_nearest_arterial_mean"].mean()) if len(m_v) else float("nan"),
                })
    pd.DataFrame(desc_rows).to_csv(out / "U1_descriptive_statistics.csv", index=False)

    # ------- Δ_4, Δ_5, Δ_overall per regime per cell per horizon -------
    delta_rows = []
    for N in sorted(raw["N"].unique()):
        for horizon in (5, 10, 20, 100):
            for name, cfg_a, cfg_b in [
                ("Delta_4", "G3", "L3"),
                ("Delta_5", "C3-greedy", "L3"),
                ("Delta_overall", "L3", "C1"),
            ]:
                for regime in ("D_random", "D_spatial"):
                    d = compute_delta_per_regime(raw, N, horizon, cfg_a, cfg_b, regime)
                    d["contrast"] = name
                    delta_rows.append(d)
    pd.DataFrame(delta_rows).to_csv(out / "U1_Delta_per_regime.csv", index=False)

    # ------- Γ_4, Γ_5 with stratified paired bootstrap -------
    gamma_rows = []
    for N in sorted(raw["N"].unique()):
        for horizon in (5, 10, 20, 100):
            g4 = compute_gamma(raw, N, horizon, "G3", "L3", B=B, contrast_name="Gamma_4")
            gamma_rows.append(g4)
            g5 = compute_gamma(raw, N, horizon, "C3-greedy", "L3", B=B, contrast_name="Gamma_5")
            gamma_rows.append(g5)
    pd.DataFrame(gamma_rows).to_csv(out / "U1_Gamma_contrasts.csv", index=False)

    # ------- ES variant B Γ sensitivity -------
    gamma_es_rows = []
    for N in sorted(raw["N"].unique()):
        for horizon in (5, 10, 20, 100):
            g4 = compute_gamma(raw, N, horizon, "G3", "L3", B=B, agg_fn=es_variant_b, contrast_name="Gamma_4_ES_B")
            gamma_es_rows.append(g4)
            g5 = compute_gamma(raw, N, horizon, "C3-greedy", "L3", B=B, agg_fn=es_variant_b, contrast_name="Gamma_5_ES_B")
            gamma_es_rows.append(g5)
    pd.DataFrame(gamma_es_rows).to_csv(out / "U1_Gamma_ES_sensitivity.csv", index=False)

    # ------- FAIR-style conditional sensitivity (restrict to fair_conditional_valid) -------
    cond_mask = raw["fair_conditional_valid"] == True
    raw_cond = raw[cond_mask].copy()
    cond_delta = []
    for N in sorted(raw["N"].unique()):
        for horizon in (5, 10, 20, 100):
            for name, cfg_a, cfg_b in [
                ("Delta_4", "G3", "L3"),
                ("Delta_5", "C3-greedy", "L3"),
            ]:
                for regime in ("D_random", "D_spatial"):
                    d = compute_delta_per_regime(raw_cond, N, horizon, cfg_a, cfg_b, regime)
                    d["contrast"] = name
                    d["sensitivity"] = "fair_conditional"
                    cond_delta.append(d)
    pd.DataFrame(cond_delta).to_csv(out / "U1_FAIR_conditional_delta.csv", index=False)

    # ------- Heavy-scenario analysis -------
    heavy_rows = []
    for N in sorted(raw["N"].unique()):
        for regime in ("D_random", "D_spatial"):
            m = raw[(raw["N"] == N) & (raw["disruption_regime"] == regime)]
            heavy = m[m["Q1"] < 1e-9]  # Q1 == 0 heavy scenarios
            severe = m[m["Q1"] < 0.5]
            if len(heavy):
                for cfg in ("C1", "C3-greedy", "G3", "L3"):
                    sub = heavy[heavy["config"] == cfg]
                    heavy_rows.append({
                        "N": N, "regime": regime, "config": cfg,
                        "severity": "Q1_zero",
                        "n": len(sub),
                        "rho_mean": float(sub["rho"].mean()) if len(sub) else float("nan"),
                        "frac_recovered_095": float((sub["rho"] >= 0.95).mean()) if len(sub) else float("nan"),
                    })
            for cfg in ("C1", "C3-greedy", "G3", "L3"):
                sub = severe[severe["config"] == cfg]
                heavy_rows.append({
                    "N": N, "regime": regime, "config": cfg,
                    "severity": "Q1_below_0.5",
                    "n": len(sub),
                    "rho_mean": float(sub["rho"].mean()) if len(sub) else float("nan"),
                    "frac_recovered_095": float((sub["rho"] >= 0.95).mean()) if len(sub) else float("nan"),
                })
    pd.DataFrame(heavy_rows).to_csv(out / "U1_heavy_scenarios.csv", index=False)

    # ------- Spatial diagnostics per regime per N -------
    diag_rows = []
    for N in sorted(raw["N"].unique()):
        for regime in ("D_random", "D_spatial"):
            m = raw[(raw["N"] == N) & (raw["disruption_regime"] == regime)]
            diag_rows.append({
                "N": N, "regime": regime,
                "mean_pairwise_distance_failed_med": float(m["mean_pairwise_distance_failed"].median()),
                "distance_to_nearest_arterial_mean_med": float(m["distance_to_nearest_arterial_mean"].median()),
                "Q1_mean": float(m["Q1"].mean()),
                "Q1_med": float(m["Q1"].median()),
                "Q1_cvar010": cvar_conditional(m["Q1"].to_numpy()),
                "n": len(m),
            })
    pd.DataFrame(diag_rows).to_csv(out / "U1_spatial_diagnostics.csv", index=False)

    print(f"[U1 analysis] written to {out}")


if __name__ == "__main__":
    run_full_analysis()



# ---------------------------------------------------------------------------
# Public wrapper added by RC3 packaging (A4-05 §5).
# Computes the canonical U1 descriptive statistics table from per-run metrics.
# ---------------------------------------------------------------------------
def compute_descriptive_table(raw_path, out_path, alpha=0.10):
    """Re-derive the canonical U1 descriptive statistics table from raw data."""
    import numpy as _np
    import pandas as _pd
    df = _pd.read_csv(raw_path)
    df = df[df["valid"] == True].copy()
    def _cvarA(x):
        x = _np.asarray(x, float)
        if len(x) == 0: return float("nan")
        k = max(1, int(_np.floor(alpha * len(x))))
        return float(_np.mean(_np.sort(x)[:k]))
    def _es_B(x):
        x = _np.asarray(x, float)
        n = len(x)
        if n == 0: return float("nan")
        a = alpha * n; h = int(_np.floor(a)); b = a - h
        sx = _np.sort(x)
        if h == 0: return float(sx[0])
        if b == 0: return float(_np.mean(sx[:h]))
        return float((sx[:h].sum() + b * sx[h]) / a)
    rows = []
    for (N, config, regime), grp in df.groupby(["N", "config", "disruption_regime"], sort=False):
        n_total = len(grp)
        n_valid = int(grp["valid"].sum())
        rho = grp["rho"].to_numpy()
        tau = grp["tau_95"].to_numpy(dtype=float)
        tau_notnan = tau[~_np.isnan(tau)]
        non_rec = grp["non_recovered_95"].to_numpy(dtype=bool) if "non_recovered_95" in grp else _np.zeros(n_total, dtype=bool)
        L_T = grp["L_T_cumulative_loss"].to_numpy() if "L_T_cumulative_loss" in grp else (101.0 * (1.0 - rho))
        fair_cond = grp["fair_conditional_valid"].to_numpy(dtype=bool) if "fair_conditional_valid" in grp else _np.ones(n_total, dtype=bool)
        Q1 = grp["Q1"].to_numpy() if "Q1" in grp else _np.full(n_total, _np.nan)
        row = {"N": int(N), "config": config, "regime": regime,
               "n_total": n_total, "n_valid": n_valid,
               "rho_mean": float(rho.mean()), "rho_med": float(_np.median(rho)),
               "rho_CVaR_conditional": _cvarA(rho), "rho_CVaR_ES_B": _es_B(rho)}
        for T_e in (5, 10, 20):
            col = f"rho_T{T_e}"
            row[f"rho_T{T_e}_cvar010"] = _cvarA(grp[col].to_numpy()) if col in grp.columns else float("nan")
        row.update({
            "Q1_mean": float(_np.nanmean(Q1)) if len(Q1) else float("nan"),
            "Q1_min":  float(_np.nanmin(Q1))  if len(Q1) else float("nan"),
            "tau_95_med": float(_np.median(tau_notnan)) if len(tau_notnan) else float("nan"),
            "tau_95_max": float(_np.nanmax(tau_notnan))  if len(tau_notnan) else float("nan"),
            "tau_95_nan_count": int(_np.isnan(tau).sum()),
            "non_recovered_95_frac": float(non_rec.mean()) if len(non_rec) else 0.0,
            "L_T_med": float(_np.median(L_T)), "L_T_mean": float(_np.mean(L_T)),
            "fair_conditional_valid_frac": float(fair_cond.mean()) if len(fair_cond) else 1.0,
        })
        rows.append(row)
    out = _pd.DataFrame(rows)
    out.to_csv(out_path, index=False)
    return out

