#!/usr/bin/env python3
"""
V91-OUTCOME-MEDIATOR
Löst konkurrierende Policy-Vorschläge deterministisch auf Basis 
des aktuellen CKI-Zustands und der System-Prioritäten auf.
"""

from typing import List, Dict, Any

class ConflictMediator:
    def __init__(self, cki_threshold: float = 0.5):
        self.cki_threshold = cki_threshold

    def resolve_conflicts(self, proposals: List[Dict[str, Any]], current_cki: float) -> List[Dict[str, Any]]:
        """
        Filtert und gewichtet Aktionsvorschläge. 
        Bei CKI < threshold werden Optimierungs-Aktionen (z.B. Rebalancing) 
        zugunsten von Schutz- und Isolationsmaßnahmen zurückgestellt.
        """
        approved_actions = []
        
        print(f"[MEDIATOR] Eingehende Vorschläge: {len(proposals)} | Aktueller CKI: {current_cki}")

        for prop in proposals:
            action_type = prop.get("action_type")
            priority = prop.get("priority", 1)

            # Regelbasierte Konfliktauflösung nach Realitätsprinzip
            if current_cki < self.cki_threshold:
                if action_type in ["rebalance_nodes", "scale_out", "high_performance_burst"]:
                    print(f"[MEDIATOR DEFERRED] Aktion '{action_type}' wegen niedrigem CKI ({current_cki}) temporär ausgesetzt.")
                    continue
                elif action_type in ["isolate_node", "temporal_throttle", "system_quarantine"]:
                    print(f"[MEDIATOR APPROVED] Schutzmaßnahme '{action_type}' trotz niedrigem CKI priorisiert.")
                    approved_actions.append(prop)
                    continue

            # Standard-Durchlauf bei stabilem CKI
            approved_actions.append(prop)

        return approved_actions

if __name__ == "__main__":
    mediator = ConflictMediator()
    test_proposals = [
        {"action_type": "rebalance_nodes", "priority": 5},
        {"action_type": "isolate_node", "priority": 9}
    ]
    resolved = mediator.resolve_conflicts(test_proposals, current_cki=0.25)
    print(f"[MEDIATOR RESULT] Freigegebene Aktionen: {[p['action_type'] for p in resolved]}")
