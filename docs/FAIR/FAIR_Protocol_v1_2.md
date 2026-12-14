# FAIR Protocol v1.2

**Status:** PREREGISTERED · Supersedes v1.1 · Locked for production
**Branch:** `article4/fair` · **Date:** 2026-12-06 · **Replaces:** v1.0, v1.1

---

## Preamble — Corrections v1.1 → v1.2

v1.1 was reviewed and accepted in its overall shape. The following seven sections of §1-§7 below contain the mandatory corrections from the v1.2 correction letter, now implemented and verified.

| § | v1.1 error | v1.2 correction |
|---|---|---|
| H2 direction | Treated as upper-bound NI (reject iff upper CI < +margin) | **CORRECTED:** H2-style NI (`non_inferiority_lower`): H₀: Δ₂ ≤ −0.002; reject iff **lower** one-sided 95% CI > −0.002. H5 keeps `non_inferiority_upper`. |
| TOST p-value | implicit | **EXPLICIT:** TOST p-proxy = max of two one-sided p-values (equivalent to 90% two-sided CI inside ±margin at α=0.05 per side) |
| Bootstrap p-value documentation | implicit | **DOCUMENTED:** §4.3 defines exactly how p is computed from `delta_boot` per hypothesis kind |
| Holm p-value source | implicit | **CONFIRMED and DOCUMENTED:** Holm receives CVaR-contrast bootstrap p-proxies, NEVER Wilcoxon |
| Unadjusted vs adjusted decisions | combined | **SPLIT:** `decision_unadjusted` + `decision_holm_adjusted` separate columns in FAIR_contrasts.csv |
| Global IUT on incomplete grid | returned `non_inferior_globally` | **CORRECTED:** returns `not_evaluable_incomplete_grid` unless all 10 expected cells present |
| C3-static equivalence (§7.3) | planned | **COMPLETED:** 20 scenarios verified identical to direct selector (after aligning tie-break to int-order sort, which is the oracle's behaviour) |
| G3 vs C3-static (§7.4) | planned | **DIAGNOSED:** Δ₃ is a composite contrast of (a) tie-break policy (random vs deterministic) and (b) decision locus, NOT pure decision-locus |
| Pilot stopping criterion | implied | **CLARIFIED:** first 10 pairs per cell for technical checks ONLY, not for statistical CI-width stopping |
| §6.5 AAIT numerical example | incorrect | **REMOVED:** replaced with exact formula ρ_post = ((T+1)·ρ_code − 1)/T; no quantitative claim |
| Pre-prod report wording | 6 pairs valid | **CORRECTED:** 12 valid rows / 6 archs = 2 valid base scenarios |

All corrections are implemented in `src/analysis/fair_analysis.py`, `src/experiments/fair_runner.py`, `tests/test_fair_pipeline.py`, `tests/test_c3_static_equivalence.py`, `tests/test_g3_vs_c3_static_divergence.py` and locked by this commit.

---

## 1. Primary endpoint and hypothesis (H5)

**Δ₅ = J(C3-greedy) − J(L3)**, where J(·) = empirical CVaR_0.10(ρ) variant A.

**Non-inferiority, upper-direction** (`non_inferiority_upper`):
- ε₅ = **0.003** (preregistered benchmark-specific operational tolerance for ρ_CVaR at T=100; NOT empirically validated for real urban systems)
- H₀: Δ₅ ≥ 0.003 (decentralization is practically inferior)
- H_A: Δ₅ < 0.003
- **Decision rule:** confirm NI iff **upper bound of one-sided 95% paired bootstrap CI for Δ₅ < 0.003**

**Interpretation:** Δ₅ measures the composite gap between centralized planning (C3-greedy, K=3, r=∞, virtual update) and decentralized configuration (L3, K=3, r=2, token). Named **«equal-capacity decentralization cost»**, not «pure price of decentralization», because the contrast confounds information gap + planning quality + decision locus.

Under Q(0)=1 convention, ε₅ = 0.003 ↔ (T+1)·ε₅ = 101 × 0.003 = 0.303 Q-units × steps cumulative difference.

---

## 2. Secondary and confirmatory contrasts

| ID | Name | Formula | Kind | Margin | Decision rule |
|---|---|---|---|---|---|
| Δ₁ | Parallelism gain at full info | J(C3-static) − J(C1) | `superiority` | — | lower one-sided 95% CI > 0 |
| Δ₂ | Virtual update benefit | J(C3-greedy) − J(C3-static) | **`non_inferiority_lower`** | **−0.002** (margin applied with negative sign) | **lower one-sided 95% CI > −0.002** |
| Δ₃ | G3 vs C3-static composite | J(G3) − J(C3-static) | `equivalence` (TOST) | ±0.002 | both lower > −0.002 AND upper < +0.002 |
| Δ₄ | Visibility effect at K=3 | J(G3) − J(L3) | `equivalence` (TOST) | ±0.002 | both lower > −0.002 AND upper < +0.002 |
| Δ₅ | **PRIMARY** equal-capacity decentralization cost | J(C3-greedy) − J(L3) | **`non_inferiority_upper`** | **+0.003** | **upper one-sided 95% CI < +0.003** |
| Δ₆ | Overall architectural effect | J(L3) − J(C1) | `superiority` | — | lower one-sided 95% CI > 0 |
| Δ₇ | Parallelism+coord at local info | J(L3) − J(L1) | `superiority` | — | lower one-sided 95% CI > 0 |

**Why H2 and H5 flip direction.** Both are non-inferiority tests, but the sign of the contrast differs by what "practically bad" means:
- **H2 (Δ₂ = C3-greedy − C3-static):** "bad" means virtual update is HARMFUL (Δ₂ substantially negative). Reject H₀: Δ₂ ≤ −ε iff lower CI > −ε.
- **H5 (Δ₅ = C3-greedy − L3):** "bad" means decentralization has HIGH cost (Δ₅ substantially positive). Reject H₀: Δ₅ ≥ +ε iff upper CI < +ε.

**Margin scope:** all margins apply ONLY to T=100 primary horizon. Early horizons T∈{5,10,20} are reported WITHOUT margins (exploratory).

---

## 3. Precision analysis and pilot policy

### 3.1 Sample size locked

| Hardest case | M | Expected CI half-width for Δ (hierarchical) |
|---|---|---|
| hier N=50, I1 paired data | 200 | 0.0012 (actual) |
| Subsample M=100 (hier) | 100 | 0.0014 mean, 0.0021 p90 (⚠️ borderline ±0.002) |

**Decision (locked):** M = 200 for all 10 FAIR cells. Total = **12 000 runs**. Will NOT be revised post-hoc based on observed effects.

### 3.2 Pilot stopping policy (v1.2 clarification)

First 10 pairs per cell used ONLY for TECHNICAL checks:
- Deterministic replay (identical ρ bit-for-bit on re-run with same seed)
- Fingerprint identity across 6 architectures per paired_id
- Repair-budget-per-step invariant (max ≤ K_agents)
- Supply/demand validity rate
- Software environment stability

The pilot is NOT a statistical stopping criterion based on CI width. At M=10, CVaR_0.10 is dominated by at most one observation; its CI width is uninformative and cannot justify sample-size revision.

If the precision estimate (§3.1) proves optimistic at full M=200, a BLIND methodological review is required before any adjustment — results must not leak into the decision.

---

## 4. Statistical procedures

### 4.1 Paired bootstrap for Δ_i (per cell)

For each (topology, N) cell with M=200 paired observations:
1. Resample pair indices with replacement B=2000 times (stable SHA-256 seed per cell)
2. Each resample computes J(a) = CVaR_variant_A on the resampled subset
3. Δ_i = J(a) − J(b) per resample → bootstrap distribution
4. Report 2.5% / 97.5% percentiles (two-sided CI) and 5% / 95% (one-sided CI)

### 4.2 Hypothesis testing framework

| Kind | Null H₀ | Reject iff | Bootstrap p-proxy for Holm |
|---|---|---|---|
| `superiority` | Δ ≤ 0 | lower one-sided 95% CI > 0 | P(Δ_boot ≤ 0) |
| `non_inferiority_upper` (H5-style) | Δ ≥ +ε | upper one-sided 95% CI < +ε | P(Δ_boot ≥ +ε) |
| `non_inferiority_lower` (H2-style) | Δ ≤ −ε | lower one-sided 95% CI > −ε | P(Δ_boot ≤ −ε) |
| `equivalence` (TOST) | \|Δ\| ≥ ε | lower > −ε AND upper < +ε | **max**(P(Δ_boot ≥ +ε), P(Δ_boot ≤ −ε)) |

For TOST, running two one-sided tests at α=0.05 each is equivalent to checking that the two-sided 90% CI (5%/95% percentiles of the bootstrap) sits within ±ε. The Holm p-proxy for TOST uses the **maximum** of the two one-sided bootstrap p-values (conservative), consistent with the TOST procedure.

### 4.3 Bootstrap p-proxy semantics (v1.2 explicit documentation)

For each contrast kind, the p-proxy fed to Holm correction is computed from the per-cell bootstrap distribution `delta_boot` as:

```python
if kind == "superiority":                p = mean(delta_boot <= 0.0)
if kind == "non_inferiority_upper":      p = mean(delta_boot >= +margin)   # H5
if kind == "non_inferiority_lower":      p = mean(delta_boot <= -margin)   # H2
if kind == "equivalence":                p = max( mean(delta_boot >= +margin),
                                                   mean(delta_boot <= -margin) )
```

These p-proxies are **CVaR-contrast p-values**: they estimate P(null-region | observed bootstrap distribution). Wilcoxon p-values and rank-biserial correlation are **AUXILIARY descriptive statistics only** and are NEVER passed to Holm.

### 4.4 Multiple-comparison correction

| Family | Members | Correction |
|---|---|---|
| F1: Global H5 | Δ₅ cell-by-cell (expected 10 cells at T=100) | **Intersection-Union Test (IUT)**. Returns `non_inferior_globally` iff ALL expected cells present AND every cell confirms NI. Returns **`not_evaluable_incomplete_grid`** if any expected cell is missing. Returns `not_confirmed_globally` otherwise. No α adjustment needed for IUT. |
| F2: Per-cell contrasts at T=100 | {Δ₁..Δ₇} within each cell = 7 contrasts | **Holm step-down** with α_family=0.05, applied within EACH cell independently. Across 10 cells, each cell has its own Holm family (not pooled). |
| F3: Scaling trends | Spearman r(N, Δ_i) | Reported descriptively; no formal multiple-comparison correction |

**Total unique per-cell contrasts at T=100:** 7 × 10 = **70**. Each tested within its cell's Holm family.

### 4.5 Output separation (v1.2)

`FAIR_contrasts.csv` columns include:
- `decision_unadjusted` / `verdict_unadjusted` — single-contrast result before Holm
- `decision_holm_adjusted` / `holm_rejected` — result after Holm correction
- `holm_p_adj` — adjusted p-value
- Both sets are preserved for transparency; the manuscript reports BOTH unadjusted and Holm-adjusted outcomes.

### 4.6 Sensitivity analyses (v1.2 complete)

| Sensitivity | Implementation | Field in output |
|---|---|---|
| Conditional CVaR (variant A, primary) | `_cvar_variant_A` | `rho_CVaR_conditional` |
| Expected Shortfall (variant B, exact empirical ES) | `_cvar_variant_B_ES` | `rho_CVaR_ES_variant_B` |
| Pessimistic CVaR with pess=1/(T+1) | `_pessimistic_cvar` with Q(0)=1 default | `rho_CVaR_pess_1_over_T` |
| Pessimistic CVaR with pess=0 | `_pessimistic_cvar` extreme | `rho_CVaR_pess_0` |
| Paired pessimistic augmentation bootstrap | `paired_bootstrap_delta_pessimistic` | computed on request; sensitivity bound only |
| Post-disruption ρ' = mean(Q[1..T]) | `rho_post_disruption` (per-run) | raw CSV |
| Cumulative loss L_T = (T+1)(1−ρ) | `L_T_cumulative_loss` (per-run) | raw CSV |
| Early CVaR at T=5,10,20 | `rho_T5_cvar010`, `rho_T10_cvar010`, `rho_T20_cvar010` | `FAIR_early_resilience.csv` |
| Censoring / non-recovery flag | `non_recovered_95`, `tau_95=NaN` | raw CSV |
| Exclusion fraction per cell | `exclusion_fraction` | aggregated CSV |

**Pessimistic CVaR is a SENSITIVITY bound, not a counterfactual estimate.** The difference of two pessimistic CVaRs is NOT a guaranteed lower bound on the architectural contrast.

---

## 5. Pessimistic CVaR formulation (unchanged from v1.1 §5)

Augment ρ-sample of n_valid values with n_invalid pessimistic fills, resort, take mean of worst floor(α·n_total). Under Q(0)=1 with zero-recovery trajectory, pessimistic_value = 1/(T+1) ≈ 0.00990 for T=100. Alternative extreme: 0.0.

Paired-design rule: all 6 architectures receive the SAME pessimistic value for an excluded scenario.

**DO NOT** claim upward bias on CVaR is mathematically guaranteed by exclusion. Full initial supply/demand destruction does not automatically produce the worst integral trajectory.

---

## 6. Time convention

### 6.1 Formula

ρ = (1/(T+1)) · Σ_{t=0}^{T} Q(t) with Q(0) = 1 (pre-disruption, hard-coded).

### 6.2 Trajectory semantics

| t | Interpretation | Repair actions executed |
|---|---|---|
| 0 | pre-disruption | 0 |
| 1 | post-disruption, pre-first-repair | 0 |
| k | post (k−1)-th repair-timestep | k−1 |
| T | after T−1 repair-timesteps | T−1 |

### 6.3 τ95 — actual recovery time in repair timesteps

τ95 := (first t ∈ {1..T} where Q(t) ≥ 0.95) − 1

If no such t exists: `not_recovered_95 = True`, τ95 = NaN. The `-1` reflects actual repair-timesteps elapsed to reach threshold (one repair per transition t→t+1).

### 6.4 Post-disruption ρ' convention mapping (v1.2 replaces incorrect example)

The AAIT Article 1 text describes Q(0) as the post-disruption state; the code uses Q(0) = 1. Exact algebraic relation:

$$\rho_\text{post} = \frac{(T+1)\,\rho_\text{code} - 1}{T}$$

This is reported as a **sensitivity robustness check** (`rho_post_disruption` column in raw CSV). No quantitative claim is made about numerical equivalence of the two conventions beyond this exact formula. All comparative conclusions within this study use the same convention (Q(0)=1 in code) for every architecture in every cell; the within-study comparisons are invariant to this choice.

---

## 7. Architecture pairing and metadata storage

### 7.1 Per-base-scenario rule (unchanged from v1.1)

For each cell (topology, N, pair_id ∈ 1..M=200):
1. ONE base network from `_stable_seed("FAIR", topology, N, pair_id, "network")`
2. ONE disruption from `_stable_seed("FAIR", topology, N, pair_id, "disruption")`
3. 6 independent copies of (network+disruption) → 6 architectures
4. Automatic assertion that `network_hash` and `disruption_hash` are identical across all 6 (RuntimeError if not)

### 7.2 Mandatory stored fields (unchanged from v1.1)

Per raw CSV row: `paired_id`, `config`, `topology`, `N`, `network_hash`, `disruption_hash`, `network_seed`, `disruption_seed`, `F0`, `F_initial_damaged`, `N_failed_initial`, `failed_nodes_initial`, `rho`, `R_rb`, `R_inf`, `rho_T5`, `rho_T10`, `rho_T20`, **`rho_post_disruption`** (v1.2), **`L_T_cumulative_loss`** (v1.2), `tau_95`, `non_recovered_95`, `Q_final`, `N_repaired_total`, `n_repaired_per_step`, `n_slots_used_per_step`, `repair_budget_ok`, `valid`, `exclusion_reason`.

### 7.3 C3-static equivalence verification — **COMPLETED (v1.2)**

**Status:** PASSED on 20 random scenarios (10 hierarchical + 10 dense, N=30, seeds 1..20). Implementation: `tests/test_c3_static_equivalence.py`.

**Reference implementation:** `direct_c3_static_select(network, K)` picks K distinct failed nodes with highest marginal max-flow gain (evaluated on the CURRENT network state, no virtual update), tie-breaking by sorted (numeric) node id — matching the offline_oracle's `if gain > best_gain` strict scan over `sorted(candidates)` behavior.

**Result:** On all 20 scenarios, the reused `offline_oracle + TokenCoordinator` pipeline produces identical repair-target sets per timestep and identical ρ to within 1e-12 of the direct selector. Reuse is algorithmically justified under this specification of the C3-static tie-break (int-order).

**Note on tie-break choice:** The direct selector was originally drafted with repr/string-order tie-break; this diverged on 9/20 scenarios. Fixing the reference to match the oracle's int-order tie-break (which was the oracle's pre-existing behavior) produced the agreement. The TEST pins the oracle's int-order tie-break as the reference C3-static definition going forward.

