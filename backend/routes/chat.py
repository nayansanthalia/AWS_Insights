from fastapi import APIRouter, HTTPException
from backend.models.chat_model import ChatRequest, ChatResponse
from backend.services.chat_agent import process_chat_request

router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Conversational Intake Endpoint.
    - Manages session state.
    - Asks clarifying questions.
    - Triggers analysis when requirements are gathered.
    """
    try:
        return await process_chat_request(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
