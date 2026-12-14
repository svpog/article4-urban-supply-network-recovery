"""
Urban logistic network generator — stylized synthetic.

Реалізує: U1 Protocol v1.1 §1 (docs/U1_Protocol_v1_1.md).

Генерує мережу з K_d районами, інтра-районними k-NN ребрами, арте-
ріальними ребрами між хабами районів (MST + бюджет shortcut's) та
резервними зв'язками. Ролі: central_depot, hub, supplier, consumer,
intermediate.

Example:
    >>> from src.network.generators.urban import generate
    >>> net = generate(N=80, seed=42)
    >>> print(net.N, net.L)
"""

from __future__ import annotations

import hashlib
import math
from typing import Any

import networkx as nx
import numpy as np

from src.network.base import Network

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def generate(
    N: int = 80,
    c_base: float = 100.0,
    seed: int | None = None,
    poisson_min_distance: float | None = None,
    arterial_c_factor: float = 2.0,
    reserve_c_factor: float = 0.5,
    reserve_fraction: float = 0.05,
    k_nn_intra: int = 4,
    max_retries_F0: int = 10,
    return_meta: bool = False,
    **_ignored: Any,
) -> Network:
    """Generate a stylized urban logistic network.

    Args:
        N: total number of nodes. Supports 80 and 160 as primary; other N works
            but role / district splits may fall back to the same largest-remainder
            rule.
        c_base: base intra-district edge capacity.
        seed: integer seed (deterministic generator).
        poisson_min_distance: override for Poisson-disk min distance. Default:
            ``1 / (2 * sqrt(N))``.
        arterial_c_factor: multiplier on c_base for arterial edge capacity.
        reserve_c_factor: multiplier for reserve backup edges.
        reserve_fraction: fraction of main edges to add as reserve.
        k_nn_intra: k for intra-district k-NN graph.
        max_retries_F0: retries with offset seeds to guarantee F_0 > 0.
        return_meta: if True, attach a ``urban_meta`` dict to the returned
            Network (not persisted across copies).

    Returns:
        Network with urban roles and edge types attached in
        ``graph.graph['urban']`` metadata and per-node / per-edge attributes.

    Raises:
        ValueError: if N < 20 or the generator cannot produce F_0 > 0.
    """
    if N < 20:
        raise ValueError(f"N={N} too small; urban generator requires N >= 20")

    base_seed = int(seed) if seed is not None else 0

    # Retry loop to guarantee F_0 > 0
    last_error: Exception | None = None
    for retry in range(max_retries_F0):
        effective_seed = _derive_seed(base_seed, "retry", retry)
        try:
            net, meta = _build_once(
                N=N, c_base=c_base, seed=effective_seed,
                poisson_min_distance=poisson_min_distance,
                arterial_c_factor=arterial_c_factor,
                reserve_c_factor=reserve_c_factor,
                reserve_fraction=reserve_fraction,
                k_nn_intra=k_nn_intra,
            )
        except Exception as e:
            last_error = e
            continue
        F0 = _max_flow_initial(net)
        if F0 > 0.0:
            meta["F_0"] = F0
            meta["retry_used"] = retry
            # Compute fingerprint and attach as node/edge attribute metadata
            meta["graph_fingerprint"] = _graph_fingerprint(net, meta)
            # Attach to graph.graph dict (persists with copy())
            net.graph.graph["urban"] = meta
            if return_meta:
                net.urban_meta = meta
            return net
    raise ValueError(
        f"Urban generator failed to produce F_0 > 0 after {max_retries_F0} retries "
        f"(N={N}, base_seed={base_seed}; last_error={last_error})"
    )


# ---------------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------------


def _derive_seed(base: int, *parts: Any) -> int:
    key = f"{base}|" + "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "big")


def _largest_remainder_split(total: int, k: int) -> list[int]:
    """Largest-remainder split: first (total mod k) buckets get ceil, rest floor."""
    base = total // k
    extra = total % k
    return [base + (1 if i < extra else 0) for i in range(k)]


def _max_flow_initial(net: Network) -> float:
    """Max flow from super-source to super-sink using node_supply/node_demand."""
    G2 = nx.DiGraph()
    SS = "__SS__"
    ST = "__ST__"
    G2.add_node(SS)
    G2.add_node(ST)
    for u, v in net.graph.edges():
        cap = max(0.0, float(net.edge_capacities.get((u, v), 0.0)))
        G2.add_edge(u, v, capacity=cap)
    for s in net.suppliers:
        G2.add_edge(SS, s, capacity=float(net.node_supply.get(s, 0.0)))
    for c in net.consumers:
        G2.add_edge(c, ST, capacity=float(net.node_demand.get(c, 0.0)))
    if SS not in G2 or ST not in G2:
        return 0.0
    try:
        flow_val, _ = nx.maximum_flow(G2, SS, ST)
    except Exception:
        return 0.0
    return float(flow_val)


