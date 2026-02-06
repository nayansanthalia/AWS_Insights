# AWS Advisor - System Architecture Documentation

## Overview

AWS Advisor is a **hybrid AI system** that combines:
1. **Rule-Based Engine** (deterministic decisions)
2. **Ollama LLM** (natural language explanations)

This architecture ensures the system is:
- **Deterministic**: Same input always produces same output
- **Explainable**: Every decision can be traced to a rule
- **Viva-Safe**: You can explain exactly how it works

---

## System Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  USER INPUT                                                                  │
│  (projectIdea, projectType, budget, scale)                                  │
└───────────────────────────┬─────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 1: RULE ENGINE (Python Backend)                                       │
│  ────────────────────────────────────────────────────────────────────────── │
│  POST /analyze                                                               │
│                                                                              │
│  • Extract keywords from projectIdea (deterministic regex)                   │
│  • Match keywords to AWS services (lookup table)                             │
│  • Filter by budget level (numeric comparison)                               │
│  • Calculate feasibility score (formula)                                     │
│  • Derive maturity level (threshold rules)                                   │
│                                                                              │
│  Output: {services, score, maturity, roadmap}                                │
│                                                                              │
│  ⚠️  THIS IS THE SOURCE OF TRUTH - LLM CANNOT OVERRIDE                       │
└───────────────────────────┬─────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 2: OLLAMA LLM (Optional)                                              │
│  ────────────────────────────────────────────────────────────────────────── │
│  POST /explain                                                               │
│                                                                              │
│  Input:                                                                      │
│  • User's projectIdea                                                        │
│  • Rule engine result (AS FACT, not suggestion)                              │
│                                                                              │
│  System Prompt:                                                              │
│  "The following analysis is FINAL and AUTHORITATIVE.                         │
│   Do NOT change any values. Only explain WHY."                               │
│                                                                              │
│  Output: {explanation, costExplanation, scalabilityExplanation}              │
│                                                                              │
│  ⚠️  OLLAMA ONLY EXPLAINS - IT CANNOT CHANGE DECISIONS                       │
└───────────────────────────┬─────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 3: MERGE & RENDER (Frontend)                                          │
│  ────────────────────────────────────────────────────────────────────────── │
│                                                                              │
│  • Display services from RULE ENGINE                                         │
│  • Display score/maturity from RULE ENGINE                                   │
│  • Display explanation from OLLAMA (supplementary only)                      │
│                                                                              │
│  ⚠️  ZERO HARDCODED VALUES - ALL FROM BACKEND                                │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Why This Design is Viva-Safe

### 1. Determinism
```python
# Same input ALWAYS produces same output
result1 = analyze_project("login app", "student", "no budget", "small")
result2 = analyze_project("login app", "student", "no budget", "small")
assert result1 == result2  # Always true!
```

### 2. Explainability
Every decision can be traced to a specific rule:

| User Says | Keyword Matched | Rule Applied | Service Added |
|-----------|-----------------|--------------|---------------|
| "user login" | `login`, `user` | Auth keyword → Cognito | Amazon Cognito |
| "file uploads" | `file`, `upload` | Storage keyword → S3 | Amazon S3 |
| "real-time chat" | `realtime`, `chat` | Messaging keyword → SNS | Amazon SNS |

### 3. LLM Isolation
The LLM (Ollama) receives the rule engine result as **FACT**:

```python
system_prompt = """
STRICT RULES:
1. The following analysis is FINAL and AUTHORITATIVE
2. Do NOT change services or scores
3. Only explain WHY these were chosen
"""
```

Even if Ollama hallucinates, the actual recommendations don't change.

### 4. No Hardcoded Values
```tsx
// ❌ WRONG - Hardcoded
<div>Score: 8/10</div>

// ✅ CORRECT - From backend
<div>Score: {result.feasibilityScore}/10</div>
```

---

## API Endpoints

### POST /analyze
Rule engine only (no LLM). Fast and deterministic.

**Request:**
```json
{
  "projectIdea": "A mobile app with user authentication",
  "projectType": "Student Project",
  "budget": "No Budget",
  "expectedScale": "Small"
}
```