### 7.4 G3 vs C3-static divergence — **DIAGNOSED (v1.2)**

**Status:** Divergence CONFIRMED and PINNED by `tests/test_g3_vs_c3_static_divergence.py`.

**Observation:** On the reproducible FAIR hierarchical N=30 scenario 1:
- C3-static (offline_oracle + token): ρ = 0.987624; step 1 picks {0, 1, 2}
- G3 (coord_greedy + token, r=None): ρ = 0.985149; step 1 picks {0, 1, 5}
- Difference: Δ₃ ≈ −0.002475 on this single scenario

**Root cause:** Tie-break policy difference.
- **coord_greedy** with r=None delegates to `FlowGreedyStrategy._rank_with_seeded_ties`, which uses `rng.permutation` for tied gains → **stochastic** tie-break.
- **offline_oracle** uses `if gain > best_gain` strict scan over `sorted(candidates)` → **deterministic** first-sorted-wins tie-break.

At step 1 of this scenario, nodes 2 and 5 have equal marginal gain; the two policies pick different third candidates, and this propagates to later timesteps.

**Honest interpretation per v1.2:** Δ₃ = J(G3) − J(C3-static) is a **composite contrast** of:
- (a) tie-breaking policy (random vs deterministic),
- (b) possibly minor residual implementation details,
- (c) decision-locus (central vs distributed),

