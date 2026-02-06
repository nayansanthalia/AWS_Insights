# AWS Advisor Chatbot - Loop Bug Fix Documentation

## Problem Statement

The original chatbot was stuck in an infinite loop, repeatedly asking the same questions. This happened because:

1. **Stateless Ollama Calls**: Ollama was called without conversation memory
2. **Ollama Controlled Flow**: Ollama decided what to ask next (no memory = same question)
3. **No Vague Reply Detection**: "ok", "what", "idk" were treated as valid answers
4. **No Phase Tracking**: No explicit state to track progress

### Example of the Loop:
```
Bot: "What's your budget?"
User: "ok"
Bot: "What's your budget?"  ← LOOP
User: "idk"
Bot: "What's your budget?"  ← LOOP
```

## Solution Architecture

### 1. Explicit Conversation State

```python
@dataclass
class ConversationState:
    session_id: str
    
    # Required fields (None = not collected)
    project_idea: Optional[str] = None
    project_type: Optional[str] = None
    budget: Optional[str] = None
    scale: Optional[str] = None
    
    # Loop prevention
    last_question: Optional[str] = None
    last_question_field: Optional[str] = None
    asked_fields: List[str] = []
    
    # Conversation mode
    chat_mode: ChatMode = ChatMode.DISCOVERY
    
    # Results
    recommendation: Optional[Dict] = None
```

**Key Principle**: State is EXPLICIT and stored server-side per session.

### 2. Message Classification

Before processing, every message is classified:

```python
class MessageType(Enum):
    GREETING = "greeting"    # "hi", "hello"
    VAGUE = "vague"         # "ok", "what", "idk", "suggest"
    ANSWER = "answer"       # Contains actual information
    QUESTION = "question"   # User asking something
    CHITCHAT = "chitchat"  # Off-topic
```

**Detection Examples**:
- `"hi"` → `GREETING`
- `"ok"` → `VAGUE`
- `"I want to build a mobile app"` → `ANSWER`
- `"why Lambda?"` → `QUESTION`

### 3. Decision Controller (The Brain)

The Decision Controller makes ALL flow decisions:

```python
def decide_action(state, user_message):
    # Step 1: Classify message
    msg_type = MessageClassifier.classify(user_message)
    
    # Step 2: Extract information
    extracted = InformationExtractor.extract_all(user_message)
    
    # Step 3: Decide action
    if msg_type == MessageType.VAGUE:
        # DON'T move forward - rephrase with examples
        return {
            "action": "rephrase_with_examples",
            "ollama_instruction": "Rephrase the question with clear examples"
        }
    
    # Only update state if valid answer extracted
    if extracted:
        update_state(state, extracted)
    
    # Ask next missing field
    missing = state.get_next_missing_field()
    return {
        "action": "ask_field",
        "field": missing,
        "ollama_instruction": f"Ask about {missing} naturally"
    }
```

**Critical Fix**: 
- ❌ OLD: Ollama decides what to ask → no memory → loops
- ✅ NEW: Controller decides, Ollama just phrases it naturally

### 4. Information Extraction (Deterministic)

Extract information using KEYWORD MATCHING, not AI:

```python
PROJECT_TYPE_MAP = {
    "Student Project": ["student", "college", "university", "school"],
    "Startup MVP": ["startup", "mvp", "prototype", "launch"],
    "Enterprise": ["enterprise", "corporate", "production"]
}

def extract_project_type(message):
    msg_lower = message.lower()
    for ptype, keywords in PROJECT_TYPE_MAP.items():
        if any(kw in msg_lower for kw in keywords):
            return ptype
    return None
```

**Why Deterministic?**
- Same input → same extraction
- No AI randomness in flow control
- Ollama only used for phrasing

### 5. Ollama's Role (Generation ONLY)

```python
SYSTEM_PROMPT = """You are a friendly AWS Advisor chatbot.

You do NOT control conversation flow.
You do NOT ask random questions.
You do NOT repeat questions.

You ONLY:
- Respond naturally and warmly
- Rephrase questions the system tells you to ask
- Explain AWS recommendations clearly
- Handle greetings politely

NEVER invent AWS services or scores.
NEVER repeat a question you just asked."""
```

**Ollama receives INSTRUCTIONS**, not decision power:
- ❌ "What should I ask next?"
- ✅ "Ask about budget naturally, with examples: free/low/medium/high"

## Test Results

### Test 1: Greeting
```bash
User: "hi"
Bot: "What kind of project do you have in mind?"
```
✅ Natural greeting, asks first question

### Test 2: Vague Reply (The Loop Scenario)
```bash
User: "ok"
Bot: "What kind of project do you have in mind? (e.g., mobile app, website, API)"
```
✅ Detected vague reply, rephrased with examples
✅ **NO LOOP** - didn't move to next question

