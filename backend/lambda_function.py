"""
AWS Service Selection & Cost Optimization Assistant - Lambda Function
======================================================================

This Lambda function analyzes project requirements and recommends
appropriate AWS services based on project type, budget, and scale.

Author: AWS Insight Advisor Team
Runtime: Python 3.10
"""

import json
import re
from typing import Dict, List, Any, Tuple

# =============================================================================
# SERVICE RULES DATABASE (Modular - Can be moved to DynamoDB later)
# =============================================================================

# AWS Services with their characteristics
# Structure: service_name -> {category, cost_tier, scalability, use_cases, keywords}
AWS_SERVICES_DATABASE = {
    # Compute Services
    "AWS Lambda": {
        "category": "Compute",
        "cost_tier": "free_tier_eligible",
        "scalability": "high",
        "description": "Serverless compute - pay only for what you use",
        "use_cases": ["api", "backend", "automation", "event-driven"],
        "keywords": ["function", "serverless", "api", "backend", "automation", "trigger", "event"]
    },
    "Amazon EC2": {
        "category": "Compute",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Virtual servers in the cloud",
        "use_cases": ["web-server", "application-hosting", "gaming"],
        "keywords": ["server", "vm", "virtual machine", "hosting", "compute", "instance"]
    },
    "AWS Fargate": {
        "category": "Compute",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Serverless containers",
        "use_cases": ["containers", "microservices", "docker"],
        "keywords": ["container", "docker", "kubernetes", "microservice", "ecs", "eks"]
    },
    "Amazon ECS": {
        "category": "Compute",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Container orchestration service",
        "use_cases": ["containers", "microservices"],
        "keywords": ["container", "docker", "orchestration", "cluster"]
    },
    
    # Storage Services
    "Amazon S3": {
        "category": "Storage",
        "cost_tier": "free_tier_eligible",
        "scalability": "unlimited",
        "description": "Object storage with 99.999999999% durability",
        "use_cases": ["file-storage", "static-hosting", "backup", "data-lake"],
        "keywords": ["storage", "file", "bucket", "static", "hosting", "backup", "image", "video", "media", "upload"]
    },
    "Amazon EBS": {
        "category": "Storage",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Block storage for EC2",
        "use_cases": ["database-storage", "application-data"],
        "keywords": ["block", "disk", "volume", "persistent"]
    },
    "Amazon EFS": {
        "category": "Storage",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Elastic file system for shared storage",
        "use_cases": ["shared-storage", "content-management"],
        "keywords": ["shared", "file system", "nfs", "mount"]
    },
    
    # Database Services
    "Amazon DynamoDB": {
        "category": "Database",
        "cost_tier": "free_tier_eligible",
        "scalability": "unlimited",
        "description": "Serverless NoSQL database with single-digit millisecond performance",
        "use_cases": ["nosql", "key-value", "gaming", "iot"],
        "keywords": ["database", "nosql", "dynamodb", "key-value", "table", "fast", "realtime"]
    },
    "Amazon RDS": {
        "category": "Database",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Managed relational database service",
        "use_cases": ["sql", "relational", "mysql", "postgres"],
        "keywords": ["database", "sql", "mysql", "postgres", "relational", "rds", "oracle"]
    },
    "Amazon Aurora": {
        "category": "Database",
        "cost_tier": "high",
        "scalability": "very_high",
        "description": "High-performance managed relational database",
        "use_cases": ["enterprise", "high-performance", "sql"],
        "keywords": ["aurora", "enterprise", "high-performance", "scalable database"]
    },
    "Amazon Aurora Serverless": {
        "category": "Database",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "On-demand, auto-scaling relational database",
        "use_cases": ["variable-workload", "development", "sql"],
        "keywords": ["serverless database", "auto-scaling", "variable workload"]
    },
    "Amazon ElastiCache": {
        "category": "Database",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "In-memory caching service",
        "use_cases": ["caching", "session-store", "real-time"],
        "keywords": ["cache", "redis", "memcached", "session", "fast"]
    },
    
    # Networking & Content Delivery
    "Amazon API Gateway": {
        "category": "Networking",
        "cost_tier": "free_tier_eligible",
        "scalability": "unlimited",
        "description": "Create, publish, and manage APIs at any scale",
        "use_cases": ["api", "rest", "websocket"],
        "keywords": ["api", "rest", "endpoint", "gateway", "http", "websocket"]
    },
    "Amazon CloudFront": {
        "category": "Networking",
        "cost_tier": "low",
        "scalability": "unlimited",
        "description": "Global content delivery network (CDN)",
        "use_cases": ["cdn", "static-content", "streaming"],
        "keywords": ["cdn", "content delivery", "edge", "cache", "global", "fast", "streaming"]
    },
    "Amazon Route 53": {
        "category": "Networking",
        "cost_tier": "low",
        "scalability": "unlimited",
        "description": "Scalable domain name system (DNS)",
        "use_cases": ["dns", "domain", "routing"],
        "keywords": ["dns", "domain", "route", "url", "website"]
    },
    "Elastic Load Balancing": {
        "category": "Networking",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Distribute traffic across multiple targets",
        "use_cases": ["load-balancing", "high-availability"],
        "keywords": ["load balancer", "elb", "alb", "traffic", "distribute"]
    },
    
    # AI/ML Services
    "Amazon Bedrock": {
        "category": "AI/ML",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Build generative AI applications with foundation models",
        "use_cases": ["generative-ai", "llm", "chatbot"],
        "keywords": ["ai", "ml", "generative", "llm", "chatbot", "gpt", "claude", "bedrock", "foundation model"]
    },
    "Amazon SageMaker": {
        "category": "AI/ML",
        "cost_tier": "high",
        "scalability": "high",
        "description": "Build, train, and deploy ML models",
        "use_cases": ["machine-learning", "training", "inference"],
        "keywords": ["machine learning", "ml", "model", "training", "prediction", "sagemaker"]
    },
    "Amazon Rekognition": {
        "category": "AI/ML",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Image and video analysis",
        "use_cases": ["image-analysis", "facial-recognition", "content-moderation"],
        "keywords": ["image", "video", "recognition", "face", "object detection", "vision"]
    },
    "Amazon Comprehend": {
        "category": "AI/ML",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Natural language processing (NLP)",
        "use_cases": ["text-analysis", "sentiment", "entity-extraction"],
        "keywords": ["nlp", "text", "sentiment", "language", "comprehend", "analysis"]
    },
    "Amazon Polly": {
        "category": "AI/ML",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Text-to-speech service",
        "use_cases": ["text-to-speech", "voice", "accessibility"],
        "keywords": ["speech", "voice", "text-to-speech", "audio", "tts"]
    },
    "Amazon Transcribe": {
        "category": "AI/ML",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Speech-to-text service",
        "use_cases": ["speech-to-text", "transcription", "subtitles"],
        "keywords": ["transcribe", "speech-to-text", "audio", "voice", "subtitles"]
    },
    "Amazon Lex": {
        "category": "AI/ML",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Build conversational interfaces",
        "use_cases": ["chatbot", "voice-assistant", "conversational"],
        "keywords": ["chatbot", "bot", "conversational", "lex", "alexa", "voice assistant"]
    },
    
    # Security & Identity
    "Amazon Cognito": {
        "category": "Security",
        "cost_tier": "free_tier_eligible",
        "scalability": "unlimited",
        "description": "User authentication and authorization",
        "use_cases": ["authentication", "user-management", "oauth"],
        "keywords": ["auth", "login", "user", "authentication", "cognito", "oauth", "signup", "signin"]
    },
    "AWS IAM": {
        "category": "Security",
        "cost_tier": "free",
        "scalability": "unlimited",
        "description": "Identity and access management",
        "use_cases": ["access-control", "permissions"],
        "keywords": ["iam", "permission", "role", "policy", "access"]
    },
    "AWS Secrets Manager": {
        "category": "Security",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Manage and rotate secrets",
        "use_cases": ["secrets", "credentials", "api-keys"],
        "keywords": ["secret", "credential", "api key", "password", "secure"]
    },
    "AWS WAF": {
        "category": "Security",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Web application firewall",
        "use_cases": ["security", "protection", "firewall"],
        "keywords": ["waf", "firewall", "security", "protection", "ddos"]
    },
    
    # Messaging & Integration
    "Amazon SNS": {
        "category": "Messaging",
        "cost_tier": "free_tier_eligible",
        "scalability": "unlimited",
        "description": "Pub/sub messaging and notifications",
        "use_cases": ["notifications", "pub-sub", "alerts"],
        "keywords": ["notification", "sns", "push", "alert", "message", "pub-sub", "email", "sms"]
    },
    "Amazon SQS": {
        "category": "Messaging",
        "cost_tier": "free_tier_eligible",
        "scalability": "unlimited",
        "description": "Fully managed message queuing",
        "use_cases": ["queue", "decoupling", "async"],
        "keywords": ["queue", "sqs", "message", "async", "decouple"]
    },
    "Amazon EventBridge": {
        "category": "Messaging",
        "cost_tier": "low",
        "scalability": "unlimited",
        "description": "Serverless event bus",
        "use_cases": ["event-driven", "integration", "automation"],
        "keywords": ["event", "eventbridge", "trigger", "schedule", "automation"]
    },
    "AWS Step Functions": {
        "category": "Integration",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Visual workflow orchestration",
        "use_cases": ["workflow", "orchestration", "state-machine"],
        "keywords": ["workflow", "step function", "orchestration", "state machine"]
    },
    
    # Analytics
    "Amazon Athena": {
        "category": "Analytics",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Serverless query service for S3 data",
        "use_cases": ["analytics", "sql-on-s3", "data-lake"],
        "keywords": ["analytics", "athena", "query", "sql", "data lake"]
    },
    "Amazon QuickSight": {
        "category": "Analytics",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Business intelligence and visualization",
        "use_cases": ["dashboard", "visualization", "bi"],
        "keywords": ["dashboard", "visualization", "bi", "report", "chart", "quicksight"]
    },
    "Amazon Kinesis": {
        "category": "Analytics",
        "cost_tier": "medium",
        "scalability": "high",
        "description": "Real-time data streaming",
        "use_cases": ["streaming", "real-time", "iot"],
        "keywords": ["stream", "kinesis", "real-time", "data stream", "iot"]
    },
    
    # DevOps & Monitoring
    "Amazon CloudWatch": {
        "category": "Monitoring",
        "cost_tier": "free_tier_eligible",
        "scalability": "unlimited",
        "description": "Monitoring and observability",
        "use_cases": ["monitoring", "logging", "alerts"],
        "keywords": ["monitor", "log", "cloudwatch", "alert", "metric", "alarm"]
    },
    "AWS CodePipeline": {
        "category": "DevOps",
        "cost_tier": "low",
        "scalability": "high",
        "description": "Continuous delivery pipeline",
        "use_cases": ["ci-cd", "deployment", "automation"],
        "keywords": ["ci", "cd", "pipeline", "deploy", "automation", "devops"]
    },
    "AWS Amplify": {
        "category": "DevOps",
        "cost_tier": "free_tier_eligible",
        "scalability": "high",
        "description": "Full-stack app development platform",
        "use_cases": ["frontend", "mobile", "full-stack"],
        "keywords": ["amplify", "frontend", "mobile", "react", "full-stack", "hosting"]
    }
}

