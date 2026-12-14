# U1 Protocol v1.1 — Urban Logistics, Controlled D-random vs D-spatial (approved for implementation)

**Status:** APPROVED Protocol for implementation. Production of 3200 runs
is **pre-authorised** after unit/smoke tests pass and protocol/config/code
are committed to Git (approval letter 7e8b44b8, 2026-12-07).
**Date:** 2026-12-07.
**Supersedes:** U1 Protocol v1.0 (`docs/U1_Protocol_v1_0.md`, Project doc `claude/U1_Protocol_v1_0.md`).
**FAIR:** closed. No FAIR rerun, no new FAIR experiments.
**Blocked:** new RL training; extended 6400-run per-subtype design; public GitHub/Zenodo release.
**Position:** U1 is the LAST experimental block of Article 4.

---

## 0. Research question and controlled design

**Research question.** On fixed stylized urban logistic networks, does
spatially correlated disruption change the decentralization cost (L3 vs
C3-greedy) and the visibility effect (G3 vs L3), relative to independent
uniform disruption, holding network topology, roles, capacities, source /
sink sets, and total damage magnitude fixed?

**Primary contrast (confirmatory per cell):**

- `Γ_4(T=100) = Δ_4(D-spatial, T=100) − Δ_4(D-random, T=100)` for N ∈ {80, 160}
- `Γ_5(T=100) = Δ_5(D-spatial, T=100) − Δ_5(D-random, T=100)` for N ∈ {80, 160}

where `Δ_4(D, T) = CVaR_0.10(ρ_T | G3, D) − CVaR_0.10(ρ_T | L3, D)` and
`Δ_5(D, T) = CVaR_0.10(ρ_T | C3-greedy, D) − CVaR_0.10(ρ_T | L3, D)`.

**Secondary / exploratory contrasts.** `Γ_4(T)` and `Γ_5(T)` at
T ∈ {5, 10, 20}; `Δ_overall = L3 − C1` under each regime; `τ_95`, `L_T`,
`Q(1)`, spatial diagnostics.

**No FAIR hypothesis repetition.** FAIR margins (0.002, 0.003) are
**reference tolerances** for reporting, not preregistered dichotomous rejection
rules for U1.

**No formal IUT for Γ-contrasts.** `Γ` measures a different statistical
quantity (difference-of-differences) than FAIR `Δ`; the FAIR margins do not
map to it.

**No causal topology claim.** U1 does not interpret FAIR-vs-U1 differences as
topology effects. The controlled contrast inside U1 isolates spatial
correlation.

---

## 1. Urban network generator

### 1.1. Grid-level scaling note

Varying N also varies the number of districts (K_d = max(3, round(N/40))),
which is a property of the specified urban structure. The U1 primary contrast
Γ is a difference-of-differences **within the same (N, K_d) pair**, so this
scaling does not confound Γ; but any cross-N comparison in U1 reports the
specified (N, K_d) couple together, not N alone.

### 1.2. Exact node counts (REQUIRED)

- **N = 80**, K_d = 3 districts → **27 / 27 / 26** nodes per district.
- **N = 160**, K_d = 4 districts → **40 / 40 / 40 / 40** nodes per district.

The split is deterministic (largest remainder): first (N mod K_d) districts
get ceil(N / K_d), the rest get floor(N / K_d). Guarantees exactly N nodes.

### 1.3. Node layout

- Place K_d district centers uniformly over the unit square [0, 1]²
  (deterministic seed from `cell_key || base_scenario_id || "centers"`).
- For each district, generate its `N_d` nodes via Poisson-disk sampling in
  that district's Voronoi cell:
  - Min distance between samples: `r_min = 1 / (2 * sqrt(N))`.
  - Sampling budget: up to 30 · N_d attempts; residual slots are filled with
    uniform rejection sampling in the Voronoi cell to guarantee exactly N_d
    points per district.
- Record `node_coords[node_id] = (x, y)` and `district_id[node_id] ∈ {0..K_d−1}`.

### 1.4. Node roles (integer, largest-remainder)

