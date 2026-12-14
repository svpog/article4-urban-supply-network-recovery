"""Negative tests for verifier — operate on temp copies.

CRITICAL FIX (A4-06 §2): never use os.link() for files that tests mutate.
A hardlink shares the inode with the canonical file, so write_text() on a
"copy" corrupts the original. This file now uses only shutil.copy2.

Each test also records SHA-256 of a sample of canonical manifest files
before and after execution and fails if they changed.
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import shutil

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "public_run.py"
MANIFEST = ROOT / "manifest.json"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _run(args, cwd):
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{cwd}:{env.get('PYTHONPATH','')}"
    return subprocess.run(
        [sys.executable, str(cwd / "public_run.py")] + args,
        cwd=cwd, env=env, capture_output=True, text=True, timeout=180,
    )


def _make_copy(tmp_path):
    """Recursive copy of the package root using shutil.copy2.

    NEVER uses os.link — this prevents accidental corruption of the
    canonical tree through shared inodes. Slower but safe.
    """
    dst = tmp_path / "pkg"
    dst.mkdir()
    for dirpath, dirs, files in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        if any(p in rel.split(os.sep)
               for p in ("__pycache__", ".pytest_cache", "reproduced")):
            continue
        tgt = dst / rel if rel != "." else dst
        tgt.mkdir(parents=True, exist_ok=True)
        for f in files:
            if f.endswith(".pyc"):
                continue
            src = Path(dirpath) / f
            shutil.copy2(src, tgt / f)
    return dst


# --- canonical-tree immutability guard -------------------------------------
# A small, high-risk sample: history, config, docs, scripts, FAIR aggregated.
# Any mutation of ANY file in this list during tests indicates the negative
# tests leaked through a shared inode or wrote outside the temp copy.
_IMMUTABILITY_SAMPLE_RELS = [
    "results/historical/M3_report.txt",
    "results/historical/M1_report.txt",
    "results/historical/M2_report.txt",
    "results/historical/M0_report.txt",
    "results/historical/M4_report.txt",
    "results/historical/M5ceiling_report.txt",
    "results/historical/M4ext_report.txt",
    "manifest.json",
    "public_run.py",
    "CITATION.cff",
    "LICENSE",
    "README.md",
    "README_UA.md",
    "data/U1/raw/raw_results.csv",
    "data/FAIR/raw/raw_results.csv",
    "results/U1/aggregated/v11_2_1/U1_Gamma_contrasts_v11_2_1.csv",
    "results/FAIR/aggregated/FAIR_contrasts.csv",
    "src/analysis/u1_analysis.py",
    "src/analysis/fair_analysis.py",
    "src/experiments/fair_runner.py",
    "src/experiments/u1_runner.py",
]


@pytest.fixture
def immutability_guard():
    """Fixture: snapshot SHA-256 of sample canonical files; assert unchanged
    at test teardown. Fails the test if ANY canonical file was mutated."""
    before = {}
    for rel in _IMMUTABILITY_SAMPLE_RELS:
        p = ROOT / rel
        if p.exists():
            before[rel] = _sha256(p)
    yield
    diffs = []
    for rel, h0 in before.items():
        p = ROOT / rel
        if not p.exists():
            diffs.append(f"{rel}: VANISHED")
            continue
        h1 = _sha256(p)
        if h0 != h1:
            diffs.append(f"{rel}: SHA changed {h0[:12]} -> {h1[:12]}")
    assert not diffs, "canonical tree mutated by negative tests: " + "; ".join(diffs)


def test_negative_missing_registered_file(tmp_path, immutability_guard):
    if not MANIFEST.exists():
        pytest.skip("manifest not built")
    pkg = _make_copy(tmp_path)
    victim = pkg / "src" / "network" / "flow.py"
    victim.unlink()
    r = _run(["verify"], cwd=pkg)
    assert r.returncode != 0, "verify must fail on missing registered file"
    assert "missing: src/network/flow.py" in (r.stdout + r.stderr)


def test_negative_extra_unregistered_file(tmp_path, immutability_guard):
    if not MANIFEST.exists():
        pytest.skip("manifest not built")
    pkg = _make_copy(tmp_path)
    (pkg / "unregistered_stowaway.txt").write_text("should trigger fail\n")
    r = _run(["verify"], cwd=pkg)
    assert r.returncode != 0, "verify must fail on stowaway"
    assert "unregistered_stowaway.txt" in (r.stdout + r.stderr)


def test_negative_corrupted_file_after_200th(tmp_path, immutability_guard):
    """Corrupt a non-canonical file beyond index 200 and verify still fails."""
    if not MANIFEST.exists():
        pytest.skip("manifest not built")
    pkg = _make_copy(tmp_path)
    with open(pkg / "manifest.json") as f:
        m = json.load(f)
    files = list(m["files"].keys())
    victim = None
    for i, rel in enumerate(files):
        if i > 200 and rel.endswith((".md", ".py", ".yaml", ".txt")) and (pkg / rel).exists():
            victim = rel
            break
    assert victim, "no suitable victim beyond index 200"
    # Sanity: verify victim path in temp copy is not the same inode as canonical
    tmp_victim = pkg / victim
    canon_victim = ROOT / victim
    if canon_victim.exists():
        assert tmp_victim.stat().st_ino != canon_victim.stat().st_ino, \
            "temp copy shares inode with canonical — hardlink bug!"
    tmp_victim.write_text("!!! intentionally corrupted for negative test !!!\n")
    r = _run(["verify"], cwd=pkg)
    assert r.returncode != 0, f"verify must fail on corrupted {victim}"
    assert victim in (r.stdout + r.stderr) or "SHA mismatch" in (r.stdout + r.stderr)


def test_negative_missing_manifest(tmp_path, immutability_guard):
    pkg = _make_copy(tmp_path)
    if (pkg / "manifest.json").exists():
        (pkg / "manifest.json").unlink()
    r = _run(["verify"], cwd=pkg)
    assert r.returncode != 0
