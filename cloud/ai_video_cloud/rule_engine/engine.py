from datetime import datetime
from typing import Any, Dict, List, Optional

from .registry import rules_registry


def evaluate_rules(
    rules: List[Dict[str, Any]],
    detections: Dict[str, Any],
    agent: Dict[str, Any],
    state: Dict[int, Dict[str, Any]],
    now: datetime,
) -> Optional[Dict[str, Any]]:
    """
    Evaluate a list of rules (first match wins).
    """
    for idx, rule in enumerate(rules or []):
        rule_type = (rule.get("type") or "").strip().lower()
        handler = rules_registry.get(rule_type)
        if handler is None:
            continue
        rule_state = state.setdefault(idx, {"last_matched_since": None})
        result = handler(rule, detections, agent, rule_state, now)
        if result and isinstance(result, Dict) and result.get("label"):
            result.setdefault("rule_index", idx)
            return result
    return None


