"""Protocol v1.2 §7.4: G3 vs C3-static divergence diagnostic.

Documents the empirically observed divergence between G3 (coord_greedy +
TokenCoordinator, r=None) and C3-static (offline_oracle + TokenCoordinator)
on a reproducible FAIR scenario.

Root cause: tie-breaking policy difference.
- coord_greedy delegates to FlowGreedyStrategy._rank_with_seeded_ties(),
  which uses rng.permutation on tied gains (STOCHASTIC tie-break).
- offline_oracle uses `if gain > best_gain` strict scan over sorted candidates,
  giving DETERMINISTIC first-sorted-wins tie-break.

Honest interpretation: Delta_3 = J(G3) - J(C3-static) is a COMPOSITE contrast
of (a) tie-breaking policy, (b) possibly other implementation details, NOT a
pure decision-locus effect. The protocol §7.4 and manuscript must reflect this.

This test is a REGRESSION guard: it pins the divergence so that any later
"fix" that silently removes it (e.g. by aligning tie-breaks) is caught.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.disruptions.node_failure import NodeFailureDisruption
from src.network.base import Network
from src.network.flow import compute_max_flow
from src.recovery.agents import create_agent
from src.recovery.coordination import create_coordinator


def _stable_seed(*parts):
    return int(hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:8], 16)


def _run(strategy, mode, K, r, net0, disrupted, F0, scen_seed, T_max=100):
    net = disrupted.copy()
    agents = []
    for i in range(K):
        rng = np.random.default_rng(_stable_seed(scen_seed, strategy, r, i, "arch", "agent_rng"))
        agents.append(create_agent(strategy, agent_id=i, r=r, network=net0, rng=rng))
    coord = create_coordinator(mode)
    Q = [1.0]
    actions = []
    for t in range(1, T_max + 1):
        F_t = compute_max_flow(net)
        Q.append(float(F_t / F0))
        if not net.failed_nodes:
            actions.append({})
            continue
        acts = coord.allocate(agents, net, set(net.failed_nodes))
        actions.append(dict(acts))
        for node in sorted({a for a in acts.values() if a is not None}):
            if node in net.failed_nodes:
                net.set_node_state(node, "active")
    return float(np.mean(Q)), Q, actions


def test_g3_vs_c3_static_known_divergence_hier_N30():
    """Regression pin: G3 vs C3-static known divergence on hier N=30 scenario 1.

    If this test STARTS to pass with identical rho, someone aligned the
    tie-breaks and the protocol §7.4 composite-interpretation claim no longer
    stands — update the protocol or revert the alignment.
    """
    scen_seed = _stable_seed("FAIR", 10000, "hierarchical", 30, 1, "scenario")
    net_seed = _stable_seed(scen_seed, "network")
    dis_seed = _stable_seed(scen_seed, "disruption")
    net0 = Network.create("hierarchical", N=30, H=4, b=3, c_base=100, seed=net_seed)
    F0 = compute_max_flow(net0)
    disrupted = NodeFailureDisruption(p_v=0.20).apply(net0, seed=dis_seed)

    rho_c3s, _, acts_c3s = _run("offline_oracle", "token", 3, None, net0, disrupted, F0, scen_seed)
    rho_g3, _, acts_g3 = _run("coord_greedy", "token", 3, None, net0, disrupted, F0, scen_seed)

    # Known fingerprint: C3-static picks {0,1,2}, G3 picks {0,1,5} at step 1
    # (equal marginal gain → different tie-breaking).
    set_c3_t1 = frozenset(v for v in acts_c3s[0].values() if v is not None)
    set_g3_t1 = frozenset(v for v in acts_g3[0].values() if v is not None)

    # Common nodes: both pick 0 and 1 (highest gain)
    assert {0, 1}.issubset(set_c3_t1), f"C3-static step 1 missing node 0 or 1: {set_c3_t1}"
    assert {0, 1}.issubset(set_g3_t1), f"G3 step 1 missing node 0 or 1: {set_g3_t1}"
    # Divergent third choice (tie-break)
    assert set_c3_t1 != set_g3_t1, (
        "G3 and C3-static step 1 are IDENTICAL — protocol §7.4 composite interpretation "
        "may be stale. Re-investigate or update the manuscript."
    )
    # Divergent rho (regression pin — ±0.001 tolerance)
    assert abs(rho_c3s - rho_g3) > 0.0001, (
        f"G3 and C3-static rho converged ({rho_c3s} vs {rho_g3}). "
        "Tie-break was aligned somewhere — check protocol §7.4 and update."
    )

    # Report the divergence magnitude (pinned fingerprint)
    print(f"[G3 vs C3-static] hier N=30 pair 1: rho_C3-static={rho_c3s:.6f}, "
          f"rho_G3={rho_g3:.6f}, Δ₃≈{rho_g3 - rho_c3s:.6f}")
    print(f"  C3-static step 1: {sorted(set_c3_t1)}")
    print(f"  G3 step 1:        {sorted(set_g3_t1)}")
    print("  → Δ₃ is a COMPOSITE contrast (tie-break + decision locus), NOT pure decision-locus.")


if __name__ == "__main__":
    test_g3_vs_c3_static_known_divergence_hier_N30()
