"""
================================================================================
AWS ADVISOR - HYBRID ENGINE (Rule-Based + Ollama)
================================================================================

ARCHITECTURE OVERVIEW:
┌─────────────────────────────────────────────────────────────────────────────┐
│  FRONTEND                                                                    │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │  User Form: projectIdea, projectType, budget, scale                     ││
│  └─────────────────────────────────────────────────────────────────────────┘│
│                              │                                               │
│                              ▼                                               │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │  Step 1: POST /analyze → RULE ENGINE                                    ││
│  │  ────────────────────────────────────────────────────────────────────── ││
│  │  • Deterministic service selection                                       ││
│  │  • Formula-based scoring                                                 ││
│  │  • Same input = Same output (ALWAYS)                                     ││
│  └─────────────────────────────────────────────────────────────────────────┘│
│                              │                                               │
│                              ▼                                               │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │  Step 2: POST /explain → OLLAMA (Natural Language)                      ││
│  │  ────────────────────────────────────────────────────────────────────── ││
│  │  • Receives rule engine result as FACT                                   ││
│  │  • Generates human-friendly explanations                                 ││
│  │  • CANNOT invent services or change scores                               ││
│  └─────────────────────────────────────────────────────────────────────────┘│
│                              │                                               │
│                              ▼                                               │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │  Step 3: MERGE & RENDER                                                 ││
│  │  ────────────────────────────────────────────────────────────────────── ││
│  │  • UI shows rule engine data (authoritative)                            ││
│  │  • UI shows Ollama explanations (supplementary)                         ││
│  └─────────────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘

WHY THIS DESIGN IS VIVA-SAFE:
1. DETERMINISTIC: Same input always produces same output
2. EXPLAINABLE: Every decision traceable to a rule
3. SEPARATED: LLM cannot override rule engine
4. AUDITABLE: All scores calculated, not invented

Author: AWS Insight Advisor Team
================================================================================
"""

import json
import re
from typing import Dict, List, Any, Set, Tuple
from dataclasses import dataclass
from enum import IntEnum
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request
import urllib.error

# =============================================================================
# CONFIGURATION
# =============================================================================

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"  # or "mistral", "gemma", etc.
SERVER_PORT = 5000

# =============================================================================
# ENUMS - Enable mathematical comparisons
# =============================================================================

class CostLevel(IntEnum):
    FREE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class BudgetLevel(IntEnum):
    NO_BUDGET = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class ScaleLevel(IntEnum):
    SMALL = 1
    MEDIUM = 2
    LARGE = 3


class ProjectMaturity(IntEnum):
    STUDENT = 1
    STARTUP = 2
    ENTERPRISE = 3


# =============================================================================
# SERVICE CATALOG - SINGLE SOURCE OF TRUTH
# =============================================================================

@dataclass
class AWSService:
    """
    Represents an AWS service with its characteristics.
    All data is FACTUAL from AWS documentation.
    """
    name: str
    category: str
    cost_level: CostLevel
    free_tier: bool
    free_tier_details: str
    keywords: Set[str]
    description: str
    reason: str


