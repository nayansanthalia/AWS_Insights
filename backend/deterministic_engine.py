"""
================================================================================
AWS ADVISOR - DETERMINISTIC RULE-BASED DECISION ENGINE
================================================================================

SINGLE SOURCE OF TRUTH: This Lambda function is the authoritative backend
for the AWS Advisor application. All responses are:

1. DETERMINISTIC - Same input ALWAYS produces same output
2. CALCULATED - Every value derived from rules, never hardcoded
3. EXPLAINABLE - Every decision can be traced to a specific rule
4. TRUTHFUL - Based on actual AWS service characteristics

NO FAKE DATA: This engine does NOT:
- Use random numbers
- Hardcode scores like "8/10"
- Return placeholder responses
- Generate arbitrary recommendations

Author: AWS Insight Advisor Team
Runtime: Python 3.10
Last Updated: February 2026
================================================================================
"""

import json
import re
from typing import Dict, List, Any, Set, Tuple
from dataclasses import dataclass, field
from enum import IntEnum

# =============================================================================
# ENUMS - Numeric values enable mathematical comparisons
# =============================================================================

class CostLevel(IntEnum):
    """
    Cost levels with numeric values for comparison.
    
    WHY NUMERIC: Enables budget filtering with simple comparison operators.
    Example: if service.cost_level <= user_budget_level
    
    AWS PRINCIPLE: Cost Optimization - categorize services by pricing model
    """
    FREE = 0      # Completely free or free tier covers typical usage
    LOW = 1       # Pay-per-use with minimal costs ($0-20/month typical)
    MEDIUM = 2    # Managed services with moderate costs ($20-100/month)
    HIGH = 3      # Enterprise services with significant costs ($100+/month)


class BudgetLevel(IntEnum):
    """
    User budget levels mapped to maximum affordable cost level.
    
    WHY THIS MAPPING:
    - No Budget: Can only use FREE tier services
    - Low: Can afford FREE + LOW cost services
    - Medium: Can afford up to MEDIUM cost services
    - High: Can afford any service
    
    AWS PRINCIPLE: Free Tier - students/hobbyists should maximize free tier
    """
    NO_BUDGET = 0  # Maps to CostLevel.FREE
    LOW = 1        # Maps to CostLevel.LOW
    MEDIUM = 2     # Maps to CostLevel.MEDIUM
    HIGH = 3       # Maps to CostLevel.HIGH


class ScaleLevel(IntEnum):
    """
    Expected scale levels affecting service selection.
    
    WHY NUMERIC: Enables conditional service additions based on scale.
    Example: if scale >= ScaleLevel.MEDIUM: add_cdn()
    
    AWS PRINCIPLE: Scalability - right-size for expected load
    """
    SMALL = 1    # < 1,000 users
    MEDIUM = 2   # 1,000 - 100,000 users
    LARGE = 3    # 100,000+ users


class ProjectMaturity(IntEnum):
    """
    Project type maturity levels.
    
    WHY THIS ORDERING:
    - Student: Learning focus, minimal complexity
    - Startup: Production MVP, moderate complexity
    - Enterprise: Full production, maximum complexity
    
    AWS PRINCIPLE: Well-Architected - match architecture to requirements
    """
    STUDENT = 1
    STARTUP = 2
    ENTERPRISE = 3


# =============================================================================
# SERVICE CATALOG - SINGLE SOURCE OF TRUTH
# =============================================================================
# 
# This catalog contains ALL AWS services the engine can recommend.
# Each service has FACTUAL attributes from AWS documentation.
#
# IMPORTANT: free_tier is based on AWS Free Tier page (aws.amazon.com/free)
# Cost levels are based on typical usage patterns, not edge cases.
#
# WHY A CATALOG: 
# - Single source of truth for service data
# - Easy to update when AWS changes pricing
# - Enables automated free tier counting (not hardcoded)
# - Supports deterministic keyword matching
# =============================================================================

@dataclass
class ServiceDefinition:
    """
    Immutable definition of an AWS service.
    
    Attributes are FACTS from AWS documentation, not opinions.
    """
    name: str                    # Official AWS service name
    category: str                # AWS console category
    cost_level: CostLevel        # Typical cost for small-medium usage
    free_tier: bool              # Has meaningful free tier
    free_tier_details: str       # Specific free tier offering
    min_scale: ScaleLevel        # Minimum scale where this makes sense
    min_maturity: ProjectMaturity  # Minimum project maturity
    keywords: Set[str]           # Use cases / features (lowercase)
    description: str             # One-line description
    why_recommend: str           # Explanation for recommendations


