
> **Figure sources policy:** every file listed below as an output path must exist in the package.
> If a figure is referenced in the paper but no reproducible source is shipped here, it is
> marked **(manuscript-only)**. We do NOT ship synthetic replacements for missing figures.

# Manuscript → artifact map

For every table and figure in the paper (and its Supplementary) this
file names the source data, the generating script and the output file.
Associations refer to the v0.10 manuscript. Historical associations are not a certification of a separately executed analysis.

## Main manuscript

| Loc. | Artefact | Source data | Script | Output file |
|------|---------|-------------|--------|-------------|
| §4 Table 1 | notation | — | — | manuscript only |
| §4 Table 2 | 6 architectures | `config/series_FAIR.yaml` | — | manuscript only |
| §4 Fig 1 | token coordination schema | — | — | manuscript-only authored figure (not auto-generated) |
| §5 Table 3 | design parameters FAIR + U1 | `config/series_FAIR.yaml`, `config/series_U1_public.yaml` | — | manuscript only |
| §5 Table 4 | U1 damage mechanisms | `config/series_U1_public.yaml` | `src/disruptions/urban_spatial.py`, `fixed_budget_node.py` | manuscript only |
| §5 Table 5 | H1–H7 criteria | — | `src/analysis/hypothesis_tests.py` | manuscript only |
| §6.1 Fig 2a | M2 K-scaling | `data/historical/M2/raw_results.csv` | `src/analysis/m2_analysis.py` + `src/visualization/` | manuscript-only (historical tables retained) |
| §6.1 Fig 2b | M3 coordination gains | `data/historical/M3/raw_results.csv` | `src/analysis/m3_analysis.py` | manuscript-only (historical tables retained) |
| §6.2 Table 6 | FAIR 60 arm-level CVaR | `data/FAIR/raw/raw_results.csv` | `src/analysis/fair_analysis.py` | `results/FAIR/aggregated/FAIR_descriptive_statistics.csv` |
| §6.3 Fig 3 | FAIR architecture contrasts | — | `src/analysis/fair_analysis.py` + `scripts/analysis_corrections/fair_v10_1_figures.py` | `figures/{en,uk}/FAIR/FAIR_fig1_cvar_per_cell_v10_1_*.{png,pdf}` |
| §6.3 Table 7 / Fig 4 | H5 primary (10 cells) | same raw | `fair_analysis.py` → bootstrap + one-sided bound | `FAIR_contrasts.csv` (filter `H=H5`), `FAIR_global_H5_IUT_onesided_v10_2.json`, `figures/{en,uk}/FAIR/FAIR_fig2_delta5_forest_v10_1_*.{png,pdf}` |
| §6.4 Table 8 | H1–H7 nominal + Holm | same raw | `fair_analysis.py` | `FAIR_contrasts.csv`, `FAIR_calibrated_pproxy.csv` |
| §6.4 Fig (not in §6.4; described) | sensitivity | same raw | `scripts/analysis_corrections/fair_v10_2_corrections.py` | `FAIR_Delta5_sensitivity_paired_CI_v10_2.csv` |
| §6.5 Fig 5a | early CVaR N=200 H | same raw | `fair_analysis.py` + `fair_v10_1_figures.py` | `figures/{en,uk}/FAIR/FAIR_fig3_early_resilience_v10_1_*.{png,pdf}` |
| §6.5 Fig 5b | Δ₅ by size × horizon | same raw | `fair_analysis.py` | `figures/{en,uk}/FAIR/FAIR_fig4_scaling_v10_1_*.{png,pdf}`, `FAIR_early_cvar_contrasts.csv` |
| §6.5 (text) | (T+1)Δ at N=200 | same raw | `fair_v10_2_corrections.py` | `FAIR_uppertail_cumloss_contrasts_v10_2.csv` |
| §6.5 (text) | without Q(0) | same raw | `fair_v10_2_corrections.py` | `FAIR_early_cvar_no_Q0_v10_2.csv` |
| §6.5 (text) | Jaccard overlap | same raw | `fair_v10_2_corrections.py` | `FAIR_worst10_jaccard_v10_2.csv` |
| §6.5 Fig in Supplementary | decomposition | same raw | `fair_fig6_v10_2.py` | `figures/{en,uk}/FAIR/FAIR_fig6_decomposition_v10_2_*.{png,pdf}` |
| §6.6 Table 9 | U1 arm CVaR (8 arms) | `data/U1/raw/raw_results.csv` | `src/analysis/u1_analysis.py` → descriptive | `results/U1/aggregated/v11_2_1/U1_descriptive_statistics_v11_2_1.csv` |
| §6.6 Table 10 | primary Γ (4 rows) | same raw | `scripts/u1_correction_v11_2_1/run_statistical_analysis_v11_2_1.py` | `U1_Gamma_contrasts_v11_2_1.csv` — byte-exact to canonical |
| §6.6 Fig 6 | Γ across 4 horizons | same raw | `scripts/u1_correction_v11_2_1/generate_figures_v11_2_1.py` | `figures/{en,uk}/U1/U1_fig1_gamma_forest_v11_2_1_*.{png,pdf}` |
| §6.6 (text) | Δ per regime | same raw | `run_statistical_analysis_v11_2_1.py` | `U1_Delta_per_regime_v11_2_1.csv` — byte-exact |
| §6.6 (text) | S_A per arm | same raw | `scripts/analysis_corrections/u1_v11_1_supplementary.py` | `U1_S_per_arch_v11_2_1.csv` — byte-exact |
| §6.6 (text) | Γ_overall | same raw | `u1_v11_1_supplementary.py` | `U1_Gamma_overall_v11_2_1.csv` — byte-exact |
| §6.6 (text) | Ω cross-cell | same raw | `u1_v11_1_supplementary.py` | `U1_Omega_cross_cell_v11_2_1.csv` — byte-exact |
| §6.6 (text) | (T+1)Γ | same raw | `u1_v11_1_supplementary.py` | `U1_uppertail_cumloss_Gamma_v11_2_1.csv` |
| §6.6 (text) | spatial diagnostics | same raw | `u1_analysis.py` | `U1_spatial_diagnostics_v11_2_1.csv` |
| §6.6 (text) | role damage | — | — (unchanged v11.2 diagnostic) | manuscript-only table; per-run `damaged_by_role` in U1 raw CSV |
| §6.6 (text) | heavy scenarios | — | — (none observed; unit-tested only) | `U1_heavy_scenarios_v11_2_1.csv` + `tests/test_u1_urban_disruption.py` |
| §7.1 η retained gain | same FAIR raw | `scripts/analysis_corrections/fair_v10_1_recompute.py` | `FAIR_eta_retained_gain.csv`, `FAIR_architecture_decomposition.csv` |

