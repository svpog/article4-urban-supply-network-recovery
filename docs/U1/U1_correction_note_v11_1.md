# U1 correction note v11.1 (short)

**Status:** short correction note (not a new full production report).
**Scope:** fixes per audit letter 05badd7e (2026-12-07); no new simulation
runs; primary protocol v1.1 (`fc3a900`), raw data (production commit
`dda3c3b`), hypotheses, sample size and primary contrasts — unchanged.
**Supersedes:** scientific wording and secondary interpretations in v10.0
U1 report for the items below; all primary verdicts stand.
**Correction commit:** _added after this note is committed on `article4/fair`._

> ⚠️ **Article 4 experimental block is now considered finally closed after
> this note is committed.** Extended U1, new RL training, public
> GitHub/Zenodo release, article rewrite — remain blocked.

---

## 1. Numerical corrections (direct from CSV)

### 1.1 `tau_95_med` — corrected from `U1_descriptive_statistics.csv`

| N | Config | D-random | D-spatial |
|---|---|---:|---:|
| 80 | C1 | **3** | **2** |
| 80 | C3-greedy | 1 | 1 |
| 80 | G3 | 1 | 1 |
| 80 | L3 | **2** | **2** |
| 160 | C1 | **5** | **5** |
| 160 | C3-greedy | 2 | **3** |
| 160 | G3 | 2 | **3** |
| 160 | L3 | 3 | **4** |

The v10.0 report had several wrong τ₉₅ entries (notably C1 and L3 at both
N). **Time convention**: `tau_95` is the first observation index `t` such
that `Q_t ≥ 0.95` in the trajectory of length T_max+1 = 101 observations
(t = 0 .. 100); this is the number of completed repair timesteps after
disruption (step 0 = pre-disruption Q(0)=1, step 1 = disrupted state).
Same convention as FAIR.

### 1.2 `L_T_cumulative_loss_med` — corrected

v10.0 claimed "K=3 configurations stay ≤ 0.46 everywhere". **Wrong.** The
actual L3 median L_T at N=160 is 0.75 (D-random) and 0.58 (D-spatial).
Corrected table:

| N | Config | D-random | D-spatial |
|---|---|---:|---:|
| 80 | C1 | 0.500 | 0.313 |
| 80 | C3-greedy | 0.250 | 0.208 |
| 80 | G3 | 0.250 | 0.167 |
| 80 | L3 | 0.282 | 0.250 |
| 160 | C1 | 0.875 | 0.917 |
| 160 | C3-greedy | 0.409 | 0.417 |
| 160 | G3 | 0.413 | 0.458 |
| **160** | **L3** | **0.750** | **0.583** |

### 1.3 CVaR under D-spatial is not uniformly lower

v10.0 claimed "CVaR₀.₁₀ is lower under D-spatial for all configs at N=160".
**Wrong for L3**: `rho_CVaR_conditional(L3, N=160, D-random) = 0.983946`,
`rho_CVaR_conditional(L3, N=160, D-spatial) = 0.984435` — slightly
**higher** under D-spatial. C1, C3-greedy, G3 at N=160 are indeed lower
under D-spatial. L3 is uniquely unaffected (see §3 S_A table).

---

## 2. Correct interpretation of Γ

Negative Γ means **reduction of the respective architectural contrast**,
not confirmation of practical equivalence or non-inferiority.

| N | Contrast | Δ(D-random) | Δ(D-spatial) | Γ | relative change |
|---|---|---:|---:|---:|---:|
| 80 | Δ₄ (G3 − L3) | +0.001159 | +0.001877 | +0.000718 | +62.0% |
| 80 | Δ₅ (C3g − L3) | +0.001011 | +0.001423 | +0.000413 | +40.8% |
| 160 | Δ₄ (G3 − L3) | +0.006514 | +0.003747 | −0.002767 | **−42.5%** |
| 160 | Δ₅ (C3g − L3) | +0.006143 | +0.003674 | −0.002469 | **−40.2%** |