# The SERVICE_CATALOG is the SINGLE SOURCE OF TRUTH
# All recommendations are derived from this catalog
SERVICE_CATALOG: Dict[str, ServiceDefinition] = {
    
    # =========================================================================
    # COMPUTE SERVICES
    # =========================================================================
    
    "AWS Lambda": ServiceDefinition(
        name="AWS Lambda",
        category="Compute",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1M requests/month, 400,000 GB-seconds forever",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"serverless", "function", "api", "backend", "compute", "event", 
                  "trigger", "automation", "microservice"},
        description="Run code without provisioning servers",
        why_recommend="Pay-per-invocation with generous free tier, zero cost when idle"
    ),
    
    "Amazon EC2": ServiceDefinition(
        name="Amazon EC2",
        category="Compute",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="750 hours/month t2.micro for 12 months only",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"server", "vm", "virtual machine", "hosting", "instance", 
                  "compute", "dedicated"},
        description="Virtual servers with full control",
        why_recommend="Full control over server configuration, good for legacy apps"
    ),
    
    "AWS Fargate": ServiceDefinition(
        name="AWS Fargate",
        category="Compute",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"container", "docker", "kubernetes", "microservice", "ecs", "eks"},
        description="Serverless containers without managing servers",
        why_recommend="Container orchestration without infrastructure management"
    ),
    
    # =========================================================================
    # STORAGE SERVICES
    # =========================================================================
    
    "Amazon S3": ServiceDefinition(
        name="Amazon S3",
        category="Storage",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="5GB storage, 20,000 GET, 2,000 PUT requests/month for 12 months",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"storage", "file", "upload", "download", "bucket", "static", 
                  "hosting", "backup", "image", "video", "media", "assets", "object"},
        description="Scalable object storage with 11 9's durability",
        why_recommend="Industry-standard object storage with pay-per-use pricing"
    ),
    
    "Amazon EFS": ServiceDefinition(
        name="Amazon EFS",
        category="Storage",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="5GB storage for 12 months",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"shared storage", "file system", "nfs", "mount", "persistent"},
        description="Elastic file system for shared storage",
        why_recommend="Shared file storage across multiple compute instances"
    ),
    
    # =========================================================================
    # DATABASE SERVICES
    # =========================================================================
    
    "Amazon DynamoDB": ServiceDefinition(
        name="Amazon DynamoDB",
        category="Database",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="25GB storage, 25 RCU/WCU forever (always free)",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"database", "nosql", "dynamodb", "key-value", "document", 
                  "table", "data", "store", "fast", "realtime"},
        description="Serverless NoSQL with single-digit millisecond latency",
        why_recommend="Serverless database with generous always-free tier"
    ),
    
    "Amazon RDS": ServiceDefinition(
        name="Amazon RDS",
        category="Database",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="750 hours/month db.t2.micro for 12 months",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"database", "sql", "mysql", "postgres", "postgresql", 
                  "relational", "rds", "oracle", "mariadb"},
        description="Managed relational databases (MySQL, PostgreSQL, etc.)",
        why_recommend="Managed SQL database when relational model is required"
    ),
    
    "Amazon Aurora Serverless": ServiceDefinition(
        name="Amazon Aurora Serverless",
        category="Database",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"aurora", "serverless database", "auto-scaling", "mysql", "postgres"},
        description="Auto-scaling relational database",
        why_recommend="Scales to zero when not in use, MySQL/PostgreSQL compatible"
    ),
    
    "Amazon ElastiCache": ServiceDefinition(
        name="Amazon ElastiCache",
        category="Database",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="750 hours cache.t2.micro for 12 months",
        min_scale=ScaleLevel.LARGE,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"cache", "redis", "memcached", "session", "fast", "memory"},
        description="In-memory caching with Redis or Memcached",
        why_recommend="Reduces database load, improves response times at scale"
    ),
    
    # =========================================================================
    # NETWORKING SERVICES
    # =========================================================================
    
    "Amazon API Gateway": ServiceDefinition(
        name="Amazon API Gateway",
        category="Networking",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1M REST API calls/month for 12 months",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"api", "rest", "http", "endpoint", "gateway", "websocket", 
                  "graphql", "backend"},
        description="Create, publish, and manage APIs at any scale",
        why_recommend="Pairs with Lambda for fully serverless APIs"
    ),
    
    "Amazon CloudFront": ServiceDefinition(
        name="Amazon CloudFront",
        category="Networking",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="1TB data transfer, 10M requests/month for 12 months",
        min_scale=ScaleLevel.MEDIUM,  # Only add for medium+ scale
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"cdn", "content delivery", "edge", "cache", "global", "fast", 
                  "streaming", "distribution"},
        description="Global CDN with edge locations worldwide",
        why_recommend="Reduces latency for global users, caches static content"
    ),
    
    "Amazon Route 53": ServiceDefinition(
        name="Amazon Route 53",
        category="Networking",
        cost_level=CostLevel.LOW,
        free_tier=False,
        free_tier_details="No free tier ($0.50/hosted zone/month)",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"dns", "domain", "route", "url", "website", "routing"},
        description="Scalable DNS and domain registration",
        why_recommend="Required for custom domains in production"
    ),
    
    "Elastic Load Balancing": ServiceDefinition(
        name="Elastic Load Balancing",
        category="Networking",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="750 hours/month for 12 months",
        min_scale=ScaleLevel.LARGE,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"load balancer", "elb", "alb", "nlb", "traffic", "ha", 
                  "high availability", "distribute"},
        description="Distribute traffic across multiple targets",
        why_recommend="Required for high availability with multiple instances"
    ),
    
    # =========================================================================
    # SECURITY SERVICES
    # =========================================================================
    
    "Amazon Cognito": ServiceDefinition(
        name="Amazon Cognito",
        category="Security",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="50,000 MAUs forever (always free)",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"auth", "login", "signup", "signin", "user", "authentication", 
                  "authorization", "cognito", "oauth", "identity", "password", 
                  "social login", "mfa"},
        description="User authentication and management",
        why_recommend="Generous always-free tier, includes social login and MFA"
    ),
    
    "AWS IAM": ServiceDefinition(
        name="AWS IAM",
        category="Security",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="Always free (no charge)",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"iam", "permission", "role", "policy", "access", "security"},
        description="Identity and access management",
        why_recommend="Foundation of AWS security, always free"
    ),
    
    "AWS Secrets Manager": ServiceDefinition(
        name="AWS Secrets Manager",
        category="Security",
        cost_level=CostLevel.LOW,
        free_tier=False,
        free_tier_details="No free tier ($0.40/secret/month)",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"secret", "credential", "api key", "password", "secure", "rotate"},
        description="Store and rotate secrets securely",
        why_recommend="Secure credential management with automatic rotation"
    ),
    
    "AWS WAF": ServiceDefinition(
        name="AWS WAF",
        category="Security",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier",
        min_scale=ScaleLevel.LARGE,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"waf", "firewall", "security", "protection", "ddos", "attack"},
        description="Web application firewall",
        why_recommend="Protects against common web exploits and DDoS"
    ),
    
    # =========================================================================
    # AI/ML SERVICES
    # =========================================================================
    
    "Amazon Bedrock": ServiceDefinition(
        name="Amazon Bedrock",
        category="AI/ML",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier (pay per token)",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"ai", "ml", "generative", "llm", "gpt", "claude", "bedrock", 
                  "foundation model", "artificial intelligence", "machine learning"},
        description="Access foundation models via API",
        why_recommend="Easiest way to add generative AI without ML expertise"
    ),
    
    "Amazon Lex": ServiceDefinition(
        name="Amazon Lex",
        category="AI/ML",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="10,000 text requests/month for 12 months",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"chatbot", "bot", "conversational", "lex", "alexa", 
                  "voice assistant", "virtual assistant"},
        description="Build conversational chatbots",
        why_recommend="Same technology as Alexa, includes free tier"
    ),
    
    "Amazon Rekognition": ServiceDefinition(
        name="Amazon Rekognition",
        category="AI/ML",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="5,000 images/month for 12 months",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"image", "video", "recognition", "face", "object", "detection", 
                  "vision", "photo", "analysis"},
        description="Image and video analysis",
        why_recommend="Pre-trained computer vision with free tier"
    ),
    
    "Amazon Comprehend": ServiceDefinition(
        name="Amazon Comprehend",
        category="AI/ML",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="50K units of text for 12 months",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"nlp", "text", "sentiment", "language", "analysis", 
                  "entities", "natural language"},
        description="Natural language processing",
        why_recommend="Sentiment analysis and entity extraction with free tier"
    ),
    
    "Amazon Polly": ServiceDefinition(
        name="Amazon Polly",
        category="AI/ML",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="5M characters/month for 12 months",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"speech", "voice", "tts", "text-to-speech", "audio", "read"},
        description="Text-to-speech with lifelike voices",
        why_recommend="High-quality speech synthesis with free tier"
    ),
    
    "Amazon Transcribe": ServiceDefinition(
        name="Amazon Transcribe",
        category="AI/ML",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="60 minutes/month for 12 months",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"transcribe", "speech-to-text", "audio", "voice", 
                  "subtitles", "captions", "transcription"},
        description="Automatic speech-to-text",
        why_recommend="Speech recognition for voice-enabled applications"
    ),
    
    # =========================================================================
    # MESSAGING SERVICES
    # =========================================================================
    
    "Amazon SNS": ServiceDefinition(
        name="Amazon SNS",
        category="Messaging",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1M publishes, 100K HTTP deliveries, 1K email forever",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"notification", "sns", "push", "alert", "message", "email", 
                  "sms", "pubsub", "publish"},
        description="Pub/sub messaging and notifications",
        why_recommend="Always-free tier for notifications"
    ),
    
    "Amazon SQS": ServiceDefinition(
        name="Amazon SQS",
        category="Messaging",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1M requests/month forever (always free)",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"queue", "sqs", "message", "async", "decouple", "worker", "job"},
        description="Fully managed message queuing",
        why_recommend="Always-free tier for decoupling services"
    ),
    
    "Amazon EventBridge": ServiceDefinition(
        name="Amazon EventBridge",
        category="Messaging",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="AWS events free, custom events $1/million",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"event", "eventbridge", "trigger", "schedule", "automation", 
                  "cron", "scheduler"},
        description="Serverless event bus",
        why_recommend="Event-driven architecture with minimal cost"
    ),
    
    "AWS Step Functions": ServiceDefinition(
        name="AWS Step Functions",
        category="Messaging",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="4,000 state transitions/month forever",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"workflow", "step function", "orchestration", "state machine", 
                  "saga", "pipeline"},
        description="Visual workflow orchestration",
        why_recommend="Orchestrate complex multi-step processes"
    ),
    
    # =========================================================================
    # MONITORING SERVICES
    # =========================================================================
    
    "Amazon CloudWatch": ServiceDefinition(
        name="Amazon CloudWatch",
        category="Monitoring",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="10 custom metrics, 10 alarms, 5GB logs forever",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"monitor", "log", "cloudwatch", "alert", "metric", "alarm", 
                  "dashboard", "observability"},
        description="Monitoring and observability",
        why_recommend="Essential for any production system, generous free tier"
    ),
    
    "AWS X-Ray": ServiceDefinition(
        name="AWS X-Ray",
        category="Monitoring",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="100,000 traces recorded/month forever",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"trace", "debug", "xray", "distributed", "performance", "tracing"},
        description="Distributed tracing and debugging",
        why_recommend="Debug microservices with visual trace maps"
    ),
    
    # =========================================================================
    # DEVOPS SERVICES
    # =========================================================================
    
    "AWS Amplify": ServiceDefinition(
        name="AWS Amplify",
        category="DevOps",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="1,000 build minutes, 5GB hosting, 15GB transfer/month",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"amplify", "frontend", "mobile", "react", "vue", "angular", 
                  "full-stack", "hosting", "cicd"},
        description="Full-stack development platform",
        why_recommend="Easiest way to deploy frontend with built-in CI/CD"
    ),
    
    "AWS CodePipeline": ServiceDefinition(
        name="AWS CodePipeline",
        category="DevOps",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="1 active pipeline/month forever",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"ci", "cd", "cicd", "pipeline", "deploy", "automation", 
                  "devops", "continuous"},
        description="Continuous delivery pipeline",
        why_recommend="Automate deployments for faster iteration"
    ),
    
    # =========================================================================
    # ANALYTICS SERVICES
    # =========================================================================
    
    "Amazon Athena": ServiceDefinition(
        name="Amazon Athena",
        category="Analytics",
        cost_level=CostLevel.LOW,
        free_tier=False,
        free_tier_details="No free tier ($5 per TB scanned)",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"analytics", "athena", "query", "sql", "data lake", "s3 query"},
        description="Serverless SQL queries on S3",
        why_recommend="Query data in S3 without ETL"
    ),
    
    "Amazon QuickSight": ServiceDefinition(
        name="Amazon QuickSight",
        category="Analytics",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier (per-user pricing)",
        min_scale=ScaleLevel.LARGE,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"dashboard", "visualization", "bi", "report", "chart", 
                  "analytics", "business intelligence"},
        description="Business intelligence dashboards",
        why_recommend="Enterprise BI with ML-powered insights"
    ),
    
    "Amazon Kinesis": ServiceDefinition(
        name="Amazon Kinesis",
        category="Analytics",
        cost_level=CostLevel.MEDIUM,
        free_tier=False,
        free_tier_details="No free tier",
        min_scale=ScaleLevel.LARGE,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"stream", "kinesis", "real-time", "data stream", "iot", 
                  "ingestion", "streaming"},
        description="Real-time data streaming",
        why_recommend="High-throughput real-time data ingestion"
    ),

    "Amazon Redshift": ServiceDefinition(
        name="Amazon Redshift",
        category="Analytics",
        cost_level=CostLevel.HIGH,
        free_tier=True,
        free_tier_details="2-month free trial of DC2.large node",
        min_scale=ScaleLevel.LARGE,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"warehouse", "analytics", "bi", "data warehouse", "sql"},
        description="Fast, simple, cost-effective data warehousing",
        why_recommend="Petabyte-scale data warehousing"
    ),

    "AWS Glue": ServiceDefinition(
        name="AWS Glue",
        category="Analytics",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="1M objects stored in Glue Data Catalog free",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"etl", "data preparation", "catalog", "schema", "spark"},
        description="Serverless data integration service",
        why_recommend="Serverless ETL and data cataloging"
    ),

    "Amazon OpenSearch Service": ServiceDefinition(
        name="Amazon OpenSearch Service",
        category="Analytics",
        cost_level=CostLevel.MEDIUM,
        free_tier=True,
        free_tier_details="750 hours t2.small.search/month for 12 months",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"search", "elasticsearch", "log analytics", "kibana", "visualization"},
        description="Search and analytics engine",
        why_recommend="Full-text search and log analytics"
    ),

    # =========================================================================
    # MANAGEMENT & GOVERNANCE
    # =========================================================================

    "AWS CloudTrail": ServiceDefinition(
        name="AWS CloudTrail",
        category="Management",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="First copy of management events is free",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"audit", "governance", "compliance", "history", "tracking"},
        description="Track user activity and API usage",
        why_recommend="Governance, compliance, and operational auditing"
    ),

    "AWS Config": ServiceDefinition(
        name="AWS Config",
        category="Management",
        cost_level=CostLevel.LOW,
        free_tier=False,
        free_tier_details="No free tier (pay per recorded item)",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"compliance", "configuration", "audit", "policy", "rules"},
        description="Record and evaluate resource configurations",
        why_recommend="Assess, audit, and evaluate configurations"
    ),

    # =========================================================================
    # ADDITIONAL COMPUTE
    # =========================================================================

    "Amazon Lightsail": ServiceDefinition(
        name="Amazon Lightsail",
        category="Compute",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="3 months free on specific bundles",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STUDENT,
        keywords={"vps", "simple", "wordpress", "lamp", "hosting"},
        description="Easy-to-use virtual private server (VPS)",
        why_recommend="Simplest path to cloud for simple apps and websites"
    ),

    "AWS Elastic Beanstalk": ServiceDefinition(
        name="AWS Elastic Beanstalk",
        category="Compute",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="No additional charge (pay for underlying resources)",
        min_scale=ScaleLevel.SMALL,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"web app", "deployment", "platform", "java", "php", "python", "docker"},
        description="Deploy and scale web applications",
        why_recommend="Easy deployment and management of web apps"
    ),

    "Amazon EKS": ServiceDefinition(
        name="Amazon EKS",
        category="Compute",
        cost_level=CostLevel.HIGH,
        free_tier=False,
        free_tier_details="No free tier ($0.10/hour/cluster)",
        min_scale=ScaleLevel.LARGE,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"kubernetes", "k8s", "container orchestration", "microservices"},
        description="Managed Kubernetes service",
        why_recommend="Run Kubernetes without installing your own control plane"
    ),

    "AWS Batch": ServiceDefinition(
        name="AWS Batch",
        category="Compute",
        cost_level=CostLevel.FREE,
        free_tier=True,
        free_tier_details="No additional charge (pay for underlying resources)",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"batch", "processing", "jobs", "compute", "scheduling"},
        description="Fully managed batch processing",
        why_recommend="Run batch computing workloads at any scale"
    ),

    # =========================================================================
    # ADDITIONAL STORAGE
    # =========================================================================

    "Amazon S3 Glacier": ServiceDefinition(
        name="Amazon S3 Glacier",
        category="Storage",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="10GB retrievals/month free",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"archive", "backup", "long-term", "cold storage"},
        description="Low-cost archive storage",
        why_recommend="Long-term data archiving and backup"
    ),

    # =========================================================================
    # ADDITIONAL SECURITY
    # =========================================================================

    "AWS KMS": ServiceDefinition(
        name="AWS KMS",
        category="Security",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="20,000 requests/month free",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"encryption", "keys", "crypto", "security"},
        description="Managed key management service",
        why_recommend="Create and control keys used to encrypt/decrypt data"
    ),

    "AWS Shield": ServiceDefinition(
        name="AWS Shield",
        category="Security",
        cost_level=CostLevel.HIGH,
        free_tier=True,
        free_tier_details="Standard protection is always free",
        min_scale=ScaleLevel.LARGE,
        min_maturity=ProjectMaturity.ENTERPRISE,
        keywords={"ddos", "protection", "attack", "security"},
        description="DDoS protection service",
        why_recommend="Protection against Distributed Denial of Service attacks"
    ),

    # =========================================================================
    # APPLICATION INTEGRATION (More)
    # =========================================================================

    "AWS AppSync": ServiceDefinition(
        name="AWS AppSync",
        category="Integration",
        cost_level=CostLevel.LOW,
        free_tier=True,
        free_tier_details="250,000 query operations/month for 12 months",
        min_scale=ScaleLevel.MEDIUM,
        min_maturity=ProjectMaturity.STARTUP,
        keywords={"graphql", "api", "real-time", "offline", "sync"},
        description="Serverless GraphQL and Pub/Sub API",
        why_recommend="Build GraphQL APIs with ease"
    ),
}


