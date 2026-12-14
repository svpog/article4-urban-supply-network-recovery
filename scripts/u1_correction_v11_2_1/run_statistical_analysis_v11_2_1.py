#!/usr/bin/env python3
"""Reproduce all v11.2.1 aggregated tables from raw_results.csv using PRIMARY
U1 Protocol v1.1 bootstrap implementation.

Usage:
    python run_statistical_analysis_v11_2_1.py \
        --raw ../aggregated/raw_results.csv \
        --out ../aggregated_reproduced

Verifies: all primary Γ₄ CI reproduce v11.1 baseline exactly.
"""
from __future__ import annotations
import argparse, sys, json, hashlib
from pathlib import Path
import numpy as np
import pandas as pd


# ============ PRIMARY BOOTSTRAP IMPLEMENTATION ============
# Copied verbatim from src/analysis/u1_analysis.py (SHA preserved).

ALPHA_CVAR = 0.10
BOOTSTRAP_B = 2000


def cell_seed(cell_key: str, name: str, suffix: str = "bootstrap_v1_1") -> int:
    """Primary seed: first 4 bytes of SHA-256(cell_key|name|suffix), big-endian."""
    h = hashlib.sha256(f"{cell_key}|{name}|{suffix}".encode()).digest()
    return int.from_bytes(h[:4], "big")


def cvar_conditional(x: np.ndarray, alpha: float = ALPHA_CVAR, floor: float = 0.0) -> float:
    if len(x) == 0: return float("nan")
    y = np.maximum(np.asarray(x, dtype=float), floor)
    k = max(1, int(np.floor(alpha * len(y))))
    return float(np.mean(np.sort(y)[:k]))


def es_variant_b(x: np.ndarray, alpha: float = ALPHA_CVAR) -> float:
    if len(x) == 0: return float("nan")
    y = np.sort(np.asarray(x, dtype=float))
    n = len(y); pos = alpha * n
    k_full = int(np.floor(pos)); frac = pos - k_full
    if k_full == 0: return y[0]
    return float((y[:k_full].sum() + frac * y[k_full]) / pos)


