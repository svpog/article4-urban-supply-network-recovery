"""FAIR v10.2 numeric corrections.

A2. Strict IUT using ORIGINAL one-sided 95% upper bounds (one_sided_upper_95pct).
A3. TOST 90% two-sided CI for Delta_3, Delta_4; per-cell equivalence_not_confirmed wording.
A7. ES and pessimistic Delta_5 contrasts with paired-bootstrap CI.
A9. Exploratory:
    - early CVaR excluding Q(0)=1 (CVaR on mean(Q[1..T]) instead of including Q(0))
    - (T+1) * Delta_4(T), (T+1) * Delta_5(T) upper-tail cumulative loss contrasts
    - Jaccard overlap of worst 10% scenarios across T in {5,10,20,100}

Writes side-by-side artifacts, does not modify primary CSV.
"""
from __future__ import annotations
import pandas as pd, numpy as np, json
from pathlib import Path
import hashlib

RAW_PATH = Path('results/raw/article4/FAIR/raw_results.csv')
OUT_DIR = Path('results/aggregated/article4')

# --- CLI adapter (added by RC2 packaging) ---
import argparse as _argparse
def _parse_cli():
    _p = _argparse.ArgumentParser(add_help=False)
    _p.add_argument("--raw", default=None)
    _p.add_argument("--out", default=None)
    _args, _rest = _p.parse_known_args()
    return _args, _rest
_cli_args, _ = _parse_cli()
if _cli_args.raw:
    RAW_PATH = Path(_cli_args.raw)
if _cli_args.out:
    OUT_DIR = Path(_cli_args.out)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
# --- end CLI adapter ---

B = 2000
ALPHA_CVAR = 0.10
TMAX = 100

def cell_seed(cell_key, name):
    h = hashlib.sha256(f"{cell_key}_{name}".encode()).digest()
    return int.from_bytes(h[:4], 'big')

def conditional_cvar(x, alpha=ALPHA_CVAR, floor=0.0):
    if len(x) == 0: return float('nan')
    y = np.maximum(np.asarray(x, float), floor)
    k = max(1, int(np.floor(alpha * len(y))))
    return float(np.mean(np.sort(y)[:k]))

def es_variant_b(x, alpha=ALPHA_CVAR):
    """Rockafellar-Uryasev exact Expected Shortfall with fractional interpolation."""
    if len(x) == 0: return float('nan')
    y = np.sort(np.asarray(x, float))
    n = len(y)
    pos = alpha * n  # fractional position
    k_full = int(np.floor(pos))
    frac = pos - k_full
    if k_full == 0:
        return y[0]
    es_sum = y[:k_full].sum() + frac * y[k_full]
    return float(es_sum / pos)

def pessimistic_cvar_with_fill(rho_vals, excluded_mask, fill_value, alpha=ALPHA_CVAR):
    """Apply fill_value for excluded scenarios, then compute CVaR."""
    out = rho_vals.copy()
    out[excluded_mask] = fill_value
    return conditional_cvar(out, alpha, floor=0.0)

def paired_bootstrap(a, b, B, seed, agg_fn):
    """Paired bootstrap of agg_fn(a) - agg_fn(b), returning deltas."""
    n = len(a)
    rng = np.random.default_rng(seed)
    deltas = np.empty(B)
    for i in range(B):
        idx = rng.integers(0, n, n)
        deltas[i] = agg_fn(a[idx]) - agg_fn(b[idx])
    return deltas


