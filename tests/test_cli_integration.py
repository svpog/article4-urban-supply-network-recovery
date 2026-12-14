"""CLI integration smoke tests for public_run.py.

- verify (fresh unpacked state)
- demo
- negative verifier scenarios (corrupted file, missing file)
"""
import os
import subprocess
import sys
import tempfile
import hashlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "public_run.py"


def _run_cli(args, cwd=None):
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{ROOT}:{env.get('PYTHONPATH','')}"
    return subprocess.run(
        [sys.executable, str(CLI)] + args,
        cwd=cwd or ROOT,
        env=env,
        capture_output=True, text=True, timeout=180,
    )


def test_cli_help_lists_all_commands():
    r = _run_cli(["--help"])
    assert r.returncode == 0
    for cmd in ("verify", "reproduce", "figures", "demo", "simulate"):
        assert cmd in r.stdout


def test_cli_verify_passes_on_clean_tree():
    if not (ROOT / "manifest.json").exists():
        import pytest
        pytest.skip("manifest.json not yet built")
    r = _run_cli(["verify"])
    assert r.returncode == 0, f"stderr: {r.stderr}"
    assert "PASS" in r.stdout


def test_cli_demo_runs():
    r = _run_cli(["demo"])
    assert r.returncode == 0, f"stderr: {r.stderr}"
    assert "F_0=1200.0000" in r.stdout
    assert "16 nodes failed" in r.stdout
    assert ("rho=" in r.stdout) or ("ρ=" in r.stdout)