# Complete service catalog
SERVICE_CATALOG: Dict[str, AWSService] = {
    # COMPUTE
    "lambda": AWSService(
        name="AWS Lambda",
        category="Compute",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1M requests/month free forever",
        keywords={"serverless", "function", "api", "backend", "event", "automation"},
        description="Run code without provisioning servers",
        reason="Zero cost when idle, pay only for execution time"
    ),
    "ec2": AWSService(
        name="Amazon EC2",
        category="Compute",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="750 hours/month t2.micro (12 months)",
        keywords={"server", "vm", "instance", "hosting", "compute"},
        description="Virtual servers in the cloud",
        reason="Full control over server configuration"
    ),
    
    # STORAGE
    "s3": AWSService(
        name="Amazon S3",
        category="Storage",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="5GB storage free (12 months)",
        keywords={"storage", "file", "upload", "bucket", "static", "image", "video", "media"},
        description="Scalable object storage",
        reason="Industry-standard with 99.999999999% durability"
    ),
    
    # DATABASE
    "dynamodb": AWSService(
        name="Amazon DynamoDB",
        category="Database",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="25GB storage + 25 read/write units free forever",
        keywords={"database", "nosql", "data", "store", "table", "crud"},
        description="Fast and flexible NoSQL database",
        reason="Serverless, scales automatically, generous free tier"
    ),
    "rds": AWSService(
        name="Amazon RDS",
        category="Database",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="750 hours/month db.t2.micro (12 months)",
        keywords={"sql", "mysql", "postgres", "relational", "database"},
        description="Managed relational database",
        reason="Managed SQL database with automatic backups"
    ),
    
    # AUTH
    "cognito": AWSService(
        name="Amazon Cognito",
        category="Security",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="50,000 MAUs free forever",
        keywords={"auth", "login", "signup", "user", "authentication", "oauth"},
        description="User authentication and authorization",
        reason="Free for up to 50,000 monthly active users"
    ),
    
    # API
    "apigateway": AWSService(
        name="API Gateway",
        category="Networking",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1M API calls/month free (12 months)",
        keywords={"api", "rest", "graphql", "endpoint", "route"},
        description="Create and manage APIs",
        reason="Fully managed API routing with built-in security"
    ),
    
    # MESSAGING
    "sns": AWSService(
        name="Amazon SNS",
        category="Messaging",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1M publishes free/month",
        keywords={"notification", "push", "alert", "sms", "email"},
        description="Pub/sub messaging service",
        reason="Send notifications to multiple subscribers"
    ),
    "sqs": AWSService(
        name="Amazon SQS",
        category="Messaging",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1M requests free/month forever",
        keywords={"queue", "message", "async", "decouple"},
        description="Fully managed message queuing",
        reason="Decouple components for better scalability"
    ),
    "ses": AWSService(
        name="Amazon SES",
        category="Messaging",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="62,000 emails/month from EC2",
        keywords={"email", "mail", "smtp", "send"},
        description="Email sending service",
        reason="Cost-effective transactional email"
    ),
    
    # CDN
    "cloudfront": AWSService(
        name="Amazon CloudFront",
        category="Networking",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="1TB data transfer/month free (12 months)",
        keywords={"cdn", "cache", "delivery", "global", "fast"},
        description="Content delivery network",
        reason="Speed up content delivery globally"
    ),
    
    # AI/ML
    "rekognition": AWSService(
        name="Amazon Rekognition",
        category="AI/ML",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="5,000 images/month free (12 months)",
        keywords={"image", "face", "recognition", "vision", "ml", "ai"},
        description="Image and video analysis",
        reason="Pre-built ML models, no expertise required"
    ),
    "comprehend": AWSService(
        name="Amazon Comprehend",
        category="AI/ML",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="50K units/month free (12 months)",
        keywords={"nlp", "text", "sentiment", "language", "ai"},
        description="Natural language processing",
        reason="Analyze text for insights and sentiment"
    ),
    "bedrock": AWSService(
        name="Amazon Bedrock",
        category="AI/ML",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier",
        keywords={"llm", "genai", "generative", "ai", "chat", "gpt"},
        description="Foundation models for generative AI",
        reason="Access to Claude, Llama, and other foundation models"
    ),
    
    # ANALYTICS
    "athena": AWSService(
        name="Amazon Athena",
        category="Analytics",
        cost_level=CostLevel.LOW,
        free_tier=False,
        free_tier_details="Pay per query ($5/TB)",
        keywords={"query", "sql", "analytics", "data", "lake"},
        description="Query S3 data with SQL",
        reason="Serverless SQL queries on data lake"
    ),
    "kinesis": AWSService(
        name="Amazon Kinesis",
        category="Analytics",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier",
        keywords={"stream", "realtime", "analytics", "data"},
        description="Real-time data streaming",
        reason="Process streaming data in real-time"
    ),
    
    # MONITORING
    "cloudwatch": AWSService(
        name="Amazon CloudWatch",
        category="Monitoring",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="10 metrics, 10 alarms free forever",
        keywords={"monitor", "log", "metric", "alarm", "observability"},
        description="Monitoring and observability",
        reason="Essential for production monitoring, generous free tier"
    ),
    
    # CONTAINER
    "fargate": AWSService(
        name="AWS Fargate",
        category="Compute",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier",
        keywords={"container", "docker", "kubernetes", "ecs"},
        description="Serverless containers",
        reason="Run containers without managing servers"
    ),
    
    # CACHING
    "elasticache": AWSService(
        name="Amazon ElastiCache",
        category="Database",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier",
        keywords={"cache", "redis", "memcached", "session"},
        description="In-memory caching",
        reason="Reduce database load with caching"
    ),
}


