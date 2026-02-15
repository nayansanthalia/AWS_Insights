import json
import requests
from backend.services.session_manager import get_session, create_session, update_session
from backend.models.chat_model import ChatRequest, ChatResponse
from backend.services.rag_engine import analyze_with_rag
from backend.models.request_model import AnalyzeRequest

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3"

# ─── SYSTEM PROMPTS ───────────────────────────────────────────────

SYSTEM_PROMPT = """
You are a senior AWS Solutions Architect.

You help users design real cloud architectures.

Rules:
- Understand the user's project before recommending services.
- Ask clarifying questions if details are missing.
- Do not assume student/startup/MVP unless explicitly stated.
- Think step-by-step before answering.
- When recommending AWS services, explain WHY.
- Be professional, clear, and intelligent.
- Ask 1-2 questions at a time. Don't overwhelm the user.
- If the user just says "hi", greet them and ask what they are building.
"""

EXTRACTION_PROMPT = """
You are a Cloud Solutions Architect. Extract project requirements from the conversation below.
If a field is not mentioned, set it to null. Respond ONLY with valid JSON. No extra text.

JSON Schema:
{
  "project_type": "string or null",
  "industry": "string or null",
  "target_users": "string or null",
  "estimated_users_count": "string or null",
  "budget_level": "string or null",
  "scalability_need": "string or null",
  "real_time_required": true/false/null,
  "data_storage_need": "string or null",
  "region_preference": "string or null",
  "compliance_requirements": [],
  "confidence_score": 0.0
}

CONFIDENCE SCORING RULES (follow these exactly):
- Count how many of these 5 key fields are NOT null: project_type, estimated_users_count, budget_level, scalability_need, real_time_required
- 0 fields known = 0.1
- 1 field known = 0.3
- 2 fields known = 0.5
- 3 fields known = 0.7
- 4 fields known = 0.85
- 5 fields known = 0.95

Examples:
User says "hi" → confidence: 0.1
User says "video app" → confidence: 0.3
User says "fintech app, 20k users, medium budget, needs real-time, high scalability" → confidence: 0.95
"""

# ─── DIRECT OLLAMA CALL ──────────────────────────────────────────

def call_ollama(messages, temperature=0.7, format_json=False):
    """Direct call to Ollama /api/chat with full message history."""
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": temperature}
    }
    if format_json:
        payload["format"] = "json"

    print(f"DEBUG: Sending {len(messages)} messages to Ollama...")
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        print(f"DEBUG: Ollama status: {response.status_code}")
        data = response.json()
        content = data["message"]["content"]
        print(f"DEBUG: Ollama response: {content[:100]}...")
        return content
    except Exception as e:
        print(f"DEBUG: Ollama call FAILED: {e}")
        return None

# ─── EXTRACTION ───────────────────────────────────────────────────

def extract_project_state(conversation_history):
    """Call Ollama in JSON mode to extract structured state from conversation."""
    messages = [
        {"role": "system", "content": EXTRACTION_PROMPT},
        {"role": "user", "content": "Here is the conversation so far:\n\n" + 
         "\n".join([f"{m['role']}: {m['content']}" for m in conversation_history]) +
         "\n\nExtract the project state as JSON."}
    ]
    
    raw = call_ollama(messages, temperature=0.1, format_json=True)
    if not raw:
        return {"confidence_score": 0.0}
    
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Try to find JSON in the response
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            try:
                return json.loads(raw[start:end])
            except:
                pass
        return {"confidence_score": 0.0}

# ─── MAIN CHAT HANDLER ───────────────────────────────────────────

