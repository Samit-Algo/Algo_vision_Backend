from typing import Dict, Any, Optional
from ..registry import register_rule


@register_rule("class_count")
def class_count(rule: Dict[str, Any], detections: Dict[str, Any], agent: Dict[str, Any], state: Dict[str, Any], now) -> Optional[Dict[str, Any]]:
    """
    Counts occurrences of a class in detections['classes'] and emits label.
    Expects:
      - rule['class']: target class name
      - rule['label']: label to emit (optional; defaults to '<class> count')
      - optional: rule['min'] to require at least N matches (default 1)
    """
    classes = detections.get("classes") or []
    params = rule.get("params") or {}
    target = str(rule.get("class") or params.get("class") or "").strip().lower()
    if not target:
        return None
    min_required = int(rule.get("min", params.get("min", 1)))
    count = sum(1 for c in classes if str(c).strip().lower() == target)
    if count >= max(1, min_required):
        return {"label": rule.get("label") or f"{target} count", "count": count, "target_class": target}
    return None