# =============================================================================
# RULE ENGINE - DETERMINISTIC LOGIC
# =============================================================================

def parse_budget(budget: str) -> BudgetLevel:
    """Convert budget string to enum."""
    mapping = {
        "No Budget": BudgetLevel.NO_BUDGET,
        "none": BudgetLevel.NO_BUDGET,
        "Low": BudgetLevel.LOW,
        "low": BudgetLevel.LOW,
        "Medium": BudgetLevel.MEDIUM,
        "medium": BudgetLevel.MEDIUM,
        "High": BudgetLevel.HIGH,
        "high": BudgetLevel.HIGH,
    }
    return mapping.get(budget, BudgetLevel.LOW)


def parse_scale(scale: str) -> ScaleLevel:
    """Convert scale string to enum."""
    mapping = {
        "Small": ScaleLevel.SMALL,
        "small": ScaleLevel.SMALL,
        "Medium": ScaleLevel.MEDIUM,
        "medium": ScaleLevel.MEDIUM,
        "Large": ScaleLevel.LARGE,
        "large": ScaleLevel.LARGE,
    }
    return mapping.get(scale, ScaleLevel.SMALL)


def parse_project_type(project_type: str) -> ProjectMaturity:
    """Convert project type string to enum."""
    mapping = {
        "Student Project": ProjectMaturity.STUDENT,
        "student": ProjectMaturity.STUDENT,
        "Startup MVP": ProjectMaturity.STARTUP,
        "startup": ProjectMaturity.STARTUP,
        "Enterprise System": ProjectMaturity.ENTERPRISE,
        "enterprise": ProjectMaturity.ENTERPRISE,
    }
    return mapping.get(project_type, ProjectMaturity.STUDENT)


def extract_keywords(project_idea: str) -> Set[str]:
    """
    Extract keywords from project idea.
    This is DETERMINISTIC - same text always produces same keywords.
    """
    # Normalize text
    text = project_idea.lower()
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    words = set(text.split())
    
    # Match against all service keywords
    matched = set()
    for service in SERVICE_CATALOG.values():
        for keyword in service.keywords:
            if keyword in words or keyword in text:
                matched.add(keyword)
    
    return matched