def main():
    print("Loading raw...")
    raw = pd.read_csv(RAW_PATH)

    CELLS = sorted({(t, int(N)) for t, N in zip(raw['topology'], raw['N'])},
                   key=lambda x: (x[0], x[1]))

    # ========= A2. One-sided IUT (correct bound, per-v1.2 strict) =========
    print("\n[A2] One-sided IUT (one_sided_upper_95pct < margin)")
    con = pd.read_csv(OUT_DIR / 'FAIR_contrasts.csv')
    d5 = con[con['name'] == 'Delta_5'].sort_values(['topology', 'N']).copy()
    iut_onesided = {
        'procedure': 'Strict IUT per v1.2: one-sided 95% upper bound (one_sided_upper_95pct) < margin',
        'margin': 0.003,
        'alpha_one_sided': 0.05,
        'per_cell': [],
        'strict_all_cells_pass': bool((d5['one_sided_upper_95pct'] < 0.003).all()),
    }
    for _, r in d5.iterrows():
        iut_onesided['per_cell'].append({
            'topology': r['topology'], 'N': int(r['N']),
            'delta_obs': float(r['delta_obs']),
            'one_sided_upper_95pct': float(r['one_sided_upper_95pct']),
            'two_sided_ci_upper_95pct': float(r['ci_upper_95']),
            'margin': 0.003,
            'ni_confirmed_one_sided_strict': bool(r['one_sided_upper_95pct'] < 0.003),
            'ni_confirmed_two_sided_strict': bool(r['ci_upper_95'] < 0.003),
        })
    iut_onesided['global_verdict'] = ('confirmed_globally_strict' if iut_onesided['strict_all_cells_pass']
                                       else 'insufficient_evidence_for_NI_globally')
    with open(OUT_DIR / 'FAIR_global_H5_IUT_onesided_v10_2.json', 'w') as f:
        json.dump(iut_onesided, f, indent=2, ensure_ascii=False)
    print(f"  Wrote {OUT_DIR}/FAIR_global_H5_IUT_onesided_v10_2.json")
    print(f"  Verdict: {iut_onesided['global_verdict']}")

    # ========= A3. H3/H4 TOST 90% two-sided CI documentation =========
    print("\n[A3] TOST 90% two-sided CI for Delta_3 and Delta_4")
    tost_rows = []
    for h in ('Delta_3', 'Delta_4'):
        sub = con[con['name'] == h]
        for _, r in sub.iterrows():
            # 90% two-sided CI = [one_sided_lower_5pct, one_sided_upper_95pct]
            ci90_lo = float(r['one_sided_lower_5pct'])
            ci90_hi = float(r['one_sided_upper_95pct'])
            margin = float(r['margin'])
            # TOST equivalence confirmed iff 90% CI entirely inside [-margin, +margin]
            eq_confirmed = (ci90_lo > -margin) and (ci90_hi < margin)
            tost_rows.append({
                'contrast': h, 'topology': r['topology'], 'N': int(r['N']),
                'delta_obs': float(r['delta_obs']),
                'margin': margin,
                'tost_90_ci_lower': ci90_lo,
                'tost_90_ci_upper': ci90_hi,
                'equivalence_confirmed_90ci': bool(eq_confirmed),
                'wording': 'equivalence_confirmed' if eq_confirmed else 'equivalence_not_confirmed',
                'holm_adjusted_decision': r['decision_holm_adjusted'],
            })
    pd.DataFrame(tost_rows).to_csv(OUT_DIR / 'FAIR_TOST_90ci_H3_H4.csv', index=False)
    print(f"  Wrote {OUT_DIR}/FAIR_TOST_90ci_H3_H4.csv")

    # ========= A7. ES and pessimistic Delta_5 paired-bootstrap contrasts =========
    print("\n[A7] ES and pessimistic Δ_5 paired-bootstrap contrasts for all 10 cells")
    sens_rows = []
    for topo, N in CELLS:
        cell_key = f"{topo}_N{N}"
        # Match pairs using valid+invalid full set (for pessimistic),
        # but with carried flag per scenario
        a_full = raw[(raw['topology']==topo)&(raw['N']==N)&(raw['config']=='C3-greedy')].sort_values('pair_id').reset_index(drop=True)
        b_full = raw[(raw['topology']==topo)&(raw['N']==N)&(raw['config']=='L3')].sort_values('pair_id').reset_index(drop=True)
        # Only keep pair_ids present in both
        pids = np.intersect1d(a_full['pair_id'], b_full['pair_id'])
        a_full = a_full[a_full['pair_id'].isin(pids)].sort_values('pair_id').reset_index(drop=True)
        b_full = b_full[b_full['pair_id'].isin(pids)].sort_values('pair_id').reset_index(drop=True)

        # For conditional A and ES B: paired bootstrap on valid-only subset (same pair_ids valid in both)
        both_valid_mask = (a_full['valid'].values) & (b_full['valid'].values)
        a_valid = a_full['rho'].values[both_valid_mask]
        b_valid = b_full['rho'].values[both_valid_mask]
        n_valid = len(a_valid)

        if n_valid > 0:
            # Conditional (variant A)
            seed_A = cell_seed(cell_key, 'Delta_5_variantA')
            deltas_A = paired_bootstrap(a_valid, b_valid, B, seed_A, lambda x: conditional_cvar(x))
            delta_A = conditional_cvar(a_valid) - conditional_cvar(b_valid)
            # ES variant B
            seed_B = cell_seed(cell_key, 'Delta_5_variantB_ES')
            deltas_B = paired_bootstrap(a_valid, b_valid, B, seed_B, lambda x: es_variant_b(x))
            delta_B = es_variant_b(a_valid) - es_variant_b(b_valid)
        else:
            deltas_A = deltas_B = np.array([])
            delta_A = delta_B = float('nan')

        # Pessimistic: use full rho with fills on all (valid+invalid) scenarios where either arm invalid
        either_invalid_mask = (~a_full['valid'].values) | (~b_full['valid'].values)
        a_rho = a_full['rho'].values.copy()
        b_rho = b_full['rho'].values.copy()

        def agg_pess(x, fill):
            return conditional_cvar(x, floor=0.0) if fill is None else conditional_cvar(x)

        # pess_0: invalid -> 0
        a_p0 = a_rho.copy(); a_p0[either_invalid_mask] = 0.0
        b_p0 = b_rho.copy(); b_p0[either_invalid_mask] = 0.0
        seed_p0 = cell_seed(cell_key, 'Delta_5_pess_0')
        deltas_p0 = paired_bootstrap(a_p0, b_p0, B, seed_p0, lambda x: conditional_cvar(x))
        delta_p0 = conditional_cvar(a_p0) - conditional_cvar(b_p0)

        # pess_1/(T+1): invalid -> 1/(T+1) (correct per Q(0)=1 convention)
        fill_Tp1 = 1.0 / (TMAX + 1)
        a_pTp1 = a_rho.copy(); a_pTp1[either_invalid_mask] = fill_Tp1
        b_pTp1 = b_rho.copy(); b_pTp1[either_invalid_mask] = fill_Tp1
        seed_pTp1 = cell_seed(cell_key, 'Delta_5_pess_1_over_Tp1')
        deltas_pTp1 = paired_bootstrap(a_pTp1, b_pTp1, B, seed_pTp1, lambda x: conditional_cvar(x))
        delta_pTp1 = conditional_cvar(a_pTp1) - conditional_cvar(b_pTp1)

        def ci(deltas):
            if len(deltas) == 0: return (float('nan'), float('nan'), float('nan'), float('nan'))
            return (float(np.quantile(deltas, 0.025)), float(np.quantile(deltas, 0.975)),
                    float(np.quantile(deltas, 0.05)), float(np.quantile(deltas, 0.95)))

        ci_A = ci(deltas_A)
        ci_B = ci(deltas_B)
        ci_p0 = ci(deltas_p0)
        ci_pTp1 = ci(deltas_pTp1)

        sens_rows.append({
            'topology': topo, 'N': N,
            'n_valid_pairs': n_valid, 'n_full_pairs': len(a_full),
            'delta_conditional_A': delta_A,
            'ci_A_lower_95': ci_A[0], 'ci_A_upper_95': ci_A[1],
            'one_sided_A_upper_95pct': ci_A[3],
            'delta_ES_B': delta_B,
            'ci_B_lower_95': ci_B[0], 'ci_B_upper_95': ci_B[1],
            'one_sided_B_upper_95pct': ci_B[3],
            'delta_pess_0': delta_p0,
            'ci_pess0_lower_95': ci_p0[0], 'ci_pess0_upper_95': ci_p0[1],
            'one_sided_pess0_upper_95pct': ci_p0[3],
            'delta_pess_1_over_Tp1': delta_pTp1,
            'ci_pessTp1_lower_95': ci_pTp1[0], 'ci_pessTp1_upper_95': ci_pTp1[1],
            'one_sided_pessTp1_upper_95pct': ci_pTp1[3],
        })
    pd.DataFrame(sens_rows).to_csv(OUT_DIR / 'FAIR_Delta5_sensitivity_paired_CI_v10_2.csv', index=False)
    print(f"  Wrote {OUT_DIR}/FAIR_Delta5_sensitivity_paired_CI_v10_2.csv")

    # ========= A9a. Early CVaR excluding Q(0)=1 =========
    # mean(Q[1..T]) instead of Q including Q(0). In the current runner, rho_T column already
    # is mean(Q[0..T])/T+1 with Q(0)=1. For a "no Q(0)" variant: use ((T+1)*rho_T - 1)/T.
    print("\n[A9a] Early CVaR excluding Q(0)=1")
    early_noQ0 = []
    for topo, N in CELLS:
        hh = raw[(raw['topology']==topo)&(raw['N']==N)&(raw['valid']==True)]
        for cfg in ('C1','L1','C3-static','G3','L3','C3-greedy'):
            g = hh[hh['config']==cfg]
            for T in (5, 10, 20, 100):
                col = 'rho' if T == 100 else f'rho_T{T}'
                rho_vals = g[col].values
                # exclude Q(0)=1: ((T+1)*rho - 1)/T
                rho_noQ0 = ((T+1) * rho_vals - 1.0) / T
                cvar_noQ0 = conditional_cvar(rho_noQ0, floor=0.0)
                cvar_standard = conditional_cvar(rho_vals, floor=0.0)
                early_noQ0.append({
                    'topology': topo, 'N': N, 'config': cfg, 'horizon_T': T,
                    'cvar_standard_inc_Q0': cvar_standard,
                    'cvar_excl_Q0': cvar_noQ0,
                    'delta_noQ0_minus_std': cvar_noQ0 - cvar_standard,
                })
    pd.DataFrame(early_noQ0).to_csv(OUT_DIR / 'FAIR_early_cvar_no_Q0_v10_2.csv', index=False)
    print(f"  Wrote {OUT_DIR}/FAIR_early_cvar_no_Q0_v10_2.csv")

    # ========= A9b. (T+1) * Delta_contrasts (upper-tail cumulative loss) =========
    print("\n[A9b] Upper-tail cumulative loss contrasts: (T+1)*Delta_4(T), (T+1)*Delta_5(T)")
    try:
        early_con = pd.read_csv(OUT_DIR / 'FAIR_early_cvar_contrasts.csv')
    except FileNotFoundError:
        print("  Early CVaR contrasts missing - run v10_1 recompute first")
        early_con = None
    if early_con is not None:
        cum_rows = []
        for _, r in early_con[early_con['name'].isin(['Delta_4','Delta_5'])].iterrows():
            T = int(r['horizon_T'])
            Tp1 = T + 1
            cum_rows.append({
                'contrast': r['name'], 'topology': r['topology'], 'N': int(r['N']),
                'horizon_T': T,
                'delta_obs_T': float(r['delta_obs_T']),
                'Tp1_times_delta_obs': Tp1 * float(r['delta_obs_T']),
                'Tp1_ci_lower': Tp1 * float(r['ci_lower_95_T']),
                'Tp1_ci_upper': Tp1 * float(r['ci_upper_95_T']),
            })
        # Also T=100 from primary
        for _, r in con[con['name'].isin(['Delta_4','Delta_5'])].iterrows():
            T = 100; Tp1 = T + 1
            cum_rows.append({
                'contrast': r['name'], 'topology': r['topology'], 'N': int(r['N']),
                'horizon_T': T,
                'delta_obs_T': float(r['delta_obs']),
                'Tp1_times_delta_obs': Tp1 * float(r['delta_obs']),
                'Tp1_ci_lower': Tp1 * float(r['ci_lower_95']),
                'Tp1_ci_upper': Tp1 * float(r['ci_upper_95']),
            })
        pd.DataFrame(cum_rows).to_csv(OUT_DIR / 'FAIR_uppertail_cumloss_contrasts_v10_2.csv', index=False)
        print(f"  Wrote {OUT_DIR}/FAIR_uppertail_cumloss_contrasts_v10_2.csv")

    # ========= A9c. Jaccard overlap of worst 10% across horizons =========
    print("\n[A9c] Jaccard overlap of worst-10% scenarios across T in {5,10,20,100}")
    jaccard_rows = []
    for topo, N in CELLS:
        for cfg in ('C1','L1','C3-static','G3','L3','C3-greedy'):
            hh = raw[(raw['topology']==topo)&(raw['N']==N)&(raw['config']==cfg)&(raw['valid']==True)]
            pair_ids = hh['pair_id'].values
            worst_sets = {}
            for T in (5, 10, 20, 100):
                col = 'rho' if T == 100 else f'rho_T{T}'
                rho_vals = hh[col].values
                k = max(1, int(np.floor(ALPHA_CVAR * len(rho_vals))))
                order = np.argsort(rho_vals)
                worst_pids = set(pair_ids[order[:k]])
                worst_sets[T] = worst_pids
            for T1, T2 in [(5,10),(5,20),(5,100),(10,20),(10,100),(20,100)]:
                s1, s2 = worst_sets[T1], worst_sets[T2]
                inter = len(s1 & s2)
                union = len(s1 | s2)
                jaccard = inter / union if union > 0 else float('nan')
                jaccard_rows.append({
                    'topology': topo, 'N': N, 'config': cfg,
                    'T1': T1, 'T2': T2,
                    'worst10_T1_count': len(s1), 'worst10_T2_count': len(s2),
                    'intersection': inter, 'union': union,
                    'jaccard': jaccard,
                })
    pd.DataFrame(jaccard_rows).to_csv(OUT_DIR / 'FAIR_worst10_jaccard_v10_2.csv', index=False)
    print(f"  Wrote {OUT_DIR}/FAIR_worst10_jaccard_v10_2.csv")

if __name__ == '__main__':
    main()