def _poisson_disk_in_voronoi(
    center: tuple[float, float],
    n_points: int,
    all_centers: list[tuple[float, float]],
    r_min: float,
    seed: int,
    max_attempts: int = 30,
) -> list[tuple[float, float]]:
    """Sample exactly n_points in the Voronoi cell of `center` (relative to
    `all_centers`) with Poisson-disk min distance r_min. Fills any residual slots
    with rejection sampling to guarantee exactly n_points. Deterministic with seed.
    """
    rng = np.random.default_rng(seed)
    cx, cy = center
    pts: list[tuple[float, float]] = []

    def in_voronoi_cell(x, y) -> bool:
        d_me = (x - cx) ** 2 + (y - cy) ** 2
        for ox, oy in all_centers:
            if (ox, oy) == (cx, cy):
                continue
            if (x - ox) ** 2 + (y - oy) ** 2 < d_me - 1e-12:
                return False
        return True

    attempts = 0
    while len(pts) < n_points and attempts < max_attempts * n_points:
        attempts += 1
        x = float(rng.uniform(0.0, 1.0))
        y = float(rng.uniform(0.0, 1.0))
        if not in_voronoi_cell(x, y):
            continue
        ok = True
        for px, py in pts:
            if (x - px) ** 2 + (y - py) ** 2 < r_min * r_min:
                ok = False
                break
        if ok:
            pts.append((x, y))

    # Fill residual with pure rejection (ignores r_min)
    fill_attempts = 0
    while len(pts) < n_points and fill_attempts < 10_000:
        fill_attempts += 1
        x = float(rng.uniform(0.0, 1.0))
        y = float(rng.uniform(0.0, 1.0))
        if in_voronoi_cell(x, y):
            pts.append((x, y))
    if len(pts) < n_points:
        # Ultra-fallback: just place uniformly, ignoring Voronoi
        while len(pts) < n_points:
            pts.append((float(rng.uniform(0.0, 1.0)), float(rng.uniform(0.0, 1.0))))
    return pts[:n_points]


def _distance_point_to_segment(px, py, x1, y1, x2, y2) -> float:
    """Euclidean distance from (px,py) to segment (x1,y1)-(x2,y2)."""
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    if L2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    cx, cy = x1 + t * dx, y1 + t * dy
    return math.hypot(px - cx, py - cy)


