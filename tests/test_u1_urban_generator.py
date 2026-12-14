"""Tests for src/network/generators/urban.py per U1 Protocol v1.1 §1 and §5."""
import hashlib
import math

import networkx as nx
import pytest

from src.network.base import Network


@pytest.mark.parametrize("N,K_d,counts", [(80, 3, [27, 27, 26]), (160, 4, [40, 40, 40, 40])])
def test_urban_exact_node_counts(N, K_d, counts):
    net = Network.create("urban", N=N, seed=12345)
    meta = net.graph.graph["urban"]
    assert meta["N"] == N
    assert net.N == N
    assert meta["K_d"] == K_d
    assert sorted(meta["counts"]) == sorted(counts)
    assert meta["F_0"] > 0.0
    # Sum of per-district nodes == N
    distrib = {}
    for n, d in meta["district_id"].items():
        distrib[d] = distrib.get(d, 0) + 1
    assert sorted(distrib.values()) == sorted(counts)


@pytest.mark.parametrize("N", [80, 160])
def test_urban_determinism(N):
    net1 = Network.create("urban", N=N, seed=7777)
    net2 = Network.create("urban", N=N, seed=7777)
    assert net1.graph.graph["urban"]["graph_fingerprint"] == net2.graph.graph["urban"]["graph_fingerprint"]


@pytest.mark.parametrize("N", [80, 160])
def test_urban_arterials_unique_pairs(N):
    net = Network.create("urban", N=N, seed=42)
    meta = net.graph.graph["urban"]
    K_d = meta["K_d"]
    arterials_directed = [e for e, et in meta["edge_type"].items() if et == "arterial"]
    arterials_und = set((min(u, v), max(u, v)) for u, v in arterials_directed)
    # MST has K_d - 1 edges; shortcuts bounded by available
    max_pairs = K_d * (K_d - 1) // 2
    assert len(arterials_und) <= max_pairs
    # At least MST
    assert len(arterials_und) >= K_d - 1
    # For K_d=3: MST=2, +1 shortcut possible → max 3
    # For K_d=4: MST=3, +2 shortcuts → max 5 (not 6)
    if K_d == 3:
        assert len(arterials_und) <= 3
    elif K_d == 4:
        assert len(arterials_und) <= 5


@pytest.mark.parametrize("N", [80, 160])
def test_urban_reserve_bounded_by_edge_count(N):
    net = Network.create("urban", N=N, seed=99)
    meta = net.graph.graph["urban"]
    n_main = meta["n_intra_undirected"] + meta["n_arterial_undirected"]
    expected = round(0.05 * n_main)
    assert abs(meta["n_reserve_directed"] - expected) <= 1


@pytest.mark.parametrize("N", [80, 160])
def test_urban_role_integrity(N):
    net = Network.create("urban", N=N, seed=11)
    meta = net.graph.graph["urban"]
    roles = meta["role"]
    # Every node has a role
    assert set(roles.keys()) == set(range(N))
    # At least 1 hub per district, 1 central depot overall
    hubs = [n for n, r in roles.items() if r in ("hub", "central_depot")]
    assert len(hubs) == meta["K_d"]
    depots = [n for n, r in roles.items() if r == "central_depot"]
    assert len(depots) == 1
    # At least 1 supplier and 1 consumer per district
    for d in range(meta["K_d"]):
        d_nodes = [n for n, did in meta["district_id"].items() if did == d]
        suppliers_d = [n for n in d_nodes if roles[n] == "supplier"]
        consumers_d = [n for n in d_nodes if roles[n] == "consumer"]
        assert len(suppliers_d) >= 1
        assert len(consumers_d) >= 1


@pytest.mark.parametrize("N", [80, 160])
def test_urban_F0_positive_directed(N):
    net = Network.create("urban", N=N, seed=5)
    meta = net.graph.graph["urban"]
    assert meta["F_0"] > 0
    assert net.graph.is_directed()
    # No self-loops
    for u, v in net.graph.edges():
        assert u != v
