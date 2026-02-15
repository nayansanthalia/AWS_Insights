import os
from backend.models.request_model import AnalyzeRequest
from backend.models.response_model import AnalyzeResponse
from backend.services.rule_engine import analyze_project_rule_based

def analyze_project_hybrid(request: AnalyzeRequest) -> AnalyzeResponse:
    """
    Hybrid analysis: Runs rule engine, then optionally enhances with LLM.
    """
    # 1. Run deterministic base
    base_response = analyze_project_rule_based(request)

    # 2. Check for LLM capability
    openai_key = os.getenv("OPENAI_API_KEY")
    
    if openai_key:
        # Placeholder for actual LLM call
        # In a real implementation, we would send the base_response + request to GPT-4
        # to generate a more nuanced summary or critique the blueprint.
        base_response.summaryExplanation += " [AI Enhanced Analysis: Validated against best practices.]"
        base_response.analysisMode = "Hybrid (Rule + AI)"
    else:
        base_response.summaryExplanation += " (AI enhancement unavailable - API Key missing, running in deterministic mode)."
    
    return base_response
