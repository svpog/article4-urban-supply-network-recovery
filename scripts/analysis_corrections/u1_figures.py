"""U1 figures: Γ forest plot per N, scaling, descriptive, urban graph samples."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import pandas as pd, numpy as np
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.network.base import Network
from src.disruptions.urban_spatial import UrbanSpatialDisruption

plt.rcParams.update({'font.size': 10, 'figure.dpi': 120,
                     'savefig.dpi': 150, 'figure.autolayout': True})

g = pd.read_csv('results/aggregated/article4/U1_Gamma_contrasts.csv')
d = pd.read_csv('results/aggregated/article4/U1_Delta_per_regime.csv')
desc = pd.read_csv('results/aggregated/article4/U1_descriptive_statistics.csv')
diag = pd.read_csv('results/aggregated/article4/U1_spatial_diagnostics.csv')

LANG = {
    'uk': {
        'f1_title': 'U1 рис. 1: Γ₄ і Γ₅ з 95% paired-bootstrap CI (стратифікований bootstrap)',
        'f2_title': 'U1 рис. 2: Масштабування Γ за горизонтами T',
        'f3_title': 'U1 рис. 3: Δ(D-random) vs Δ(D-spatial) по архітектурах і цільових горизонтах',
        'f4_title': 'U1 рис. 4: Дескриптивні CVaR₀.₁₀ резилентності за режимами',
        'f5_title': 'U1 рис. 5: Приклади urban графів і disruption footprint-ів',
        'xlabel_T': 'Горизонт T',
        'xlabel_N': 'N (вузли)',
        'ylabel_gamma': 'Γ = Δ(spatial) − Δ(random)',
        'ylabel_delta': 'Δ_CVaR₀.₁₀',
        'ylabel_cvar': 'CVaR₀.₁₀ резилентності ρ',
        'ref': 'FAIR reference 0.003 (тільки довідково)',
    },
    'en': {
        'f1_title': 'U1 fig. 1: Γ₄ and Γ₅ with 95% paired-bootstrap CI (stratified)',
        'f2_title': 'U1 fig. 2: Γ scaling across horizons T',
        'f3_title': 'U1 fig. 3: Δ(D-random) vs Δ(D-spatial) across architectures and horizons',
        'f4_title': 'U1 fig. 4: Descriptive CVaR₀.₁₀ of resilience by regime',
        'f5_title': 'U1 fig. 5: Sample urban graphs and disruption footprints',
        'xlabel_T': 'Horizon T',
        'xlabel_N': 'N (nodes)',
        'ylabel_gamma': 'Γ = Δ(spatial) − Δ(random)',
        'ylabel_delta': 'Δ_CVaR₀.₁₀',
        'ylabel_cvar': 'CVaR₀.₁₀ of resilience ρ',
        'ref': 'FAIR reference 0.003 (indicative only)',
    },
}

def savefig(fig, base):
    for ext in ('.png','.pdf'):
        fig.savefig(f'results/figures/article4/{base}{ext}', bbox_inches='tight')
    plt.close(fig)


def fig1_gamma_forest(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    for ax, N in zip(axes, [80, 160]):
        sub = g[g['N']==N].copy()
        sub = sub.sort_values(['contrast','horizon_T'])
        labels = [f"{r['contrast']} T={r['horizon_T']}" for _, r in sub.iterrows()]
        y = np.arange(len(sub))
        colors = ['#4682B4' if r['contrast']=='Gamma_4' else '#DC143C' for _, r in sub.iterrows()]
        for i, (_, r) in enumerate(sub.iterrows()):
            is_sig = (r['ci_lower_95'] > 0) or (r['ci_upper_95'] < 0)
            lw = 2.5 if is_sig else 1.5
            ax.plot([r['ci_lower_95'], r['ci_upper_95']], [i, i], color=colors[i], linewidth=lw, alpha=0.85)
            ax.plot(r['gamma_obs'], i, 'o', color=colors[i], markersize=8)
        ax.axvline(0, color='black', linewidth=0.6, alpha=0.6)
        ax.axvline(0.003, color='gray', linestyle=':', linewidth=0.8, label=L['ref'])
        ax.axvline(-0.003, color='gray', linestyle=':', linewidth=0.8)
        ax.set_yticks(y)
        ax.set_yticklabels(labels, fontsize=9)
        ax.set_xlabel(L['ylabel_gamma'])
        ax.set_title(f'N = {N}')
        ax.grid(alpha=0.3, axis='x')
        if N == 80:
            ax.legend(fontsize=8, loc='lower right')
    fig.suptitle(L['f1_title'], fontsize=11, y=1.02)
    savefig(fig, f'U1_fig1_gamma_forest_{lang}')


def fig2_gamma_scaling(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, N in zip(axes, [80, 160]):
        sub = g[g['N']==N]
        for name, color in [('Gamma_4','#4682B4'), ('Gamma_5','#DC143C')]:
            s = sub[sub['contrast']==name].sort_values('horizon_T')
            ax.errorbar(s['horizon_T'], s['gamma_obs'],
                       yerr=[s['gamma_obs']-s['ci_lower_95'], s['ci_upper_95']-s['gamma_obs']],
                       fmt='o-', color=color, capsize=3, linewidth=1.5, markersize=7, label=name)
        ax.axhline(0, color='black', linewidth=0.6)
        ax.set_xscale('log')
        ax.set_xlabel(L['xlabel_T'])
        ax.set_ylabel(L['ylabel_gamma'])
        ax.set_title(f'N = {N}')
        ax.grid(alpha=0.3)
        ax.legend(fontsize=9)
    fig.suptitle(L['f2_title'], fontsize=11, y=1.02)
    savefig(fig, f'U1_fig2_gamma_scaling_{lang}')


def fig3_delta_by_regime(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, N in zip(axes, [80, 160]):
        s = d[(d['N']==N) & (d['horizon_T']==100) & (d['contrast'].isin(['Delta_4','Delta_5']))]
        xs = []; ys_r = []; ys_s = []; labels = []
        for _, r in s.iterrows():
            key = f"{r['contrast']}  ({r['cfg_a']}−{r['cfg_b']})"
            if key not in labels:
                labels.append(key)
        idx_map = {k:i for i,k in enumerate(labels)}
        for _, r in s.iterrows():
            key = f"{r['contrast']}  ({r['cfg_a']}−{r['cfg_b']})"
            i = idx_map[key]
            if r['regime'] == 'D_random':
                ax.bar(i - 0.2, r['delta_obs'], width=0.4, color='#4682B4', label='D_random' if i==0 else None, edgecolor='black')
            else:
                ax.bar(i + 0.2, r['delta_obs'], width=0.4, color='#DC143C', label='D_spatial' if i==0 else None, edgecolor='black')
        ax.set_xticks(list(range(len(labels))))
        ax.set_xticklabels(labels, rotation=10, fontsize=9)
        ax.axhline(0, color='black', linewidth=0.6)
        ax.axhline(0.003, color='gray', linestyle=':', linewidth=0.8)
        ax.set_ylabel(L['ylabel_delta'])
        ax.set_title(f'N = {N}, T = 100')
        ax.grid(alpha=0.3, axis='y')
        if N == 80: ax.legend(fontsize=9, loc='upper left')
    fig.suptitle(L['f3_title'], fontsize=11, y=1.02)
    savefig(fig, f'U1_fig3_delta_by_regime_{lang}')


def fig4_descriptive(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    configs = ['C1','L3','G3','C3-greedy']
    for ax, N in zip(axes, [80, 160]):
        x = np.arange(len(configs))
        for i, regime in enumerate(('D_random','D_spatial')):
            vals = [desc[(desc['N']==N)&(desc['config']==c)&(desc['regime']==regime)]['rho_CVaR_conditional'].iloc[0] for c in configs]
            offset = -0.2 if regime=='D_random' else 0.2
            color = '#4682B4' if regime=='D_random' else '#DC143C'
            ax.bar(x + offset, vals, width=0.4, color=color, label=regime, edgecolor='black')
        ax.set_xticks(x)
        ax.set_xticklabels(configs)
        ax.set_ylabel(L['ylabel_cvar'])
        ax.set_title(f'N = {N}')
        ax.set_ylim(0.96, 1.0)
        ax.grid(alpha=0.3, axis='y')
        ax.legend(fontsize=9)
    fig.suptitle(L['f4_title'], fontsize=11, y=1.02)
    savefig(fig, f'U1_fig4_descriptive_{lang}')


def fig5_urban_samples(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(2, 4, figsize=(18, 9))
    for row, N in enumerate([80, 160]):
        net = Network.create('urban', N=N, seed=42)
        meta = net.graph.graph['urban']
        coords = meta['node_coords']
        for col, regime in enumerate(['random','cluster','arterial','district']):
            ax = axes[row, col]
            # Plot nodes colored by district
            colors_d = ['#4682B4','#DC143C','#2E8B57','#D2691E','#9370DB','#8B4513']
            for n in range(net.N):
                did = meta['district_id'][n]
                x, y = coords[n]
                marker = 'o'
                size = 25
                if meta['role'][n] == 'hub':
                    marker = '^'; size = 70
                elif meta['role'][n] == 'central_depot':
                    marker = '*'; size = 150
                ax.scatter(x, y, s=size, c=colors_d[did % len(colors_d)], marker=marker, edgecolor='black', linewidth=0.3, alpha=0.75)
            # Edges: arterials in red, intra in gray, reserve in green
            for (u, v), et in meta['edge_type'].items():
                if u > v: continue  # avoid double-draw
                x1, y1 = coords[u]; x2, y2 = coords[v]
                if et == 'arterial':
                    ax.plot([x1, x2], [y1, y2], 'r-', linewidth=1.5, alpha=0.75)
                elif et == 'reserve':
                    ax.plot([x1, x2], [y1, y2], 'g--', linewidth=0.5, alpha=0.4)
                else:
                    ax.plot([x1, x2], [y1, y2], color='gray', linewidth=0.3, alpha=0.3)
            # Apply disruption and highlight damaged nodes
            dis = UrbanSpatialDisruption(regime=regime).apply(net, seed=99)
            damaged = dis.disruption_metadata['damaged_nodes']
            for n in damaged:
                x, y = coords[n]
                ax.scatter(x, y, s=120, facecolors='none', edgecolors='red', linewidth=2)
            ax.set_title(f'N={N} regime={regime}', fontsize=9)
            ax.set_xlim(-0.05, 1.05); ax.set_ylim(-0.05, 1.05)
            ax.set_aspect('equal')
            ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle(L['f5_title'] + '\nhub=triangle, central depot=star, damaged=red circle; arterials=red, intra=gray, reserve=green dashed', fontsize=10, y=1.00)
    savefig(fig, f'U1_fig5_urban_samples_{lang}')


import os
os.makedirs('results/figures/article4', exist_ok=True)
for lang in ('uk', 'en'):
    fig1_gamma_forest(lang)
    fig2_gamma_scaling(lang)
    fig3_delta_by_regime(lang)
    fig4_descriptive(lang)
    fig5_urban_samples(lang)
    print(f'{lang}: 5 U1 figures PNG+PDF written')
for f in sorted(os.listdir('results/figures/article4')):
    if 'U1_fig' in f:
        print(f'  {f}: {os.path.getsize("results/figures/article4/"+f)} bytes')