Both spatial Δ at N=160 remain **positive**; G3 and C3-greedy still have a
higher CVaR than L3 under D-spatial. We **do not** claim L3 is practically
equivalent to or non-inferior to G3 / C3-greedy. Relative reductions
(−42.5%, −40.2%) are **descriptive ratios**, not new preregistered
hypotheses.

The earlier wording that mentioned Γ as if it had been defined in FAIR is
retracted. FAIR did not define any Γ contrast; Γ is introduced for the
first time in U1 Protocol v1.1.

---

## 3. Supplementary analyses (no new runs)

### 3.1 (A) Per-architecture regime effect `S_A(T)`

`S_A(T) = CVaR(A, D-spatial, T) − CVaR(A, D-random, T)`.
Stratified paired bootstrap B=2000; CI from CSV
`U1_S_per_arch_v11_1.csv`. Primary horizon T=100:

| N | Config | S_A | 95% CI | significant? |
|---|---|---:|---:|---|
| 80 | C1 | −0.00366 | [−0.00677, −0.00041] | ✓ |
| 80 | C3-greedy | −0.00233 | [−0.00351, −0.00116] | ✓ |
| 80 | G3 | −0.00203 | [−0.00351, −0.00066] | ✓ |
| 80 | L3 | −0.00274 | [−0.00413, −0.00112] | ✓ |
| 160 | C1 | −0.00793 | [−0.01228, −0.00339] | ✓ |
| 160 | C3-greedy | −0.00198 | [−0.00381, −0.00017] | ✓ |
| 160 | G3 | −0.00228 | [−0.00402, −0.00052] | ✓ |
| **160** | **L3** | **+0.00049** | **[−0.00156, +0.00278]** | **not significant** |

L3 at N=160 is the single architecture where spatial regime does not
significantly change CVaR. All others see a reduction under D-spatial.

### 3.2 (B) `Γ_overall` — regime effect on L3 − C1

`Γ_overall(T) = Δ_overall(D-spatial, T) − Δ_overall(D-random, T)` where
`Δ_overall = CVaR(L3) − CVaR(C1)`. Stratified paired bootstrap B=2000.

| N | T | Γ_overall | 95% CI | significant? |
|---|---|---:|---:|---|
| 80 | 5 | −0.05097 | [−0.08021, −0.02430] | ✓ |
| 80 | 10 | +0.00651 | [−0.01422, +0.02564] | — |
| 80 | 20 | +0.00440 | [−0.00641, +0.01468] | — |
| 80 | 100 | +0.00092 | [−0.00138, +0.00317] | — |
| 160 | 5 | −0.05198 | [−0.06394, −0.03857] | ✓ |
| 160 | 10 | +0.00167 | [−0.01628, +0.01803] | — |
| 160 | 20 | +0.03586 | [+0.02260, +0.04907] | ✓ |
| 160 | 100 | +0.00842 | [+0.00510, +0.01159] | ✓ |

> At T=100 N=160, D-spatial increases the L3−C1 gap by ~0.008 CVaR:
> L3 (K=3) keeps up with the local damage better than C1 (K=1). This is
> not a "pure parallelism effect" because the architectures differ in
> coordination mode and visibility as well.

### 3.3 (C) `Ω_k(T)` cross-cell interaction

`Ω_k(T) = Γ_k(N=160, T) − Γ_k(N=80, T)`. Independent cell resampling
(separate seeds per cell), stratified within each cell.

| Contrast | T | Ω | 95% CI | significant? |
|---|---|---:|---:|---|
| Γ₄ | 5 | −0.03380 | [−0.05422, −0.01092] | ✓ |
| Γ₅ | 5 | −0.02290 | [−0.04410, +0.00048] | — (borderline) |
| Γ₄ | 10 | −0.03099 | [−0.04718, −0.01236] | ✓ |
| Γ₅ | 10 | −0.02545 | [−0.04431, −0.00597] | ✓ |
| Γ₄ | 20 | −0.01676 | [−0.02482, −0.00680] | ✓ |
| Γ₅ | 20 | −0.01386 | [−0.02482, −0.00299] | ✓ |
| Γ₄ | 100 | −0.00349 | [−0.00524, −0.00135] | ✓ |
| Γ₅ | 100 | −0.00288 | [−0.00499, −0.00073] | ✓ |

