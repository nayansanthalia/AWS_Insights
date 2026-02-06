"""
================================================================================
AWS SERVICE ADVISOR - RULE-BASED DECISION ENGINE
================================================================================

ACADEMIC PROJECT: AI-Powered AWS Service Selection & Cost Optimization Assistant

DESIGN PHILOSOPHY:
This is a DETERMINISTIC, RULE-BASED decision engine (not ML) that uses
explainable logic derived from official AWS documentation and best practices.

RULE ENGINE ARCHITECTURE:
┌─────────────────────────────────────────────────────────────────────────────┐
│                           INPUT PROCESSING                                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ Project Idea │  │ Project Type│  │   Budget    │  │    Scale    │        │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘        │
│         │                │                │                │                │
│         ▼                ▼                ▼                ▼                │
│  ┌─────────────────────────────────────────────────────────────────┐       │
│  │                    RULE ENGINE LAYERS                            │       │
│  │  ┌─────────────────────────────────────────────────────────┐    │       │
│  │  │ Layer 1: KEYWORD EXTRACTION (NLP-lite)                  │    │       │
│  │  │ - Extract features from project description             │    │       │
│  │  └─────────────────────────────────────────────────────────┘    │       │
│  │  ┌─────────────────────────────────────────────────────────┐    │       │
│  │  │ Layer 2: BUDGET RULES (AWS Free Tier + Pricing Model)   │    │       │
│  │  │ - Filter services by cost tier                          │    │       │
│  │  └─────────────────────────────────────────────────────────┘    │       │
│  │  ┌─────────────────────────────────────────────────────────┐    │       │
│  │  │ Layer 3: PROJECT TYPE RULES (AWS Well-Architected)      │    │       │
│  │  │ - Match services to project maturity level              │    │       │
│  │  └─────────────────────────────────────────────────────────┘    │       │
│  │  ┌─────────────────────────────────────────────────────────┐    │       │
│  │  │ Layer 4: SCALE RULES (AWS Scalability Best Practices)   │    │       │
│  │  │ - Add scaling-appropriate services                      │    │       │
│  │  └─────────────────────────────────────────────────────────┘    │       │
│  │  ┌─────────────────────────────────────────────────────────┐    │       │
│  │  │ Layer 5: FEATURE MAPPING (Service Capability Matrix)    │    │       │
│  │  │ - Map detected features to AWS services                 │    │       │
│  │  └─────────────────────────────────────────────────────────┘    │       │
│  └─────────────────────────────────────────────────────────────────┘       │
│                                                                             │
│                           OUTPUT GENERATION                                  │
│  ┌─────────────────────────────────────────────────────────────────┐       │
│  │ Recommendations + Cost Category + Feasibility + Roadmap         │       │
│  └─────────────────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────────────────┘

AWS DOCUMENTATION REFERENCES:
- AWS Free Tier: https://aws.amazon.com/free/
- AWS Well-Architected Framework: https://aws.amazon.com/architecture/well-architected/
- AWS Pricing: https://aws.amazon.com/pricing/
- Serverless on AWS: https://aws.amazon.com/serverless/

Author: AWS Insight Advisor Team
Runtime: Python 3.10
"""

import json
import re
from typing import Dict, List, Any, Tuple, Set
from dataclasses import dataclass
from enum import Enum

# =============================================================================
# ENUMS AND DATA CLASSES
# =============================================================================

class CostTier(Enum):
    """
    Cost tiers based on AWS pricing models.
    
    JUSTIFICATION (AWS Pricing Documentation):
    - FREE: Services with generous free tier (Lambda: 1M requests/month free)
    - LOW: Pay-per-use with minimal base cost ($0-50/month typical)
    - MEDIUM: Managed services with hourly/monthly costs ($50-500/month)
    - HIGH: Enterprise-grade services ($500+/month)
    
    Source: https://aws.amazon.com/pricing/
    """
    FREE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3


class ServiceCategory(Enum):
    """AWS service categories aligned with AWS console organization."""
    COMPUTE = "Compute"
    STORAGE = "Storage"
    DATABASE = "Database"
    NETWORKING = "Networking"
    SECURITY = "Security"
    AI_ML = "AI/ML"
    MESSAGING = "Messaging"
    MONITORING = "Monitoring"
    DEVOPS = "DevOps"
    ANALYTICS = "Analytics"


@dataclass
class AWSService:
    """
    Represents an AWS service with its characteristics.
    
    Attributes are derived from official AWS documentation:
    - name: Official AWS service name
    - category: AWS console category
    - cost_tier: Based on AWS pricing model
    - is_serverless: True if no server management required
    - is_managed: True if AWS handles infrastructure
    - free_tier_eligible: Based on AWS Free Tier page
    - scalability: Service's scaling characteristics
    - description: Brief service description
    - keywords: Features/use cases this service addresses
    - documentation_url: Link to official AWS docs
    """
    name: str
    category: ServiceCategory
    cost_tier: CostTier
    is_serverless: bool
    is_managed: bool
    free_tier_eligible: bool
    scalability: str
    description: str
    keywords: List[str]
    documentation_url: str


# =============================================================================
# AWS SERVICES DATABASE
# =============================================================================
# 
# This database contains AWS services with their characteristics.
# Each service entry is justified by official AWS documentation.
#
# DESIGN PRINCIPLE: Services are categorized by:
# 1. Cost model (serverless pay-per-use vs. provisioned)
# 2. Management level (fully managed vs. self-managed)
# 3. Free tier eligibility
# 4. Scalability characteristics
# =============================================================================

