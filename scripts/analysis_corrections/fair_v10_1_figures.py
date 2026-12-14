"""Regenerate FAIR figures v10.1: bilingual (uk/en), PNG + PDF, directly from aggregates.

Corrections vs v1.0:
  Fig 3 -- now uses CVaR columns (rho_T{5,10,20}_cvar010, not medians).
  Fig 2 -- label CI type (2.5-97.5 percentile paired bootstrap); margin "0.3 pp".
  Fig 4 -- H4 TOST uses +/-margin; H5 NI_upper uses +margin only.
  Fig 5 -- labels say "median" explicitly.
  New Fig 6 -- architecture decomposition stacked bars.
  New Fig 7 -- early CVaR scaling (visibility & decentralization costs vs N).
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd, numpy as np, json

# --- CLI adapter (added by RC2 packaging) ---
import argparse as _argparse
import os as _os
def _parse_cli():
    _p = _argparse.ArgumentParser(add_help=False)
    _p.add_argument("--raw", default=None)
    _p.add_argument("--agg", default="results/aggregated/article4")
    _p.add_argument("--out", default="results/figures/article4")
    _a, _ = _p.parse_known_args()
    return _a
_cli_args = _parse_cli()
_AGG = _cli_args.agg
_OUT = _cli_args.out
_os.makedirs(_OUT, exist_ok=True)
# --- end CLI adapter ---


plt.rcParams.update({'font.size': 10, 'figure.dpi': 120,
                     'savefig.dpi': 150, 'figure.autolayout': True})

desc = pd.read_csv(f'{_AGG}/FAIR_descriptive_statistics.csv')
con = pd.read_csv(f'{_AGG}/FAIR_contrasts.csv')
early = pd.read_csv(f'{_AGG}/FAIR_early_resilience.csv')
early_con = pd.read_csv(f'{_AGG}/FAIR_early_cvar_contrasts.csv')
decomp = pd.read_csv(f'{_AGG}/FAIR_architecture_decomposition.csv')
iut = json.load(open(f'{_AGG}/FAIR_global_H5_IUT.json'))

CFG_ORDER = ['C1','L1','C3-static','G3','L3','C3-greedy']
CFG_COLOR = {'C1':'#8B4513','L1':'#D2691E','C3-static':'#4682B4',
             'G3':'#9370DB','L3':'#2E8B57','C3-greedy':'#DC143C'}

LANG = {
    'uk': {
        'f1_title': 'FAIR рис. 1: CVaR₀.₁₀ резилентності ρ_T=100, 6 архітектур × 10 клітинок',
        'f2_title': 'FAIR рис. 2: Основний контраст Δ₅ (equal-capacity decentralization cost)\n95% paired-bootstrap percentile CI (B=2000), margin 0.003 = 0.3 pp',
        'f3_title': 'FAIR рис. 3 (ВИПРАВЛЕНО): Рання CVaR₀.₁₀ резилентності ρ_T для T∈{5,10,20,100}',
        'f4_title': 'FAIR рис. 4: Масштабування Δ₄ (TOST ±margin) та Δ₅ (NI_upper +margin) за N',
        'f5_title': 'FAIR рис. 5: Медіана часу відновлення τ₉₅ та медіана кумулятивної втрати L_T',
        'f6_title': 'FAIR рис. 6: Архітектурна декомпозиція (K=1 → K=3 → децентралізація)',
        'f7_title': 'FAIR рис. 7: Рання CVaR — масштабування Δ₄ і Δ₅ за N у горизонтах T∈{5,10,20,100}',
        'xlabel_N': 'N (кількість вузлів)',
        'ylabel_rho': 'CVaR₀.₁₀ резилентності ρ',
        'ylabel_rhoT': 'CVaR₀.₁₀ ρ_T',
        'ylabel_delta': 'Δ (парна різниця CVaR)',
        'ylabel_tau': 'медіана τ₉₅',
        'ylabel_LT': 'медіана L_T',
        'topology': {'dense': 'щільна', 'hierarchical': 'ієрархічна'},
        'margin': 'межа',
        'ni_region': 'зона NI (Δ₅ ≤ 0.003)',
        'not_eval': 'Глобальний H5 IUT: insufficient evidence for NI\n(hier N=160, 200 — 95% upper CI перевищує 0.003)',
    },
    'en': {
        'f1_title': 'FAIR fig. 1: CVaR₀.₁₀ of resilience ρ_T=100 across 6 architectures × 10 cells',
        'f2_title': 'FAIR fig. 2: Primary contrast Δ₅ (equal-capacity decentralization cost)\n95% paired-bootstrap percentile CI (B=2000), margin 0.003 = 0.3 pp',
        'f3_title': 'FAIR fig. 3 (CORRECTED): Early CVaR₀.₁₀ of resilience ρ_T for T∈{5,10,20,100}',
        'f4_title': 'FAIR fig. 4: Scaling of Δ₄ (TOST ±margin) and Δ₅ (NI_upper +margin) vs N',
        'f5_title': 'FAIR fig. 5: Median recovery time τ₉₅ and median cumulative loss L_T',
        'f6_title': 'FAIR fig. 6: Architecture decomposition (K=1 → K=3 → decentralization)',
        'f7_title': 'FAIR fig. 7: Early CVaR -- scaling of Δ₄ and Δ₅ vs N across T∈{5,10,20,100}',
        'xlabel_N': 'N (nodes)',
        'ylabel_rho': 'CVaR₀.₁₀ of resilience ρ',
        'ylabel_rhoT': 'CVaR₀.₁₀ of ρ_T',
        'ylabel_delta': 'Δ (paired CVaR difference)',
        'ylabel_tau': 'median τ₉₅',
        'ylabel_LT': 'median L_T',
        'topology': {'dense': 'dense', 'hierarchical': 'hierarchical'},
        'margin': 'margin',
        'ni_region': 'NI region (Δ₅ ≤ 0.003)',
        'not_eval': 'Global H5 IUT: insufficient evidence for NI\n(hier N=160, 200 — 95% upper CI exceeds 0.003)',
    },
}

def savefig(fig, fname_base):
    for ext in ('.png', '.pdf'):
        fig.savefig(f'{_OUT}/{fname_base}{ext}', bbox_inches='tight')
    plt.close(fig)


def fig1_cvar_per_cell(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2), sharey=True)
    for ax, topo in zip(axes, ['hierarchical', 'dense']):
        sub = desc[desc['topology'] == topo].copy()
        Ns = sorted(sub['N'].unique())
        for cfg in CFG_ORDER:
            vals = [sub[(sub['N']==n) & (sub['config']==cfg)]['rho_CVaR_conditional'].iloc[0] for n in Ns]
            ax.plot(Ns, vals, '-o', label=cfg, color=CFG_COLOR[cfg], linewidth=1.8, markersize=6)
        ax.set_xlabel(L['xlabel_N'])
        ax.set_title(L['topology'][topo])
        ax.grid(alpha=0.3)
    axes[0].set_ylabel(L['ylabel_rho'])
    axes[0].legend(loc='lower left', fontsize=9, ncol=2)
    fig.suptitle(L['f1_title'], fontsize=11, y=1.02)
    savefig(fig, f'FAIR_fig1_cvar_per_cell_v10_1_{lang}')


def fig2_delta5_forest(lang):
    L = LANG[lang]
    fig, ax = plt.subplots(1, 1, figsize=(11, 6))
    d5 = con[con['name']=='Delta_5'].copy()
    d5 = d5.sort_values(['topology','N']).reset_index(drop=True)
    labels = [f"{t[:4]}_N{n}" for t, n in zip(d5['topology'], d5['N'])]
    y = np.arange(len(d5))
    colors = ['#2E8B57' if u < 0.003 else '#DC143C' for u in d5['ci_upper_95']]
    for i, row in d5.iterrows():
        ax.plot([row['ci_lower_95'], row['ci_upper_95']], [i, i], color=colors[i], linewidth=2)
        ax.plot(row['delta_obs'], i, 'o', color=colors[i], markersize=8)
    ax.axvline(0, color='black', linewidth=0.5, alpha=0.5)
    ax.axvline(0.003, color='red', linestyle='--', linewidth=1.2, label=L['margin']+' = 0.003 (0.3 pp)')
    ax.axvspan(-0.001, 0.003, color='lightgreen', alpha=0.15, label=L['ni_region'])
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel(L['ylabel_delta'])
    ax.legend(loc='lower right', fontsize=9)
    ax.set_title(L['f2_title'] + f'\n{L["not_eval"]}', fontsize=10)
    ax.grid(alpha=0.3, axis='x')
    savefig(fig, f'FAIR_fig2_delta5_forest_v10_1_{lang}')


def fig3_early_resilience(lang):
    """CORRECTED: use CVaR columns, not medians."""
    L = LANG[lang]
    fig, axes = plt.subplots(1, 4, figsize=(18, 4.5), sharey=False)
    cols = [('T=5', 'rho_T5_cvar010'),
            ('T=10', 'rho_T10_cvar010'),
            ('T=20', 'rho_T20_cvar010'),
            ('T=100', 'rho_CVaR_conditional')]  # descriptive
    for ax, (label, col) in zip(axes, cols):
        src = early if col.startswith('rho_T') else desc
        hs = src[src['topology']=='hierarchical']
        for cfg in CFG_ORDER:
            s = hs[hs['config']==cfg].sort_values('N')
            ax.plot(s['N'], s[col], '-o', label=cfg, color=CFG_COLOR[cfg],
                    linewidth=1.5, markersize=5)
        ax.set_title(label)
        ax.set_xlabel(L['xlabel_N'])
        ax.grid(alpha=0.3)
    axes[0].set_ylabel(L['ylabel_rhoT'])
    axes[0].legend(loc='lower left', fontsize=8, ncol=2)
    fig.suptitle(L['f3_title'] + ' — hierarchical', fontsize=11, y=1.02)
    savefig(fig, f'FAIR_fig3_early_resilience_v10_1_{lang}')


def fig4_scaling(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    d4 = con[con['name']=='Delta_4'].copy()
    d5 = con[con['name']=='Delta_5'].copy()
    # Left: Δ4 TOST +/- margin; right: Δ5 NI_upper + margin only
    for ax, d, name, kind in zip(axes, [d4, d5], ['Δ₄ (G3−L3)', 'Δ₅ (C3-greedy−L3)'], ['tost','ni_upper']):
        for topo, marker, color in [('hierarchical','o','#DC143C'), ('dense','s','#4682B4')]:
            s = d[d['topology']==topo].sort_values('N')
            ax.errorbar(s['N'], s['delta_obs'],
                       yerr=[s['delta_obs']-s['ci_lower_95'], s['ci_upper_95']-s['delta_obs']],
                       fmt=marker+'-', color=color, label=L['topology'][topo],
                       capsize=3, linewidth=1.5, markersize=7)
        ax.axhline(0, color='black', linewidth=0.5, alpha=0.5)
        if kind == 'tost':
            ax.axhline(0.002, color='red', linestyle='--', linewidth=1, label=f'{L["margin"]} = ±0.002 (TOST)')
            ax.axhline(-0.002, color='red', linestyle='--', linewidth=1)
        else:
            ax.axhline(0.003, color='red', linestyle='--', linewidth=1, label=f'{L["margin"]} = +0.003 (NI_upper)')
        ax.set_xlabel(L['xlabel_N'])
        ax.set_ylabel(L['ylabel_delta'])
        ax.set_title(name)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=9)
    fig.suptitle(L['f4_title'], fontsize=11, y=1.02)
    savefig(fig, f'FAIR_fig4_scaling_v10_1_{lang}')


def fig5_tau_LT(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for ax, metric, ylabel, source in zip(
            axes,
            ['tau_95_med', 'L_T_cumulative_loss_med'],
            [L['ylabel_tau'], L['ylabel_LT']],
            [early, desc]):
        hs = source[source['topology']=='hierarchical']
        for cfg in CFG_ORDER:
            s = hs[hs['config']==cfg].sort_values('N')
            ax.plot(s['N'], s[metric], '-o', label=cfg,
                    color=CFG_COLOR[cfg], linewidth=1.8, markersize=6)
        ax.set_xlabel(L['xlabel_N'])
        ax.set_ylabel(ylabel)
        ax.set_title('hierarchical' if lang=='en' else 'ієрархічна')
        ax.grid(alpha=0.3)
    axes[0].legend(loc='upper left', fontsize=8, ncol=2)
    fig.suptitle(L['f5_title'], fontsize=11, y=1.02)
    savefig(fig, f'FAIR_fig5_tau_LT_v10_1_{lang}')


def fig6_decomposition(lang):
    """Waterfall-style decomposition for hierarchical N=200 (biggest effects)."""
    L = LANG[lang]
    fig, ax = plt.subplots(1, 1, figsize=(13, 5))
    # Pick sequence: C1 -> C3-static -> C3-greedy -> G3 -> L3
    N_display = [30, 80, 120, 200]
    width = 0.18
    effects = [
        ('parallel_repair_gain', 'parallel repair (C3-s−C1)' if lang=='en' else 'parallel repair (C3-s−C1)', '#4682B4'),
        ('virtual_update_contrast', 'virtual update (C3-g−C3-s)' if lang=='en' else 'virtual update (C3-g−C3-s)', '#DC143C'),
        ('composite_implementation', 'G3−C3-s composite' if lang=='en' else 'G3−C3-s композит', '#9370DB'),
        ('information_restriction', 'L3−G3 info restr.' if lang=='en' else 'L3−G3 інф. обмеж.', '#2E8B57'),
        ('equal_capacity_arch_cost', 'C3-g−L3 arch cost' if lang=='en' else 'C3-g−L3 вартість', '#D2691E'),
    ]
    for i, (eff, elabel, color) in enumerate(effects):
        xs = []
        ys = []
        yerrs_lo = []
        yerrs_hi = []
        for N in N_display:
            row = decomp[(decomp['topology']=='hierarchical') & (decomp['N']==N) & (decomp['effect']==eff)]
            if row.empty: continue
            row = row.iloc[0]
            xs.append(N + (i-2)*width*30)
            ys.append(row['delta_obs'])
            yerrs_lo.append(row['delta_obs'] - row['ci_lower_95'])
            yerrs_hi.append(row['ci_upper_95'] - row['delta_obs'])
        ax.errorbar(xs, ys, yerr=[yerrs_lo, yerrs_hi], fmt='o-', label=elabel,
                    color=color, capsize=3, markersize=7, linewidth=1.5)
    ax.axhline(0, color='black', linewidth=0.5)
    ax.set_xlabel(L['xlabel_N'])
    ax.set_ylabel(L['ylabel_delta'])
    ax.set_xticks(N_display)
    ax.set_title(L['f6_title'] + ' — hierarchical', fontsize=11)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc='upper left', ncol=2)
    savefig(fig, f'FAIR_fig6_decomposition_v10_1_{lang}')


def fig7_early_scaling(lang):
    """Early CVaR scaling: Δ4 and Δ5 vs N for each horizon T."""
    L = LANG[lang]
    fig, axes = plt.subplots(2, 4, figsize=(18, 8), sharex=True)
    for col, T in enumerate([5, 10, 20, 100]):
        if T == 100:
            # use primary CSV
            d4 = con[con['name']=='Delta_4'].copy()
            d5 = con[con['name']=='Delta_5'].copy()
            d4.rename(columns={'ci_lower_95':'ci_lower_95_T','ci_upper_95':'ci_upper_95_T','delta_obs':'delta_obs_T'}, inplace=True)
            d5.rename(columns={'ci_lower_95':'ci_lower_95_T','ci_upper_95':'ci_upper_95_T','delta_obs':'delta_obs_T'}, inplace=True)
        else:
            d4 = early_con[(early_con['name']=='Delta_4') & (early_con['horizon_T']==T)]
            d5 = early_con[(early_con['name']=='Delta_5') & (early_con['horizon_T']==T)]
        for row, (d, name) in enumerate(zip([d4, d5], ['Δ₄ (G3−L3)', 'Δ₅ (C3-g−L3)'])):
            ax = axes[row, col]
            for topo, marker, color in [('hierarchical','o','#DC143C'), ('dense','s','#4682B4')]:
                s = d[d['topology']==topo].sort_values('N')
                if s.empty: continue
                ax.errorbar(s['N'], s['delta_obs_T'],
                           yerr=[s['delta_obs_T']-s['ci_lower_95_T'], s['ci_upper_95_T']-s['delta_obs_T']],
                           fmt=marker+'-', color=color, label=L['topology'][topo] if col==0 else None,
                           capsize=2.5, linewidth=1.2, markersize=5)
            ax.axhline(0, color='black', linewidth=0.3)
            ax.set_title(f'{name}  T={T}', fontsize=9)
            if row==1: ax.set_xlabel(L['xlabel_N'], fontsize=9)
            if col==0: ax.set_ylabel(L['ylabel_delta'], fontsize=9)
            ax.grid(alpha=0.3)
    axes[0,0].legend(fontsize=8, loc='upper left')
    fig.suptitle(L['f7_title'], fontsize=11, y=1.00)
    savefig(fig, f'FAIR_fig7_early_cvar_scaling_v10_1_{lang}')


import os
os.makedirs(_OUT, exist_ok=True)

for lang in ('uk','en'):
    fig1_cvar_per_cell(lang)
    fig2_delta5_forest(lang)
    fig3_early_resilience(lang)
    fig4_scaling(lang)
    fig5_tau_LT(lang)
    fig6_decomposition(lang)
    fig7_early_scaling(lang)
    print(f'{lang}: 7 figures PNG+PDF written')

for f in sorted(os.listdir(_OUT)):
    if 'v10_1' in f:
        print(f'  {f}: {os.path.getsize(_OUT+"/"+f)} bytes')
