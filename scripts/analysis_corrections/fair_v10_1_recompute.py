"""FAIR v1.2 corrective analyses (patch v4.10.1).

Independent recompute from raw_results.csv:
  1. Early CVaR contrasts H1..H7 × 10 cells × T in {5, 10, 20} with paired bootstrap CI.
  2. Architecture decomposition (6 effects × 10 cells) with paired bootstrap CI.
  3. eta retained-gain ratio = (J(L3)-J(C1)) / (J(C3-greedy)-J(C1)) per cell (descriptive).
  4. Post-disruption CVaR sensitivity contrasts with Delta_post = ((T+1)/T) * Delta_code.
  5. Spearman scaling - recompute with permutation p-values.
  6. Calibrated bootstrap p-proxy (centering and 1/(B+1) convention).

Does NOT change primary v1.2 artifacts. Writes new CSV side-by-side.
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
FLOOR = 0.0
TMAX = 100

def cell_seed(cell_key: str, name: str) -> int:
    h = hashlib.sha256(f"{cell_key}_{name}".encode()).digest()
    return int.from_bytes(h[:4], 'big')

def conditional_cvar(x: np.ndarray, alpha: float = ALPHA_CVAR, floor: float = FLOOR) -> float:
    if len(x) == 0: return float('nan')
    y = np.maximum(np.asarray(x, float), floor)
    k = max(1, int(np.floor(alpha * len(y))))
    return float(np.mean(np.sort(y)[:k]))

def paired_bootstrap_delta(a: np.ndarray, b: np.ndarray, *, cell_key: str, name: str,
                           B: int = B, alpha: float = ALPHA_CVAR, floor: float = FLOOR):
    a = np.asarray(a, float); b = np.asarray(b, float)
    assert len(a) == len(b) and len(a) > 0
    n = len(a)
    cvar_a = conditional_cvar(a, alpha, floor)
    cvar_b = conditional_cvar(b, alpha, floor)
    delta_obs = cvar_a - cvar_b
    rng = np.random.default_rng(cell_seed(cell_key, name))
    deltas = np.empty(B)
    for i in range(B):
        idx = rng.integers(0, n, n)
        deltas[i] = conditional_cvar(a[idx], alpha, floor) - conditional_cvar(b[idx], alpha, floor)
    ci_lo, ci_hi = np.quantile(deltas, [0.025, 0.975])
    one_lo, one_hi = np.quantile(deltas, [0.05, 0.95])
    return {
        'n_pairs': n, 'cvar_a': cvar_a, 'cvar_b': cvar_b,
        'delta_obs': delta_obs,
        'ci_lower_95': float(ci_lo), 'ci_upper_95': float(ci_hi),
        'one_sided_lower_5pct': float(one_lo), 'one_sided_upper_95pct': float(one_hi),
        'boot_deltas': deltas,
    }

def p_centered(deltas: np.ndarray, delta_obs: float, direction: str, margin: float | None = None, B_eff: int | None = None) -> float:
    """1/(B+1) convention for null centered at boundary.
    direction: 'superiority' (H0: delta<=0), NI_upper (H0: delta>=margin), NI_lower (H0: delta<=-margin).
    Centering: boundary_null = { superiority: 0, NI_upper: margin, NI_lower: -margin }.
    Returns 1/(B+1) convention: (#{deltas_centered as or more extreme than delta_obs - boundary} + 1) / (B + 1)
    """
    Beff = B_eff if B_eff is not None else len(deltas)
    # H1 direction decides "more extreme": superiority H1=larger, NI_upper H1=smaller, NI_lower H1=larger.
    if direction == 'superiority':
        null_boundary = 0.0
        d_centered = deltas - np.mean(deltas) + null_boundary
        count = int(np.sum(d_centered >= delta_obs))
    elif direction == 'non_inferiority_upper':
        null_boundary = margin
        d_centered = deltas - np.mean(deltas) + null_boundary
        count = int(np.sum(d_centered <= delta_obs))  # H1: delta < +margin
    elif direction == 'non_inferiority_lower':
        null_boundary = -margin
        d_centered = deltas - np.mean(deltas) + null_boundary
        count = int(np.sum(d_centered >= delta_obs))  # H1: delta > -margin
    else:
        return float('nan')
    return (count + 1) / (Beff + 1)


def main():
    print("Loading raw results...")
    raw = pd.read_csv(RAW_PATH)
    print(f"  {len(raw)} rows total; {raw['valid'].sum()} valid; cells = {raw.groupby(['topology','N']).ngroups}")

    cells = sorted({(t, int(N)) for t, N in zip(raw['topology'], raw['N'])},
                   key=lambda x: (x[0], x[1]))

    # ====== CONTRASTS (definitions matching FAIR_contrasts.csv) ======
    CONTRASTS = [
        ('Delta_1', 'superiority',          None,  'C3-static', 'C1'),
        ('Delta_2', 'non_inferiority_lower', 0.002, 'C3-greedy', 'C3-static'),
        ('Delta_3', 'equivalence',          0.002, 'G3',        'C3-static'),
        ('Delta_4', 'equivalence',          0.002, 'G3',        'L3'),
        ('Delta_5', 'non_inferiority_upper', 0.003, 'C3-greedy', 'L3'),
        ('Delta_6', 'superiority',          None,  'L3',        'C1'),
        ('Delta_7', 'superiority',          None,  'L3',        'L1'),
    ]
    ARCH_DECOMP = [
        ('parallel_repair_gain',        'C3-static', 'C1'),
        ('virtual_update_contrast',     'C3-greedy', 'C3-static'),
        ('composite_implementation',    'G3',        'C3-static'),
        ('information_restriction',     'L3',        'G3'),   # NOTE sign: user asked L3-G3 (=-Delta_4)
        ('overall_architecture_gain',   'L3',        'C1'),
        ('equal_capacity_arch_cost',    'C3-greedy', 'L3'),
    ]

    def pair_rho_vectors(topo, N, cfg_a, cfg_b, rho_col):
        """Return matched pair arrays for two configs over valid rows."""
        qa = raw[(raw['topology']==topo) & (raw['N']==N) & (raw['config']==cfg_a) & (raw['valid']==True)]
        qb = raw[(raw['topology']==topo) & (raw['N']==N) & (raw['config']==cfg_b) & (raw['valid']==True)]
        m = pd.merge(qa[['pair_id', rho_col]], qb[['pair_id', rho_col]],
                     on='pair_id', suffixes=('_a','_b'))
        return m[f'{rho_col}_a'].to_numpy(), m[f'{rho_col}_b'].to_numpy()

    # ------- 1. Early CVaR contrasts H1-H7 × 10 cells × T in {5,10,20} --------
    print("\n[1] Early CVaR contrasts...")
    early_rows = []
    for topo, N in cells:
        cell_key = f"{topo}_N{N}"
        for T in (5, 10, 20):
            rho_col = f'rho_T{T}'
            for name, kind, margin, cfg_a, cfg_b in CONTRASTS:
                a, b = pair_rho_vectors(topo, N, cfg_a, cfg_b, rho_col)
                if len(a) == 0: continue
                res = paired_bootstrap_delta(a, b, cell_key=cell_key,
                                             name=f"{name}_T{T}", B=B)
                # p_proxy with 1/(B+1), centered
                if kind == 'superiority':
                    p = p_centered(res['boot_deltas'], res['delta_obs'], 'superiority', None, B)
                elif kind == 'non_inferiority_upper':
                    p = p_centered(res['boot_deltas'], res['delta_obs'], 'non_inferiority_upper', margin, B)
                elif kind == 'non_inferiority_lower':
                    p = p_centered(res['boot_deltas'], res['delta_obs'], 'non_inferiority_lower', margin, B)
                else:  # equivalence - two one-sided
                    p_u = p_centered(res['boot_deltas'], res['delta_obs'], 'non_inferiority_upper', margin, B)
                    p_l = p_centered(res['boot_deltas'], res['delta_obs'], 'non_inferiority_lower', margin, B)
                    p = max(p_u, p_l)
                early_rows.append({
                    'name': name, 'horizon_T': T, 'topology': topo, 'N': N,
                    'config_a': cfg_a, 'config_b': cfg_b, 'kind': kind, 'margin': margin,
                    'n_pairs': res['n_pairs'],
                    'cvar_a_T': res['cvar_a'], 'cvar_b_T': res['cvar_b'],
                    'delta_obs_T': res['delta_obs'],
                    'ci_lower_95_T': res['ci_lower_95'], 'ci_upper_95_T': res['ci_upper_95'],
                    'p_proxy_centered_1_over_Bp1': p,
                })
    pd.DataFrame(early_rows).to_csv(OUT_DIR/'FAIR_early_cvar_contrasts.csv', index=False)
    print(f"  Wrote {OUT_DIR/'FAIR_early_cvar_contrasts.csv'}: {len(early_rows)} rows")

    # ------- 2. Architecture decomposition --------
    print("\n[2] Architecture decomposition...")
    decomp_rows = []
    for topo, N in cells:
        cell_key = f"{topo}_N{N}"
        for name, cfg_a, cfg_b in ARCH_DECOMP:
            a, b = pair_rho_vectors(topo, N, cfg_a, cfg_b, 'rho')
            if len(a) == 0: continue
            res = paired_bootstrap_delta(a, b, cell_key=cell_key, name=name, B=B)
            decomp_rows.append({
                'effect': name, 'topology': topo, 'N': N,
                'config_a': cfg_a, 'config_b': cfg_b,
                'n_pairs': res['n_pairs'],
                'cvar_a': res['cvar_a'], 'cvar_b': res['cvar_b'],
                'delta_obs': res['delta_obs'],
                'ci_lower_95': res['ci_lower_95'], 'ci_upper_95': res['ci_upper_95'],
            })
    pd.DataFrame(decomp_rows).to_csv(OUT_DIR/'FAIR_architecture_decomposition.csv', index=False)
    print(f"  Wrote {OUT_DIR/'FAIR_architecture_decomposition.csv'}: {len(decomp_rows)} rows")

    # ------- 3. eta retained-gain ratio (descriptive) --------
    print("\n[3] eta retained-gain ratio...")
    eta_rows = []
    for topo, N in cells:
        j_c1 = conditional_cvar(raw[(raw['topology']==topo)&(raw['N']==N)&(raw['config']=='C1')&(raw['valid']==True)]['rho'].to_numpy())
        j_l3 = conditional_cvar(raw[(raw['topology']==topo)&(raw['N']==N)&(raw['config']=='L3')&(raw['valid']==True)]['rho'].to_numpy())
        j_c3g = conditional_cvar(raw[(raw['topology']==topo)&(raw['N']==N)&(raw['config']=='C3-greedy')&(raw['valid']==True)]['rho'].to_numpy())
        gap = j_c3g - j_c1
        eta = (j_l3 - j_c1) / gap if abs(gap) > 1e-9 else float('nan')
        eta_rows.append({
            'topology': topo, 'N': N,
            'J_C1': j_c1, 'J_L3': j_l3, 'J_C3_greedy': j_c3g,
            'gap_C3greedy_minus_C1': gap,
            'L3_gain_over_C1': j_l3 - j_c1,
            'eta_retained_gain': eta,
        })
    pd.DataFrame(eta_rows).to_csv(OUT_DIR/'FAIR_eta_retained_gain.csv', index=False)
    print(f"  Wrote {OUT_DIR/'FAIR_eta_retained_gain.csv'}: {len(eta_rows)} rows")

    # ------- 4. Post-disruption sensitivity contrasts --------
    print("\n[4] Post-disruption CVaR sensitivity contrasts (H5 Δ_post)...")
    pd_rows = []
    for topo, N in cells:
        cell_key = f"{topo}_N{N}"
        for name, kind, margin, cfg_a, cfg_b in CONTRASTS:
            # post-disruption contrast via identity Delta_post = ((T+1)/T) * Delta_code
            # but we also compute directly on rho_post_disruption column for verification
            a_code, b_code = pair_rho_vectors(topo, N, cfg_a, cfg_b, 'rho')
            a_post, b_post = pair_rho_vectors(topo, N, cfg_a, cfg_b, 'rho_post_disruption')
            if len(a_post) == 0: continue
            res_post = paired_bootstrap_delta(a_post, b_post, cell_key=cell_key, name=f"{name}_post", B=B)
            # identity check
            delta_post_from_identity = ((TMAX+1)/TMAX) * (conditional_cvar(a_code) - conditional_cvar(b_code))
            pd_rows.append({
                'name': name, 'topology': topo, 'N': N,
                'config_a': cfg_a, 'config_b': cfg_b, 'kind': kind, 'margin': margin,
                'n_pairs': res_post['n_pairs'],
                'cvar_a_post': res_post['cvar_a'], 'cvar_b_post': res_post['cvar_b'],
                'delta_post_direct': res_post['delta_obs'],
                'delta_post_identity': delta_post_from_identity,
                'ci_lower_95_post': res_post['ci_lower_95'],
                'ci_upper_95_post': res_post['ci_upper_95'],
            })
    pd.DataFrame(pd_rows).to_csv(OUT_DIR/'FAIR_post_disruption_contrasts.csv', index=False)
    print(f"  Wrote {OUT_DIR/'FAIR_post_disruption_contrasts.csv'}: {len(pd_rows)} rows")

    # ------- 5. Spearman scaling recompute with permutation p-value --------
    print("\n[5] Spearman scaling recompute (H4, H5)...")
    from scipy.stats import spearmanr
    spearman_rows = []
    for name in ('Delta_4', 'Delta_5'):
        con = pd.read_csv(OUT_DIR/'FAIR_contrasts.csv')
        sub = con[con['name']==name]
        for topo in ('hierarchical', 'dense'):
            s = sub[sub['topology']==topo].sort_values('N')
            rho, p_s = spearmanr(s['N'].to_numpy(), s['delta_obs'].to_numpy())
            # permutation p-value (all N! perms is tiny: 4! or 6!)
            n = len(s)
            from itertools import permutations
            deltas = s['delta_obs'].to_numpy()
            Ns = s['N'].to_numpy()
            all_rhos = []
            for perm in permutations(range(n)):
                r, _ = spearmanr(Ns, deltas[list(perm)])
                all_rhos.append(r)
            all_rhos = np.array(all_rhos)
            p_perm = float(np.mean(np.abs(all_rhos) >= abs(rho)))
            spearman_rows.append({
                'contrast': name, 'topology': topo, 'n_cells': n,
                'spearman_r': rho, 'p_value_scipy_asymptotic': p_s, 'p_value_permutation_two_sided': p_perm,
            })
    pd.DataFrame(spearman_rows).to_csv(OUT_DIR/'FAIR_scaling_spearman_recomputed.csv', index=False)
    print(f"  Wrote {OUT_DIR/'FAIR_scaling_spearman_recomputed.csv'}")

    # ------- 6. Calibrated bootstrap p-proxy for primary contrasts --------
    print("\n[6] Calibrated p-proxy (centered null, 1/(B+1)) for primary contrasts...")
    pcal_rows = []
    for topo, N in cells:
        cell_key = f"{topo}_N{N}"
        for name, kind, margin, cfg_a, cfg_b in CONTRASTS:
            a, b = pair_rho_vectors(topo, N, cfg_a, cfg_b, 'rho')
            if len(a) == 0: continue
            res = paired_bootstrap_delta(a, b, cell_key=cell_key, name=name, B=B)
            if kind == 'superiority':
                p = p_centered(res['boot_deltas'], res['delta_obs'], 'superiority', None, B)
            elif kind == 'non_inferiority_upper':
                p = p_centered(res['boot_deltas'], res['delta_obs'], 'non_inferiority_upper', margin, B)
            elif kind == 'non_inferiority_lower':
                p = p_centered(res['boot_deltas'], res['delta_obs'], 'non_inferiority_lower', margin, B)
            else:
                p_u = p_centered(res['boot_deltas'], res['delta_obs'], 'non_inferiority_upper', margin, B)
                p_l = p_centered(res['boot_deltas'], res['delta_obs'], 'non_inferiority_lower', margin, B)
                p = max(p_u, p_l)
            pcal_rows.append({
                'name': name, 'topology': topo, 'N': N,
                'kind': kind, 'margin': margin,
                'delta_obs': res['delta_obs'], 'ci_lower_95': res['ci_lower_95'], 'ci_upper_95': res['ci_upper_95'],
                'p_proxy_centered_1_over_Bp1': p,
            })
    pd.DataFrame(pcal_rows).to_csv(OUT_DIR/'FAIR_calibrated_pproxy.csv', index=False)
    print(f"  Wrote {OUT_DIR/'FAIR_calibrated_pproxy.csv'}")

    # ------- 7. Strict IUT check (upper_95 < margin) --------
    print("\n[7] Strict IUT < margin for Delta_5...")
    iut = pd.DataFrame(pcal_rows)
    iut_d5 = iut[iut['name']=='Delta_5'].copy()
    iut_d5['strict_lt'] = iut_d5['ci_upper_95'] < 0.003
    iut_d5['nonstrict_le'] = iut_d5['ci_upper_95'] <= 0.003
    print(iut_d5[['topology','N','delta_obs','ci_upper_95','strict_lt','nonstrict_le']].to_string(index=False))
    strict_result = {
        'procedure': 'Intersection-Union Test with STRICT upper_95 < margin (per v1.2)',
        'margin': 0.003,
        'strict_all_cells_pass': bool(iut_d5['strict_lt'].all()),
        'nonstrict_all_cells_pass': bool(iut_d5['nonstrict_le'].all()),
        'per_cell': iut_d5[['topology','N','delta_obs','ci_upper_95','strict_lt','nonstrict_le']]
                    .to_dict('records'),
    }
    with open(OUT_DIR/'FAIR_global_H5_IUT_strict.json','w') as f:
        json.dump(strict_result, f, indent=2, ensure_ascii=False, default=str)
    print(f"  Wrote {OUT_DIR/'FAIR_global_H5_IUT_strict.json'}")

if __name__ == '__main__':
    main()