# =============================================================================
# INPUT PARSING UTILITIES
# =============================================================================

def parse_budget(budget_str: str) -> BudgetLevel:
    """
    Parse budget string to BudgetLevel enum.
    
    DETERMINISTIC: Direct mapping, no randomness.
    """
    mapping = {
        "No Budget": BudgetLevel.NO_BUDGET,
        "Low": BudgetLevel.LOW,
        "Medium": BudgetLevel.MEDIUM,
        "High": BudgetLevel.HIGH,
    }
    return mapping.get(budget_str, BudgetLevel.LOW)


def parse_scale(scale_str: str) -> ScaleLevel:
    """
    Parse scale string to ScaleLevel enum.
    
    DETERMINISTIC: Direct mapping, no randomness.
    """
    mapping = {
        "Small": ScaleLevel.SMALL,
        "Medium": ScaleLevel.MEDIUM,
        "Large": ScaleLevel.LARGE,
    }
    return mapping.get(scale_str, ScaleLevel.SMALL)


def parse_project_type(type_str: str) -> ProjectMaturity:
    """
    Parse project type string to ProjectMaturity enum.
    
    DETERMINISTIC: Direct mapping, no randomness.
    """
    mapping = {
        "Student Project": ProjectMaturity.STUDENT,
        "Startup MVP": ProjectMaturity.STARTUP,
        "Enterprise System": ProjectMaturity.ENTERPRISE,
    }
    return mapping.get(type_str, ProjectMaturity.STUDENT)


