"""Tests for stratified paired bootstrap per U1 Protocol v1.1 §4.3, §4.4."""
import numpy as np
import pytest

from src.analysis.u1_analysis import _stratified_resample_indices, cell_seed


def test_stratified_resample_preserves_strata():
    subtypes = np.array(["cluster"] * 67 + ["arterial"] * 67 + ["district"] * 66)
    rng = np.random.default_rng(42)
    for _ in range(100):
        idx = _stratified_resample_indices(subtypes, rng)
        resampled_subtypes = subtypes[idx]
        c_cluster = (resampled_subtypes == "cluster").sum()
        c_arterial = (resampled_subtypes == "arterial").sum()
        c_district = (resampled_subtypes == "district").sum()
        assert c_cluster == 67, f"cluster count {c_cluster}, expected 67"
        assert c_arterial == 67, f"arterial count {c_arterial}, expected 67"
        assert c_district == 66, f"district count {c_district}, expected 66"


def test_stratified_resample_returns_within_stratum():
    subtypes = np.array(["A", "A", "A", "B", "B"])
    rng = np.random.default_rng(1)
    idx = _stratified_resample_indices(subtypes, rng)
    # Every index drawn for stratum A must come from positions 0..2
    for pos_a in [0, 1, 2]:
        assert idx[pos_a] in [0, 1, 2]
    for pos_b in [3, 4]:
        assert idx[pos_b] in [3, 4]


def test_stratified_resample_deterministic_with_seed():
    subtypes = np.array(["C"] * 10 + ["D"] * 10)
    rng1 = np.random.default_rng(42)
    rng2 = np.random.default_rng(42)
    idx1 = _stratified_resample_indices(subtypes, rng1)
    idx2 = _stratified_resample_indices(subtypes, rng2)
    np.testing.assert_array_equal(idx1, idx2)


def test_cell_seed_deterministic():
    s1 = cell_seed("urban_N80", "Gamma_4_T100")
    s2 = cell_seed("urban_N80", "Gamma_4_T100")
    assert s1 == s2
    s3 = cell_seed("urban_N80", "Gamma_5_T100")
    assert s3 != s1
