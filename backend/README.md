# AWS Insight Advisor - Backend API

Production-ready FastAPI backend for AWS architecture recommendations.

## Structure

```
backend/
├── main.py                  # App entry point
├── routes/                  # API Endpoints
├── services/                # Business Logic (Rule Engine, Scoring)
├── models/                  # Pydantic Schemas
└── utils/                   # Static Data & Helpers
```

## Setup & Run

1.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Start Server**
    ```bash
    python -m backend.main
    # Runs on http://0.0.0.0:8000
    ```

## API Usage

### 1. Health Check
`GET /api/health`

### 2. Analyze Project
`POST /api/analyze`

**Request Body:**
```json
{
  "projectIdea": "E-commerce platform",
  "projectType": "Startup MVP",
  "budgetLevel": "Low",
  "scale": "Small",
  "mode": "rule"
}
```

**Example Curl:**
```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"projectIdea": "My App", "projectType": "Startup MVP", "budgetLevel": "Low", "scale": "Small"}'
```

**Frontend Fetch Example:**
```javascript
const response = await fetch('http://localhost:8000/api/analyze', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    projectIdea: "My App",
    projectType: "Startup MVP",
    budgetLevel: "Low",
    scale: "Small",
    mode: "rule"
  })
});
const data = await response.json();
console.log(data);
```

## Modes
- **rule**: Deterministic analysis based on best practices.
- **hybrid**: Enhanced analysis using Rule Engine + LLM (Requires `OPENAI_API_KEY`).
