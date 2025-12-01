"""
Runtime Orchestrator for Recursive Multi-Agent Execution

This engine coordinates multiple agents (main, camera, device, …)
in a dynamic recursive workflow. Each agent can issue:
- a final answer, OR
- a call to another agent (with a new query + optional observation).

Execution stops when:
1) An agent returns a final answer, OR
2) Maximum steps are reached — then the Main Agent synthesizes the answer.

This file is intentionally simple and framework-agnostic.
"""

from typing import Optional, List

from .types import ConversationState, TurnObservation, AgentAction
from .registry import AgentRegistry, global_registry
from .memory import global_store, update_with_turn


def run_recursive(
    user_query: str,
    entry_agent: str = "main",
    registry: AgentRegistry = global_registry,
    session_id: Optional[str] = None,
    max_steps: int = 8,
) -> str:
    """
    Executes a recursive multi-agent workflow.

    Args:
        user_query:     Initial user query.
        entry_agent:    Starting agent (default = "main").
        registry:       Agent registry (defaults to global registry).
        session_id:     Optional conversation/session identifier.
        max_steps:      Safety limit to avoid infinite loops.

    Returns:
        The final answer string produced by any agent.

    Workflow:
        - Start with entry_agent.
        - Pass state (query + observations) to agent.decide().
        - Agent returns an AgentAction:
            Action: "final" → return answer immediately.
            Action: "call"  → delegate to another agent.
        - Observations accumulate across turns.
        - If max_steps reached → main agent synthesizes final answer.
    """

    current_agent: str = entry_agent
    current_query: str = user_query
    observations: List[TurnObservation] = []

    # Load session memory (if any)
    memory_summary: Optional[str] = None
    recent_messages = None
    if session_id:
        mem = global_store.get(session_id)
        memory_summary = mem.get_summary()
        recent_messages = mem.get_messages()

    for _ in range(max_steps):
        # Get agent instance from registry
        agent = registry.get(current_agent)

        # Build conversation state
        state = ConversationState(
            session_id=session_id,
            user_query=current_query,
            observations=observations,
            memory_summary=memory_summary,
            recent_messages=recent_messages,
        )

        # Let agent decide what to do next
        action: AgentAction = agent.decide(state)
        action_type = action.action.lower()

        # ---- 1. FINAL ACTION --------------------------------------------------
        if action_type == "final":
            final_tech = action.answer or ""
            # Style via TalkAgent
            talk = registry.get("talk")
            talk_state = ConversationState(
                session_id=session_id,
                user_query=final_tech,
                observations=observations,
                memory_summary=memory_summary,
                recent_messages=recent_messages,
            )
            styled = talk.decide(talk_state).answer or final_tech
            if session_id:
                mem = global_store.get(session_id)
                update_with_turn(mem, user_query=user_query, answer=styled)
            return styled

        # ---- 2. CALL ANOTHER AGENT -------------------------------------------
        if action_type == "call":
            # add observation (if provided)
            obs_text = (action.observation or "").strip()
            if obs_text:
                observations.append(
                    TurnObservation(source_agent=current_agent, content=obs_text)
                )

            # target agent and new query
            target = (action.target or "").lower()
            next_query = (action.query or "").strip()

            # validate call
            if target in registry.list_agents() and next_query:
                current_agent = target
                current_query = next_query
                continue  # run next step with new agent

            # malformed call → fallback to agent answer (styled)
            fallback_tech = action.answer or ""
            talk = registry.get("talk")
            talk_state = ConversationState(
                session_id=session_id,
                user_query=fallback_tech,
                observations=observations,
                memory_summary=memory_summary,
                recent_messages=recent_messages,
            )
            fallback = talk.decide(talk_state).answer or fallback_tech
            if session_id:
                mem = global_store.get(session_id)
                update_with_turn(mem, user_query=user_query, answer=fallback)
            return fallback

        # ---- 3. UNKNOWN ACTION -----------------------------------------------
        # Unexpected output → fallback (styled)
        fallback_tech = action.answer or ""
        talk = registry.get("talk")
        talk_state = ConversationState(
            session_id=session_id,
            user_query=fallback_tech,
            observations=observations,
            memory_summary=memory_summary,
            recent_messages=recent_messages,
        )
        fallback = talk.decide(talk_state).answer or fallback_tech
        if session_id:
            mem = global_store.get(session_id)
            update_with_turn(mem, user_query=user_query, answer=fallback)
        return fallback

    # ---- 4. MAX STEPS REACHED: MAIN SYNTHESIS -------------------------------
    main_agent = registry.get("main")
    state = ConversationState(
        session_id=session_id,
        user_query=user_query,
        observations=observations,
    )

    final_action: AgentAction = main_agent.decide(state)
    final_tech = final_action.answer or ""
    # Style via TalkAgent
    talk = registry.get("talk")
    talk_state = ConversationState(
        session_id=session_id,
        user_query=final_tech,
        observations=observations,
        memory_summary=memory_summary,
        recent_messages=recent_messages,
    )
    final_answer = talk.decide(talk_state).answer or final_tech
    if session_id:
        mem = global_store.get(session_id)
        update_with_turn(mem, user_query=user_query, answer=final_answer)
    return final_answer