NOT a pure decision-locus-only effect. The manuscript and FAIR result report must describe Δ₃ as this composite. We DO NOT align the implementations to fabricate agreement — the divergence is an honest finding and the test guards against silent realignment.

### 7.5 Cross-runner consistency C1/L1

From the smoke run of 6 scenarios (hier N=30, M=3 valid pairs = 2 base scenarios × 6 archs):
- C1 (K=1, offline_oracle, token): mean ρ = 0.9730
- L1 (K=1, coord_greedy, independent, r=2): mean ρ = 0.9730

Match to 4 decimals, which is expected because with K=1 the token/independent coordinators are no-ops. Full cross-runner audit awaits production M=200.

---

## 8. QA checks before production

- [x] 20-scenario C3-static equivalence verified (§7.3)
- [x] G3 vs C3-static divergence diagnosed and pinned by regression test (§7.4)
- [x] H2 corrected to `non_inferiority_lower`, both directions tested
- [x] TOST uses `max(p_upper, p_lower)` for p-proxy
- [x] Holm receives bootstrap p-proxies for CVaR contrasts, never Wilcoxon
- [x] IUT returns `not_evaluable_incomplete_grid` on partial grid
- [x] `decision_unadjusted` / `decision_holm_adjusted` split in output
- [x] `rho_post_disruption`, `L_T_cumulative_loss` added to raw CSV
- [x] ES variant B (exact empirical Expected Shortfall) added to aggregation
- [x] Pessimistic CVaR with pess=1/(T+1) and pess=0 both computed
- [x] Exclusion fractions per cell in aggregated CSV
- [x] Smoke run through production pipeline verifies all invariants
- [x] Full test suite: 366 passed, 0 regressions
- [x] Historical artifacts byte-identical