# =============================================================================
# KEYWORD EXTRACTION
# =============================================================================

def extract_keywords(project_idea: str) -> Set[str]:
    """
    Extract keywords from project idea for service matching.
    
    DETERMINISTIC: 
    - Same input text always produces same keywords
    - Uses simple tokenization and matching
    - No ML or probabilistic methods
    
    WHY THIS APPROACH:
    - Predictable behavior for testing
    - Explainable matches
    - No external dependencies
    """
    # Normalize text: lowercase, remove punctuation
    text = project_idea.lower()
    text = re.sub(r'[^a-z0-9\s-]', ' ', text)
    
    # Get individual words
    words = set(text.split())
    
    # Build set of matched keywords
    matched_keywords: Set[str] = set()
    
    # Check each word against all service keywords
    for service in SERVICE_CATALOG.values():
        for keyword in service.keywords:
            # Check if keyword (which may be multi-word) appears in text
            if keyword in text or keyword in words:
                matched_keywords.add(keyword)
    
    # Also check for common multi-word phrases
    phrases = ["real-time", "machine learning", "text-to-speech", 
               "speech-to-text", "social login", "high availability"]
    for phrase in phrases:
        if phrase in text:
            matched_keywords.add(phrase)
    
    return matched_keywords


# =============================================================================
# SERVICE SELECTION ENGINE
# =============================================================================