def _build_once(
    N: int,
    c_base: float,
    seed: int,
    poisson_min_distance: float | None,
    arterial_c_factor: float,
    reserve_c_factor: float,
    reserve_fraction: float,
    k_nn_intra: int,
) -> tuple[Network, dict]:
    """Single attempt build (may fail to achieve F_0 > 0; caller retries)."""
    K_d = max(3, round(N / 40))
    counts = _largest_remainder_split(N, K_d)
    r_min = poisson_min_distance if poisson_min_distance is not None else 1.0 / (2.0 * math.sqrt(N))

    # 1. District centers
    rng_centers = np.random.default_rng(_derive_seed(seed, "centers"))
    centers = [
        (float(rng_centers.uniform(0.1, 0.9)), float(rng_centers.uniform(0.1, 0.9)))
        for _ in range(K_d)
    ]

    # 2. Place nodes per district
    node_id = 0
    node_coords: dict[int, tuple[float, float]] = {}
    district_id: dict[int, int] = {}
    nodes_by_district: dict[int, list[int]] = {}
    for d, (center, nd) in enumerate(zip(centers, counts)):
        pts = _poisson_disk_in_voronoi(
            center=center, n_points=nd, all_centers=centers,
            r_min=r_min, seed=_derive_seed(seed, "district_points", d),
        )
        ids = []
        for (x, y) in pts:
            node_coords[node_id] = (x, y)
            district_id[node_id] = d
            ids.append(node_id)
            node_id += 1
        nodes_by_district[d] = ids
    assert node_id == N, f"node count {node_id} != N {N}"

    # 3. Intra-district k-NN edges
    E_intra: set[tuple[int, int]] = set()
    for d, nds in nodes_by_district.items():
        _add_intra_district_knn(nds, node_coords, k_nn_intra, E_intra)

    # 4. Role assignment within each district
    role: dict[int, str] = {}
    district_hub: dict[int, int] = {}
    intra_degree: dict[int, int] = {n: 0 for n in range(N)}
    for (u, v) in E_intra:
        intra_degree[u] += 1
        intra_degree[v] += 1
    for d, nds in nodes_by_district.items():
        _assign_roles_in_district(
            nds=nds, node_coords=node_coords, center=centers[d],
            intra_degree=intra_degree, role=role, district_hub=district_hub,
            d=d,
        )

    # 5. Arterial edges: MST + bounded shortcuts
    hubs = [district_hub[d] for d in range(K_d)]
    E_arterial = _build_arterials(hubs, node_coords, K_d, intra_degree)

    # 6. Central depot: hub with max (intra_degree + arterial_degree)
    arterial_degree: dict[int, int] = {h: 0 for h in hubs}
    for u, v in E_arterial:
        arterial_degree[u] += 1
        arterial_degree[v] += 1
    best_hub = max(
        hubs,
        key=lambda h: (intra_degree[h] + arterial_degree.get(h, 0), -h),
    )
    role[best_hub] = "central_depot"

    # 7. Reserve backup edges
    E_reserve = _build_reserves(
        role=role, district_id=district_id, node_coords=node_coords,
        existing_edges=E_intra | E_arterial,
        reserve_fraction=reserve_fraction,
    )

    # 8. Build Network
    G = nx.DiGraph()
    for n in range(N):
        G.add_node(n)

    base_capacities: dict[tuple, float] = {}
    edge_type: dict[tuple[int, int], str] = {}

    def add_directed(u: int, v: int, cap: float, et: str) -> None:
        G.add_edge(u, v)
        base_capacities[(u, v)] = cap
        edge_type[(u, v)] = et

    for (u, v) in E_intra:
        add_directed(u, v, c_base, "intra")
        add_directed(v, u, c_base, "intra")
    for (u, v) in E_arterial:
        add_directed(u, v, c_base * arterial_c_factor, "arterial")
        add_directed(v, u, c_base * arterial_c_factor, "arterial")
    for (u, v) in E_reserve:
        add_directed(u, v, c_base * reserve_c_factor, "reserve")

    # Suppliers / consumers (by role)
    suppliers = frozenset(n for n, r in role.items() if r == "supplier")
    consumers = frozenset(n for n, r in role.items() if r == "consumer")

    # Must have at least one supplier and one consumer across all districts
    if not suppliers or not consumers:
        raise ValueError("Urban generator: no supplier or consumer produced")

    # Node supply/demand (uniform c_base per supplier/consumer)
    node_supply = {n: 0.0 for n in range(N)}
    node_demand = {n: 0.0 for n in range(N)}
    for s in suppliers:
        node_supply[s] = c_base
    for c in consumers:
        node_demand[c] = c_base

    net = Network(
        graph=G,
        suppliers=suppliers,
        consumers=consumers,
        base_capacities=base_capacities,
        node_supply=node_supply,
        node_demand=node_demand,
    )

    meta = {
        "topology": "urban",
        "N": N,
        "K_d": K_d,
        "counts": counts,
        "centers": centers,
        "node_coords": node_coords,
        "district_id": district_id,
        "role": role,
        "district_hub": district_hub,
        "central_depot": best_hub,
        "edge_type": edge_type,
        "n_intra_undirected": len(E_intra),
        "n_arterial_undirected": len(E_arterial),
        "n_reserve_directed": len(E_reserve),
    }
    return net, meta


def _add_intra_district_knn(
    nds: list[int],
    node_coords: dict[int, tuple[float, float]],
    k: int,
    out: set[tuple[int, int]],
) -> None:
    if len(nds) < 2:
        return
    for u in nds:
        ux, uy = node_coords[u]
        # Rank other nodes by (distance, id)
        dist_list = sorted(
            [(math.hypot(ux - node_coords[v][0], uy - node_coords[v][1]), v)
             for v in nds if v != u]
        )
        picks = [v for _, v in dist_list[:k]]
        for v in picks:
            edge = (min(u, v), max(u, v))
            out.add(edge)


