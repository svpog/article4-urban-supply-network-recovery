# Data Dictionary

Field definitions for every CSV, Parquet and JSON in `data/` and `results/`.

## 1. `data/*/raw/raw_results.csv`

One row per experimental **run** (unique combination of base scenario +
architecture). Primary key: `(series, cell_index, pair_id, config, scenario_seed)`.

| Field | Type | Meaning |
|-------|------|---------|
| `series` | str | experimental series: `FAIR`, `U1`, `M0`, `M1`, `M2`, `M3`, `I1` |
| `article` | str | article identifier (always `article4` here) |
| `run_id` | int | globally unique integer run id |
| `paired_id` | int | pair id for architecture-matched scenarios (shared network + damage) |
| `pair_id` | int | FAIR / U1 base-scenario index within cell |
| `cell_index` | int | topology-size cell index (0-based) |
| `config` | str | architecture identifier: `C1`, `L1`, `C3-static`, `C3-greedy`, `G3`, `L3` |
| `config_label` | str | human-readable label (e.g. "Global K=3 full-info distributed token") |
| `scenario_seed` | int | base-scenario RNG seed (controls network + damage) |
| `network_seed` | int | network generator seed |
| `disruption_seed` | int | damage sampler seed |
| `network_hash` | str (SHA-256 prefix) | undamaged-network fingerprint (nodes, edges, capacities, roles) |
| `disruption_hash` | str | damage-set fingerprint (ordered list of failed node IDs) |
| `topology` | str | `hierarchical`, `dense`, `urban`, `hub`, `reserved` |
| `N` | int | number of nodes |
| `H` | int | number of hierarchy levels (hierarchical only) |
| `b` | int | branching factor (hierarchical only) |
| `K_res` | int | reserve-link count (urban only) |
| `p_v` | float | Bernoulli failure probability (FAIR only; U1 uses fixed `m`) |
| `T_max` | int | observation horizon (always 100 in Article 4) |
| `mu` | int | per-agent repair rate (always 1) |
| `agent_strategy` | str | `offline_oracle`, `coord_greedy`, `independent` |
| `coordination_mode` | str | `token`, `central_planner`, `independent`, `auction`, `broadcast` |
| `K_agents` | int | number of repair slots (1 or 3) |
| `r_visibility` | int | scoring radius (2 for finite, `-1` encodes `∞`) |
| `r_label` | str | human-readable radius (`2`, `inf`) |
| `F0` | float | pre-disruption max flow (normalization anchor) |
| `F_initial_damaged` | float | max flow at `t=1` (immediately after shock, before any repair) |
| `N_failed_initial` | int | number of failed nodes at `t=1` |
| `failed_nodes_initial` | str | pipe-separated list of failed node IDs |
| `valid` | bool | passes conditional admissibility (at least one supplier and one demand survive) |
| `exclusion_reason` | str | if `valid=False`, reason (`no_supplier`, `no_demand`, `both`) |
| `non_recovered_95` | bool | whether `Q(t) ≥ 0.95` was never reached within `T_max` |
| `tau_95` | int or NaN | first observation `t ∈ {1, …, 100}` where `Q(t) ≥ 0.95`, **minus 1**; `NaN` if `non_recovered_95=True` |
| `Q_final` | float | `Q(T_max)` |
| `N_repaired_total` | int | distinct repairs completed |
| `rho` | float | integral resilience ρ_T = (1/(T+1)) Σ_{t=0..T} Q(t) at `T=T_max` |
| `rho_T5`, `rho_T10`, `rho_T20` | float | integral resilience truncated to early horizons |
| `rho_post_disruption` | float | ((T+1)ρ_T − 1)/T, omits Q(0) |
| `L_T_cumulative_loss` | float | L_T = Σ(1 − Q(t)) = (T+1)(1 − ρ_T) |
| `R_rb`, `R_rp`, `R_inf` | float | robustness variants (preserved for compatibility; **not primary**) |
| `n_repaired_per_step` | str | semicolon-separated list of distinct repairs per transition |
| `n_slots_used_per_step` | str | semicolon-separated list of slot usage per transition |
| `fair_conditional_valid` | bool | U1 only: passes the **FAIR** conditional (both terminal sets survive) |

### U1-specific fields (`series=U1`)

| Field | Type | Meaning |
|-------|------|---------|
| `regime` | str | `D_random` or `D_spatial` |
| `subtype` | str | `uniform` (D-random) or `cluster`, `arterial`, `district` (D-spatial) |
| `K_d` | int | number of districts (3 at N=80; 4 at N=160) |
| `damage_fraction` | float | always `0.20` |
| `m_failed` | int | `floor(0.20 × N)` (16 or 32) |
| `graph_fingerprint` | str | network fingerprint (not including coordinates or edge types) |
| `base_graph_id` | int | shared across both regimes for a given pair |

## 2. `data/*/raw/Q_curves.parquet` or `Q_curves.csv.gz`

One row per (run, t). Columns: `run_id`, `t` (0..T_max), `Q` (normalized
functionality). For U1 v11.2.1 the format is `Q_curves.csv.gz` with full
coverage of the 1 600 corrective runs; the 1 600 retained G3 / L3 runs
have only per-run metrics in `raw_results.csv`.

