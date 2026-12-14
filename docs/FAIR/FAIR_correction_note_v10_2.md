# FAIR correction note v10.2 (short)

**Status:** short correction note, not a new full report.
**Scope:** Section A fixes from independent audit 2026-12-07; no new simulations;
primary protocol v1.2 (`ab17afb`), raw data, margins, hypotheses, sample size
unchanged.
**Supersedes:** scientific wording and secondary interpretations in v10.1 for the
items below; all v10.1 primary verdicts **stand unchanged**.
**Correction commit:** _added after this note is committed on `article4/fair`._

---

## A1. I1 and M-series actual study factors (fixed from configs)

Verified directly from `config/series_I1.yaml` and `config/series_M{1..5}.yaml`.

- **I1:** `K_agents: 3, agent_strategy: coord_greedy, varying r_visibility: [2, null]`.
  Information value is measured at **K=3**, not K=1. Prior wording in v10.0 / v10.1
  that described I1 at K=1 is retracted. FAIR Δ_4 extends I1 across network scale
  within the same K=3 regime.
- **M-series actual factors:**
  - M1 — parallel repair / K-agent baseline
  - M2 — multi-agent K-scaling: BCG and AE saturation points (not generic "coordination")
  - M3 — coordination mechanism comparison (token vs other), base `local_greedy` (not "scaling")
  - M4 — scaling: decentralization cost vs flow_greedy gain, varying N (not "visibility")
  - M5 — PPO ceiling check vs informed-greedy oracle (not Q-learning or SARSA)

## A2. Strict IUT uses ORIGINAL one-sided 95% upper bound

Primary H5 IUT verdict uses `one_sided_upper_95pct` column from
`FAIR_contrasts.csv`, with strict inequality `upper < margin`. The v10.1
`FAIR_global_H5_IUT_strict.json` used `ci_upper_95` (two-sided 97.5th percentile),
which is more conservative but not the specification. The correct file is
`FAIR_global_H5_IUT_onesided_v10_2.json`. Verdict unchanged:
**insufficient_evidence_for_NI_globally** — hier N=160 (one-sided upper = +0.00414)
and N=200 (one-sided upper = +0.00515) exceed margin 0.003.

## A3. H3/H4: TOST 90% two-sided CI + "equivalence_not_confirmed" wording

- 90% two-sided CI = `[one_sided_lower_5pct, one_sided_upper_95pct]`
  (two one-sided tests at α=0.05 each).
- Equivalence confirmed iff 90% CI entirely inside `[-margin, +margin]`.
- If not, use **"equivalence_not_confirmed"**, not "non_equivalent"
  (we did not prove non-equivalence).

Per-cell outcomes with 90% CI are now in `FAIR_TOST_90ci_H3_H4.csv`. Notable cells:

| Contrast | Cell | 90% CI | Verdict |
|---|---|---|---|
| Δ_3 | hier N=30 | [-0.00240, -0.00065] | equivalence_not_confirmed |
| Δ_4 | hier N=30 | [-0.00287, -0.00094] | equivalence_not_confirmed |
| Δ_4 | hier N=160 | [+0.00118, +0.00338] | equivalence_not_confirmed |
| Δ_4 | hier N=200 | [+0.00193, +0.00460] | equivalence_not_confirmed |

All other cells of Δ_3 and Δ_4 confirm equivalence.

## A4. Calibrated boundary-centered p-proxy is **sensitivity**

The 1/(B+1) convention with null centered at boundary (as implemented in
`FAIR_calibrated_pproxy.csv`) is a **sensitivity** analysis. Neither centering
nor the 1/(B+1) convention guarantees calibration of a nominal p-value, and
neither guarantees FWER control. The coincidence of Holm-adjusted and
unadjusted verdicts across all 70 contrasts is consistency evidence, not a
proof of FWER control.

## A5. "All architectures ρ_CVaR > 0.95" retracted

Only K=3 architectures satisfy ρ_CVaR > 0.95 across the whole grid. K=1
architectures drop below 0.95 at hier N ≥ 120:

| Cell | C1 | L1 |
|---|---|---|
| hier N=120 | 0.9274 | 0.9236 |
| hier N=160 | 0.9115 | 0.9022 |
| hier N=200 | 0.8966 | 0.8849 |

Prior report wording generalised across all archs and is corrected.

## A6. Δ_5 ≠ −Δ_4