async def process_chat_request(request: ChatRequest) -> ChatResponse:
    print(f"\n{'='*60}")
    print(f"DEBUG: New chat request: '{request.message[:60]}'")
    
    # 1. Session Management
    session_id = request.sessionId
    if not session_id:
        session_id = create_session()
        session = {"history": [], "session_id": session_id}
    else:
        session = get_session(session_id)
        if not session:
            session_id = create_session()
            session = {"history": [], "session_id": session_id}
    
    history = session.get("history", [])
    
    # Add user message to history
    if request.message.strip():
        history.append({"role": "user", "content": request.message.strip()})
    
    # 2. Extract project state — but SKIP on short/early messages to save time
    user_msgs = [m for m in history if m["role"] == "user"]
    latest_msg = request.message.strip()
    
    if len(user_msgs) < 2 or len(latest_msg) < 20:
        # Not enough info yet — skip the slow extraction call
        print(f"DEBUG: Skipping extraction (user_msgs={len(user_msgs)}, msg_len={len(latest_msg)})")
        project_state = {"confidence_score": 0.0}
        confidence = 0.0
    else:
        print("DEBUG: Running extraction...")
        project_state = extract_project_state(history)
        confidence = float(project_state.get("confidence_score", 0.0))
        print(f"DEBUG: Confidence = {confidence}")
        print(f"DEBUG: Project state = {json.dumps(project_state, indent=2)}")
    
    # 3. DECISION: Chat Mode vs Analysis Mode
    if confidence >= 0.75:
        # ─── ANALYSIS MODE ───
        print("DEBUG: ANALYSIS MODE triggered!")
        
        # Build rich description from extracted state
        desc_parts = []
        if project_state.get("project_type"):
            desc_parts.append(f"Project Type: {project_state['project_type']}")
        if project_state.get("industry"):
            desc_parts.append(f"Industry: {project_state['industry']}")
        if project_state.get("target_users"):
            desc_parts.append(f"Target Users: {project_state['target_users']}")
        if project_state.get("estimated_users_count"):
            desc_parts.append(f"Expected Users: {project_state['estimated_users_count']}")
        if project_state.get("budget_level"):
            desc_parts.append(f"Budget: {project_state['budget_level']}")
        if project_state.get("scalability_need"):
            desc_parts.append(f"Scalability: {project_state['scalability_need']}")
        if project_state.get("real_time_required") is not None:
            desc_parts.append(f"Real-time: {project_state['real_time_required']}")
        if project_state.get("data_storage_need"):
            desc_parts.append(f"Storage: {project_state['data_storage_need']}")
        if project_state.get("compliance_requirements"):
            reqs = project_state['compliance_requirements']
            if isinstance(reqs, list):
                desc_parts.append(f"Compliance: {', '.join(str(r) for r in reqs)}")
            else:
                desc_parts.append(f"Compliance: {reqs}")
        if project_state.get("region_preference"):
            desc_parts.append(f"Region: {project_state['region_preference']}")
        
        rich_description = "\n".join(desc_parts) if desc_parts else request.message
        
        # Normalize for AnalyzeRequest (handle non-string types safely)
        pt = str(project_state.get("project_type") or "").lower()
        if "student" in pt:
            project_type = "Student Project"
        elif "enterprise" in pt:
            project_type = "Enterprise System"
        else:
            project_type = "Startup MVP"
        
        bl = str(project_state.get("budget_level") or "").lower()
        if "high" in bl:
            budget = "High"
        elif "low" in bl or "no" in bl:
            budget = "Low"
        else:
            budget = "Medium"
        
        sn = str(project_state.get("scalability_need") or "").lower()
        if "high" in sn or "large" in sn:
            scale = "Large"
        elif "low" in sn or "small" in sn:
            scale = "Small"
        else:
            scale = "Moderate"
        
        analyze_req = AnalyzeRequest(
            projectIdea=rich_description,
            projectType=project_type,
            budgetLevel=budget,
            scale=scale,
            mode="rag"
        )
        
        try:
            analysis_result = analyze_with_rag(analyze_req)
        except Exception as e:
            print(f"DEBUG: analyze_with_rag CRASHED: {e}")
            analysis_result = {
                "recommended_services": [],
                "architecture_notes": f"Analysis failed: {str(e)}",
                "analysisMode": "Error"
            }
        
        history.append({"role": "assistant", "content": "I now have enough information. Generating your AWS architecture..."})
        update_session(session_id, history, state="analyzed", extracted_data=project_state)
        
        return ChatResponse(
            message="I now have enough information. Generating your AWS architecture...",
            sessionId=session_id,
            ready=True,
            analysis=analysis_result,
            debug_info=project_state
        )
    
    else:
        # ─── CHAT MODE ───
        print("DEBUG: CHAT MODE - asking follow-up questions")
        
        # Build messages with FULL history and system prompt
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        # Add full conversation history
        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})
        
        print(f"DEBUG: Sending {len(messages)} messages to Ollama (chat mode)")
        
        ai_response = call_ollama(messages, temperature=0.7)
        
        if not ai_response:
            ai_response = "I'd love to help design your AWS architecture. Could you tell me what you're building?"
        
        history.append({"role": "assistant", "content": ai_response})
        update_session(session_id, history, state="intake", extracted_data=project_state)
        
        return ChatResponse(
            message=ai_response,
            sessionId=session_id,
            ready=False,
            debug_info=project_state
        )