AWS_SERVICES: Dict[str, AWSService] = {
    # =========================================================================
    # COMPUTE SERVICES
    # =========================================================================
    
    "AWS Lambda": AWSService(
        name="AWS Lambda",
        category=ServiceCategory.COMPUTE,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Serverless compute - run code without provisioning servers",
        keywords=["function", "serverless", "api", "backend", "automation", "event", "trigger"],
        documentation_url="https://docs.aws.amazon.com/lambda/"
        # JUSTIFICATION: Lambda offers 1M free requests/month and 400,000 GB-seconds
        # of compute time per month under AWS Free Tier. Pay-per-invocation model
        # means zero cost when not in use - ideal for students and low-budget projects.
        # Source: https://aws.amazon.com/lambda/pricing/
    ),
    
    "Amazon EC2": AWSService(
        name="Amazon EC2",
        category=ServiceCategory.COMPUTE,
        cost_tier=CostTier.MEDIUM,
        is_serverless=False,
        is_managed=False,
        free_tier_eligible=True,  # t2.micro free for 12 months
        scalability="manual/auto-scaling",
        description="Virtual servers with full control over configuration",
        keywords=["server", "vm", "virtual machine", "hosting", "compute", "instance"],
        documentation_url="https://docs.aws.amazon.com/ec2/"
        # JUSTIFICATION: EC2 requires capacity planning and incurs costs even when idle.
        # Free tier includes 750 hours/month of t2.micro for first 12 months only.
        # Better suited for enterprise workloads needing specific configurations.
        # Source: https://aws.amazon.com/ec2/pricing/
    ),
    
    "AWS Fargate": AWSService(
        name="AWS Fargate",
        category=ServiceCategory.COMPUTE,
        cost_tier=CostTier.MEDIUM,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=False,
        scalability="auto-scaling",
        description="Serverless containers - run containers without managing servers",
        keywords=["container", "docker", "kubernetes", "microservice", "ecs", "eks"],
        documentation_url="https://docs.aws.amazon.com/fargate/"
        # JUSTIFICATION: Fargate eliminates server management for containers but
        # charges per vCPU and memory per second. Good for startups needing
        # container orchestration without Kubernetes expertise.
        # Source: https://aws.amazon.com/fargate/pricing/
    ),
    
    # =========================================================================
    # STORAGE SERVICES
    # =========================================================================
    
    "Amazon S3": AWSService(
        name="Amazon S3",
        category=ServiceCategory.STORAGE,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="Object storage with 99.999999999% durability",
        keywords=["storage", "file", "bucket", "static", "hosting", "backup", "image", 
                  "video", "media", "upload", "download", "assets"],
        documentation_url="https://docs.aws.amazon.com/s3/"
        # JUSTIFICATION: S3 Free Tier includes 5GB storage, 20,000 GET requests,
        # 2,000 PUT requests per month. Pay-per-use model with no minimum fees.
        # 11 9's of durability makes it ideal for any project storing files.
        # Source: https://aws.amazon.com/s3/pricing/
    ),
    
    "Amazon EFS": AWSService(
        name="Amazon EFS",
        category=ServiceCategory.STORAGE,
        cost_tier=CostTier.MEDIUM,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,  # 5GB for 12 months
        scalability="auto-scaling",
        description="Elastic file system for shared storage across instances",
        keywords=["shared storage", "file system", "nfs", "mount", "persistent"],
        documentation_url="https://docs.aws.amazon.com/efs/"
        # JUSTIFICATION: EFS provides shared file storage for EC2/ECS but costs
        # more than S3. Use when multiple compute instances need shared filesystem.
        # Source: https://aws.amazon.com/efs/pricing/
    ),
    
    # =========================================================================
    # DATABASE SERVICES
    # =========================================================================
    
    "Amazon DynamoDB": AWSService(
        name="Amazon DynamoDB",
        category=ServiceCategory.DATABASE,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="Serverless NoSQL database with single-digit millisecond latency",
        keywords=["database", "nosql", "dynamodb", "key-value", "table", "fast", 
                  "realtime", "document", "data"],
        documentation_url="https://docs.aws.amazon.com/dynamodb/"
        # JUSTIFICATION: DynamoDB Free Tier includes 25GB storage and 25 read/write
        # capacity units - enough for most student/MVP projects. On-demand pricing
        # means you only pay for actual read/write operations.
        # Source: https://aws.amazon.com/dynamodb/pricing/
    ),
    
    "Amazon RDS": AWSService(
        name="Amazon RDS",
        category=ServiceCategory.DATABASE,
        cost_tier=CostTier.MEDIUM,
        is_serverless=False,
        is_managed=True,
        free_tier_eligible=True,  # db.t2.micro for 12 months
        scalability="vertical/read-replicas",
        description="Managed relational database (MySQL, PostgreSQL, etc.)",
        keywords=["database", "sql", "mysql", "postgres", "relational", "rds", "oracle"],
        documentation_url="https://docs.aws.amazon.com/rds/"
        # JUSTIFICATION: RDS requires provisioned capacity (instance hours) even
        # when idle. Free tier limited to 750 hours/month of db.t2.micro for 12 months.
        # Choose when SQL/relational model is required (e.g., complex queries, joins).
        # Source: https://aws.amazon.com/rds/pricing/
    ),
    
    "Amazon Aurora Serverless": AWSService(
        name="Amazon Aurora Serverless",
        category=ServiceCategory.DATABASE,
        cost_tier=CostTier.MEDIUM,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=False,
        scalability="auto-scaling",
        description="Auto-scaling relational database compatible with MySQL/PostgreSQL",
        keywords=["aurora", "serverless database", "auto-scaling", "mysql", "postgres"],
        documentation_url="https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/"
        # JUSTIFICATION: Aurora Serverless scales automatically and can pause when
        # not in use (v2 scales to 0 ACUs). Good for variable workloads but has
        # higher per-unit cost than provisioned Aurora.
        # Source: https://aws.amazon.com/rds/aurora/pricing/
    ),
    
    "Amazon ElastiCache": AWSService(
        name="Amazon ElastiCache",
        category=ServiceCategory.DATABASE,
        cost_tier=CostTier.MEDIUM,
        is_serverless=False,
        is_managed=True,
        free_tier_eligible=True,  # Limited free tier
        scalability="horizontal",
        description="In-memory caching with Redis or Memcached",
        keywords=["cache", "redis", "memcached", "session", "fast", "memory"],
        documentation_url="https://docs.aws.amazon.com/elasticache/"
        # JUSTIFICATION: ElastiCache reduces database load for read-heavy apps.
        # Recommended for medium/large scale to improve response times.
        # Source: https://aws.amazon.com/elasticache/pricing/
    ),
    
    # =========================================================================
    # NETWORKING & CONTENT DELIVERY
    # =========================================================================
    
    "Amazon API Gateway": AWSService(
        name="Amazon API Gateway",
        category=ServiceCategory.NETWORKING,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="Create, publish, and manage APIs at any scale",
        keywords=["api", "rest", "endpoint", "gateway", "http", "websocket", "graphql"],
        documentation_url="https://docs.aws.amazon.com/apigateway/"
        # JUSTIFICATION: API Gateway Free Tier includes 1M API calls/month for
        # first 12 months. Pairs perfectly with Lambda for serverless APIs.
        # Pay-per-request model ideal for variable traffic.
        # Source: https://aws.amazon.com/api-gateway/pricing/
    ),
    
    "Amazon CloudFront": AWSService(
        name="Amazon CloudFront",
        category=ServiceCategory.NETWORKING,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="global",
        description="Global content delivery network (CDN) with edge locations",
        keywords=["cdn", "content delivery", "edge", "cache", "global", "fast", "streaming"],
        documentation_url="https://docs.aws.amazon.com/cloudfront/"
        # JUSTIFICATION: CloudFront Free Tier includes 1TB data transfer out and
        # 10M HTTP/HTTPS requests per month. Essential for large-scale apps
        # needing global performance. Reduces origin load and latency.
        # Source: https://aws.amazon.com/cloudfront/pricing/
    ),
    
    "Amazon Route 53": AWSService(
        name="Amazon Route 53",
        category=ServiceCategory.NETWORKING,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=False,
        scalability="global",
        description="Scalable DNS and domain registration",
        keywords=["dns", "domain", "route", "url", "website", "routing"],
        documentation_url="https://docs.aws.amazon.com/route53/"
        # JUSTIFICATION: Route 53 costs $0.50/hosted zone/month + $0.40/M queries.
        # Required for custom domains. Consider for production deployments.
        # Source: https://aws.amazon.com/route53/pricing/
    ),
    
    "Elastic Load Balancing": AWSService(
        name="Elastic Load Balancing",
        category=ServiceCategory.NETWORKING,
        cost_tier=CostTier.MEDIUM,
        is_serverless=False,
        is_managed=True,
        free_tier_eligible=True,  # Limited for 12 months
        scalability="auto-scaling",
        description="Distribute traffic across multiple targets",
        keywords=["load balancer", "elb", "alb", "nlb", "traffic", "distribute", "ha"],
        documentation_url="https://docs.aws.amazon.com/elasticloadbalancing/"
        # JUSTIFICATION: ELB incurs hourly charges plus data processing fees.
        # Essential for high-availability enterprise systems with multiple
        # compute instances. Not needed for serverless architectures.
        # Source: https://aws.amazon.com/elasticloadbalancing/pricing/
    ),
    
    # =========================================================================
    # AI/ML SERVICES
    # =========================================================================
    
    "Amazon Bedrock": AWSService(
        name="Amazon Bedrock",
        category=ServiceCategory.AI_ML,
        cost_tier=CostTier.MEDIUM,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=False,
        scalability="auto-scaling",
        description="Access foundation models (Claude, Titan) via API",
        keywords=["ai", "ml", "generative", "llm", "chatbot", "gpt", "claude", "bedrock"],
        documentation_url="https://docs.aws.amazon.com/bedrock/"
        # JUSTIFICATION: Bedrock charges per input/output token. No infrastructure
        # to manage. Ideal for adding AI capabilities without ML expertise.
        # Source: https://aws.amazon.com/bedrock/pricing/
    ),
    
    "Amazon Rekognition": AWSService(
        name="Amazon Rekognition",
        category=ServiceCategory.AI_ML,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Image and video analysis with computer vision",
        keywords=["image", "video", "recognition", "face", "object", "detection", "vision", "photo"],
        documentation_url="https://docs.aws.amazon.com/rekognition/"
        # JUSTIFICATION: Rekognition Free Tier includes 5,000 images/month for
        # first 12 months. Pay-per-image model suits variable workloads.
        # Source: https://aws.amazon.com/rekognition/pricing/
    ),
    
    "Amazon Comprehend": AWSService(
        name="Amazon Comprehend",
        category=ServiceCategory.AI_ML,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Natural language processing for text analysis",
        keywords=["nlp", "text", "sentiment", "language", "analysis", "entities"],
        documentation_url="https://docs.aws.amazon.com/comprehend/"
        # JUSTIFICATION: Comprehend Free Tier includes 50K units of text for
        # first 12 months. Ideal for sentiment analysis, entity extraction.
        # Source: https://aws.amazon.com/comprehend/pricing/
    ),
    
    "Amazon Lex": AWSService(
        name="Amazon Lex",
        category=ServiceCategory.AI_ML,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Build conversational chatbots and voice interfaces",
        keywords=["chatbot", "bot", "conversational", "lex", "voice", "assistant", "alexa"],
        documentation_url="https://docs.aws.amazon.com/lex/"
        # JUSTIFICATION: Lex Free Tier includes 10,000 text requests and 5,000
        # speech requests/month for first year. Ideal for chatbot projects.
        # Source: https://aws.amazon.com/lex/pricing/
    ),
    
    "Amazon Polly": AWSService(
        name="Amazon Polly",
        category=ServiceCategory.AI_ML,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Text-to-speech with lifelike voices",
        keywords=["speech", "voice", "tts", "text-to-speech", "audio", "read"],
        documentation_url="https://docs.aws.amazon.com/polly/"
        # JUSTIFICATION: Polly Free Tier includes 5M characters/month for first
        # 12 months. Pay-per-character model suits variable usage.
        # Source: https://aws.amazon.com/polly/pricing/
    ),
    
    "Amazon Transcribe": AWSService(
        name="Amazon Transcribe",
        category=ServiceCategory.AI_ML,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Automatic speech-to-text transcription",
        keywords=["transcribe", "speech-to-text", "audio", "voice", "subtitles", "captions"],
        documentation_url="https://docs.aws.amazon.com/transcribe/"
        # JUSTIFICATION: Transcribe Free Tier includes 60 minutes/month for first
        # 12 months. Useful for voice-enabled applications, podcasts.
        # Source: https://aws.amazon.com/transcribe/pricing/
    ),
    
    # =========================================================================
    # SECURITY & IDENTITY
    # =========================================================================
    
    "Amazon Cognito": AWSService(
        name="Amazon Cognito",
        category=ServiceCategory.SECURITY,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="User authentication, authorization, and user management",
        keywords=["auth", "login", "user", "authentication", "cognito", "oauth", 
                  "signup", "signin", "password", "social login", "identity"],
        documentation_url="https://docs.aws.amazon.com/cognito/"
        # JUSTIFICATION: Cognito Free Tier includes 50,000 MAUs forever (not just
        # 12 months). Includes social identity federation, MFA, and OAuth.
        # Best choice for any app needing user authentication.
        # Source: https://aws.amazon.com/cognito/pricing/
    ),
    
    "AWS IAM": AWSService(
        name="AWS IAM",
        category=ServiceCategory.SECURITY,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="Identity and access management for AWS resources",
        keywords=["iam", "permission", "role", "policy", "access", "security"],
        documentation_url="https://docs.aws.amazon.com/iam/"
        # JUSTIFICATION: IAM is completely free. It's a foundational service
        # for securing AWS resources. Required for every AWS project.
        # Source: https://aws.amazon.com/iam/
    ),
    
    "AWS Secrets Manager": AWSService(
        name="AWS Secrets Manager",
        category=ServiceCategory.SECURITY,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=False,
        scalability="unlimited",
        description="Securely store and rotate secrets, API keys, credentials",
        keywords=["secret", "credential", "api key", "password", "secure", "rotate"],
        documentation_url="https://docs.aws.amazon.com/secretsmanager/"
        # JUSTIFICATION: Secrets Manager costs $0.40/secret/month. Essential for
        # enterprise systems managing database credentials, API keys.
        # Source: https://aws.amazon.com/secrets-manager/pricing/
    ),
    
    "AWS WAF": AWSService(
        name="AWS WAF",
        category=ServiceCategory.SECURITY,
        cost_tier=CostTier.MEDIUM,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=False,
        scalability="auto-scaling",
        description="Web application firewall for protection against exploits",
        keywords=["waf", "firewall", "security", "protection", "ddos", "attack"],
        documentation_url="https://docs.aws.amazon.com/waf/"
        # JUSTIFICATION: WAF charges per web ACL, rule, and request. Recommended
        # for enterprise systems exposed to internet traffic.
        # Source: https://aws.amazon.com/waf/pricing/
    ),
    
    # =========================================================================
    # MESSAGING & INTEGRATION
    # =========================================================================
    
    "Amazon SNS": AWSService(
        name="Amazon SNS",
        category=ServiceCategory.MESSAGING,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="Pub/sub messaging for notifications and event fanout",
        keywords=["notification", "sns", "push", "alert", "message", "email", "sms", "pubsub"],
        documentation_url="https://docs.aws.amazon.com/sns/"
        # JUSTIFICATION: SNS Free Tier includes 1M publishes, 100K HTTP deliveries,
        # 1,000 email deliveries per month. Ideal for notification systems.
        # Source: https://aws.amazon.com/sns/pricing/
    ),
    
    "Amazon SQS": AWSService(
        name="Amazon SQS",
        category=ServiceCategory.MESSAGING,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="Fully managed message queuing for decoupling services",
        keywords=["queue", "sqs", "message", "async", "decouple", "worker", "job"],
        documentation_url="https://docs.aws.amazon.com/sqs/"
        # JUSTIFICATION: SQS Free Tier includes 1M requests per month forever.
        # Essential for decoupling microservices and handling async workloads.
        # Source: https://aws.amazon.com/sqs/pricing/
    ),
    
    "Amazon EventBridge": AWSService(
        name="Amazon EventBridge",
        category=ServiceCategory.MESSAGING,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="Serverless event bus for event-driven architectures",
        keywords=["event", "eventbridge", "trigger", "schedule", "automation", "cron"],
        documentation_url="https://docs.aws.amazon.com/eventbridge/"
        # JUSTIFICATION: EventBridge has a free tier for AWS service events.
        # Custom events cost $1 per million events. Great for event-driven apps.
        # Source: https://aws.amazon.com/eventbridge/pricing/
    ),
    
    "AWS Step Functions": AWSService(
        name="AWS Step Functions",
        category=ServiceCategory.MESSAGING,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Visual workflow orchestration for distributed applications",
        keywords=["workflow", "step function", "orchestration", "state machine", "saga"],
        documentation_url="https://docs.aws.amazon.com/step-functions/"
        # JUSTIFICATION: Step Functions Free Tier includes 4,000 state transitions
        # per month. Useful for complex workflows spanning multiple services.
        # Source: https://aws.amazon.com/step-functions/pricing/
    ),
    
    # =========================================================================
    # MONITORING & DEVOPS
    # =========================================================================
    
    "Amazon CloudWatch": AWSService(
        name="Amazon CloudWatch",
        category=ServiceCategory.MONITORING,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="unlimited",
        description="Monitoring, logging, and observability for AWS resources",
        keywords=["monitor", "log", "cloudwatch", "alert", "metric", "alarm", "dashboard"],
        documentation_url="https://docs.aws.amazon.com/cloudwatch/"
        # JUSTIFICATION: CloudWatch Free Tier includes 10 custom metrics, 10 alarms,
        # 5GB log data ingestion, 3 dashboards. Essential for any production system.
        # Source: https://aws.amazon.com/cloudwatch/pricing/
    ),
    
    "AWS X-Ray": AWSService(
        name="AWS X-Ray",
        category=ServiceCategory.MONITORING,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Distributed tracing for analyzing and debugging applications",
        keywords=["trace", "debug", "xray", "distributed", "performance"],
        documentation_url="https://docs.aws.amazon.com/xray/"
        # JUSTIFICATION: X-Ray Free Tier includes 100,000 traces recorded and
        # 1M traces retrieved per month. Useful for debugging microservices.
        # Source: https://aws.amazon.com/xray/pricing/
    ),
    
    "AWS Amplify": AWSService(
        name="AWS Amplify",
        category=ServiceCategory.DEVOPS,
        cost_tier=CostTier.FREE,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Full-stack platform for web and mobile app development",
        keywords=["amplify", "frontend", "mobile", "react", "full-stack", "hosting", "cicd"],
        documentation_url="https://docs.aws.amazon.com/amplify/"
        # JUSTIFICATION: Amplify Free Tier includes 1,000 build minutes/month,
        # 5GB hosting storage, 15GB data transfer. Great for frontend hosting.
        # Source: https://aws.amazon.com/amplify/pricing/
    ),
    
    "AWS CodePipeline": AWSService(
        name="AWS CodePipeline",
        category=ServiceCategory.DEVOPS,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=True,
        scalability="auto-scaling",
        description="Continuous integration and delivery pipeline",
        keywords=["ci", "cd", "cicd", "pipeline", "deploy", "automation", "devops"],
        documentation_url="https://docs.aws.amazon.com/codepipeline/"
        # JUSTIFICATION: CodePipeline Free Tier includes 1 active pipeline/month.
        # Additional pipelines cost $1/month. For serious CI/CD needs.
        # Source: https://aws.amazon.com/codepipeline/pricing/
    ),
    
    # =========================================================================
    # ANALYTICS
    # =========================================================================
    
    "Amazon Athena": AWSService(
        name="Amazon Athena",
        category=ServiceCategory.ANALYTICS,
        cost_tier=CostTier.LOW,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=False,
        scalability="auto-scaling",
        description="Serverless SQL queries directly on S3 data",
        keywords=["analytics", "athena", "query", "sql", "data lake", "s3 query"],
        documentation_url="https://docs.aws.amazon.com/athena/"
        # JUSTIFICATION: Athena charges $5 per TB of data scanned. Serverless
        # means no infrastructure. Ideal for ad-hoc analytics on S3 data.
        # Source: https://aws.amazon.com/athena/pricing/
    ),
    
    "Amazon QuickSight": AWSService(
        name="Amazon QuickSight",
        category=ServiceCategory.ANALYTICS,
        cost_tier=CostTier.MEDIUM,
        is_serverless=True,
        is_managed=True,
        free_tier_eligible=False,
        scalability="auto-scaling",
        description="Business intelligence dashboards and visualizations",
        keywords=["dashboard", "visualization", "bi", "report", "chart", "analytics"],
        documentation_url="https://docs.aws.amazon.com/quicksight/"
        # JUSTIFICATION: QuickSight has per-user pricing. Good for enterprise
        # reporting needs. Consider for data-driven business applications.
        # Source: https://aws.amazon.com/quicksight/pricing/
    ),
    
    "Amazon Kinesis": AWSService(
        name="Amazon Kinesis",
        category=ServiceCategory.ANALYTICS,
        cost_tier=CostTier.MEDIUM,
        is_serverless=False,
        is_managed=True,
        free_tier_eligible=False,
        scalability="horizontal",
        description="Real-time data streaming at any scale",
        keywords=["stream", "kinesis", "real-time", "data stream", "iot", "ingestion"],
        documentation_url="https://docs.aws.amazon.com/kinesis/"
        # JUSTIFICATION: Kinesis charges per shard hour. Use for high-throughput
        # real-time data ingestion (IoT, clickstreams, logs).
        # Source: https://aws.amazon.com/kinesis/pricing/
    ),
}


