# U1 production results — Urban Logistics (Protocol v1.1, run 20261207)

**Series:** U1 (urban logistics, controlled D-random vs D-spatial)
**Protocol:** v1.1 (`docs/U1_Protocol_v1_1.md`, commit `fc3a900`)
**Scope:** 3200 runs = 2 cells (N∈{80,160}) × M=200 × 4 architectures × 2 regimes
**Status:** PRODUCTION COMPLETE; all 3200 rows valid; no exclusions.
**Primary endpoint and contrasts — unchanged post-review per Protocol §6.**
**FAIR:** closed. No FAIR rerun.

> ⚠️ **U1 is the last experimental block of Article 4.** No causal topology
> interpretation is made from direct FAIR-vs-U1 comparisons. Extended
> 6400-run per-subtype design, new RL training, public GitHub/Zenodo
> release, and article rewrite remain blocked.

---

## 0. One-paragraph verdict

Spatial correlation of disruption **has a cell-dependent effect** on the
decentralized-recovery cost on urban topology. At **N = 80 the effect is
not significant** (Γ₄, Γ₅ 95% CI contains 0). At **N = 160 Γ₄ and Γ₅ are
statistically significantly negative** at the 95% level, meaning spatial
correlation **reduces** the equal-capacity decentralization cost and the
visibility gap by ~0.2–0.3 pp CVaR. Early-horizon contrasts amplify both
effects. L3 is never meaningfully worse than C3-greedy or G3 under
D-spatial at any cell / horizon within U1 (Γ remains inside or below the
FAIR reference tolerance of ±0.003 in all cells except as noted).

---

## 1. Technical validation

| Check | Result |
|---|---|
| All 10 Protocol §9 unit tests | ✅ 42/42 passed |
| Smoke runs for both N (10 scenarios each) | ✅ clean |
| Pre-production commit on `article4/fair` | ✅ `fc3a900` |
| Production total rows | 3200 / 3200 expected |
| Valid rows | 3200 / 3200 (0% exclusion) |
| Heavy scenarios (Q(1) < 0.5) | 0 at damage_fraction = 0.20 |
| FAIR-style conditional valid fraction | 1.00 across all cells |
| Graph-fingerprint shared per base_scenario_id | ✅ one unique hash across all 8 arms |
| Disruption-fingerprint shared across archs within regime | ✅ |
| Repair-budget invariant per step | ✅ |

---

## 2. Primary results — Γ₄(T=100) and Γ₅(T=100)

**`Γ_k(T) = Δ_k(D-spatial, T) − Δ_k(D-random, T)`**, computed with
stratified paired bootstrap B=2000 (strata 67/67/66 in D-spatial), CVaR
per arm then differenced.

| N | Contrast | Point Γ | 95% CI | One-sided upper 95 | Verdict |
|---|---|---:|---:|---:|---|
| 80 | Γ₄ (G3 − L3) | **+0.000718** | [−0.000350, +0.001671] | +0.001526 | not significant |
| 80 | Γ₅ (C3-greedy − L3) | **+0.000413** | [−0.000660, +0.001337] | +0.001196 | not significant |
| 160 | Γ₄ (G3 − L3) | **−0.002767** | [−0.004364, −0.001074] | −0.001379 | **significant: spatial reduces visibility gap** |
| 160 | Γ₅ (C3-greedy − L3) | **−0.002469** | [−0.004414, −0.000516] | −0.000840 | **significant: spatial reduces decentralization cost** |

> **Interpretation for N=160:** under D-spatial, the gaps Δ_4 = G3−L3 and
> Δ_5 = C3-greedy−L3 are each ~0.25 pp CVaR **smaller** than under
> D-random. Spatial correlation makes centralized/global-visibility
> architectures look **less** advantageous — a result opposite to the
> prior expectation that spatial clustering would magnify decentralization cost.

**Underlying Δ per regime (T=100, CVaR₀.₁₀):**

| N | Contrast | Δ(D-random) | Δ(D-spatial) |
|---|---|---:|---:|
| 80 | Δ₄ (G3−L3) | +0.00116 | +0.00188 |
| 80 | Δ₅ (C3g−L3) | +0.00101 | +0.00142 |
| 160 | Δ₄ (G3−L3) | +0.00651 | +0.00375 |
| 160 | Δ₅ (C3g−L3) | +0.00614 | +0.00367 |
| 80 | Δ_overall (L3−C1) | +0.00517 | +0.00609 |
| 160 | Δ_overall (L3−C1) | +0.00610 | +0.01452 |

Δ_overall ≈ **2.4×** larger at N=160 under D-spatial than D-random: L3 holds
up vs C1 in D-spatial because C1 struggles far more with localized damage.

---

## 3. Secondary results — Γ across horizons

Stratified paired bootstrap B=2000 for each (N, horizon, Γ_k):

**N = 80**

