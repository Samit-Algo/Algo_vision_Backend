from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class AgentRule(BaseModel):
    type: str = Field(..., description="Rule type, e.g., class_count, class_presence")
    label: Optional[str] = None
    # Arbitrary additional fields for rule parameters (e.g., class, threshold)
    # Using Dict[str, Any] allows flexibility for different rule types
    params: Dict[str, Any] = {}


class AgentCreateRequest(BaseModel):
    name: str
    camera_id: str
    fps: int = 10
    model: Optional[str] = None
    rules: Optional[List[AgentRule]] = None
    # Scheduling/mode fields
    run_mode: Optional[str] = Field(default="continuous", description='"continuous" or "patrol"')
    interval_minutes: Optional[int] = Field(default=None, description="Patrol sleep interval (minutes)")
    check_duration_seconds: Optional[int] = Field(default=None, description="Patrol detection window (seconds)")
    start_at: Optional[str] = Field(default=None, description="ISO-8601 UTC start time, e.g. 2025-12-01T17:00:00Z")
    end_at: Optional[str] = Field(default=None, description="ISO-8601 UTC end time, e.g. 2025-12-01T22:00:00Z")


class AgentResponse(BaseModel):
    agent_id: str
    name: str
    camera_id: str
    fps: int
    model: Optional[str] = None
    rules: List[AgentRule] = []
    # Echo scheduling/mode fields if present
    run_mode: Optional[str] = None
    interval_minutes: Optional[int] = None
    check_duration_seconds: Optional[int] = None
    start_at: Optional[str] = None
    end_at: Optional[str] = None


class AgentStatusUpdateRequest(BaseModel):
    status: str = Field(..., description='e.g. "scheduled", "running", "stopped", "completed"')
    details: Dict[str, Any] = Field(default_factory=dict)


class AgentStatusUpdateResponse(BaseModel):
    agent_id: str
    status: str
    updated_at: str


