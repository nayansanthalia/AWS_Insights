from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class ChatRequest(BaseModel):
    message: str
    sessionId: Optional[str] = None

class ChatResponse(BaseModel):
    message: str
    sessionId: str
    ready: bool = False
    analysis: Optional[Dict[str, Any]] = None
    debug_info: Optional[Dict[str, Any]] = None
