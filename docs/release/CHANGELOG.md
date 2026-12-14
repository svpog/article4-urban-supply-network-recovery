# Changelog

## [1.0.0] — 2026-12-14

Final release. Authorship and licenses finalized per supervisor approval:

- **Software authors (2):** Stanislav Pohorielov, Oleksii Yanovskyi.
- **Software license:** MIT. Copyright (c) 2026 Stanislav Pohorielov and Oleksii Yanovskyi.
- **Data / original figures license:** CC BY 4.0.
- **Paper authors (5), separate:** Stanislav Pohorielov (Corresponding), Olena Akhiiezer, Serhii Bronin, Mykhailo Shyshkin, Oleksii Yanovskyi.
- Previous "preliminary" / "provisional" markers on software authorship and licenses are removed.
- CITATION.cff, README, README_UA, LICENSE, DATA_LICENSE, manifest.json all reflect the finalized metadata.

Final pre-publication clarification: strict Wilcoxon p-value comparison; explicit, table-scoped diagnostic warnings and Jaccard count checks; unpublished manuscript status; corrected installation and reproduction instructions. No scientific content, canonical data, numerical results or the companion paper v0.10 are changed. Version DOI: [10.5281/zenodo.25183609](https://doi.org/10.5281/zenodo.25183609).

# Changelog

All notable changes to the Article 4 public release package are
documented here. Versioning follows [SemVer](https://semver.org/).

## [1.0.0-RC1] — 2026-12-13

First Release Candidate of the public reproducibility package.

### Added

- Public CLI `public_run.py` with `verify`, `reproduce`, `figures`,
  `demo`, `simulate` subcommands and three reproducibility levels
  (L1 verify, L2 reproduce, L3 simulate).
- Canonical U1 v11.2.1 dataset (`data/U1/raw/raw_results.csv`,
  SHA‑256 `34184f05c4b52ec73d627a1545ec77e6620c1c4cc83de5c15d4578b8831b0aae`;
  3 200 valid runs on 400 base graphs × 2 damage regimes; 1 600
  corrective + 1 600 retained, per 2026‑12‑13 patch).
- Canonical FAIR v10.2 raw dataset (`data/FAIR/raw/raw_results.csv`,
  12 000 runs, 11 712 valid).
- All aggregated statistical tables from v11.2.1 (12 CSV + 1 NPZ) and
  from FAIR v10.2 (20 CSV / JSON), plus archival v11.1 tables.
- 13 EN + 13 UK figures for FAIR (v10.1 and v10.2 snapshots) and
  U1 v11.2.1 (PNG and PDF).
- Software core: `src/{network, disruptions, recovery, metrics,
  experiments, analysis, visualization}` — 67 Python modules
  implementing the six architectures, both bootstrap pipelines and the
  i18n figure stack.
- 22 unit tests covering generators, disruption samplers, max-flow,
  paired bootstrap, strata, recovery runners and canonical table
  reproduction.
- Two licenses: MIT (`LICENSE`) for code, CC BY 4.0 (`DATA_LICENSE.md`)
  for data and figures.
- Documentation set: `README.md`, `README_UA.md`, `INSTALL.md`,
  `REPRODUCIBILITY.md`, `DATA_DICTIONARY.md`, `ARCHITECTURES.md`,
  `EXPERIMENTAL_DESIGN.md`, `LIMITATIONS.md`, `MANUSCRIPT_ARTIFACT_MAP.md`.
- Authorship Erratum under `provenance/authorship_erratum.md`: five
  paper authors (Pohorielov, Akhiiezer, Bronin, Shyshkin, Yanovskyi),
  two software authors (Pohorielov, Yanovskyi); Pohorielov Corresponding.
- Level 2 reproduction report with byte-exact verification of the five
  primary U1 aggregated tables (`provenance/
  statistical_reproduction_rc1.txt`).
- File-level `provenance/manifest.json` with SHA‑256, size and source
  tag for every included file.

### Changed relative to the internal working repository

- Entire `src/analysis/d*_analysis.py`, `r*_analysis.py`,
  `m4*_analysis.py`, `m5ceiling_analysis.py`, `src/rl/`, `models/`,
  and every S1–S6D artefact **removed** — not part of Article 4.
- All Article 1, Article 3 and Article 5 private materials **removed**.
- All dissertation drafts, internal reviews and `Claude outputs/`
  **removed**.
- `scripts/analysis_corrections/gen_report_v10_1.py` **removed** (it
  hard-coded an obsolete 2-author Ukrainian authorship block;
  superseded by `provenance/authorship_erratum.md` as the source of
  truth for authorship).
- One comment mentioning the local source path "OneDrive" in
  `scripts/u1_correction_v11_2/run_chunk.py` sanitized to generic
  "network share".
- All `.DS_Store`, `__pycache__/`, `.pytest_cache/`, `.venv/`,
  `.audit_tmp/`, `.claude/`, `.git/` and `.gitignore` **not included**
  by allowlist packaging.
- No absolute `/Users/…` or `/Users/stanislavpohorielov/…` paths
  remain in any shipped source file.
- No authentication tokens, passwords or API keys found by grep audit.

### Known caveats (see `docs/LIMITATIONS.md`)

- G3 / L3 trajectory re-generation is **not** byte-identical to the
  2026-12-07 archive (persistence was disabled in that production
  run). The 1 600 corrective C1 / C3-greedy trajectories **are**
  retained and byte-exactly reproducible on macOS arm64.
- The manuscript versions v0.10 / v0.3 are editorial work in progress
  and are **not** shipped here. This release reproduces the scientific
  content that was verified against the v0.9 manuscript draft and is
  carried forward unchanged in v0.10.
- English transliteration of author names is provisional until
  ORCID / prior-publication cross-check before v1.0.0 tag.

### Not shipped (deliberately)

- The private appearance of 1 600 original miss-configured U1 C1 /
  C3-greedy runs. Superseded by v11.2.1 corrective runs; kept in the
  private archive only for provenance audit.
- The historical article1 release template.
- The companion Article 5 software; see
  <https://github.com/svpog/article5-supply-network-multihorizon-risk>.

### Status

- Package built from the internal repository on 2026-12-13 and verified
  by the included `public_run.py verify` on the cloud-connected
  macOS arm64 host.
- Primary scientific verification: 5 / 5 U1 primary bootstrap tables
  byte-exact against canonical v11.2.1.
- Pending for v1.0.0: independent audit by second party (ChatGPT), DOI
  reservation on Zenodo, English-transliteration lock, author block
  update in manuscript v0.11.

---

## Prior history (summarized, pre-RC1)

- **U1 v11.2.1** (2026-12-13) — final statistical and documentation
  patch; byte-exact to v11.2 raw data, corrected CVaR-direction
  interpretation, restored primary `bootstrap_v1_1` seed derivation.
- **U1 v11.2** (2026-12-13) — restored corrective 1 600 C1/C3-greedy
  runs with trajectories; audited by independent party.
- **U1 v11.1** (2026-12-11) — first corrective pass on misconfigured
  C1/C3-greedy arms.
- **U1 v1.1** (2026-12-07) — initial production.
- **FAIR v10.2** (2026-11) — corrections and v10.2 figures.
- **FAIR v10.1** (2026-10-31) — first corrected analysis.
- **FAIR v1.2 protocol lock** (ab17afb).
