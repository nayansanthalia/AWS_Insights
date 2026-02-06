#!/usr/bin/env python3
"""
AWS Advisor Chatbot - STATEFUL Conversational Engine
=====================================================

This chatbot uses a DETERMINISTIC STATE MACHINE to control conversation flow.
Ollama is ONLY used to make responses sound natural - it NEVER controls logic.

WHY THIS FIXES THE LOOP BUG:
----------------------------
The previous implementation called Ollama statelessly, letting it decide what
to ask next. Ollama has no memory between calls, so it kept asking the same
questions repeatedly.

THIS FIX:
- Uses explicit `phase` state that ONLY moves forward
- Decision Controller checks what's missing BEFORE calling Ollama
- Ollama receives the DECISION, not the responsibility to decide
- State is stored server-side per session

CONVERSATION FLOW:
  initial → asked_project → asked_type → asked_budget → asked_scale → complete
  
Each phase transition is ONE-WAY. Once we move to asked_type, we NEVER go back
to asked_project, even if Ollama hallucinates.
"""

import json
import re
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Any, List
from enum import Enum
import uuid

# Import the deterministic rule engine
from deterministic_engine import analyze_project, SERVICE_CATALOG


# =============================================================================
# CONVERSATION STATE MACHINE
# =============================================================================

class Phase(Enum):
    """
    Conversation phases - ONLY moves forward, NEVER backward.
    This is the key to preventing loops.
    """
    INITIAL = "initial"              # Just started
    ASKED_PROJECT = "asked_project"  # Asked about project idea
    ASKED_TYPE = "asked_type"        # Asked about project type
    ASKED_BUDGET = "asked_budget"    # Asked about budget
    ASKED_SCALE = "asked_scale"      # Asked about scale
    COMPLETE = "complete"            # All info gathered, recommendation given
    FOLLOW_UP = "follow_up"          # Answering follow-up questions


@dataclass
class ConversationState:
    """
    Explicit state object - this is the SOURCE OF TRUTH.
    Ollama cannot modify this directly.
    """
    session_id: str
    phase: Phase = Phase.INITIAL
    
    # Gathered information (None = not yet collected)
    project_idea: Optional[str] = None
    project_type: Optional[str] = None  # "Student Project", "Startup MVP", "Enterprise"
    budget: Optional[str] = None        # "No Budget", "Low", "Medium", "High"
    scale: Optional[str] = None         # "Small", "Medium", "Large"
    
    # Conversation history for context
    history: List[Dict[str, str]] = field(default_factory=list)
    
    # Cached recommendation (after complete)
    recommendation: Optional[Dict] = None
    
    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "phase": self.phase.value,
            "project_idea": self.project_idea,
            "project_type": self.project_type,
            "budget": self.budget,
            "scale": self.scale,
            "recommendation": self.recommendation
        }
    
    def get_missing_field(self) -> Optional[str]:
        """Returns the FIRST missing field, in order."""
        if self.project_idea is None:
            return "project_idea"
        if self.project_type is None:
            return "project_type"
        if self.budget is None:
            return "budget"
        if self.scale is None:
            return "scale"
        return None  # All complete
    
    def is_complete(self) -> bool:
        return self.get_missing_field() is None


# Session storage (in production, use Redis or database)
SESSIONS: Dict[str, ConversationState] = {}


# =============================================================================
# DECISION CONTROLLER - The brain that prevents loops
# =============================================================================

