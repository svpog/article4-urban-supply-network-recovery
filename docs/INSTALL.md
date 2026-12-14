# Installation

## Prerequisites

- **Python 3.10 or newer.** Tested on 3.10.12 (Linux aarch64) and 3.13
  (macOS arm64). CPython only; no PyPy support is claimed.
- A POSIX shell (bash or zsh). Windows works via WSL2.
- ≈ 500 MB free disk for the full extracted package plus reproduced outputs.

## Minimal install

```bash
python -m venv ../article4-venv
source ../article4-venv/bin/activate
pip install -r requirements.txt
```

## Dependencies

`requirements.txt` specifies compatible lower bounds, not a pinned lock.
Loose, PyPI-compatible versions:

| Package     | Min tested | Role                                         |
|-------------|------------|----------------------------------------------|
| numpy       | 2.2.6      | all numerics                                 |
| scipy       | 1.15.3     | sparse flow, statistics                      |
| pandas      | 2.3.3      | CSV / parquet I/O, aggregation               |
| matplotlib  | 3.10.9     | figures                                      |
| networkx    | 3.4.2      | graph structures and search                  |
| pyyaml      | 6.0.4      | series configs                               |
| pytest      | 7+         | tests                                        |
| pyarrow     | 15+        | parquet I/O                                  |

**No GPU / CUDA is used.** No RL training is performed in the public
package; the RL experiments mentioned in the paper (M5ceiling) are
historical and are not reproduced here.

## Smoke test

Immediately after install, run:

```bash
python public_run.py verify
pytest -q tests/test_flow.py tests/test_generators.py tests/test_metrics.py
```

Both should finish in under a minute. If `verify` reports any SHA-256
mismatch, the archive was modified in transit — redownload instead of
patching.

## Reproducing the primary U1 result (byte-exact)

```bash
python public_run.py reproduce --series U1
```

This runs `scripts/u1_correction_v11_2_1/run_statistical_analysis_v11_2_1.py`
on `data/U1/raw/raw_results.csv` and compares the five primary aggregated
tables byte-exactly with the canonical v11.2.1. Expected output:

```
U1 primary: 5/5 byte-exact
```

Takes ≈ 2 minutes on a modern CPU (B = 2000 paired bootstrap × 2 cells
× 2 contrasts × 4 horizons = 128 bootstrap passes over 200-scenario
samples).

## Troubleshooting

- **SHA mismatch on raw data** — the file was corrupted or modified.
  Compare against `manifest.json`.
- **`ImportError: numpy._core` on arm64** — upgrade NumPy to ≥ 2.0.
- **Parquet read fails** — install `pyarrow` (listed in `requirements.txt`).
- **Matplotlib backend error** — set `MPLBACKEND=Agg` for headless runs.
- **Reproduction differs at > 5 × 10⁻⁷** — likely a different Python /
  NumPy ABI on the host. Report with full environment details; the
  primary bootstrap is fully deterministic for fixed Python + NumPy.

## Clean-room reproduction protocol

To reproduce from a completely fresh checkout:

```bash
unzip Article4_Public_Release_v1_0_0.zip
cd article4-urban-supply-network-recovery
python -m venv ../article4-venv && source ../article4-venv/bin/activate
pip install -r requirements.txt

python public_run.py verify
python public_run.py reproduce --series U1
pytest -q -m "not slow"
python public_run.py verify

ls -R results/reproduced/
```

All reproduced outputs land under `results/reproduced/` and `figures/reproduced/`.
Canonical files under `results/U1/aggregated/v11_2_1/`,
`results/FAIR/aggregated/` and `figures/{en,uk}/{FAIR,U1}/` are never
overwritten.