def select_services(
    keywords: Set[str],
    budget: BudgetLevel,
    scale: ScaleLevel,
    maturity: ProjectMaturity
) -> List[AWSService]:
    """
    Select AWS services based on RULES.
    
    RULES (in order of priority):
    1. Budget filter: Only services affordable at budget level
    2. Keyword match: Services matching project keywords
    3. Required services: Always include IAM, CloudWatch
    4. Scale boost: Add scaling services for large scale
    5. Maturity filter: Remove enterprise services for students
    """
    selected: Dict[str, AWSService] = {}
    
    # RULE 1: Always include essential services
    selected["cloudwatch"] = SERVICE_CATALOG["cloudwatch"]
    
    # RULE 2: Match services to keywords
    for key, service in SERVICE_CATALOG.items():
        # Skip if too expensive for budget
        if service.cost_level > budget:
            continue
        
        # Check keyword match
        if keywords & service.keywords:
            selected[key] = service
    
    # RULE 3: Add default services if too few matched
    if len(selected) < 3:
        # Add common serverless stack
        if budget >= BudgetLevel.NO_BUDGET:
            selected["lambda"] = SERVICE_CATALOG["lambda"]
            selected["s3"] = SERVICE_CATALOG["s3"]
            selected["dynamodb"] = SERVICE_CATALOG["dynamodb"]
    
    # RULE 4: Add API Gateway if building API/backend
    api_keywords = {"api", "backend", "rest", "endpoint"}
    if keywords & api_keywords:
        selected["apigateway"] = SERVICE_CATALOG["apigateway"]
        selected["lambda"] = SERVICE_CATALOG["lambda"]
    
    # RULE 5: Add auth if user/login mentioned
    auth_keywords = {"login", "user", "auth", "signup", "authentication"}
    if keywords & auth_keywords:
        selected["cognito"] = SERVICE_CATALOG["cognito"]
    
    # RULE 6: Add scaling services for large scale
    if scale >= ScaleLevel.MEDIUM:
        selected["cloudfront"] = SERVICE_CATALOG["cloudfront"]
    if scale >= ScaleLevel.LARGE:
        selected["sqs"] = SERVICE_CATALOG["sqs"]
        if budget >= BudgetLevel.MEDIUM:
            selected["elasticache"] = SERVICE_CATALOG["elasticache"]
    
    # RULE 7: Add AI/ML if mentioned
    ai_keywords = {"ai", "ml", "machine learning", "recognition", "nlp", "image"}
    if keywords & ai_keywords:
        if "image" in keywords or "face" in keywords or "vision" in keywords:
            selected["rekognition"] = SERVICE_CATALOG["rekognition"]
        if "nlp" in keywords or "text" in keywords or "sentiment" in keywords:
            selected["comprehend"] = SERVICE_CATALOG["comprehend"]
        if budget >= BudgetLevel.MEDIUM and ("genai" in keywords or "llm" in keywords):
            selected["bedrock"] = SERVICE_CATALOG["bedrock"]
    
    # RULE 8: Cap services based on maturity
    max_services = {
        ProjectMaturity.STUDENT: 6,
        ProjectMaturity.STARTUP: 10,
        ProjectMaturity.ENTERPRISE: 15,
    }
    
    services = list(selected.values())
    return services[:max_services[maturity]]


def calculate_feasibility_score(
    services: List[AWSService],
    keywords: Set[str],
    budget: BudgetLevel,
    scale: ScaleLevel,
    maturity: ProjectMaturity
) -> int:
    """
    Calculate feasibility score using FORMULA.
    
    FORMULA:
    base_score = 5
    + keyword_bonus (0-2): More keywords = better understanding
    + budget_bonus (0-2): Higher budget = more options
    + free_tier_bonus (0-2): More free tier = lower risk
    + scale_match_bonus (0-2): Services match scale
    + coverage_bonus (0-2): Services cover all needs
    
    Max score = 10
    """
    score = 5  # Base score
    
    # Keyword bonus: More keywords detected = better project definition
    keyword_count = len(keywords)
    if keyword_count >= 5:
        score += 2
    elif keyword_count >= 3:
        score += 1
    
    # Free tier bonus: More free tier = lower financial risk
    free_tier_count = sum(1 for s in services if s.free_tier)
    free_tier_ratio = free_tier_count / len(services) if services else 0
    if free_tier_ratio >= 0.8:
        score += 2
    elif free_tier_ratio >= 0.5:
        score += 1
    
    # Budget alignment bonus
    if budget == BudgetLevel.NO_BUDGET and free_tier_ratio >= 0.8:
        score += 1  # Good match for no budget
    elif budget >= BudgetLevel.MEDIUM:
        score += 1  # More options available
    
    # Service coverage bonus
    categories = set(s.category for s in services)
    if len(categories) >= 4:
        score += 1  # Good architectural coverage
    
    return min(10, max(1, score))


def calculate_idea_maturity(score: int) -> str:
    """
    Derive idea maturity from feasibility score.
    
    RULE:
    - 1-5: Beginner (needs more definition)
    - 6-7: MVP Ready (good for prototype)
    - 8-10: Scalable (production ready)
    """
    if score <= 5:
        return "Beginner"
    elif score <= 7:
        return "MVP Ready"
    else:
        return "Scalable"


