"""V91 Policy Engine: deterministisch, ohne eval, mit Validierung, Allowlist, Dry-Run."""
import hashlib, json, operator, re
from pathlib import Path

ALLOWED_ACTIONS = {"rebalance_nodes", "isolate_node", "alert"}
OPS = {">=": operator.ge, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">": operator.gt, "<": operator.lt}
CLAUSE = re.compile(r"^\s*(?:metrics\.)?([a-z_][a-z0-9_]*)\s*(>=|<=|==|!=|>|<)\s*(-?\d+(?:\.\d+)?)\s*$")

def parse_condition(cond):
    """'a > 1 and b < 2 or c == 3' -> [[(a,>,1),(b,<,2)],[(c,==,3)]] (OR von ANDs)."""
    if not isinstance(cond, str) or not cond.strip():
        raise ValueError("leere Bedingung")
    groups = []
    for part in re.split(r"\s+or\s+", cond):
        clauses = []
        for c in re.split(r"\s+and\s+", part):
            m = CLAUSE.match(c)
            if not m:
                raise ValueError(f"ungueltige Klausel: {c!r}")
            clauses.append((m.group(1), m.group(2), float(m.group(3))))
        groups.append(clauses)
    return groups

def validate(policy):
    if not isinstance(policy, dict) or not isinstance(policy.get("rules"), list):
        raise ValueError("Policy braucht 'rules' als Liste")
    seen = set()
    for r in policy["rules"]:
        rid = r.get("id")
        if not isinstance(rid, str) or rid in seen:
            raise ValueError(f"id fehlt oder doppelt: {rid!r}")
        seen.add(rid)
        parse_condition(r.get("condition"))
        if r.get("action") not in ALLOWED_ACTIONS:
            raise ValueError(f"Action nicht erlaubt: {r.get('action')!r}")
        if not isinstance(r.get("priority", 0), int):
            raise ValueError("priority muss int sein")
    return policy

class PolicyEngine:
    def __init__(self, policy, dry_run=False):
        if isinstance(policy, (str, Path)):
            policy = json.loads(Path(policy).read_text())
        self.policy = validate(policy)
        self.dry_run = dry_run
        self.rules = [(r, parse_condition(r["condition"])) for r in policy["rules"]]

    def evaluate(self, metrics):
        actions, skipped = [], []
        mhash = hashlib.sha256(json.dumps(metrics, sort_keys=True).encode()).hexdigest()
        for rule, groups in self.rules:
            missing = {m for g in groups for (m, _, _) in g if m not in metrics}
            hit = any(all(m in metrics and OPS[op](metrics[m], v) for (m, op, v) in g)
                      for g in groups)
            if hit:
                actions.append({
                    "rule_id": rule["id"], "action": rule["action"],
                    "priority": rule.get("priority", 0), "dry_run": self.dry_run,
                    "trace_id": hashlib.sha256(f"{rule['id']}:{mhash}".encode()).hexdigest()[:16]})
            elif missing:
                skipped.append({"rule_id": rule["id"], "missing": sorted(missing)})
        actions.sort(key=lambda a: (-a["priority"], a["rule_id"]))
        return {"actions": actions, "skipped": skipped}