# Project type configurations
PROJECT_TYPE_CONFIG = {
    "Student Project": {
        "preferred_cost_tiers": ["free", "free_tier_eligible", "low"],
        "complexity_weight": 0.7,
        "budget_multiplier": 0.5,
        "recommended_categories": ["Compute", "Storage", "Database", "Networking"]
    },
    "Startup MVP": {
        "preferred_cost_tiers": ["free_tier_eligible", "low", "medium"],
        "complexity_weight": 1.0,
        "budget_multiplier": 1.0,
        "recommended_categories": ["Compute", "Storage", "Database", "Networking", "Security", "Monitoring"]
    },
    "Enterprise System": {
        "preferred_cost_tiers": ["low", "medium", "high"],
        "complexity_weight": 1.5,
        "budget_multiplier": 2.0,
        "recommended_categories": ["Compute", "Storage", "Database", "Networking", "Security", "Monitoring", "Analytics", "Integration"]
    }
}

# Budget configurations
BUDGET_CONFIG = {
    "No Budget": {
        "max_cost_tier": "free_tier_eligible",
        "max_services": 5,
        "cost_category": "Free"
    },
    "Low": {
        "max_cost_tier": "low",
        "max_services": 7,
        "cost_category": "Low"
    },
    "Medium": {
        "max_cost_tier": "medium",
        "max_services": 10,
        "cost_category": "Medium"
    },
    "High": {
        "max_cost_tier": "high",
        "max_services": 15,
        "cost_category": "High"
    }
}