# =============================================================================
# RULE CONFIGURATION
# =============================================================================

# Budget to maximum cost tier mapping
# RULE: Higher budgets can access more expensive service tiers
BUDGET_TO_MAX_TIER: Dict[str, CostTier] = {
    "No Budget": CostTier.FREE,      # Only free tier services
    "Low": CostTier.LOW,             # Free + low cost services
    "Medium": CostTier.MEDIUM,       # Up to medium cost services
    "High": CostTier.HIGH,           # All services available
}

# Project type configurations
# RULE: Different project types have different priorities
PROJECT_TYPE_RULES = {
    "Student Project": {
        "priority": ["serverless", "free_tier", "learning"],
        "max_services": 5,
        "require_serverless": True,
        "description": "Focus on learning with minimal cost using free tier services",
        # AWS WELL-ARCHITECTED: Cost Optimization Pillar
        # Students should use pay-per-use to minimize costs during learning
    },
    "Startup MVP": {
        "priority": ["managed", "fast_iteration", "scalable"],
        "max_services": 8,
        "require_serverless": False,
        "description": "Managed services for faster development and iteration",
        # AWS WELL-ARCHITECTED: Operational Excellence Pillar
        # Startups should focus on managed services to reduce operational burden
    },
    "Enterprise System": {
        "priority": ["scalable", "reliable", "secure", "observable"],
        "max_services": 12,
        "require_serverless": False,
        "description": "Production-grade with high availability and monitoring",
        # AWS WELL-ARCHITECTED: All Five Pillars
        # Enterprise needs comprehensive coverage of all pillars
    },
}