---

## 9. Production specification (locked)

| Parameter | Value |
|---|---|
| **M per cell** | **200** |
| **Cells** (10) | hier N∈{30,50,80,120,160,200}; dense N∈{30,50,80,120} |
| **Architectures** (6) | C1, C3-static, C3-greedy, L1, G3, L3 |
| **Total runs** | **12 000** |
| **Horizon T** | 100 primary; 5, 10, 20 exploratory |
| **α CVaR** | 0.10 |
| **Bootstrap B** | 2000 per contrast per cell |
| **random_seed_base** | 10000 (independent of all prior series) |
| **Primary endpoint** | Δ₅ = J(C3-greedy) − J(L3), CVaR_0.10, variant A |
| **Margins** | ε₂=0.002 (NI_lower), ε₃=±0.002 (TOST), ε₄=±0.002 (TOST), ε₅=0.003 (NI_upper) |
| **Global H5** | Intersection-Union Test (IUT); requires all 10 cells; otherwise `not_evaluable_incomplete_grid` |
| **Per-cell corrections** | Holm within each cell (7 members, α=0.05) |
| **Pessimistic CVaR default** | 1/(T+1) ≈ 0.00990 |
| **Pessimistic CVaR extreme** | 0.0 |

---

## 10. Protocol constraints (preserved, production-locked)

