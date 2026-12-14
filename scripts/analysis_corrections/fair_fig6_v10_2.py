"""Figure 6 v10.2 - two-panel architecture decomposition.
Top: parallel repair gain (dominant effect); Bottom: zoomed small arch contrasts.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd, numpy as np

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


decomp = pd.read_csv(f'{_AGG}/FAIR_architecture_decomposition.csv')

LANG = {
    'uk': {
        'f6_title': 'FAIR рис. 6 (v10.2): Архітектурна декомпозиція (дві панелі)',
        'panel1': 'Домінуючий ефект: parallel repair gain (C3-static − C1)',
        'panel2': 'Малі архітектурні контрасти (увеличено)',
        'xlabel': 'N (вузли)',
        'ylabel1': 'Δ CVaR₀.₁₀',
        'ylabel2': 'Δ CVaR₀.₁₀ (zoom)',
        'topology': {'dense': 'щільна', 'hierarchical': 'ієрархічна'},
    },
    'en': {
        'f6_title': 'FAIR fig. 6 (v10.2): Architecture decomposition (two panels)',
        'panel1': 'Dominant effect: parallel repair gain (C3-static − C1)',
        'panel2': 'Small architecture contrasts (zoomed)',
        'xlabel': 'N (nodes)',
        'ylabel1': 'Δ CVaR₀.₁₀',
        'ylabel2': 'Δ CVaR₀.₁₀ (zoomed)',
        'topology': {'dense': 'dense', 'hierarchical': 'hierarchical'},
    },
}

EFFECT_COLORS = {
    'parallel_repair_gain':        '#4682B4',
    'virtual_update_contrast':     '#DC143C',
    'composite_implementation':    '#9370DB',
    'information_restriction':     '#2E8B57',
    'equal_capacity_arch_cost':    '#D2691E',
}

def savefig(fig, base):
    for ext in ('.png', '.pdf'):
        fig.savefig(f'{_OUT}/{base}{ext}', bbox_inches='tight')
    plt.close(fig)


def fig6_twopanel(lang):
    L = LANG[lang]
    fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharex='col')
    # columns: hierarchical, dense
    for col, topo in enumerate(['hierarchical', 'dense']):
        sub_topo = decomp[decomp['topology'] == topo]
        # Top row: parallel repair only (large scale)
        ax_top = axes[0, col]
        pr = sub_topo[sub_topo['effect'] == 'parallel_repair_gain'].sort_values('N')
        ax_top.errorbar(pr['N'], pr['delta_obs'],
                        yerr=[pr['delta_obs']-pr['ci_lower_95'], pr['ci_upper_95']-pr['delta_obs']],
                        fmt='o-', color='#4682B4', capsize=3, markersize=8, linewidth=2,
                        label='parallel repair (C3-s − C1)')
        ax_top.axhline(0, color='black', linewidth=0.5)
        ax_top.set_ylabel(L['ylabel1'])
        ax_top.set_title(f"{L['topology'][topo]}: {L['panel1']}", fontsize=10)
        ax_top.grid(alpha=0.3)
        ax_top.legend(fontsize=9, loc='upper left')

        # Bottom row: small arch contrasts, zoomed
        ax_bot = axes[1, col]
        small_effects = ['virtual_update_contrast', 'composite_implementation',
                         'information_restriction', 'equal_capacity_arch_cost']
        for eff in small_effects:
            s = sub_topo[sub_topo['effect'] == eff].sort_values('N')
            ax_bot.errorbar(s['N'], s['delta_obs'],
                            yerr=[s['delta_obs']-s['ci_lower_95'], s['ci_upper_95']-s['delta_obs']],
                            fmt='o-', color=EFFECT_COLORS[eff], capsize=3, markersize=6,
                            linewidth=1.3, label=eff.replace('_', ' '))
        ax_bot.axhline(0, color='black', linewidth=0.5)
        ax_bot.axhline(0.003, color='red', linestyle=':', linewidth=0.8, alpha=0.6,
                        label='Δ_5 margin +0.003')
        ax_bot.set_xlabel(L['xlabel'])
        ax_bot.set_ylabel(L['ylabel2'])
        ax_bot.set_title(f"{L['topology'][topo]}: {L['panel2']}", fontsize=10)
        ax_bot.grid(alpha=0.3)
        ax_bot.legend(fontsize=8, loc='upper left')

    fig.suptitle(L['f6_title'], fontsize=12, y=1.00)
    savefig(fig, f'FAIR_fig6_decomposition_v10_2_{lang}')


for lang in ('uk', 'en'):
    fig6_twopanel(lang)
    print(f'{lang}: fig6 v10_2 PNG+PDF written')

import os
for f in sorted(os.listdir(_OUT)):
    if 'fig6_decomposition_v10_2' in f:
        print(f'  {f}: {os.path.getsize(_OUT+"/"+f)} bytes')
