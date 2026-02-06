# AWS Service Selection & Cost Optimization Assistant - Backend

## Overview

This backend provides an AI-powered AWS service recommendation engine that analyzes project requirements and suggests appropriate AWS services based on project type, budget, and expected scale.

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   S3 Frontend   │────▶│   API Gateway   │────▶│  Lambda Function │
│   (React App)   │     │   (REST API)    │     │   (Python 3.10)  │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                              │
                              ▼
                        ┌─────────────────┐
                        │   CloudWatch    │
                        │   (Monitoring)  │
                        └─────────────────┘
```

## API Specification

### Endpoint
- **URL**: `POST /analyze`
- **Content-Type**: `application/json`

### Request Body
```json
{
  "projectIdea": "string (min 10 characters)",
  "projectType": "Student Project | Startup MVP | Enterprise System",
  "budget": "No Budget | Low | Medium | High",
  "expectedScale": "Small | Medium | Large"
}
```

### Response Body
```json
{
  "recommendedServices": [
    {
      "name": "Service Name",
      "category": "Category",
      "description": "Service description",
      "reason": "Why this service was recommended"
    }
  ],
  "costCategory": "Free | Low | Medium | High",
  "feasibilityScore": 1-10,
  "ideaRating": "Beginner | MVP Ready | Scalable",
  "roadmap": ["Step 1: ...", "Step 2: ..."],
  "summary": {
    "totalServices": 5,
    "categories": ["Compute", "Storage"],
    "projectType": "Startup MVP",
    "scale": "Medium"
  }
}
```

---

## Deployment Guide

### Prerequisites
- AWS Account with appropriate permissions
- AWS CLI configured (`aws configure`)
- Python 3.10 installed locally for testing

### Step 1: Create IAM Role for Lambda

1. Go to **IAM Console** → **Roles** → **Create Role**
2. Select **AWS Service** → **Lambda**
3. Attach policy: `AWSLambdaBasicExecutionRole`
4. Name: `aws-advisor-lambda-role`
5. Note the Role ARN

### Step 2: Create the Lambda Function

#### Option A: AWS Console

1. Go to **Lambda Console** → **Create function**
2. Choose **Author from scratch**
3. Configuration:
   - Function name: `aws-advisor-analyze`
   - Runtime: `Python 3.10`
   - Architecture: `x86_64`
   - Execution role: Use existing role → `aws-advisor-lambda-role`
4. Click **Create function**
5. In the **Code** tab, copy the contents of `lambda_function.py`
6. Click **Deploy**

#### Option B: AWS CLI

```bash
# Zip the Lambda function
cd backend
zip lambda_function.zip lambda_function.py

# Create the function
aws lambda create-function \
  --function-name aws-advisor-analyze \
  --runtime python3.10 \
  --role arn:aws:iam::YOUR_ACCOUNT_ID:role/aws-advisor-lambda-role \
  --handler lambda_function.lambda_handler \
  --zip-file fileb://lambda_function.zip \
  --timeout 30 \
  --memory-size 256
```

### Step 3: Create API Gateway

1. Go to **API Gateway Console** → **Create API**
2. Choose **REST API** → **Build**
3. Configuration:
   - API name: `aws-advisor-api`
   - Endpoint Type: `Regional`

### Step 4: Create Resource and Method

1. In your API, click **Create Resource**
   - Resource name: `analyze`
   - Resource path: `/analyze`
   - Enable CORS: ✅ Yes

2. With `/analyze` selected, click **Create Method**
   - Method type: `POST`
   - Integration type: `Lambda Function`
   - Lambda function: `aws-advisor-analyze`
   - Click **Create method**

### Step 5: Enable CORS

1. Select `/analyze` resource
2. Click **Enable CORS**
3. Configure:
   - Access-Control-Allow-Origin: `*` (or your S3 bucket URL for production)
   - Access-Control-Allow-Headers: `Content-Type,X-Amz-Date,Authorization,X-Api-Key`
   - Access-Control-Allow-Methods: `POST,OPTIONS`
4. Click **Save**

### Step 6: Deploy the API

1. Click **Deploy API**
2. Create new stage:
   - Stage name: `prod`
   - Description: `Production deployment`
3. Click **Deploy**
4. Note your **Invoke URL**: `https://xxxxxx.execute-api.region.amazonaws.com/prod`

### Step 7: Update Frontend

Update your frontend to use the API endpoint:

