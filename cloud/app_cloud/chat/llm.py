"""
llm.py

Central Groq LLM wrapper for the multi-agent framework.

Features:
    - One place to configure and instantiate the model
    - Supports caching of LLM instances
    - Strong validation for environment variables
    - Clean helper function for calling the model
    - Safe extraction of text content
"""

import os
from typing import List, Dict, Any, Optional
from langchain_groq import ChatGroq


# ---------------------------------------------------------------------------
# Cached LLM (optional for performance)
# ---------------------------------------------------------------------------

_cached_llm: Optional[ChatGroq] = None


def _load_api_key() -> str:
    """
    Loads and validates the GROQ API key.
    Raises clear errors when missing.
    """
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY environment variable is not set.")
    return key


# ---------------------------------------------------------------------------
# LLM Factory
# ---------------------------------------------------------------------------

def get_llm(
    temperature: float = 0.2,
    model: str = "llama-3.3-70b-versatile",
    use_cache: bool = True,
) -> ChatGroq:
    """
    Returns a ChatGroq model instance.
    Optionally caches the model to avoid repeated instantiation.

    Args:
        temperature: LLM sampling temperature.
        model: Groq model name.
        use_cache: If True, reuse model instance across calls.

    Returns:
        ChatGroq model instance.
    """
    global _cached_llm

    if use_cache and _cached_llm is not None:
        return _cached_llm

    api_key = _load_api_key()
    llm = ChatGroq(
        model=model,
        temperature=temperature,
        api_key=api_key,
    )

    if use_cache:
        _cached_llm = llm

    return llm


# ---------------------------------------------------------------------------
# Core Helper: call_llm
# ---------------------------------------------------------------------------

def call_llm(
    messages: List[Dict[str, str]],
    temperature: float = 0.2,
    model: str = "llama-3.3-70b-versatile",
) -> str:
    """
    Calls the LLM with a list of messages and returns the text output.

    Args:
        messages: List of {role, content} dicts.
        temperature: Sampling temperature.
        model: Model ID.

    Returns:
        The assistant's text content, or an empty string if missing.
    """
    llm = get_llm(temperature=temperature, model=model, use_cache=True)

    try:
        response: Any = llm.invoke(messages)
    except Exception as e:
        # Graceful fallback
        return f"LLM error: {str(e)}"

    # Extract content safely
    content = getattr(response, "content", None)
    if isinstance(content, str):
        return content.strip()

    # If response is dict-like
    if isinstance(response, dict):
        return str(response.get("content", "")).strip()

    return ""
