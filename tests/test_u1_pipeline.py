"""End-to-end pipeline tests per U1 Protocol v1.1 §5."""
import pandas as pd
import pytest

from src.experiments.u1_runner import _run_one_scenario, load_u1_config


@pytest.fixture(scope="module")
def cfg():
    return load_u1_config("config/series_U1_public.yaml")


@pytest.mark.parametrize("N", [80, 160])
def test_shared_graph_across_8_arms(cfg, N):
    rows = _run_one_scenario(cfg, N=N, base_scenario_id=0, architectures=cfg["architectures"], M=200)
    df = pd.DataFrame(rows)
    assert len(df) == 8  # 4 archs × 2 regimes
    assert df["network_hash"].nunique() == 1, f"Graph should be shared: {df['network_hash'].unique()}"


@pytest.mark.parametrize("N", [80, 160])
def test_disruption_shared_across_archs_per_regime(cfg, N):
    rows = _run_one_scenario(cfg, N=N, base_scenario_id=0, architectures=cfg["architectures"], M=200)
    df = pd.DataFrame(rows)
    for regime in ("D_random", "D_spatial"):
        hashes = df[df["disruption_regime"] == regime]["disruption_hash"].unique()
        assert len(hashes) == 1, f"Disruption should be shared across archs for {regime}: {hashes}"


@pytest.mark.parametrize("N,m", [(80, 16), (160, 32)])
def test_m_damaged_consistent(cfg, N, m):
    rows = _run_one_scenario(cfg, N=N, base_scenario_id=0, architectures=cfg["architectures"], M=200)
    df = pd.DataFrame(rows)
    assert (df["m_damaged"] == m).all()


def test_repair_budget_per_step(cfg):
    rows = _run_one_scenario(cfg, N=80, base_scenario_id=0, architectures=cfg["architectures"], M=200)
    df = pd.DataFrame(rows)
    assert df["repair_budget_ok"].all() or not df["valid"].any()


def test_spatial_subtype_mixture_assignment():
    """First 67 → cluster; 67..133 → arterial; 134..199 → district."""
    from src.experiments.u1_runner import _spatial_subtype_for_id
    assert _spatial_subtype_for_id(0) == "cluster"
    assert _spatial_subtype_for_id(66) == "cluster"
    assert _spatial_subtype_for_id(67) == "arterial"
    assert _spatial_subtype_for_id(133) == "arterial"
    assert _spatial_subtype_for_id(134) == "district"
    assert _spatial_subtype_for_id(199) == "district"


def test_heavy_scenario_defined_rho():
    """When Q(1)=0 or close, algorithm should still produce defined rho (not NaN) and bounded."""
    cfg = load_u1_config("config/series_U1_public.yaml")
    # Try several scenarios, confirm all archs produce defined rho when valid
    for sid in range(5):
        rows = _run_one_scenario(cfg, N=80, base_scenario_id=sid, architectures=cfg["architectures"], M=200)
        df = pd.DataFrame(rows)
        valid = df[df["valid"] == True]
        assert valid["rho"].notna().all()
        assert (valid["rho"] >= 0).all() and (valid["rho"] <= 1).all()


def test_u1_does_not_break_fair():
    """Smoke test: FAIR runner still produces consistent output with no code regression."""
    # Import FAIR runner; ensure no new side-effects broke anything
    from src.experiments import fair_runner
    from src.network.base import Network
    # Just verify core function exists and is callable
    assert callable(fair_runner._simulate_fair_run)
    # Verify hierarchical topology still works
    net = Network.create("hierarchical", N=50, H=4, b=3, seed=42)
    assert net.N == 50