# Scale configurations
# RULE: Scale determines additional infrastructure needs
SCALE_RULES = {
    "Small": {
        "add_cdn": False,
        "add_caching": False,
        "add_load_balancer": False,
        "add_monitoring": True,
        "description": "Minimal infrastructure for < 1,000 users",
    },
    "Medium": {
        "add_cdn": True,
        "add_caching": False,
        "add_load_balancer": False,
        "add_monitoring": True,
        "description": "CDN for better performance at 1,000-100,000 users",
    },
    "Large": {
        "add_cdn": True,
        "add_caching": True,
        "add_load_balancer": True,
        "add_monitoring": True,
        "description": "Full scaling infrastructure for 100,000+ users",
    },
}

# Feature keyword to service mapping
# RULE: Map detected features to appropriate AWS services
FEATURE_TO_SERVICES: Dict[str, List[str]] = {
    # Authentication & Users
    "authentication": ["Amazon Cognito"],
    "login": ["Amazon Cognito"],
    "signup": ["Amazon Cognito"],
    "user": ["Amazon Cognito"],
    "auth": ["Amazon Cognito"],
    "oauth": ["Amazon Cognito"],
    
    # File Storage
    "file": ["Amazon S3"],
    "upload": ["Amazon S3"],
    "image": ["Amazon S3", "Amazon Rekognition"],
    "video": ["Amazon S3", "Amazon Rekognition"],
    "storage": ["Amazon S3"],
    "media": ["Amazon S3", "Amazon CloudFront"],
    
    # Database
    "database": ["Amazon DynamoDB"],
    "data": ["Amazon DynamoDB"],
    "store": ["Amazon DynamoDB"],
    "nosql": ["Amazon DynamoDB"],
    "sql": ["Amazon RDS"],
    "relational": ["Amazon RDS"],
    
    # API & Backend
    "api": ["Amazon API Gateway", "AWS Lambda"],
    "backend": ["AWS Lambda", "Amazon API Gateway"],
    "serverless": ["AWS Lambda", "Amazon API Gateway", "Amazon DynamoDB"],
    "rest": ["Amazon API Gateway"],
    
    # AI/ML
    "ai": ["Amazon Bedrock"],
    "machine learning": ["Amazon Bedrock"],
    "ml": ["Amazon Bedrock"],
    "chatbot": ["Amazon Lex", "Amazon Bedrock"],
    "bot": ["Amazon Lex"],
    "nlp": ["Amazon Comprehend"],
    "sentiment": ["Amazon Comprehend"],
    "voice": ["Amazon Polly", "Amazon Transcribe"],
    "speech": ["Amazon Polly", "Amazon Transcribe"],
    "face": ["Amazon Rekognition"],
    "recognition": ["Amazon Rekognition"],
    
    # Messaging
    "notification": ["Amazon SNS"],
    "email": ["Amazon SNS"],
    "sms": ["Amazon SNS"],
    "push": ["Amazon SNS"],
    "queue": ["Amazon SQS"],
    "message": ["Amazon SQS", "Amazon SNS"],
    "async": ["Amazon SQS"],
    "event": ["Amazon EventBridge"],
    
    # Real-time
    "realtime": ["Amazon DynamoDB", "Amazon API Gateway"],
    "real-time": ["Amazon DynamoDB", "Amazon API Gateway"],
    "websocket": ["Amazon API Gateway"],
    "chat": ["Amazon API Gateway", "Amazon DynamoDB", "Amazon Lex"],
    "stream": ["Amazon Kinesis"],
    
    # Frontend & Mobile
    "frontend": ["AWS Amplify", "Amazon S3", "Amazon CloudFront"],
    "mobile": ["AWS Amplify", "Amazon Cognito"],
    "web": ["AWS Amplify", "Amazon S3", "Amazon CloudFront"],
    "hosting": ["AWS Amplify", "Amazon S3"],
    "react": ["AWS Amplify"],
    
    # DevOps
    "cicd": ["AWS CodePipeline"],
    "deploy": ["AWS CodePipeline", "AWS Amplify"],
    "pipeline": ["AWS CodePipeline"],
    
    # Analytics
    "analytics": ["Amazon Athena", "Amazon QuickSight"],
    "dashboard": ["Amazon QuickSight", "Amazon CloudWatch"],
    "report": ["Amazon QuickSight"],
    "iot": ["Amazon Kinesis", "Amazon DynamoDB"],
}