## Supplementary (Supplementary_v0_3_EN.docx, equivalent to v0.2)

| Table | Source | Script | Output file |
|-------|--------|--------|-------------|
| S1–S2 (design) | — | — | manuscript only |
| S3 (architectures) | `config/series_FAIR.yaml` | — | — |
| S4 (environment) | `manifest.json` | — | — |
| S5 (M0 RIG) | `data/historical/M0/` | `src/analysis/m0_analysis.py` | `results/historical/M0_RIG_curve.csv`, `M0_rstar.csv` |
| S6 (M1 strategies) | `data/historical/M1/` | `src/analysis/m1_analysis.py` | `M1_descriptive_statistics.csv`, `M1_parallelism_coordination_decomposition.csv` |
| S7 (M2 K-scaling) | `data/historical/M2/` | `src/analysis/m2_analysis.py` | `M2_K_scaling_metrics.csv` (= `M2_descriptive_statistics.csv`), `M2_saturation.csv`, `M2_AE_curve.csv` |
| S8 (M3 coord) | `data/historical/M3/` | `src/analysis/m3_analysis.py` | `M3_descriptive_statistics.csv`, `M3_mode_ranking.csv` |
| S9 (I1) | `data/historical/I1/` | `src/analysis/i1_analysis.py` | `I1_aggregated_results.csv`, `I1_IV_vs_CV.csv`, `I1_paired_wilcoxon.csv` |
| S10–S13 (70 contrasts H1–H4) | FAIR raw | `fair_analysis.py` | `FAIR_contrasts.csv`, `FAIR_TOST_90ci_H3_H4.csv` |
| S14 (60 CVaR) | FAIR raw | `fair_analysis.py` | `FAIR_descriptive_statistics.csv` |
| S15 (η retained gain) | FAIR raw | `fair_v10_1_recompute.py` | `FAIR_eta_retained_gain.csv`, `FAIR_architecture_decomposition.csv` |
| S16 (τ95 medians) | FAIR raw | `fair_analysis.py` | `FAIR_descriptive_statistics.csv` |
| S17 (L_T medians) | FAIR raw | `fair_analysis.py` | `FAIR_descriptive_statistics.csv` |
| S18–S20 (early horizons) | FAIR raw | `fair_analysis.py` | `FAIR_early_cvar_contrasts.csv`, `FAIR_early_resilience.csv` |
| S21 (Spearman) | FAIR raw | `fair_analysis.py` | `FAIR_scaling_spearman_recomputed.csv` |
| S22–S23 (H5 sensitivity) | FAIR raw | `fair_v10_2_corrections.py` | `FAIR_Delta5_sensitivity_paired_CI_v10_2.csv` |
| S24 (Q(0) renorm + L_T) | FAIR raw | `fair_v10_2_corrections.py` | `FAIR_early_cvar_no_Q0_v10_2.csv`, `FAIR_uppertail_cumloss_contrasts_v10_2.csv` |
| S25 (Jaccard) | FAIR raw | `fair_v10_2_corrections.py` | `FAIR_worst10_jaccard_v10_2.csv` |
| S26 (file inventory) | — | this file | — |
| S27 (U1 CVaR all T) | U1 v11.2.1 raw | `u1_analysis.py` | `U1_descriptive_statistics_v11_2_1.csv` |
| S28 (16 Γ contrasts) | U1 v11.2.1 raw | `run_statistical_analysis_v11_2_1.py` | `U1_Gamma_contrasts_v11_2_1.csv` |
| S29 (Δ per regime) | U1 v11.2.1 raw | `run_statistical_analysis_v11_2_1.py` | `U1_Delta_per_regime_v11_2_1.csv` |
| S30 (S_A) | U1 v11.2.1 raw | `u1_v11_1_supplementary.py` | `U1_S_per_arch_v11_2_1.csv` |
| S31 (Γ_overall) | U1 v11.2.1 raw | `u1_v11_1_supplementary.py` | `U1_Gamma_overall_v11_2_1.csv` |
| S32 (Ω cross-cell) | U1 v11.2.1 raw | `u1_v11_1_supplementary.py` | `U1_Omega_cross_cell_v11_2_1.csv` |
| S33 (spatial diagnostics) | U1 raw | `u1_analysis.py` | `U1_spatial_diagnostics_v11_2_1.csv` |
| S34 (role damage, unchanged v11.2) | U1 raw | — | manuscript-only table; per-run `damaged_by_role` retained |

