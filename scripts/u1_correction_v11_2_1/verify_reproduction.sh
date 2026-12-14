#!/usr/bin/env bash
# Verify reproduction of v11.2.1 aggregated tables from raw_results.csv.
# Usage:  bash verify_reproduction.sh <raw_csv> <reference_dir> <python>
set -euo pipefail
RAW="${1:-../aggregated/raw_results.csv}"
REF="${2:-../aggregated}"
PY="${3:-python3}"
TMP=$(mktemp -d)
echo "[verify] running analysis…"
$PY "$(dirname "$0")/run_statistical_analysis_v11_2_1.py" --raw "$RAW" --out "$TMP"
FAIL=0
echo "[verify] comparing SHA-256 of 5 primary tables…"
for f in U1_Gamma_contrasts_v11_2_1.csv U1_Delta_per_regime_v11_2_1.csv \
         U1_S_per_arch_v11_2_1.csv U1_Gamma_overall_v11_2_1.csv \
         U1_Omega_cross_cell_v11_2_1.csv; do
  a=$(sha256sum "$REF/$f" | awk '{print $1}')
  b=$(sha256sum "$TMP/$f" | awk '{print $1}')
  if [ "$a" = "$b" ]; then
    echo "  [PASS] $f"
  else
    echo "  [FAIL] $f   ref=$a repro=$b"
    FAIL=1
  fi
done
rm -rf "$TMP"
exit $FAIL
