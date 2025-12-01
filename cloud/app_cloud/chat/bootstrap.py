"""
bootstrap.py

Responsible for registering the default set of agents into the
global registry. This file acts as the initialization entry point
for the multi-agent system.

You can import and call `register_default_agents()` once at startup.

New agents can be added here or registered dynamically from elsewhere.
"""

from .registry import global_registry
from .agents.main_agent import MainAgent
from .agents.camera_agent import CameraAgent
from .agents.device_agent import DeviceAgent
from .agents.talk_agent import TalkAgent


# ---------------------------------------------------------------------------
# Helper: safe registration
# ---------------------------------------------------------------------------

def _safe_register(name: str, factory):
    """
    Registers an agent only if not already registered.
    Prevents accidental double-registration during hot reload or tests.
    """
    try:
        global_registry.register(name, factory)
    except ValueError:
        # Already registered → ignore gracefully
        pass


# ---------------------------------------------------------------------------
# Default Agent Registration
# ---------------------------------------------------------------------------

def register_default_agents() -> None:
    """
    Registers all built-in agents into the global registry.

    Agents included:
        - main
        - camera
        - device

    This function is idempotent (can be called multiple times safely).
    """
    _safe_register("main",   lambda: MainAgent())
    _safe_register("camera", lambda: CameraAgent())
    _safe_register("device", lambda: DeviceAgent())
    _safe_register("talk",   lambda: TalkAgent())

    # Optional: Debug print to confirm registration
    # print("[bootstrap] Registered agents:", global_registry.list_agents())