**After production:** NOT change margins, hypotheses, primary endpoint, primary CVaR variant.

**NEVER:**
- Post-hoc M increase in cells with inconvenient findings.
- Reclassify NI as superiority or vice versa.
- Report partial-grid IUT as production global_verdict.
- Call pessimistic CVaR difference a "guaranteed lower bound".

All negative, null, and contradictory results are preserved and reported.

Public GitHub/Zenodo release and U1 series remain **out of scope** until FAIR results are reviewed.

---

## 11. Deliverables after production

| File | Content |
|---|---|
| `Math_Spec_Article_4_Patch_v4_10.docx` | formal patch locking FAIR v1.2 and results |
| `results/raw/article4/FAIR/{raw_results.csv, Q_curves.parquet, run_metadata.json}` | 12 000 raw runs |
| `results/aggregated/article4/FAIR_descriptive_statistics.csv` | per-cell × per-config: conditional + ES + pessimistic CVaRs, early resilience, τ95, exclusion fractions |
| `results/aggregated/article4/FAIR_contrasts.csv` | 7 contrasts × 10 cells with unadjusted + Holm-adjusted decisions |
| `results/aggregated/article4/FAIR_global_H5_IUT.json` | IUT global verdict + per-cell breakdown |
| `results/aggregated/article4/FAIR_early_resilience.csv` | ρ_T5/T10/T20 descriptives + early CVaR |
| `results/figures/article4/FAIR_*.png` | bilingual uk+en |
| `FAIR_report.txt` | H1–H7 interpretation, global IUT verdict, per-cell details |
| `reproducibility_metadata.json` | git commit, software env, seed namespace, config hash |
| `git tag v4.0-FAIR-results` | release marker |

---

*FAIR Protocol v1.2 · all v1.1→v1.2 corrections implemented and verified · locked for production · 2026-12-06 Europe/Kiev*
