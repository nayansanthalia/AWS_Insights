#!/bin/bash

# AWS Insight Advisor - Backend Deployment Script
# ================================================
# This script helps deploy the Lambda function to AWS

set -e

# Configuration - UPDATE THESE VALUES
AWS_REGION="us-east-1"
FUNCTION_NAME="aws-advisor-analyze"
ROLE_NAME="aws-advisor-lambda-role"
API_NAME="aws-advisor-api"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== AWS Insight Advisor Backend Deployment ===${NC}"
echo ""

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not installed. Please install it first.${NC}"
    echo "Visit: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html"
    exit 1
fi

# Check if AWS credentials are configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS credentials not configured. Run 'aws configure' first.${NC}"
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo -e "AWS Account: ${GREEN}${ACCOUNT_ID}${NC}"
echo -e "Region: ${GREEN}${AWS_REGION}${NC}"
echo ""

# Navigate to backend directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Step 1: Create IAM Role (if not exists)
echo -e "${YELLOW}Step 1: Creating IAM Role...${NC}"

TRUST_POLICY='{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}'

if aws iam get-role --role-name $ROLE_NAME &> /dev/null; then
    echo "Role '$ROLE_NAME' already exists."
else
    aws iam create-role \
        --role-name $ROLE_NAME \
        --assume-role-policy-document "$TRUST_POLICY" \
        --description "Role for AWS Advisor Lambda function"
    
    # Attach basic execution policy
    aws iam attach-role-policy \
        --role-name $ROLE_NAME \
        --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
    
    echo -e "${GREEN}Role created successfully!${NC}"
    
    # Wait for role to propagate
    echo "Waiting for role to propagate..."
    sleep 10
fi

ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/${ROLE_NAME}"

# Step 2: Package Lambda function
echo -e "${YELLOW}Step 2: Packaging Lambda function...${NC}"

rm -f lambda_function.zip
zip lambda_function.zip lambda_function.py

echo -e "${GREEN}Lambda package created!${NC}"

# Step 3: Create or Update Lambda function
echo -e "${YELLOW}Step 3: Deploying Lambda function...${NC}"

if aws lambda get-function --function-name $FUNCTION_NAME --region $AWS_REGION &> /dev/null; then
    echo "Updating existing function..."
    aws lambda update-function-code \
        --function-name $FUNCTION_NAME \
        --zip-file fileb://lambda_function.zip \
        --region $AWS_REGION
else
    echo "Creating new function..."
    aws lambda create-function \
        --function-name $FUNCTION_NAME \
        --runtime python3.10 \
        --role $ROLE_ARN \
        --handler lambda_function.lambda_handler \
        --zip-file fileb://lambda_function.zip \
        --timeout 30 \
        --memory-size 256 \
        --region $AWS_REGION
fi

echo -e "${GREEN}Lambda function deployed!${NC}"

# Step 4: Get Lambda ARN
LAMBDA_ARN=$(aws lambda get-function \
    --function-name $FUNCTION_NAME \
    --region $AWS_REGION \
    --query 'Configuration.FunctionArn' \
    --output text)

echo "Lambda ARN: $LAMBDA_ARN"

# Step 5: Create API Gateway
echo -e "${YELLOW}Step 4: Setting up API Gateway...${NC}"

# Check if API exists
API_ID=$(aws apigateway get-rest-apis \
    --region $AWS_REGION \
    --query "items[?name=='$API_NAME'].id" \
    --output text)

if [ -z "$API_ID" ]; then
    echo "Creating new API..."
    API_ID=$(aws apigateway create-rest-api \
        --name $API_NAME \
        --description "AWS Advisor API" \
        --endpoint-configuration types=REGIONAL \
        --region $AWS_REGION \
        --query 'id' \
        --output text)
fi

echo "API ID: $API_ID"

# Get root resource ID
ROOT_RESOURCE_ID=$(aws apigateway get-resources \
    --rest-api-id $API_ID \
    --region $AWS_REGION \
    --query 'items[?path==`/`].id' \
    --output text)

# Check if /analyze resource exists
ANALYZE_RESOURCE_ID=$(aws apigateway get-resources \
    --rest-api-id $API_ID \
    --region $AWS_REGION \
    --query "items[?path=='/analyze'].id" \
    --output text)

