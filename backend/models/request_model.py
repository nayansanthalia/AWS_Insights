from pydantic import BaseModel, Field
from typing import Literal

class AnalyzeRequest(BaseModel):
    projectIdea: str = Field(..., min_length=5, description="Brief description of the project idea")
    projectType: Literal["Student Project", "Startup MVP", "Enterprise System"]
    budgetLevel: Literal["No Budget", "Low", "Medium", "High"]
    scale: Literal["Small", "Moderate", "Large"]
    mode: Literal["rule", "rag", "hybrid"] = "rag" # prioritizing RAG