Within each district (`N_d` nodes), split into integer counts by Hamilton
largest-remainder method on fractions 0.15 / 0.60 / 0.25:

- `n_supplier_d = round(N_d * 0.15)` initial, corrected to preserve the sum
- `n_consumer_d = round(N_d * 0.60)` initial
- `n_intermediate_d = N_d − n_supplier_d − n_consumer_d − 1` (−1 for the district hub)
- Enforce `n_supplier_d ≥ 1` and `n_consumer_d ≥ 1` by shifting from
  `n_intermediate_d` when needed.

Within each district:
- **District logistic hub** = node with maximum intra-district degree in the
  k-NN subgraph (§1.5.a). Tie break: smallest (x + y).
- **Suppliers** (`n_supplier_d`): among the remaining nodes, pick those with
  minimum distance to the boundary of the unit square `[0,1]²`. Tie break:
  smallest node_id.
- **Consumers** (`n_consumer_d`): among the remaining nodes, pick those with
  minimum distance to the district centroid. Tie break: smallest node_id.
- **Intermediate**: all leftovers.

Then one **central depot** (city-wide): among the K_d district hubs, pick
the one with the highest `(intra_degree + arterial_degree)`.

### 1.5. Edge generation

**a. Intra-district (k-NN).** For each district independently, build a 4-NN
undirected graph on its nodes (Euclidean distance; deterministic ties by
node_id). Replace each undirected edge with two directed edges (both
directions). Edge set: `E_intra`.

**b. Arterial edges (inter-district).** Compute a minimum-spanning tree
(MST) on the complete graph of K_d district hubs with Euclidean weights.
MST uses `K_d − 1` edges. Add **shortcut arterials** up to the limit of
remaining unique hub pairs:

- Available unique hub pairs after MST: `C(K_d, 2) − (K_d − 1)`.
- For K_d = 3: 3 − 2 = **1 extra unique pair** available.
- For K_d = 4: 6 − 3 = **3 extra unique pairs** available.
- Rank remaining pairs by combined hub degree, descending; take the top
  `min(K_d − 2, available)` (K_d=3 → 1; K_d=4 → 2).
- All arterial edges are directed bidirectional.

Edge set: `E_arterial`. Guaranteed: all arterials have distinct endpoint pairs.

**c. Reserve backup links.** Defined by main edge count:
`n_reserve = round(0.05 * |E_intra ∪ E_arterial|)`. Linear, not quadratic.
Pick `n_reserve` (supplier_i, consumer_j) pairs across districts with
`district_id[supplier_i] ≠ district_id[consumer_j]`, ranked by Euclidean
distance descending (longest first); add one directed edge supplier → consumer
per pair. Tie break: lexicographic (supplier_id, consumer_id).
Deduplicated so that no reserve edge coincides with an existing edge.

Edge set: `E_reserve`. Final `E = E_intra ∪ E_arterial ∪ E_reserve`.

### 1.6. Capacity assignment

- `c_intra(e) = c_base` (default c_base = 100).
- `c_arterial(e) = 2 * c_base`.
- `c_reserve(e) = 0.5 * c_base`.
- `c_supplier_node = c_base` (node supply).
- `c_consumer_node = c_base` (node demand).
- Totals per architecture kept identical as in FAIR (K agents share the fixed
  repair budget `mu=1`).

### 1.7. F_0 > 0 and directed graph correctness

For each generated graph:
- `F_0 = max_flow(super_source → suppliers → ... → consumers → super_sink)`.
  If `F_0 == 0` (unreachable), the generator **retries** with the next seed
  offset (same `base_scenario_id`, derived key suffixes "centers_v2",
  "centers_v3", ...) until `F_0 > 0` or 10 retries exhausted (then raise).
- Assert graph is a valid `nx.DiGraph` with no self-loops and `N` nodes.
- Assert at least one supplier and one consumer across all districts.

### 1.8. Persistence per graph

Per base_scenario_id, serialize:

- `node_coords: dict[int, (float, float)]`
- `district_id: dict[int, int]`
- `node_role: dict[int, str]` ∈ `{hub, central_depot, supplier, consumer, intermediate}`
- `edge_type: dict[(int, int), str]` ∈ `{intra, arterial, reserve}`
- `edge_capacity: dict[(int, int), float]`
- `F_0: float`
- `graph_fingerprint: str = SHA-256(sorted_nodes || sorted_edges || roles || capacities)`

---

## 2. Disruption generator — controlled equal-m

Let **m = floor(0.2 · N)**: m = 16 for N=80; m = 32 for N=160.
Every regime produces exactly m unique damaged nodes.

### 2.1. D-random

Uniform without-replacement sample of m distinct nodes.

### 2.2. D-cluster

Pick a random center `(x_c, y_c)` uniform over `[0, 1]²` (deterministic seed).
Sort all nodes by `(Euclidean_distance_to_center, node_id)`; damage the m
nearest.

### 2.3. D-arterial

Pick a random arterial edge `e_a` uniformly from `E_arterial` (deterministic
seed). Sort all nodes by `(distance_from_segment(e_a), node_id)`; damage the m
nearest.

### 2.4. D-district (CORRECTED sort key)

Pick a random district `d` uniformly from `{0..K_d−1}` (deterministic seed).
Sort all nodes by `(indicator(district_id[i] != d),
distance_to_district_hub(d), node_id)`; damage the first m. Indicator being
zero gives chosen-district nodes top priority. Spill overflow goes to the next
nearest district naturally (indicator becomes 1, but distance ordering within
indicator=1 stays).

### 2.5. Deterministic tie-breaking

All geometric distance comparisons break ties by `(distance, node_id)` tuple
(secondary key `node_id` ascending). When multiple centers / arterials /
districts could be picked at equal probability, the deterministic seed picks
exactly one.

### 2.6. Persistence per disruption

- `disruption_regime ∈ {random, cluster, arterial, district}`
- `disruption_center or arterial_edge or chosen_district_id`
- `damaged_nodes: list[int]` of exactly m ids
- `damaged_by_role: dict[str, int]`
- `F_0` (pre-disruption, from §1.7)
- `F_damaged: float` = max_flow after applying node failures
- `Q(1): float` = initial normalized functionality after disruption (= F_damaged / F_0)
- **Spatial diagnostics**:
  - `mean_pairwise_distance_failed: float`
  - `distance_to_nearest_arterial_mean: float` (mean over damaged nodes of distance to any arterial segment)
- `disruption_fingerprint: str = SHA-256(regime || chosen_target || sorted(damaged_nodes))`

### 2.7. No post-hoc tuning

Spatial regimes are **not** re-sampled or rejected based on observed recovery
outcomes. Every scenario's disruption is the first draw from its seed.

---

## 3. Heavy-scenario recovery — MANDATORY (§4.3 clarified)

### 3.1. Correct scope statement (supersedes v1.0 §4.3)

If `F_0 > 0` and nodes are repairable, a zero initial functionality
(`Q(1) = 0`) does **not** make recovery impossible. The algorithm must
continue repair steps while repairable targets remain and while the repair
budget is non-zero, regardless of whether any single step offers a positive
marginal flow gain.

### 3.2. Required verifications

Each of `{C1, C3-greedy, G3, L3}` must produce a defined `ρ` under:

- **Full source destruction**: all initial suppliers in the damaged set.
- **Full sink destruction**: all initial consumers in the damaged set.
- **Q(1) = 0**: initial functionality zero post-disruption.
- **All candidate marginal gains equal zero**: no single-step repair offers
  positive immediate flow; algorithm must still select a repair per fixed
  tie-break rule if a repairable target exists.
- **Reconnection**: repaired suppliers / consumers must reconnect to
  super-source / super-sink; verify flow is restored once connectivity returns.

In all repairable control scenarios, the test verifies **actual flow
restoration** (`Q(T=100) > 0` after sufficient repair), not merely absence
of exceptions.

### 3.3. L3 information isolation

L3 must **not** receive additional global information to escape the
zero-functionality state. Its local-visibility (r=2) constraint remains
in effect throughout.

### 3.4. Runner isolation