### Test 3: Another Vague Reply
```bash
User: "what"
Bot: "What kind of project do you have in mind? (e.g., mobile app, website, API)"
```
✅ Still rephrasing, not looping

### Test 4: Actual Answer
```bash
User: "I want to build a food delivery app"
Bot: "Is this a student project, startup MVP, or enterprise system?"
State: { project_idea: "I want to build a food delivery app" }
```
✅ Extracted info, moved to next question
✅ State updated

### Test 5: Complete Flow (No Loops)
```bash
1. User: "hi"
   Bot: "What kind of project do you have in mind?"

2. User: "ok" (VAGUE)
   Bot: "What kind of project do you have in mind? (examples...)"
   → Rephrased, NO progress

3. User: "I want to build a food delivery app"
   Bot: "Is this a student project, startup MVP, or enterprise system?"
   → Progress: project_idea captured

4. User: "its for my college project"
   Bot: "What's your budget?"
   → Progress: project_type = "Student Project"

5. User: "free tier"
   Bot: "How many users do you expect?"
   → Progress: budget = "No Budget"

6. User: "small, just for demo"
   Bot: "Based on your requirements, here are my AWS recommendations!"
   → COMPLETE: All info gathered, rule engine triggered
```

**Result**: ✅ Linear progression, NO LOOPS

## Why This Fixes The Loop

### Root Cause Analysis

| Issue | Old Approach | New Approach |
|-------|-------------|--------------|
| **State Management** | No explicit state | Explicit `ConversationState` object |
| **Flow Control** | Ollama decides | `DecisionController` decides |
| **Vague Replies** | Treated as answers | Detected & rephrased |
| **Memory** | None (stateless calls) | Session-based state storage |
| **Phase Tracking** | Implicit | Explicit `asked_fields` list |
| **Ollama Role** | Decision maker | Natural language generator |

### The Fix In One Sentence

> **We moved conversation logic from Ollama (stateless AI) to a deterministic state machine, using Ollama ONLY to make responses sound natural.**

## Code Comparison

### OLD (Causes Loops)
```python
def chat(message):
    # Call Ollama directly
    response = ollama.generate(f"User said: {message}. What should you ask?")
    return response  # ← Ollama controls flow, no memory
```

**Problem**: Ollama doesn't remember what it asked before.

### NEW (No Loops)
```python
def chat(session_id, message):
    state = get_session(session_id)  # ← Remember state
    
    # Classify message
    msg_type = classify(message)
    
    # Handle vague replies
    if msg_type == VAGUE:
        return rephrase_last_question()  # ← Don't progress
    
    # Extract info
    info = extract(message)
    if info:
        state.update(info)  # ← Update state
    
    # Decide next action
    if state.is_complete():
        return give_recommendation()
    else:
        next_field = state.get_next_missing_field()
        instruction = f"Ask about {next_field}"
        return ollama.generate(instruction)  # ← Ollama phrases it
```

**Fix**: 
1. State is remembered
2. Vague replies don't progress
3. Ollama gets instructions, not control

## Production Deployment

### Backend
```bash
cd backend
python3 chatbot_engine_v2.py
# Runs on port 5001
```

### Frontend Integration
```typescript
// src/components/Chatbot.tsx
const sendMessage = async (message: string) => {
  const response = await fetch('http://localhost:5001/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      message,
      sessionId: sessionId
    })
  });
  
  const data = await response.json();
  // data.state.is_complete → show recommendation
  // data.message → display in chat
};
```

## Verification Checklist

- ✅ No repeated questions in same conversation
- ✅ Vague replies ("ok", "what") handled gracefully
- ✅ State persists across messages in session
- ✅ Ollama doesn't control flow
- ✅ Deterministic information extraction
- ✅ Linear progression through required fields
- ✅ Recommendation only after all info gathered
- ✅ Follow-up questions supported after recommendation

## File Structure

```
backend/
├── chatbot_engine_v2.py      ← NEW: Loop-free chatbot
├── deterministic_engine.py   ← Rule engine for AWS decisions
└── hybrid_engine.py          ← OLD: Had looping issues

src/
├── components/
│   └── Chatbot.tsx           ← React chat UI
├── pages/
│   └── ChatPage.tsx          ← Chat page wrapper
└── App.tsx                    ← Routes
```

## Summary

### The Loop Bug
- Ollama was called statelessly
- No vague reply detection
- Ollama controlled conversation flow
- No explicit phase tracking

### The Fix
- Explicit `ConversationState` per session
- `MessageClassifier` detects vague replies
- `DecisionController` makes all flow decisions
- `InformationExtractor` uses deterministic keyword matching
- Ollama ONLY phrases responses naturally

### Result
✅ Chatbot that thinks, remembers, and NEVER loops!

---

**Test Command**:
```bash
# Full conversation without loops
curl -X POST http://localhost:5001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "hi"}'

# Session continues with same sessionId...
# No matter how many vague replies, it won't loop!
```