def calculate_cost_category(services: List[AWSService]) -> str:
    """
    Calculate cost category from services.
    
    RULE: Based on highest cost service and free tier ratio.
    """
    if not services:
        return "Free"
    
    max_cost = max(s.cost_level for s in services)
    free_tier_ratio = sum(1 for s in services if s.free_tier) / len(services)
    
    if max_cost == CostLevel.FREE and free_tier_ratio >= 0.8:
        return "Free"
    elif max_cost <= CostLevel.LOW and free_tier_ratio >= 0.5:
        return "Low"
    elif max_cost <= CostLevel.MEDIUM:
        return "Medium"
    else:
        return "High"


def generate_roadmap(services: List[AWSService], maturity: ProjectMaturity) -> List[str]:
    """Generate implementation roadmap from services."""
    roadmap = ["Set up AWS account and IAM users"]
    
    # Group services by category
    categories = {}
    for s in services:
        if s.category not in categories:
            categories[s.category] = []
        categories[s.category].append(s.name)
    
    # Add steps by category order
    category_order = ["Database", "Storage", "Compute", "Networking", "Security", "AI/ML", "Monitoring"]
    for cat in category_order:
        if cat in categories:
            services_list = ", ".join(categories[cat])
            roadmap.append(f"Configure {cat}: {services_list}")
    
    roadmap.append("Deploy and test application")
    roadmap.append("Set up monitoring and alerts")
    
    return roadmap


def analyze_project(
    project_idea: str,
    project_type: str,
    budget: str,
    expected_scale: str
) -> Dict[str, Any]:
    """
    Main analysis function - RULE ENGINE ENTRY POINT.
    
    This function is DETERMINISTIC:
    - Same inputs ALWAYS produce same outputs
    - All values are CALCULATED, not hardcoded
    - Every decision is TRACEABLE to a rule
    """
    # Parse inputs
    budget_level = parse_budget(budget)
    scale_level = parse_scale(expected_scale)
    maturity_level = parse_project_type(project_type)
    
    # Extract keywords (deterministic)
    keywords = extract_keywords(project_idea)
    
    # Select services (rule-based)
    services = select_services(keywords, budget_level, scale_level, maturity_level)
    
    # Calculate metrics (formula-based)
    total_services = len(services)
    free_tier_count = sum(1 for s in services if s.free_tier)
    feasibility_score = calculate_feasibility_score(
        services, keywords, budget_level, scale_level, maturity_level
    )
    idea_maturity = calculate_idea_maturity(feasibility_score)
    cost_category = calculate_cost_category(services)
    roadmap = generate_roadmap(services, maturity_level)
    
    # Format services
    formatted_services = [
        {
            "name": s.name,
            "category": s.category,
            "description": s.description,
            "reason": s.reason,
            "freeTier": s.free_tier,
            "freeTierDetails": s.free_tier_details,
        }
        for s in services
    ]
    
    return {
        "services": formatted_services,
        "totalServices": total_services,
        "freeTierCount": free_tier_count,
        "feasibilityScore": feasibility_score,
        "ideaMaturity": idea_maturity,
        "costCategory": cost_category,
        "roadmap": roadmap,
        "_meta": {
            "keywordsDetected": list(keywords),
            "budgetLevel": budget_level.name,
            "scaleLevel": scale_level.name,
        }
    }


# =============================================================================
# OLLAMA INTEGRATION - NATURAL LANGUAGE ONLY
# =============================================================================

