from typing import List, Dict, Any
from backend.models.request_model import AnalyzeRequest
from backend.utils.service_catalog import AWS_SERVICES

def calculate_service_scores(request: AnalyzeRequest) -> List[Dict[str, Any]]:
    """
    Scores AWS services based on project requirements.
    """
    scored_services = []

    for service in AWS_SERVICES:
        score = 50.0  # Base score
        reason_parts = []

        # 1. Budget Filter & Scoring
        cost_tier = service["costTier"]
        budget = request.budgetLevel

        if budget == "No Budget" and cost_tier != "Low":
            # Strict filter for no budget
            continue
        
        if budget == "Low":
            if cost_tier == "Low":
                score += 20
                reason_parts.append("Fits low budget")
            elif cost_tier == "High":
                score -= 30
        
        if budget == "High" and cost_tier != "Low":
            score += 10 # Willing to pay for power
        
        # 2. Scalability Scoring
        scale = request.scale
        scalability = service["scalability"]
        
        if scale == "Large":
            if scalability == "High":
                score += 25
                reason_parts.append("Matches high scalability needs")
            else:
                score -= 10
        
        if scale == "Small" and cost_tier == "Low":
            score += 10 # Efficiency bonus

        # 3. Project Type Weights
        p_type = request.projectType
        tags = service["tags"]

        if p_type == "Student Project":
            if "serverless" in tags:
                score += 15
                reason_parts.append("Serverless is great for students")
            if "enterprise" in tags:
                score -= 20
        
        if p_type == "Startup MVP":
            if "serverless" in tags or "paas" in tags:
                score += 20
                reason_parts.append("Fast time-to-market")
            
        if p_type == "Enterprise System":
            if "enterprise" in tags or "relational" in tags:
                score += 20
                reason_parts.append("Enterprise-grade service")
            if "serverless" in tags:
                score += 10 # Modern enterprise uses serverless too
        
        # Final formatting
        if score > 0:
            scored_services.append({
                "name": service["name"],
                "category": service["category"],
                "confidenceScore": min(round(score / 100.0, 2), 0.99),
                "reason": "; ".join(reason_parts) if reason_parts else "General fit",
                "estimatedCostTier": cost_tier
            })

    # Sort by score desc
    scored_services.sort(key=lambda x: x["confidenceScore"], reverse=True)
    return scored_services[:6] # Return top 6