Ω is significantly negative at nearly every horizon: Γ at (N=160, K_d=4)
is systematically more negative than at (N=80, K_d=3). This is a
difference between two specified urban structures (not a pure N effect
since K_d also changes).

### 3.4 (D) Upper-tail cumulative loss interaction `(T+1)·Γ`

| Contrast | T | (T+1)·Γ | 95% CI |
|---|---|---:|---:|
| Γ₄ | 5 | −0.13829 | [−0.22393, −0.05835] |
| Γ₅ | 5 | −0.11000 | [−0.19186, −0.03500] |
| Γ₄ | 10 | −0.26841 | [−0.42354, −0.10937] |
| Γ₅ | 10 | −0.23830 | [−0.42180, −0.05554] |
| Γ₄ | 20 | −0.27946 | [−0.45599, −0.11052] |
| Γ₅ | 20 | −0.24936 | [−0.42760, −0.05618] |
| Γ₄ | 100 | −0.27946 | [−0.44078, −0.10852] |
| Γ₅ | 100 | −0.24936 | [−0.44585, −0.05215] |

`(T+1)·Γ` stabilizes essentially at T ≥ 20. **Caveat:** stabilization does
not imply all repairs complete by T=20. From the raw trajectory check
(`U1_trajectory_check_v11_1.csv`): `tau_95_max` reaches 11 for N=80 and 27
for N=160 (C1, D-spatial). All scenarios reach ρ ≥ 0.95 by T = 27; from
T ≥ 20 the Γ ratio grows only marginally, which is consistent with the
asymptote approached as the Q curve plateaus.

---

## 4. Spatial diagnostics with correct n

Independent-scenario spatial diagnostics (n = 200 base scenarios per
(N, regime), not 800 which was the row count including 4 architectures):

| N | Regime | n | median pairwise distance (failed) | median distance-to-arterial |
|---|---|---:|---:|---:|
| 80 | D_random | 200 | 0.525 | 0.187 |
| 80 | D_spatial | 200 | 0.263 | 0.095 |
| 160 | D_random | 200 | 0.519 | 0.152 |
| 160 | D_spatial | 200 | 0.257 | 0.081 |

### 4.1 Damaged-role distribution per regime (n=200 scenarios)

Mean damaged nodes per scenario, by role:

| N | Regime | central_depot | hub | supplier | consumer | intermediate |
|---|---|---:|---:|---:|---:|---:|
| 80 | D_random | 0.17 | 0.41 | 2.44 | 9.61 | 3.38 |
| 80 | D_spatial | 0.45 | 0.79 | 1.26 | 10.61 | 2.90 |
| 160 | D_random | 0.19 | 0.68 | 4.97 | 19.22 | 6.95 |
| 160 | D_spatial | 0.37 | 0.92 | 2.78 | 22.00 | 5.94 |

Under D-spatial the damaged set more often contains the **central depot**
(2.6× / 2.0×) and district **hubs** (1.9× / 1.4×) but **fewer** suppliers
(~half). This is a **possible mechanism** for the negative Γ at N=160 but
is **not a proven causal attribution**: under D-spatial damage hits
coordination-critical nodes more often; both K=3 architectures suffer
similarly regardless of their visibility or decision locus.

### 4.2 Q(1) extremes and heavy-scenario status

- N=80 D-random: min_Q1 = 0.500; N=80 D-spatial: min_Q1 = 0.583.
- N=160 D-random: min_Q1 = 0.500; N=160 D-spatial: min_Q1 = 0.625.
- **Count Q(1) = 0: 0** across all 800 unique (N, regime, base_scenario_id).
- **Count Q(1) < 0.5: 0** across all 800.
- No source or sink was fully destroyed in any production scenario.

**Absence of heavy scenarios in production is not an empirical verification
of recovery effectiveness under full functional loss.** Heavy-scenario
recovery is verified **only** by the control unit tests
(`tests/test_u1_pipeline.py::test_heavy_scenario_defined_rho` and
companions), where the algorithms return defined ρ and actual flow
restoration when subjected to constructed low-Q(1) conditions.