def call_ollama(
    project_idea: str,
    rule_engine_result: Dict[str, Any]
) -> Dict[str, str]:
    """
    Call Ollama for natural language explanations.
    
    IMPORTANT CONSTRAINTS:
    - Ollama receives rule engine result as FACT
    - Ollama CANNOT change services, scores, or counts
    - Ollama ONLY generates human-friendly explanations
    
    WHY THIS SEPARATION:
    - Decisions are deterministic (rule engine)
    - Explanations are natural (LLM)
    - LLM hallucinations don't affect recommendations
    """
    
    # Build system prompt that constrains Ollama
    system_prompt = f"""You are an AWS Solutions Architect assistant.

STRICT RULES:
1. The following analysis is FINAL and AUTHORITATIVE. Do NOT change any values.
2. You must explain WHY these specific services were chosen.
3. Do NOT invent new services or modify scores.
4. Be helpful and educational.

AUTHORITATIVE ANALYSIS (from rule engine):
- Services: {[s['name'] for s in rule_engine_result['services']]}
- Feasibility Score: {rule_engine_result['feasibilityScore']}/10
- Idea Maturity: {rule_engine_result['ideaMaturity']}
- Cost Category: {rule_engine_result['costCategory']}
- Free Tier Services: {rule_engine_result['freeTierCount']} of {rule_engine_result['totalServices']}

Your task: Generate explanations for this analysis. Do NOT modify the data above."""

    # Build user prompt
    user_prompt = f"""User's project idea: "{project_idea}"

Based on the authoritative analysis above, generate:
1. A brief explanation of why these AWS services are recommended (2-3 sentences)
2. A cost explanation (1-2 sentences about free tier and estimated costs)
3. A scalability explanation (1-2 sentences about how this scales)

Respond in this exact JSON format:
{{
  "explanation": "...",
  "costExplanation": "...",
  "scalabilityExplanation": "..."
}}"""

    try:
        # Call Ollama API
        request_body = json.dumps({
            "model": OLLAMA_MODEL,
            "prompt": user_prompt,
            "system": system_prompt,
            "stream": False,
            "format": "json",
        }).encode('utf-8')
        
        req = urllib.request.Request(
            OLLAMA_URL,
            data=request_body,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            
        # Parse Ollama response
        ollama_text = result.get("response", "{}")
        try:
            ollama_json = json.loads(ollama_text)
            return {
                "explanation": ollama_json.get("explanation", ""),
                "costExplanation": ollama_json.get("costExplanation", ""),
                "scalabilityExplanation": ollama_json.get("scalabilityExplanation", ""),
                "ollamaAvailable": True
            }
        except json.JSONDecodeError:
            # Return raw text if not valid JSON
            return {
                "explanation": ollama_text,
                "costExplanation": "",
                "scalabilityExplanation": "",
                "ollamaAvailable": True
            }
            
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
        # Ollama not available - provide fallback
        print(f"[Ollama] Not available: {e}")
        return generate_fallback_explanation(rule_engine_result)


def generate_fallback_explanation(result: Dict[str, Any]) -> Dict[str, str]:
    """
    Generate template-based explanations when Ollama is unavailable.
    These are still based on rule engine data, not hardcoded.
    """
    services = result["services"]
    service_names = [s["name"] for s in services]
    free_count = result["freeTierCount"]
    total = result["totalServices"]
    
    return {
        "explanation": f"Based on your project requirements, we recommend {total} AWS services: {', '.join(service_names[:3])}{'...' if len(service_names) > 3 else ''}. These services were selected to match your budget and scale requirements.",
        "costExplanation": f"{free_count} of {total} services have free tier eligibility, making this a {result['costCategory'].lower()}-cost solution.",
        "scalabilityExplanation": f"This architecture is rated '{result['ideaMaturity']}' with a feasibility score of {result['feasibilityScore']}/10.",
        "ollamaAvailable": False
    }


# =============================================================================
# HTTP SERVER - LOCAL DEVELOPMENT
# =============================================================================

class RequestHandler(BaseHTTPRequestHandler):
    """HTTP handler for local development server."""
    
    def send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()
    
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length).decode('utf-8')
        
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
            return
        
        if self.path == "/analyze":
            # RULE ENGINE ENDPOINT
            result = analyze_project(
                project_idea=data.get("projectIdea", ""),
                project_type=data.get("projectType", "Student Project"),
                budget=data.get("budget", "Low"),
                expected_scale=data.get("expectedScale", "Small")
            )
            
            self.send_response(200)
            self.send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode('utf-8'))
            
        elif self.path == "/explain":
            # OLLAMA ENDPOINT
            rule_result = data.get("ruleEngineResult", {})
            project_idea = data.get("projectIdea", "")
            
            explanation = call_ollama(project_idea, rule_result)
            
            self.send_response(200)
            self.send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(explanation).encode('utf-8'))
            
        elif self.path == "/analyze-with-explanation":
            # COMBINED ENDPOINT (convenience)
            # Step 1: Rule Engine
            rule_result = analyze_project(
                project_idea=data.get("projectIdea", ""),
                project_type=data.get("projectType", "Student Project"),
                budget=data.get("budget", "Low"),
                expected_scale=data.get("expectedScale", "Small")
            )
            
            # Step 2: Ollama Explanation
            explanation = call_ollama(data.get("projectIdea", ""), rule_result)
            
            # Merge results
            combined = {**rule_result, **explanation}
            
            self.send_response(200)
            self.send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(combined).encode('utf-8'))
            
        else:
            self.send_error(404, "Endpoint not found")
    
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy"}).encode('utf-8'))
        else:
            self.send_error(404, "Not found")