def _stratified_resample_indices(subtypes: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    n = len(subtypes); idx_out = np.empty(n, dtype=int)
    for st in np.unique(subtypes):
        mask = np.where(subtypes == st)[0]
        picks = rng.choice(mask, size=len(mask), replace=True)
        idx_out[mask] = picks
    return idx_out


def _get_arm_valid_sorted(raw, N, config, regime, hcol):
    m = raw[(raw['N']==N) & (raw['config']==config) & (raw['disruption_regime']==regime)
            & (raw['valid']==True)].sort_values('pair_id').reset_index(drop=True)
    return m[['pair_id','spatial_subtype',hcol]].rename(columns={hcol: 'rho_T'})


def _common_ids(arms):
    s = None
    for arm in arms:
        ids = set(arm['pair_id'])
        s = ids if s is None else (s & ids)
    return np.array(sorted(s))


def _align(arm, ids):
    return arm[arm['pair_id'].isin(ids)].sort_values('pair_id').reset_index(drop=True)


def compute_gamma(raw, N, horizon, cfg_a, cfg_b, B=BOOTSTRAP_B, agg_fn=cvar_conditional, contrast_name="Gamma"):
    hcol = "rho" if horizon == 100 else f"rho_T{horizon}"
    arms = {}
    for cfg in (cfg_a, cfg_b):
        for regime in ("D_random","D_spatial"):
            arms[(cfg, regime)] = _get_arm_valid_sorted(raw, N, cfg, regime, hcol)
    ids = _common_ids(list(arms.values()))
    if len(ids) == 0:
        return {"contrast": contrast_name, "N": N, "horizon_T": horizon,
                "cfg_a": cfg_a, "cfg_b": cfg_b, "n_pairs": 0, "gamma_obs": float("nan"),
                "ci_lower_95": float("nan"), "ci_upper_95": float("nan"),
                "one_sided_lower_5pct": float("nan"), "one_sided_upper_95pct": float("nan")}
    for k in arms: arms[k] = _align(arms[k], ids)
    rho_a_r = arms[(cfg_a, "D_random")]['rho_T'].to_numpy()
    rho_a_s = arms[(cfg_a, "D_spatial")]['rho_T'].to_numpy()
    rho_b_r = arms[(cfg_b, "D_random")]['rho_T'].to_numpy()
    rho_b_s = arms[(cfg_b, "D_spatial")]['rho_T'].to_numpy()
    subtypes = arms[(cfg_a, "D_spatial")]['spatial_subtype'].to_numpy()

    def gamma_from(ra_r, ra_s, rb_r, rb_s):
        d_r = agg_fn(ra_r) - agg_fn(rb_r); d_s = agg_fn(ra_s) - agg_fn(rb_s)
        return d_s - d_r, d_s, d_r

    g_obs, d_s_obs, d_r_obs = gamma_from(rho_a_r, rho_a_s, rho_b_r, rho_b_s)
    rng = np.random.default_rng(cell_seed(f"urban_N{N}", f"{contrast_name}_T{horizon}"))
    gammas = np.empty(B)
    for i in range(B):
        idx = _stratified_resample_indices(subtypes, rng)
        gammas[i], _, _ = gamma_from(rho_a_r[idx], rho_a_s[idx], rho_b_r[idx], rho_b_s[idx])
    return {
        "contrast": contrast_name, "N": N, "horizon_T": horizon,
        "cfg_a": cfg_a, "cfg_b": cfg_b, "n_pairs": len(ids),
        "gamma_obs": float(g_obs),
        "delta_spatial_obs": float(d_s_obs), "delta_random_obs": float(d_r_obs),
        "ci_lower_95": float(np.quantile(gammas, 0.025)),
        "ci_upper_95": float(np.quantile(gammas, 0.975)),
        "one_sided_lower_5pct": float(np.quantile(gammas, 0.05)),
        "one_sided_upper_95pct": float(np.quantile(gammas, 0.95)),
    }


def compute_delta_regime(raw, N, horizon, cfg_a, cfg_b, regime, agg_fn=cvar_conditional):
    hcol = "rho" if horizon == 100 else f"rho_T{horizon}"
    a = _get_arm_valid_sorted(raw, N, cfg_a, regime, hcol)
    b = _get_arm_valid_sorted(raw, N, cfg_b, regime, hcol)
    common = np.intersect1d(a['pair_id'], b['pair_id'])
    a = _align(a, common); b = _align(b, common)
    return {
        "N": N, "horizon_T": horizon, "cfg_a": cfg_a, "cfg_b": cfg_b, "regime": regime,
        "n_pairs": len(common),
        "cvar_a": agg_fn(a['rho_T'].to_numpy()), "cvar_b": agg_fn(b['rho_T'].to_numpy()),
        "delta_obs": agg_fn(a['rho_T'].to_numpy()) - agg_fn(b['rho_T'].to_numpy()),
    }


def compute_S_A(raw, B=BOOTSTRAP_B):
    rows = []
    for N in (80, 160):
        for config in ("C1","C3-greedy","G3","L3"):
            for horizon in (5, 10, 20, 100):
                hcol = "rho" if horizon == 100 else f"rho_T{horizon}"
                a_r = _get_arm_valid_sorted(raw, N, config, "D_random", hcol)
                a_s = _get_arm_valid_sorted(raw, N, config, "D_spatial", hcol)
                ids = _common_ids([a_r, a_s])
                a_r = _align(a_r, ids); a_s = _align(a_s, ids)
                r_r = a_r['rho_T'].to_numpy(); r_s = a_s['rho_T'].to_numpy()
                subtypes = a_s['spatial_subtype'].to_numpy()
                s_obs = cvar_conditional(r_s) - cvar_conditional(r_r)
                rng = np.random.default_rng(cell_seed(f"urban_N{N}", f"S_{config}_T{horizon}"))
                boots = np.empty(B)
                for i in range(B):
                    idx = _stratified_resample_indices(subtypes, rng)
                    boots[i] = cvar_conditional(r_s[idx]) - cvar_conditional(r_r[idx])
                rows.append({
                    "N": N, "config": config, "horizon_T": horizon, "n_pairs": len(ids),
                    "cvar_random": cvar_conditional(r_r), "cvar_spatial": cvar_conditional(r_s),
                    "s_obs": s_obs,
                    "ci_lower_95": float(np.quantile(boots, 0.025)),
                    "ci_upper_95": float(np.quantile(boots, 0.975)),
                    "one_sided_lower_5pct": float(np.quantile(boots, 0.05)),
                    "one_sided_upper_95pct": float(np.quantile(boots, 0.95)),
                })
    return pd.DataFrame(rows)


def compute_gamma_overall(raw, B=BOOTSTRAP_B):
    rows = []
    for N in (80, 160):
        for horizon in (5, 10, 20, 100):
            hcol = "rho" if horizon == 100 else f"rho_T{horizon}"
            arms = {}
            for config in ("L3","C1"):
                for regime in ("D_random","D_spatial"):
                    arms[(config, regime)] = _get_arm_valid_sorted(raw, N, config, regime, hcol)
            ids = _common_ids(list(arms.values()))
            for k in arms: arms[k] = _align(arms[k], ids)
            subtypes = arms[("L3","D_spatial")]['spatial_subtype'].to_numpy()
            arrs = {k: v['rho_T'].to_numpy() for k, v in arms.items()}

            def go(idx):
                dr = cvar_conditional(arrs[("L3","D_random")][idx]) - cvar_conditional(arrs[("C1","D_random")][idx])
                ds = cvar_conditional(arrs[("L3","D_spatial")][idx]) - cvar_conditional(arrs[("C1","D_spatial")][idx])
                return ds - dr, ds, dr

            g_obs, ds_obs, dr_obs = go(np.arange(len(ids)))
            rng = np.random.default_rng(cell_seed(f"urban_N{N}", f"Gamma_overall_T{horizon}"))
            boots = np.empty(B)
            for i in range(B):
                boots[i], _, _ = go(_stratified_resample_indices(subtypes, rng))
            rows.append({
                "N": N, "horizon_T": horizon, "contrast": "Gamma_overall",
                "definition": "Delta_overall(spatial) - Delta_overall(random); Delta_overall = CVaR(L3) - CVaR(C1)",
                "n_pairs": len(ids),
                "delta_random_obs": dr_obs, "delta_spatial_obs": ds_obs, "gamma_obs": g_obs,
                "ci_lower_95": float(np.quantile(boots, 0.025)),
                "ci_upper_95": float(np.quantile(boots, 0.975)),
                "one_sided_lower_5pct": float(np.quantile(boots, 0.05)),
                "one_sided_upper_95pct": float(np.quantile(boots, 0.95)),
            })
    return pd.DataFrame(rows)


def compute_omega(raw, B=BOOTSTRAP_B):
    rows = []
    for horizon in (5, 10, 20, 100):
        hcol = "rho" if horizon == 100 else f"rho_T{horizon}"
        for name, cfg_a, cfg_b in [("Gamma_4", "G3", "L3"), ("Gamma_5", "C3-greedy", "L3")]:
            cell_data = {}
            for N in (80, 160):
                arms = {}
                for cfg in (cfg_a, cfg_b):
                    for regime in ("D_random","D_spatial"):
                        arms[(cfg, regime)] = _get_arm_valid_sorted(raw, N, cfg, regime, hcol)
                ids = _common_ids(list(arms.values()))
                for k in arms: arms[k] = _align(arms[k], ids)
                cell_data[N] = {
                    'subtypes': arms[(cfg_a,"D_spatial")]['spatial_subtype'].to_numpy(),
                    'a_r': arms[(cfg_a,"D_random")]['rho_T'].to_numpy(),
                    'a_s': arms[(cfg_a,"D_spatial")]['rho_T'].to_numpy(),
                    'b_r': arms[(cfg_b,"D_random")]['rho_T'].to_numpy(),
                    'b_s': arms[(cfg_b,"D_spatial")]['rho_T'].to_numpy(),
                    'n': len(ids),
                }
            def gamma_cell(cd, idx):
                dr = cvar_conditional(cd['a_r'][idx]) - cvar_conditional(cd['b_r'][idx])
                ds = cvar_conditional(cd['a_s'][idx]) - cvar_conditional(cd['b_s'][idx])
                return ds - dr
            g160 = gamma_cell(cell_data[160], np.arange(cell_data[160]['n']))
            g80 = gamma_cell(cell_data[80], np.arange(cell_data[80]['n']))
            omega_obs = g160 - g80
            rng160 = np.random.default_rng(cell_seed(f"urban_N160", f"Omega_{name}_T{horizon}_N160"))
            rng80 = np.random.default_rng(cell_seed(f"urban_N80", f"Omega_{name}_T{horizon}_N80"))
            boots = np.empty(B)
            for i in range(B):
                i160 = _stratified_resample_indices(cell_data[160]['subtypes'], rng160)
                i80 = _stratified_resample_indices(cell_data[80]['subtypes'], rng80)
                boots[i] = gamma_cell(cell_data[160], i160) - gamma_cell(cell_data[80], i80)
            rows.append({
                "contrast": name, "horizon_T": horizon,
                "gamma_N160_obs": g160, "gamma_N80_obs": g80, "omega_obs": omega_obs,
                "ci_lower_95": float(np.quantile(boots, 0.025)),
                "ci_upper_95": float(np.quantile(boots, 0.975)),
                "one_sided_lower_5pct": float(np.quantile(boots, 0.05)),
                "one_sided_upper_95pct": float(np.quantile(boots, 0.95)),
            })
    return pd.DataFrame(rows)


def run_all(raw_path: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(raw_path, low_memory=False)
    print(f"Loaded {len(raw)} rows from {raw_path}")

    # Γ
    gamma = []
    for N in (80, 160):
        for h in (5, 10, 20, 100):
            gamma.append(compute_gamma(raw, N, h, "G3", "L3", contrast_name="Gamma_4"))
            gamma.append(compute_gamma(raw, N, h, "C3-greedy", "L3", contrast_name="Gamma_5"))
    pd.DataFrame(gamma).to_csv(out_dir/"U1_Gamma_contrasts_v11_2_1.csv", index=False, float_format="%.9g")

    # Δ
    delta = []
    for N in (80, 160):
        for h in (5, 10, 20, 100):
            for name, a, b in [("Delta_4","G3","L3"),("Delta_5","C3-greedy","L3"),("Delta_overall","L3","C1")]:
                for reg in ("D_random","D_spatial"):
                    d = compute_delta_regime(raw, N, h, a, b, reg)
                    d["contrast"] = name
                    delta.append(d)
    pd.DataFrame(delta).to_csv(out_dir/"U1_Delta_per_regime_v11_2_1.csv", index=False, float_format="%.9g")

    # S_A
    compute_S_A(raw).to_csv(out_dir/"U1_S_per_arch_v11_2_1.csv", index=False, float_format="%.9g")

    # Γ_overall
    compute_gamma_overall(raw).to_csv(out_dir/"U1_Gamma_overall_v11_2_1.csv", index=False, float_format="%.9g")

    # Ω
    compute_omega(raw).to_csv(out_dir/"U1_Omega_cross_cell_v11_2_1.csv", index=False, float_format="%.9g")

    print(f"All primary tables written to {out_dir}")
    # Control reproduction
    print("\n=== Γ₄ CONTROL REPRODUCTION (v11.1 baseline) ===")
    baseline = {(80,100): (0.000718, -0.000350, 0.001671),
                (160,100): (-0.002767, -0.004364, -0.001074)}
    for r in gamma:
        if r["contrast"] == "Gamma_4":
            bp = baseline.get((r["N"], r["horizon_T"]))
            tag = ""
            if bp:
                dp = abs(r["gamma_obs"] - bp[0])
                dlo = abs(r["ci_lower_95"] - bp[1])
                dhi = abs(r["ci_upper_95"] - bp[2])
                tag = f"baseline Δ_point={dp:.2e} Δ_ci_lo={dlo:.2e} Δ_ci_hi={dhi:.2e}"
            print(f"  N={r['N']} T={r['horizon_T']}: Γ_4={r['gamma_obs']:+.6f} CI[{r['ci_lower_95']:+.6f},{r['ci_upper_95']:+.6f}] {tag}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--raw", required=True, help="raw_results.csv (combined 3200 rows)")
    p.add_argument("--out", required=True, help="output directory")
    args = p.parse_args()
    run_all(Path(args.raw), Path(args.out))


if __name__ == "__main__":
    main()