if [ -z "$ANALYZE_RESOURCE_ID" ]; then
    echo "Creating /analyze resource..."
    ANALYZE_RESOURCE_ID=$(aws apigateway create-resource \
        --rest-api-id $API_ID \
        --parent-id $ROOT_RESOURCE_ID \
        --path-part "analyze" \
        --region $AWS_REGION \
        --query 'id' \
        --output text)
fi

echo "Analyze Resource ID: $ANALYZE_RESOURCE_ID"

# Create POST method
echo "Setting up POST method..."
aws apigateway put-method \
    --rest-api-id $API_ID \
    --resource-id $ANALYZE_RESOURCE_ID \
    --http-method POST \
    --authorization-type NONE \
    --region $AWS_REGION 2>/dev/null || true

# Create Lambda integration
aws apigateway put-integration \
    --rest-api-id $API_ID \
    --resource-id $ANALYZE_RESOURCE_ID \
    --http-method POST \
    --type AWS_PROXY \
    --integration-http-method POST \
    --uri "arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/${LAMBDA_ARN}/invocations" \
    --region $AWS_REGION

# Create OPTIONS method for CORS
echo "Setting up CORS..."
aws apigateway put-method \
    --rest-api-id $API_ID \
    --resource-id $ANALYZE_RESOURCE_ID \
    --http-method OPTIONS \
    --authorization-type NONE \
    --region $AWS_REGION 2>/dev/null || true

aws apigateway put-integration \
    --rest-api-id $API_ID \
    --resource-id $ANALYZE_RESOURCE_ID \
    --http-method OPTIONS \
    --type MOCK \
    --request-templates '{"application/json": "{\"statusCode\": 200}"}' \
    --region $AWS_REGION

aws apigateway put-method-response \
    --rest-api-id $API_ID \
    --resource-id $ANALYZE_RESOURCE_ID \
    --http-method OPTIONS \
    --status-code 200 \
    --response-parameters '{"method.response.header.Access-Control-Allow-Headers":true,"method.response.header.Access-Control-Allow-Methods":true,"method.response.header.Access-Control-Allow-Origin":true}' \
    --region $AWS_REGION 2>/dev/null || true

aws apigateway put-integration-response \
    --rest-api-id $API_ID \
    --resource-id $ANALYZE_RESOURCE_ID \
    --http-method OPTIONS \
    --status-code 200 \
    --response-parameters '{"method.response.header.Access-Control-Allow-Headers":"'"'"'Content-Type,X-Amz-Date,Authorization,X-Api-Key'"'"'","method.response.header.Access-Control-Allow-Methods":"'"'"'POST,OPTIONS'"'"'","method.response.header.Access-Control-Allow-Origin":"'"'"'*'"'"'"}' \
    --region $AWS_REGION 2>/dev/null || true

# Add permission for API Gateway to invoke Lambda
echo "Adding Lambda permission..."
aws lambda add-permission \
    --function-name $FUNCTION_NAME \
    --statement-id apigateway-invoke \
    --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com \
    --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*" \
    --region $AWS_REGION 2>/dev/null || true

# Step 6: Deploy API
echo -e "${YELLOW}Step 5: Deploying API Gateway...${NC}"

aws apigateway create-deployment \
    --rest-api-id $API_ID \
    --stage-name prod \
    --description "Production deployment" \
    --region $AWS_REGION

# Generate API endpoint
API_ENDPOINT="https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com/prod/analyze"

echo ""
echo -e "${GREEN}=== Deployment Complete! ===${NC}"
echo ""
echo -e "API Endpoint: ${GREEN}${API_ENDPOINT}${NC}"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Create a .env.local file in the project root with:"
echo "   VITE_API_ENDPOINT=${API_ENDPOINT}"
echo ""
echo "2. Update src/lib/apiService.ts:"
echo "   Set USE_BACKEND: true"
echo ""
echo "3. Test the API with curl:"
echo "   curl -X POST ${API_ENDPOINT} \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"projectIdea\":\"A todo app with user auth\",\"projectType\":\"Student Project\",\"budget\":\"No Budget\",\"expectedScale\":\"Small\"}'"
echo ""

# Cleanup
rm -f lambda_function.zip

echo -e "${GREEN}Done!${NC}"