# =============================================================================
# RULE ENGINE IMPLEMENTATION
# =============================================================================

class RuleEngine:
    """
    Rule-based decision engine for AWS service recommendations.
    
    This engine uses deterministic rules based on:
    1. AWS Free Tier eligibility
    2. AWS Pricing models (pay-per-use vs provisioned)
    3. AWS Well-Architected Framework principles
    4. Service scalability characteristics
    
    The rules are explainable and can be audited for academic evaluation.
    """
    
    def __init__(self):
        self.services = AWS_SERVICES
        self.applied_rules: List[str] = []
    
    def analyze(
        self,
        project_idea: str,
        project_type: str,
        budget: str,
        scale: str
    ) -> Dict[str, Any]:
        """
        Main analysis method that applies all rule layers.
        
        Args:
            project_idea: User's project description
            project_type: Student Project / Startup MVP / Enterprise System
            budget: No Budget / Low / Medium / High
            scale: Small / Medium / Large
            
        Returns:
            Complete analysis result with recommendations and justifications
        """
        self.applied_rules = []
        
        # Layer 1: Extract features from project idea
        features = self._extract_features(project_idea)
        self.applied_rules.append(
            f"LAYER 1 - Feature Extraction: Found {len(features)} features: {', '.join(list(features)[:5])}..."
        )
        
        # Layer 2: Apply budget rules (filter by cost tier)
        budget_filtered = self._apply_budget_rules(budget)
        self.applied_rules.append(
            f"LAYER 2 - Budget Rules: Filtered to {len(budget_filtered)} services within {budget} budget"
        )
        
        # Layer 3: Apply project type rules
        type_filtered = self._apply_project_type_rules(budget_filtered, project_type)
        self.applied_rules.append(
            f"LAYER 3 - Project Type Rules: Refined to {len(type_filtered)} services for {project_type}"
        )
        
        # Layer 4: Apply scale rules (add scaling services)
        scale_adjusted = self._apply_scale_rules(type_filtered, scale)
        self.applied_rules.append(
            f"LAYER 4 - Scale Rules: Adjusted for {scale} scale, now {len(scale_adjusted)} services"
        )
        
        # Layer 5: Map features to services
        feature_matched = self._apply_feature_rules(scale_adjusted, features)
        self.applied_rules.append(
            f"LAYER 5 - Feature Mapping: Matched features to {len(feature_matched)} specific services"
        )
        
        # Add essential services
        final_services = self._add_essential_services(feature_matched, project_type)
        self.applied_rules.append(
            f"FINAL: Added essential services, total {len(final_services)} services"
        )
        
        # Calculate scores and generate outputs
        feasibility = self._calculate_feasibility(final_services, features, budget, scale)
        idea_rating = self._calculate_idea_rating(final_services, project_type, features)
        cost_category = self._determine_cost_category(final_services, budget)
        roadmap = self._generate_roadmap(final_services, project_type, idea_rating)
        justification = self._generate_justification(project_type, budget, scale, features)
        
        return {
            "recommendedServices": self._format_services(final_services, features),
            "costCategory": cost_category,
            "feasibilityScore": feasibility,
            "ideaRating": idea_rating,
            "roadmap": roadmap,
            "justification": justification,
            "rulesApplied": self.applied_rules,
            "summary": {
                "totalServices": len(final_services),
                "categories": list({s.category.value for s in final_services}),
                "projectType": project_type,
                "scale": scale,
                "featuresDetected": list(features)[:10]
            }
        }
    
    def _extract_features(self, project_idea: str) -> Set[str]:
        """
        Layer 1: Extract features from project description.
        
        Uses keyword matching to identify features mentioned in the project idea.
        This is a simplified NLP approach suitable for academic demonstration.
        """
        text = project_idea.lower()
        # Remove special characters
        text = re.sub(r'[^a-z0-9\s]', ' ', text)
        words = set(text.split())
        
        features = set()
        for keyword in FEATURE_TO_SERVICES.keys():
            if keyword in words or keyword in text:
                features.add(keyword)
        
        # Also check for multi-word features
        for feature in ["real-time", "machine learning", "text-to-speech"]:
            if feature in text:
                features.add(feature)
        
        return features
    
    def _apply_budget_rules(self, budget: str) -> List[AWSService]:
        """
        Layer 2: Filter services based on budget constraints.
        
        RULE JUSTIFICATION (AWS Pricing Best Practices):
        - No Budget: Only services with AWS Free Tier (Lambda, DynamoDB, S3, etc.)
        - Low Budget: Pay-per-use services with minimal fixed costs
        - Medium Budget: Includes managed services with hourly/monthly costs
        - High Budget: All services including enterprise-grade options
        
        Source: AWS Free Tier - https://aws.amazon.com/free/
        """
        max_tier = BUDGET_TO_MAX_TIER.get(budget, CostTier.MEDIUM)
        
        filtered = []
        for service in self.services.values():
            if service.cost_tier.value <= max_tier.value:
                filtered.append(service)
        
        return filtered
    
    def _apply_project_type_rules(
        self,
        services: List[AWSService],
        project_type: str
    ) -> List[AWSService]:
        """
        Layer 3: Filter/prioritize based on project type.
        
        RULE JUSTIFICATION (AWS Well-Architected Framework):
        
        Student Project:
        - Cost Optimization Pillar: Use serverless for pay-per-use
        - Operational Excellence: Managed services reduce learning curve
        
        Startup MVP:
        - Operational Excellence: Focus on managed services
        - Performance Efficiency: Quick iteration over optimization
        
        Enterprise System:
        - All Five Pillars: Comprehensive architecture
        - Reliability: High availability and disaster recovery
        - Security: Defense in depth
        
        Source: https://aws.amazon.com/architecture/well-architected/
        """
        config = PROJECT_TYPE_RULES.get(project_type, PROJECT_TYPE_RULES["Startup MVP"])
        
        if config["require_serverless"]:
            # Students: Prefer serverless for cost efficiency
            services = [s for s in services if s.is_serverless]
        
        # Sort by priority (serverless/managed first for students/startups)
        def priority_score(service: AWSService) -> int:
            score = 0
            if "serverless" in config["priority"] and service.is_serverless:
                score += 10
            if "managed" in config["priority"] and service.is_managed:
                score += 5
            if "free_tier" in config["priority"] and service.free_tier_eligible:
                score += 8
            return score
        
        services.sort(key=priority_score, reverse=True)
        return services
    
    def _apply_scale_rules(
        self,
        services: List[AWSService],
        scale: str
    ) -> List[AWSService]:
        """
        Layer 4: Add services based on scale requirements.
        
        RULE JUSTIFICATION (AWS Scalability Best Practices):
        
        Small Scale (< 1,000 users):
        - Basic monitoring only
        - No CDN or caching needed
        
        Medium Scale (1,000 - 100,000 users):
        - Add CloudFront for global performance
        - Reduces origin load and improves latency
        
        Large Scale (100,000+ users):
        - Full CDN with edge caching
        - ElastiCache for database load reduction
        - Load balancing for high availability
        
        Source: https://aws.amazon.com/architecture/
        """
        config = SCALE_RULES.get(scale, SCALE_RULES["Small"])
        service_names = {s.name for s in services}
        
        # Add CDN for medium/large scale
        if config["add_cdn"] and "Amazon CloudFront" not in service_names:
            if "Amazon CloudFront" in self.services:
                services.append(self.services["Amazon CloudFront"])
        
        # Add caching for large scale
        if config["add_caching"] and "Amazon ElastiCache" not in service_names:
            if "Amazon ElastiCache" in self.services:
                services.append(self.services["Amazon ElastiCache"])
        
        # Add load balancer for large scale (if using EC2)
        if config["add_load_balancer"]:
            has_ec2 = any(s.name == "Amazon EC2" for s in services)
            if has_ec2 and "Elastic Load Balancing" not in service_names:
                if "Elastic Load Balancing" in self.services:
                    services.append(self.services["Elastic Load Balancing"])
        
        return services
    
    def _apply_feature_rules(
        self,
        services: List[AWSService],
        features: Set[str]
    ) -> List[AWSService]:
        """
        Layer 5: Map detected features to specific AWS services.
        
        RULE JUSTIFICATION (AWS Service Capabilities):
        Each AWS service is designed for specific use cases:
        
        - Authentication → Cognito (purpose-built for user management)
        - File Storage → S3 (industry standard for object storage)
        - Chatbot → Lex (built on Alexa technology)
        - Notifications → SNS (pub/sub at scale)
        
        Source: AWS Service documentation
        """
        service_set = {s.name for s in services}
        
        for feature in features:
            if feature in FEATURE_TO_SERVICES:
                for service_name in FEATURE_TO_SERVICES[feature]:
                    if service_name not in service_set and service_name in self.services:
                        service = self.services[service_name]
                        # Check if this service is within budget constraints
                        if service in services or service.cost_tier.value <= CostTier.LOW.value:
                            services.append(service)
                            service_set.add(service_name)
        
        return services
    
    def _add_essential_services(
        self,
        services: List[AWSService],
        project_type: str
    ) -> List[AWSService]:
        """
        Add essential services that every project needs.
        
        RULE JUSTIFICATION:
        - IAM: Required for all AWS projects (security foundation)
        - CloudWatch: Essential for monitoring and debugging
        - Cognito: Required for any app with users (except static sites)
        """
        essential = ["AWS IAM", "Amazon CloudWatch"]
        
        if project_type in ["Startup MVP", "Enterprise System"]:
            essential.append("Amazon Cognito")
        
        service_set = {s.name for s in services}
        
        for name in essential:
            if name not in service_set and name in self.services:
                services.append(self.services[name])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_services = []
        for s in services:
            if s.name not in seen:
                seen.add(s.name)
                unique_services.append(s)
        
        return unique_services
    
    def _calculate_feasibility(
        self,
        services: List[AWSService],
        features: Set[str],
        budget: str,
        scale: str
    ) -> int:
        """
        Calculate feasibility score (1-10).
        
        Factors:
        - Service coverage for detected features
        - Budget-scale alignment
        - Free tier availability
        """
        score = 5  # Base score
        
        # More features covered = higher feasibility
        covered_features = 0
        for feature in features:
            if feature in FEATURE_TO_SERVICES:
                service_names = {s.name for s in services}
                if any(svc in service_names for svc in FEATURE_TO_SERVICES[feature]):
                    covered_features += 1
        
        if features:
            coverage_ratio = covered_features / len(features)
            score += int(coverage_ratio * 3)
        
        # Budget-scale alignment
        alignment_matrix = {
            ("No Budget", "Small"): 2,
            ("No Budget", "Medium"): 0,
            ("No Budget", "Large"): -2,
            ("Low", "Small"): 2,
            ("Low", "Medium"): 1,
            ("Low", "Large"): -1,
            ("Medium", "Medium"): 2,
            ("Medium", "Large"): 1,
            ("High", "Large"): 2,
        }
        score += alignment_matrix.get((budget, scale), 0)
        
        # Bonus for serverless (easier to implement)
        serverless_count = sum(1 for s in services if s.is_serverless)
        if serverless_count >= 3:
            score += 1
        
        return max(1, min(10, score))
    
    def _calculate_idea_rating(
        self,
        services: List[AWSService],
        project_type: str,
        features: Set[str]
    ) -> str:
        """
        Determine idea maturity rating.
        
        Beginner: Simple project with basic services
        MVP Ready: Good service coverage for core features
        Scalable: Enterprise-grade with full service suite
        """
        categories = {s.category for s in services}
        
        if project_type == "Enterprise System" or len(categories) >= 5:
            return "Scalable"
        elif project_type == "Startup MVP" or len(features) >= 5:
            return "MVP Ready"
        else:
            return "Beginner"
    
    def _determine_cost_category(
        self,
        services: List[AWSService],
        budget: str
    ) -> str:
        """
        Determine overall cost category.
        
        Based on highest cost tier among selected services,
        adjusted for budget constraints.
        """
        if budget == "No Budget":
            return "Free"
        
        max_tier = max(s.cost_tier.value for s in services)
        
        if max_tier == CostTier.FREE.value:
            return "Free"
        elif max_tier == CostTier.LOW.value:
            return "Low"
        elif max_tier == CostTier.MEDIUM.value:
            return "Medium"
        else:
            return "High"
    
    def _generate_roadmap(
        self,
        services: List[AWSService],
        project_type: str,
        idea_rating: str
    ) -> List[str]:
        """
        Generate implementation roadmap.
        
        Follows AWS best practices for project setup:
        1. Account & IAM setup
        2. Core infrastructure (storage, database)
        3. Compute layer
        4. API/Networking
        5. Security
        6. Monitoring
        7. Deployment
        """
        roadmap = []
        
        # Phase 1: Setup
        roadmap.append("Phase 1: Set up AWS account with IAM best practices (MFA, least privilege)")
        
        # Phase 2: Core Infrastructure
        storage = [s.name for s in services if s.category == ServiceCategory.STORAGE]
        database = [s.name for s in services if s.category == ServiceCategory.DATABASE]
        
        if storage:
            roadmap.append(f"Phase 2: Configure storage layer - {', '.join(storage)}")
        if database:
            roadmap.append(f"Phase 3: Set up database - {', '.join(database)}")
        
        # Phase 3: Compute
        compute = [s.name for s in services if s.category == ServiceCategory.COMPUTE]
        if compute:
            roadmap.append(f"Phase 4: Deploy compute resources - {', '.join(compute)}")
        
        # Phase 4: Networking/API
        networking = [s.name for s in services if s.category == ServiceCategory.NETWORKING]
        if networking:
            roadmap.append(f"Phase 5: Configure API/networking - {', '.join(networking)}")
        
        # Phase 5: Security
        security = [s.name for s in services if s.category == ServiceCategory.SECURITY]
        if security:
            roadmap.append(f"Phase 6: Implement security - {', '.join(security)}")
        
        # Phase 6: AI/ML (if applicable)
        ai_ml = [s.name for s in services if s.category == ServiceCategory.AI_ML]
        if ai_ml:
            roadmap.append(f"Phase 7: Integrate AI/ML services - {', '.join(ai_ml)}")
        
        # Phase 7: Monitoring
        monitoring = [s.name for s in services if s.category == ServiceCategory.MONITORING]
        if monitoring:
            roadmap.append(f"Phase 8: Set up monitoring - {', '.join(monitoring)}")
        
        # Final phases based on project type
        if idea_rating == "Beginner":
            roadmap.append("Phase 9: Test locally and deploy to AWS")
            roadmap.append("Phase 10: Document architecture and gather feedback")
        elif idea_rating == "MVP Ready":
            roadmap.append("Phase 9: Implement CI/CD pipeline")
            roadmap.append("Phase 10: Deploy to staging, conduct user testing")
            roadmap.append("Phase 11: Launch MVP and iterate based on feedback")
        else:
            roadmap.append("Phase 9: Implement Infrastructure as Code (CDK/Terraform)")
            roadmap.append("Phase 10: Set up multi-AZ/multi-region for high availability")
            roadmap.append("Phase 11: Implement auto-scaling and load testing")
            roadmap.append("Phase 12: Establish monitoring dashboards and alerting")
        
        return roadmap
    
    def _generate_justification(
        self,
        project_type: str,
        budget: str,
        scale: str,
        features: Set[str]
    ) -> str:
        """
        Generate human-readable justification for recommendations.
        """
        parts = []
        
        # Budget justification
        if budget == "No Budget":
            parts.append(
                "Services selected from AWS Free Tier to minimize costs. "
                "Serverless options (Lambda, DynamoDB, S3) provide pay-per-use pricing "
                "with no charges when not in use."
            )
        elif budget == "Low":
            parts.append(
                "Low-cost services prioritized using AWS pay-per-use pricing models. "
                "Focus on serverless and managed services to avoid fixed infrastructure costs."
            )
        else:
            parts.append(
                f"{budget} budget allows for managed and enterprise-grade services "
                "with better performance and scalability guarantees."
            )
        
        # Project type justification
        type_desc = PROJECT_TYPE_RULES.get(project_type, {}).get("description", "")
        if type_desc:
            parts.append(type_desc)
        
        # Scale justification
        scale_desc = SCALE_RULES.get(scale, {}).get("description", "")
        if scale_desc:
            parts.append(scale_desc)
        
        # Feature coverage
        if features:
            parts.append(
                f"Detected {len(features)} features in project description. "
                f"Services mapped to cover: {', '.join(list(features)[:5])}."
            )
        
        return " ".join(parts)
    
    def _format_services(
        self,
        services: List[AWSService],
        features: Set[str]
    ) -> List[Dict[str, Any]]:
        """Format services for API response."""
        formatted = []
        
        for service in services:
            # Find why this service was recommended
            reasons = []
            for feature in features:
                if feature in FEATURE_TO_SERVICES:
                    if service.name in FEATURE_TO_SERVICES[feature]:
                        reasons.append(feature)
            
            formatted.append({
                "name": service.name,
                "category": service.category.value,
                "description": service.description,
                "reason": ", ".join(reasons) if reasons else "Infrastructure requirement",
                "costTier": service.cost_tier.name.lower(),
                "isServerless": service.is_serverless,
                "freeTierEligible": service.free_tier_eligible,
                "documentationUrl": service.documentation_url
            })
        
        return formatted


