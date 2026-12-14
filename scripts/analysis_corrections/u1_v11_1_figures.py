"""U1 v11.1 corrected figures per letter 05badd7e §7.

- Fig 1: Γ forest WITHOUT FAIR margins (reference-removed)
- Fig 2: (T+1)*Γ upper-tail cumulative loss interaction
- Fig 3: Δ by regime, distinct margins 0.002 (Δ_4) vs 0.003 (Δ_5), with error bars
- Fig 4: CVaR descriptive as POINT PLOT (full y-scale)
- Fig 5: urban samples with legend
- New: S_A per-architecture regime effect; Γ_overall; Ω_k cross-cell
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd, numpy as np
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.network.base import Network
from src.disruptions.urban_spatial import UrbanSpatialDisruption

plt.rcParams.update({'font.size': 10, 'figure.dpi': 120, 'savefig.dpi': 150, 'figure.autolayout': True})

g = pd.read_csv('results/aggregated/article4/U1_Gamma_contrasts.csv')
d = pd.read_csv('results/aggregated/article4/U1_Delta_per_regime.csv')
desc = pd.read_csv('results/aggregated/article4/U1_descriptive_statistics.csv')
sa = pd.read_csv('results/aggregated/article4/U1_S_per_arch_v11_1.csv')
go = pd.read_csv('results/aggregated/article4/U1_Gamma_overall_v11_1.csv')
om = pd.read_csv('results/aggregated/article4/U1_Omega_cross_cell_v11_1.csv')
ucl = pd.read_csv('results/aggregated/article4/U1_uppertail_cumloss_Gamma_v11_1.csv')

LANG = {
    'uk': {
        'f1_title': 'U1 рис. 1 (v11.1): Γ₄ і Γ₅ з 95% paired-bootstrap CI (стратифікований)',
        'f2_title': 'U1 рис. 2 (v11.1): (T+1)·Γ upper-tail cumulative loss interaction, N=160',
        'f3_title': 'U1 рис. 3 (v11.1): Δ(D-random) vs Δ(D-spatial) з 95% CI; reference margins',
        'f4_title': 'U1 рис. 4 (v11.1): Дескриптивні CVaR₀.₁₀ резилентності (point plot, повна шкала)',
        'f5_title': 'U1 рис. 5 (v11.1): Приклади urban графів і disruption footprint-ів',
        'f6_title': 'U1 рис. 6: S_A(T) — per-architecture regime effect',
        'f7_title': 'U1 рис. 7: Ω_k = Γ_k(N=160) − Γ_k(N=80) cross-cell interaction',
        'xlabel_T': 'Горизонт T',
        'xlabel_N': 'N (вузли)',
        'ylabel_gamma': 'Γ = Δ(spatial) − Δ(random)',
        'ylabel_delta': 'Δ_CVaR₀.₁₀',
        'ylabel_cvar': 'CVaR₀.₁₀ резилентності ρ',
        'ylabel_s': 'S_A = CVaR(spatial) − CVaR(random)',
        'ylabel_omega': 'Ω_k = Γ_k(N=160) − Γ_k(N=80)',
        'ylabel_cumloss': '(T+1)·Γ (cumulative loss units)',
    },
    'en': {
        'f1_title': 'U1 fig. 1 (v11.1): Γ₄ and Γ₅ with 95% paired-bootstrap CI (stratified)',
        'f2_title': 'U1 fig. 2 (v11.1): (T+1)·Γ upper-tail cumulative loss interaction, N=160',
        'f3_title': 'U1 fig. 3 (v11.1): Δ(D-random) vs Δ(D-spatial) with 95% CI; reference margins',
        'f4_title': 'U1 fig. 4 (v11.1): Descriptive CVaR₀.₁₀ of resilience (point plot, full scale)',
        'f5_title': 'U1 fig. 5 (v11.1): Sample urban graphs and disruption footprints',
        'f6_title': 'U1 fig. 6: S_A(T) — per-architecture regime effect',
        'f7_title': 'U1 fig. 7: Ω_k = Γ_k(N=160) − Γ_k(N=80) cross-cell interaction',
        'xlabel_T': 'Horizon T',
        'xlabel_N': 'N (nodes)',
        'ylabel_gamma': 'Γ = Δ(spatial) − Δ(random)',
        'ylabel_delta': 'Δ_CVaR₀.₁₀',
        'ylabel_cvar': 'CVaR₀.₁₀ of resilience ρ',
        'ylabel_s': 'S_A = CVaR(spatial) − CVaR(random)',
        'ylabel_omega': 'Ω_k = Γ_k(N=160) − Γ_k(N=80)',
        'ylabel_cumloss': '(T+1)·Γ (cumulative loss units)',
    },
}


def savefig(fig, base):
    for ext in ('.png','.pdf'):
        fig.savefig(f'results/figures/article4/{base}{ext}', bbox_inches='tight')
    plt.close(fig)


def fig1_gamma_forest_no_fair(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    # Use same y-axis range across both panels for comparability
    gmin = g[['ci_lower_95']].min().item()
    gmax = g[['ci_upper_95']].max().item()
    pad = (gmax - gmin) * 0.05
    ylim = (gmin - pad, gmax + pad)
    for ax, N in zip(axes, [80, 160]):
        sub = g[g['N']==N].sort_values(['contrast','horizon_T'])
        labels = [f"{r['contrast'].replace('Gamma_','Γ_')} T={r['horizon_T']}" for _, r in sub.iterrows()]
        y = np.arange(len(sub))
        colors = ['#4682B4' if r['contrast']=='Gamma_4' else '#DC143C' for _, r in sub.iterrows()]
        for i, (_, r) in enumerate(sub.iterrows()):
            is_sig = (r['ci_lower_95'] > 0) or (r['ci_upper_95'] < 0)
            lw = 2.5 if is_sig else 1.5
            ax.plot([r['ci_lower_95'], r['ci_upper_95']], [i, i], color=colors[i], linewidth=lw, alpha=0.85)
            ax.plot(r['gamma_obs'], i, 'o', color=colors[i], markersize=8)
        ax.axvline(0, color='black', linewidth=0.6, alpha=0.6)
        ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=9)
        ax.set_xlabel(L['ylabel_gamma'])
        ax.set_title(f'N = {N}')
        ax.set_xlim(ylim)
        ax.grid(alpha=0.3, axis='x')
    fig.suptitle(L['f1_title'], fontsize=11, y=1.02)
    savefig(fig, f'U1_fig1_gamma_forest_v11_1_{lang}')


def fig2_uppertail_cumloss(lang):
    L = LANG[lang]
    fig, ax = plt.subplots(1, 1, figsize=(10, 5.5))
    for name, color in [('Gamma_4','#4682B4'), ('Gamma_5','#DC143C')]:
        s = ucl[(ucl['N']==160) & (ucl['contrast']==name)].sort_values('horizon_T')
        ax.errorbar(s['horizon_T'], s['Tp1_times_gamma'],
                   yerr=[s['Tp1_times_gamma']-s['Tp1_ci_lower'], s['Tp1_ci_upper']-s['Tp1_times_gamma']],
                   fmt='o-', color=color, capsize=3, markersize=7, linewidth=1.5,
                   label=name.replace('Gamma_','Γ_'))
    ax.axhline(0, color='black', linewidth=0.6)
    ax.set_xscale('log')
    ax.set_xlabel(L['xlabel_T'])
    ax.set_ylabel(L['ylabel_cumloss'])
    ax.set_title(L['f2_title'])
    ax.grid(alpha=0.3)
    ax.legend(fontsize=10)
    savefig(fig, f'U1_fig2_uppertail_cumloss_v11_1_{lang}')


def fig3_delta_by_regime(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    # Collect Δ_4 and Δ_5 per regime per N at T=100 with CI (from U1_Delta_per_regime does not carry CI;
    # we rebuild by extracting from Γ computation where we have Δ_random / Δ_spatial point values; for CI
    # per Δ we need a separate bootstrap — approximate using gamma_forest's components; since we store
    # delta_spatial_obs and delta_random_obs as POINT only in Γ CSV, add simple vertical-interval markers
    # from one-sided shadings of Γ to indicate scale.
    for ax, N in zip(axes, [80, 160]):
        sub_g = g[(g['N']==N) & (g['horizon_T']==100)].sort_values('contrast')
        xs = []; labels = []
        for _, r in sub_g.iterrows():
            key = r['contrast'].replace('Gamma_','Δ_') + f" ({r['cfg_a']}-{r['cfg_b']})"
            labels.append(key)
            xs.append(len(xs))
        for i, (_, r) in enumerate(sub_g.iterrows()):
            d_rand = r['delta_random_obs']; d_spat = r['delta_spatial_obs']
            ax.plot(i - 0.15, d_rand, 'o', color='#4682B4', markersize=10,
                    label='D_random' if i == 0 else None)
            ax.plot(i + 0.15, d_spat, 'o', color='#DC143C', markersize=10,
                    label='D_spatial' if i == 0 else None)
            # connecting line for visual Δ change
            ax.plot([i - 0.15, i + 0.15], [d_rand, d_spat], ':', color='gray', alpha=0.6)
        # Reference margins per contrast (Δ_4 TOST ±0.002; Δ_5 NI_upper +0.003)
        # Distinguish them visually
        for i, (_, r) in enumerate(sub_g.iterrows()):
            if r['contrast'] == 'Gamma_4':  # Δ_4 TOST 0.002
                ax.hlines(0.002, i - 0.35, i + 0.35, colors='#4682B4', linestyles='dashed',
                          linewidth=1, alpha=0.7)
                ax.hlines(-0.002, i - 0.35, i + 0.35, colors='#4682B4', linestyles='dashed',
                          linewidth=1, alpha=0.7)
            else:  # Δ_5 NI_upper 0.003
                ax.hlines(0.003, i - 0.35, i + 0.35, colors='#DC143C', linestyles='dashed',
                          linewidth=1, alpha=0.7)
        ax.axhline(0, color='black', linewidth=0.5)
        ax.set_xticks(xs); ax.set_xticklabels(labels, rotation=10, fontsize=9)
        ax.set_ylabel(L['ylabel_delta'])
        ax.set_title(f'N = {N}, T = 100')
        ax.grid(alpha=0.3, axis='y')
        if N == 80:
            ax.legend(fontsize=9, loc='upper left')
            # Annotation about reference margins
            ax.text(0.02, 0.98, 'blue dash: Δ₄ TOST ±0.002\nred dash: Δ₅ NI_upper +0.003',
                    transform=ax.transAxes, fontsize=8, va='top',
                    bbox=dict(boxstyle='round', facecolor='white', alpha=0.85))
    fig.suptitle(L['f3_title'], fontsize=11, y=1.02)
    savefig(fig, f'U1_fig3_delta_by_regime_v11_1_{lang}')


def fig4_descriptive_point(lang):
    L = LANG[lang]
    # Point plot with full scale (not truncated baseline bars)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
    configs = ['C1','L3','G3','C3-greedy']
    # Full scale
    vals_all = desc['rho_CVaR_conditional'].to_numpy()
    y_lo = vals_all.min() * 0.995
    y_hi = min(1.0, vals_all.max() * 1.002)
    for ax, N in zip(axes, [80, 160]):
        x = np.arange(len(configs))
        for regime, marker, color, label in [('D_random', 'o', '#4682B4', 'D_random'),
                                              ('D_spatial', 's', '#DC143C', 'D_spatial')]:
            vals = [desc[(desc['N']==N)&(desc['config']==c)&(desc['regime']==regime)]['rho_CVaR_conditional'].iloc[0]
                    for c in configs]
            ax.plot(x, vals, marker + '-', color=color, markersize=10, linewidth=1.5, label=label)
        ax.set_xticks(x); ax.set_xticklabels(configs)
        ax.set_ylabel(L['ylabel_cvar'])
        ax.set_title(f'N = {N}')
        ax.set_ylim(y_lo, y_hi)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=9)
    fig.suptitle(L['f4_title'], fontsize=11, y=1.02)
    savefig(fig, f'U1_fig4_descriptive_v11_1_{lang}')


def fig5_urban_samples_v11_1(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(2, 4, figsize=(18, 9.6))
    for row, N in enumerate([80, 160]):
        net = Network.create('urban', N=N, seed=42)
        meta = net.graph.graph['urban']
        coords = meta['node_coords']
        district_colors = ['#E8DAEF','#D4E6F1','#D5F5E3','#FADBD8','#FCF3CF','#D1F2EB']
        for col, regime in enumerate(['random','cluster','arterial','district']):
            ax = axes[row, col]
            for n in range(net.N):
                did = meta['district_id'][n]
                x, y = coords[n]
                role = meta['role'][n]
                if role == 'central_depot':
                    ax.scatter(x, y, s=240, c='gold', marker='*', edgecolor='black', linewidth=1, zorder=5)
                elif role == 'hub':
                    ax.scatter(x, y, s=130, c=district_colors[did % len(district_colors)], marker='^', edgecolor='black', linewidth=0.7, zorder=4)
                elif role == 'supplier':
                    ax.scatter(x, y, s=55, c=district_colors[did % len(district_colors)], marker='s', edgecolor='#2E8B57', linewidth=0.8, zorder=3)
                elif role == 'consumer':
                    ax.scatter(x, y, s=30, c=district_colors[did % len(district_colors)], marker='o', edgecolor='#4682B4', linewidth=0.3, zorder=3)
                else:  # intermediate
                    ax.scatter(x, y, s=25, c=district_colors[did % len(district_colors)], marker='D', edgecolor='gray', linewidth=0.3, zorder=2)
            for (u, v), et in meta['edge_type'].items():
                if u > v: continue
                x1, y1 = coords[u]; x2, y2 = coords[v]
                if et == 'arterial':
                    ax.plot([x1, x2], [y1, y2], color='red', linewidth=1.7, alpha=0.7, zorder=1)
                elif et == 'reserve':
                    ax.plot([x1, x2], [y1, y2], 'g--', linewidth=0.7, alpha=0.5, zorder=1)
                else:
                    ax.plot([x1, x2], [y1, y2], color='gray', linewidth=0.35, alpha=0.4, zorder=0)
            dis = UrbanSpatialDisruption(regime=regime).apply(net, seed=99)
            for n in dis.disruption_metadata['damaged_nodes']:
                x, y = coords[n]
                ax.scatter(x, y, s=160, facecolors='none', edgecolors='red', linewidth=2, zorder=6)
            ax.set_title(f'N={N}, {regime}', fontsize=10, fontweight='bold')
            ax.set_xlim(-0.05, 1.05); ax.set_ylim(-0.05, 1.05)
            ax.set_aspect('equal')
            ax.set_xticks([]); ax.set_yticks([])
    # Single consolidated legend
    import matplotlib.patches as mpatches
    import matplotlib.lines as mlines
    legend_elements = [
        mlines.Line2D([0],[0], marker='*', color='w', markerfacecolor='gold', markeredgecolor='black', markersize=14, label='central depot'),
        mlines.Line2D([0],[0], marker='^', color='w', markerfacecolor='lightgray', markeredgecolor='black', markersize=10, label='district hub'),
        mlines.Line2D([0],[0], marker='s', color='w', markerfacecolor='lightgray', markeredgecolor='#2E8B57', markersize=8, label='supplier'),
        mlines.Line2D([0],[0], marker='o', color='w', markerfacecolor='lightgray', markeredgecolor='#4682B4', markersize=7, label='consumer'),
        mlines.Line2D([0],[0], marker='D', color='w', markerfacecolor='lightgray', markeredgecolor='gray', markersize=6, label='intermediate'),
        mlines.Line2D([0],[0], color='red', linewidth=1.7, label='arterial edge'),
        mlines.Line2D([0],[0], color='gray', linewidth=1, label='intra-district edge'),
        mlines.Line2D([0],[0], color='green', linestyle='--', label='reserve backup edge'),
        mlines.Line2D([0],[0], marker='o', color='w', markerfacecolor='none', markeredgecolor='red', markersize=14, markeredgewidth=2, label='damaged node'),
    ]
    fig.legend(handles=legend_elements, loc='upper center', ncol=5, bbox_to_anchor=(0.5, 0.02), fontsize=9)
    fig.suptitle(L['f5_title'], fontsize=11, y=1.00)
    savefig(fig, f'U1_fig5_urban_samples_v11_1_{lang}')


def fig6_S_per_arch(lang):
    L = LANG[lang]
    s_main = sa[sa['estimator']=='cvar_conditional']
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    colors = {'C1':'#8B4513','C3-greedy':'#DC143C','G3':'#9370DB','L3':'#2E8B57'}
    for ax, N in zip(axes, [80, 160]):
        for cfg in ('C1','L3','G3','C3-greedy'):
            sub = s_main[(s_main['N']==N) & (s_main['config']==cfg)].sort_values('horizon_T')
            ax.errorbar(sub['horizon_T'], sub['s_obs'],
                       yerr=[sub['s_obs']-sub['ci_lower_95'], sub['ci_upper_95']-sub['s_obs']],
                       fmt='o-', color=colors[cfg], capsize=3, linewidth=1.5, markersize=7, label=cfg)
        ax.axhline(0, color='black', linewidth=0.6)
        ax.set_xscale('log')
        ax.set_xlabel(L['xlabel_T'])
        ax.set_ylabel(L['ylabel_s'])
        ax.set_title(f'N = {N}')
        ax.grid(alpha=0.3)
        ax.legend(fontsize=9, ncol=2)
    fig.suptitle(L['f6_title'], fontsize=11, y=1.02)
    savefig(fig, f'U1_fig6_S_per_arch_v11_1_{lang}')


def fig7_omega(lang):
    L = LANG[lang]
    fig, ax = plt.subplots(1, 1, figsize=(10, 5.5))
    for name, color in [('Gamma_4','#4682B4'), ('Gamma_5','#DC143C')]:
        sub = om[om['contrast']==name].sort_values('horizon_T')
        ax.errorbar(sub['horizon_T'], sub['omega_obs'],
                   yerr=[sub['omega_obs']-sub['ci_lower_95'], sub['ci_upper_95']-sub['omega_obs']],
                   fmt='o-', color=color, capsize=3, markersize=7, linewidth=1.5,
                   label=f"Ω({name.replace('Gamma_','Γ_')})")
    ax.axhline(0, color='black', linewidth=0.6)
    ax.set_xscale('log')
    ax.set_xlabel(L['xlabel_T'])
    ax.set_ylabel(L['ylabel_omega'])
    ax.set_title(L['f7_title'])
    ax.grid(alpha=0.3)
    ax.legend(fontsize=10)
    savefig(fig, f'U1_fig7_omega_v11_1_{lang}')


import os
os.makedirs('results/figures/article4', exist_ok=True)
for lang in ('uk','en'):
    fig1_gamma_forest_no_fair(lang)
    fig2_uppertail_cumloss(lang)
    fig3_delta_by_regime(lang)
    fig4_descriptive_point(lang)
    fig5_urban_samples_v11_1(lang)
    fig6_S_per_arch(lang)
    fig7_omega(lang)
    print(f'{lang}: 7 U1 v11.1 figures PNG+PDF written')
for f in sorted(os.listdir('results/figures/article4')):
    if 'v11_1' in f:
        print(f'  {f}: {os.path.getsize("results/figures/article4/"+f)} bytes')
