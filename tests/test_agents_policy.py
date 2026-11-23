import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.nuclear_agent import NuclearAgent
from agents.space_security_agent import SpaceSecurityAgent
from agents.treaty_agent import TreatyAgent


class AgentPolicyTests(unittest.TestCase):
    def test_loaded_policy_step_is_allowed_and_unknown_step_is_denied(self):
        agent = TreatyAgent()
        steps = agent._policy["steps"]
        self.assertGreaterEqual(len(steps), 7)
        self.assertTrue(agent.enforce_policy(steps[0], {"source": "test"}))
        self.assertFalse(agent.enforce_policy("autonomous_attack", {}))

    def test_missing_evidence_stays_unknown_or_documented(self):
        self.assertEqual(NuclearAgent().evaluate({}).status, "UNKNOWN")
        self.assertEqual(TreatyAgent().evaluate({}).status, "UNKNOWN")
        self.assertEqual(SpaceSecurityAgent().evaluate({}).status, "DOCUMENTED")


if __name__ == "__main__":
    unittest.main()