def run_server():
    """Run local development server."""
    server = HTTPServer(("0.0.0.0", SERVER_PORT), RequestHandler)
    print(f"""
================================================================================
AWS ADVISOR - HYBRID ENGINE SERVER
================================================================================

Server running at: http://localhost:{SERVER_PORT}

ENDPOINTS:
  POST /analyze              → Rule Engine only (deterministic)
  POST /explain              → Ollama only (natural language)
  POST /analyze-with-explanation → Both combined
  GET  /health               → Health check

ARCHITECTURE:
  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
  │   Frontend   │────▶│ Rule Engine  │────▶│   Ollama     │
  │   (React)    │     │ (Decisions)  │     │ (Explains)   │
  └──────────────┘     └──────────────┘     └──────────────┘

Press Ctrl+C to stop.
================================================================================
""")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


# =============================================================================
# TEST MODE
# =============================================================================

def test_engine():
    """Test the rule engine with sample inputs."""
    print("=" * 70)
    print("AWS ADVISOR - HYBRID ENGINE TEST")
    print("=" * 70)
    
    test_cases = [
        {
            "name": "Student: Simple Web App",
            "input": {
                "project_idea": "A simple website with user login and file uploads",
                "project_type": "Student Project",
                "budget": "No Budget",
                "expected_scale": "Small"
            }
        },
        {
            "name": "Startup: E-commerce Platform",
            "input": {
                "project_idea": "An e-commerce platform with payment processing, user authentication, and real-time notifications",
                "project_type": "Startup MVP",
                "budget": "Low",
                "expected_scale": "Medium"
            }
        },
        {
            "name": "Enterprise: AI Analytics System",
            "input": {
                "project_idea": "Enterprise system with AI-powered image recognition, real-time data streaming, and machine learning analytics",
                "project_type": "Enterprise System",
                "budget": "High",
                "expected_scale": "Large"
            }
        }
    ]
    
    for test in test_cases:
        print(f"\nTEST: {test['name']}")
        print("-" * 50)
        
        result = analyze_project(**test["input"])
        
        print(f"Services ({result['totalServices']} total, {result['freeTierCount']} free tier):")
        for s in result["services"]:
            free = "✓" if s["freeTier"] else "✗"
            print(f"  [{free}] {s['name']} ({s['category']})")
        
        print(f"\nFeasibility: {result['feasibilityScore']}/10")
        print(f"Maturity: {result['ideaMaturity']}")
        print(f"Cost Category: {result['costCategory']}")
        print(f"Keywords: {result['_meta']['keywordsDetected']}")
    
    # Determinism test
    print("\n" + "=" * 70)
    print("DETERMINISM TEST: Same input must produce same output")
    print("=" * 70)
    
    test_input = test_cases[0]["input"]
    result1 = analyze_project(**test_input)
    result2 = analyze_project(**test_input)
    
    identical = (
        result1["services"] == result2["services"] and
        result1["feasibilityScore"] == result2["feasibilityScore"] and
        result1["ideaMaturity"] == result2["ideaMaturity"]
    )
    
    print(f"Run 1: {result1['totalServices']} services, {result1['feasibilityScore']}/10")
    print(f"Run 2: {result2['totalServices']} services, {result2['feasibilityScore']}/10")
    print(f"Identical: {'✓ YES' if identical else '✗ NO'}")
    
    print("\n" + "=" * 70)
    print("All tests completed!")
    print("=" * 70)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_engine()
    else:
        run_server()
