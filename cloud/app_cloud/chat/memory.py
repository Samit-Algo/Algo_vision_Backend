"""
memory.py

This module provides a simple but extensible in-memory conversation store.
Each session maintains:
    - A short rolling message buffer (recent_limit)
    - A textual summary (optional)

Used by agents during normal chat (not used for planning steps).
"""

from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# ConversationMemory
# ---------------------------------------------------------------------------

class ConversationMemory:
    """
    Stores short-term memory for a conversation session.

    Attributes:
        recent_limit: Max number of messages to keep.
        max_chars: Max combined character count before summarization (future use).
        messages: Rolling list of {"role": ..., "content": ...} dicts.
        summary: Optional summary of older turns.
    """

    def __init__(self, recent_limit: int = 12, max_chars: int = 1000) -> None:
        self.recent_limit = recent_limit
        self.max_chars = max_chars
        self.messages: List[Dict[str, str]] = []
        self.summary: str = ""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def total_chars(self) -> int:
        """
        Returns total number of characters across all messages.
        Useful for triggering summarization.
        """
        return sum(len(m.get("content", "")) for m in self.messages)

    def add(self, role: str, content: str) -> None:
        """
        Adds a message to rolling memory (trims automatically).
        """
        self.messages.append({"role": role, "content": content})

        # Keep only last N messages
        if len(self.messages) > self.recent_limit:
            self.messages = self.messages[-self.recent_limit:]

    def get_messages(self) -> List[Dict[str, str]]:
        """
        Returns a copy of recent messages.
        """
        return list(self.messages)

    def set_summary(self, text: str) -> None:
        """
        Saves updated summary.
        """
        self.summary = text.strip()

    def get_summary(self) -> str:
        """
        Returns current summary (empty string if none).
        """
        return self.summary.strip()


# ---------------------------------------------------------------------------
# InMemoryStore
# ---------------------------------------------------------------------------

class InMemoryStore:
    """
    Holds ConversationMemory objects for multiple session_ids.

    This is intentionally simple and synchronous. For production:
        - You can upgrade to Redis / Postgres
        - Or store to disk
        - Or attach per-agent memory partitions
    """

    def __init__(self) -> None:
        self._sessions: Dict[str, ConversationMemory] = {}

    def get(self, session_id: str) -> ConversationMemory:
        """
        Returns memory for given session_id.
        Creates a new memory object if it doesn't exist.
        """
        if session_id not in self._sessions:
            self._sessions[session_id] = ConversationMemory()
        return self._sessions[session_id]

    def clear(self, session_id: str) -> None:
        """
        Deletes memory for a session (optional handy helper).
        """
        if session_id in self._sessions:
            del self._sessions[session_id]

    def list_sessions(self) -> List[str]:
        """
        Returns a list of session_ids currently stored.
        """
        return list(self._sessions.keys())


# ---------------------------------------------------------------------------
# Global store and helpers
# ---------------------------------------------------------------------------

global_store = InMemoryStore()


def _summarize(memory: ConversationMemory) -> None:
    """
    Update the running summary when memory exceeds max_chars.
    This keeps recent messages intact while compressing older context.
    """
    if memory.total_chars() <= memory.max_chars:
        return

    try:
        # Local import to avoid circular dependencies
        from .llm import call_llm  # type: ignore
    except Exception:
        return

    recent = "\n".join(f"{m['role']}: {m.get('content','')}" for m in memory.get_messages())
    prompt_system = {
        "role": "system",
        "content": (
            "You are a summarizer. Update the running conversation summary. "
            "Keep it concise and factual; capture decisions and key facts."
        ),
    }
    prompt_user = {
        "role": "user",
        "content": (
            f"Current summary:\n{memory.get_summary()}\n\n"
            f"Recent messages to fold in:\n{recent}\n\n"
            "Return only the updated summary text."
        ),
    }

    updated = call_llm([prompt_system, prompt_user], temperature=0.1)
    if updated:
        memory.set_summary(updated)


def update_with_turn(memory: ConversationMemory, user_query: str, answer: str) -> None:
    """
    Append the latest user/assistant messages and summarize if needed.
    """
    memory.add("user", user_query)
    memory.add("assistant", answer)
    _summarize(memory)
