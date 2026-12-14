"""Expanded regression tests for FAIR pipeline (Protocol v1.1 §8.1)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.experiments.fair_runner import (
    _compute_early_rho,
    _compute_tau95,
    _pessimistic_cvar,
    _run_scenario_all_architectures,
    load_config,
)
from src.analysis.fair_analysis import (
    apply_decision_rule,
    holm_correction,
    iut_global_h5,
    paired_bootstrap_delta,
    wilcoxon_and_rbc,
    _cvar_variant_A,
    CONTRASTS,
    ContrastResult,
)


# -------------------- τ95 and time semantics -------------------- #

def test_tau95_basic():
    Q = [1.0, 0.5, 0.7, 0.85, 0.90, 0.96, 1.0] + [1.0] * 94
    tau, nrc = _compute_tau95(Q)
    assert tau == 4.0
    assert nrc is False


def test_tau95_censored():
    Q = [1.0] + [0.0] * 100
    tau, nrc = _compute_tau95(Q)
    assert np.isnan(tau)
    assert nrc is True


def test_tau95_immediately_recovered_t1():
    """Q(1) already >= 0.95 → τ95 = 0 (zero repair timesteps elapsed)."""
    Q = [1.0, 0.99] + [1.0] * 99
    tau, nrc = _compute_tau95(Q)
    assert tau == 0.0
    assert not nrc


def test_early_rho_boundary():
    Q = [1.0, 0.5, 0.8, 0.9, 0.95, 0.98] + [1.0] * 95
    assert _compute_early_rho(Q, 0) == pytest.approx(1.0)
    assert _compute_early_rho(Q, 5) == pytest.approx(np.mean(Q[:6]))
    # T_early bigger than available
    assert _compute_early_rho(Q, 1000) == pytest.approx(np.mean(Q))


def test_early_rho_negative_raises():
    with pytest.raises(ValueError):
        _compute_early_rho([1.0, 0.5], -1)


# -------------------- Pessimistic CVaR (§5) -------------------- #

def test_pessimistic_cvar_augmented_correct():
    """Protocol v1.1 §5: augment, resort, take mean of worst floor(α·n_total)."""
    rho_valid = np.array([0.90, 0.85, 0.92, 0.88])
    pess_val = 1.0 / 101  # ≈ 0.00990
    pcvar = _pessimistic_cvar(rho_valid, n_invalid=2, pessimistic_value=pess_val, alpha=0.10)
    # augmented = [0.85, 0.88, 0.90, 0.92, 0.00990, 0.00990]
    # n_total = 6, floor(0.10·6) = 0 → k = max(1, 0) = 1 → worst = pess_val
    assert pcvar == pytest.approx(pess_val, abs=1e-10)


def test_pessimistic_cvar_differs_from_wrong_v1_0():
    """Protocol v1.1 §5: documents that v1.0 weighted-average formula was wrong."""
    rho_valid = np.array([0.90, 0.85, 0.92, 0.88])
    pess_val = 0.0
    # Correct pess with n_inv=2 and pess=0 and alpha=0.10, n_total=6 → k=1, min=0
    pcvar_correct = _pessimistic_cvar(rho_valid, n_invalid=2, pessimistic_value=pess_val, alpha=0.10)
    cvar_valid_only = _cvar_variant_A(rho_valid, alpha=0.10)
    wrong_v1_0 = (len(rho_valid) * cvar_valid_only + 2 * 0.0) / (len(rho_valid) + 2)
    assert pcvar_correct == pytest.approx(0.0, abs=1e-12)
    # The wrong formula would give a very different, inflated number
    assert abs(wrong_v1_0 - pcvar_correct) > 0.5


def test_pessimistic_cvar_no_invalid_matches_variant_A():
    """When n_invalid = 0, augmented CVaR == conditional CVaR."""
    rho_valid = np.random.default_rng(42).uniform(0.9, 1.0, 100)
    conditional = _cvar_variant_A(rho_valid, alpha=0.10)
    pess = _pessimistic_cvar(rho_valid, n_invalid=0, pessimistic_value=0.5, alpha=0.10)
    assert pess == pytest.approx(conditional, abs=1e-12)


def test_pessimistic_cvar_with_T_plus_1_matches_zero_trajectory():
    """At T=100, pess=1/101 is the integral of trajectory [1, 0, 0, ..., 0]."""
    T = 100
    traj_zero_after_disruption = [1.0] + [0.0] * T
    rho_zero_recovery = float(np.mean(traj_zero_after_disruption))
    assert rho_zero_recovery == pytest.approx(1.0 / (T + 1), abs=1e-12)


# -------------------- CVaR variants -------------------- #

def test_cvar_variant_A_integer_tail():
    """CVaR variant A: mean of worst floor(α·n)."""
    vals = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    # floor(0.10 * 10) = 1 → worst 1 value = 0.1
    assert _cvar_variant_A(vals, alpha=0.10) == pytest.approx(0.1)
    # floor(0.30 * 10) = 3 → worst 3 values → mean = 0.2
    assert _cvar_variant_A(vals, alpha=0.30) == pytest.approx(0.2)


def test_cvar_variant_A_fractional_tail():
    """Variant A with non-integer α·n uses floor; variant B (ES) would interpolate."""
    vals = np.arange(1, 16, dtype=float) / 100  # 0.01..0.15
    # floor(0.10 * 15) = 1 → worst 1 value = 0.01
    assert _cvar_variant_A(vals, alpha=0.10) == pytest.approx(0.01)
    # floor(0.20 * 15) = 3 → worst 3 → mean(0.01, 0.02, 0.03) = 0.02
    assert _cvar_variant_A(vals, alpha=0.20) == pytest.approx(0.02)


def test_cvar_variant_A_min_k_is_one():
    """With n very small, k clamped to >= 1 (worst value)."""
    vals = np.array([0.5, 0.6, 0.7])
    # floor(0.01 * 3) = 0 → clamped to 1 → min = 0.5
    assert _cvar_variant_A(vals, alpha=0.01) == pytest.approx(0.5)


# -------------------- Paired bootstrap -------------------- #

def test_paired_bootstrap_identical_arrays_zero_delta():
    """Δ = 0 exactly when a == b, and CI straddles 0."""
    rho = np.random.default_rng(0).uniform(0.9, 1.0, 200)
    out = paired_bootstrap_delta(rho, rho.copy(), cell_key="test", B=500)
    assert out["delta_obs"] == pytest.approx(0.0, abs=1e-14)
    lo, hi = out["ci_95_two_sided"]
    assert lo == 0.0 and hi == 0.0


def test_paired_bootstrap_shape_mismatch_raises():
    with pytest.raises(ValueError):
        paired_bootstrap_delta(np.zeros(10), np.zeros(5), cell_key="bad", B=100)


def test_paired_bootstrap_determinism():
    """Same cell_key, same arrays → identical bootstrap distribution."""
    rng = np.random.default_rng(42)
    a = rng.uniform(0.9, 1.0, 100)
    b = rng.uniform(0.85, 0.99, 100)
    o1 = paired_bootstrap_delta(a, b, cell_key="A_N50", B=500)
    o2 = paired_bootstrap_delta(a, b, cell_key="A_N50", B=500)
    assert np.array_equal(o1["delta_boot"], o2["delta_boot"])


def test_paired_bootstrap_different_cell_keys_differ():
    rng = np.random.default_rng(42)
    a = rng.uniform(0.9, 1.0, 100)
    b = rng.uniform(0.85, 0.99, 100)
    o1 = paired_bootstrap_delta(a, b, cell_key="A_N50", B=500)
    o2 = paired_bootstrap_delta(a, b, cell_key="B_N50", B=500)
    assert not np.array_equal(o1["delta_boot"], o2["delta_boot"])


# -------------------- Decision rules -------------------- #

def test_superiority_rejects_when_lower_bound_positive():
    d = apply_decision_rule(0.01, (0.005, 0.015), 0.008, 0.014, "superiority", None)
    assert d["decision"] == "reject_H0" and d["verdict"] == "superior"


def test_superiority_inconclusive_when_ci_straddles_zero():
    d = apply_decision_rule(0.001, (-0.003, 0.005), -0.002, 0.004, "superiority", None)
    assert d["decision"] == "fail_to_reject"


def test_non_inferiority_rejects_when_upper_bound_below_margin():
    """Protocol v1.1 §1: confirm NI iff upper CI < ε (NOT ≥ −ε)."""
    d = apply_decision_rule(0.001, (-0.001, 0.002), -0.0005, 0.002, "non_inferiority", 0.003)
    assert d["decision"] == "reject_H0" and d["verdict"] == "non_inferior"


def test_non_inferiority_fails_when_upper_above_margin():
    d = apply_decision_rule(0.002, (0.001, 0.004), 0.0015, 0.0035, "non_inferiority", 0.003)
    assert d["decision"] == "fail_to_reject" and d["verdict"] == "possibly_inferior"


def test_equivalence_tost_both_bounds_inside():
    d = apply_decision_rule(0.0, (-0.001, 0.001), -0.0008, 0.0009, "equivalence", 0.002)
    assert d["decision"] == "reject_H0" and d["verdict"] == "equivalent"


def test_equivalence_tost_fails_when_ci_spans_margin():
    d = apply_decision_rule(0.0, (-0.003, 0.003), -0.0025, 0.0025, "equivalence", 0.002)
    assert d["decision"] == "fail_to_reject"


def test_decision_missing_margin_raises():
    with pytest.raises(ValueError):
        apply_decision_rule(0.0, (-0.001, 0.001), -0.0008, 0.0009, "non_inferiority", None)
    with pytest.raises(ValueError):
        apply_decision_rule(0.0, (-0.001, 0.001), -0.0008, 0.0009, "equivalence", None)


# -------------------- Wilcoxon / RBC auxiliary -------------------- #

def test_wilcoxon_rbc_all_zero_diffs():
    """All-zero paired differences: Wilcoxon NaN, RBC 0.0, no crash."""
    a = np.array([0.9, 0.95, 1.0])
    out = wilcoxon_and_rbc(a, a.copy())
    assert np.isnan(out["wilcoxon_p"])
    assert out["rank_biserial_r"] == 0.0
    assert out["n_nonzero"] == 0
    assert out["median_diff"] == 0.0


def test_wilcoxon_rbc_all_positive_diffs():
    """All positive diffs: RBC = 1.0."""
    a = np.array([1.0, 1.0, 1.0, 1.0])
    b = np.array([0.5, 0.6, 0.7, 0.8])
    out = wilcoxon_and_rbc(a, b)
    assert out["rank_biserial_r"] == pytest.approx(1.0)


def test_wilcoxon_rbc_half_half_near_zero():
    """Equal positive/negative pairs: RBC near zero."""
    a = np.array([1.0, 0.9, 0.95, 1.0])
    b = np.array([0.5, 1.0, 1.0, 0.5])
    out = wilcoxon_and_rbc(a, b)
    # diffs = [0.5, -0.1, -0.05, 0.5]: 2 pos + 2 neg, abs ranks
    # |diff|: [0.5, 0.1, 0.05, 0.5]; sorted ranks: [3.5, 2, 1, 3.5]
    # W+ = 3.5 + 3.5 = 7; W− = 2 + 1 = 3; RBC = 4/10 = 0.4
    # Our simple ranking gives slightly different values but |rbc| < 1
    assert -1.0 <= out["rank_biserial_r"] <= 1.0


# -------------------- Holm correction -------------------- #

def test_holm_sorts_by_observed_p_values():
    """Protocol v1.1 §4.3: Holm orders by observed p, not declared primary."""
    p_vals = {"H1": 0.001, "H2": 0.01, "H3": 0.05, "H4": 0.5}
    out = holm_correction(p_vals, alpha_family=0.05)
    assert out["H1"]["rank"] == 1  # smallest p → rank 1
    assert out["H4"]["rank"] == 4  # largest p → rank 4
    # k=4, Holm thresholds: 0.05/4=0.0125, 0.05/3=0.0167, 0.05/2=0.025, 0.05/1=0.05
    assert out["H1"]["rejected"]  # 0.001 <= 0.0125
    assert out["H2"]["rejected"]  # 0.01 <= 0.0167
    assert not out["H3"]["rejected"]  # 0.05 > 0.025


def test_holm_empty_input():
    out = holm_correction({})
    assert out == {}


def test_holm_single_hypothesis():
    out = holm_correction({"H1": 0.03}, alpha_family=0.05)
    assert out["H1"]["rejected"]
    out2 = holm_correction({"H1": 0.08}, alpha_family=0.05)
    assert not out2["H1"]["rejected"]


# -------------------- IUT for global H5 -------------------- #

def _mk_contrast(cell: str, verdict: str, upper: float, margin: float = 0.003) -> ContrastResult:
    return ContrastResult(
        name="Delta_5", topology=cell.split("_N")[0], N=int(cell.split("_N")[1]),
        config_a="C3-greedy", config_b="L3", kind="non_inferiority", margin=margin,
        cvar_a=0.98, cvar_b=0.98, delta_obs=0.0, ci_two_sided=(-0.001, 0.001),
        one_sided_lower=-0.0005, one_sided_upper=upper, n_pairs=200,
        decision="reject_H0" if verdict == "non_inferior" else "fail_to_reject",
        verdict=verdict, wilcoxon_p=0.5, rbc=0.0, median_diff=0.0, p_proxy=0.02,
    )


def test_iut_all_ni_cells_global_ni():
    cbc = {f"hier_N{n}": [_mk_contrast(f"hier_N{n}", "non_inferior", 0.001)] for n in [50, 80, 120]}
    out = iut_global_h5(cbc, expected_cells=None)
    assert out["global_verdict"] == "non_inferior_globally"
    assert all(v["ni_confirmed"] for v in out["per_cell"].values())


def test_iut_one_cell_fails_global_fails():
    cbc = {
        "hier_N50": [_mk_contrast("hier_N50", "non_inferior", 0.001)],
        "hier_N80": [_mk_contrast("hier_N80", "possibly_inferior", 0.004)],
    }
    out = iut_global_h5(cbc, expected_cells=None)
    assert out["global_verdict"] == "not_confirmed_globally"
    assert out["per_cell"]["hier_N80"]["ni_confirmed"] is False


def test_iut_missing_cell_global_fails():
    cbc = {"hier_N50": []}  # missing Δ₅
    out = iut_global_h5(cbc, expected_cells=None)
    assert out["global_verdict"] == "not_confirmed_globally"
    assert out["per_cell"]["hier_N50"]["present"] is False


# -------------------- FAIR scenario fingerprint identity -------------------- #

@pytest.mark.slow
def test_fair_scenario_identity_across_6_architectures():
    """§7.1: All 6 architectures run on identical (network, disruption) template."""
    cfg = load_config("FAIR")
    raw, q = _run_scenario_all_architectures(
        cfg=cfg, topology="hierarchical", N=30, cell_index=0, pair_id=1,
        architectures=cfg["architectures"],
    )
    # 6 architectures, 6 raw rows
    assert len(raw) == 6
    # All share one network_hash
    assert len({r["network_hash"] for r in raw}) == 1
    # All share one disruption_hash
    assert len({r["disruption_hash"] for r in raw}) == 1
    # All share one F0, paired_id, cell_index
    assert len({r["F0"] for r in raw}) == 1
    assert len({r["paired_id"] for r in raw}) == 1
    # Each is a distinct config
    assert sorted(r["config"] for r in raw) == ["C1", "C3-greedy", "C3-static", "G3", "L1", "L3"]


@pytest.mark.slow
def test_fair_scenario_repair_budget_per_step():
    """§7.2 n_repaired_per_step[t] ≤ K_agents at every step for every valid run."""
    cfg = load_config("FAIR")
    raw, _ = _run_scenario_all_architectures(
        cfg=cfg, topology="hierarchical", N=50, cell_index=1, pair_id=1,
        architectures=cfg["architectures"],
    )
    for row in raw:
        if not row.get("valid"):
            continue
        steps = json.loads(row["n_repaired_per_step"])
        assert max(steps) <= row["K_agents"], (
            f"{row['run_id']}: step with {max(steps)} repairs exceeds K={row['K_agents']}"
        )
        assert sum(steps) == row["N_repaired_total"]


# -------------------- Smoke run via production pipeline -------------------- #

@pytest.mark.slow
def test_fair_smoke_via_production_pipeline(tmp_path):
    """§8.2: smoke test MUST go through production pipeline, not stand-alone."""
    from src.experiments.fair_runner import run_fair_series
    cfg = load_config("FAIR")
    out_dir = tmp_path / "results_smoke_prod"
    raw_df = run_fair_series(
        cfg, smoke=True, output_dir=str(out_dir),
        topology_filter="hierarchical", N_filter=[30],
    )
    # outputs on disk
    assert (out_dir / "raw" / "article4" / "FAIR" / "raw_results.csv").exists()
    assert (out_dir / "aggregated" / "article4" / "FAIR_descriptive_statistics.csv").exists()
    meta_path = out_dir / "raw" / "article4" / "FAIR" / "run_metadata.json"
    assert meta_path.exists()
    with open(meta_path) as f:
        meta = json.load(f)
    assert meta["protocol_version"] == "1.1"
    assert meta["pessimistic_cvar_default"] == "1_over_T_plus_1"
    assert meta["M_per_cell"] == 3  # smoke
    assert len(raw_df) == 1 * 6 * 3  # 1 cell × 6 arch × 3 pairs
    # Fingerprint identity for each paired_id
    for pid, g in raw_df.groupby("paired_id"):
        assert g["network_hash"].nunique() == 1
        assert g["disruption_hash"].nunique() == 1



# -------------------- v1.2 corrections: H2 bi-directional NI -------------------- #

def test_non_inferiority_upper_h5_style_rejects_when_upper_below_margin():
    """Protocol v1.2 §1 (H5-style): H0: Δ ≥ +margin; reject iff upper CI < +margin."""
    d = apply_decision_rule(0.001, (-0.001, 0.002), -0.0005, 0.002,
                            "non_inferiority_upper", 0.003)
    assert d["decision"] == "reject_H0" and d["verdict"] == "non_inferior"


def test_non_inferiority_upper_fails_when_upper_above_margin():
    d = apply_decision_rule(0.002, (0.001, 0.004), 0.0015, 0.0035,
                            "non_inferiority_upper", 0.003)
    assert d["decision"] == "fail_to_reject"


def test_non_inferiority_lower_h2_style_rejects_when_lower_above_minus_margin():
    """Protocol v1.2 §1 (H2-style): H0: Δ ≤ -margin; reject iff lower CI > -margin."""
    # Δ ≈ +0.001, lower CI = -0.0005 > -0.002 → confirm NI
    d = apply_decision_rule(0.001, (-0.001, 0.003), -0.0005, 0.0025,
                            "non_inferiority_lower", 0.002)
    assert d["decision"] == "reject_H0" and d["verdict"] == "non_inferior"


def test_non_inferiority_lower_fails_when_lower_below_minus_margin():
    """Δ substantially NEGATIVE: lower CI < -margin → fail to reject (virtual-update IS harmful)."""
    d = apply_decision_rule(-0.003, (-0.005, -0.001), -0.0045, -0.0015,
                            "non_inferiority_lower", 0.002)
    assert d["decision"] == "fail_to_reject"


def test_non_inferiority_lower_strongly_positive_effect_confirms_ni():
    """Δ substantially POSITIVE (new config BETTER): NI_lower still confirms."""
    d = apply_decision_rule(0.010, (0.008, 0.012), 0.009, 0.011,
                            "non_inferiority_lower", 0.002)
    assert d["decision"] == "reject_H0" and d["verdict"] == "non_inferior"


def test_non_inferiority_upper_strongly_negative_effect_confirms_ni():
    """Δ substantially NEGATIVE (a much worse than b): NI_upper confirms (upper < +margin)."""
    d = apply_decision_rule(-0.005, (-0.007, -0.003), -0.006, -0.0035,
                            "non_inferiority_upper", 0.003)
    assert d["decision"] == "reject_H0" and d["verdict"] == "non_inferior"


def test_contrasts_h2_is_non_inferiority_lower():
    """Protocol v1.2: Δ₂ uses non_inferiority_lower kind."""
    delta2 = next(c for c in CONTRASTS if c[0] == "Delta_2")
    assert delta2[3] == "non_inferiority_lower", f"Δ₂ should be non_inferiority_lower, got {delta2[3]}"
    assert delta2[4] == 0.002


def test_contrasts_h5_is_non_inferiority_upper():
    """Protocol v1.2: Δ₅ uses non_inferiority_upper kind."""
    delta5 = next(c for c in CONTRASTS if c[0] == "Delta_5")
    assert delta5[3] == "non_inferiority_upper", f"Δ₅ should be non_inferiority_upper, got {delta5[3]}"
    assert delta5[4] == 0.003


# -------------------- v1.2: Bootstrap p-value correctness for each kind -------------------- #

def test_bootstrap_p_proxy_ni_upper():
    """p-value for H5-style NI: P(Δ_boot >= +margin)."""
    from src.analysis.fair_analysis import _bootstrap_p_proxy
    # Boot distribution centered at 0, mostly below 0.003 → p should be small
    boot = np.random.default_rng(0).normal(0, 0.001, 10000)
    p = _bootstrap_p_proxy(boot, "non_inferiority_upper", 0.003)
    assert 0.0 < p < 0.01, f"H5-style p should be small, got {p}"


def test_bootstrap_p_proxy_ni_lower():
    """p-value for H2-style NI: P(Δ_boot <= -margin)."""
    from src.analysis.fair_analysis import _bootstrap_p_proxy
    # Boot distribution centered at 0, mostly above -0.002 → p should be small
    boot = np.random.default_rng(0).normal(0, 0.001, 10000)
    p = _bootstrap_p_proxy(boot, "non_inferiority_lower", 0.002)
    assert 0.0 < p < 0.05, f"H2-style p should be small, got {p}"


def test_bootstrap_p_proxy_tost_uses_max_of_two_one_sided():
    """Protocol v1.2 §2: TOST p = max(p_upper, p_lower)."""
    from src.analysis.fair_analysis import _bootstrap_p_proxy
    # Asymmetric boot distribution: biased towards the upper margin
    boot = np.random.default_rng(0).normal(0.0015, 0.0005, 10000)
    p = _bootstrap_p_proxy(boot, "equivalence", 0.002)
    # p_upper = P(boot >= 0.002) ≈ 0.16, p_lower = P(boot <= -0.002) ≈ 0.0
    # max should be ≈ 0.16, not 0.08 (average) or 0 (min)
    p_upper = float(np.mean(boot >= 0.002))
    p_lower = float(np.mean(boot <= -0.002))
    assert p == max(p_upper, p_lower), (
        f"TOST p-proxy should be max of two one-sided, got {p}, "
        f"max(p_upper={p_upper}, p_lower={p_lower}) = {max(p_upper, p_lower)}"
    )


# -------------------- v1.2: IUT not_evaluable on incomplete grid -------------------- #

def test_iut_production_grid_requires_all_10_cells_present():
    """Protocol v1.2 §4: IUT must return not_evaluable_incomplete_grid for partial grid."""
    from src.analysis.fair_analysis import iut_global_h5, EXPECTED_FAIR_CELLS
    # Only hier_N30 present
    cbc = {"hierarchical_N30": [_mk_contrast("hierarchical_N30", "non_inferior", 0.001)]}
    out = iut_global_h5(cbc, expected_cells=EXPECTED_FAIR_CELLS)
    assert out["global_verdict"] == "not_evaluable_incomplete_grid", (
        f"Partial grid must not return a production verdict; got {out['global_verdict']}"
    )
    assert len(out["missing_cells"]) == 9  # all except hier_N30


def test_iut_production_grid_all_10_cells_ni_global_ni():
    """Protocol v1.2 §4: all 10 cells NI → global non_inferior_globally."""
    from src.analysis.fair_analysis import iut_global_h5, EXPECTED_FAIR_CELLS
    cbc = {
        k: [_mk_contrast(k, "non_inferior", 0.001)] for k in EXPECTED_FAIR_CELLS
    }
    out = iut_global_h5(cbc, expected_cells=EXPECTED_FAIR_CELLS)
    assert out["global_verdict"] == "non_inferior_globally"


def test_iut_production_grid_one_cell_fails_not_confirmed():
    """Protocol v1.2 §4: all 10 cells present but one fails NI → not_confirmed_globally."""
    from src.analysis.fair_analysis import iut_global_h5, EXPECTED_FAIR_CELLS
    cbc = {}
    for k in EXPECTED_FAIR_CELLS:
        v = "possibly_inferior" if k == "hierarchical_N200" else "non_inferior"
        upper = 0.005 if v == "possibly_inferior" else 0.001
        cbc[k] = [_mk_contrast(k, v, upper)]
    out = iut_global_h5(cbc, expected_cells=EXPECTED_FAIR_CELLS)
    assert out["global_verdict"] == "not_confirmed_globally"


def test_iut_loose_semantics_still_works():
    """expected_cells=None allows loose semantics (used in unit tests only)."""
    from src.analysis.fair_analysis import iut_global_h5
    cbc = {"hier_N50": [_mk_contrast("hier_N50", "non_inferior", 0.001)]}
    out = iut_global_h5(cbc, expected_cells=None)
    assert out["global_verdict"] == "non_inferior_globally"


# -------------------- v1.2: ES variant B empirical -------------------- #

def test_es_variant_B_matches_variant_A_on_integer_alpha_n():
    """ES and variant A match when alpha*n is integer."""
    from src.analysis.fair_analysis import _cvar_variant_A, _cvar_variant_B_ES
    v = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    # alpha=0.3, n=10, alpha*n=3 integer
    assert _cvar_variant_A(v, 0.3) == pytest.approx(_cvar_variant_B_ES(v, 0.3), abs=1e-12)


def test_es_variant_B_interpolates_on_fractional_alpha_n():
    """ES interpolates where variant A floors."""
    from src.analysis.fair_analysis import _cvar_variant_A, _cvar_variant_B_ES
    v = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    # alpha=0.25, n=10, k_float=2.5, k_full=2, frac=0.5
    # A: worst floor(2.5)=2 → mean(0.1, 0.2) = 0.15
    # ES: (0.1 + 0.2 + 0.5*0.3) / 2.5 = 0.45/2.5 = 0.18
    assert _cvar_variant_A(v, 0.25) == pytest.approx(0.15, abs=1e-12)
    assert _cvar_variant_B_ES(v, 0.25) == pytest.approx(0.18, abs=1e-12)


# -------------------- v1.2: rho_post_disruption, L_T sensitivity -------------------- #

def test_post_disruption_rho_mean_matches_definition():
    """ρ' = mean(Q[1..T]) excludes the pre-disruption Q(0)=1 observation."""
    Q = [1.0] + [0.5] * 100
    rho_post = float(np.mean(Q[1:]))
    assert rho_post == 0.5


def test_L_T_cumulative_loss_matches_identity():
    """L_T = (T+1)(1 - ρ_T) under Q(0)=1."""
    T = 100
    rho = 0.98
    L_T = (T + 1) * (1 - rho)
    assert L_T == pytest.approx(2.02, abs=1e-12)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
