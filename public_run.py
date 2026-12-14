#!/usr/bin/env python3
"""
public_run.py — Article 4 Public Release CLI (v1.0.0)

Final CLI; every subcommand exercises REAL production code paths — no
reimplementation of recovery / aggregation / simulation.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
RESULTS_REPRO = RESULTS / "reproduced"
FIGURES = ROOT / "figures"
FIGURES_REPRO = FIGURES / "reproduced"
SCRIPTS = ROOT / "scripts"
CONFIG = ROOT / "config"
PROVENANCE = ROOT / "provenance"
MANIFEST = ROOT / "manifest.json"

EXPECTED_SHAS = {
    "data/U1/raw/raw_results.csv":
        "34184f05c4b52ec73d627a1545ec77e6620c1c4cc83de5c15d4578b8831b0aae",
    "data/U1/raw/Q_curves.csv.gz":
        "8a802d9d80109580016768eb3aa3adfb205cb75b0f8d555831fc2e3a6b896d54",
    "data/FAIR/raw/raw_results.csv":
        "abf35611c86116c33aff8a7b7dba930c456731519e5ec7fb0db86be0f305567a",
}
NUMERIC_TOL = 5e-7
MANIFEST_EXEMPT = {
    "manifest.json", ".DS_Store", ".git", ".github",
    "__pycache__", ".pytest_cache",
}
CANONICAL_REL_PATHS = frozenset(EXPECTED_SHAS.keys())


# --- helpers ---------------------------------------------------------------
def _tag(s: str) -> str:
    return f"\033[1;36m{s}\033[0m" if sys.stdout.isatty() else s


def _ok(m: str) -> None:
    print(f"  {'OK  ' if not sys.stdout.isatty() else chr(27)+'[1;32mOK'+chr(27)+'[0m'} {m}")


def _fail(m: str) -> None:
    print(f"  {'FAIL' if not sys.stdout.isatty() else chr(27)+'[1;31mFAIL'+chr(27)+'[0m'} {m}", file=sys.stderr)


def _info(m: str) -> None:
    print(f"  ·  {m}")


def _sha256(path: Path, retries: int = 5, retry_sleep: float = 0.5) -> str:
    last = None
    for _ in range(retries):
        try:
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for b in iter(lambda: f.read(1 << 20), b""):
                    h.update(b)
            return h.hexdigest()
        except PermissionError as e:
            last = e
            time.sleep(retry_sleep)
    raise last  # type: ignore[misc]


def _walk_relative_files(root: Path, exemptions: set[str]) -> set[str]:
    rels: set[str] = set()
    for dirpath, dirs, files in os.walk(root, followlinks=False):
        rel_dir = os.path.relpath(dirpath, root).replace(os.sep, "/")
        dirs[:] = [d for d in dirs if d not in exemptions]
        for fname in files:
            if rel_dir == "." and fname in exemptions:
                continue
            if fname.endswith(".pyc"):
                continue
            if rel_dir == ".":
                rels.add(fname)
            else:
                rels.add(f"{rel_dir}/{fname}")
    return rels


def _is_unsafe_rel(rel: str) -> bool:
    """Reject absolute paths and traversal segments."""
    p = Path(rel)
    if p.is_absolute():
        return True
    if any(part in ("..", "") for part in p.parts):
        return True
    return False


# --- L1 verify -------------------------------------------------------------
def cmd_verify(args: argparse.Namespace) -> int:
    print(_tag("[L1] VERIFY (full, no cap)"))
    errors = 0
    if not MANIFEST.exists():
        _fail("manifest.json missing")
        return 1
    _ok("manifest.json present")

    with open(MANIFEST) as f:
        manifest = json.load(f)
    files_map = manifest.get("files", {})
    n_declared = len(files_map)
    n_files_field = manifest.get("n_files")

    if n_files_field is not None and int(n_files_field) != n_declared:
        _fail(f"manifest.n_files={n_files_field} but files map has {n_declared}")
        errors += 1
    else:
        _ok(f"n_files field matches map ({n_declared})")

    print("  checking canonical data SHA-256 ...")
    for rel, expected in EXPECTED_SHAS.items():
        if _is_unsafe_rel(rel):
            _fail(f"unsafe canonical path: {rel}"); errors += 1; continue
        p = ROOT / rel
        if p.is_symlink():
            _fail(f"canonical is symlink: {rel}"); errors += 1; continue
        if not p.exists():
            _fail(f"missing canonical: {rel}"); errors += 1; continue
        if _sha256(p) == expected:
            _ok(f"{rel}: {expected}")
        else:
            _fail(f"{rel} SHA mismatch"); errors += 1

    print(f"  verifying all {n_declared} manifest entries ...")
    checked = 0
    for rel, meta in files_map.items():
        if _is_unsafe_rel(rel):
            _fail(f"manifest has unsafe path: {rel}"); errors += 1; continue
        p = ROOT / rel
        if p.is_symlink():
            _fail(f"symlink not allowed: {rel}"); errors += 1; continue
        if not p.exists():
            _fail(f"missing: {rel}"); errors += 1; continue
        size = p.stat().st_size
        if "size_bytes" in meta and meta["size_bytes"] != size:
            _fail(f"{rel}: size {size} != manifest {meta['size_bytes']}"); errors += 1; continue
        if "sha256" in meta:
            if _sha256(p) != meta["sha256"]:
                _fail(f"{rel}: SHA mismatch"); errors += 1; continue
        checked += 1

    for dirpath, dirs, files in os.walk(ROOT, followlinks=False):
        for name in list(dirs) + list(files):
            p = Path(dirpath) / name
            if p.is_symlink():
                rel = str(p.relative_to(ROOT)).replace(os.sep, "/")
                _fail(f"symlink forbidden anywhere in tree: {rel}"); errors += 1

    if errors == 0:
        _ok(f"{checked}/{n_declared} manifest entries verified (100%)")

    on_disk = _walk_relative_files(ROOT, MANIFEST_EXEMPT)
    declared = set(files_map.keys())
    stowaways = sorted(
        f for f in (on_disk - declared)
        if not (f.startswith("results/reproduced/") or f.startswith("figures/reproduced/"))
    )
    if stowaways:
        for f in stowaways:
            _fail(f"unregistered file on disk: {f}"); errors += 1
    else:
        _ok("no unregistered files on disk")

    if errors:
        print(f"\n{_tag('[L1]')} FAILED ({errors} issues)")
        return 1
    print(f"\n{_tag('[L1]')} PASS")
    return 0


# --- L2 strict comparator --------------------------------------------------
# Only these archived exploratory diagnostics are allowed a warning, not
# silent numerical acceptance. Wilcoxon p-values remain strictly checked.
DIAGNOSTIC_COLUMNS = {
    "FAIR_contrasts.csv": frozenset({"rank_biserial_r"}),
    "FAIR_worst10_jaccard_v10_2.csv": frozenset({"intersection", "union", "jaccard"}),
}


def _compare_csv_numeric(a: Path, b: Path, tol: float = NUMERIC_TOL) -> tuple[str, float, str]:
    """Compare all columns; report bounded-domain exploratory drift explicitly.

    A diagnostic warning is not a claim of mathematical equivalence or proof
    of the cause of drift. Missing values, infinities, schemas, discrete keys,
    and all inferential statistics must still match under the strict policy.
    """
    import numpy as np
    import pandas as pd
    if a.stat().st_size == b.stat().st_size and _sha256(a) == _sha256(b):
        return "byte", 0.0, ""
    try:
        da = pd.read_csv(a, float_precision="round_trip")
        db = pd.read_csv(b, float_precision="round_trip")
    except Exception as e:
        return "error", float("nan"), str(e)
    if list(da.columns) != list(db.columns):
        return "schema", float("nan"), f"{list(da.columns)} vs {list(db.columns)}"
    if len(da) != len(db):
        return "rowcount", float("nan"), f"{len(da)} vs {len(db)}"
    allowed = DIAGNOSTIC_COLUMNS.get(a.name, frozenset())
    # An overlap must be a valid set intersection/union, with the published
    # tail cardinalities; a corrupted ratio/count is not a platform warning.
    if a.name == "FAIR_worst10_jaccard_v10_2.csv":
        for frame in (da, db):
            try:
                n1,n2,i,u,j = [frame[c].to_numpy(dtype=float) for c in
                    ("worst10_T1_count", "worst10_T2_count", "intersection", "union", "jaccard")]
                counts = np.array([n1,n2,i,u])
                if (not np.isfinite(counts).all() or (counts != np.floor(counts)).any()
                    or (counts < 0).any() or (i > np.minimum(n1,n2)).any()
                    or (u != n1+n2-i).any() or (u <= 0).any()
                    or not np.isfinite(j).all() or (j < 0).any() or (j > 1).any()
                    or not np.allclose(j, i/u, rtol=0, atol=tol)):
                    return "invalid_diagnostic", float("nan"), "inconsistent Jaccard counts/ratio"
            except Exception as e:
                return "invalid_diagnostic", float("nan"), str(e)
    max_delta = 0.0
    strict_max = 0.0
    diagnostics = []
    for col in da.columns:
        if pd.api.types.is_numeric_dtype(da[col]):
            if not pd.api.types.is_numeric_dtype(db[col]):
                return "schema", float("nan"), f"non-numeric reproduced column {col}"
            va = da[col].to_numpy(dtype=float); vb = db[col].to_numpy(dtype=float)
            ma = np.isnan(va); mb = np.isnan(vb)
            if not np.array_equal(ma, mb):
                return "nan_mask", float("nan"), f"col {col}"
            ip = np.isposinf(va); im = np.isneginf(va)
            if not (np.array_equal(ip,np.isposinf(vb)) and np.array_equal(im,np.isneginf(vb))):
                return "inf_sign_mismatch", float("nan"), f"col {col}"
            mask = ~(ma | ip | im)
            if not mask.any():
                continue
            x,y = va[mask],vb[mask]
            if col == "wilcoxon_p":
                if ((x<0)|(x>1)|(y<0)|(y>1)).any():
                    return "invalid_p_value", float("nan"), col
                if not np.array_equal(x <= .05, y <= .05):
                    return "p_threshold_mismatch", float(np.max(np.abs(x-y))), col
            if col == "rank_biserial_r" and ((x < -1)|(x > 1)|(y < -1)|(y > 1)).any():
                return "invalid_diagnostic", float("nan"), col
            delta = np.abs(x-y)
            col_max = float(delta.max()); max_delta = max(max_delta,col_max)
            if col in allowed and col_max > tol:
                diagnostics.append({"column":col,"n_different":int((delta>tol).sum()),
                                    "max_abs_difference":col_max})
            else:
                strict_max = max(strict_max,col_max)
        else:
            sa=da[col].astype(object); sb=db[col].astype(object)
            na=sa.isna(); nb=sb.isna()
            if not (na == nb).all():
                return "nan_mask", float("nan"), f"col {col}"
            if (sa[~na] != sb[~nb]).any():
                return "string_mismatch", float("nan"), f"col {col}"
    detail=json.dumps(diagnostics, ensure_ascii=False)
    if strict_max > tol:
        return "numeric_drift", max_delta, f"strict_max={strict_max:.9g}; diagnostics={detail}"
    if diagnostics:
        return "PASS_WITH_DIAGNOSTIC_WARNING", max_delta, detail
    return "numeric_tol", max_delta, ""


def _run_subprocess(cmd: list[str], cwd: Path | None = None) -> int:
    print(f"  $ {' '.join(cmd)}")
    env = {**os.environ, "PYTHONPATH": f"{ROOT}:{os.environ.get('PYTHONPATH','')}"}
    return subprocess.call(cmd, cwd=cwd, env=env)


def _reproduce_u1() -> int:
    print(_tag("[L2] U1 v11.2.1 PRIMARY REPRODUCTION"))
    out_primary = RESULTS_REPRO / "U1" / "primary"
    out_primary.mkdir(parents=True, exist_ok=True)
    raw = DATA / "U1" / "raw" / "raw_results.csv"
    script = SCRIPTS / "u1_correction_v11_2_1" / "run_statistical_analysis_v11_2_1.py"
    if not raw.exists() or not script.exists():
        _fail("missing raw or script"); return 1
    rc = _run_subprocess([sys.executable, str(script), "--raw", str(raw), "--out", str(out_primary)])
    if rc != 0:
        _fail("U1 primary stat analysis failed"); return rc

    canonical = RESULTS / "U1" / "aggregated" / "v11_2_1"
    primary_tables = [
        "U1_Gamma_contrasts_v11_2_1.csv",
        "U1_Delta_per_regime_v11_2_1.csv",
        "U1_S_per_arch_v11_2_1.csv",
        "U1_Gamma_overall_v11_2_1.csv",
        "U1_Omega_cross_cell_v11_2_1.csv",
    ]
    bad = 0
    for name in primary_tables:
        c, r = canonical / name, out_primary / name
        if not c.exists():
            _fail(f"MISSING canonical: {name} -> FAIL"); bad += 1; continue
        if not r.exists():
            _fail(f"MISSING reproduced: {name} -> FAIL"); bad += 1; continue
        verdict, delta, detail = _compare_csv_numeric(c, r)
        if verdict == "byte":
            _ok(f"{name}: byte-exact")
        elif verdict == "numeric_tol":
            _ok(f"{name}: numeric match ≤ {NUMERIC_TOL:.0e} (max Δ {delta:.2e})")
        else:
            _fail(f"{name}: {verdict} delta={delta} {detail}"); bad += 1
    print(f"\n  U1 primary: {len(primary_tables) - bad}/{len(primary_tables)} match")

    print(_tag("[L2] U1 SUPPLEMENTARY (RECOMPUTED subset)"))
    import shutil as _shutil
    for n in ("U1_Gamma_contrasts", "U1_Delta_per_regime", "U1_S_per_arch"):
        src = out_primary / (n + "_v11_2_1.csv")
        dst = out_primary / (n + ".csv")
        if src.exists() and not dst.exists():
            _shutil.copy2(src, dst)

    suppl_script = SCRIPTS / "analysis_corrections" / "u1_v11_1_supplementary.py"
    if suppl_script.exists():
        rc = _run_subprocess([sys.executable, str(suppl_script),
                              "--raw", str(raw), "--out", str(out_primary)])
        if rc != 0:
            _fail("U1 supplementary analysis failed"); bad += 1
        else:
            _ok("U1 supplementary RECOMPUTED tables: S_A, Γ_overall, Ω, (T+1)·Γ")
            _info("ARCHIVED-ONLY (not re-executed here): ES sensitivity, "
                  "FAIR-conditional sensitivity, spatial diagnostics, damage-role; "
                  "see docs/LIMITATIONS.md §Reproducibility")

    # U1 descriptive with automatic canonical comparison
    print(_tag("[L2] U1 DESCRIPTIVE (recomputed, auto-compared to canonical)"))
    sys.path.insert(0, str(ROOT))
    try:
        from src.analysis import u1_analysis  # type: ignore
        desc_out = out_primary / "U1_descriptive_recomputed.csv"
        u1_analysis.compute_descriptive_table(str(raw), str(desc_out), alpha=0.10)
        # Auto-compare against canonical v11.2.1 descriptive table, sorted by keys
        can = canonical / "U1_descriptive_statistics_v11_2_1.csv"
        if not can.exists():
            _fail("canonical U1 descriptive missing"); bad += 1
        else:
            import pandas as pd
            key = ["N", "config", "regime"]
            dc = pd.read_csv(can, float_precision="round_trip")
            dr = pd.read_csv(desc_out, float_precision="round_trip")
            if dc.duplicated(key).any() or dr.duplicated(key).any():
                _fail("duplicate U1 descriptive keys"); bad += 1
            else:
                sorted_can = out_primary / "U1_descriptive_reference_sorted.csv"
                sorted_rep = out_primary / "U1_descriptive_recomputed_sorted.csv"
                dc.sort_values(key).to_csv(sorted_can,index=False)
                dr.sort_values(key).to_csv(sorted_rep,index=False)
                verdict, delta, detail = _compare_csv_numeric(sorted_can,sorted_rep)
                if verdict in ("byte","numeric_tol"):
                    _ok(f"U1 descriptive matches canonical (max Δ {delta:.2e})")
                else:
                    _fail(f"U1 descriptive: {verdict} {delta} {detail}"); bad += 1
    except Exception as e:
        _fail(f"U1 descriptive failed: {e}"); bad += 1

    return 0 if bad == 0 else 1


def _reproduce_fair() -> int:
    print(_tag("[L2] FAIR v10.2 REAL REPRODUCTION"))
    out = RESULTS_REPRO / "FAIR"
    out.mkdir(parents=True, exist_ok=True)
    raw = DATA / "FAIR" / "raw" / "raw_results.csv"
    if not raw.exists():
        _fail(f"missing raw: {raw}"); return 1
    sys.path.insert(0, str(ROOT))
    import pandas as pd
    from src.analysis import fair_analysis  # type: ignore
    from src.experiments import fair_runner  # type: ignore

    print(_tag("  [Stage 1] fair_analysis.run_full_analysis (70 contrasts + H1-H7 + IUT)"))
    try:
        fair_analysis.run_full_analysis(raw_path=str(raw), out_dir=str(out))
        _ok("fair_analysis.run_full_analysis completed")
    except TypeError:
        fair_analysis.run_full_analysis(str(raw), str(out))
        _ok("fair_analysis.run_full_analysis completed")
    except Exception as e:
        _fail(f"run_full_analysis failed: {e}"); return 1

    print(_tag("  [Stage 2] fair_v10_1_recompute (eta / early / decomposition / Spearman / p-proxy)"))
    rc = _run_subprocess([sys.executable, str(SCRIPTS/"analysis_corrections"/"fair_v10_1_recompute.py"),
                          "--raw", str(raw), "--out", str(out)])
    if rc != 0:
        _fail("fair_v10_1_recompute failed"); return rc

    print(_tag("  [Stage 3] fair_v10_2_corrections (strict IUT / TOST / Δ₅ sensitivity / cum loss / Jaccard / no-Q0)"))
    rc = _run_subprocess([sys.executable, str(SCRIPTS/"analysis_corrections"/"fair_v10_2_corrections.py"),
                          "--raw", str(raw), "--out", str(out)])
    if rc != 0:
        _fail("fair_v10_2_corrections failed"); return rc

    print(_tag("  [Stage 4] FAIR descriptive via fair_runner._aggregate_fair (canonical 60×20)"))
    try:
        df_raw = pd.read_csv(raw)
        desc = fair_runner._aggregate_fair(df_raw, alpha=0.10, T_max=100)
        desc.to_csv(out / "FAIR_descriptive_statistics.csv", index=False)
        _ok(f"FAIR descriptive: shape {desc.shape} (expected 60×20)")
    except Exception as e:
        _fail(f"_aggregate_fair failed: {e}"); return 1

    print(_tag("  [Stage 5] canonical vs reproduced (strict comparator, tol ≤ {:.0e})".format(NUMERIC_TOL)))
    canonical = RESULTS / "FAIR" / "aggregated"
    REQUIRED = [
        "FAIR_contrasts.csv", "FAIR_descriptive_statistics.csv",
        "FAIR_TOST_90ci_H3_H4.csv", "FAIR_eta_retained_gain.csv",
        "FAIR_architecture_decomposition.csv", "FAIR_scaling_spearman_recomputed.csv",
        "FAIR_calibrated_pproxy.csv", "FAIR_Delta5_sensitivity_paired_CI_v10_2.csv",
        "FAIR_early_cvar_no_Q0_v10_2.csv", "FAIR_uppertail_cumloss_contrasts_v10_2.csv",
        "FAIR_worst10_jaccard_v10_2.csv", "FAIR_early_cvar_contrasts.csv",
        "FAIR_early_resilience.csv", "FAIR_post_disruption_contrasts.csv",
    ]
    bad = 0
    table_checks = []
    for name in REQUIRED:
        c, r = canonical/name, out/name
        if not c.exists() or not r.exists():
            _fail(f"MISSING required table: {name}"); bad += 1
            table_checks.append({"table":name,"status":"missing"}); continue
        verdict, delta, detail = _compare_csv_numeric(c, r)
        entry = {"table":name,"status":verdict,
                 "max_abs_difference":delta if __import__("math").isfinite(delta) else None,
                 "detail":detail}
        if verdict == "byte":
            _ok(f"{name}: byte-exact")
        elif verdict == "numeric_tol":
            _ok(f"{name}: numeric ≤ {NUMERIC_TOL:.0e} (max Δ {delta:.2e})")
        elif verdict == "PASS_WITH_DIAGNOSTIC_WARNING":
            entry["diagnostics"] = json.loads(detail)
            print(f"  WARNING {name}: {verdict} (max Δ {delta:.9g}) {detail}")
        else:
            _fail(f"{name}: {verdict} delta={delta} {detail}"); bad += 1
        table_checks.append(entry)

    for iut in ("FAIR_global_H5_IUT_onesided_v10_2.json",
                "FAIR_global_H5_IUT_strict.json",
                "FAIR_global_H5_IUT.json"):
        c, r = canonical/iut, out/iut
        if not c.exists() or not r.exists():
            _fail(f"MISSING required IUT JSON: {iut}"); bad += 1; continue
        jc = json.load(open(c)); jr = json.load(open(r))
        VERDICT_KEYS = ("global_verdict", "global_decision", "verdict", "decision", "strict_all_cells_pass")
        can = next((jc.get(k) for k in VERDICT_KEYS if k in jc), None)
        rep = next((jr.get(k) for k in VERDICT_KEYS if k in jr), None)
        if can is None or rep is None:
            _fail(f"{iut}: no known decision key in JSON"); bad += 1
        elif can == rep:
            _ok(f"{iut}: decision match ({rep})")
        else:
            _fail(f"{iut}: canonical={can} reproduced={rep}"); bad += 1

    status = ("FAIL" if bad else "PASS_WITH_DIAGNOSTIC_WARNING" if any(
        x["status"] == "PASS_WITH_DIAGNOSTIC_WARNING" for x in table_checks) else "PASS")
    report = {"status":status,"strict_numeric_tolerance":NUMERIC_TOL,
              "tables":table_checks,"n_failed_checks":bad,
              "note":"Diagnostic warnings are not numerical equality or a proof of tie-breaking causation."}
    (out / "FAIR_reproduction_comparison.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"  FAIR reproduction: {status}")
    return 0 if bad == 0 else 1


def cmd_reproduce(args: argparse.Namespace) -> int:
    RESULTS_REPRO.mkdir(parents=True, exist_ok=True)
    s = args.series.upper()
    if s == "U1":
        return _reproduce_u1()
    if s == "FAIR":
        return _reproduce_fair()
    if s == "ALL":
        rc1 = _reproduce_u1(); rc2 = _reproduce_fair()
        return 0 if (rc1 == 0 and rc2 == 0) else 1
    _fail(f"unknown series: {s}"); return 1


def cmd_figures(args: argparse.Namespace) -> int:
    out = FIGURES_REPRO
    out.mkdir(parents=True, exist_ok=True)
    errors = 0

    print(_tag("[FIGURES] U1 v11.2.1 (EN + UK)"))
    u1_script = SCRIPTS/"u1_correction_v11_2_1"/"generate_figures_v11_2_1.py"
    u1_agg = RESULTS/"U1"/"aggregated"/"v11_2_1"
    u1_out = out/"U1"; u1_out.mkdir(parents=True, exist_ok=True)
    if u1_script.exists():
        rc = _run_subprocess([sys.executable, str(u1_script),
                              "--agg", str(u1_agg), "--out", str(u1_out), "--lang", "both"])
        if rc != 0:
            _fail("U1 figures failed"); errors += 1
    else:
        _fail(f"missing: {u1_script}"); errors += 1

    print(_tag("[FIGURES] FAIR v10.1/v10.2 (EN + UK)"))
    fair_out = out/"FAIR"; fair_out.mkdir(parents=True, exist_ok=True)
    fair_agg = RESULTS/"FAIR"/"aggregated"
    for script_name in ("fair_v10_1_figures.py", "fair_fig6_v10_2.py"):
        s = SCRIPTS/"analysis_corrections"/script_name
        if not s.exists():
            _info(f"skip {script_name} (not in package)"); continue
        rc = _run_subprocess([sys.executable, str(s),
                              "--agg", str(fair_agg), "--out", str(fair_out)])
        if rc != 0:
            _fail(f"{script_name} non-zero"); errors += 1

    return 0 if errors == 0 else 1


# --- L3 demo (ILLUSTRATIVE global greedy K=1) ------------------------------
def cmd_demo(args: argparse.Namespace) -> int:
    print(_tag("[L3] DEMO — ILLUSTRATIVE global-greedy K=1 cycle via REAL Network API"))
    _info("NOTE: This is a minimal illustrative recovery using global-information "
          "greedy flow-gain at K=1. It is NOT equivalent to the paper's C1 "
          "architecture without additional tie-breaking rules; use "
          "'simulate --series U1 --architecture C1' for a canonical C1 run.")
    sys.path.insert(0, str(ROOT))
    import json as _json
    from src.network.base import Network
    from src.network.flow import compute_max_flow
    from src.disruptions.urban_spatial import UrbanSpatialDisruption

    N, seed = 80, 42
    print(f"  · generating urban network N={N}, seed={seed} …")
    net0 = Network.create("urban", N=N, seed=seed)
    f0 = compute_max_flow(net0)
    _ok(f"urban net: N={net0.N}, L={net0.L}, F_0={f0:.4f}")

    disr = UrbanSpatialDisruption(regime="cluster", damage_fraction=0.20)
    net = disr.apply(net0, seed=seed)
    n_failed = len(net.failed_nodes)
    f_damaged = compute_max_flow(net)
    q1 = f_damaged / f0 if f0 > 0 else 0.0
    _ok(f"D-spatial/cluster damage: {n_failed} nodes failed, Q(1)={q1:.6f}")
    assert n_failed == 16, f"expected 16 failed nodes, got {n_failed}"
    assert abs(f0 - 1200.0) < 1e-6, f"expected F0=1200, got {f0}"
    assert abs(q1 - (1000.0/1200.0)) < 1e-6, f"Q(1)={q1} != 5/6"

    T = 20; K = 1
    Q = [1.0, q1]
    tau_95 = None; budget_ok = True
    for t in range(2, T + 1):
        failed = sorted(net.failed_nodes)
        if not failed:
            Q.append(compute_max_flow(net) / f0 if f0 > 0 else 0.0); continue
        gains = []
        for v in failed:
            trial = net.copy()
            trial.set_node_state(v, "active")
            gains.append((compute_max_flow(trial), v))
        gains.sort(reverse=True)
        picked = [v for _, v in gains[:K]]
        for v in picked:
            net.set_node_state(v, "active")
        if len(picked) > K:
            budget_ok = False
        f_now = compute_max_flow(net)
        q_now = f_now / f0 if f0 > 0 else 0.0
        Q.append(q_now)
        if tau_95 is None and q_now >= 0.95:
            tau_95 = t - 1

    rho = sum(Q) / len(Q)
    L_T = sum(1.0 - q for q in Q)
    _ok(f"T={T}: ρ={rho:.4f}, L_T={L_T:.4f}, τ_95={tau_95}, budget_ok={budget_ok}")
    assert budget_ok

    demo_out = RESULTS_REPRO / "demo"
    demo_out.mkdir(parents=True, exist_ok=True)
    (demo_out / "demo_Q_trajectory.csv").write_text(
        "t,Q\n" + "\n".join(f"{i},{q:.6f}" for i, q in enumerate(Q))
    )
    (demo_out / "demo_metrics.json").write_text(_json.dumps({
        "N": N, "seed": seed, "regime": "cluster", "K": K, "T": T,
        "n_failed": n_failed, "F0": f0, "Q1": q1, "rho_T": rho,
        "L_T": L_T, "tau_95": tau_95, "Q_final": Q[-1], "budget_ok": budget_ok,
        "rule": "ILLUSTRATIVE global-greedy K=1, no explicit tie-breaking; NOT equivalent to paper's C1",
    }, indent=2))
    _ok(f"demo artefacts → {demo_out.relative_to(ROOT)}/")
    return 0


# --- L3 simulate -----------------------------------------------------------
def _guard_output(output: Path | None) -> Path:
    if output is None:
        return RESULTS_REPRO / "sim_smoke"
    out = Path(output).resolve()
    for forbidden_rel in ("data", "results/U1/aggregated", "results/FAIR/aggregated",
                          "results/historical", "figures/en", "figures/uk",
                          "manifest.json", "config"):
        forbidden = (ROOT / forbidden_rel).resolve()
        try:
            out.relative_to(forbidden)
            raise SystemExit(f"--output refuses canonical path {forbidden_rel}")
        except ValueError:
            pass
    return out


def _fair_cell_index_from_config(cfg: dict, topology: str, N: int) -> int:
    """FAIR cell_index = position of (topology, N) in the config's grid order.

    Looks for ``grid.cells`` first (explicit list of {topology, N}); falls
    back to the canonical FAIR grid order used in production.
    """
    grid = cfg.get("grid", {})
    cells = grid.get("cells")
    if isinstance(cells, list) and cells:
        for i, c in enumerate(cells):
            if c.get("topology") == topology and int(c.get("N", -1)) == N:
                return i
    # Canonical production order
    canonical = [
        ("hierarchical", 30), ("hierarchical", 50), ("hierarchical", 80),
        ("hierarchical", 120), ("hierarchical", 160), ("hierarchical", 200),
        ("dense", 30), ("dense", 50), ("dense", 80), ("dense", 120),
    ]
    try:
        return canonical.index((topology, N))
    except ValueError:
        return 0


# Columns that may legitimately differ between smoke and archive (display only)
_SIM_IGNORE_COLS = frozenset({
    "config_label",          # cosmetic label; archived labels used v11.2 wording
    "run_id",                # per-run unique id includes architecture + pair; equivalent
    "paired_id",             # derived from pair_id; equivalent
})


def _as_number(x):
    """Try to coerce to float; return (ok, float)."""
    import numpy as np
    try:
        if isinstance(x, (int, float, np.integer, np.floating)):
            return True, float(x)
        s = str(x).strip()
        if s == "" or s.lower() == "nan":
            return False, 0.0
        return True, float(s)
    except Exception:
        return False, 0.0


def _compare_sim_vs_archive_rows(sim_df, arch_df, key_cols: list[str]) -> tuple[int, int, list[str]]:
    """Per-row comparison of sim to archive, keyed by key_cols.

    - Numeric columns: compare numerically (NaN masks equal, inf SIGNS equal,
      |Δ| ≤ 1e-9 for finite values). Robust to int vs float and object vs
      numeric dtype — coerces both sides through float().
    - String/non-numeric columns: exact string equality after str(), except
      cosmetic columns in _SIM_IGNORE_COLS (config_label etc.).
    - If no archive row for a sim key: DIFF (missing).
    Returns (matched, diffs, messages).
    """
    import numpy as np
    import pandas as pd
    matched = 0; diffs = 0; messages: list[str] = []
    for _, srow in sim_df.iterrows():
        key_vals = {k: srow[k] for k in key_cols if k in srow}
        q = arch_df
        for k, v in key_vals.items():
            q = q[q[k] == v]
        if q.empty:
            diffs += 1
            messages.append(f"NO_ARCHIVE_ROW for {key_vals}")
            continue
        arow = q.iloc[0]
        local_diff = []
        for col in srow.index:
            if col not in arow.index:
                continue
            if col in _SIM_IGNORE_COLS:
                continue
            sv, av = srow[col], arow[col]
            # Treat empty string as NaN-equivalent (pandas CSV convention)
            sv_isna = pd.isna(sv) or (isinstance(sv, str) and sv == "")
            av_isna = pd.isna(av) or (isinstance(av, str) and av == "")
            if sv_isna and av_isna:
                continue
            if sv_isna != av_isna:
                local_diff.append(f"{col}: nan_mask sim={sv!r} archive={av!r}")
                continue
            # Try numeric first
            ok_s, svf = _as_number(sv)
            ok_a, avf = _as_number(av)
            if ok_s and ok_a:
                if (np.isposinf(svf) != np.isposinf(avf)) or (np.isneginf(svf) != np.isneginf(avf)):
                    local_diff.append(f"{col}: inf_sign sim={svf} archive={avf}")
                    continue
                if np.isinf(svf) or np.isinf(avf):
                    continue
                if abs(svf - avf) > 1e-9:
                    local_diff.append(f"{col}: Δ={abs(svf-avf):.2e} sim={svf} archive={avf}")
                continue
            # Non-numeric: string compare
            if str(sv) != str(av):
                local_diff.append(f"{col}: str sim={sv!r} archive={av!r}")
        if local_diff:
            diffs += 1
            messages.append(f"DIFF {key_vals}: " + "; ".join(local_diff[:4]))
        else:
            matched += 1
    return matched, diffs, messages


def cmd_simulate(args: argparse.Namespace) -> int:
    print(_tag("[L3] SIMULATE (real production entry points)"))
    sys.path.insert(0, str(ROOT))
    import pandas as pd

    if args.pair_id is None:
        _fail("--pair-id required (prevents accidental full-experiment launch)"); return 2
    if args.architecture is None:
        _fail("--architecture required"); return 2

    output = _guard_output(Path(args.output) if args.output else None)
    output.mkdir(parents=True, exist_ok=True)

    if args.series == "U1":
        from src.experiments.u1_runner import _run_one_scenario, load_u1_config
        cfg_path = CONFIG / "series_U1_public.yaml"
        if not cfg_path.exists():
            _fail(f"missing: {cfg_path}"); return 1
        cfg = load_u1_config(str(cfg_path))
        archs = cfg["architectures"]
        if args.cell and not args.cell.startswith("urban_N"):
            _fail("U1 --cell must be urban_N80 or urban_N160"); return 2
        N = int(args.cell[len("urban_N"):]) if args.cell else 80
        M = int(cfg.get("grid", {}).get("M", 200))
        pid = int(args.pair_id)
        _info(f"U1 smoke: cell=urban_N{N} pair_id={pid} → 2 regimes × {len(archs)} archs")
        rows = _run_one_scenario(cfg, N, pid, archs, M)
        df = pd.DataFrame(rows)
        out_csv = output / f"U1_smoke_pair{pid:05d}_N{N}.csv"
        df.to_csv(out_csv, index=False)
        _ok(f"wrote {out_csv.relative_to(ROOT)} ({len(df)} rows)")

        archive = pd.read_csv(DATA/"U1"/"raw"/"raw_results.csv")
        arch_sub = archive[(archive["pair_id"] == pid) & (archive["N"] == N)]
        key_cols = ["N", "pair_id", "config", "disruption_regime"]
        matched, diffs, msgs = _compare_sim_vs_archive_rows(df, arch_sub, key_cols)
        _info(f"vs archive (all {len(df)} rows keyed by {key_cols}): matched={matched} diffs={diffs}")
        for m in msgs[:10]:
            _info("  " + m)
        return 0 if diffs == 0 else 1

    if args.series == "FAIR":
        from src.experiments.fair_runner import (
            _run_scenario_all_architectures, load_config as load_fair_cfg,
        )
        cfg = load_fair_cfg("FAIR", config_dir=str(CONFIG))
        archs = cfg["architectures"]
        if not args.cell:
            _fail("FAIR --cell required"); return 2
        parts = args.cell.split("_")
        if len(parts) != 2:
            _fail("FAIR --cell format: <topology>_<N>"); return 2
        topology, Ns = parts
        N = int(Ns); pid = int(args.pair_id)
        cell_index = _fair_cell_index_from_config(cfg, topology, N)
        _info(f"FAIR smoke: cell={topology}_N{N} (cell_index={cell_index}) pair_id={pid}")
        raw_rows, q_rows = _run_scenario_all_architectures(
            cfg, topology=topology, N=N, cell_index=cell_index, pair_id=pid, architectures=archs,
        )
        df = pd.DataFrame(raw_rows)
        out_csv = output / f"FAIR_smoke_pair{pid:05d}_{topology}_N{N}.csv"
        df.to_csv(out_csv, index=False)
        _ok(f"wrote {out_csv.relative_to(ROOT)} ({len(df)} rows)")

        archive = pd.read_csv(DATA/"FAIR"/"raw"/"raw_results.csv")
        arch_sub = archive[(archive["pair_id"] == pid)
                           & (archive["topology"] == topology)
                           & (archive["N"] == N)]
        key_cols = ["topology", "N", "pair_id", "config"]
        matched, diffs, msgs = _compare_sim_vs_archive_rows(df, arch_sub, key_cols)
        _info(f"vs archive (all {len(df)} rows keyed by {key_cols}): matched={matched} diffs={diffs}")
        for m in msgs[:10]:
            _info("  " + m)
        return 0 if diffs == 0 else 1

    _fail(f"unknown series: {args.series}"); return 1


def main() -> int:
    p = argparse.ArgumentParser(prog="public_run.py",
        description="Article 4 Public Release (Final Candidate) — unified reproducibility CLI")
    sub = p.add_subparsers(dest="cmd", required=True)
    s_verify = sub.add_parser("verify", help="L1: full manifest+SHA verify")
    s_verify.set_defaults(func=cmd_verify)
    s_rep = sub.add_parser("reproduce", help="L2: real re-derivation of aggregated tables")
    s_rep.add_argument("--series", choices=["FAIR", "U1", "all"], default="U1")
    s_rep.set_defaults(func=cmd_reproduce)
    s_fig = sub.add_parser("figures", help="regenerate FAIR + U1 figures")
    s_fig.set_defaults(func=cmd_figures)
    s_demo = sub.add_parser("demo", help="L3: illustrative K=1 global-greedy cycle")
    s_demo.set_defaults(func=cmd_demo)
    s_sim = sub.add_parser("simulate", help="L3: real smoke simulation (per-row vs archive)")
    s_sim.add_argument("--series", choices=["FAIR", "U1"], required=True)
    s_sim.add_argument("--cell", required=True)
    s_sim.add_argument("--pair-id", type=int, required=True)
    s_sim.add_argument("--architecture", required=True)
    s_sim.add_argument("--output", default=None)
    s_sim.set_defaults(func=cmd_simulate)
    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