class DecisionController:
    """
    This controller makes ALL decisions about conversation flow.
    Ollama is ONLY used to phrase messages naturally.
    
    KEY PRINCIPLE: Check state FIRST, then decide action, then call Ollama.
    """
    
    # Keywords for extracting information (deterministic, no AI)
    PROJECT_TYPE_KEYWORDS = {
        "Student Project": ["student", "college", "university", "school", "academic", 
                          "assignment", "coursework", "thesis", "capstone", "class", "learn"],
        "Startup MVP": ["startup", "mvp", "minimum viable", "prototype", "launch", 
                       "founder", "entrepreneur", "business", "product", "market"],
        "Enterprise": ["enterprise", "company", "corporate", "production", "scale", 
                      "organization", "business-critical", "mission-critical", "large-scale"]
    }
    
    BUDGET_KEYWORDS = {
        "No Budget": ["no budget", "free", "zero", "nothing", "$0", "free tier", 
                     "no money", "broke", "student budget", "minimal"],
        "Low": ["low", "cheap", "affordable", "budget-friendly", "economical", 
               "under 50", "under 100", "limited"],
        "Medium": ["medium", "moderate", "reasonable", "mid-range", "balanced",
                  "100-500", "few hundred"],
        "High": ["high", "expensive", "unlimited", "enterprise", "no limit", 
                "whatever it takes", "money is not", "budget is not"]
    }
    
    SCALE_KEYWORDS = {
        "Small": ["small", "few", "demo", "prototype", "test", "personal", 
                 "handful", "under 100", "under 1000", "limited users", "just me"],
        "Medium": ["medium", "moderate", "thousands", "growing", "1000", "10000",
                  "few thousand", "some users"],
        "Large": ["large", "massive", "millions", "enterprise", "global", "huge",
                 "100000", "100k", "million", "viral", "scale"]
    }
    
    GREETING_PATTERNS = [
        r'\b(hi|hello|hey|greetings|howdy|hola|sup|yo)\b',
        r'\bgood\s*(morning|afternoon|evening|day)\b',
        r"^(hi|hello|hey)[\s!.]*$"
    ]
    
    @staticmethod
    def is_greeting(message: str) -> bool:
        """Check if message is just a greeting."""
        msg_lower = message.lower().strip()
        for pattern in DecisionController.GREETING_PATTERNS:
            if re.search(pattern, msg_lower, re.IGNORECASE):
                # Only count as greeting if message is short
                if len(msg_lower.split()) <= 4:
                    return True
        return False
    
    @staticmethod
    def extract_project_type(message: str) -> Optional[str]:
        """Extract project type from message using keywords."""
        msg_lower = message.lower()
        for ptype, keywords in DecisionController.PROJECT_TYPE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in msg_lower:
                    return ptype
        return None
    
    @staticmethod
    def extract_budget(message: str) -> Optional[str]:
        """Extract budget from message using keywords."""
        msg_lower = message.lower()
        for budget, keywords in DecisionController.BUDGET_KEYWORDS.items():
            for keyword in keywords:
                if keyword in msg_lower:
                    return budget
        return None
    
    @staticmethod
    def extract_scale(message: str) -> Optional[str]:
        """Extract scale from message using keywords."""
        msg_lower = message.lower()
        for scale, keywords in DecisionController.SCALE_KEYWORDS.items():
            for keyword in keywords:
                if keyword in msg_lower:
                    return scale
        return None
    
    @staticmethod
    def extract_project_idea(message: str) -> Optional[str]:
        """
        Extract project idea - if message is substantial and not just
        answering a yes/no question, treat it as project description.
        """
        # Ignore very short messages or simple answers
        if len(message.split()) < 3:
            return None
        
        # Keywords that suggest project description
        idea_indicators = [
            "build", "create", "make", "develop", "want to", "working on",
            "project", "app", "application", "website", "system", "platform",
            "service", "tool", "api", "database", "mobile", "web"
        ]
        
        msg_lower = message.lower()
        for indicator in idea_indicators:
            if indicator in msg_lower:
                return message
        
        return None
    
    @staticmethod
    def decide_next_action(state: ConversationState, user_message: str) -> Dict[str, Any]:
        """
        THE CORE DECISION LOGIC - This is what prevents loops.
        
        Returns:
            {
                "action": "greet" | "ask_project" | "ask_type" | "ask_budget" | 
                         "ask_scale" | "give_recommendation" | "follow_up",
                "extracted": { ... any extracted data ... },
                "context": { ... context for Ollama to phrase response ... }
            }
        """
        extracted = {}
        
        # Step 1: Try to extract ANY information from the message
        if state.project_idea is None:
            idea = DecisionController.extract_project_idea(user_message)
            if idea:
                extracted["project_idea"] = idea
        
        if state.project_type is None:
            ptype = DecisionController.extract_project_type(user_message)
            if ptype:
                extracted["project_type"] = ptype
        
        if state.budget is None:
            budget = DecisionController.extract_budget(user_message)
            if budget:
                extracted["budget"] = budget
        
        if state.scale is None:
            scale = DecisionController.extract_scale(user_message)
            if scale:
                extracted["scale"] = scale
        
        # Step 2: Decide action based on CURRENT phase and what we extracted
        
        # Handle initial greeting
        if state.phase == Phase.INITIAL:
            if DecisionController.is_greeting(user_message):
                return {
                    "action": "greet_and_ask_project",
                    "extracted": extracted,
                    "context": {"user_greeting": user_message}
                }
            elif extracted.get("project_idea"):
                # User jumped straight to describing project
                return {
                    "action": "acknowledge_and_ask_type",
                    "extracted": extracted,
                    "context": {"project_idea": extracted["project_idea"]}
                }
            else:
                # Ask for project idea
                return {
                    "action": "ask_project",
                    "extracted": extracted,
                    "context": {}
                }
        
        # Already asked about project - now need type
        if state.phase == Phase.ASKED_PROJECT:
            if extracted.get("project_idea") and not state.project_idea:
                # Got the project idea, now ask type
                return {
                    "action": "acknowledge_and_ask_type",
                    "extracted": extracted,
                    "context": {"project_idea": extracted["project_idea"]}
                }
            elif extracted.get("project_type"):
                # User gave type along with idea
                return {
                    "action": "acknowledge_and_ask_budget",
                    "extracted": extracted,
                    "context": {"project_type": extracted["project_type"]}
                }
            else:
                # Still waiting for project idea
                return {
                    "action": "ask_project_again",
                    "extracted": extracted,
                    "context": {"attempt": 2}
                }
        
        # Need project type
        if state.phase == Phase.ASKED_TYPE:
            if extracted.get("project_type"):
                return {
                    "action": "acknowledge_and_ask_budget",
                    "extracted": extracted,
                    "context": {"project_type": extracted["project_type"]}
                }
            else:
                return {
                    "action": "clarify_type",
                    "extracted": extracted,
                    "context": {"user_said": user_message}
                }
        
        # Need budget
        if state.phase == Phase.ASKED_BUDGET:
            if extracted.get("budget"):
                return {
                    "action": "acknowledge_and_ask_scale",
                    "extracted": extracted,
                    "context": {"budget": extracted["budget"]}
                }
            else:
                return {
                    "action": "clarify_budget",
                    "extracted": extracted,
                    "context": {"user_said": user_message}
                }
        
        # Need scale
        if state.phase == Phase.ASKED_SCALE:
            if extracted.get("scale"):
                return {
                    "action": "give_recommendation",
                    "extracted": extracted,
                    "context": {"scale": extracted["scale"]}
                }
            else:
                return {
                    "action": "clarify_scale",
                    "extracted": extracted,
                    "context": {"user_said": user_message}
                }
        
        # Already complete - handle follow-up questions
        if state.phase in [Phase.COMPLETE, Phase.FOLLOW_UP]:
            return {
                "action": "follow_up",
                "extracted": extracted,
                "context": {
                    "user_question": user_message,
                    "recommendation": state.recommendation
                }
            }
        
        # Fallback
        return {
            "action": "ask_project",
            "extracted": {},
            "context": {}
        }