FAIR runner semantics are not changed. All U1-specific behavior lives in
`src/experiments/u1_runner.py` and new generator / disruption modules. The
unit test `test_u1_fair_nonregression.py` asserts FAIR raw CSV byte-identical
reproducibility on the existing FAIR config.

---

## 4. Statistical plan (controlled)

### 4.1. Primary vs secondary

- **Primary (confirmatory)**: `Γ_4(T=100)` and `Γ_5(T=100)` for N ∈ {80, 160}
  → 4 primary comparisons.
- **Secondary / exploratory**: `Γ_4(T)`, `Γ_5(T)` at T ∈ {5, 10, 20};
  `Δ_overall`, `τ_95`, `L_T`, `Q(1)`, spatial diagnostics.

### 4.2. Reference tolerances

FAIR margins: **reference tolerances only**, used in descriptive reporting
("Γ exceeds FAIR tolerance of 0.003 at ..."). Not used as preregistered
reject/not-reject decisions.

### 4.3. Stratified paired bootstrap

Preserve spatial subtype strata within D-spatial on every resample:

- Inside D-spatial, the 200 scenarios split 67 / 67 / 66 across D-cluster /
  D-arterial / D-district.
- **Stratified sampling**: each bootstrap replicate resamples 67 base_scenario_ids
  with replacement from the D-cluster stratum, 67 from D-arterial, 66 from
  D-district. The same index drawn from D-cluster is used for all
  architectures and both regimes (D-random's 200 scenarios inherit the same
  base_scenario_id pool per `base_scenario_id`).
- B = 2000 replicates.
- Deterministic bootstrap seed per contrast: `SHA-256(cell_key || contrast_name || "bootstrap_v1_1")`.
- Shared index sequence across all 4 architectures and both regimes within
  one replicate.

### 4.4. CVaR per arm, then Γ

Within one bootstrap replicate:

1. Draw 200 base_scenario_ids (stratified for D-spatial, matched index for D-random).
2. For each of the 8 arms (4 archs × 2 regimes), compute `CVaR_0.10(ρ[T])`
   from the resampled ρ values of that arm.
3. Form `Δ_4(D-spatial) = CVaR(G3, D-spatial) − CVaR(L3, D-spatial)`; same
   for D-random. Form `Γ_4 = Δ_4(D-spatial) − Δ_4(D-random)`.
4. Similarly for `Γ_5`.

**Do not** compute CVaR of individual paired differences `Δ_i = ρ_{G3,i} − ρ_{L3,i}`
and bootstrap those. CVaR is applied per arm to the ρ distribution, as in
FAIR.

### 4.5. CI reporting

- Primary CI: percentile paired-bootstrap, 2.5–97.5.
- One-sided bounds at 5% and 95% reported alongside.
- Point estimate `Γ_obs` from the full sample.

### 4.6. Sensitivity

- Exact ES (variant B): paired bootstrap with the same scheme using ES
  variant B as the summary.
- FAIR-style conditional: restrict to the shared admissible set of
  base_scenario_ids valid in both regimes (both have supplier + consumer
  surviving). Reported as supplementary.
- Regime-specific conditional descriptives (not used in `Γ`).
- Pessimistic 0 and 1/(T+1) sensitivity per arm.
- Boundary-centered 1/(B+1) p-proxy and Holm — **sensitivity only**, no
  FWER control claim.

### 4.7. Primary sample

Primary analysis includes **all repairable scenarios with F_0 > 0** per
§3.1.

---

## 5. Implementation plan

Files to be added:

- `src/network/generators/urban.py` — §1 generator.
- `src/disruptions/urban_spatial.py` — §2 four-regime disruption class.
- `src/experiments/u1_runner.py` — §3.4 isolated runner + adapter.
- `src/analysis/u1_analysis.py` — §4 stratified paired bootstrap + Γ pipeline.
- `config/series_U1.yaml` — experimental grid.
- `scripts/u1_production_chunked.py` — chunked production driver (mirrors `scripts/fair_production_chunked.py`).

Tests in `tests/`:

