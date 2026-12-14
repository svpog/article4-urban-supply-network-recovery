# Reproducibility

Use an external virtual environment (see INSTALL.md), so the strict verifier
never treats environment files as unregistered release files.

## Level 1 — integrity

```bash
python public_run.py verify
pytest -q -m "not slow"
python public_run.py verify
```

All manifest entries are checked, together with the hard-coded canonical data
hashes. The full production test report from A4-06 used the non-slow subset
(348 passed, 5 skipped, 3 deselected before the final comparator additions).

## Level 2 — statistical analysis and figures

```bash
python public_run.py reproduce --series U1
python public_run.py reproduce --series FAIR
# Or both series:
python public_run.py reproduce --series all
python public_run.py figures
```

U1: five primary tables, stratified paired bootstrap B=2000, strata 67/67/66,
seed suffix `bootstrap_v1_1`, alpha=0.10 and horizons 5, 10, 20, 100. The
16×21 descriptive table is recomputed and compared. Supplementary script
recomputes S_A, Gamma_overall, Omega and scaled cumulative-loss contrasts.
ES and FAIR-conditional sensitivity and spatial/heavy diagnostics are
archived tables; role counts are retained in raw data. These are not all
re-executed by the public CLI.

FAIR: 14 canonical CSVs and three IUT decisions are checked by the CLI,
including 70 primary contrasts, 60×20 descriptive statistics, TOST,
architecture decomposition, early horizons, sensitivity, and Jaccard.
The reference for scientific conclusions is FAIR v10.2. The earlier IUT
records are preserved for provenance, not alternative primary decisions.

The comparator checks schema, missingness, infinity signs, strings and
numeric columns (absolute tolerance 5e-7). Wilcoxon p-values are strictly
compared, including agreement at the 0.05 threshold. Two table-specific
exploratory diagnostics may produce `PASS_WITH_DIAGNOSTIC_WARNING`:
rank-biserial correlation in FAIR_contrasts.csv and intersection/union/Jaccard
in FAIR_worst10_jaccard_v10_2.csv. Counts and ratios must satisfy set identities
and diagnostic ranges. Warnings are explicit in stdout and
`results/reproduced/FAIR/FAIR_reproduction_comparison.json` with the number
of differing entries and maximum absolute differences by column. A warning
is not numerical equality and does not prove every difference was caused by
ties. Equal resilience values at a tail cutoff and tied absolute paired
differences can produce different diagnostic values across sort implementations.
Canonical data and estimates are unchanged. Inspect diagnostics before relying
on their exact values. Primary CVaR, confidence bounds and decisions are not
exempted. PDF timestamps and rendering may vary between environments.

Figures are generated from archived canonical aggregates in the `figures`
command; this does not independently prove statistical reproduction.
Historical M0–M3 and I1 raw data, aggregates and modules are retained; their
complete separate analysis pipelines are not certified by the Level 2 CLI.
See MANUSCRIPT_ARTIFACT_MAP.md for source associations and missing figures.

## Level 3 — bounded simulation smoke checks

```bash
python public_run.py demo
python public_run.py simulate --series FAIR --cell hierarchical_30 --pair-id 2 --architecture C1
python public_run.py simulate --series U1 --cell urban_N80 --pair-id 0 --architecture C1
```

Demo is an illustrative global greedy K=1 strategy, not a claim of exact C1
tie-breaking. The simulate command runs all six FAIR arms or all eight U1
arm/regime combinations of the specified scenario and checks archived metrics
by keys. The `--architecture` argument identifies an arm but the paired
backend computes all arms. Full production reruns are not executed by the
public CLI and were not independently verified. Historical U1 correction
scripts/configurations are retained as provenance, not the recommended route.
The public U1 configuration is `config/series_U1_public.yaml`. New simulations
are not the original archived trajectories. U1 retained 1600 full curves
(C1/C3-greedy) and per-run metrics for all 3200 runs.

Generated outputs are separate from canonical data under `results/reproduced/`
and `figures/reproduced/`. Run `verify` again after reproduction.