def select_services(
    keywords: Set[str],
    budget: BudgetLevel,
    scale: ScaleLevel,
    maturity: ProjectMaturity
) -> List[ServiceDefinition]:
    """
    Select appropriate AWS services based on rules.
    
    DETERMINISTIC SELECTION RULES:
    1. Service must be affordable (cost_level <= budget)
    2. Service must be appropriate for scale (min_scale <= user_scale)
    3. Service must be appropriate for maturity (min_maturity <= user_maturity)
    4. Service must match at least one keyword OR be essential
    
    ESSENTIAL SERVICES (always included if affordable):
    - AWS IAM (security foundation)
    - Amazon CloudWatch (monitoring)
    
    WHY THESE RULES:
    - Budget rule: AWS Cost Optimization - don't recommend unaffordable services
    - Scale rule: AWS Well-Architected - right-size infrastructure
    - Maturity rule: Avoid overwhelming students with enterprise complexity
    - Keyword rule: Relevance to user's actual needs
    """
    selected: List[ServiceDefinition] = []
    selected_names: Set[str] = set()
    
    # Essential services that should always be included if affordable
    essential_services = {"AWS IAM", "Amazon CloudWatch"}
    
    for service_name, service in SERVICE_CATALOG.items():
        # RULE 1: Must be affordable
        # WHY: No point recommending services user can't pay for
        if service.cost_level > budget:
            continue
        
        # RULE 2: Must be appropriate for scale
        # WHY: Don't recommend enterprise-scale services to small projects
        if service.min_scale > scale:
            continue
        
        # RULE 3: Must be appropriate for project maturity
        # WHY: Don't overwhelm students with complex enterprise services
        if service.min_maturity > maturity:
            continue
        
        # RULE 4: Must match keywords OR be essential
        # WHY: Recommend services relevant to user's needs
        keyword_match = bool(keywords & service.keywords)
        is_essential = service_name in essential_services
        
        if keyword_match or is_essential:
            if service_name not in selected_names:
                selected.append(service)
                selected_names.add(service_name)
    
    # RULE 5: Add scale-specific services
    # WHY: AWS Scalability best practices
    if scale >= ScaleLevel.MEDIUM:
        if "Amazon CloudFront" not in selected_names:
            cf = SERVICE_CATALOG.get("Amazon CloudFront")
            if cf and cf.cost_level <= budget:
                selected.append(cf)
                selected_names.add("Amazon CloudFront")
    
    if scale >= ScaleLevel.LARGE:
        if "Amazon ElastiCache" not in selected_names:
            ec = SERVICE_CATALOG.get("Amazon ElastiCache")
            if ec and ec.cost_level <= budget:
                selected.append(ec)
                selected_names.add("Amazon ElastiCache")
    
    # RULE 6: Add Cognito for apps with users (if any user-related keyword)
    # WHY: Most apps need authentication
    user_keywords = {"user", "login", "auth", "signup", "signin", "authentication"}
    if keywords & user_keywords:
        if "Amazon Cognito" not in selected_names:
            cognito = SERVICE_CATALOG.get("Amazon Cognito")
            if cognito and cognito.cost_level <= budget:
                selected.append(cognito)
                selected_names.add("Amazon Cognito")
    
    # Sort by category for consistent output
    selected.sort(key=lambda s: (s.category, s.name))
    
    return selected


# =============================================================================
# SCORING FORMULAS
# =============================================================================
# 
# All scores are CALCULATED, never hardcoded.
# These formulas are deterministic and explainable.
# =============================================================================

