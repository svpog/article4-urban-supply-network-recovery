# Urban supply network resilience and multi-agent recovery

Code, configurations and experimental results supporting the article

> S. Pohorielov, O. Akhiiezer, S. Bronin, M. Shyshkin, O. Yanovskyi.
> **Urban Supply Network Resilience through Distributed Multi-Agent Recovery:
> The Role of Local Information, Coordination and Repair Capacity.**
> Companion manuscript in preparation for submission to *Urban Science* (MDPI).

[![License: MIT (code)](https://img.shields.io/badge/code%20license-MIT-blue.svg)](LICENSE)
[![License: CC BY 4.0 (data)](https://img.shields.io/badge/data%20license-CC%20BY%204.0-brightgreen.svg)](DATA_LICENSE.md)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25183609.svg)](https://doi.org/10.5281/zenodo.25183609)
[![Status: v1.0.0](https://img.shields.io/badge/status-v1.0.0-brightgreen.svg)](docs/release/CHANGELOG.md)

---

## 1. What this package contains

This repository is a *reproducibility release*. It contains archival raw data,
canonical tables and scripts for reproducing the primary statistical results
and included FAIR/U1 plots. Some historical diagnostics are archived-only;
see `docs/REPRODUCIBILITY.md` and `docs/LIMITATIONS.md`. The physical simulations that produced the raw data are also
available in principle: the generators, recovery agents and experiment
runners are the same code that was used in production.

**Scope of the article.** A capacitated supply network is represented as
a directed graph. Six recovery architectures are compared under matched
disruption: the local, token-coordinated three-slot rule **L3**; the
globally-informed **G3** at the same capacity; a static-batch global
reference **C3-static**; a central planner with virtual-state update
**C3-greedy**; a one-slot global baseline **C1**; and a one-slot local
baseline **L1**. The matched comparison is organised into two series:

- **FAIR** — six architectures × ten topology-size cells × 200 base
  scenarios (12 000 planned runs, 11 712 valid). Node failures are
  independent Bernoulli with `p=0.20`.
- **U1 (urban)** — four architectures (C1, C3-greedy, G3, L3) on 400
  district-based urban graphs (200 for each of two sizes) × two damage
  regimes (D-random, D-spatial), giving 3 200 valid runs.

The primary endpoint is the lower-tail CVaR of normalized integral
resilience at `α=0.10` on horizon `T=100`; early horizons `T=5, 10, 20`
are reported as exploratory.

**Higher J = better tail resilience.** This repository, the article, and
every included figure follow the lower-tail-performance convention.

## 2. Reproducibility levels

| Level | What it does                                     | Typical runtime |
|-------|--------------------------------------------------|-----------------|
| **L1** | SHA-256 of canonical data + package tree check | < 1 min         |
| **L2** | Re-derive aggregated tables from archival raw  | ≈ 2 min (U1)    |
| **L3** | Re-run minimal simulations (demo / single cell) | < 10 min demo  |

Full production reruns of all 12 000 FAIR runs or 3 200 U1 runs take
several hours and are **not** executed by the CLI; command pointers are
in `docs/REPRODUCIBILITY.md`.

## 3. Quick start

```bash
# Python 3.10 or newer (tested on 3.10.12, aarch64 Linux)
python -m venv ../article4-venv && source ../article4-venv/bin/activate
pip install -r requirements.txt

python public_run.py verify            # L1
python public_run.py reproduce --series U1   # L2 — primary U1 reproduction (byte-exact)
python public_run.py demo              # L3 — minimal demo
pytest -q -m "not slow"                # tested subset
python public_run.py verify             # confirm no changes to archive
```

On a clean install `verify` prints a green check-list; any red line is a
real divergence — do not ignore it. The byte-exact reproduction of the
five primary U1 tables is the strongest reproducibility guarantee this
package provides.

## 4. Package layout

```text
article4-urban-supply-network-recovery/
    README.md               # this file
    README_UA.md            # Ukrainian
    LICENSE                 # MIT (code)
    DATA_LICENSE.md         # CC BY 4.0 (data, figures)
    CITATION.cff            # authorship, version DOI
    requirements.txt
    public_run.py           # unified CLI
    conftest.py             # pytest config
    src/
        network/            # graph, max-flow, 5 generators (urban, hierarchical, dense, hub, reserved)
        disruptions/        # Bernoulli, fixed-count, urban-spatial, cluster
        recovery/
            agents/         # offline_oracle, coordinated_greedy, local_greedy, local_centrality, random
            coordination/   # token, central_planner, independent, auction, broadcast
            strategies/     # flow_greedy, flow_greedy_local, random, centrality
        metrics/            # rho_T, L_T, tau_95, CVaR (variant A), ES (variant B)
        experiments/        # runners
        analysis/           # fair_analysis, u1_analysis, i1_analysis, m0..m3_analysis, hypothesis_tests
        visualization/      # EN/UK figures via i18n
    config/                # YAML series definitions: FAIR, U1, U1_correction_v1, I1, M0-M3
    data/
        FAIR/raw/           # 12 000 runs, Q-trajectories, run_metadata.json
        U1/raw/              # 3 200 runs (v11.2.1 canonical), Q_curves
        historical/          # M0, M1, M2, M3, I1 raw + metadata
    results/
        FAIR/aggregated/    # all FAIR_*.csv / FAIR_*.json (v10.1 + v10.2)
        U1/aggregated/
            v11_2_1/         # CANONICAL v11.2.1 (5 primary + 7 secondary tables + bootstrap_indices.npz)
        historical/          # M0..I1 aggregated descriptive statistics
    figures/
        en/{FAIR,U1}/        # PNG + PDF
        uk/{FAIR,U1}/        # PNG + PDF
    scripts/
        analysis_corrections/           # fair_v10_2_corrections, fair_v10_1_recompute, u1_v11_1_supplementary, u1_v11_1_figures, u1_figures, fair_fig6_v10_2
        u1_correction_v11_2/            # corrective sim runners (run_corrective_with_traj.py)
        u1_correction_v11_2_1/          # canonical statistical analysis + figure generator + verify_reproduction.sh
    tests/                              # pytest suite — generators, disruptions, flow, metrics, bootstrap, runners
    docs/
        FAIR/                           # Protocol v1.2, QA, correction notes v10.1/v10.2
        U1/                             # Protocol v1.1, correction note v11.1
        U1/v11_2_1/                     # v11.2.1 production report + consistency audit
        math_spec/                      # math-spec patches v4.10 / v4.10.1 / v4.10.2 / v4.11 / v4.11.1
        release/CHANGELOG.md            # public-release change log
        INSTALL.md, REPRODUCIBILITY.md, DATA_DICTIONARY.md, ARCHITECTURES.md, EXPERIMENTAL_DESIGN.md, LIMITATIONS.md
        MANUSCRIPT_ARTIFACT_MAP.md      # every table/figure → source data → reproduction command
    manifest.json                       # file-level SHA-256
```

## 5. Canonical numbers you can expect

The primary bootstrap for U1 is stratified paired with `B=2000` and
strata 67 / 67 / 66; the per-cell seed is
`cell_seed(cell_key, name, suffix='bootstrap_v1_1')`. At `T=100`:

| N   | Contrast | Estimate | 95 % CI                      |
|-----|----------|---------:|------------------------------|
|  80 | Γ₄       | +0.000718 | [−0.000350; +0.001671]      |
|  80 | Γ₅       | +0.001028 | [−0.000043; +0.001997]      |
| 160 | Γ₄       | −0.002767 | [−0.004364; −0.001074]      |
| 160 | Γ₅       | −0.002762 | [−0.004043; −0.001508]      |

These numbers come straight out of `python public_run.py reproduce
--series U1`. Negative Γ at N = 160 means that the architectural gap
between the local rule and the global references *shrinks* under the
spatial damage mixture — it does not mean that the local rule overtakes
them.

The FAIR primary (H5: C3-greedy − L3 at T=100, upper bound < 0.003) is
confirmed in 8 of 10 cells; the global intersection-union test is not
confirmed. The two failing cells are hierarchical N=160 and N=200. These
findings are the article's central empirical result and match the
canonical v10.2 aggregation.

## 6. Authors

### Of the paper

1. Stanislav Pohorielov — ORCID
   [0000-0002-0189-8655](https://orcid.org/0000-0002-0189-8655) —
   *Corresponding Author*
2. Olena Akhiiezer — ORCID
   [0000-0002-7087-9749](https://orcid.org/0000-0002-7087-9749)
3. Serhii Bronin — ORCID
   [0000-0003-3094-0450](https://orcid.org/0000-0003-3094-0450)
4. Mykhailo Shyshkin — ORCID
   [0000-0002-2276-7259](https://orcid.org/0000-0002-2276-7259)
5. Oleksii Yanovskyi — ORCID
   [0009-0002-4310-2843](https://orcid.org/0009-0002-4310-2843)

All authors: Department of Computer Mathematics and Data Analysis,
National Technical University "Kharkiv Polytechnic Institute", Ukraine.

### Of the software

The implementation and release packaging are by **Stanislav Pohorielov**
and **Oleksii Yanovskyi**. Copyright holders of the software are the
same two authors (see `LICENSE`). The paper author list is kept
separately in `CITATION.cff` under `references` as an unpublished manuscript.

## 7. How to cite

Until the companion paper is published, cite this software release for the
code, experimental data and figures: Pohorielov, S., & Yanovskyi, O. (2026).
*Urban supply network resilience and multi-agent recovery* (Version 1.0.0)
[Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25183609. The five-author manuscript is a separate unpublished
reference in `CITATION.cff`.

## 8. Known limitations

- Networks are synthetic, not calibrated to a particular city.
- U1 compares specified damage mechanisms — it does **not** isolate the
  pure effect of spatial correlation.
- Full Q-trajectories were persisted only for the 1 600 corrective
  C1/C3-greedy runs of U1. The 1 600 G3/L3 runs retained per-run
  metrics only; re-generating trajectories is possible from the same seeds, but they are
  new reconstructions, not retained archival trajectories. Only selected
  scenarios have been checked against archival per-run metrics.
- Heavy scenarios `Q(1) < 0.5` did not occur in production; model
  behaviour there is verified by unit tests, not production data.
- FAIR exploratory Jaccard and rank-biserial diagnostics may vary with equal-value
  tie ordering. Such deviations are explicitly reported, not silently ignored;
  see `docs/REPRODUCIBILITY.md`.
- See `docs/LIMITATIONS.md` for the complete list.

## 9. Related software

- Article 5 companion software:
  <https://github.com/svpog/article5-supply-network-multihorizon-risk>
  (v1.1.0, DOI
  [10.5281/zenodo.25149935](https://doi.org/10.5281/zenodo.25149935)).
  Uses the **same FAIR trajectories** for a complementary
  multi-horizon risk-assessment question. The U1 extension is specific
  to Article 4 and is not part of the Article 5 release.

## 10. Status

This is the **v1.0.0** public release. It is built from the canonical
FAIR v10.2 and U1 v11.2.1 datasets, with authorship and licenses
finalized. Version DOI: [10.5281/zenodo.25183609](https://doi.org/10.5281/zenodo.25183609).
The companion manuscript is in preparation. See `docs/release/CHANGELOG.md`.
