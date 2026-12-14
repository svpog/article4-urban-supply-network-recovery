"""U1 v11.1 supplementary analyses per correction letter 05badd7e (2026-12-07).

A. S_A(T) = CVaR(A, D-spatial, T) - CVaR(A, D-random, T) per architecture
B. Gamma_overall = Delta_overall(D-spatial) - Delta_overall(D-random)
C. Omega_k(T) = Gamma_k(N=160, T) - Gamma_k(N=80, T) (independent cell resampling)
D. (T+1) * Gamma_k(T) upper-tail cumulative loss interaction

Plus:
- Trajectory verification: repair completion status by T=20, T=100
- Independent-scenario (n=200) damaged-role distribution per regime/N
- Repair-budget |R_t| <= K*mu invariant per step from n_repaired_per_step
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.analysis.u1_analysis import (
    cvar_conditional, es_variant_b, cell_seed, _stratified_resample_indices,
)

RAW = Path("results/raw/article4/U1/raw_results.csv")
OUT = Path("results/aggregated/article4")

# --- CLI adapter (added by RC2 packaging) ---
import argparse as _argparse
def _parse_cli():
    _p = _argparse.ArgumentParser(add_help=False)
    _p.add_argument("--raw", default=None)
    _p.add_argument("--out", default=None)
    _args, _ = _p.parse_known_args()
    return _args
_cli_args = _parse_cli()
if _cli_args.raw:
    RAW = Path(_cli_args.raw)
if _cli_args.out:
    OUT = Path(_cli_args.out)
    OUT.mkdir(parents=True, exist_ok=True)
# --- end CLI adapter ---

B = 2000


def _get_arm_valid_sorted(raw, N, config, regime, hcol):
    m = raw[(raw['N']==N) & (raw['config']==config) & (raw['disruption_regime']==regime)
            & (raw['valid']==True)].sort_values('pair_id').reset_index(drop=True)
    return m[['pair_id','spatial_subtype',hcol]].rename(columns={hcol: 'rho_T'})


def _common_ids_across(arms):
    s = None
    for arm in arms:
        ids = set(arm['pair_id'])
        s = ids if s is None else (s & ids)
    return np.array(sorted(s))


def _align(arm, ids):
    return arm[arm['pair_id'].isin(ids)].sort_values('pair_id').reset_index(drop=True)


# ===================== A. per-architecture regime effect =====================
def compute_S_A(raw, B_in=B, agg_fn=cvar_conditional, es=False):
    rows = []
    for N in (80, 160):
        for config in ('C1','C3-greedy','G3','L3'):
            for horizon in (5, 10, 20, 100):
                hcol = 'rho' if horizon == 100 else f'rho_T{horizon}'
                a_rand = _get_arm_valid_sorted(raw, N, config, 'D_random', hcol)
                a_spat = _get_arm_valid_sorted(raw, N, config, 'D_spatial', hcol)
                ids = _common_ids_across([a_rand, a_spat])
                if len(ids) == 0: continue
                a_rand = _align(a_rand, ids)
                a_spat = _align(a_spat, ids)
                rho_rand = a_rand['rho_T'].to_numpy()
                rho_spat = a_spat['rho_T'].to_numpy()
                subtypes = a_spat['spatial_subtype'].to_numpy()
                s_obs = agg_fn(rho_spat) - agg_fn(rho_rand)
                rng = np.random.default_rng(cell_seed(f"urban_N{N}", f"S_{config}_T{horizon}"))
                boots = np.empty(B_in)
                for i in range(B_in):
                    idx = _stratified_resample_indices(subtypes, rng)
                    boots[i] = agg_fn(rho_spat[idx]) - agg_fn(rho_rand[idx])
                rows.append({
                    'estimator': 'es_variant_B' if es else 'cvar_conditional',
                    'N': N, 'config': config, 'horizon_T': horizon,
                    'n_pairs': len(ids),
                    'cvar_random': agg_fn(rho_rand),
                    'cvar_spatial': agg_fn(rho_spat),
                    's_obs': s_obs,
                    'ci_lower_95': float(np.quantile(boots, 0.025)),
                    'ci_upper_95': float(np.quantile(boots, 0.975)),
                    'one_sided_lower_5pct': float(np.quantile(boots, 0.05)),
                    'one_sided_upper_95pct': float(np.quantile(boots, 0.95)),
                })
    return pd.DataFrame(rows)


# ===================== B. Gamma_overall =====================
def compute_gamma_overall(raw, B_in=B, agg_fn=cvar_conditional, es=False):
    rows = []
    for N in (80, 160):
        for horizon in (5, 10, 20, 100):
            hcol = 'rho' if horizon == 100 else f'rho_T{horizon}'
            arms = {}
            for config in ('L3','C1'):
                for regime in ('D_random','D_spatial'):
                    arms[(config, regime)] = _get_arm_valid_sorted(raw, N, config, regime, hcol)
            ids = _common_ids_across(list(arms.values()))
            if len(ids) == 0: continue
            for k in arms: arms[k] = _align(arms[k], ids)
            subtypes = arms[('L3','D_spatial')]['spatial_subtype'].to_numpy()
            arrs = {k: v['rho_T'].to_numpy() for k, v in arms.items()}

            def gamma_overall(idx):
                d_rand = agg_fn(arrs[('L3','D_random')][idx]) - agg_fn(arrs[('C1','D_random')][idx])
                d_spat = agg_fn(arrs[('L3','D_spatial')][idx]) - agg_fn(arrs[('C1','D_spatial')][idx])
                return d_spat - d_rand, d_spat, d_rand

            g_obs, d_spat_obs, d_rand_obs = gamma_overall(np.arange(len(ids)))
            rng = np.random.default_rng(cell_seed(f"urban_N{N}", f"Gamma_overall_T{horizon}"))
            boots = np.empty(B_in)
            for i in range(B_in):
                idx = _stratified_resample_indices(subtypes, rng)
                boots[i], _, _ = gamma_overall(idx)
            rows.append({
                'estimator': 'es_variant_B' if es else 'cvar_conditional',
                'N': N, 'horizon_T': horizon,
                'contrast': 'Gamma_overall',
                'definition': 'Delta_overall(spatial) - Delta_overall(random), Delta_overall = CVaR(L3) - CVaR(C1)',
                'n_pairs': len(ids),
                'delta_random_obs': d_rand_obs,
                'delta_spatial_obs': d_spat_obs,
                'gamma_obs': g_obs,
                'ci_lower_95': float(np.quantile(boots, 0.025)),
                'ci_upper_95': float(np.quantile(boots, 0.975)),
                'one_sided_upper_95pct': float(np.quantile(boots, 0.95)),
                'one_sided_lower_5pct': float(np.quantile(boots, 0.05)),
            })
    return pd.DataFrame(rows)


# ===================== C. Omega_k cross-cell interaction =====================
def compute_omega(raw, B_in=B):
    rows = []
    for horizon in (5, 10, 20, 100):
        hcol = 'rho' if horizon == 100 else f'rho_T{horizon}'
        for name, cfg_a, cfg_b in [('Gamma_4', 'G3', 'L3'), ('Gamma_5', 'C3-greedy', 'L3')]:
            cell_data = {}
            for N in (80, 160):
                arms = {}
                for cfg in (cfg_a, cfg_b):
                    for regime in ('D_random','D_spatial'):
                        arms[(cfg, regime)] = _get_arm_valid_sorted(raw, N, cfg, regime, hcol)
                ids = _common_ids_across(list(arms.values()))
                for k in arms: arms[k] = _align(arms[k], ids)
                cell_data[N] = {
                    'subtypes': arms[(cfg_a, 'D_spatial')]['spatial_subtype'].to_numpy(),
                    'a_rand': arms[(cfg_a, 'D_random')]['rho_T'].to_numpy(),
                    'a_spat': arms[(cfg_a, 'D_spatial')]['rho_T'].to_numpy(),
                    'b_rand': arms[(cfg_b, 'D_random')]['rho_T'].to_numpy(),
                    'b_spat': arms[(cfg_b, 'D_spatial')]['rho_T'].to_numpy(),
                    'n': len(ids),
                }

            def gamma_for_cell(cd, idx):
                d_rand = cvar_conditional(cd['a_rand'][idx]) - cvar_conditional(cd['b_rand'][idx])
                d_spat = cvar_conditional(cd['a_spat'][idx]) - cvar_conditional(cd['b_spat'][idx])
                return d_spat - d_rand

            g_160_obs = gamma_for_cell(cell_data[160], np.arange(cell_data[160]['n']))
            g_80_obs = gamma_for_cell(cell_data[80], np.arange(cell_data[80]['n']))
            omega_obs = g_160_obs - g_80_obs

            # Independent cell resampling (as specified)
            rng160 = np.random.default_rng(cell_seed("urban_N160", f"Omega_{name}_T{horizon}_N160"))
            rng80 = np.random.default_rng(cell_seed("urban_N80", f"Omega_{name}_T{horizon}_N80"))
            boots = np.empty(B_in)
            for i in range(B_in):
                idx160 = _stratified_resample_indices(cell_data[160]['subtypes'], rng160)
                idx80 = _stratified_resample_indices(cell_data[80]['subtypes'], rng80)
                boots[i] = gamma_for_cell(cell_data[160], idx160) - gamma_for_cell(cell_data[80], idx80)
            rows.append({
                'contrast': name, 'horizon_T': horizon,
                'definition': 'Omega_k = Gamma_k(N=160) - Gamma_k(N=80); independent cell resampling',
                'gamma_N160_obs': g_160_obs, 'gamma_N80_obs': g_80_obs,
                'omega_obs': omega_obs,
                'ci_lower_95': float(np.quantile(boots, 0.025)),
                'ci_upper_95': float(np.quantile(boots, 0.975)),
                'one_sided_lower_5pct': float(np.quantile(boots, 0.05)),
                'one_sided_upper_95pct': float(np.quantile(boots, 0.95)),
            })
    return pd.DataFrame(rows)


# ===================== D. Upper-tail cumulative loss interaction =====================
def compute_uppertail_gamma_cum(gamma_df):
    rows = []
    for _, r in gamma_df.iterrows():
        T = int(r['horizon_T'])
        Tp1 = T + 1
        rows.append({
            'contrast': r['contrast'], 'N': int(r['N']), 'horizon_T': T,
            'gamma_obs': float(r['gamma_obs']),
            'Tp1_times_gamma': Tp1 * float(r['gamma_obs']),
            'Tp1_ci_lower': Tp1 * float(r['ci_lower_95']),
            'Tp1_ci_upper': Tp1 * float(r['ci_upper_95']),
        })
    return pd.DataFrame(rows)


# ===================== Repair trajectory diagnostics =====================
def verify_repair_trajectories(raw):
    """Check whether all repairs complete by T=20 vs T=100 from raw CSV.
    raw does not carry Q_curve explicitly; we use tau_95 and n_repaired_per_step
    (if present) and the derived L_T trajectory.
    """
    rows = []
    for N in (80, 160):
        for config in ('C1','C3-greedy','G3','L3'):
            for regime in ('D_random','D_spatial'):
                m = raw[(raw['N']==N) & (raw['config']==config) & (raw['disruption_regime']==regime)]
                # The 'rho' column is mean over [0, T_max]. For intermediate T
                # we have rho_T5, rho_T10, rho_T20, and rho=rho_T100
                # Check "convergence" by comparing rho_T20 to rho (T=100)
                diff = m['rho'] - m['rho_T20']
                n_converged = (diff < 1e-6).sum()
                rows.append({
                    'N': N, 'config': config, 'regime': regime,
                    'n': len(m),
                    'tau_95_med': float(m['tau_95'].median()),
                    'tau_95_max': float(m['tau_95'].max()),
                    'tau_95_frac_le_20': float((m['tau_95'] <= 20).mean()),
                    'tau_95_frac_le_100': float((m['tau_95'] <= 100).mean()),
                    'rho_T20_mean': float(m['rho_T20'].mean()),
                    'rho_T100_mean': float(m['rho'].mean()),
                    'n_rho_identical_T20_T100': int(n_converged),
                    'frac_identical_T20_T100': float(n_converged / len(m) if len(m) else 0),
                })
    return pd.DataFrame(rows)


# ===================== Damaged-role distribution per n=200 independent scenarios =====================
def damaged_roles_per_regime(raw):
    rep = raw[raw['config']=='C1'].copy()  # one row per scenario
    def _parse(s):
        try: return json.loads(s)
        except: return {}
    rows = []
    for N in (80, 160):
        for regime in ('D_random','D_spatial'):
            m = rep[(rep['N']==N) & (rep['disruption_regime']==regime)]
            # Per-scenario role counts
            per_scen = m.apply(lambda r: _parse(r['damaged_by_role']), axis=1).tolist()
            # Aggregate totals and per-scenario means
            roles = sorted({k for d in per_scen for k in d})
            agg = {k: [d.get(k, 0) for d in per_scen] for k in roles}
            row = {'N': N, 'regime': regime, 'n_scenarios': len(m)}
            for k in roles:
                row[f'{k}_mean_per_scenario'] = float(np.mean(agg[k]))
                row[f'{k}_total'] = int(sum(agg[k]))
            rows.append(row)
    # For D_spatial break down by subtype
    sub_rows = []
    for N in (80, 160):
        sub_m = rep[(rep['N']==N) & (rep['disruption_regime']=='D_spatial')]
        for subtype in ('cluster','arterial','district'):
            m = sub_m[sub_m['spatial_subtype']==subtype]
            per_scen = m.apply(lambda r: _parse(r['damaged_by_role']), axis=1).tolist()
            roles = sorted({k for d in per_scen for k in d})
            row = {'N': N, 'subtype': subtype, 'n_scenarios': len(m)}
            for k in roles:
                row[f'{k}_mean_per_scenario'] = float(np.mean([d.get(k, 0) for d in per_scen]))
            sub_rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(sub_rows)


# ===================== Repair budget invariant per step (cannot verify directly without Q curves) =====================
def repair_budget_check(raw):
    """Check that repair_budget_ok flag is True for all rows."""
    return {
        'total_rows': len(raw),
        'repair_budget_ok_all': bool(raw['repair_budget_ok'].all()),
        'rows_with_false': int((~raw['repair_budget_ok'].astype(bool)).sum()),
    }


def main():
    raw = pd.read_csv(RAW)
    OUT.mkdir(parents=True, exist_ok=True)

    print("[A] Per-architecture regime effect S_A(T)...")
    sa = compute_S_A(raw, es=False)
    sa_es = compute_S_A(raw, agg_fn=es_variant_b, es=True)
    pd.concat([sa, sa_es], ignore_index=True).to_csv(OUT/'U1_S_per_arch_v11_1.csv', index=False)

    print("[B] Gamma_overall...")
    go = compute_gamma_overall(raw, es=False)
    go_es = compute_gamma_overall(raw, agg_fn=es_variant_b, es=True)
    pd.concat([go, go_es], ignore_index=True).to_csv(OUT/'U1_Gamma_overall_v11_1.csv', index=False)

    print("[C] Omega_k cross-cell...")
    om = compute_omega(raw)
    om.to_csv(OUT/'U1_Omega_cross_cell_v11_1.csv', index=False)

    print("[D] (T+1)*Gamma_k upper-tail cumulative loss...")
    g = pd.read_csv(OUT/'U1_Gamma_contrasts.csv')
    ucl = compute_uppertail_gamma_cum(g)
    ucl.to_csv(OUT/'U1_uppertail_cumloss_Gamma_v11_1.csv', index=False)

    print("[Trajectory] repair completion check...")
    tr = verify_repair_trajectories(raw)
    tr.to_csv(OUT/'U1_trajectory_check_v11_1.csv', index=False)

    print("[Role distribution] n=200 independent per (N, regime)...")
    rd, sub = damaged_roles_per_regime(raw)
    rd.to_csv(OUT/'U1_damaged_roles_v11_1.csv', index=False)
    sub.to_csv(OUT/'U1_damaged_roles_by_subtype_v11_1.csv', index=False)

    print("[Budget] repair-budget invariant...")
    bc = repair_budget_check(raw)
    with open(OUT/'U1_repair_budget_check_v11_1.json','w') as f:
        json.dump(bc, f, indent=2)

    # Spot-check prints
    print("\n--- Primary Gamma (T=100) ---")
    print(g[g['horizon_T']==100].to_string(index=False))
    print("\n--- Omega_k (cross-cell N160 - N80) ---")
    print(om.to_string(index=False))
    print("\n--- (T+1)Gamma hier N=160 ---")
    print(ucl[ucl['N']==160].to_string(index=False))
    print("\n--- Trajectory convergence (fraction rho_T20 == rho_T100) ---")
    print(tr[['N','config','regime','rho_T20_mean','rho_T100_mean','frac_identical_T20_T100','tau_95_max']].to_string(index=False))


if __name__ == '__main__':
    main()