def calculate_feasibility_score(
    services: List[ServiceDefinition],
    keywords: Set[str],
    budget: BudgetLevel,
    scale: ScaleLevel,
    maturity: ProjectMaturity
) -> int:
    """
    Calculate feasibility score from 1-10.
    
    FORMULA: base_score + coverage_bonus + alignment_bonus + free_tier_bonus
    
    DETERMINISTIC: Same inputs always produce same score.
    NO RANDOMNESS: Every component is calculated from rules.
    
    COMPONENTS:
    - Base score: 4 (starting point)
    - Coverage bonus: +0 to +3 based on keyword coverage
    - Alignment bonus: +0 to +2 based on budget-scale-maturity alignment
    - Free tier bonus: +0 to +1 based on percentage of free tier services
    """
    # BASE SCORE: 4/10
    # WHY: Neutral starting point, allows room to go up or down
    score = 4
    
    # COVERAGE BONUS: +0 to +3
    # WHY: More relevant services = more feasible project
    if keywords:
        # Count how many keywords have at least one matching service
        covered_keywords = 0
        for keyword in keywords:
            for service in services:
                if keyword in service.keywords:
                    covered_keywords += 1
                    break
        
        coverage_ratio = covered_keywords / len(keywords)
        coverage_bonus = int(coverage_ratio * 3)  # 0-3 points
        score += coverage_bonus
    
    # ALIGNMENT BONUS: +0 to +2
    # WHY: Aligned requirements = more realistic project
    # Good alignments:
    #   - No Budget + Small scale + Student = realistic
    #   - High Budget + Large scale + Enterprise = realistic
    # Bad alignments:
    #   - No Budget + Large scale = unrealistic
    
    alignment_score = 0
    
    # Budget-Scale alignment
    budget_scale_diff = abs(int(budget) - int(scale))
    if budget_scale_diff == 0:
        alignment_score += 1  # Perfect alignment
    elif budget_scale_diff >= 2:
        alignment_score -= 1  # Misalignment
    
    # Maturity-Scale alignment
    if maturity == ProjectMaturity.STUDENT and scale == ScaleLevel.SMALL:
        alignment_score += 1
    elif maturity == ProjectMaturity.ENTERPRISE and scale >= ScaleLevel.MEDIUM:
        alignment_score += 1
    elif maturity == ProjectMaturity.STUDENT and scale == ScaleLevel.LARGE:
        alignment_score -= 1  # Students shouldn't plan for large scale
    
    score += alignment_score
    
    # FREE TIER BONUS: +0 to +1
    # WHY: More free tier services = easier to start
    if services:
        free_tier_count = sum(1 for s in services if s.free_tier)
        free_tier_ratio = free_tier_count / len(services)
        if free_tier_ratio >= 0.6:
            score += 1
    
    # SERVICE DEPTH BONUS: +0 to +1
    # WHY: Having services across multiple categories = complete architecture
    categories = {s.category for s in services}
    if len(categories) >= 4:
        score += 1
    
    # Ensure score is within bounds
    return max(1, min(10, score))


def calculate_idea_maturity(feasibility_score: int) -> str:
    """
    Derive idea maturity from feasibility score.
    
    DETERMINISTIC MAPPING:
    - 1-6: Beginner (needs more work)
    - 7-8: MVP Ready (good enough for initial launch)
    - 9-10: Scalable (production-ready architecture)
    
    WHY THESE THRESHOLDS:
    - 6 is passing grade, below means gaps in coverage
    - 7-8 covers most use cases, good for MVPs
    - 9-10 indicates comprehensive, well-aligned project
    """
    if feasibility_score <= 6:
        return "Beginner"
    elif feasibility_score <= 8:
        return "MVP Ready"
    else:
        return "Scalable"


def calculate_cost_category(services: List[ServiceDefinition]) -> str:
    """
    Derive cost category from selected services.
    
    DETERMINISTIC: Based on highest cost tier among selected services.
    
    WHY THIS APPROACH:
    - Cost is dominated by most expensive service
    - Gives user realistic expectation
    """
    if not services:
        return "Free"
    
    max_cost = max(s.cost_level for s in services)
    
    if max_cost == CostLevel.FREE:
        return "Free"
    elif max_cost == CostLevel.LOW:
        return "Low"
    elif max_cost == CostLevel.MEDIUM:
        return "Medium"
    else:
        return "High"


def count_free_tier_services(services: List[ServiceDefinition]) -> int:
    """
    Count services with free tier eligibility.
    
    DERIVED FROM CATALOG: Not hardcoded, uses actual service data.
    
    WHY THIS MATTERS:
    - Helps users understand initial costs
    - Informs build vs buy decisions
    """
    return sum(1 for s in services if s.free_tier)


# =============================================================================
# ROADMAP GENERATION
# =============================================================================