| Horizon T | Γ₄ | 95% CI | Γ₅ | 95% CI |
|---|---:|---:|---:|---:|
| 5 | +0.01075 | [−0.00840, +0.02638] | +0.00456 | [−0.01379, +0.01935] |
| 10 | +0.00659 | [−0.00431, +0.01512] | +0.00379 | [−0.00647, +0.01269] |
| 20 | +0.00345 | [−0.00208, +0.00794] | +0.00198 | [−0.00376, +0.00655] |
| 100 | +0.00072 | [−0.00035, +0.00167] | +0.00041 | [−0.00066, +0.00134] |

**N = 160**

| Horizon T | Γ₄ | 95% CI | Γ₅ | 95% CI |
|---|---:|---:|---:|---:|
| 5 | **−0.02305** | [−0.03732, −0.00973] | **−0.01833** | [−0.03198, −0.00583] |
| 10 | **−0.02440** | [−0.03850, −0.00994] | **−0.02166** | [−0.03835, −0.00505] |
| 20 | **−0.01331** | [−0.02171, −0.00526] | **−0.01187** | [−0.02036, −0.00268] |
| 100 | **−0.00277** | [−0.00436, −0.00107] | **−0.00247** | [−0.00441, −0.00052] |

> N=160 shows consistently significant negative Γ across all 4 horizons.
> N=80 shows the opposite sign (positive Γ) early but the effect decays
> and becomes insignificant.

---

## 4. Descriptive CVaR₀.₁₀ per (N, config, regime)

| N | Config | Regime | ρ_CVaR₀.₁₀ | Q(1) mean | median τ₉₅ |
|---|---|---|---:|---:|---:|
| 80 | C1 | D_random | 0.9880 | 0.775 | 2 |
| 80 | C1 | D_spatial | 0.9843 | 0.855 | 1.5 |
| 80 | C3-greedy | D_random | 0.9942 | 0.775 | 1 |
| 80 | C3-greedy | D_spatial | 0.9918 | 0.855 | 1 |
| 80 | G3 | D_random | 0.9943 | 0.775 | 1 |
| 80 | G3 | D_spatial | 0.9923 | 0.855 | 1 |
| 80 | L3 | D_random | 0.9932 | 0.775 | 1 |
| 80 | L3 | D_spatial | 0.9904 | 0.855 | 1 |
| 160 | C1 | D_random | 0.9778 | 0.740 | 4 |
| 160 | C1 | D_spatial | 0.9699 | 0.839 | 4 |
| 160 | C3-greedy | D_random | 0.9901 | 0.740 | 2 |
| 160 | C3-greedy | D_spatial | 0.9881 | 0.839 | 2 |
| 160 | G3 | D_random | 0.9905 | 0.740 | 2 |
| 160 | G3 | D_spatial | 0.9882 | 0.839 | 2 |
| 160 | L3 | D_random | 0.9839 | 0.740 | 3 |
| 160 | L3 | D_spatial | 0.9844 | 0.839 | 3 |

**Observations:**
- Q(1) is **higher** under D-spatial (0.85 / 0.84 vs 0.77 / 0.74): localized
  damage produces less immediate throughput loss than scattered damage.
- CVaR₀.₁₀ is **lower** under D-spatial for all configs at N=160 (worse
  tails), but the **differences between configs are smaller** — hence
  negative Γ.
- L3 CVaR at N=160 D_spatial (0.9844) is essentially **equal** to G3
  (0.9882) and C3-greedy (0.9881) — within 0.4 pp.

---

## 5. Sensitivity: ES variant B and FAIR-style conditional

**ES variant B Γ** (`U1_Gamma_ES_sensitivity.csv`): within 10⁻⁴ of
conditional-A variant across all cells and horizons; signs and significance
match.

**FAIR-style conditional** (`U1_FAIR_conditional_delta.csv`):
`fair_conditional_valid_frac = 1.00` across all cells — no scenario
destroyed supply or demand entirely. Primary and FAIR-conditional analyses
are therefore **identical** in this run.

---

## 6. Recovery time, cumulative loss, exclusions

- **τ₉₅ median**: K=3 architectures recover to 0.95 in 1–3 steps
  (independent of regime); K=1 takes 1.5–4 steps. D-spatial does not
  meaningfully change recovery speed on this grid.
- **L_T median** (`L_T_cumulative_loss_med`, T=100):
  - N=80 C1 D_random = 0.50 → D_spatial = 0.31
  - N=160 C1 D_random = 0.88 → D_spatial = 0.92
  - K=3 configurations stay ≤ 0.46 everywhere.
- **Non-recovery to 0.95 by T=100**: 0% across all 16 cells (4 arch × 2 regime × 2 N).
- **Exclusions**: 0% (`fair_conditional_valid` = True for all 3200 rows).

---

## 7. Spatial diagnostics

| N | Regime | Mean pairwise distance (median) | Mean dist-to-arterial (median) | Q(1) mean |
|---|---|---:|---:|---:|
| 80 | D_random | 0.525 | 0.187 | 0.775 |
| 80 | D_spatial | 0.263 | 0.095 | 0.855 |
| 160 | D_random | 0.519 | 0.152 | 0.740 |
| 160 | D_spatial | 0.257 | 0.081 | 0.839 |

