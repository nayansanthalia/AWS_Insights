from backend.models.request_model import AnalyzeRequest
from backend.models.response_model import AnalyzeResponse, ServiceRecommendation, ArchitectureBlueprint
from backend.services.scoring_engine import calculate_service_scores

def determine_blueprint(request: AnalyzeRequest) -> ArchitectureBlueprint:
    """
    Deterministically maps project type/scale to an architecture blueprint.
    """
    ptype = request.projectType
    scale = request.scale

    if ptype == "Student Project":
        return ArchitectureBlueprint(
            frontend="S3 Static Hosting",
            backend="AWS Lambda (Function URL)",
            database="DynamoDB",
            authentication="None (or minimal custom)"
        )
    
    if ptype == "Startup MVP":
        return ArchitectureBlueprint(
            frontend="S3 + CloudFront",
            backend="AWS Lambda + API Gateway",
            database="DynamoDB or Aurora Serverless",
            authentication="Amazon Cognito"
        )
    
    if ptype == "Enterprise System":
        if scale == "Large":
            return ArchitectureBlueprint(
                frontend="S3 + CloudFront (WAF enabled)",
                backend="EKS or Fargate (ECS)",
                database="Amazon RDS (Multi-AZ) + ElastiCache",
                authentication="Cognito + IAM IDC"
            )
        else:
            return ArchitectureBlueprint(
                frontend="Amplify Hosting",
                backend="App Runner or Fargate",
                database="Amazon RDS",
                authentication="Cognito"
            )
    
    # Fallback
    return ArchitectureBlueprint(
        frontend="S3", backend="Lambda", database="DynamoDB", authentication="Cognito"
    )

def analyze_project_rule_based(request: AnalyzeRequest) -> AnalyzeResponse:
    # 1. Get Recommendations
    scored_services_data = calculate_service_scores(request)
    
    recommendations = [
        ServiceRecommendation(**s) for s in scored_services_data
    ]

    # 2. Get Blueprint
    blueprint = determine_blueprint(request)

    # 3. Construct Summary
    summary = (
        f"For a {request.scale} {request.projectType} with {request.budgetLevel} budget, "
        f"we recommend a {blueprint.backend.split(' ')[0]}-based architecture. "
        f"Focus on {recommendations[0].name if recommendations else 'core services'} to get started."
    )

    return AnalyzeResponse(
        recommendedServices=recommendations,
        architectureBlueprint=blueprint,
        summaryExplanation=summary,
        analysisMode="Rule Engine"
    )