def _assign_roles_in_district(
    nds: list[int],
    node_coords: dict[int, tuple[float, float]],
    center: tuple[float, float],
    intra_degree: dict[int, int],
    role: dict[int, str],
    district_hub: dict[int, int],
    d: int,
) -> None:
    """Assign roles within one district by largest-remainder rule."""
    N_d = len(nds)
    n_sup_f = N_d * 0.15
    n_con_f = N_d * 0.60
    n_sup = max(1, round(n_sup_f))
    n_con = max(1, round(n_con_f))
    # Subtract 1 for the district hub
    n_int = N_d - n_sup - n_con - 1
    # Rebalance if n_int < 0
    while n_int < 0:
        if n_con >= 2:
            n_con -= 1
        elif n_sup >= 2:
            n_sup -= 1
        else:
            break
        n_int = N_d - n_sup - n_con - 1

    # Hub = node with max intra_degree in district; tie-break: smallest (x+y, id)
    hub = max(
        nds,
        key=lambda n: (intra_degree[n], -(node_coords[n][0] + node_coords[n][1]), -n),
    )
    role[hub] = "hub"
    district_hub[d] = hub
    remaining = [n for n in nds if n != hub]

    # Suppliers: min distance to [0,1]² boundary; tie-break: smallest id
    def dist_to_boundary(n):
        x, y = node_coords[n]
        return min(x, 1 - x, y, 1 - y)
    sup_ranked = sorted(remaining, key=lambda n: (dist_to_boundary(n), n))
    suppliers = sup_ranked[:n_sup]
    for s in suppliers:
        role[s] = "supplier"
    remaining = [n for n in remaining if role.get(n) != "supplier"]

    # Consumers: min distance to district centroid
    cx, cy = center
    def dist_to_centroid(n):
        x, y = node_coords[n]
        return math.hypot(x - cx, y - cy)
    con_ranked = sorted(remaining, key=lambda n: (dist_to_centroid(n), n))
    consumers = con_ranked[:n_con]
    for c in consumers:
        role[c] = "consumer"

    # Intermediate
    for n in remaining:
        if n not in consumers:
            role[n] = "intermediate"


def _build_arterials(
    hubs: list[int],
    node_coords: dict[int, tuple[float, float]],
    K_d: int,
    intra_degree: dict[int, int],
) -> set[tuple[int, int]]:
    """MST on K_d hubs + bounded shortcut arterials."""
    # Build complete graph on hubs with Euclidean weights
    GH = nx.Graph()
    for i, h1 in enumerate(hubs):
        for h2 in hubs[i + 1:]:
            x1, y1 = node_coords[h1]
            x2, y2 = node_coords[h2]
            w = math.hypot(x1 - x2, y1 - y2)
            GH.add_edge(h1, h2, weight=w)
    mst = nx.minimum_spanning_tree(GH, weight="weight")
    E_mst = {(min(u, v), max(u, v)) for u, v in mst.edges()}

    # Available shortcut pairs
    all_pairs = {(min(h1, h2), max(h1, h2)) for i, h1 in enumerate(hubs) for h2 in hubs[i + 1:]}
    available = all_pairs - E_mst
    # Target: min(K_d - 2, |available|). For K_d=3: 1 shortcut; K_d=4: 2.
    target = max(0, min(K_d - 2, len(available)))
    # Rank remaining pairs by combined hub degree (intra); break ties by smaller pair
    ranked = sorted(
        available,
        key=lambda uv: (-(intra_degree[uv[0]] + intra_degree[uv[1]]), uv),
    )
    E_shortcut = set(ranked[:target])
    return E_mst | E_shortcut


def _build_reserves(
    role: dict[int, str],
    district_id: dict[int, int],
    node_coords: dict[int, tuple[float, float]],
    existing_edges: set[tuple[int, int]],
    reserve_fraction: float,
) -> set[tuple[int, int]]:
    """Reserve backups count by main edge count, not supplier-consumer pair product."""
    n_main = len(existing_edges)
    n_reserve = max(0, round(reserve_fraction * n_main))
    suppliers = [n for n, r in role.items() if r == "supplier"]
    consumers = [n for n, r in role.items() if r == "consumer"]
    # Rank cross-district (supplier, consumer) pairs by distance desc
    pairs = []
    for s in suppliers:
        for c in consumers:
            if district_id[s] == district_id[c]:
                continue
            x1, y1 = node_coords[s]
            x2, y2 = node_coords[c]
            d = math.hypot(x1 - x2, y1 - y2)
            pairs.append((-d, s, c))
    pairs.sort()
    E_reserve: set[tuple[int, int]] = set()
    for _, s, c in pairs:
        if (s, c) in existing_edges or (min(s, c), max(s, c)) in existing_edges:
            continue
        if (s, c) in E_reserve:
            continue
        E_reserve.add((s, c))
        if len(E_reserve) >= n_reserve:
            break
    return E_reserve


def _graph_fingerprint(net: Network, meta: dict) -> str:
    nodes_sorted = sorted(net.graph.nodes())
    edges_sorted = sorted(net.graph.edges())
    caps = [(u, v, round(float(net.edge_capacities.get((u, v), 0.0)), 6)) for u, v in edges_sorted]
    roles = sorted(meta["role"].items())
    districts = sorted(meta["district_id"].items())
    keybits = (
        tuple(nodes_sorted),
        tuple(edges_sorted),
        tuple(caps),
        tuple(roles),
        tuple(districts),
    )
    h = hashlib.sha256(repr(keybits).encode()).hexdigest()
    return h


# Convenience to expose helpers for testing
__all__ = ["generate"]
