"""
Static AWS Service Catalog for Scoring Engine
"""

AWS_SERVICES = [
    {
        "name": "AWS Lambda",
        "category": "Compute",
        "tags": ["serverless", "compute", "event-driven", "scale-to-zero"],
        "costTier": "Low",
        "scalability": "High",
        "id": "lambda"
    },
    {
        "name": "Amazon EC2",
        "category": "Compute",
        "tags": ["virtual-machine", "compute", "control", "legacy"],
        "costTier": "Medium",
        "scalability": "Medium",
        "id": "ec2"
    },
    {
        "name": "AWS Fargate",
        "category": "Compute",
        "tags": ["container", "serverless", "microservices"],
        "costTier": "Medium",
        "scalability": "High",
        "id": "fargate"
    },
    {
        "name": "Amazon S3",
        "category": "Storage",
        "tags": ["storage", "object-storage", "serverless", "static-hosting"],
        "costTier": "Low",
        "scalability": "High",
        "id": "s3"
    },
    {
        "name": "Amazon DynamoDB",
        "category": "Database",
        "tags": ["database", "nosql", "serverless", "fast"],
        "costTier": "Low", 
        "scalability": "High",
        "id": "dynamodb"
    },
    {
        "name": "Amazon RDS",
        "category": "Database",
        "tags": ["database", "sql", "relational", "enterprise"],
        "costTier": "Medium",
        "scalability": "Medium",
        "id": "rds"
    },
    {
        "name": "Amazon Aurora Serverless",
        "category": "Database",
        "tags": ["database", "sql", "serverless", "auto-scale"],
        "costTier": "Medium",
        "scalability": "High",
        "id": "aurora"
    },
    {
        "name": "Amazon Cognito",
        "category": "Security",
        "tags": ["auth", "security", "user-management"],
        "costTier": "Low",
        "scalability": "High",
        "id": "cognito"
    },
    {
        "name": "AWS App Runner",
        "category": "Compute",
        "tags": ["container", "paas", "simple", "web-app"],
        "costTier": "Low",
        "scalability": "Medium",
        "id": "apprunner"
    },
    {
        "name": "Amazon API Gateway",
        "category": "Networking",
        "tags": ["api", "serverless", "networking"],
        "costTier": "Low",
        "scalability": "High",
        "id": "apigateway"
    }
]
