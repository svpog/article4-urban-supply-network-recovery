"""
Агенти multi-agent recovery для статті 4.

Реалізує: Протокол M1, §4.2 + FAIR Protocol §4 (optional RL import)
(див. docs/Протокол_M1.docx).
"""

from src.recovery.agents.base_agent import AgentBase
from src.recovery.agents.coordinated_greedy import CoordinatedGreedyAgent
from src.recovery.agents.local_centrality_agent import LocalCentralityAgent
from src.recovery.agents.local_greedy_agent import LocalGreedyAgent
from src.recovery.agents.offline_oracle_agent import OfflineOracleAgent
from src.recovery.agents.random_agent import RandomAgent

# RL agent is optional: requires stable-baselines3 + torch. On systems without
# those installed (e.g. CI without ML stack), the rest of the package still works.
try:
    from src.recovery.agents.rl_policy_agent import RLPolicyAgent
    _HAS_RL = True
except ImportError:
    RLPolicyAgent = None  # type: ignore[assignment]
    _HAS_RL = False


AGENT_REGISTRY = {
    "random_agent": RandomAgent,
    "local_greedy": LocalGreedyAgent,
    "local_centrality": LocalCentralityAgent,
    "coord_greedy": CoordinatedGreedyAgent,
    "offline_oracle": OfflineOracleAgent,
}
if _HAS_RL:
    AGENT_REGISTRY["rl_policy"] = RLPolicyAgent


def create_agent(
    strategy: str,
    agent_id: int,
    r: int | None,
    network,
    rng=None,
    **kwargs,
):
    """Створює агента M1 за назвою стратегії."""
    try:
        cls = AGENT_REGISTRY[strategy]
    except KeyError as exc:
        allowed = ", ".join(sorted(AGENT_REGISTRY))
        hint = ""
        if strategy == "rl_policy" and not _HAS_RL:
            hint = " (stable-baselines3 and torch required for rl_policy)"
        raise ValueError(
            f"Невідомий agent strategy '{strategy}'. Дозволені: {allowed}.{hint}"
        ) from exc
    return cls(agent_id=agent_id, r=r, network=network, rng=rng, **kwargs)


__all__ = [
    "AGENT_REGISTRY",
    "AgentBase",
    "CoordinatedGreedyAgent",
    "LocalCentralityAgent",
    "LocalGreedyAgent",
    "OfflineOracleAgent",
    "RandomAgent",
    "RLPolicyAgent",
    "create_agent",
]
