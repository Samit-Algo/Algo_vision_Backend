from fastapi import APIRouter, HTTPException, status

from ...schemas.chat_schemas import ChatRequest, ChatResponse
from ...chat.bootstrap import register_default_agents
from ...chat.runtime import run_recursive


router = APIRouter()


_chat_bootstrapped = False


def _ensure_chat_bootstrap() -> None:
    global _chat_bootstrapped
    if not _chat_bootstrapped:
        register_default_agents()
        _chat_bootstrapped = True


@router.post("/ask_chat", response_model=ChatResponse)
async def chat_ask_chat_runtime(request: ChatRequest) -> ChatResponse:
    try:
        _ensure_chat_bootstrap()
        answer = run_recursive(
            user_query=request.query,
            entry_agent="main",
            session_id=request.session_id,
            max_steps=8,
        )
        return ChatResponse(answer=answer)
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error)
        )