## 3. `data/*/raw/run_metadata.json`

Protocol metadata frozen at production time. Key fields:

```json
{
  "series": "U1",
  "protocol_version": "v1.1",
  "protocol_commit": "fc3a900",
  "production_run": "dda3c3b",
  "n_cells": 2,
  "n_architectures": 4,
  "n_regimes": 2,
  "B_scenarios_per_regime": 200,
  "T_max": 100,
  "mu": 1,
  "alpha_cvar": 0.10,
  "bootstrap_B": 2000,
  "bootstrap_strata": [67, 67, 66],
  "cell_seed_suffix": "bootstrap_v1_1",
  "python_version": "3.10.12",
  "numpy_version": "2.2.6"
}
```

## 4. `results/U1/aggregated/v11_2_1/U1_Gamma_contrasts_v11_2_1.csv`

| Field | Type | Meaning |
|-------|------|---------|
| `contrast` | str | `Gamma_4` or `Gamma_5` |
| `N` | int | 80 or 160 |
| `horizon_T` | int | 5, 10, 20, 100 |
| `cfg_a`, `cfg_b` | str | compared architectures (always `cfg_b = L3`) |
| `n_pairs` | int | matched sample size (200) |
| `gamma_obs` | float | Γ = Δ(spatial) − Δ(random) |
| `delta_spatial_obs` | float | J(cfg_a, spatial) − J(cfg_b, spatial) |
| `delta_random_obs` | float | J(cfg_a, random) − J(cfg_b, random) |
| `ci_lower_95` | float | 2.5th percentile of B=2000 bootstrap distribution of Γ |
| `ci_upper_95` | float | 97.5th percentile |
| `one_sided_lower_5pct` | float | 5th percentile |
| `one_sided_upper_95pct` | float | 95th percentile |

## 5. `results/U1/aggregated/v11_2_1/U1_descriptive_statistics_v11_2_1.csv`

Per-arm descriptive statistics on 200 scenarios, with the lower-tail
CVaR under both variants A (`cvar_conditional`) and B (`ES`).

| Field | Meaning |
|-------|---------|
| `N`, `config`, `regime` | cell identifiers |
| `n_total`, `n_valid` | sample counts (3200 valid out of 3200) |
| `rho_mean`, `rho_med` | ρ_T mean and median at T_max |
| `rho_CVaR_conditional` | variant-A CVaR at T=100 (primary) |
| `rho_CVaR_ES_B` | variant-B empirical ES at T=100 |
| `rho_T5_cvar010`, `rho_T10_cvar010`, `rho_T20_cvar010` | CVaR at early horizons |
| `Q1_mean`, `Q1_min` | immediately-post-disruption statistics |
| `tau_95_med`, `tau_95_max` | time to recover to 95 % threshold |
| `tau_95_nan_count` | number of non-recovered trajectories (0 in production) |
| `non_recovered_95_frac` | fraction never reaching threshold |
| `L_T_med`, `L_T_mean` | cumulative functional loss |
| `fair_conditional_valid_frac` | fraction passing FAIR-style eligibility (1.0 in production) |

## 6. `results/FAIR/aggregated/FAIR_contrasts.csv`

Per-cell, per-contrast results for H1–H7.

| Field | Meaning |
|-------|---------|
| `H` | hypothesis id (H1–H7) |
| `cell` | topology + N (e.g. `H200`, `D30`) |
| `n` | eligible sample size |
| `delta_obs` | observed contrast |
| `ci_lower_95`, `ci_upper_95` | 2.5 / 97.5 percentile of paired bootstrap |
| `one_sided_lower_5pct`, `one_sided_upper_95pct` | L5 / U95 for TOST / IUT |
| `nominal_decision` | `pass` / `fail` under the cell-level criterion |
| `holm_decision` | `pass` / `fail` under Holm step-down |
| `wilcoxon_statistic`, `wilcoxon_p` | auxiliary paired-ranks statistic (not primary) |

## 7. `provenance/manifest.json`

Produced by the release-packaging script. For every file in the
distributed ZIP:

```json
"path/relative/to/package": {
  "size_bytes": 123456,
  "sha256": "<64-hex>",
  "mtime_utc": "2026-12-13T16:05:21Z",
  "source": "canonical | reproduced | generated-at-release"
}
```

Plus top-level:

```json
{
  "package": "article4-urban-supply-network-recovery",
  "version": "1.0.0-RC1",
  "generated_utc": "2026-12-13T...",
  "python": "3.10.12",
  "manifest_sha256": "<self-hash of the files map>",
  "n_files": <integer>,
  "total_size_bytes": <integer>,
  "paper_authors": [ ... ],       // 5 authors per A4-03 Erratum §1
  "software_authors": [ ... ]     // 2 authors per A4-03 Erratum §3
}
```

## 8. Figures

Each PNG + PDF pair under `figures/{en,uk}/{FAIR,U1}/` is generated
from exactly one aggregated CSV + one plotting script; the mapping is in
`docs/MANUSCRIPT_ARTIFACT_MAP.md`.