Δ_4 = G3 − L3; Δ_5 = C3-greedy − L3. These are different contrasts (shared
subtractand L3; first config differs). Δ_5 + Δ_4 ≠ 0 in general. The incorrect
identity Δ_5 = −Δ_4 that appeared in the v10.1 report §8 decomposition note is
retracted. The correct statement is:

> `equal_capacity_arch_cost = C3-greedy − L3 = Δ_5` (that identity alone, no
> relation to −Δ_4).

## A7. ES and pessimistic Δ_5 contrasts with paired-bootstrap CI

`FAIR_Delta5_sensitivity_paired_CI_v10_2.csv` reports, per cell:
Δ, 95% two-sided CI, and 95% one-sided upper bound for four variants
(conditional A, ES variant B, pessimistic with fill 0, pessimistic with fill
1/(T+1)). Hier N=200 highlight:

| Variant | Δ | 95% two-sided CI | One-sided upper 95% |
|---|---|---|---|
| conditional A | +0.00373 | [+0.00204, +0.00544] | +0.00510 |
| ES variant B | +0.00373 | [+0.00203, +0.00531] | +0.00513 |
| pess 0 | +0.00183 | [+0.00038, +0.00356] | +0.00330 |
| pess 1/(T+1) | +0.00183 | [+0.00034, +0.00362] | +0.00332 |

**Lower bound caveat.** A pessimistic fill lowers each architecture's
per-arm CVaR. It does not imply a lower bound on the **difference**
Δ_5 = CVaR(C3-greedy) − CVaR(L3): the sign and magnitude of the pessimistic
Δ depend on how the fill interacts with both arms and may be larger or
smaller than the conditional Δ. In this data set pessimistic fills **reduce**
|Δ_5| because both arms exclude the same scenarios.

## A8. Metadata

`FAIR_reproducibility_v10_2.json` is the authoritative metadata for the
corrected analysis. Correction commit will be added after this note is
committed.

**Seed policies are now separated and documented:**

- **Scenario generation**: scenario_id-deterministic seeds in the runner
  (`src/experiments/fair_runner.py`); same `pair_id` yields same network and
  disruption across arms within a cell.
- **Bootstrap**: per-contrast SHA-256 of `cell_key + contrast_name` via
  `cell_seed()` in `src/analysis/fair_analysis.py`; shared pair indices
  across the two arms within one bootstrap replicate.

## A9. Exploratory additions from raw trajectories (no new runs)

Added as supplementary CSVs (exploratory, not primary):

1. **Early CVaR without Q(0)=1** (`FAIR_early_cvar_no_Q0_v10_2.csv`):
   CVaR of `((T+1)·rho_T − 1)/T` across cells, configs, T ∈ {5,10,20,100}.
   Example — hier N=200, T=5, C3-greedy: standard CVaR = 0.6226, no-Q(0) CVaR = 0.5471 (Δ = −0.0755).
2. **Upper-tail cumulative loss contrasts**
   (`FAIR_uppertail_cumloss_contrasts_v10_2.csv`):
   `(T+1)·Δ_4(T)` and `(T+1)·Δ_5(T)` for T ∈ {5,10,20,100}. Example — hier
   N=200, Δ_5: (T+1)·Δ at T=5 = 0.5406, at T=100 = 0.3769.
3. **Jaccard overlap of worst-10% scenarios across horizons**
   (`FAIR_worst10_jaccard_v10_2.csv`): for hier N=200, C3-greedy, J(T=20,T=100) = 1.00,
   J(T=10, T=100) = 0.90, J(T=5, T=10) ≈ 0.65. The lower tail is highly stable from
   T ≥ 20 onward.

## A10. Figure 6 two-panel redesign

`FAIR_fig6_decomposition_v10_2_{uk,en}.{png,pdf}` — top panels show
`parallel_repair_gain` on the dominant scale; bottom panels show
`virtual_update_contrast`, `composite_implementation`, `information_restriction`,
`equal_capacity_arch_cost` zoomed. Figure 7 retained as the key visualisation
of scaling.

---

## Blocked (unchanged)

- U1 production (specification under preparation as Protocol v1.0)
- New RL training
- Public GitHub/Zenodo release
- Article rewrite

---

Погорєлов С.В. / Яновський О.В. / НТУ "ХПІ" / 2026-12-07 (correction note v10.2)
