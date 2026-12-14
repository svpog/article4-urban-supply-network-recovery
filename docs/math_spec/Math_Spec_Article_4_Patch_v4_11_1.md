# Patch v4.11.1 — U1 correction note (follows v4.11)

**Status:** short correction note; not a new production report.
**Scope:** fixes per audit letter 05badd7e (2026-12-07).
**Protocol v1.1 (`fc3a900`), raw data (`dda3c3b`), hypotheses, sample size, primary contrasts — unchanged.**
**Supersedes:** scientific wording and secondary interpretations in v10.0 U1 report for the items below.

## Fixed items

1. τ_95_med table regenerated from CSV (several v10.0 entries were wrong).
2. L_T claim "K=3 ≤ 0.46 everywhere" retracted; L3 N=160 has L_T med 0.75 / 0.58.
3. "CVaR lower under D-spatial for all configs at N=160" retracted; L3 N=160 CVaR is slightly HIGHER under D-spatial (0.9839 → 0.9844).
4. Γ interpretation: negative Γ = contrast reduction, NOT equivalence or NI. L3 is NOT claimed practically equivalent to G3 / C3-greedy. Relative reductions are descriptive ratios.
5. "In FAIR there was no Γ" — any wording implying Γ existed in FAIR is retracted.
6. Primary = 4 contrasts at T=100; secondary = 12 at T∈{5,10,20}. Percentile CIs are individual, NOT simultaneous / multiplicity-adjusted. Non-significant CI ≠ equivalence.
7. Spatial diagnostics report n=200 independent base scenarios per (N, regime).
8. Absence of heavy scenarios in production is not an empirical verification; heavy-scenario behaviour is tested only by control unit tests.
9. Mechanistic explanations stay as possible mechanisms, not causal.
10. Repair-budget invariant `|R_t| ≤ K·μ` verified True for all 3200 rows.
11. Metadata preserves both `preproduction_commit = fc3a900` and `production_commit = dda3c3b` separately; correction commit added after this patch is committed.

## Supplementary artifacts added in v11.1

- `U1_S_per_arch_v11_1.csv` — per-architecture regime effect S_A(T) with CI (conditional and ES variant B).
- `U1_Gamma_overall_v11_1.csv` — Γ_overall (L3 − C1 regime effect) with CI.
- `U1_Omega_cross_cell_v11_1.csv` — Ω_k = Γ_k(N=160) − Γ_k(N=80) cross-cell interaction, independent-cell resampling.
- `U1_uppertail_cumloss_Gamma_v11_1.csv` — (T+1)·Γ upper-tail cumulative loss interaction.
- `U1_trajectory_check_v11_1.csv` — repair completion by T=20 vs T=100 (max τ₉₅ reaches 27).
- `U1_damaged_roles_v11_1.csv` + `U1_damaged_roles_by_subtype_v11_1.csv` — role-level damage distribution per (N, regime) and per (N, subtype).
- `U1_repair_budget_check_v11_1.json` — budget invariant check.
- `U1_reproducibility_v11_1.json` — updated metadata.
- 14 figures (7 × 2 lang × 2 fmt = 28 files) under `results/figures/article4/U1_fig*_v11_1_{uk,en}.{png,pdf}`:
  Fig 1 Γ forest (no FAIR margins, common scale);
  Fig 2 (T+1)Γ upper-tail cumulative loss;
  Fig 3 Δ by regime with per-contrast reference margins;
  Fig 4 descriptive CVaR point plot (full y-scale);
  Fig 5 urban samples with consolidated legend;
  Fig 6 S_A per architecture;
  Fig 7 Ω_k cross-cell.

## Blocked (unchanged)

- Extended U1 6400-run per-subtype design
- New RL training
- Public GitHub/Zenodo release
- Article rewrite

---

Погорєлов С.В. / Яновський О.В. / НТУ "ХПІ" / 2026-12-07
