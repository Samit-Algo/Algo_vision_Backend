"""
Core Data Types for the Multi-Agent Framework.

This file defines the structured objects used across the runtime:
- AgentAction: What an agent wants to do next.
- TurnObservation: A record of what another agent observed.
- ConversationState: The full state passed into each agent step.
- try_parse_action: A robust JSON extraction helper.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
import json


# ---------------------------------------------------------------------------
# AgentAction
# ---------------------------------------------------------------------------

class AgentAction(BaseModel):
    """
    Action returned by an agent (final answer or a call to another agent).
    """
    action: str = Field(..., description='Either "final" or "call"')
    answer: Optional[str] = Field(
        None,
        description="Final answer text (required when action='final')."
    )
    target: Optional[str] = Field(
        None,
        description="Target agent name (required when action='call')."
    )
    query: Optional[str] = Field(
        None,
        description="Query to send to the next agent."
    )
    observation: Optional[str] = Field(
        None,
        description="Optional observation text passed up the chain."
    )

    @validator("action")
    def validate_action(cls, value: str) -> str:
        v = value.lower().strip()
        if v not in {"final", "call"}:
            raise ValueError('action must be "final" or "call"')
        return v


# ---------------------------------------------------------------------------
# TurnObservation
# ---------------------------------------------------------------------------

class TurnObservation(BaseModel):
    """
    A short note produced by an agent, stored and shared with next steps.
    """
    source_agent: str
    content: str


# ---------------------------------------------------------------------------
# ConversationState
# ---------------------------------------------------------------------------

class ConversationState(BaseModel):
    """
    State passed into each agent decision step.
    Contains:
      - session_id
      - current user query for this step
      - collected observations from earlier steps
    """
    session_id: Optional[str] = None
    user_query: str
    observations: List[TurnObservation] = Field(
        default_factory=list,
        description="Ordered list of observations from previous steps."
    )
    # Optional cross-request memory inputs
    memory_summary: Optional[str] = Field(
        default=None,
        description="Running summary of earlier conversation turns for this session."
    )
    recent_messages: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description="Recent message snippets if needed by agents."
    )


# ---------------------------------------------------------------------------
# try_parse_action
# ---------------------------------------------------------------------------

def try_parse_action(text: str) -> Optional[AgentAction]:
    """
    Extracts an AgentAction from raw LLM text output.

    Handles:
      - pure JSON objects
      - JSON mixed with other text
      - nested braces (regex extraction)

    Returns:
        AgentAction or None if extraction fails.
    """

    # 1. Direct JSON attempt
    try:
        data: Dict[str, Any] = json.loads(text)
        return AgentAction(**data)
    except Exception:
        pass

    # 2. Extract first valid JSON object using brace matching (no recursive regex)
    def extract_json_candidates(s: str) -> List[str]:
        candidates: List[str] = []
        depth = 0
        start = -1
        for i, ch in enumerate(s):
            if ch == "{":
                if depth == 0:
                    start = i
                depth += 1
            elif ch == "}":
                if depth > 0:
                    depth -= 1
                    if depth == 0 and start != -1:
                        candidates.append(s[start : i + 1])
                        start = -1
        return candidates

    for candidate in extract_json_candidates(text):
        try:
            data = json.loads(candidate)
            return AgentAction(**data)
        except Exception:
            continue

    # 3. Nothing worked
    return None