1. `test_urban_generator_counts.py`: exact node counts (80 = 27+27+26; 160 =
   40+40+40+40); exactly K_d − 1 MST edges; shortcut arterials at most the
   available limit; no duplicate arterial pairs; `|E_reserve| ==
   round(0.05 * |E_intra ∪ E_arterial|)`.
2. `test_urban_generator_determinism.py`: two independent processes produce
   identical `graph_fingerprint` for same `base_scenario_id`; F_0 > 0 after
   at most 10 retries.
3. `test_urban_disruption_equal_m.py`: for all 4 regimes and both N,
   `|damaged_nodes| == m` on 200 scenarios each; all ids distinct.
4. `test_urban_disruption_subtype_sortkey.py`: D-district damages a
   maximum-priority set from the chosen district; D-cluster forms a disc;
   D-arterial clusters around the chosen corridor; tie-breaking
   deterministic across runs.
5. `test_u1_shared_graph.py`: for every base_scenario_id, graph_fingerprint
   identical across all 8 arms (4 archs × 2 regimes).
6. `test_u1_disruption_shared_across_archs.py`: disruption set identical
   across all 4 architectures within one (base_scenario_id, regime).
7. `test_u1_repair_budget.py`: at most mu nodes repaired per step across all
   architectures; aggregate repair timesteps correct.
8. `test_u1_heavy_scenarios.py`: §3.2 scenarios each produce a defined `ρ`,
   verify flow actually restored for repairable scenarios, zero-gain repair
   continues per tie-break while targets remain.
9. `test_u1_stratified_bootstrap.py`: stratified paired bootstrap preserves
   67/67/66 strata on every replicate; shared index sequence across arms;
   deterministic seed reproducible across runs.
10. `test_u1_fair_nonregression.py`: re-running
    `src.experiments.fair_runner.run_fair_series` with the stored FAIR
    `config/series_FAIR.yaml` and same raw scenarios produces byte-identical
    `FAIR_descriptive_statistics.csv` and `FAIR_contrasts.csv` as currently
    committed.

Smoke runs: 2 cells × 4 architectures × 4 regimes × M = 10 = 320 runs; then
same with M = 25 = 800 runs if needed. Exits on any failed test / invariant.

---

## 6. Production authorization (CONFIRMED)

Per approval letter 7e8b44b8 (2026-12-07):

- Production of U1 **3200 runs is pre-authorised** after:
  - all unit tests pass,
  - smoke runs pass,
  - all protocol / config / code / tests are committed to Git on `article4/fair`.
- No further approval cycle is required for the 3200-run primary
  production.
- If a serious methodological problem is discovered, notify before starting.
- After production start, no post-hoc changes to sample size, scenarios,
  hypotheses, or primary contrasts.

---

## 7. Deliverables after production

1. `claude/U1_production_results.md` — main report.
2. `docs/U1_production_results.md` — in-repo copy.
3. Raw: `results/raw/article4/U1/raw_results.csv` (3200 rows).
4. Aggregated:
   - `U1_descriptive_statistics.csv`
   - `U1_Delta_per_regime.csv` (Δ_4(D), Δ_5(D) per cell per regime per horizon)
   - `U1_Gamma_contrasts.csv` with paired CI for all horizons
   - `U1_early_cvar_and_cumloss.csv`
   - `U1_heavy_scenarios_analysis.csv`
   - `U1_conditional_sensitivity.csv`
   - `U1_ES_variantB_sensitivity.csv`
   - `U1_recovery_time_and_censoring.csv`
   - `U1_spatial_diagnostics.csv`
5. Bilingual figures PNG + PDF for key visualizations.
6. Sample urban graph + disruption footprint illustrations (one per regime for each N).
7. `results/aggregated/article4/U1_reproducibility.json` with config hash,
   graph fingerprints, bootstrap seeds, source file hashes.
8. `docs/Math_Spec_Article_4_Patch_v4_11.md` — integrated spec patch locking
   U1 results (follows v4.10.2).

Погорєлов С.В. (`svpog`) / Яновський О.В. / НТУ "ХПІ" / 2026-12-07.
