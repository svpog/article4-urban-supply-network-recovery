# Patch v4.10.2 - short correction note (follows v4.10.1)

**Status:** short correction note, not a new report.
**Scope:** Section A fixes from independent audit 2026-12-07.
**Supersedes:** scientific wording and secondary interpretations in v10.1 for the items below.
**Primary protocol v1.2 (`ab17afb`), raw data, margins, hypotheses, sample size - unchanged.**

## Fixed items

A1. I1 is at K=3 (not K=1); M1-M5 mapping corrected (see v10.2 note §A1).
A2. Strict IUT uses `one_sided_upper_95pct` (not two-sided `ci_upper_95`); verdict unchanged.
A3. H3/H4 TOST reported with 90% two-sided CI + "equivalence_not_confirmed" wording.
A4. Calibrated boundary-centered p-proxy is explicitly sensitivity; no FWER claim.
A5. "All architectures CVaR > 0.95" retracted; only K=3 archs satisfy throughout grid.
A6. Δ_5 ≠ −Δ_4 (different contrasts).
A7. ES and pessimistic Δ_5 contrasts documented with paired-bootstrap CI.
A8. Metadata updated with separate scenario and bootstrap seed policies.
A9. Exploratory: early CVaR no Q(0), upper-tail cumulative loss (T+1)Δ, Jaccard overlap.
A10. Figure 6 redesigned as two panels.

## Full narrative

See `docs/FAIR_correction_note_v10_2.md`.

## Artifacts added in v10.2

- `results/aggregated/article4/FAIR_global_H5_IUT_onesided_v10_2.json`
- `results/aggregated/article4/FAIR_TOST_90ci_H3_H4.csv`
- `results/aggregated/article4/FAIR_Delta5_sensitivity_paired_CI_v10_2.csv`
- `results/aggregated/article4/FAIR_early_cvar_no_Q0_v10_2.csv`
- `results/aggregated/article4/FAIR_uppertail_cumloss_contrasts_v10_2.csv`
- `results/aggregated/article4/FAIR_worst10_jaccard_v10_2.csv`
- `results/aggregated/article4/FAIR_reproducibility_v10_2.json`
- `results/figures/article4/FAIR_fig6_decomposition_v10_2_{uk,en}.{png,pdf}`

Погорєлов С.В. / Яновський О.В. / НТУ "ХПІ" / 2026-12-07
