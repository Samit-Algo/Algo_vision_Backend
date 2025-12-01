from typing import Dict, Any, Optional
from ..registry import register_rule


@register_rule("class_presence")
def class_presence(rule: Dict[str, Any], detections: Dict[str, Any], agent: Dict[str, Any], state: Dict[str, Any], now) -> Optional[Dict[str, Any]]:
    classes = detections.get("classes") or []
    params = rule.get("params") or {}
    target = str(rule.get("class") or params.get("class") or "").strip().lower()
    if not target:
        return None
    if any(str(c).strip().lower() == target for c in classes):
        return {"label": rule.get("label") or f"{target}_present", "target_class": target}
    return None


