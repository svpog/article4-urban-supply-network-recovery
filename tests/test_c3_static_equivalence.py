"""Protocol v1.2 §7.3: C3-static equivalence verification.

Compares the reused `offline_oracle + TokenCoordinator` pipeline against a
DIRECT centralized static selector (`direct_c3_static_select`) implementing
the C3-static specification without the Agent/Coordinator abstraction.

Both should produce identical sequences of repair targets per timestep and
identical final rho to 1e-12 on 20 random scenarios. If they diverge,
the reuse is not justified and the test prints the first divergent step.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.disruptions.node_failure import NodeFailureDisruption
from src.network.base import Network
from src.network.flow import compute_max_flow
from src.recovery.agents import create_agent
from src.recovery.coordination import create_coordinator


def direct_c3_static_select(network: Network, K: int) -> list:
    """Direct C3-static centralized static selector (reference implementation).

    Per Protocol v1.2 §7.3 specification:
    - Full-info candidate set: all failed nodes (sorted for deterministic tie-break).
    - Marginal gain: ΔF for toggling each candidate from failed → active on the
      CURRENT network state (no virtual update between the K choices — "static").
    - Tie-break: sorted node id (deterministic, matches offline_oracle's
      "if gain > best_gain: update" sequential scan over sorted candidates).

    Returns a list of up to K distinct repair target node ids (None if fewer
    available). This is independent of the Agent/Coordinator abstraction.
    """
    failed = sorted(network.failed_nodes)
    if not failed:
        return [None] * K
    F_before = compute_max_flow(network)
    gains: list[tuple[float, object]] = []
    for node in failed:
        trial = network.copy()
        trial.set_node_state(node, "active")
        g = float(compute_max_flow(trial) - F_before)
        gains.append((g, node))
    # Match offline_oracle tie-break: plain sort of node ids (integer order),
    # not repr/string order. Oracle iterates sorted(candidates) and takes
    # the FIRST (strictly-greater-only update), so ties break by natural
    # node-id order of the sorted list.
    # To replicate, sort by (−gain, node) where node sorts naturally (int < int).
    gains.sort(key=lambda t: (-t[0], t[1]))
    # Take top K distinct candidates
    out: list = []
    seen: set = set()
    for g, node in gains:
        if node not in seen:
            out.append(node)
            seen.add(node)
        if len(out) >= K:
            break
    while len(out) < K:
        out.append(None)
    return out


def _build_random_scenario(seed: int, topology: str = "hierarchical", N: int = 30):
    """Generate one base+disrupted network pair for testing."""
    rng = np.random.default_rng(seed)
    if topology == "hierarchical":
        net0 = Network.create("hierarchical", N=N, H=4, b=3, c_base=100, seed=seed)
    else:
        net0 = Network.create("dense", N=N, k_avg=5.0, c_base=100, seed=seed)
    F0 = compute_max_flow(net0)
    if F0 <= 0:
        return None
    disrupted = NodeFailureDisruption(p_v=0.20).apply(net0, seed=seed + 1000)
    # Must have active supply + demand
    active_s = [n for n in net0.suppliers if n not in disrupted.failed_nodes]
    active_c = [n for n in net0.consumers if n not in disrupted.failed_nodes]
    if not active_s or not active_c:
        return None
    return net0, disrupted, F0


def _run_via_oracle_token(net0: Network, disrupted: Network, F0: float, K: int, T_max: int = 100):
    """Mode A: offline_oracle + TokenCoordinator (reused C3-static proxy)."""
    agents = [
        create_agent("offline_oracle", agent_id=i, r=None, network=net0,
                     rng=np.random.default_rng(10000 + i))
        for i in range(K)
    ]
    coord = create_coordinator("token")
    net = disrupted.copy()
    Q_curve = [1.0]
    actions_per_step: list[list] = []
    for t in range(1, T_max + 1):
        F_t = compute_max_flow(net)
        Q_curve.append(float(F_t / F0 if F0 > 0 else 0.0))
        if not net.failed_nodes:
            actions_per_step.append([None] * K)
            continue
        actions = coord.allocate(agents, net, set(net.failed_nodes))
        # Sort by agent_id for deterministic order
        step_actions = [actions.get(i) for i in range(K)]
        actions_per_step.append(step_actions)
        for node in sorted({a for a in step_actions if a is not None}):
            if node in net.failed_nodes:
                net.set_node_state(node, "active")
    return Q_curve, actions_per_step

def _run_via_direct_selector(net0: Network, disrupted: Network, F0: float, K: int, T_max: int = 100):
    """Mode B: direct_c3_static_select without Agent/Coordinator abstraction."""
    net = disrupted.copy()
    Q_curve = [1.0]
    actions_per_step: list[list] = []
    for t in range(1, T_max + 1):
        F_t = compute_max_flow(net)
        Q_curve.append(float(F_t / F0 if F0 > 0 else 0.0))
        if not net.failed_nodes:
            actions_per_step.append([None] * K)
            continue
        step_actions = direct_c3_static_select(net, K)
        actions_per_step.append(step_actions)
        for node in sorted({a for a in step_actions if a is not None}):
            if node in net.failed_nodes:
                net.set_node_state(node, "active")
    return Q_curve, actions_per_step


@pytest.mark.parametrize("seed", list(range(1, 21)))
def test_c3_static_equivalence_20_scenarios(seed):
    """Protocol v1.2 §7.3: 20 random scenarios, Mode A ≡ Mode B.

    Verifies offline_oracle+TokenCoordinator produces identical repair sequences
    and identical ρ (up to 1e-12) as the direct C3-static reference implementation.
    """
    topology = "hierarchical" if seed % 2 == 1 else "dense"
    scenario = _build_random_scenario(seed, topology=topology, N=30)
    if scenario is None:
        pytest.skip(f"seed={seed}: supply/demand destroyed")
    net0, disrupted, F0 = scenario
    K = 3
    T_max = 100

    Q_A, actions_A = _run_via_oracle_token(net0, disrupted, F0, K, T_max)
    Q_B, actions_B = _run_via_direct_selector(net0, disrupted, F0, K, T_max)

    # Identical trajectories
    assert len(Q_A) == len(Q_B) == T_max + 1
    rho_A = float(np.mean(Q_A))
    rho_B = float(np.mean(Q_B))
    assert abs(rho_A - rho_B) < 1e-12, (
        f"seed={seed}: rho differs {rho_A} vs {rho_B} (diff={rho_A - rho_B:.2e})"
    )

    # Identical repair actions per timestep (as sets, since agent assignment
    # order may differ but the UNIQUE repair targets per step must match)
    for t, (a_act, b_act) in enumerate(zip(actions_A, actions_B)):
        set_a = {x for x in a_act if x is not None}
        set_b = {x for x in b_act if x is not None}
        assert set_a == set_b, (
            f"seed={seed}: step {t+1} divergent targets: "
            f"oracle+token={sorted(repr(x) for x in set_a)} "
            f"direct={sorted(repr(x) for x in set_b)}"
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