# =============================================================================
# LAMBDA HANDLER
# =============================================================================

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler for the Rule-Based Decision Engine.
    
    Endpoint: POST /analyze
    
    This handler:
    1. Validates input
    2. Runs the rule engine
    3. Returns structured recommendations with justifications
    """
    
    # CORS headers
    headers = {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Methods": "POST,OPTIONS",
        "Content-Type": "application/json"
    }
    
    # Handle preflight
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 200, "headers": headers, "body": ""}
    
    try:
        # Parse body
        body = event.get("body", "{}")
        if isinstance(body, str):
            body = json.loads(body)
        
        # Validate required fields
        required = ["projectIdea", "projectType", "budget", "expectedScale"]
        for field in required:
            if field not in body or not body[field]:
                return {
                    "statusCode": 400,
                    "headers": headers,
                    "body": json.dumps({"error": f"Missing required field: {field}"})
                }
        
        # Validate enum values
        valid_types = ["Student Project", "Startup MVP", "Enterprise System"]
        if body["projectType"] not in valid_types:
            return {
                "statusCode": 400,
                "headers": headers,
                "body": json.dumps({"error": f"Invalid projectType. Must be one of: {valid_types}"})
            }
        
        valid_budgets = ["No Budget", "Low", "Medium", "High"]
        if body["budget"] not in valid_budgets:
            return {
                "statusCode": 400,
                "headers": headers,
                "body": json.dumps({"error": f"Invalid budget. Must be one of: {valid_budgets}"})
            }
        
        valid_scales = ["Small", "Medium", "Large"]
        if body["expectedScale"] not in valid_scales:
            return {
                "statusCode": 400,
                "headers": headers,
                "body": json.dumps({"error": f"Invalid expectedScale. Must be one of: {valid_scales}"})
            }
        
        # Run the rule engine
        engine = RuleEngine()
        result = engine.analyze(
            project_idea=body["projectIdea"],
            project_type=body["projectType"],
            budget=body["budget"],
            scale=body["expectedScale"]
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
    print("AWS SERVICE ADVISOR - RULE-BASED DECISION ENGINE")
    print("=" * 80)
    print()
    
    # Test case 1: Student Project
    print("TEST 1: Student Project with No Budget")
    print("-" * 40)
    
    test_event_1 = {
        "httpMethod": "POST",
        "body": json.dumps({
            "projectIdea": "A simple todo app with user login and file attachments",
            "projectType": "Student Project",
            "budget": "No Budget",
            "expectedScale": "Small"
        })
    }
    
    response_1 = lambda_handler(test_event_1, None)
    result_1 = json.loads(response_1["body"])
    
    print(f"Services: {[s['name'] for s in result_1['recommendedServices']]}")
    print(f"Cost Category: {result_1['costCategory']}")
    print(f"Feasibility: {result_1['feasibilityScore']}/10")
    print(f"Rating: {result_1['ideaRating']}")
    print(f"\nJustification: {result_1['justification']}")
    print()
    
    # Test case 2: Startup MVP
    print("TEST 2: Startup MVP with AI Features")
    print("-" * 40)
    
    test_event_2 = {
        "httpMethod": "POST",
        "body": json.dumps({
            "projectIdea": "A real-time chat app with AI chatbot, image sharing, and push notifications",
            "projectType": "Startup MVP",
            "budget": "Low",
            "expectedScale": "Medium"
        })
    }
    
    response_2 = lambda_handler(test_event_2, None)
    result_2 = json.loads(response_2["body"])
    
    print(f"Services: {[s['name'] for s in result_2['recommendedServices']]}")
    print(f"Cost Category: {result_2['costCategory']}")
    print(f"Feasibility: {result_2['feasibilityScore']}/10")
    print(f"Rating: {result_2['ideaRating']}")
    print(f"\nRoadmap:")
    for step in result_2["roadmap"][:5]:
        print(f"  - {step}")
    print()
    
    # Test case 3: Enterprise System
    print("TEST 3: Enterprise System at Large Scale")
    print("-" * 40)
    
    test_event_3 = {
        "httpMethod": "POST",
        "body": json.dumps({
            "projectIdea": "Enterprise e-commerce platform with machine learning recommendations, real-time analytics, user authentication, and multi-region deployment",
            "projectType": "Enterprise System",
            "budget": "High",
            "expectedScale": "Large"
        })
    }
    
    response_3 = lambda_handler(test_event_3, None)
    result_3 = json.loads(response_3["body"])
    
    print(f"Services ({len(result_3['recommendedServices'])} total):")
    for svc in result_3['recommendedServices']:
        print(f"  - {svc['name']} ({svc['category']}): {svc['reason']}")
    print(f"\nCost Category: {result_3['costCategory']}")
    print(f"Feasibility: {result_3['feasibilityScore']}/10")
    print(f"Rating: {result_3['ideaRating']}")
    print()
    
    print("=" * 80)
    print("All tests completed successfully!")
    print("=" * 80)