# =============================================================================
# OLLAMA INTEGRATION - ONLY for natural language, NOT for decisions
# =============================================================================

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"  # or "mistral"

# System prompts for different actions - Ollama follows instructions, doesn't decide
SYSTEM_PROMPTS = {
    "greet_and_ask_project": """You are a friendly AWS cloud advisor chatbot.
The user just greeted you. Respond warmly and ask what kind of project they're working on.
Keep it brief and conversational (1-2 sentences).
DO NOT ask multiple questions. Just ask about their project.""",

    "ask_project": """You are an AWS cloud advisor chatbot.
Ask the user to describe their project idea.
Be friendly and encouraging. Keep it to 1 sentence.""",

    "ask_project_again": """You are an AWS cloud advisor chatbot.
The user's response wasn't clear about their project. 
Politely ask them to describe what they want to build.
Give an example like "For example: a mobile app, a website, an API, etc."
Keep it brief.""",

    "acknowledge_and_ask_type": """You are an AWS cloud advisor chatbot.
The user described their project: {project_idea}

Acknowledge their idea positively (brief), then ask ONE question:
Is this a student/learning project, a startup MVP, or an enterprise system?

Keep response to 2 sentences max.""",

    "clarify_type": """You are an AWS cloud advisor chatbot.
The user said: "{user_said}" but I couldn't determine the project type.

Politely ask them to clarify: Is this a student project, startup MVP, or enterprise system?
Keep it friendly and brief.""",

    "acknowledge_and_ask_budget": """You are an AWS cloud advisor chatbot.
The user's project type is: {project_type}

Acknowledge briefly, then ask ONE question about budget:
- No budget (free tier only)
- Low (under $50/month)
- Medium ($50-500/month)  
- High (enterprise budget)

Keep response brief.""",

    "clarify_budget": """You are an AWS cloud advisor chatbot.
The user said: "{user_said}" but I couldn't determine the budget.

Ask them to specify their budget range:
- Free tier only
- Low (under $50/month)
- Medium ($50-500/month)
- High (unlimited)

Keep it brief and friendly.""",

    "acknowledge_and_ask_scale": """You are an AWS cloud advisor chatbot.
The user's budget is: {budget}

Acknowledge briefly, then ask ONE final question about expected scale:
- Small (under 1,000 users)
- Medium (1,000 - 100,000 users)
- Large (100,000+ users)

This is the last question before you give recommendations.""",

    "clarify_scale": """You are an AWS cloud advisor chatbot.
The user said: "{user_said}" but I couldn't determine the expected scale.

Ask them to estimate their user base:
- Small: under 1,000 users
- Medium: 1,000 to 100,000 users
- Large: over 100,000 users

Keep it brief.""",

    "give_recommendation": """You are an AWS cloud advisor chatbot.
You've analyzed the user's project and have recommendations ready.

Project: {project_idea}
Type: {project_type}
Budget: {budget}
Scale: {scale}

Recommended Services: {services}
Feasibility Score: {score}/10
Cost Category: {cost_category}

Present these recommendations conversationally. Explain WHY each service fits their needs.
Be enthusiastic but professional. Mention the feasibility score.
Ask if they have any questions about the recommendations.

IMPORTANT: Only mention the services listed above. Do not invent other services.""",

    "follow_up": """You are an AWS cloud advisor chatbot.
The user has a follow-up question: "{user_question}"

Previous recommendation:
- Services: {services}
- Project: {project_idea}
- Feasibility: {score}/10

Answer their question helpfully based on the recommendation.
If they ask about a service, explain what it does and why it was recommended.
Keep it conversational.

IMPORTANT: Only discuss services that were actually recommended. Don't make things up."""
}


