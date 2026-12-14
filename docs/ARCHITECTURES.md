# Recovery architectures

The paper compares six architectures; U1 uses four of them (C1, C3-greedy,
G3, L3). This document maps each to its implementation.

Each architecture is a triple `(K, r, decision rule)`:

- `K`  — repair slots per transition (1 or 3);
- `r`  — scoring radius in graph hops (`2` for finite, `∞` for full);
- decision rule — how a batch is selected from the failed set.

## C1 — Centralized single-slot baseline

| Attribute | Value |
|-----------|-------|
| K | 1 |
| r | ∞ |
| Agent | `src/recovery/agents/offline_oracle_agent.py` |
| Coordinator | `src/recovery/coordination/token.py` (no-op mutex at K=1) |
| Scoring | global flow gain g(v; B) from `src/network/flow.py` |
| Tie-breaking | ascending integer node ID |

The agent evaluates `F(B \ {v}) − F(B)` for every `v ∈ B` and selects
the maximum (ties broken by ID). Serves as the one-slot reference for
Δ₁, Δ₆, Γ_overall and the paper's primary non-inferiority ladder.

## L1 — Local single-slot baseline

| Attribute | Value |
|-----------|-------|
| K | 1 |
| r | 2 |
| Agent | `src/recovery/agents/local_greedy_agent.py` |
| Coordinator | `independent` (trivial at K=1) |
| Scoring | restricted flow gain `g_r(v; B)` on `W_r(v) = {u : d_U(u, v) ≤ 2}` |
| Tie-breaking | ascending integer node ID |

The local scoring network is built by breadth-first search in the
undirected representation of the retained topology, then capacities and
terminal connections are preserved on the induced subgraph. If the local
subgraph contains no supplier or no demand node, `F_r = 0`.

## C3-static — Full-info parallel, fixed state

| Attribute | Value |
|-----------|-------|
| K | 3 |
| r | ∞ |
| Agent | `src/recovery/agents/offline_oracle_agent.py` |
| Coordinator | `src/recovery/coordination/token.py` |
| Scoring | `g(v; B)` evaluated once on the shared state B at the beginning of the transition |
| Tie-breaking | ascending integer ID |

Three token-held slots select the top-3 candidates by `g(v; B)` without
any virtual state update. Logically equivalent to a static-ranked
selection of the first three distinct targets.

## C3-greedy — Central planner with virtual state

| Attribute | Value |
|-----------|-------|
| K | 3 |
| r | ∞ |
| Agent | `src/recovery/agents/offline_oracle_agent.py` |
| Coordinator | `src/recovery/coordination/central_planner.py` |
| Scoring | sequentially on virtual state `B^{(0)} = B`, `B^{(j)} = B^{(j-1)} \ {v_j}` |
| Tie-breaking | ascending integer ID |

Recomputes `g(v; B^{(j-1)})` after each selection within the batch.
Stronger within-batch planning than C3-static; identical repair budget.
This is the central planner referenced throughout §4.2 of the paper.

## G3 — Full-info distributed

| Attribute | Value |
|-----------|-------|
| K | 3 |
| r | ∞ |
| Agent | `src/recovery/agents/coordinated_greedy.py` |
| Coordinator | `src/recovery/coordination/token.py` |
| Scoring | `g(v; B)` at the fixed start-of-transition state |
| Tie-breaking | **seeded pseudo-random permutation** after a deterministic preliminary order |

Three agents each evaluate `g` on the full graph, in ascending agent-ID
order, excluding previously locked targets. The deliberate difference
from C3-static is the tie-breaking rule: G3 breaks ties with a seeded
random stream (per-transition seed), whereas C3-static and C3-greedy
use integer ID. This asymmetry is the reason Δ₃ and Δ₄ are
**composite** contrasts (scoring organization + tie rule), not isolated
isolations of the scoring radius.

## L3 — Local distributed (**primary rule of interest**)

| Attribute | Value |
|-----------|-------|
| K | 3 |
| r | 2 |
| Agent | `src/recovery/agents/coordinated_greedy.py` |
| Coordinator | `src/recovery/coordination/token.py` |
| Scoring | restricted `g_r(v; B)` on 2-hop neighborhood |
| Tie-breaking | ascending integer ID |

The paper's central candidate rule. Three agents in ascending ID order
each compute `g_r(v; B)` on their own candidate's restricted network,
exclude locked targets, and pick the highest-score admissible target
(including zero-gain ties). Proposition 1 proves that under the stated
deterministic-score / fixed-state / lock-only / integer-tie assumptions,
L3 selects the same batch as a static lexicographic ranking by
`κ_t(v) = (−g_r(v; B), id(v))`.

## Agent / coordination matrix summary

|            | token            | central_planner | independent | auction  | broadcast |
|------------|------------------|-----------------|-------------|----------|-----------|
| offline_oracle | **C1 (K=1)**, **C3-static (K=3)** | **C3-greedy (K=3)** | — | — | — |
| coord_greedy   | **G3 (K=3, r=∞)**, **L3 (K=3, r=2)** | (invalid: see §4.3) | — | M3 | M3 |
| local_greedy   | M3 | — | **L1 (K=1, r=2)** | — | — |

`central_planner` requires full information, so it does not combine
with `coord_greedy` (which has finite radius); the code raises an
explicit error if this is attempted (see
`src/recovery/coordination/central_planner.py` lines 55–60).

## Where in the code each formula lives

| Formula | File |
|---------|------|
| Graph + flow `F(B)` | `src/network/flow.py::max_flow` |
| Local flow `F_r` | `src/network/flow.py::max_flow_local` + `src/recovery/strategies/flow_greedy_local.py` |
| Global marginal gain `g(v; B)` | `src/recovery/strategies/flow_greedy.py` |
| Local marginal gain `g_r(v; B)` | `src/recovery/strategies/flow_greedy_local.py` |
| Integral resilience ρ_T | `src/metrics/integral.py` |
| τ_95 | `src/metrics/threshold_time.py` |
| CVaR variant A | `src/metrics/cvar.py::cvar_conditional` |
| ES variant B | `src/metrics/cvar.py::es_variant_b` |
| Paired bootstrap (FAIR) | `src/analysis/fair_analysis.py::paired_bootstrap` |
| Stratified paired bootstrap (U1) | `src/analysis/u1_analysis.py::stratified_paired_bootstrap` |
| `cell_seed` primary derivation | `src/analysis/u1_analysis.py::cell_seed` (and the standalone copy in `scripts/u1_correction_v11_2_1/run_statistical_analysis_v11_2_1.py`) |

## What the code is NOT

- No RL / learned policies in the public package. The M5ceiling
  comparison reported in the paper's §6.1 narrative is historical; the
  learned policy is not re-trainable here.
- No distributed communications layer. The simulator passes the full
  Network object to every agent; "locality" is a restriction on the
  scoring function, **not** on data access.
- No measurement of wall-clock computational speed-up. Proposition 1
  yields the analytical formula
  `C_token(m, K) = qm − q(q−1)/2` (with `q = min(K, m)`),
  but the alternative ranking-based implementation is not benchmarked.
