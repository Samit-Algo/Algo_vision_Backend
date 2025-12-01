"""
MainAgent

The Main Agent is responsible for:
    - Interpreting the user's query
    - Reading observations from previous agents
    - Deciding whether to handle directly (final)
    - Or delegate to another agent (call)
    - Producing strictly JSON-structured AgentAction output

This agent acts as the "planner" in a recursive multi-agent loop.
"""

from typing import List, Dict
from .base import BaseAgent
from ..types import AgentAction, ConversationState, try_parse_action
from ..llm import call_llm


# ---------------------------------------------------------------------------
# System Prompt for Planning
# ---------------------------------------------------------------------------

MAIN_PROMPT = (
    "You are the Main Agent. Decide the next action in strict JSON only.\n"
    "You are NOT responsible for the final user-facing response; another agent will produce it.\n"
    "Rules:\n"
    "1. If the user message is a greeting or chit-chat, respond directly with:\n"
    '   {\"action\":\"final\",\"answer\":\"<short friendly reply>\"}\n'
    "2. If the user request is incomplete or ambiguous, ask ONE short, friendly, clarifying question by responding with:\n"
    '   {\"action\":\"final\",\"answer\":\"<one concise clarifying question ending with a question mark>\"}\n'
    "3. NEVER request tools and NEVER return any tool directives. Only sub-agents may use tools.\n"
    "   If the topic mentions camera lag/latency/stream issues, delegate to the camera agent via a call.\n"
    "4. Otherwise, choose ONE of the following:\n"
    "   a) {\"action\":\"final\",\"answer\":\"...\"}\n"
    "   b) {\"action\":\"call\",\"target\":\"camera|device\",\"query\":\"...\",\"observation\":\"...\"}\n"
    "5. Absolutely no extra text, no markdown, no explanations.\n"
    "Style: friendly, professional, concise, and helpful."
)


# ---------------------------------------------------------------------------
# Main Agent Implementation
# ---------------------------------------------------------------------------

class MainAgent(BaseAgent):
    name = "main"

    def decide(self, state: ConversationState) -> AgentAction:
        """
        Decide what to do next:
            - Handle greetings directly
            - Or send prompt & observations to LLM for JSON planning decision
        """
        user_text = (state.user_query or "").strip().lower()

        # ----------------------------------------------------------
        # 1. Greeting / small-talk detection (final immediately)
        # ----------------------------------------------------------
        greetings = {"hi", "hello", "hey", "yo", "hola", "hiya", "sup"}
        if user_text in greetings or user_text.startswith(("hi ", "hello ", "hey ")):
            return self._final("Hello! How can I help you today?")

        # ----------------------------------------------------------
        # 2. Build LLM message stack
        # ----------------------------------------------------------
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": MAIN_PROMPT}
        ]

        # Include session summary (cross-request memory) if present
        if getattr(state, "memory_summary", None):
            messages.append(
                {
                    "role": "system",
                    "content": f"Conversation summary:\n{state.memory_summary}",
                }
            )

        # Include recent messages to help recall user-provided facts
        if getattr(state, "recent_messages", None):
            recent_text = "\n".join(
                f"{m.get('role','')}: {m.get('content','')}" for m in state.recent_messages or []
            )
            if recent_text.strip():
                messages.append(
                    {"role": "system", "content": f"Recent messages:\n{recent_text}"}
                )

        # Attach observations (if any)
        if state.observations:
            obs_text = "\n".join(
                f"{o.source_agent}: {o.content}" for o in state.observations
            )
            messages.append(
                {"role": "system", "content": f"Observations:\n{obs_text}"}
            )

        # Add user query
        messages.append({"role": "user", "content": state.user_query})

        # ----------------------------------------------------------
        # 3. Call LLM to get JSON directive
        # ----------------------------------------------------------
        raw_output = call_llm(messages, temperature=0.2)

        # ----------------------------------------------------------
        # 4. Parse JSON → AgentAction
        # ----------------------------------------------------------
        action = try_parse_action(raw_output)
        if action:
            return action

        # ----------------------------------------------------------
        # 5. Fallback (malformed JSON → treat as final answer)
        # ----------------------------------------------------------
        return self._final(raw_output or "I don't have an answer.")