def generate_roadmap(
    services: List[ServiceDefinition],
    maturity: ProjectMaturity,
    idea_maturity: str
) -> List[Dict[str, Any]]:
    """
    Generate implementation roadmap.
    
    DETERMINISTIC: Same services always produce same roadmap.
    
    ROADMAP STRUCTURE:
    1. Foundation (IAM, basic setup)
    2. Storage layer
    3. Database layer
    4. Compute layer
    5. API/Networking
    6. Security
    7. AI/ML (if applicable)
    8. Monitoring
    9. Deployment (varies by maturity)
    """
    roadmap: List[Dict[str, Any]] = []
    step = 1
    
    # Group services by category
    by_category: Dict[str, List[str]] = {}
    for service in services:
        if service.category not in by_category:
            by_category[service.category] = []
        by_category[service.category].append(service.name)
    
    # STEP 1: Foundation (always)
    roadmap.append({
        "step": step,
        "title": "AWS Account Setup",
        "description": "Create AWS account, enable MFA, set up IAM users with least privilege",
        "services": ["AWS IAM"] if "Security" in by_category else [],
        "duration": "1-2 days"
    })
    step += 1
    
    # STEP 2: Storage (if applicable)
    if "Storage" in by_category:
        roadmap.append({
            "step": step,
            "title": "Storage Layer",
            "description": "Set up object storage and file systems",
            "services": by_category["Storage"],
            "duration": "1-2 days"
        })
        step += 1
    
    # STEP 3: Database (if applicable)
    if "Database" in by_category:
        roadmap.append({
            "step": step,
            "title": "Database Layer",
            "description": "Configure databases and data stores",
            "services": by_category["Database"],
            "duration": "2-3 days"
        })
        step += 1
    
    # STEP 4: Compute (if applicable)
    if "Compute" in by_category:
        roadmap.append({
            "step": step,
            "title": "Compute Layer",
            "description": "Deploy serverless functions or compute instances",
            "services": by_category["Compute"],
            "duration": "2-4 days"
        })
        step += 1
    
    # STEP 5: Networking (if applicable)
    if "Networking" in by_category:
        roadmap.append({
            "step": step,
            "title": "API & Networking",
            "description": "Set up API endpoints, DNS, and content delivery",
            "services": by_category["Networking"],
            "duration": "1-3 days"
        })
        step += 1
    
    # STEP 6: Security (Cognito, WAF, etc.)
    security_services = [s for s in by_category.get("Security", []) if s != "AWS IAM"]
    if security_services:
        roadmap.append({
            "step": step,
            "title": "Security Implementation",
            "description": "Configure authentication, authorization, and protection",
            "services": security_services,
            "duration": "2-4 days"
        })
        step += 1
    
    # STEP 7: AI/ML (if applicable)
    if "AI/ML" in by_category:
        roadmap.append({
            "step": step,
            "title": "AI/ML Integration",
            "description": "Integrate AI and machine learning services",
            "services": by_category["AI/ML"],
            "duration": "2-5 days"
        })
        step += 1
    
    # STEP 8: Messaging (if applicable)
    if "Messaging" in by_category:
        roadmap.append({
            "step": step,
            "title": "Messaging & Events",
            "description": "Set up queues, notifications, and event handling",
            "services": by_category["Messaging"],
            "duration": "1-2 days"
        })
        step += 1
    
    # STEP 9: Monitoring (if applicable)
    if "Monitoring" in by_category:
        roadmap.append({
            "step": step,
            "title": "Monitoring & Observability",
            "description": "Configure logging, metrics, and alerts",
            "services": by_category["Monitoring"],
            "duration": "1-2 days"
        })
        step += 1
    
    # STEP 10: Deployment (varies by maturity)
    if idea_maturity == "Beginner":
        roadmap.append({
            "step": step,
            "title": "Testing & Deployment",
            "description": "Test locally, deploy manually, gather feedback",
            "services": by_category.get("DevOps", []),
            "duration": "1-2 days"
        })
    elif idea_maturity == "MVP Ready":
        roadmap.append({
            "step": step,
            "title": "CI/CD Pipeline",
            "description": "Set up automated testing and deployment",
            "services": by_category.get("DevOps", []),
            "duration": "2-3 days"
        })
        step += 1
        roadmap.append({
            "step": step,
            "title": "MVP Launch",
            "description": "Deploy to production and gather user feedback",
            "services": [],
            "duration": "1 day"
        })
    else:  # Scalable
        roadmap.append({
            "step": step,
            "title": "Infrastructure as Code",
            "description": "Implement CDK/Terraform for reproducible infrastructure",
            "services": by_category.get("DevOps", []),
            "duration": "3-5 days"
        })
        step += 1
        roadmap.append({
            "step": step,
            "title": "Load Testing",
            "description": "Validate auto-scaling and performance under load",
            "services": [],
            "duration": "2-3 days"
        })
        step += 1
        roadmap.append({
            "step": step,
            "title": "Production Launch",
            "description": "Multi-AZ deployment with monitoring dashboards",
            "services": [],
            "duration": "1-2 days"
        })
    
    return roadmap


# =============================================================================
# MAIN ANALYSIS FUNCTION
# =============================================================================

