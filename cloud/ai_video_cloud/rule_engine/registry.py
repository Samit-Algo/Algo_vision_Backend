from typing import Callable, Dict, Any, Optional
from datetime import datetime

RuleHandler = Callable[[Dict[str, Any], Dict[str, Any], Dict[str, Any], Dict[str, Any], datetime], Optional[Dict[str, Any]]]


class RulesRegistry:
    def __init__(self) -> None:
        self._handlers: Dict[str, RuleHandler] = {}

    def register(self, rule_type: str, handler: RuleHandler) -> None:
        self._handlers[rule_type.strip().lower()] = handler

    def get(self, rule_type: str) -> Optional[RuleHandler]:
        return self._handlers.get(rule_type.strip().lower())


rules_registry = RulesRegistry()


def register_rule(rule_type: str) -> Callable[[RuleHandler], RuleHandler]:
    def decorator(func: RuleHandler) -> RuleHandler:
        rules_registry.register(rule_type, func)
        return func
    return decorator


# Auto-register built-in rules
# Importing these modules will execute the decorators and register them.
from .rules import class_presence as _class_presence  # noqa: F401
from .rules import class_count as _class_count  # noqa: F401


