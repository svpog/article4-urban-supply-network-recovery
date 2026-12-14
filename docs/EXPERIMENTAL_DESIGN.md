# Experimental design

Two matched series, FAIR and U1, plus five historical configuration
studies M0–M3 and I1 used only for design-stage evidence (§6.1).

## FAIR — matched comparison of recovery architectures

Protocol `v1.2` frozen before production (lock `ab17afb`, production
snapshot `efe880c`). The analysis was corrected in v10.1 (`a75e702`)
and v10.2 (`68f42df`); the v10.2 aggregation is canonical for the
paper and this release.

**Cell = (topology, N).** Ten cells:

- hierarchical: N = 30, 50, 80, 120, 160, 200 (six cells)
- dense: N = 30, 50, 80, 120 (four cells)

Each cell holds 200 base scenarios; each base scenario is run under all
six architectures (C1, L1, C3-static, C3-greedy, G3, L3) → 12 000
planned runs. Nodes fail independently with `p = 0.20`; the realized
number of failed nodes is random. The seed base for FAIR is `10000`.
Scenario seed, network seed and disruption seed are deterministic
functions of `(cell_index, scenario_index, FAIR_seed_base)`. All six
architectures receive **the same undamaged network and the same damage
realization**; one architecture cannot alter another's input.

**Admissibility.** The primary FAIR population conditions on survival
of at least one supplier and one demand node after damage. 48 base
scenarios (288 architecture-specific runs) are excluded on this rule,
all in the hierarchical family; the condition is scenario-level and
shared by all six arms. 1 952 base scenarios are eligible (11 712 runs).

**Horizons.** Primary `T = 100`; exploratory `T = 5, 10, 20` are
truncations of the same trajectories, not additional simulations.

### Hypotheses and decision rules at T = 100

| ID | Signed contrast | Criterion | Required bounds |
|----|-----------------|-----------|-----------------|
| H1 | Δ₁ = J(C3-static) − J(C1) | superiority | L5 > 0 |
| H2 | Δ₂ = J(C3-greedy) − J(C3-static) | non-inferiority | L5 > −0.002 |
| H3 | Δ₃ = J(G3) − J(C3-static) | equivalence | L5 > −0.002, U95 < +0.002 |
| H4 | Δ₄ = J(G3) − J(L3) | equivalence | L5 > −0.002, U95 < +0.002 |
| H5 | **Δ₅ = J(C3-greedy) − J(L3)** | **non-inferiority (primary)** | **U95 < 0.003** |
| H6 | Δ₆ = J(L3) − J(C1) | superiority | L5 > 0 |
| H7 | Δ₇ = J(L3) − J(L1) | superiority | L5 > 0 |

L5 / U95 are the 5th / 95th percentiles of the paired bootstrap
distribution (B = 2000, resampling on common base scenarios with
replacement; CVaR is computed separately per arm within each replicate,
then differenced). Nominal cell-level significance level is 10 %
one-sided for superiority / non-inferiority, 10 % two-sided for
equivalence.

**Global H5.** Intersection-union: all ten cells must satisfy U95 <
0.003. Observed: 8 / 10 pass (hierarchical N = 160 and N = 200 fail).
Global non-inferiority is therefore not confirmed.

## U1 — Urban logistics spatial-damage extension

Protocol `v1.1` (commit `fc3a900`), initial production `dda3c3b`,
correction note `8168de5`, **final statistical patch v11.2.1**.

**Cells.** N ∈ {80, 160}. `K_d = max(3, round(N / 40))` districts
(3 at N = 80; 4 at N = 160). Minimum-distance sampling with
`r_min = 1 / (2 √N)` inside Voronoi regions, uniform rejection beyond
the sampling budget. Deterministic retries on degenerate graphs.
Intra-district 4-NN connectivity made bidirectional. Roles (hub,
supplier, consumer, intermediate, central depot) assigned with target
fractions ≈ 15 % suppliers, 60 % consumers. Inter-district arterials
are the Euclidean MST on hubs plus 1 (N=80) or 2 (N=160) additional
hub-pair shortcuts. 5 % of intra-district + arterial arcs are reserve
links from suppliers to consumers in different districts. Capacity
parameters: 100 (intra-district + terminals), 200 (arterials), 50
(reserves).