# Scale configurations
SCALE_CONFIG = {
    "Small": {
        "scalability_requirement": "low",
        "concurrency_note": "Up to 100 concurrent users",
        "scale_weight": 0.7
    },
    "Medium": {
        "scalability_requirement": "medium",
        "concurrency_note": "Up to 10,000 concurrent users",
        "scale_weight": 1.0
    },
    "Large": {
        "scalability_requirement": "high",
        "concurrency_note": "100,000+ concurrent users",
        "scale_weight": 1.5
    }
}

# Cost tier hierarchy (for comparison)
COST_TIER_HIERARCHY = {
    "free": 0,
    "free_tier_eligible": 1,
    "low": 2,
    "medium": 3,
    "high": 4,
    "very_high": 5
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def validate_request(body: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Validate the incoming request body.
    
    Args:
        body: The parsed JSON request body
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    required_fields = ["projectIdea", "projectType", "budget", "expectedScale"]
    
    # Check for required fields
    for field in required_fields:
        if field not in body:
            return False, f"Missing required field: {field}"
        if not body[field] or not isinstance(body[field], str):
            return False, f"Invalid value for field: {field}"
    
    # Validate enum values
    valid_project_types = ["Student Project", "Startup MVP", "Enterprise System"]
    if body["projectType"] not in valid_project_types:
        return False, f"Invalid projectType. Must be one of: {valid_project_types}"
    
    valid_budgets = ["No Budget", "Low", "Medium", "High"]
    if body["budget"] not in valid_budgets:
        return False, f"Invalid budget. Must be one of: {valid_budgets}"
    
    valid_scales = ["Small", "Medium", "Large"]
    if body["expectedScale"] not in valid_scales:
        return False, f"Invalid expectedScale. Must be one of: {valid_scales}"
    
    # Validate project idea length
    if len(body["projectIdea"].strip()) < 10:
        return False, "projectIdea must be at least 10 characters long"
    
    return True, ""


def extract_keywords(project_idea: str) -> List[str]:
    """
    Extract relevant keywords from the project idea using NLP-like techniques.
    
    Args:
        project_idea: The user's project description
        
    Returns:
        List of extracted keywords
    """
    # Convert to lowercase and clean up
    text = project_idea.lower()
    
    # Remove special characters but keep spaces
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    
    # Split into words
    words = text.split()
    
    # Remove common stop words
    stop_words = {
        'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'shall', 'can', 'need', 'dare',
        'ought', 'used', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by',
        'from', 'as', 'into', 'through', 'during', 'before', 'after', 'above',
        'below', 'between', 'under', 'again', 'further', 'then', 'once', 'here',
        'there', 'when', 'where', 'why', 'how', 'all', 'each', 'few', 'more',
        'most', 'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own',
        'same', 'so', 'than', 'too', 'very', 'just', 'and', 'but', 'if', 'or',
        'because', 'until', 'while', 'this', 'that', 'these', 'those', 'i',
        'me', 'my', 'myself', 'we', 'our', 'ours', 'you', 'your', 'he', 'him',
        'his', 'she', 'her', 'it', 'its', 'they', 'them', 'their', 'what',
        'which', 'who', 'whom', 'want', 'build', 'create', 'make', 'develop',
        'using', 'use', 'like', 'need', 'project', 'application', 'app', 'system'
    }
    
    # Filter out stop words and short words
    keywords = [word for word in words if word not in stop_words and len(word) > 2]
    
    # Add bigrams (two-word phrases) for better matching
    bigrams = []
    for i in range(len(words) - 1):
        bigram = f"{words[i]} {words[i+1]}"
        bigrams.append(bigram)
    
    return keywords + bigrams


def match_services(
    keywords: List[str],
    project_type: str,
    budget: str,
    scale: str
) -> List[Dict[str, Any]]:
    """
    Match extracted keywords to AWS services based on rules.
    
    Args:
        keywords: List of keywords from project idea
        project_type: Type of project
        budget: Budget constraint
        scale: Expected scale
        
    Returns:
        List of matched services with scores
    """
    project_config = PROJECT_TYPE_CONFIG[project_type]
    budget_config = BUDGET_CONFIG[budget]
    scale_config = SCALE_CONFIG[scale]
    
    max_cost_tier_value = COST_TIER_HIERARCHY.get(budget_config["max_cost_tier"], 2)
    
    matched_services = []
    
    for service_name, service_info in AWS_SERVICES_DATABASE.items():
        score = 0
        match_reasons = []
        
        # Check keyword matches
        service_keywords = service_info["keywords"]
        for keyword in keywords:
            for service_keyword in service_keywords:
                if keyword in service_keyword or service_keyword in keyword:
                    score += 10
                    if service_keyword not in match_reasons:
                        match_reasons.append(service_keyword)
        
        # Skip if no keyword match
        if score == 0:
            continue
        
        # Check cost tier compatibility
        service_cost_tier = service_info["cost_tier"]
        service_cost_value = COST_TIER_HIERARCHY.get(service_cost_tier, 5)
        
        if service_cost_value <= max_cost_tier_value:
            score += 5  # Bonus for being within budget
        else:
            score -= 10  # Penalty for being over budget
        
        # Bonus for preferred cost tiers
        if service_cost_tier in project_config["preferred_cost_tiers"]:
            score += 3
        
        # Check category preference
        if service_info["category"] in project_config["recommended_categories"]:
            score += 2
        
        # Apply scale weight
        score = int(score * scale_config["scale_weight"])
        
        matched_services.append({
            "name": service_name,
            "category": service_info["category"],
            "description": service_info["description"],
            "score": score,
            "cost_tier": service_cost_tier,
            "match_reasons": match_reasons[:3]  # Top 3 reasons
        })
    
    # Sort by score and limit based on budget
    matched_services.sort(key=lambda x: x["score"], reverse=True)
    max_services = budget_config["max_services"]
    
    return matched_services[:max_services]


def add_essential_services(
    services: List[Dict[str, Any]],
    project_type: str
) -> List[Dict[str, Any]]:
    """
    Add essential services that every project needs.
    
    Args:
        services: Current list of matched services
        project_type: Type of project
        
    Returns:
        Updated list with essential services
    """
    essential_services = ["Amazon CloudWatch", "AWS IAM"]
    
    if project_type in ["Startup MVP", "Enterprise System"]:
        essential_services.append("Amazon Cognito")
    
    existing_names = {s["name"] for s in services}
    
    for service_name in essential_services:
        if service_name not in existing_names and service_name in AWS_SERVICES_DATABASE:
            service_info = AWS_SERVICES_DATABASE[service_name]
            services.append({
                "name": service_name,
                "category": service_info["category"],
                "description": service_info["description"],
                "score": 5,
                "cost_tier": service_info["cost_tier"],
                "match_reasons": ["Essential service"]
            })
    
    return services


def calculate_feasibility_score(
    services: List[Dict[str, Any]],
    project_type: str,
    budget: str,
    scale: str,
    keywords: List[str]
) -> int:
    """
    Calculate a feasibility score (1-10) based on various factors.
    
    Args:
        services: List of recommended services
        project_type: Type of project
        budget: Budget constraint
        scale: Expected scale
        keywords: Extracted keywords
        
    Returns:
        Feasibility score from 1-10
    """
    score = 5  # Base score
    
    # More services matched = higher feasibility
    if len(services) >= 5:
        score += 1
    if len(services) >= 8:
        score += 1
    
    # Good keyword extraction = clearer requirements
    if len(keywords) >= 5:
        score += 1
    
    # Budget-scale alignment
    budget_scale_alignment = {
        ("No Budget", "Small"): 1,
        ("No Budget", "Medium"): -1,
        ("No Budget", "Large"): -2,
        ("Low", "Small"): 1,
        ("Low", "Medium"): 0,
        ("Low", "Large"): -1,
        ("Medium", "Medium"): 1,
        ("Medium", "Large"): 0,
        ("High", "Large"): 1,
        ("High", "Medium"): 1,
    }
    score += budget_scale_alignment.get((budget, scale), 0)
    
    # Project type considerations
    if project_type == "Student Project":
        score += 1  # Students have more learning flexibility
    
    # Ensure score is within bounds
    return max(1, min(10, score))


def determine_idea_rating(
    services: List[Dict[str, Any]],
    project_type: str,
    feasibility_score: int
) -> str:
    """
    Determine the idea maturity rating.
    
    Args:
        services: List of recommended services
        project_type: Type of project
        feasibility_score: Calculated feasibility score
        
    Returns:
        Rating string: Beginner / MVP Ready / Scalable
    """
    # Check for advanced services
    advanced_services = {"Amazon Aurora", "Amazon SageMaker", "Amazon Kinesis", "AWS WAF"}
    has_advanced = any(s["name"] in advanced_services for s in services)
    
    # Check service diversity
    categories = {s["category"] for s in services}
    category_count = len(categories)
    
    if project_type == "Enterprise System" or (has_advanced and category_count >= 4):
        return "Scalable"
    elif project_type == "Startup MVP" or (category_count >= 3 and feasibility_score >= 6):
        return "MVP Ready"
    else:
        return "Beginner"


def generate_roadmap(
    services: List[Dict[str, Any]],
    project_type: str,
    idea_rating: str
) -> List[str]:
    """
    Generate a step-by-step implementation roadmap.
    
    Args:
        services: List of recommended services
        project_type: Type of project
        idea_rating: The idea maturity rating
        
    Returns:
        List of roadmap steps
    """
    roadmap = []
    
    # Step 1: AWS Account Setup
    roadmap.append("Step 1: Set up your AWS account and configure AWS CLI with appropriate credentials")
    
    # Step 2: IAM Setup
    roadmap.append("Step 2: Create IAM roles and policies for secure access management")
    
    # Step 3: Infrastructure based on services
    service_categories = {}
    for service in services:
        cat = service["category"]
        if cat not in service_categories:
            service_categories[cat] = []
        service_categories[cat].append(service["name"])
    
    step_num = 3
    
    # Storage setup (usually first)
    if "Storage" in service_categories:
        storage_services = ", ".join(service_categories["Storage"])
        roadmap.append(f"Step {step_num}: Set up storage layer using {storage_services}")
        step_num += 1
    
    # Database setup
    if "Database" in service_categories:
        db_services = ", ".join(service_categories["Database"])
        roadmap.append(f"Step {step_num}: Configure database services: {db_services}")
        step_num += 1
    
    # Compute setup
    if "Compute" in service_categories:
        compute_services = ", ".join(service_categories["Compute"])
        roadmap.append(f"Step {step_num}: Deploy compute resources using {compute_services}")
        step_num += 1
    
    # Networking setup
    if "Networking" in service_categories:
        network_services = ", ".join(service_categories["Networking"])
        roadmap.append(f"Step {step_num}: Configure networking and API layer with {network_services}")
        step_num += 1
    
    # Security setup
    if "Security" in service_categories:
        security_services = ", ".join(service_categories["Security"])
        roadmap.append(f"Step {step_num}: Implement security measures using {security_services}")
        step_num += 1
    
    # AI/ML if applicable
    if "AI/ML" in service_categories:
        ai_services = ", ".join(service_categories["AI/ML"])
        roadmap.append(f"Step {step_num}: Integrate AI/ML capabilities with {ai_services}")
        step_num += 1
    
    # Monitoring setup
    if "Monitoring" in service_categories:
        roadmap.append(f"Step {step_num}: Set up monitoring and logging with Amazon CloudWatch")
        step_num += 1
    
    # Final steps based on idea rating
    if idea_rating == "Beginner":
        roadmap.append(f"Step {step_num}: Test your application locally and deploy to AWS")
        roadmap.append(f"Step {step_num + 1}: Document your architecture and share with peers for feedback")
    elif idea_rating == "MVP Ready":
        roadmap.append(f"Step {step_num}: Implement CI/CD pipeline for automated deployments")
        roadmap.append(f"Step {step_num + 1}: Set up staging environment and conduct user testing")
        roadmap.append(f"Step {step_num + 2}: Launch MVP and gather user feedback")
    else:  # Scalable
        roadmap.append(f"Step {step_num}: Implement Infrastructure as Code (IaC) using AWS CDK or Terraform")
        roadmap.append(f"Step {step_num + 1}: Set up multi-region deployment for high availability")
        roadmap.append(f"Step {step_num + 2}: Implement auto-scaling policies and load testing")
        roadmap.append(f"Step {step_num + 3}: Establish SLAs, monitoring dashboards, and incident response procedures")
    
    return roadmap


def determine_cost_category(
    services: List[Dict[str, Any]],
    budget: str,
    scale: str
) -> str:
    """
    Determine the overall cost category for the recommended architecture.
    
    Args:
        services: List of recommended services
        budget: User's budget setting
        scale: Expected scale
        
    Returns:
        Cost category string
    """
    # Start with budget as baseline
    base_category = BUDGET_CONFIG[budget]["cost_category"]
    
    # Check if services push us to a higher tier
    high_cost_count = sum(1 for s in services if s["cost_tier"] in ["high", "very_high"])
    medium_cost_count = sum(1 for s in services if s["cost_tier"] == "medium")
    
    # Scale affects cost
    if scale == "Large" and base_category == "Low":
        return "Medium"
    elif scale == "Large" and high_cost_count >= 2:
        return "High"
    elif medium_cost_count >= 5 and base_category == "Low":
        return "Medium"
    
    return base_category


# =============================================================================
# MAIN LAMBDA HANDLER
# =============================================================================

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for the AWS Service Selection Assistant.
    
    This function:
    1. Validates the incoming request
    2. Extracts keywords from the project idea
    3. Matches keywords to appropriate AWS services
    4. Calculates feasibility and ratings
    5. Generates implementation roadmap
    
    Args:
        event: API Gateway event containing the request
        context: Lambda context object
        
    Returns:
        API Gateway response with recommendations
    """
    
    # CORS headers for S3-hosted frontend
    cors_headers = {
        "Access-Control-Allow-Origin": "*",  # In production, replace with your S3 bucket URL
        "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
        "Access-Control-Allow-Methods": "POST,OPTIONS",
        "Content-Type": "application/json"
    }
    
    # Handle preflight OPTIONS request
    if event.get("httpMethod") == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": cors_headers,
            "body": ""
        }
    
    try:
        # Parse request body
        body = event.get("body", "{}")
        if isinstance(body, str):
            body = json.loads(body)
        
        # Validate request
        is_valid, error_message = validate_request(body)
        if not is_valid:
            return {
                "statusCode": 400,
                "headers": cors_headers,
                "body": json.dumps({
                    "error": "Validation Error",
                    "message": error_message
                })
            }
        
        # Extract data from request
        project_idea = body["projectIdea"]
        project_type = body["projectType"]
        budget = body["budget"]
        scale = body["expectedScale"]
        
        # Step 1: Extract keywords from project idea
        keywords = extract_keywords(project_idea)
        
        # Step 2: Match services based on keywords and constraints
        matched_services = match_services(keywords, project_type, budget, scale)
        
        # Step 3: Add essential services
        matched_services = add_essential_services(matched_services, project_type)
        
        # Step 4: Calculate feasibility score
        feasibility_score = calculate_feasibility_score(
            matched_services, project_type, budget, scale, keywords
        )
        
        # Step 5: Determine idea rating
        idea_rating = determine_idea_rating(matched_services, project_type, feasibility_score)
        
        # Step 6: Determine cost category
        cost_category = determine_cost_category(matched_services, budget, scale)
        
        # Step 7: Generate roadmap
        roadmap = generate_roadmap(matched_services, project_type, idea_rating)
        
        # Format recommended services for response
        recommended_services = [
            {
                "name": s["name"],
                "category": s["category"],
                "description": s["description"],
                "reason": ", ".join(s["match_reasons"]) if s["match_reasons"] else "Recommended for your use case"
            }
            for s in matched_services
        ]
        
        # Build response
        response_body = {
            "recommendedServices": recommended_services,
            "costCategory": cost_category,
            "feasibilityScore": feasibility_score,
            "ideaRating": idea_rating,
            "roadmap": roadmap,
            # Additional helpful information
            "summary": {
                "totalServices": len(recommended_services),
                "categories": list({s["category"] for s in matched_services}),
                "projectType": project_type,
                "scale": scale
            }
        }
        
        return {
            "statusCode": 200,
            "headers": cors_headers,
            "body": json.dumps(response_body)
        }
        
    except json.JSONDecodeError:
        return {
            "statusCode": 400,
            "headers": cors_headers,
            "body": json.dumps({
                "error": "Invalid JSON",
                "message": "Request body must be valid JSON"
            })
        }
    except Exception as e:
        # Log error for debugging (visible in CloudWatch)
        print(f"Error processing request: {str(e)}")
        return {
            "statusCode": 500,
            "headers": cors_headers,
            "body": json.dumps({
                "error": "Internal Server Error",
                "message": "An unexpected error occurred. Please try again."
            })
        }


# =============================================================================
# LOCAL TESTING
# =============================================================================

if __name__ == "__main__":
    # Example test event
    test_event = {
        "httpMethod": "POST",
        "body": json.dumps({
            "projectIdea": "I want to build a real-time chat application with user authentication, file sharing capabilities, and AI-powered message translation for multiple languages",
            "projectType": "Startup MVP",
            "budget": "Low",
            "expectedScale": "Medium"
        })
    }
    
    # Run the handler
    response = lambda_handler(test_event, None)
    
    # Pretty print the response
    print("Status Code:", response["statusCode"])
    print("\nResponse Body:")
    print(json.dumps(json.loads(response["body"]), indent=2))
