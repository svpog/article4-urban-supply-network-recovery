# Patch v4.10 — Lock FAIR v1.2 production results into Math Spec Article 4

**Status:** locking patch (stabilizes Article 4 spec against commit `ab17afb` FAIR production results, run `20261206`).  
**Scope:** amendments to §5 (metrics), §6.5 (post-disruption convention), §7.3–§7.4 (architecture tests) and the main results table.

---

## §5 — Metrics amendments

### §5.1 CVaR formulation

Replace the earlier illustrative statement «pessimistic CVaR provides a lower bound on conditional CVaR of magnitude ≤ 0.008» with:

> Pessimistic augmentation (floor ∈ {0, 1/T}) is a **sensitivity** variant, not a bound; whether its Δ magnitudes are larger or smaller than conditional CVaR Δ depends on the exclusion fraction and whether the two arms exclude the same scenarios. FAIR production (hier N=200, 4.5 % excluded): Δ₅_conditional = +0.00373, Δ₅_pess_1/T = +0.00183. Pessimistic *decreases* the magnitude here.

### §5.2 Formal CVaR variants shipped in v1.2 analysis

- **Variant A** (primary): conditional CVaR₀.₁₀ with floor 0, over valid scenarios only.
- **Variant B** (sensitivity): exact empirical Expected Shortfall (Rockafellar–Uryasev) with fractional interpolation.
- **Variant C_1/T, C_0**: pessimistic CVaR with excluded scenarios set to 1/T or 0 resp.

### §5.3 Decision rule

- Primary CI: paired bootstrap, 10 000 shared-index resamples of pair differences.
- p_proxy: for NI_upper: P(Δ_boot ≥ +margin); for NI_lower: P(Δ_boot ≤ −margin); for TOST equivalence: max of the two one-sided p-proxies.
- Holm step-down within each cell (7 members, α=0.05).
- Global rule: IUT across the 10 cells (reject H5 globally iff every cell has upper_95 ≤ margin).

---

## §6.5 — Post-disruption convention

Remove earlier inline example «0.008». Keep the formula

ρ_post = ((T+1)·ρ_code − 1) / T

and state that `rho_post_disruption_med` in `FAIR_descriptive_statistics.csv` is computed as `mean(Q[1:T])` (consistent with formula above in expectation). Post-disruption resilience is **sensitivity**, not primary.

---

## §7.3 — Architecture tests (locked)

- **C1** (K=1, centralized, token coordinator): historical single-agent runner equivalent; verified `max_diff = 0.0` on 34 scenarios.
- **L1** (K=1, local): historical single-agent runner equivalent; verified `max_diff = 0.0` on 34 scenarios.
- **C3-static** (K=3, central greedy static): equivalent to offline oracle + TokenCoordinator with tie-break `sorted(int)`; verified 20/20 scenarios.
- **C3-greedy** (K=3, central greedy virtual update): extends C3-static with per-step reallocation.
- **G3** (K=3, global-visibility, decentralized consensus): shares global information; tie-break differs from C3-static → composite contrast Δ₃.
- **L3** (K=3, local-visibility, decentralized): information restricted to r=2 neighborhood.

---

## §7.4 — Hypothesis set (locked, 7 contrasts)

| Contrast | Pair (A − B) | Kind | Margin | Semantics |
|---|---|---|---|---|
| Δ₁ | C3-static − C1 | superiority | — | 3-arm centralized ≻ 1-arm centralized |
| Δ₂ | C3-greedy − C3-static | NI_lower | 0.002 | Virtual update is not harmful |
| Δ₃ | G3 − C3-static | equivalence (TOST) | 0.002 | Decision-locus + tie-break composite |
| Δ₄ | G3 − L3 | equivalence (TOST) | 0.002 | Visibility effect at K=3 |
| Δ₅ | C3-greedy − L3 | NI_upper | 0.003 | Equal-capacity decentralization cost |
| Δ₆ | L3 − L1 | superiority | — | 3-arm local ≻ 1-arm local |
| Δ₇ | C3-greedy − L1 | superiority | — | Centralized greedy ≻ local baseline |

---

## Locked main results table (CVaR₀.₁₀ conditional)

See `claude/FAIR_production_results.md` §1 for the 6×10 table; this row set is the authoritative one for the Article 4 main results section.

---

## Locked global verdicts (FAIR v1.2)

| Hypothesis | Verdict | Detail |
|---|---|---|
| Δ₁, Δ₆, Δ₇ (superiority) | ✅ confirmed 10/10 cells | — |
| Δ₂ (NI_lower, 0.002) | ✅ confirmed 10/10 cells | — |
| Δ₃ (TOST, 0.002) | ⚠️ 9/10 cells; fails hier N=30 | Composite contrast |
| Δ₄ (TOST, 0.002) | ⚠️ 7/10 cells; fails hier N=30, 160, 200 | Visibility matters at scale |
| **Δ₅ (NI_upper, 0.003)** | **⚠️ 8/10 cells; fails hier N=160, 200** | **IUT global: `not_confirmed_globally`** |

---

## Reproducibility

- Protocol commit: `ab17afb` (FAIR v1.2)
- Run: `20261206`
- Config hash: see `results/aggregated/article4/FAIR_reproducibility.json`
- Raw: `results/raw/article4/FAIR/raw_results.csv` (12 000 rows)
- Aggregated: `results/aggregated/article4/FAIR_*.csv|json`
- Figures: `results/figures/article4/FAIR_fig*_{uk,en}.png`

Погорєлов С.В. / Яновський С.С. / НТУ "ХПІ" / 2026-12-07
