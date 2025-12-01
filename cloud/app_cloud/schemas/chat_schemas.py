from pydantic import BaseModel, Field
from typing import Optional


class ChatRequest(BaseModel):
    query: str = Field(..., description="User's query for the chatbot")
    session_id: Optional[str] = Field(
        default=None,
        description="Conversation session identifier to enable memory across turns",
    )


class ChatResponse(BaseModel):
    answer: str = Field(..., description="Model's response to the query")


