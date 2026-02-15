from pydantic import BaseModel
from typing import List, Dict

class ServiceRecommendation(BaseModel):
    name: str
    category: str
    confidenceScore: float
    reason: str
    estimatedCostTier: str

class ArchitectureBlueprint(BaseModel):
    frontend: str
    backend: str
    database: str
    authentication: str
    extras: List[str] = []

class AnalyzeResponse(BaseModel):
    recommendedServices: List[ServiceRecommendation]
    architectureBlueprint: ArchitectureBlueprint
    summaryExplanation: str
    analysisMode: str