**Mechanistic language** (local connectivity, redundancy, scattered repair
targets) is kept as **possible mechanism** only, not as proven causation.

---

## 5. Statistical reporting

- **Primary U1 contrasts**: 4 — `Γ₄(T=100), Γ₅(T=100)` for N ∈ {80, 160}.
- **Secondary U1 contrasts**: 12 — `Γ₄(T), Γ₅(T)` for T ∈ {5, 10, 20} and
  both N.
- **Exact ES sensitivity**: `U1_Gamma_ES_sensitivity.csv` and
  `U1_S_per_arch_v11_1.csv` (variant B rows); CVaR estimator is Expected
  Shortfall (Rockafellar–Uryasev) with fractional interpolation. All ES Γ
  values agree with conditional variant A within 10⁻⁴.
- The percentile CIs in all U1 tables are **individual** percentile
  paired-bootstrap CIs. They are **not simultaneous** and **not
  multiplicity-adjusted**.
- Non-significant Γ (CI contains 0) is **not evidence of equivalence**; it
  means we did not detect a difference at the given α and B.

---

## 6. Repair budget and reproducibility

- `repair_budget_ok` flag (checks `|R_t| ≤ K·μ` with `μ = 1`): **True for
  all 3200 rows** (C1 ≤ 1 repair/step; C3-greedy / G3 / L3 ≤ 3 repairs/step).
  Verified in `U1_repair_budget_check_v11_1.json`.
- U1 Protocol v1.1 §1.6 and §5 textual ambiguities were about the role of
  reserve backups vs main edges; §1.6 corrected wording follows the
  implementation `_build_reserves` where reserve count is
  `round(0.05 · |E_intra ∪ E_arterial|)` and edges are directed
  supplier → consumer across districts. This is already consistent with
  what shipped in `fc3a900`.
- **Both commits recorded** in `U1_reproducibility_v11_1.json`:
  `preproduction_commit = fc3a900`, `production_commit = dda3c3b`,
  `correction_commit = <this commit>`. They are listed separately; not
  substituted.
- Actual artifact filenames, source hashes, protocol version, seed
  policies and production report path are reconciled in
  `U1_reproducibility_v11_1.json`.

---

## 7. Figures v11.1 (follow §7 of correction letter)

Replaces v10.0 U1 figures (preserved under their original names as
history):

- **`U1_fig1_gamma_forest_v11_1_{uk,en}.{png,pdf}`**: Γ forest **without**
  FAIR margins; common x-scale across the two N-panels.
- **`U1_fig2_uppertail_cumloss_v11_1_{uk,en}.{png,pdf}`**: (T+1)·Γ vs T at
  N=160 with 95% CI.
- **`U1_fig3_delta_by_regime_v11_1_{uk,en}.{png,pdf}`**: point plot with
  dashed reference margins distinguished by colour (blue dashed = Δ₄ TOST
  ±0.002; red dashed = Δ₅ NI_upper +0.003).
- **`U1_fig4_descriptive_v11_1_{uk,en}.{png,pdf}`**: CVaR descriptive as a
  **point plot**, full-range y-axis (not truncated baseline bar).
- **`U1_fig5_urban_samples_v11_1_{uk,en}.{png,pdf}`**: urban graphs and
  disruption footprints with consolidated legend (depot, hub, supplier,
  consumer, intermediate, arterial, intra, reserve, damaged).
- **`U1_fig6_S_per_arch_v11_1_{uk,en}.{png,pdf}`**: per-architecture
  regime effect S_A across horizons.
- **`U1_fig7_omega_v11_1_{uk,en}.{png,pdf}`**: Ω_k cross-cell interaction.

---

## Blocked (unchanged)

- Extended U1 6400-run per-subtype design
- New RL training
- Public GitHub/Zenodo release
- Article rewrite (restructuring plan for Urban Science is next after this
  correction note is committed and Article 4 experimental block is closed)

---

Погорєлов С.В. (`svpog`) / Яновський О.В. / НТУ "ХПІ" / 2026-12-07 (U1 correction note v11.1)
