"""Tests for src/disruptions/urban_spatial.py per U1 Protocol v1.1 §2 and §5."""
import math

import pytest

from src.network.base import Network
from src.disruptions.urban_spatial import UrbanSpatialDisruption


@pytest.mark.parametrize("N,m", [(80, 16), (160, 32)])
@pytest.mark.parametrize("regime", ["random", "cluster", "arterial", "district"])
def test_urban_disruption_equal_m(N, m, regime):
    net = Network.create("urban", N=N, seed=500)
    d = UrbanSpatialDisruption(regime=regime, damage_fraction=0.20)
    net_d = d.apply(net, seed=12)
    meta = net_d.disruption_metadata
    assert len(meta["damaged_nodes"]) == m
    assert len(set(meta["damaged_nodes"])) == m
    assert meta["m"] == m


@pytest.mark.parametrize("regime", ["random", "cluster", "arterial", "district"])
def test_urban_disruption_determinism(regime):
    net = Network.create("urban", N=80, seed=100)
    d = UrbanSpatialDisruption(regime=regime)
    net_d1 = d.apply(net, seed=55)
    net_d2 = d.apply(net, seed=55)
    assert net_d1.disruption_metadata["damaged_nodes"] == net_d2.disruption_metadata["damaged_nodes"]
    assert (net_d1.disruption_metadata["disruption_fingerprint"]
            == net_d2.disruption_metadata["disruption_fingerprint"])


def test_district_regime_prioritizes_chosen_district():
    """D-district with indicator(d_i != d) MUST pick chosen district first (indicator=0)."""
    net = Network.create("urban", N=80, seed=200)
    d = UrbanSpatialDisruption(regime="district")
    net_d = d.apply(net, seed=7)
    meta = net_d.disruption_metadata
    chosen = meta["target_descr"]["district_id"]
    urban = net.graph.graph["urban"]
    # Count damaged nodes in chosen district vs others
    d_in_chosen = sum(1 for n in meta["damaged_nodes"] if urban["district_id"][n] == chosen)
    d_elsewhere = len(meta["damaged_nodes"]) - d_in_chosen
    # Either all m nodes come from chosen (if |district| >= m) or chosen is maxed out
    chosen_size = sum(1 for _, did in urban["district_id"].items() if did == chosen)
    assert d_in_chosen == min(chosen_size, meta["m"]), (
        f"D-district should prioritize chosen district: in_chosen={d_in_chosen}, "
        f"chosen_size={chosen_size}, m={meta['m']}, elsewhere={d_elsewhere}"
    )


def test_cluster_forms_compact_set():
    """D-cluster mean pairwise distance should be noticeably smaller than D-random."""
    net = Network.create("urban", N=80, seed=300)
    rd = UrbanSpatialDisruption(regime="random").apply(net, seed=1).disruption_metadata
    cd = UrbanSpatialDisruption(regime="cluster").apply(net, seed=1).disruption_metadata
    # cluster should give smaller mean pairwise distance
    assert cd["mean_pairwise_distance_failed"] < rd["mean_pairwise_distance_failed"]


def test_arterial_aligns_with_arterial():
    """D-arterial mean distance to arterial should be ~0 (well below random)."""
    net = Network.create("urban", N=80, seed=400)
    rd = UrbanSpatialDisruption(regime="random").apply(net, seed=1).disruption_metadata
    ad = UrbanSpatialDisruption(regime="arterial").apply(net, seed=1).disruption_metadata
    assert ad["distance_to_nearest_arterial_mean"] < rd["distance_to_nearest_arterial_mean"]
    assert ad["distance_to_nearest_arterial_mean"] < 0.15


def test_all_regimes_record_role_counts():
    net = Network.create("urban", N=80, seed=600)
    for regime in ("random", "cluster", "arterial", "district"):
        meta = UrbanSpatialDisruption(regime=regime).apply(net, seed=3).disruption_metadata
        assert isinstance(meta["damaged_by_role"], dict)
        assert sum(meta["damaged_by_role"].values()) == meta["m"]
