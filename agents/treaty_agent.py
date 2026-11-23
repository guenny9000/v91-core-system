from .base_agent import BaseDisarmamentAgent, AgentOutput
from typing import Dict, Any

class TreatyAgent(BaseDisarmamentAgent):
    def __init__(self):
        super().__init__("AG-01", "Treaty-Agent", "SIG-TR-91")

    def evaluate(self, data: Dict[str, Any]) -> AgentOutput:
        # Simple placeholder: assume data contains 'treaties_monitored'
        count = data.get('treaties_monitored', 0)
        findings = [f"Monitored {count} treaties."]
        status = "VERIFIED" if count > 0 else "UNKNOWN"
        return AgentOutput(
            agent_id=self.agent_id,
            signature=self.signature,
            domain=self.name,
            status=status,
            evidence_score=1.0 if count > 0 else 0.0,
            findings=findings,
            raw_metrics=data,
        )
