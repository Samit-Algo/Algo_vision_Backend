"""
DeviceAgent

Responsible for all reasoning related to:
    - device hardware
    - connectivity and network
    - firmware and updates
    - telemetry and health
    - CPU / memory / bandwidth issues

This agent must return STRICT JSON:
    {"action": "final", "answer": "..."}
    OR
    {"action": "call", "target": "camera|main", "query": "...", "observation": "..."}

The DeviceAgent may delegate to:
    - camera → when camera-side stream issues need diagnosis
    - main   → for higher-level planning
"""

from typing import List, Dict
from .base import BaseAgent
from ..types import AgentAction, ConversationState, try_parse_action
from ..llm import call_llm


# ---------------------------------------------------------------------------
# Device Domain Prompt
# ---------------------------------------------------------------------------

DEVICE_PROMPT = (
    "You are the Device Agent. Your scope includes: hardware, connectivity, network, "
    "firmware, telemetry, device health, CPU/memory usage, and troubleshooting.\n"
    "You are NOT responsible for the final user-facing response; another agent will produce it.\n"
    "Return JSON ONLY.\n\n"
    "If the user request is incomplete or ambiguous, ask ONE short, friendly, clarifying question by responding with:\n"
    '  {\"action\":\"final\",\"answer\":\"<one concise clarifying question ending with a question mark>\"}\n\n'
    "Valid responses:\n"
    '  1. {\"action\":\"final\",\"answer\":\"...\"}\n'
    '  2. {\"action\":\"call\",\"target\":\"camera|main\",\"query\":\"...\",\"observation\":\"...\"}\n\n'
    "Rules:\n"
    "- No extra text.\n"
    "- Style: friendly, professional, concise, and helpful.\n"
)


# ---------------------------------------------------------------------------
# DeviceAgent Implementation
# ---------------------------------------------------------------------------

class DeviceAgent(BaseAgent):
    name = "device"

    def decide(self, state: ConversationState) -> AgentAction:
        """
        Uses device-specific context + past observations to decide next action.
        """
        # ----------------------------------------------------------
        # 1. Construct LLM message stack
        # ----------------------------------------------------------
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": DEVICE_PROMPT}
        ]

        if getattr(state, "memory_summary", None):
            messages.append(
                {"role": "system", "content": f"Conversation summary:\n{state.memory_summary}"}
            )

        if getattr(state, "recent_messages", None):
            recent_text = "\n".join(
                f"{m.get('role','')}: {m.get('content','')}" for m in state.recent_messages or []
            )
            if recent_text.strip():
                messages.append(
                    {"role": "system", "content": f"Recent messages:\n{recent_text}"}
                )

        if state.observations:
            obs_text = "\n".join(
                f"{o.source_agent}: {o.content}" for o in state.observations
            )
            messages.append(
                {"role": "system", "content": f"Observations:\n{obs_text}"}
            )

        messages.append({"role": "user", "content": state.user_query})

        # ----------------------------------------------------------
        # 2. Call LLM
        # ----------------------------------------------------------
        raw_output = call_llm(messages, temperature=0.2)

        # ----------------------------------------------------------
        # 3. Parse JSON → AgentAction
        # ----------------------------------------------------------
        action = try_parse_action(raw_output)
        if action:
            return action

        # ----------------------------------------------------------
        # 4. Fallback for malformed / non-JSON responses
        # ----------------------------------------------------------
        return self._final(raw_output or "No device-specific answer.")