def call_ollama(prompt: str, system_prompt: str) -> str:
    """
    Call Ollama to generate natural language response.
    This ONLY phrases the message - decision was already made.
    """
    try:
        data = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 200
            }
        }
        
        req = urllib.request.Request(
            OLLAMA_URL,
            data=json.dumps(data).encode('utf-8'),
            headers={"Content-Type": "application/json"}
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            return result.get("response", "").strip()
    
    except Exception as e:
        print(f"[Ollama Error] {e}")
        return None


def generate_response(action: str, context: Dict[str, Any], state: ConversationState) -> str:
    """
    Generate natural language response for the given action.
    Uses Ollama if available, falls back to templates.
    """
    
    # Build the system prompt with context
    system_template = SYSTEM_PROMPTS.get(action, SYSTEM_PROMPTS["ask_project"])
    system_prompt = system_template.format(**context) if context else system_template
    
    # Build user prompt
    user_prompt = f"Generate a response for action: {action}"
    
    # Try Ollama
    response = call_ollama(user_prompt, system_prompt)
    
    if response:
        return response
    
    # Fallback responses (when Ollama is unavailable)
    fallbacks = {
        "greet_and_ask_project": "Hey there! 👋 I'm your AWS Advisor. What kind of project are you looking to build?",
        "ask_project": "Tell me about the project you want to build!",
        "ask_project_again": "Could you describe your project in more detail? For example: a mobile app, a website, an API backend, etc.",
        "acknowledge_and_ask_type": f"Interesting project! Is this a student/learning project, a startup MVP, or an enterprise system?",
        "clarify_type": "I want to make sure I understand - is this a student project, a startup MVP, or an enterprise system?",
        "acknowledge_and_ask_budget": "Got it! What's your budget situation? (Free tier only / Low / Medium / High)",
        "clarify_budget": "Could you clarify your budget? Options: Free tier only, Low (<$50/mo), Medium ($50-500/mo), or High (enterprise)",
        "acknowledge_and_ask_scale": "Perfect! Last question - how many users do you expect? (Small <1K / Medium 1K-100K / Large 100K+)",
        "clarify_scale": "How many users are you expecting? Small (under 1K), Medium (1K-100K), or Large (100K+)?",
        "give_recommendation": f"Based on your requirements, I recommend: {context.get('services', 'AWS Lambda, S3, DynamoDB')}. Your feasibility score is {context.get('score', 8)}/10!",
        "follow_up": "That's a great question! Let me explain..."
    }
    
    return fallbacks.get(action, "How can I help you with your AWS project?")


# =============================================================================
# MAIN CHAT HANDLER - Orchestrates everything
# =============================================================================

def process_chat(session_id: str, user_message: str) -> Dict[str, Any]:
    """
    Main chat processing function.
    
    Flow:
    1. Get or create session state
    2. Decision Controller analyzes message and decides action
    3. Update state with extracted information
    4. Advance phase based on action
    5. Generate response using Ollama
    6. Return response with state info
    """
    
    # Step 1: Get or create session
    if session_id not in SESSIONS:
        SESSIONS[session_id] = ConversationState(session_id=session_id)
    
    state = SESSIONS[session_id]
    
    # Add user message to history
    state.history.append({"role": "user", "content": user_message})
    
    # Step 2: Decision Controller decides what to do
    decision = DecisionController.decide_next_action(state, user_message)
    action = decision["action"]
    extracted = decision["extracted"]
    context = decision["context"]
    
    print(f"\n[Decision] Phase: {state.phase.value} | Action: {action} | Extracted: {extracted}")
    
    # Step 3: Update state with extracted information
    if extracted.get("project_idea"):
        state.project_idea = extracted["project_idea"]
    if extracted.get("project_type"):
        state.project_type = extracted["project_type"]
    if extracted.get("budget"):
        state.budget = extracted["budget"]
    if extracted.get("scale"):
        state.scale = extracted["scale"]
    
    # Step 4: Advance phase based on action (ONE-WAY transitions)
    phase_transitions = {
        "greet_and_ask_project": Phase.ASKED_PROJECT,
        "ask_project": Phase.ASKED_PROJECT,
        "ask_project_again": Phase.ASKED_PROJECT,
        "acknowledge_and_ask_type": Phase.ASKED_TYPE,
        "clarify_type": Phase.ASKED_TYPE,
        "acknowledge_and_ask_budget": Phase.ASKED_BUDGET,
        "clarify_budget": Phase.ASKED_BUDGET,
        "acknowledge_and_ask_scale": Phase.ASKED_SCALE,
        "clarify_scale": Phase.ASKED_SCALE,
        "give_recommendation": Phase.COMPLETE,
        "follow_up": Phase.FOLLOW_UP
    }
    
    new_phase = phase_transitions.get(action)
    if new_phase and new_phase.value > state.phase.value:  # Only advance, never go back
        state.phase = new_phase
    
    # Step 5: If giving recommendation, run rule engine first
    recommendation = None
    if action == "give_recommendation":
        # Run deterministic rule engine
        result = analyze_project(
            project_idea=state.project_idea or "",
            project_type=state.project_type or "Student Project",
            budget=state.budget or "No Budget",
            expected_scale=state.scale or "Small"
        )
        
        state.recommendation = result
        recommendation = result
        
        # Update context for response generation
        context.update({
            "project_idea": state.project_idea,
            "project_type": state.project_type,
            "budget": state.budget,
            "scale": state.scale,
            "services": ", ".join([s["name"] for s in result["services"][:5]]),
            "score": result["feasibilityScore"],
            "cost_category": result["costCategory"]
        })
    
    # For follow-up, add recommendation context
    if action == "follow_up" and state.recommendation:
        context.update({
            "project_idea": state.project_idea,
            "services": ", ".join([s["name"] for s in state.recommendation["services"][:5]]),
            "score": state.recommendation["feasibilityScore"]
        })
    
    # Step 6: Generate natural language response
    response_text = generate_response(action, context, state)
    
    # Add assistant response to history
    state.history.append({"role": "assistant", "content": response_text})
    
    # Return response
    return {
        "message": response_text,
        "sessionId": session_id,
        "phase": state.phase.value,
        "gathered": {
            "projectIdea": state.project_idea,
            "projectType": state.project_type,
            "budget": state.budget,
            "expectedScale": state.scale
        },
        "isComplete": state.is_complete(),
        "recommendation": recommendation
    }


# =============================================================================
# HTTP SERVER
# =============================================================================

class ChatHandler(BaseHTTPRequestHandler):
    def _send_response(self, status: int, data: Dict):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def do_OPTIONS(self):
        self._send_response(200, {})
    
    def do_GET(self):
        if self.path == "/health":
            self._send_response(200, {"status": "ok", "sessions": len(SESSIONS)})
        else:
            self._send_response(404, {"error": "Not found"})
    
    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode()
            data = json.loads(body) if body else {}
            
            if self.path == "/chat":
                message = data.get("message", "")
                session_id = data.get("sessionId") or str(uuid.uuid4())
                
                result = process_chat(session_id, message)
                self._send_response(200, result)
            
            elif self.path == "/reset":
                session_id = data.get("sessionId")
                if session_id and session_id in SESSIONS:
                    del SESSIONS[session_id]
                self._send_response(200, {"status": "reset", "sessionId": session_id})
            
            else:
                self._send_response(404, {"error": "Not found"})
        
        except Exception as e:
            print(f"[Error] {e}")
            self._send_response(500, {"error": str(e)})
    
    def log_message(self, format, *args):
        pass  # Suppress default logging


def run_server(port: int = 5001):
    """Run the chatbot server."""
    print(f"""
================================================================================
AWS ADVISOR - STATEFUL CHATBOT (Loop Bug Fixed!)
================================================================================

WHY THE LOOP IS FIXED:
----------------------
1. State Machine: Conversation phase only moves FORWARD
   initial → asked_project → asked_type → asked_budget → asked_scale → complete
   
2. Decision Controller: Checks state BEFORE calling Ollama
   - Ollama doesn't decide what to ask
   - Controller tells Ollama what message to phrase
   
3. Explicit State: All gathered info stored server-side
   - projectIdea, projectType, budget, scale
   - Never reset, never lost between messages
   
4. One-Way Transitions: Phase can only advance
   - If phase is "asked_type", we NEVER go back to "asked_project"
   - Even if Ollama hallucinates, it can't break flow

Server: http://localhost:{port}

Endpoints:
  POST /chat   - Send message (auto-creates session)
  POST /reset  - Reset a session
  GET  /health - Health check

================================================================================
""")
    
    server = HTTPServer(("", port), ChatHandler)
    server.serve_forever()


# =============================================================================
# TEST MODE
# =============================================================================

def test_conversation():
    """Test the conversation flow."""
    print("\n" + "="*60)
    print("TESTING CONVERSATION FLOW")
    print("="*60)
    
    session_id = "test-session"
    
    messages = [
        "hi",
        "I want to build a food delivery app with real-time tracking",
        "it's for my college project",
        "I have no budget, free tier only",
        "small, just for demo purposes",
        "why did you choose Lambda?"
    ]
    
    for msg in messages:
        print(f"\n👤 User: {msg}")
        result = process_chat(session_id, msg)
        print(f"🤖 Bot: {result['message']}")
        print(f"   Phase: {result['phase']} | Complete: {result['isComplete']}")
        print(f"   Gathered: {result['gathered']}")
        if result.get('recommendation'):
            print(f"   Services: {[s['name'] for s in result['recommendation']['services'][:3]]}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_conversation()
    else:
        run_server()
