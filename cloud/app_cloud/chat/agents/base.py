"""
BaseAgent

This module defines the abstract interface for all agents in the
multi-agent framework. Every agent must implement `decide()` and return
a structured AgentAction.

Agents receive a ConversationState (current query + observations) and
must choose one of two actions:
    - final: produce a final answer
    - call: delegate to another agent with a query

This class intentionally stays minimal, but designed for easy extension.
"""

from abc import ABC, abstractmethod
from typing import Optional
from ..types import AgentAction, ConversationState


class BaseAgent(ABC):
    """
    Abstract base class for all agents.

    Attributes:
        name: A unique identifier for the agent. This should match the
              agent's name registered in the AgentRegistry.

    Required Implementation:
        decide(state: ConversationState) -> AgentAction
    """

    # each subclass MUST override this
    name: str = "base"

    @abstractmethod
    def decide(self, state: ConversationState) -> AgentAction:
        """
        Decide what action to take given the conversation state.

        Args:
            state: The ConversationState containing:
                - session_id
                - user_query for this step
                - list of TurnObservation objects

        Returns:
            AgentAction:
                - action="final"
                - OR action="call", with target, query, observation

        Implementations must NOT throw exceptions.
        Instead, return AgentAction(action="final", answer="...error message...")
        """
        raise NotImplementedError(
            f"{self.__class__.__name__}.decide() must be implemented."
        )

    # ------------------------------------------------------------------
    # Optional helpers for subclasses
    # ------------------------------------------------------------------
    def _final(self, answer: str) -> AgentAction:
        """
        Helper for returning a final answer action.

        Example:
            return self._final("Your camera is offline.")
        """
        return AgentAction(action="final", answer=answer)

    def _call(self, target: str, query: str, observation: Optional[str] = None) -> AgentAction:
        """
        Helper for returning a call-to-another-agent action.

        Example:
            return self._call("device", "check_cpu", observation="Camera FPS is low.")
        """
        return AgentAction(
            action="call",
            target=target,
            query=query,
            observation=observation,
        )