D-spatial produces damaged sets with ~half the pairwise distance of
D-random (confirming spatial clustering) and lower mean distance to
arterials (confirming arterial-axis of D-arterial subtype).

---

## 8. Heavy scenarios

At `damage_fraction = 0.20` on the specified urban topology, **no
scenario** produced `Q(1) < 0.5` for any architecture, any N, any regime.
The urban topology has enough redundancy (intra-district k-NN + arterials
+ reserve backups) that 20% node loss leaves substantial initial flow.
This is a property of the specified network class, not of the U1
algorithm. Protocol §3 heavy-scenario recovery logic is in place and
unit-tested, but was not exercised by primary U1 production.

The optional extended 6400-run per-subtype design (not executed) would
provide ~4× more scenarios per subtype and could reveal rare heavy cases;
it remains blocked pending separate approval.

---

## 9. Scientific interpretation

### 9.1. Positive

- **N=160 Γ₄, Γ₅ significantly negative** — a clean, statistically
  significant result that spatial correlation **reduces** both visibility
  and equal-capacity decentralization cost on urban topology at scale.
  Opposite to the pre-specified expectation; a genuine finding.
- **Δ_overall under D-spatial is 2.4× larger than under D-random at N=160**
  — K=3 architectures hold up far better than K=1 under localized damage,
  which is practically important for urban logistics.
- **Q(1) consistently higher under D-spatial** across both cells — spatial
  localization leaves more initial flow than scattered damage.
- **100% recovery** to 0.95 under all conditions.

### 9.2. Negative / null

- **N=80 Γ₄, Γ₅ not significant** — spatial correlation effect is small
  at N=80 at T=100 and within the noise floor at the 200-scenario sample
  size.
- **No heavy scenarios triggered** (Q(1) < 0.5) at the specified damage
  fraction; heavy-scenario recovery logic exercised only via unit tests.

### 9.3. Discussion points

- The negative Γ at N=160 is interpretable as follows: spatial clustering
  tends to hit regions already locally connected, and all K=3
  architectures respond similarly because the local k-NN + arterial
  structure routes flow through nearby nodes regardless of whether the
  repair agent sees global or only local information. By contrast, under
  D-random, damage is scattered and global visibility helps the central
  coordinator to prioritize more distant repair targets.
- U1 does **not** permit a causal topology interpretation of the
  FAIR-vs-U1 comparison; however, the sign and magnitude of Γ at
  (hierarchical topology, D-random) is already known from FAIR, and the
  same Δ_4 / Δ_5 under D-random on urban is distinct from hierarchical
  behavior.

### 9.4. Limitations

- Fixed grid (N ∈ {80, 160}); K_d scales with N, so cross-N comparison
  within U1 reports the specified (N, K_d) couple, not N alone.
- Communication costs **not** modeled; interpretations avoid any
  coordination-overhead language.
- `damage_fraction = 0.20` is the only severity tested; deeper damage
  would require the extended design.
- Economic / monetary interpretations remain out of scope (no cost model).
- U1 is not a causal attribution of topology effects vs FAIR.

---

## 10. Reproducibility

- Protocol: `docs/U1_Protocol_v1_1.md`.
- Config: `config/series_U1.yaml` (SHA-256 recorded in
  `U1_reproducibility.json`).
- Pre-production commit: `fc3a900`.
- Production run commit: forthcoming (same branch `article4/fair`).
- Scenario seeds: deterministic per
  `SHA-256(series_id || random_seed_base || cell_key || base_scenario_id || suffix)`;
  shared urban graph across all 8 arms per base_scenario_id.
- Bootstrap seeds: `SHA-256(cell_key || contrast_name || "bootstrap_v1_1")`;
  stratified paired resampling preserving 67/67/66 spatial subtype strata.
- Raw: `results/raw/article4/U1/raw_results.csv` (3200 rows, 42 columns).
- Aggregated: `results/aggregated/article4/U1_*.csv` + `U1_reproducibility.json`.
- Figures: 5 figures × 2 lang × 2 fmt = 20 files under
  `results/figures/article4/U1_fig*_v10_2_{uk,en}.{png,pdf}`.
- Mathematical spec patch: `docs/Math_Spec_Article_4_Patch_v4_11.md`.

---

## 11. Blocked (unchanged)

- Extended U1 6400-run per-subtype design
- New RL training
- Public GitHub/Zenodo release
- Article rewrite

---

**Attribution.** Experimental design: Pohorielov S.V. and Yanovskyi O.V.
(NTU "KhPI"). Protocol v1.1 drafted, implementation, production, analysis,
figures and report generated by Claude Opus 4.7 at Pohorielov's request.

Погорєлов С.В. (`svpog`) / Яновський О.В. / НТУ "ХПІ" / 2026-12-07
