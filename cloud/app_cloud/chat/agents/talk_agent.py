"""
TalkAgent

Produces the final, user-facing answer in a friendly, conversational style.
Receives:
  - memory_summary (optional)
  - observations (optional)
  - user_query: used here to pass the final technical result/diagnosis

Returns:
  - AgentAction(action="final", answer="<polished response>")
"""

from typing import List, Dict
from .base import BaseAgent
from ..types import AgentAction, ConversationState
from ..llm import call_llm


TALK_PROMPT = (
    "You are a friendly AI assistant speaking to a human user.\n"
    "Your job is to turn technical reasoning into clear, conversational, helpful, human-like responses.\n"
    "Do NOT show JSON. Do NOT show internal steps, tools, or other agents.\n"
    "Be concise, warm, and professional.\n"
)


class TalkAgent(BaseAgent):
    name = "talk"

    def decide(self, state: ConversationState) -> AgentAction:
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": TALK_PROMPT}
        ]

        if getattr(state, "memory_summary", None):
            messages.append(
                {"role": "system", "content": f"Conversation summary:\n{state.memory_summary}"}
            )

        if state.observations:
            obs_text = "\n".join(f"- {o.source_agent}: {o.content}" for o in state.observations)
            messages.append({"role": "system", "content": f"Notes:\n{obs_text}"})

        # state.user_query is used here to carry the final technical result
        messages.append(
            {"role": "system", "content": f"Technical findings:\n{state.user_query}"}
        )
        messages.append(
            {"role": "user", "content": "Please provide a clear, friendly final answer for the user."}
        )

        answer = call_llm(messages, temperature=0.4)
        return self._final(answer or "Here is a concise summary of the findings above.")


