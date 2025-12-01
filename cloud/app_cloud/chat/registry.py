"""
Agent Registry

This module provides a simple but extensible way to register and retrieve
agents by name. Agents are stored as factories, so each call returns
a fresh instance (preventing unintended shared state).

Usage:
    registry = AgentRegistry()
    registry.register("camera", lambda: CameraAgent())
    agent = registry.get("camera")
"""

from typing import Callable, Dict, List, Any


class AgentRegistry:
    """
    Registry for agent factories.
    Stores name → factory() mappings.

    Design:
        - Factories return *new agent instances* each time.
        - Names are stored in lowercase.
        - Registration is explicit and validated.
    """

    def __init__(self) -> None:
        self._agents: Dict[str, Callable[[], Any]] = {}

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------
    def register(self, name: str, factory: Callable[[], Any]) -> None:
        """
        Register an agent factory.

        Args:
            name:     Unique name for the agent.
            factory:  Zero-argument callable that returns a new agent instance.

        Raises:
            ValueError: If name is empty or already registered.
        """
        key = name.lower().strip()

        if not key:
            raise ValueError("Cannot register agent with empty name.")

        if key in self._agents:
            raise ValueError(f"Agent '{key}' is already registered.")

        self._agents[key] = factory

    # ------------------------------------------------------------------
    # Fetching
    # ------------------------------------------------------------------
    def get(self, name: str) -> Any:
        """
        Returns a new instance of the requested agent.

        Args:
            name: Registered agent name.

        Raises:
            KeyError: If the agent name does not exist.
        """
        key = name.lower().strip()

        if key not in self._agents:
            available = ", ".join(self._agents.keys()) or "(none)"
            raise KeyError(f"Agent '{name}' not registered. Available agents: {available}")

        return self._agents[key]()  # create a new instance

    # ------------------------------------------------------------------
    # List agents
    # ------------------------------------------------------------------
    def list_agents(self) -> List[str]:
        """
        Returns a sorted list of registered agent names.
        Useful for debugging and runtime validation.
        """
        return sorted(self._agents.keys())


# Global shared registry used by runtime
global_registry = AgentRegistry()