```javascript
const API_ENDPOINT = 'https://xxxxxx.execute-api.region.amazonaws.com/prod/analyze';

const analyzeProject = async (data) => {
  const response = await fetch(API_ENDPOINT, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });
  return response.json();
};
```

---

## Local Testing

### Run the Lambda function locally:

```bash
cd backend
python lambda_function.py
```

### Expected output:
```
Status Code: 200

Response Body:
{
  "recommendedServices": [...],
  "costCategory": "Low",
  "feasibilityScore": 7,
  "ideaRating": "MVP Ready",
  "roadmap": [...]
}
```

---

## Test Events

Test events are provided in the `test_events/` folder:

1. **test_event_student.json** - Student portfolio project (No Budget, Small Scale)
2. **test_event_chat_app.json** - Startup chat application (Low Budget, Medium Scale)
3. **test_event_enterprise.json** - Enterprise e-commerce platform (High Budget, Large Scale)

### Using Test Events in Lambda Console:

1. Go to your Lambda function
2. Click **Test** tab
3. Create new test event
4. Copy contents from test_events folder
5. Click **Test**

---

## Service Rules (Extensible Design)

The service matching rules are defined in `AWS_SERVICES_DATABASE` dictionary. This design allows easy migration to DynamoDB:

### Current Structure (In-Code):
```python
AWS_SERVICES_DATABASE = {
    "AWS Lambda": {
        "category": "Compute",
        "cost_tier": "free_tier_eligible",
        "keywords": ["serverless", "api", "function"],
        ...
    }
}
```

### Future DynamoDB Structure:
```
Table: aws-advisor-services
Primary Key: service_name (String)
Attributes: category, cost_tier, keywords, description, use_cases
```

---

## Monitoring & Logging

### CloudWatch Logs
- Log group: `/aws/lambda/aws-advisor-analyze`
- All errors are logged with `print()` statements

### CloudWatch Metrics
- Invocations
- Duration
- Errors
- Throttles

### Setting up Alarms:
```bash
aws cloudwatch put-metric-alarm \
  --alarm-name "aws-advisor-errors" \
  --metric-name Errors \
  --namespace AWS/Lambda \
  --statistic Sum \
  --period 300 \
  --threshold 5 \
  --comparison-operator GreaterThanThreshold \
  --dimensions Name=FunctionName,Value=aws-advisor-analyze \
  --evaluation-periods 1 \
  --alarm-actions arn:aws:sns:region:account:topic
```

---

## Security Best Practices

1. **API Gateway**: Consider adding API key or Cognito authentication
2. **CORS**: Replace `*` with your specific S3 bucket URL in production
3. **IAM**: Follow least-privilege principle for Lambda role
4. **Input Validation**: All inputs are validated before processing
5. **Error Handling**: Sensitive error details are not exposed to clients

---

## Cost Optimization

This architecture is highly cost-effective:

| Service | Free Tier | Estimated Monthly Cost |
|---------|-----------|----------------------|
| Lambda | 1M requests/month | $0 (within free tier) |
| API Gateway | 1M calls/month | $0 (within free tier) |
| CloudWatch | 5GB logs | $0 (within free tier) |

**Total estimated cost**: $0/month for low to moderate usage

---

## Troubleshooting

### Common Issues:

1. **CORS Error**
   - Ensure CORS is enabled on API Gateway
   - Check that Lambda returns proper CORS headers

2. **502 Bad Gateway**
   - Check Lambda function logs in CloudWatch
   - Verify Lambda has proper permissions

3. **Timeout Error**
   - Increase Lambda timeout (default: 3s, recommended: 30s)

4. **Invalid JSON Error**
   - Verify request body is valid JSON
   - Check Content-Type header is `application/json`

---

## Future Enhancements

1. **DynamoDB Integration**: Move service rules to DynamoDB for dynamic updates
2. **AI Enhancement**: Integrate Amazon Bedrock for better NLP analysis
3. **Cost Estimation**: Add AWS Pricing API integration for actual cost estimates
4. **User History**: Store analysis history in DynamoDB
5. **Feedback Loop**: Allow users to rate recommendations

---

## Files Structure

```
backend/
├── lambda_function.py      # Main Lambda function code
├── README.md               # This documentation
└── test_events/
    ├── test_event_student.json
    ├── test_event_chat_app.json
    └── test_event_enterprise.json
```

---

## Support

For issues or questions, please open an issue in the repository.
