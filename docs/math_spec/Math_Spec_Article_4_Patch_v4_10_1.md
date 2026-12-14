# Patch v4.10.1 - FAIR v1.2 production results correction

**Status:** correction patch (supersedes Patch v4.10 textual claims; actual computations in v1.2 remain valid).
**Scope:** fixes to Δ6/Δ7 definitions, 64/6 pass-fail counts, Δ3 hier N=30 numerics, margin "0.3 pp" not "3 pp", pessimistic fill 1/(T+1), B=2000, Fig 3 CVaR columns, I1/M-series descriptions, recovery scope, scientific wording.
**Protocol commit:** `ab17afb` (v1.2) - unchanged.
**Correction run:** 2026-12-07.
**Primary endpoint, hypotheses, margins, sample size** - unchanged.
**Raw data** - unchanged; production series not rerun.

---

## 1. Hypothesis definitions (corrected textual statements)

Primary FAIR_contrasts.csv remains authoritative. Previous Patch v4.10 mis-labeled:

| Contrast | Correct definition |
|---|---|
| Δ_1 | C3-static - C1 |
| Δ_2 | C3-greedy - C3-static |
| Δ_3 | G3 - C3-static |
| Δ_4 | G3 - L3 |
| Δ_5 | C3-greedy - L3 |
| **Δ_6** | **L3 - C1** (not "L3 - L1") |
| **Δ_7** | **L3 - L1** (not "C3-greedy - L1") |

## 2. Hypothesis outcomes (corrected counts)

Actual pass/fail across all 70 contrasts × 10 cells (both unadjusted and Holm-adjusted; verdicts coincide):

| Contrast | Passed (unadj.) | Passed (Holm) |
|---|---|---|
| Δ_1 (sup) | 10/10 | 10/10 |
| Δ_2 (NI_lower 0.002) | 10/10 | 10/10 |
| Δ_3 (TOST 0.002) | 9/10 (fails hier N=30) | 9/10 |
| Δ_4 (TOST 0.002) | 7/10 (fails hier N=30, 160, 200) | 7/10 |
| Δ_5 (NI_upper 0.003) | 8/10 (fails hier N=160, 200) | 8/10 |
| Δ_6 (sup) | 10/10 | 10/10 |
| Δ_7 (sup) | 10/10 | 10/10 |
| **Total** | **64/70** | **64/70** |

## 3. Δ_3 hier N=30 (corrected from CSV)

Delta_obs = **-0.001485**; 95% paired-bootstrap percentile CI = **[-0.002579, -0.000547]**; verdict = `non_equivalent` (TOST rejects iff lower CI > -margin AND upper CI < +margin; here lower CI = -0.00258 < -margin = -0.002).

## 4. Margin unit

Margin 0.003 corresponds to **0.3 percentage points**, not "3 pp".

## 5. Pessimistic augmentation

For Q(0)=1, pessimistic fill equals **1/(T+1)**, not 1/T. The `pess_1_over_T` column in `FAIR_descriptive_statistics.csv` is one sensitivity variant; neither variant is a mathematical lower bound on conditional CVaR.

## 6. Bootstrap B

B = **2000**, as per `config/series_FAIR.yaml` and `src/analysis/fair_analysis.py`. Previous metadata stating B=10000 was incorrect.

## 7. Figure 3

Figure 3 "Early resilience" axis labeled CVaR; previous rendering used median columns. Corrected plot uses `rho_T{5,10,20}_cvar010`. Regenerated as `FAIR_fig3_early_resilience_v10_1_{uk,en}.{png,pdf}`.

## 8. Reproducibility metadata

- Config SHA256: `a75d11ee62bc6013557a7b285f05e53a308f85f75ac0022f3e84c790f019e7f5`.
- Bootstrap B = 2000.
- Seed scheme: per-contrast SHA-256 of `cell_key + contrast_name`.
- Scenario_id-deterministic seeds in runner.
- Full metadata: `results/aggregated/article4/FAIR_reproducibility_v10_1.json`.

## 9. Supplementary artifacts added in v10.1

- `FAIR_early_cvar_contrasts.csv` (210 rows: 7 hypotheses × 10 cells × T in {5,10,20}; paired bootstrap CI)
- `FAIR_architecture_decomposition.csv` (60 rows: 6 effects × 10 cells; paired bootstrap CI)
- `FAIR_eta_retained_gain.csv` (10 rows: descriptive η; NOT preregistered hypothesis)
- `FAIR_post_disruption_contrasts.csv` (70 rows: Δ_post with identity ((T+1)/T)·Δ_code)
- `FAIR_scaling_spearman_recomputed.csv` (4 rows: Δ_4, Δ_5 × hier, dense, with exact permutation p-values)
- `FAIR_calibrated_pproxy.csv` (70 rows: 1/(B+1) convention with null centered at boundary)
- `FAIR_global_H5_IUT_strict.json` (strict upper_95 < margin check per v1.2)

Figures added: `FAIR_fig6_decomposition_v10_1_{uk,en}` (architecture waterfall); `FAIR_fig7_early_cvar_scaling_v10_1_{uk,en}` (early CVaR scaling across T).

## 10. Interpretation adjustments

- Statement "L3 scaling strictly monotonic" removed; monotone rank order (Spearman r = 1.0 for Δ_4) kept as a descriptive observation.
- "Coordination overhead" wording removed: communication costs are not modeled.
- I1 clarified: I1 studies visibility at K=1.
- M1-M5 clarified: they study visibility, K, coordination, scaling, PPO (M5 ceiling), not Q-learning/SARSA.
- "100% recovery" scoped to valid scenarios.
- H2 kept strictly as non-inferiority; no "guaranteed improvement" claim.
- Quantitative economic interpretations removed (no cost model).

## 11. Locked v1.2 verdicts remain

| Hypothesis | Verdict |
|---|---|
| Δ_1, Δ_2, Δ_6, Δ_7 | 10/10 confirmed |
| Δ_3 TOST | 9/10 confirmed (fails hier N=30 as composite contrast) |
| Δ_4 TOST | 7/10 confirmed |
| **Δ_5 NI_upper**, strict IUT | **insufficient evidence for NI globally** (hier N=160, 200) |

Погорєлов С.В. / Яновський О.В. / НТУ "ХПІ" / 2026-12-07

---

**Attribution:** work on protocol, code, analysis, and correction performed by Claude Opus 4.7 at Pohorielov's request; final corrections from independent audit by Yanovskyi on 2026-12-07.
