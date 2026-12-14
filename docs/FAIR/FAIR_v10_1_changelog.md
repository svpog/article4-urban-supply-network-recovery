# FAIR v10.1 changelog (corrections to v10.0)

**Date:** 2026-12-07  
**Scope:** text / numerics / figures / metadata; no re-run of production; no change to protocol v1.2 or primary artifacts.

## Critical (would mislead a reader)

1. **Fig 3 axis mislabeled as CVaR but plot used medians.** Columns `rho_T{5,10,20}_med` replaced with `rho_T{5,10,20}_cvar010`. New fig: `FAIR_fig3_early_resilience_v10_1_{uk,en}.{png,pdf}`.
2. **Hypothesis definitions in textual report flipped Δ_6/Δ_7:** actual CSV: Δ_6 = L3 − C1; Δ_7 = L3 − L1. Calculations were correct.
3. **Pass/fail counts wrong:** v10.0 said 54/16; actual 64/6 (both unadjusted and Holm-adjusted).
4. **Δ_3 hier N=30 numerics wrong:** v10.0 said +0.000127; actual −0.001485 with CI [−0.002579, −0.000547].
5. **Margin unit wrong:** v10.0 said "3 pp"; margin 0.003 is 0.3 pp.

## Mathematical/methodological

6. **Pessimistic fill:** Q(0)=1 so correct fill under pessimistic assumption is 1/(T+1), not 1/T. CSV column retains name for continuity; v10.1 doc clarifies.
7. **Bootstrap B:** v10.0 metadata said 10000; code and protocol use **2000**. Corrected.
8. **Δ_post interpretation:** v10.0 compared median-difference with CVaR-difference as if both were sensitivity; correct identity is `Δ_post = ((T+1)/T) · Δ_code`.
9. **Strict IUT:** v1.2 §3 specifies `upper_95 < margin` (strict); verdict unchanged under either convention.
10. **p_proxy zero:** v10.0 reported some `p_proxy = 0.0`; added `FAIR_calibrated_pproxy.csv` with 1/(B+1) convention and boundary-centered null.
11. **Spearman scaling:** added exact permutation p-values; removed "strictly monotonic" assertion.

## Scientific wording

12. "Coordination overhead > information benefit" (Δ_4 negative sign at N=30) removed: communication costs are not modeled.
13. "M1-M5 - Q-learning/SARSA" corrected: M1-M5 studied visibility, K, coordination, scaling, PPO ceiling (not Q-learning/SARSA).
14. "100% recovery" scope clarified: applies to valid scenarios (not disrupted-destroyed cases).
15. H2 stated as NI only; no "guaranteed improvement" implication.
16. Economic quantifications removed (no cost model).

## New supplementary artifacts

- `FAIR_early_cvar_contrasts.csv` (210 rows: 7 hypotheses × 10 cells × T in {5,10,20})
- `FAIR_architecture_decomposition.csv` (60 rows: 6 effects × 10 cells)
- `FAIR_eta_retained_gain.csv` (10 rows: descriptive η)
- `FAIR_post_disruption_contrasts.csv` (70 rows)
- `FAIR_scaling_spearman_recomputed.csv`
- `FAIR_calibrated_pproxy.csv`
- `FAIR_global_H5_IUT_strict.json`
- 7 bilingual figures in PNG + PDF (14 files × 2 = 28 new images)
- `FAIR_reproducibility_v10_1.json`

## Preserved from v10.0 (unchanged)

- `FAIR_descriptive_statistics.csv` (primary)
- `FAIR_contrasts.csv` (primary)
- `FAIR_early_resilience.csv` (adds `rho_T{5,10,20}_cvar010` columns)
- `FAIR_global_H5_IUT.json` (primary)
- Raw results CSV (12,000 rows)
- Protocol v1.2 (`docs/FAIR_Protocol_v1_2.md`, `claude/FAIR_Protocol_v1_2.md`)
- Previous `docs/Math_Spec_Article_4_Patch_v4_10.md` (kept as history)
- Previous `claude/FAIR_production_results.md` (kept as history)

## Blocked (unchanged)

- U1 series
- New RL training
- Public GitHub/Zenodo release
- Article rewrite

Погорєлов С.В. / Яновський О.В. / НТУ "ХПІ" / 2026-12-07
