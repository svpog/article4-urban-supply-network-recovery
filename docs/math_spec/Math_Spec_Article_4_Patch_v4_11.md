# Patch v4.11 — Lock U1 production results into Math Spec Article 4

**Status:** locking patch for U1 production (follows v4.10.2 correction note).
**Protocol commit:** `fc3a900` (U1 Protocol v1.1); production run `20261207`.
**Primary protocol, raw data, margins, hypotheses — unchanged within U1.**
**FAIR:** closed in v4.10.2; no FAIR rerun or new FAIR experiments in v4.11.

---

## New series added to Article 4 experimental block

**U1 (Urban Logistics, controlled D-random vs D-spatial)**:
- 2 cells × M=200 × 4 archs × 2 regimes = 3200 runs.
- Shared urban graph across all 8 arms per `base_scenario_id`.
- D-spatial = deterministic 67/67/66 mixture of D-cluster / D-arterial / D-district.
- `m = floor(0.2 N)` damaged nodes per scenario (16 / 32).
- Primary contrasts: `Γ_4(T=100)` and `Γ_5(T=100)` for N ∈ {80, 160}.
- Stratified paired bootstrap (B = 2000); CVaR per arm then differenced.
- No formal IUT for Γ (different statistical quantity than FAIR Δ).

---

## Primary verdicts (locked)

| N | Contrast | Γ obs | 95% CI | verdict |
|---|---|---:|---:|---|
| 80 | Γ_4 | +0.000718 | [−0.000350, +0.001671] | not significant |
| 80 | Γ_5 | +0.000413 | [−0.000660, +0.001337] | not significant |
| **160** | **Γ_4** | **−0.002767** | **[−0.004364, −0.001074]** | **significant: spatial reduces visibility gap** |
| **160** | **Γ_5** | **−0.002469** | **[−0.004414, −0.000516]** | **significant: spatial reduces decentralization cost** |

Secondary horizons amplify both effects at N=160; N=80 shows no significant
Γ at any of {5, 10, 20, 100} but with opposite sign.

---

## Architectural ranking (U1-specific, descriptive)

By CVaR₀.₁₀ of ρ under D-spatial at N=160: G3 (0.9882) ≈ C3-greedy (0.9881) ≈
L3 (0.9844) ≫ C1 (0.9699). L3 catches up with C3-greedy under D-spatial.

---

## Exclusions / validity

- 0 exclusions (all 3200 rows valid).
- 0 heavy scenarios triggered at damage_fraction = 0.20.
- 100% recovery to 0.95 by T=100 across all cells.
- FAIR-style conditional valid fraction = 1.00 in every cell.

---

## FAIR vs U1 positioning (reference only, non-causal)

- U1 is urban-logistic-specific. Topology effects between FAIR
  (hierarchical, dense) and U1 (urban) are **not** causally attributed.
- FAIR margins (0.002, 0.003) appear only as reference tolerances in U1.
- U1 primary contrasts Γ measure a different statistical quantity than
  FAIR Δ; no IUT applied to Γ with FAIR margins.

---

## Reproducibility

- Protocol: `docs/U1_Protocol_v1_1.md`.
- Config SHA-256: recorded in `results/aggregated/article4/U1_reproducibility.json`.
- Pre-production commit: `fc3a900`.
- Raw: `results/raw/article4/U1/raw_results.csv` (3200 rows).
- Aggregated: 7 CSV/JSON files under `results/aggregated/article4/U1_*`.
- Figures: 20 files (5 figs × 2 lang × 2 fmt) under `results/figures/article4/U1_fig*`.
- Full report: `docs/U1_production_results.md`.

---

## Blocked (unchanged)

- Extended U1 6400-run per-subtype design.
- New RL training.
- Public GitHub/Zenodo release.
- Article rewrite.

---

Погорєлов С.В. / Яновський О.В. / НТУ "ХПІ" / 2026-12-07