**Architectures.** Four: **C1, C3-greedy, G3, L3** (per Table 2 of the
paper, aligned with FAIR). The initial U1 production erroneously
configured C1 and C3-greedy as `coord_greedy + token`; a corrective
computation replaced the 1 600 affected runs with `offline_oracle +
token` (C1) and `offline_oracle + central_planner` (C3-greedy). The
retained 1 600 G3 / L3 runs were **not touched**; graph and damage
fingerprints were verified identical across all 800 pairs.

**Damage regimes.** Two:

- **D-random** — uniform sampling without replacement of
  `m = floor(0.20 N) = 16` (N=80) or `32` (N=160) failed nodes.
- **D-spatial** — a fixed mixture of three subtypes:
  - cluster: 67 scenarios — `m` nearest nodes to a uniformly sampled
    point;
  - arterial: 67 — `m` nearest nodes to a randomly chosen arterial
    segment;
  - district: 66 — a selected district first, then ascending distance
    to its hub.

The same undamaged graph is used in both regimes for the same base
scenario id; the two realizations do not necessarily contain the same
facilities. Distance ties are broken by ascending integer node id.

**Admissibility.** U1 admits all repairable scenarios with `F₀ > 0`,
including `Q(1) = 0`. In production none of the 3 200 runs had
`Q(1) < 0.5` (minimum `Q(1) = 0.5` at N=80 D-random; `Q(1) = 0.625` at
N=160 D-spatial).

**Primary comparisons.** Four:

```
Γ_k(T) = Δ_k(D_spatial, T) − Δ_k(D_random, T),   k ∈ {4, 5}, T = 100,
Δ_4(d, T) = J(G3,         d, T) − J(L3, d, T),
Δ_5(d, T) = J(C3-greedy,  d, T) − J(L3, d, T).
```

at (N = 80, T = 100) and (N = 160, T = 100).

**Bootstrap.** Stratified paired, B = 2 000, strata 67 (cluster) / 67
(arterial) / 66 (district). Same stratified index sequence applied to
all four architectures and both regimes within each replicate. CVaR is
computed separately per (arm, regime) and then differenced. Primary
per-cell seed:

```
cell_seed(cell_key, name, suffix='bootstrap_v1_1')
    = int.from_bytes(sha256(f"{cell_key}|{name}|{suffix}").digest()[:4], 'big')
```

where `cell_key = f"urban_N{N}"` and `name = f"{contrast}_T{T}"`.

**No FAIR margins** are applied to the Γ contrasts. The four primary
intervals are **individual nominal**; no joint error control across the
four is claimed.

## Historical configuration studies M0–M3, I1

Treated as design-stage evidence, not independent confirmatory
replications. Described in §6.1 of the paper.

- **M0** (N=50, K=1): finite-radius flow evaluation for single-agent
  recovery — RIG curves for r ∈ {0, 1, 2, 3, ∞}. Motivates r = 2.
- **M1** (N=50, K=3, r=2): comparison of four strategies (random,
  local_greedy, centrality, coord_greedy). Coord_greedy wins in all
  four topologies.
- **M2** (K ∈ {1, 2, 3, 5, 10}): K-scaling under token coordination.
  Saturation threshold 0.002 per added agent → K* = 2 (dense, hub),
  K* = 5 (hierarchical, reserved). K = 3 is a compromise.
- **M3** (K=3, r=2): coordination comparison — independent vs. token
  vs. auction vs. broadcast. Token selected for its explicit mutex
  rule (not for demonstrated communication savings).
- **I1** (K=3, r=2 vs r=∞): paired visibility contrast. All four 95 %
  intervals contain zero; the hub cell has nominal Wilcoxon p ≈ 0.01
  despite its CVaR contrast interval straddling zero.

These historical runs use different protocols, different seeds and
different populations from FAIR. The comparison in §6.1 is **descriptive**;
no statistical test of the historical vs. FAIR difference is implied.
