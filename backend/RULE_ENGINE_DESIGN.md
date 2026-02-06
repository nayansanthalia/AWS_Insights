# Rule-Based Decision Engine - Design Document

## Academic Project: AI-Powered AWS Service Selection & Cost Optimization Assistant

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Architecture Overview](#architecture-overview)
3. [Rule Engine Design](#rule-engine-design)
4. [Rule Justifications with AWS Documentation](#rule-justifications)
5. [Decision Flow](#decision-flow)
6. [Code Structure](#code-structure)
7. [Testing & Validation](#testing)
8. [References](#references)

---

## 1. Executive Summary <a name="executive-summary"></a>

This document describes a **deterministic, rule-based decision engine** for recommending AWS services based on project requirements. Unlike machine learning approaches, this engine uses **explainable, auditable rules** derived from official AWS documentation and best practices.

### Key Characteristics

| Aspect | Description |
|--------|-------------|
| **Type** | Rule-based expert system |
| **Approach** | Deterministic (same input → same output) |
| **Explainability** | Every recommendation has a traceable justification |
| **Basis** | AWS official documentation and pricing |

### Why Rule-Based (Not ML)?

1. **Explainability**: Academic projects require justifiable decisions
2. **Consistency**: Same inputs always produce same outputs
3. **Auditability**: Every rule can be traced to AWS documentation
4. **Simplicity**: No training data or model maintenance required
5. **Transparency**: Logic is readable and understandable

---

## 2. Architecture Overview <a name="architecture-overview"></a>

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND (React)                                │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ Project Idea │  │ Project Type│  │   Budget    │  │    Scale    │        │
│  │   (text)     │  │  (enum)     │  │   (enum)    │  │   (enum)    │        │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘        │
└─────────┼────────────────┼────────────────┼────────────────┼────────────────┘
          │                │                │                │
          ▼                ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           API GATEWAY (POST /analyze)                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         AWS LAMBDA (Python 3.10)                             │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │                        RULE ENGINE LAYERS                               │ │
│  │                                                                         │ │
│  │  ┌─────────────────────────────────────────────────────────────────┐   │ │
│  │  │ LAYER 1: Feature Extraction                                      │   │ │
│  │  │ Input: Project Idea (text)                                       │   │ │
│  │  │ Output: Set of detected features (auth, storage, chatbot, etc.)  │   │ │
│  │  └─────────────────────────────────────────────────────────────────┘   │ │
│  │                              ▼                                          │ │
│  │  ┌─────────────────────────────────────────────────────────────────┐   │ │
│  │  │ LAYER 2: Budget Rules                                            │   │ │
│  │  │ Input: Budget level                                              │   │ │
│  │  │ Output: Services filtered by cost tier                           │   │ │
│  │  └─────────────────────────────────────────────────────────────────┘   │ │
│  │                              ▼                                          │ │
│  │  ┌─────────────────────────────────────────────────────────────────┐   │ │
│  │  │ LAYER 3: Project Type Rules                                      │   │ │
│  │  │ Input: Project type (Student/Startup/Enterprise)                 │   │ │
│  │  │ Output: Services prioritized by project needs                    │   │ │
│  │  └─────────────────────────────────────────────────────────────────┘   │ │
│  │                              ▼                                          │ │
│  │  ┌─────────────────────────────────────────────────────────────────┐   │ │
│  │  │ LAYER 4: Scale Rules                                             │   │ │
│  │  │ Input: Expected scale (Small/Medium/Large)                       │   │ │
│  │  │ Output: Additional scaling services added                        │   │ │
│  │  └─────────────────────────────────────────────────────────────────┘   │ │
│  │                              ▼                                          │ │
│  │  ┌─────────────────────────────────────────────────────────────────┐   │ │
│  │  │ LAYER 5: Feature Mapping                                         │   │ │
│  │  │ Input: Detected features                                         │   │ │
│  │  │ Output: Specific AWS services for each feature                   │   │ │
│  │  └─────────────────────────────────────────────────────────────────┘   │ │
│  │                                                                         │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                      │                                       │
│                                      ▼                                       │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │                        OUTPUT GENERATION                                │ │
│  │  • Recommended Services (with reasons)                                  │ │
│  │  • Cost Category (Free/Low/Medium/High)                                 │ │
│  │  • Feasibility Score (1-10)                                             │ │
│  │  • Idea Rating (Beginner/MVP Ready/Scalable)                            │ │
│  │  • Implementation Roadmap                                               │ │
│  │  • Justification                                                        │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Rule Engine Design <a name="rule-engine-design"></a>

### 3.1 Service Database Schema

Each AWS service is stored with the following attributes:

```python
@dataclass
class AWSService:
    name: str              # Official AWS service name
    category: str          # Compute, Storage, Database, etc.
    cost_tier: CostTier    # FREE, LOW, MEDIUM, HIGH
    is_serverless: bool    # No server management required
    is_managed: bool       # AWS handles infrastructure
    free_tier_eligible: bool  # Has AWS Free Tier offering
    scalability: str       # auto-scaling, manual, unlimited
    description: str       # Service description
    keywords: List[str]    # Features/use cases addressed
    documentation_url: str # Link to AWS docs
```

### 3.2 Rule Layers

#### Layer 1: Feature Extraction

**Purpose**: Extract features from natural language project description

**Method**: Keyword matching against a predefined feature vocabulary

**Example**:
```
Input: "A todo app with user login and file attachments"
Output: {"login", "user", "file"}
```

#### Layer 2: Budget Rules

**Purpose**: Filter services based on budget constraints

**Rule Table**:

| Budget | Maximum Cost Tier | Rationale |
|--------|------------------|-----------|
| No Budget | FREE | Only free tier services |
| Low | LOW | Free + pay-per-use services |
| Medium | MEDIUM | Includes managed services |
| High | HIGH | All services available |

#### Layer 3: Project Type Rules

**Purpose**: Prioritize services based on project maturity

**Rule Table**:

| Project Type | Priority | Max Services | Rationale |
|--------------|----------|--------------|-----------|
| Student | Serverless, Free Tier | 5 | Minimize costs during learning |
| Startup | Managed, Fast Iteration | 8 | Reduce operational burden |
| Enterprise | Scalable, Reliable, Secure | 12 | Production-grade requirements |

#### Layer 4: Scale Rules

**Purpose**: Add infrastructure services based on expected scale

**Rule Table**:

| Scale | Add CDN | Add Caching | Add Load Balancer |
|-------|---------|-------------|-------------------|
| Small | No | No | No |
| Medium | Yes | No | No |
| Large | Yes | Yes | Yes (if EC2) |

#### Layer 5: Feature Mapping

**Purpose**: Map detected features to specific AWS services

**Example Mappings**:

| Feature | AWS Services |
|---------|-------------|
| authentication | Amazon Cognito |
| file/upload | Amazon S3 |
| chatbot | Amazon Lex, Amazon Bedrock |
| notification | Amazon SNS |
| database | Amazon DynamoDB |

---

## 4. Rule Justifications with AWS Documentation <a name="rule-justifications"></a>

### 4.1 Budget-Based Rules

#### Rule: "No Budget" → Serverless Services Only

**AWS Documentation Reference**: [AWS Free Tier](https://aws.amazon.com/free/)

**Justification**:

| Service | Free Tier Offering | Why Recommended |
|---------|-------------------|-----------------|
| AWS Lambda | 1M requests/month, 400K GB-sec | Pay-per-invocation, $0 when idle |
| Amazon S3 | 5GB storage, 20K GET requests | Pay-per-use, no minimum |
| DynamoDB | 25GB storage, 25 WCU/RCU | On-demand pricing available |
| API Gateway | 1M calls/month (12 months) | Pay-per-request |
| Cognito | 50,000 MAUs forever | Generous free tier |

**AWS Quote**:
> "AWS Free Tier enables you to gain free, hands-on experience with AWS platform, products, and services."

#### Rule: Prefer Serverless for Low Budget

**AWS Documentation Reference**: [Serverless on AWS](https://aws.amazon.com/serverless/)

**Justification**:
- **No idle costs**: Pay only when code executes
- **No capacity planning**: Auto-scales automatically
- **No infrastructure management**: AWS handles servers

**Cost Comparison**:

| Architecture | Monthly Cost (1M requests) | Idle Cost |
|--------------|---------------------------|-----------|
| Lambda + API Gateway | ~$3.50 | $0 |
| EC2 t3.micro | ~$8.50 | $8.50 (always running) |

### 4.2 Project Type Rules

#### Rule: Student Projects → Serverless + Free Tier

**AWS Documentation Reference**: [AWS Well-Architected Framework - Cost Optimization](https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/welcome.html)

**Justification**:
- Students have limited/no budgets
- Learning is the primary goal
- Serverless reduces operational complexity
- Free tier covers typical student project scale

**AWS Well-Architected Quote**:
> "Cost Optimization Pillar: The ability to run systems to deliver business value at the lowest price point."

#### Rule: Startup MVP → Managed Services

**AWS Documentation Reference**: [AWS Well-Architected Framework - Operational Excellence](https://docs.aws.amazon.com/wellarchitected/latest/operational-excellence-pillar/welcome.html)

**Justification**:
- Startups need to move fast
- Managed services reduce operational burden
- Focus on product development, not infrastructure
- Easy to scale when needed

**AWS Well-Architected Quote**:
> "Perform operations as code... limit human error and enable consistent responses to events."

#### Rule: Enterprise → Full Reliability Stack

**AWS Documentation Reference**: [AWS Well-Architected Framework - Reliability Pillar](https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html)

**Justification**:
- Production systems require high availability
- Multiple layers of redundancy needed
- Monitoring and alerting essential
- Security is non-negotiable

**Services Added**:
- CloudWatch (monitoring)
- WAF (security)
- ElastiCache (performance)
- Load Balancing (availability)

### 4.3 Scale-Based Rules

#### Rule: Large Scale → Add CDN (CloudFront)

**AWS Documentation Reference**: [Amazon CloudFront](https://aws.amazon.com/cloudfront/)

**Justification**:

| Metric | Without CDN | With CDN |
|--------|-------------|----------|
| Latency (Global) | 200-500ms | 20-50ms |
| Origin Load | 100% | 10-30% |
| Bandwidth Cost | Higher | Lower (edge caching) |

**When to Add**:
- Expected users > 10,000
- Global user base
- Static content (images, CSS, JS)

#### Rule: Large Scale → Add Caching (ElastiCache)

**AWS Documentation Reference**: [Amazon ElastiCache](https://aws.amazon.com/elasticache/)

**Justification**:
- Database queries become bottleneck at scale
- Redis/Memcached provide microsecond response
- Reduces database load by 80-90%

**When to Add**:
- Repeated queries for same data
- Session storage needs
- Real-time leaderboards

### 4.4 Feature-Based Rules

#### Rule: "authentication" → Amazon Cognito

**AWS Documentation Reference**: [Amazon Cognito](https://docs.aws.amazon.com/cognito/)

**Justification**:

| Feature | Cognito Capability |
|---------|-------------------|
| User sign-up/sign-in | Built-in UI or API |
| Social login | Google, Facebook, Apple |
| MFA | SMS, TOTP, Email |
| OAuth 2.0 / OIDC | Full support |
| Free tier | 50,000 MAUs forever |

**Alternative Considered**: Building custom auth
- **Rejected**: Security risks, maintenance burden, time to build

#### Rule: "chatbot" → Amazon Lex

**AWS Documentation Reference**: [Amazon Lex](https://docs.aws.amazon.com/lex/)

**Justification**:
- Built on Alexa technology
- NLU (Natural Language Understanding) included
- Integrates with Lambda for fulfillment
- Free tier: 10,000 text requests/month

#### Rule: "file upload" → Amazon S3

**AWS Documentation Reference**: [Amazon S3](https://docs.aws.amazon.com/s3/)

**Justification**:

| Feature | S3 Capability |
|---------|--------------|
| Durability | 99.999999999% (11 9's) |
| Scalability | Unlimited |
| Cost | $0.023/GB/month |
| Integration | Direct upload from browser |

---

## 5. Decision Flow <a name="decision-flow"></a>

### 5.1 Complete Decision Tree

```
START
  │
  ▼
[Extract Features from Project Idea]
  │
  ▼
[Check Budget]
  │
  ├─── No Budget ───► Filter: FREE tier only
  │                   Require: is_serverless = true
  │
  ├─── Low Budget ──► Filter: FREE + LOW tier
  │                   Prefer: is_serverless = true
  │
  ├─── Medium ──────► Filter: FREE + LOW + MEDIUM
  │                   Allow: is_managed = true
  │
  └─── High Budget ─► All services available
  │
  ▼
[Check Project Type]
  │
  ├─── Student ─────► Max 5 services
  │                   Priority: free_tier_eligible
  │                   Exclude: complex enterprise services
  │
  ├─── Startup ─────► Max 8 services
  │                   Priority: is_managed
  │                   Include: CI/CD services
  │
  └─── Enterprise ──► Max 12 services
                      Include: monitoring, security, HA
  │
  ▼
[Check Scale]
  │
  ├─── Small ───────► Basic services only
  │
  ├─── Medium ──────► Add: CloudFront (CDN)
  │
  └─── Large ───────► Add: CloudFront, ElastiCache
                      Add: Load Balancer (if EC2)
  │
  ▼
[Map Features to Services]
  │
  ├─── auth ────────► Amazon Cognito
  ├─── file ────────► Amazon S3
  ├─── database ────► Amazon DynamoDB / RDS
  ├─── api ─────────► API Gateway + Lambda
  ├─── chatbot ─────► Amazon Lex
  ├─── notification ► Amazon SNS
  └─── [other features...]
  │
  ▼
[Add Essential Services]
  │
  ├─── Always: AWS IAM, CloudWatch
  └─── If users: Amazon Cognito
  │
  ▼
[Calculate Scores]
  │
  ├─── Feasibility: 1-10 (based on coverage)
  ├─── Idea Rating: Beginner/MVP Ready/Scalable
  └─── Cost Category: Free/Low/Medium/High
  │
  ▼
[Generate Roadmap]
  │
  └─► Phased implementation plan
  │
  ▼
END
```

### 5.2 Scoring Algorithm

```python
def calculate_feasibility(services, features, budget, scale):
    score = 5  # Base score
    
    # Feature coverage bonus (+0 to +3)
    coverage = count_covered_features(services, features) / len(features)
    score += int(coverage * 3)
    
    # Budget-scale alignment (+2 to -2)
    if (budget, scale) in GOOD_ALIGNMENTS:
        score += 2
    elif (budget, scale) in BAD_ALIGNMENTS:
        score -= 2
    
    # Serverless bonus (+1)
    if count_serverless(services) >= 3:
        score += 1
    
    return clamp(score, 1, 10)
```

---

## 6. Code Structure <a name="code-structure"></a>

```
backend/
├── rule_engine.py          # Main rule engine with documentation
│   ├── CostTier (Enum)     # FREE, LOW, MEDIUM, HIGH
│   ├── ServiceCategory     # COMPUTE, STORAGE, DATABASE, etc.
│   ├── AWSService          # Data class for service info
│   ├── AWS_SERVICES        # Database of 25+ AWS services
│   ├── BUDGET_TO_MAX_TIER  # Budget filtering rules
│   ├── PROJECT_TYPE_RULES  # Project type configurations
│   ├── SCALE_RULES         # Scale-based additions
│   ├── FEATURE_TO_SERVICES # Feature mapping rules
│   └── RuleEngine          # Main engine class
│       ├── analyze()       # Main entry point
│       ├── _extract_features()
│       ├── _apply_budget_rules()
│       ├── _apply_project_type_rules()
│       ├── _apply_scale_rules()
│       ├── _apply_feature_rules()
│       ├── _add_essential_services()
│       ├── _calculate_feasibility()
│       ├── _calculate_idea_rating()
│       ├── _generate_roadmap()
│       └── _generate_justification()
│
├── lambda_function.py      # Simplified Lambda handler
├── deploy.sh               # Deployment script
└── test_events/            # Test cases
```

---

## 7. Testing & Validation <a name="testing"></a>

### 7.1 Test Cases

#### Test 1: Student Project (No Budget, Small Scale)

**Input**:
```json
{
  "projectIdea": "A simple todo app with user login and file attachments",
  "projectType": "Student Project",
  "budget": "No Budget",
  "expectedScale": "Small"
}
```

**Expected Output**:
- Only FREE tier services (Lambda, S3, DynamoDB, Cognito)
- Maximum 5 services
- All services should be serverless
- Cost category: "Free"

#### Test 2: Startup MVP (Low Budget, Medium Scale)

**Input**:
```json
{
  "projectIdea": "Real-time chat app with AI chatbot and push notifications",
  "projectType": "Startup MVP",
  "budget": "Low",
  "expectedScale": "Medium"
}
```

**Expected Output**:
- FREE + LOW tier services
- Includes CloudFront (CDN for medium scale)
- Services for: chat (API Gateway), chatbot (Lex), notifications (SNS)
- Maximum 8 services

#### Test 3: Enterprise System (High Budget, Large Scale)

**Input**:
```json
{
  "projectIdea": "E-commerce platform with ML recommendations and analytics",
  "projectType": "Enterprise System",
  "budget": "High",
  "expectedScale": "Large"
}
```

**Expected Output**:
- All tiers available
- Includes: CloudFront, ElastiCache, WAF
- Monitoring: CloudWatch, X-Ray
- Maximum 12 services
- Rating: "Scalable"

### 7.2 Running Tests

```bash
cd backend
python3 rule_engine.py
```

---

## 8. References <a name="references"></a>

### AWS Official Documentation

1. **AWS Free Tier**: https://aws.amazon.com/free/
2. **AWS Well-Architected Framework**: https://aws.amazon.com/architecture/well-architected/
3. **AWS Pricing**: https://aws.amazon.com/pricing/
4. **Serverless on AWS**: https://aws.amazon.com/serverless/

### Service Documentation

| Service | Documentation URL |
|---------|------------------|
| Lambda | https://docs.aws.amazon.com/lambda/ |
| S3 | https://docs.aws.amazon.com/s3/ |
| DynamoDB | https://docs.aws.amazon.com/dynamodb/ |
| API Gateway | https://docs.aws.amazon.com/apigateway/ |
| Cognito | https://docs.aws.amazon.com/cognito/ |
| CloudFront | https://docs.aws.amazon.com/cloudfront/ |
| Lex | https://docs.aws.amazon.com/lex/ |
| SNS | https://docs.aws.amazon.com/sns/ |
| SQS | https://docs.aws.amazon.com/sqs/ |
| CloudWatch | https://docs.aws.amazon.com/cloudwatch/ |

### AWS Well-Architected Pillars

1. **Operational Excellence**: https://docs.aws.amazon.com/wellarchitected/latest/operational-excellence-pillar/
2. **Security**: https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/
3. **Reliability**: https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/
4. **Performance Efficiency**: https://docs.aws.amazon.com/wellarchitected/latest/performance-efficiency-pillar/
5. **Cost Optimization**: https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/

---

## Conclusion

This rule-based decision engine provides:

1. ✅ **Explainable decisions** - Every recommendation has a documented reason
2. ✅ **AWS documentation backing** - Rules derived from official sources
3. ✅ **Deterministic behavior** - Same input always produces same output
4. ✅ **Academic rigor** - Suitable for college project evaluation
5. ✅ **Extensibility** - Easy to add new rules or services

The engine successfully balances simplicity with comprehensiveness, making it suitable for both educational purposes and practical use.
