"""
CameraAgent

Responsible for all reasoning related to:
    - cameras
    - video streams
    - RTSP / RTMP URLs
    - camera configuration
    - camera events and analytics

This agent must return STRICT JSON:
    {"action": "final", "answer": "..."}
    OR
    {"action": "call", "target": "device|main", "query": "...", "observation": "..."}

The CameraAgent may delegate to:
    - device  → when debugging hardware/CPU/network issues
    - main    → when broader planning is needed
"""

from typing import List, Dict, Optional
import json
from .base import BaseAgent
from ..types import AgentAction, ConversationState, try_parse_action
from ..llm import call_llm


# ---------------------------------------------------------------------------
# Camera Domain Prompt
# ---------------------------------------------------------------------------

CAMERA_PROMPT = (
    "You are the Camera Agent. Your scope includes: cameras, streaming, RTSP/RTMP, "
    "camera configuration, motion events, analytics, and troubleshooting.\n\n"
    "You are NOT responsible for the final user-facing response; another agent will produce it.\n\n"
    "TOOLS (camera-only):\n"
    '- diagnose_camera_lag(input: object) -> string : Analyze lag causes. Use when user mentions lag/latency.\n\n'
    "When helpful, first request a tool call using STRICT JSON ONLY:\n"
    '  {\"action\":\"tool\",\"tool\":\"diagnose_camera_lag\",\"input\":{}}\n\n'
    "If the user request is incomplete or ambiguous, ask ONE short, friendly, clarifying question by responding with:\n"
    '  {\"action\":\"final\",\"answer\":\"<one concise clarifying question ending with a question mark>\"}\n\n'
    "After you receive the tool result (the system will provide it to you), respond with STRICT JSON ONLY:\n"
    '  1) {\"action\":\"final\",\"answer\":\"...\"}\n'
    '  2) {\"action\":\"call\",\"target\":\"device|main\",\"query\":\"...\",\"observation\":\"...\"}\n\n'
    "Rules:\n"
    "- No extra text.\n"
    "- Prefer calling diagnose_camera_lag when the user asks about lag.\n"
    "- Style: friendly, professional, concise, and helpful."
)

# ---------------------------------------------------------------------------
# Camera Agent Internal Tools
# ---------------------------------------------------------------------------

def tool_diagnose_camera_lag(_: Optional[dict] = None) -> str:
    """
    Hardcoded diagnostic for testing tool-calling behavior.
    """
    return (
        "Camera Lag Analysis:\n"
        "- Observed average FPS: 12 (target 25)\n"
        "- Network jitter ~120ms; packet loss 2-3%\n"
        "- Device CPU ~85% during peak\n"
        "Recommendations:\n"
        "1) Reduce resolution to 1280x720\n"
        "2) Increase keyframe interval (GOP) to 2s\n"
        "3) Ensure upstream bandwidth >= 4 Mbps\n"
        "4) Enable hardware acceleration if available"
    )


_TOOLS = {
    "diagnose_camera_lag": tool_diagnose_camera_lag,
}


def _parse_tool_request(text: str) -> Optional[Dict[str, object]]:
    """
    Try to parse a tool invocation JSON: {"action":"tool","tool":"...","input":{...}}
    Returns dict or None.
    """
    try:
        data = json.loads(text)
        if isinstance(data, dict) and str(data.get("action", "")).lower() == "tool":
            tool_name = data.get("tool")
            if isinstance(tool_name, str) and tool_name in _TOOLS:
                return {"tool": tool_name, "input": data.get("input", {})}
    except Exception:
        pass

    # Try to extract first JSON object
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            data = json.loads(text[start : end + 1])
            if isinstance(data, dict) and str(data.get("action", "")).lower() == "tool":
                tool_name = data.get("tool")
                if isinstance(tool_name, str) and tool_name in _TOOLS:
                    return {"tool": tool_name, "input": data.get("input", {})}
    except Exception:
        return None

    return None


# ---------------------------------------------------------------------------
# CameraAgent Implementation
# ---------------------------------------------------------------------------

class CameraAgent(BaseAgent):
    name = "camera"

    def decide(self, state: ConversationState) -> AgentAction:
        """
        Uses camera-specific prompt + prior observations to decide next action.
        """
        # ----------------------------------------------------------
        # 1. Construct message stack
        # ----------------------------------------------------------
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": CAMERA_PROMPT}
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
        # 2. Call LLM (allow at most 1 tool call, then finalize)
        # ----------------------------------------------------------
        raw_output = call_llm(messages, temperature=0.2)

        # a) Check if model requests a tool
        tool_req = _parse_tool_request(raw_output)
        if tool_req:
            tool_name = str(tool_req["tool"])
            tool_input = tool_req.get("input", {})
            try:
                tool_fn = _TOOLS[tool_name]  # type: ignore
                tool_result = tool_fn(tool_input if isinstance(tool_input, dict) else {})
            except Exception as e:
                tool_result = f"Tool '{tool_name}' failed: {str(e)}"

            # Provide tool result back to the model, then ask for final/call JSON
            messages.append(
                {
                    "role": "system",
                    "content": f"Tool {tool_name} result:\n{tool_result}",
                }
            )
            raw_output = call_llm(messages, temperature=0.2)

        # b) Parse final/call JSON
        action = try_parse_action(raw_output)
        if action:
            return action

        # ----------------------------------------------------------
        # 3. Fallback (malformed or non-JSON reply)
        # ----------------------------------------------------------
        return self._final(raw_output or "No camera-specific answer.")
