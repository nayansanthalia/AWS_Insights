from fastapi import APIRouter, HTTPException
from backend.models.request_model import AnalyzeRequest
from backend.services.rule_engine import analyze_project_rule_based
from backend.services.rag_engine import analyze_with_rag

router = APIRouter()

@router.post("/analyze")
async def analyze_project(request: AnalyzeRequest):
    """
    Analyze project requirements and return AWS recommendations.
    Modes:
    - 'rag': Uses Local LLM (Ollama) + Vector Search (ChromaDB) for grounded answers.
    - 'rule': Fast, deterministic rule-based engine.
    """
    try:
        if request.mode == "rag":
            # RAG Engine
            return analyze_with_rag(request)
        
        # Fallback to Rule Engine
        return analyze_project_rule_based(request)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis Error: {str(e)}")