**Response:**
```json
{
  "services": [...],
  "totalServices": 4,
  "freeTierCount": 4,
  "feasibilityScore": 8,
  "ideaMaturity": "MVP Ready",
  "costCategory": "Free",
  "roadmap": [...]
}
```

### POST /explain
Ollama explanations only. Requires rule engine result.

**Request:**
```json
{
  "projectIdea": "...",
  "ruleEngineResult": { /* from /analyze */ }
}
```

**Response:**
```json
{
  "explanation": "Based on your project...",
  "costExplanation": "4 of 4 services have free tier...",
  "scalabilityExplanation": "This architecture can scale..."
}
```

### POST /analyze-with-explanation
Combined endpoint (rule engine + Ollama).

---

## Feasibility Score Formula

```python
def calculate_feasibility_score():
    score = 5  # Base score
    
    # Keyword bonus (0-2)
    if len(keywords) >= 5:
        score += 2
    elif len(keywords) >= 3:
        score += 1
    
    # Free tier bonus (0-2)
    free_ratio = free_tier_count / total_services
    if free_ratio >= 0.8:
        score += 2
    elif free_ratio >= 0.5:
        score += 1
    
    # Budget alignment bonus (0-1)
    if budget == "no_budget" and free_ratio >= 0.8:
        score += 1
    
    # Coverage bonus (0-1)
    if len(service_categories) >= 4:
        score += 1
    
    return min(10, max(1, score))
```

---

## Idea Maturity Derivation

```python
def calculate_idea_maturity(score):
    if score <= 5:
        return "Beginner"      # Needs more definition
    elif score <= 7:
        return "MVP Ready"     # Good for prototype
    else:
        return "Scalable"      # Production ready
```

---

## Service Selection Rules

```python
# Rule 1: Always include monitoring
selected["cloudwatch"] = True

# Rule 2: Match keywords to services
if "login" in keywords or "user" in keywords:
    selected["cognito"] = True
    
if "file" in keywords or "upload" in keywords:
    selected["s3"] = True
    
if "api" in keywords or "backend" in keywords:
    selected["lambda"] = True
    selected["apigateway"] = True

# Rule 3: Budget filter
for service in selected:
    if service.cost_level > user_budget:
        selected.remove(service)

# Rule 4: Scale additions
if scale == "large":
    selected["cloudfront"] = True  # CDN for performance
    selected["sqs"] = True         # Decouple for scale
```

---

## Running the System

### Start Backend (Rule Engine + Ollama Integration)
```bash
cd backend
python3 hybrid_engine.py
# Server runs at http://localhost:5000
```

### Start Frontend (React)
```bash
npm run dev
# Frontend runs at http://localhost:8082
```

### Test Determinism
```bash
python3 hybrid_engine.py test
# Shows: "Identical: ✓ YES"
```

---

## Key Files

| File | Purpose |
|------|---------|
| `backend/hybrid_engine.py` | Rule engine + Ollama integration |
| `src/lib/hybridApiService.ts` | Frontend API service |
| `src/lib/awsAnalyzer.ts` | Local rule engine (fallback) |
| `src/components/AnalyzerSection.tsx` | Main UI component |
| `src/components/ResultsDashboard.tsx` | Results display |

---

## Viva Questions & Answers

**Q: How do you ensure the same input produces the same output?**
A: The rule engine uses deterministic logic: keyword matching (regex), numeric comparisons (budget levels), and formula-based scoring. No random numbers or timestamps are used.

**Q: Why use Ollama if you have a rule engine?**
A: The rule engine makes decisions; Ollama explains them in natural language. This separation ensures decisions are consistent while explanations are human-friendly.

**Q: What happens if Ollama hallucinates?**
A: Ollama only generates explanations, not decisions. Even if it generates incorrect text, the actual service recommendations and scores remain unchanged because they come from the rule engine.

**Q: How is the feasibility score calculated?**
A: Using a formula: base score (5) + keyword bonus (0-2) + free tier bonus (0-2) + budget alignment (0-1) + coverage bonus (0-1) = 1-10 score.

**Q: Why not just use ChatGPT/Claude for everything?**
A: LLMs are non-deterministic (same prompt can give different answers). For a recommendation system, we need consistency. The hybrid approach gives us both consistency (rule engine) and natural language (LLM).
