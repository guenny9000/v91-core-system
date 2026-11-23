from .base_agent import BaseDisarmamentAgent, AgentOutput
from typing import Dict, Any

class NuclearAgent(BaseDisarmamentAgent):
    def __init__(self):
        super().__init__("AG-02", "Nuclear-Agent", "SIG-NUC-91")

    def evaluate(self, data: Dict[str, Any]) -> AgentOutput:
        reduction = data.get('declared_reduction_units', 0)
        verified = data.get('verified_dismantlement', False)
        findings = []
        if verified and reduction > 0:
            findings.append(f"Verified dismantlement of {reduction} nuclear units.")
            status = "VERIFIED"
            score = 1.0
        else:
            findings.append("No verified dismantlement data.")
            status = "UNKNOWN"
            score = 0.0
        return AgentOutput(
            agent_id=self.agent_id,
            signature=self.signature,
            domain=self.name,
            status=status,
            evidence_score=score,
            findings=findings,
            raw_metrics=data,
        )