def analyze_project(
    project_idea: str,
    project_type: str,
    budget: str,
    expected_scale: str
) -> Dict[str, Any]:
    """
    Main analysis function - SINGLE SOURCE OF TRUTH.
    
    This function:
    1. Parses inputs to typed enums (deterministic)
    2. Extracts keywords from project idea (deterministic)
    3. Selects services based on rules (deterministic)
    4. Calculates scores using formulas (deterministic)
    5. Generates roadmap (deterministic)
    
    GUARANTEE: Same inputs ALWAYS produce same outputs.
    NO RANDOMNESS: Every value is calculated from rules.
    NO HARDCODING: Scores and counts derived from data.
    """
    
    # Step 1: Parse inputs to typed values
    budget_level = parse_budget(budget)
    scale_level = parse_scale(expected_scale)
    maturity_level = parse_project_type(project_type)
    
    # Step 2: Extract keywords from project idea
    keywords = extract_keywords(project_idea)
    
    # Step 3: Select services based on rules
    services = select_services(keywords, budget_level, scale_level, maturity_level)
    
    # Step 4: Calculate metrics (ALL DERIVED, NOT HARDCODED)
    total_services = len(services)
    free_tier_count = count_free_tier_services(services)  # DERIVED from catalog
    
    feasibility_score = calculate_feasibility_score(
        services, keywords, budget_level, scale_level, maturity_level
    )  # CALCULATED from formula
    
    idea_maturity = calculate_idea_maturity(feasibility_score)  # DERIVED from score
    cost_category = calculate_cost_category(services)  # DERIVED from services
    
    # Step 5: Generate roadmap
    roadmap = generate_roadmap(services, maturity_level, idea_maturity)
    
    # Step 6: Format services for output
    formatted_services = [
        {
            "name": s.name,
            "category": s.category,
            "description": s.description,
            "freeTier": s.free_tier,
            "freeTierDetails": s.free_tier_details,
            "costLevel": s.cost_level.name.lower(),
            "whyRecommend": s.why_recommend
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
        # Metadata for debugging/transparency
        "_meta": {
            "keywordsDetected": list(keywords),
            "budgetLevel": budget_level.name,
            "scaleLevel": scale_level.name,
            "maturityLevel": maturity_level.name
        }
    }


# =============================================================================
# LAMBDA HANDLER
# =============================================================================

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda entry point.
    
    Endpoint: POST /analyze
    
    This handler:
    1. Parses and validates the request
    2. Calls the deterministic analysis engine
    3. Returns structured JSON response
    
    CORS enabled for S3 frontend hosting.
    """
    
    # CORS headers for S3-hosted frontend
    headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key",
        "Access-Control-Allow-Methods": "POST,OPTIONS",
        "Content-Type": "application/json"
    }
    
    # Handle CORS preflight
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 200, "headers": headers, "body": ""}
    
    try:
        # Parse request body
        body = event.get("body", "{}")
        if isinstance(body, str):
            body = json.loads(body)
        
        # Validate required fields
        required_fields = ["projectIdea", "projectType", "budget", "expectedScale"]
        for field in required_fields:
            if field not in body or not body[field]:
                return {
                    "statusCode": 400,
                    "headers": headers,
                    "body": json.dumps({
                        "error": f"Missing required field: {field}"
                    })
                }
        
        # Validate enum values
        valid_project_types = ["Student Project", "Startup MVP", "Enterprise System"]
        if body["projectType"] not in valid_project_types:
            return {
                "statusCode": 400,
                "headers": headers,
                "body": json.dumps({
                    "error": f"Invalid projectType. Must be one of: {valid_project_types}"
                })
            }
        
        valid_budgets = ["No Budget", "Low", "Medium", "High"]
        if body["budget"] not in valid_budgets:
            return {
                "statusCode": 400,
                "headers": headers,
                "body": json.dumps({
                    "error": f"Invalid budget. Must be one of: {valid_budgets}"
                })
            }
        
        valid_scales = ["Small", "Medium", "Large"]
        if body["expectedScale"] not in valid_scales:
            return {
                "statusCode": 400,
                "headers": headers,
                "body": json.dumps({
                    "error": f"Invalid expectedScale. Must be one of: {valid_scales}"
                })
            }
        
        # Run the deterministic analysis engine
        result = analyze_project(
            project_idea=body["projectIdea"],
            project_type=body["projectType"],
            budget=body["budget"],
            expected_scale=body["expectedScale"]
        )
        
        return {
            "statusCode": 200,
            "headers": headers,
            "body": json.dumps(result)
        }
        
    except json.JSONDecodeError:
        return {
            "statusCode": 400,
            "headers": headers,
            "body": json.dumps({"error": "Invalid JSON in request body"})
        }
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            "statusCode": 500,
            "headers": headers,
            "body": json.dumps({"error": "Internal server error"})
        }


# =============================================================================
# LOCAL TESTING
# =============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("AWS ADVISOR - DETERMINISTIC RULE-BASED ENGINE")
    print("Testing that same inputs produce same outputs...")
    print("=" * 80)
    print()
    
    # Test Case 1: Student Project
    print("TEST 1: Student Project (No Budget, Small Scale)")
    print("-" * 50)
    
    test1 = analyze_project(
        project_idea="A todo app with user login and file attachments",
        project_type="Student Project",
        budget="No Budget",
        expected_scale="Small"
    )
    
    print(f"Services ({test1['totalServices']} total, {test1['freeTierCount']} free tier):")
    for svc in test1['services']:
        ft = "✓" if svc['freeTier'] else "✗"
        print(f"  [{ft}] {svc['name']} - {svc['whyRecommend']}")
    print(f"\nFeasibility: {test1['feasibilityScore']}/10")
    print(f"Maturity: {test1['ideaMaturity']}")
    print(f"Cost Category: {test1['costCategory']}")
    print(f"Keywords detected: {test1['_meta']['keywordsDetected']}")
    print()
    
    # Test Case 2: Startup MVP
    print("TEST 2: Startup MVP (Low Budget, Medium Scale)")
    print("-" * 50)
    
    test2 = analyze_project(
        project_idea="Real-time chat app with AI chatbot, image sharing, and push notifications",
        project_type="Startup MVP",
        budget="Low",
        expected_scale="Medium"
    )
    
    print(f"Services ({test2['totalServices']} total, {test2['freeTierCount']} free tier):")
    for svc in test2['services']:
        ft = "✓" if svc['freeTier'] else "✗"
        print(f"  [{ft}] {svc['name']} ({svc['category']})")
    print(f"\nFeasibility: {test2['feasibilityScore']}/10")
    print(f"Maturity: {test2['ideaMaturity']}")
    print(f"Cost Category: {test2['costCategory']}")
    print()
    
    # Test Case 3: Enterprise
    print("TEST 3: Enterprise System (High Budget, Large Scale)")
    print("-" * 50)
    
    test3 = analyze_project(
        project_idea="E-commerce platform with ML recommendations, analytics dashboard, and real-time inventory",
        project_type="Enterprise System",
        budget="High",
        expected_scale="Large"
    )
    
    print(f"Services ({test3['totalServices']} total, {test3['freeTierCount']} free tier):")
    for svc in test3['services']:
        ft = "✓" if svc['freeTier'] else "✗"
        print(f"  [{ft}] {svc['name']} ({svc['category']})")
    print(f"\nFeasibility: {test3['feasibilityScore']}/10")
    print(f"Maturity: {test3['ideaMaturity']}")
    print(f"Cost Category: {test3['costCategory']}")
    print(f"\nRoadmap ({len(test3['roadmap'])} steps):")
    for step in test3['roadmap'][:5]:
        print(f"  {step['step']}. {step['title']} ({step['duration']})")
    print()
    
    # DETERMINISM TEST: Run same input twice
    print("DETERMINISM TEST: Same input should produce same output")
    print("-" * 50)
    
    test4a = analyze_project(
        project_idea="Simple blog with authentication",
        project_type="Student Project",
        budget="Low",
        expected_scale="Small"
    )
    
    test4b = analyze_project(
        project_idea="Simple blog with authentication",
        project_type="Student Project",
        budget="Low",
        expected_scale="Small"
    )
    
    # Compare results
    identical = (
        test4a['totalServices'] == test4b['totalServices'] and
        test4a['freeTierCount'] == test4b['freeTierCount'] and
        test4a['feasibilityScore'] == test4b['feasibilityScore'] and
        test4a['ideaMaturity'] == test4b['ideaMaturity'] and
        test4a['costCategory'] == test4b['costCategory']
    )
    
    print(f"Run 1: {test4a['totalServices']} services, score {test4a['feasibilityScore']}/10, {test4a['ideaMaturity']}")
    print(f"Run 2: {test4b['totalServices']} services, score {test4b['feasibilityScore']}/10, {test4b['ideaMaturity']}")
    print(f"Results identical: {'✓ YES' if identical else '✗ NO'}")
    print()
    
    print("=" * 80)
    print("All tests completed!")
    print("=" * 80)
