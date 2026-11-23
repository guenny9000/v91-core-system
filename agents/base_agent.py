from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, List
import logging

from .v91_policy_loader import PolicyLoader

_POLICY = PolicyLoader.load_policy()
_LOGGER = logging.getLogger("v91_policy_enforcer")


@dataclass
class AgentOutput:
    agent_id: str
    signature: str
    domain: str
    status: str
    evidence_score: float
    findings: List[str]
    raw_metrics: Dict[str, Any]


class BaseDisarmamentAgent(ABC):
    def __init__(self, agent_id: str, name: str, signature: str):
        self.agent_id = agent_id
        self.name = name
        self.signature = signature
        self._policy = _POLICY

    def enforce_policy(self, step_name: str, payload: dict) -> bool:
        """Return True only when step_name is one of the loaded policy steps.

        payload is accepted for callers that already pass context. It is not
        executed and does not widen the allowed step list.
        """
        del payload
        allowed_steps = self._policy.get("steps", [])
        if step_name in allowed_steps:
            return True
        _LOGGER.warning(
            "Policy violation: agent %s attempted unauthorized step '%s'.",
            self.agent_id,
            step_name,
        )
        return False

    @abstractmethod
    def evaluate(self, data: Dict[str, Any]) -> AgentOutput:
        pass
