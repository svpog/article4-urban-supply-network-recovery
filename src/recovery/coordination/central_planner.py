"""
CentralPlannerCoordinator — centralized greedy batch planner with virtual state update.

Implements FAIR Protocol §4 (C3-greedy baseline).

Semantics
---------
A single central planner selects up to K distinct repair targets per timestep by
sequential greedy with virtual flow-state update:

    virtual_net = network.copy()
    selected = []
    for k in 1..K:
        F_virtual = compute_max_flow(virtual_net)
        for v in virtual_net.failed_nodes:
            gain(v) = compute_max_flow(virtual_net with v active) - F_virtual
        best = argmax gain   (deterministic tie-break by node_id)
        selected.append(best)
        virtual_net.set_node_state(best, "active")   # VIRTUAL UPDATE
    return selected

Physical restoration of the selected group happens in one discrete timestep at
runner level via _execute_actions(), just like token/auction/broadcast.

This is NOT a proven global optimum and NOT a guaranteed upper bound — it is a
stronger reference than C3-static (offline_oracle + token) because each successive
pick is evaluated against a graph that already reflects the previous in-step picks.
"""

from __future__ import annotations

from src.recovery.coordination.base_coordinator import CoordinatorBase


class CentralPlannerCoordinator(CoordinatorBase):
    """Centralized greedy batch planner with virtual flow-state update."""

    def allocate(self, agents: list, network, failed_nodes: set) -> dict[int, object | None]:
        """
        Selects up to K = len(agents) distinct repair targets.

        Agents are not consulted individually — each agent in `agents` is used
        only as a slot holder. A single central decision rule (sequential
        greedy with virtual update) is applied. The agent at slot k receives
        the k-th planned target in `actions[agent.agent_id]`.

        Requires every agent to have `r is None` (full visibility). The planner
        evaluates marginal max-flow gain on a virtually-updated graph copy.
        """
        if not agents:
            return {}
        # Validate: all agents must have full visibility for central planning
        for agent in agents:
            if getattr(agent, "r", None) is not None:
                raise ValueError(
                    f"CentralPlannerCoordinator requires r=None for all agents; "
                    f"agent_id={agent.agent_id} has r={agent.r}. Use token or auction "
                    f"for agents with limited visibility."
                )
        # Delegate flow computation to the first agent's reference tools
        # (all agents share the same network reference in `observation`)
        from src.network.flow import compute_max_flow

        K = len(agents)
        sorted_agents = sorted(agents, key=lambda a: a.agent_id)
        actions: dict[int, object | None] = {a.agent_id: None for a in sorted_agents}

        virtual = network.copy()
        for slot_idx, agent in enumerate(sorted_agents):
            cand = sorted(virtual.failed_nodes)  # sorted for deterministic tie-break
            if not cand:
                break  # remaining slots stay None (wait)
            F_before = compute_max_flow(virtual)
            best_node = None
            best_gain = float("-inf")
            for node in cand:
                trial = virtual.copy()
                trial.set_node_state(node, "active")
                gain = float(compute_max_flow(trial) - F_before)
                if gain > best_gain:
                    best_gain = gain
                    best_node = node
            actions[agent.agent_id] = best_node
            if best_node is not None:
                virtual.set_node_state(best_node, "active")  # VIRTUAL UPDATE
        return actions