## Supplementary figures

| Figure | File |
|--------|------|
| Fig S1 (radius diagnostic) | manuscript-only (historical tables retained) |
| Fig S2 (upper-tail cum. loss gap) | `figures/{en,uk}/FAIR/FAIR_fig6_decomposition_v10_2_*.{png,pdf}` (companion) |
| Fig S3 (Δ by regime) | `figures/{en,uk}/U1/U1_fig3_delta_by_regime_v11_2_1_*.{png,pdf}` |
| Fig S4 (S_A) | `figures/{en,uk}/U1/U1_fig5_S_per_arch_v11_2_1_*.{png,pdf}` |
| Fig S5 (Ω) | `figures/{en,uk}/U1/U1_fig6_omega_v11_2_1_*.{png,pdf}` |
| Fig S6 (descriptive) | `figures/{en,uk}/U1/U1_fig4_descriptive_v11_2_1_*.{png,pdf}` |
| Fig S7 ((T+1)Γ upper-tail loss) | `figures/{en,uk}/U1/U1_fig2_uppertail_cumloss_v11_2_1_*.{png,pdf}` |

## How to reproduce each row

Supported FAIR/U1 statistical outputs can be regenerated by the documented CLI commands (see
`REPRODUCIBILITY.md` for details):

- **U1 primary** (5 rows byte-exact): `python public_run.py reproduce --series U1`
- **U1 secondary + FAIR**: run the named script directly with its
  `--raw` and `--out` arguments.
- **Figures**: `python public_run.py figures` for U1 v11.2.1;
  `python scripts/analysis_corrections/fair_v10_1_figures.py` for FAIR.

Figures that embed a timestamp (PDF) are **not** byte-identical on
regeneration; their numerical content is.
