#!/usr/bin/env python3
"""
AWS Advisor Chatbot - INTELLIGENT STATEFUL ENGINE (v2)
======================================================

LOOP BUG FIX:
-------------
The loop happens because:
1. Ollama is called without memory
2. Vague replies like "ok", "what" are treated as answers
3. No detection of repeated questions
4. Phase transitions happen even when user didn't answer

THIS VERSION FIXES IT BY:
1. Explicit state machine with ONE-WAY phase progression
2. Vague reply detection → rephrase question with examples
3. Strict validation before phase transition
4. Ollama gets INSTRUCTIONS, not decision power
5. Chat mode tracking: DISCOVERY, CLARIFICATION, DECISION, CHITCHAT

CONVERSATION STATE:
{
  "projectIdea": null,
  "projectType": null,
  "budget": null,
  "scale": null,
  "lastQuestion": null,
  "lastQuestionField": null,
  "chatMode": "DISCOVERY",
  "askedFields": []
}

FLOW:
1. User: "hi" → Bot: greets, asks what they want to build
2. User: "ok" → Bot: gives examples, rephrases
3. User: describes project → Bot: captures idea, asks type
4. User: vague reply → Bot: gives options (student/startup/enterprise)
5. User: answers → Bot: moves to budget
... continues until all 4 fields filled
6. Bot: runs rule engine, explains recommendation
7. User: follow-up questions → Bot: answers in DECISION mode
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
import traceback

# Import the deterministic rule engine
from deterministic_engine import analyze_project

# =============================================================================
# MESSAGE CLASSIFICATION
# =============================================================================

class MessageType(Enum):
    """Classify user messages to understand intent"""
    GREETING = "greeting"           # "hi", "hello"
    VAGUE = "vague"                 # "ok", "what", "idk", "suggest"
    ANSWER = "answer"               # Contains actual information
    QUESTION = "question"           # User asking something
    CHITCHAT = "chitchat"          # Off-topic conversation


class ChatMode(Enum):
    """Current conversation mode"""
    DISCOVERY = "discovery"         # Gathering project info
    CLARIFICATION = "clarification" # User confused, need to explain
    DECISION = "decision"           # Recommendation given, explaining choices
    CHITCHAT = "chitchat"          # Off-topic friendly chat


# =============================================================================
# CONVERSATION STATE
# =============================================================================

@dataclass
class ConversationState:
    """
    THE SOURCE OF TRUTH - Ollama cannot change this.
    Only the DecisionController can update this state.
    """
    session_id: str
    
    # Gathered information (None = not collected yet)
    project_idea: Optional[str] = None
    project_type: Optional[str] = None  # Student Project | Startup MVP | Enterprise
    budget: Optional[str] = None        # No Budget | Low | Medium | High
    scale: Optional[str] = None         # Small | Medium | Large
    
    # Tracking what we've asked
    last_question: Optional[str] = None
    last_question_field: Optional[str] = None  # What field were we asking about
    asked_fields: List[str] = field(default_factory=list)  # Fields we've asked about
    
    # Conversation mode
    chat_mode: ChatMode = ChatMode.DISCOVERY
    
    # Results
    recommendation: Optional[Dict] = None
    
    # History for context
    history: List[Dict[str, str]] = field(default_factory=list)
    
    def add_message(self, role: str, content: str):
        """Add message to history"""
        self.history.append({"role": role, "content": content})
    
    def is_complete(self) -> bool:
        """All required info gathered?"""
        return all([
            self.project_idea is not None,
            self.project_type is not None,
            self.budget is not None,
            self.scale is not None
        ])
    
    def get_next_missing_field(self) -> Optional[str]:
        """Get the FIRST missing field in order"""
        if self.project_idea is None:
            return "project_idea"
        if self.project_type is None:
            return "project_type"
        if self.budget is None:
            return "budget"
        if self.scale is None:
            return "scale"
        return None
    
    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "project_idea": self.project_idea,
            "project_type": self.project_type,
            "budget": self.budget,
            "scale": self.scale,
            "chat_mode": self.chat_mode.value,
            "is_complete": self.is_complete(),
            "recommendation": self.recommendation
        }


# Session storage
SESSIONS: Dict[str, ConversationState] = {}


# =============================================================================
# MESSAGE CLASSIFIER
# =============================================================================

class MessageClassifier:
    """Classify user messages to understand intent"""
    
    GREETING_PATTERNS = [
        r'^\s*(hi|hello|hey|sup|yo|hola|howdy)\s*!*\s*$',
        r'^\s*good\s+(morning|afternoon|evening|day)\s*!*\s*$',
        r'^\s*(hi|hello|hey)\s+(there|everyone|all)\s*!*\s*$'
    ]
    
    VAGUE_PATTERNS = [
        r'^\s*(ok|okay|k|kk)\s*$',
        r'^\s*(what|huh|eh)\s*\?*\s*$',
        r'^\s*(idk|i\s*don\'?t\s*know|not\s*sure)\s*$',
        r'^\s*(suggest|recommend|tell\s+me|show\s+me)\s*',
        r'^\s*(anything|something|whatever)\s*$',
        r'^\s*(help|guide|explain)\s*$',
        r'^\s*(umm|hmm|uh|err)\s*$'
    ]
    
    QUESTION_PATTERNS = [
        r'\?$',
        r'^\s*(what|why|how|when|where|who|which|can|could|would|should)',
        r'(what|why|how|when|where)\s+(is|are|do|does|did|will|would|should|can|could)'
    ]
    
    @staticmethod
    def classify(message: str) -> MessageType:
        """Classify message type"""
        msg = message.strip().lower()
        
        # Check greeting
        for pattern in MessageClassifier.GREETING_PATTERNS:
            if re.match(pattern, msg, re.IGNORECASE):
                return MessageType.GREETING
        
        # Check vague
        for pattern in MessageClassifier.VAGUE_PATTERNS:
            if re.search(pattern, msg, re.IGNORECASE):
                return MessageType.VAGUE
        
        # Check question
        for pattern in MessageClassifier.QUESTION_PATTERNS:
            if re.search(pattern, msg, re.IGNORECASE):
                return MessageType.QUESTION
        
        # If substantial message, likely an answer
        if len(msg.split()) >= 3:
            return MessageType.ANSWER
        
        # Default to chitchat
        return MessageType.CHITCHAT


# =============================================================================
# INFORMATION EXTRACTOR
# =============================================================================

class InformationExtractor:
    """Extract structured info from user messages (deterministic)"""
    
    PROJECT_TYPE_MAP = {
        "Student Project": [
            "student", "college", "university", "school", "academic", "assignment",
            "coursework", "thesis", "capstone", "class", "learn", "learning", "study"
        ],
        "Startup MVP": [
            "startup", "mvp", "minimum viable", "prototype", "launch", "founder",
            "entrepreneur", "business", "product", "market", "company", "startup"
        ],
        "Enterprise": [
            "enterprise", "corporate", "production", "large scale", "organization",
            "business critical", "mission critical", "professional", "commercial"
        ]
    }
    
    BUDGET_MAP = {
        "No Budget": [
            "no budget", "free", "zero", "nothing", "$0", "free tier", "no money",
            "broke", "student", "minimal", "can't pay", "without cost"
        ],
        "Low": [
            "low", "cheap", "affordable", "economical", "under 50", "under 100",
            "limited", "tight", "small budget", "modest"
        ],
        "Medium": [
            "medium", "moderate", "reasonable", "balanced", "100", "few hundred",
            "mid range", "average", "decent budget"
        ],
        "High": [
            "high", "expensive", "unlimited", "no limit", "whatever it takes",
            "money not", "well funded", "generous", "large budget"
        ]
    }
    
    SCALE_MAP = {
        "Small": [
            "small", "few", "demo", "prototype", "test", "personal", "handful",
            "under 100", "under 1000", "limited users", "just me", "tiny", "minimal"
        ],
        "Medium": [
            "medium", "moderate", "thousands", "growing", "1000", "10000",
            "few thousand", "some users", "decent", "average"
        ],
        "Large": [
            "large", "massive", "millions", "enterprise", "global", "huge",
            "100000", "100k", "million", "viral", "scale", "high traffic"
        ]
    }
    
    @staticmethod
    def extract(message: str, field: str) -> Optional[str]:
        """Extract specific field from message"""
        msg_lower = message.lower()
        
        if field == "project_type":
            for ptype, keywords in InformationExtractor.PROJECT_TYPE_MAP.items():
                if any(kw in msg_lower for kw in keywords):
                    return ptype
        
        elif field == "budget":
            for budget, keywords in InformationExtractor.BUDGET_MAP.items():
                if any(kw in msg_lower for kw in keywords):
                    return budget
        
        elif field == "scale":
            for scale, keywords in InformationExtractor.SCALE_MAP.items():
                if any(kw in msg_lower for kw in keywords):
                    return scale
        
        elif field == "project_idea":
            # Any substantial message with project keywords
            project_words = [
                "build", "create", "make", "develop", "app", "application",
                "website", "system", "platform", "service", "tool", "api"
            ]
            if len(msg_lower.split()) >= 3 and any(w in msg_lower for w in project_words):
                return message
        
        return None
    
    @staticmethod
    def extract_all(message: str) -> Dict[str, Optional[str]]:
        """Try to extract all fields from a single message"""
        return {
            "project_idea": InformationExtractor.extract(message, "project_idea"),
            "project_type": InformationExtractor.extract(message, "project_type"),
            "budget": InformationExtractor.extract(message, "budget"),
            "scale": InformationExtractor.extract(message, "scale")
        }


# =============================================================================
# DECISION CONTROLLER - The Brain
# =============================================================================

class DecisionController:
    """
    Makes ALL conversation flow decisions.
    Ollama is ONLY used to phrase responses naturally.
    
    CRITICAL: This prevents loops by:
    1. Checking message type FIRST
    2. Only updating state when answer is valid
    3. Tracking what was asked to avoid repeating
    4. Rephrasing with examples when user is vague
    """
    
    @staticmethod
    def decide_action(state: ConversationState, user_message: str) -> Dict[str, Any]:
        """
        THE BRAIN - Decides what to do next
        
        Returns:
            {
                "action": "greet" | "ask_field" | "rephrase_with_examples" | 
                         "give_recommendation" | "answer_question" | "chitchat",
                "field": "project_idea" | "project_type" | "budget" | "scale",
                "extracted_data": {...},
                "ollama_instruction": "..."
            }
        """
        
        # Step 1: Classify the message
        msg_type = MessageClassifier.classify(user_message)
        
        # Step 2: Try to extract information
        extracted = InformationExtractor.extract_all(user_message)
        
        # Step 3: Decide action based on state + message type
        
        # === GREETING ===
        if msg_type == MessageType.GREETING and len(state.history) == 0:
            return {
                "action": "greet",
                "ollama_instruction": "Greet the user warmly and ask what they want to build.",
                "extracted_data": {}
            }
        
        # === IN DISCOVERY MODE ===
        if state.chat_mode == ChatMode.DISCOVERY:
            
            # Check if user gave vague reply
            if msg_type == MessageType.VAGUE:
                missing_field = state.get_next_missing_field()
                return {
                    "action": "rephrase_with_examples",
                    "field": missing_field,
                    "ollama_instruction": f"The user seems confused. Rephrase the question about {missing_field} and give them examples.",
                    "extracted_data": {}
                }
            
            # Try to update state with extracted info
            updated = False
            for field, value in extracted.items():
                if value and getattr(state, field) is None:
                    setattr(state, field, value)
                    updated = True
            
            # Check if we're complete
            if state.is_complete():
                # Run rule engine
                result = analyze_project(
                    project_idea=state.project_idea,
                    project_type=state.project_type,
                    budget=state.budget,
                    expected_scale=state.scale
                )
                state.recommendation = result
                state.chat_mode = ChatMode.DECISION
                
                return {
                    "action": "give_recommendation",
                    "recommendation": result,
                    "ollama_instruction": "Explain these AWS recommendations conversationally. Focus on why these services fit their needs.",
                    "extracted_data": extracted
                }
            
            # Ask for next missing field
            missing_field = state.get_next_missing_field()
            
            # Don't ask same field twice in a row
            if missing_field == state.last_question_field and not updated:
                return {
                    "action": "rephrase_with_examples",
                    "field": missing_field,
                    "ollama_instruction": f"The user didn't answer the question about {missing_field}. Rephrase it differently with clear examples.",
                    "extracted_data": {}
                }
            
            state.last_question_field = missing_field
            if missing_field not in state.asked_fields:
                state.asked_fields.append(missing_field)
            
            return {
                "action": "ask_field",
                "field": missing_field,
                "ollama_instruction": f"Ask about {missing_field} naturally. Be friendly and clear.",
                "extracted_data": extracted
            }
        
        # === IN DECISION MODE (after recommendation) ===
        if state.chat_mode == ChatMode.DECISION:
            if msg_type == MessageType.QUESTION:
                return {
                    "action": "answer_question",
                    "ollama_instruction": f"Answer this question about the AWS recommendations: {user_message}",
                    "context": state.recommendation,
                    "extracted_data": {}
                }
        
        # === FALLBACK ===
        return {
            "action": "chitchat",
            "ollama_instruction": "Respond naturally and try to guide conversation back to AWS project planning.",
            "extracted_data": {}
        }


# =============================================================================
# OLLAMA INTEGRATION
# =============================================================================

class OllamaClient:
    """Call Ollama for natural language generation"""
    
    SYSTEM_PROMPT = """You are a friendly AWS Advisor chatbot.

You do NOT control conversation flow.
You do NOT ask random questions.
You do NOT repeat questions.

You ONLY:
- Respond naturally and warmly
- Rephrase questions the system tells you to ask
- Explain AWS recommendations clearly
- Handle greetings politely
- Help confused users with examples

CRITICAL RULES:
- When told to ask about a field, ask it clearly with examples
- When told to rephrase, make it simpler and give options
- When explaining recommendations, focus on WHY services were chosen
- NEVER invent AWS services or scores
- NEVER repeat a question you just asked

Be conversational, helpful, and guide users smoothly through the process."""
    
    @staticmethod
    def generate(instruction: str, context: Dict = None, history: List = None) -> str:
        """
        Generate response using Ollama.
        Ollama gets INSTRUCTIONS about what to say, not decision power.
        """
        
        # Build context for Ollama
        messages = [{"role": "system", "content": OllamaClient.SYSTEM_PROMPT}]
        
        # Add history if provided
        if history:
            messages.extend(history[-6:])  # Last 3 exchanges
        
        # Add the instruction
        instruction_with_context = instruction
        if context:
            instruction_with_context += f"\n\nContext: {json.dumps(context, indent=2)}"
        
        messages.append({"role": "user", "content": instruction_with_context})
        
        # Call Ollama
        try:
            req_data = {
                "model": "mistral",
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "top_p": 0.9
                }
            }
            
            req = urllib.request.Request(
                "http://localhost:11434/api/chat",
                data=json.dumps(req_data).encode(),
                headers={"Content-Type": "application/json"}
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode())
                return result["message"]["content"].strip()
        
        except Exception as e:
            print(f"⚠️  Ollama error: {e}")
            # Fallback responses based on instruction keywords
            if "greet" in instruction.lower():
                return "Hi there! 👋 What would you like to build today?"
            elif "project_idea" in instruction.lower():
                return "What kind of project do you have in mind? (e.g., mobile app, website, API, etc.)"
            elif "project_type" in instruction.lower():
                return "Is this a student project, startup MVP, or enterprise system?"
            elif "budget" in instruction.lower():
                return "What's your budget? (No budget/free tier, Low, Medium, or High)"
            elif "scale" in instruction.lower():
                return "How many users do you expect? (Small: <1000, Medium: 1K-100K, Large: 100K+)"
            elif "recommendation" in instruction.lower():
                return "Based on your requirements, here are my AWS recommendations!"
            else:
                return "Let me help you plan your AWS project. What do you want to build?"


# =============================================================================
# CONVERSATION MANAGER
# =============================================================================

class ConversationManager:
    """Main orchestrator"""
    
    @staticmethod
    def process_message(session_id: str, user_message: str) -> Dict[str, Any]:
        """
        Process a user message and return response
        
        Flow:
        1. Get/create session state
        2. Decide action (DecisionController)
        3. Generate natural response (Ollama)
        4. Update state
        5. Return response
        """
        
        # Get or create session
        if session_id not in SESSIONS:
            SESSIONS[session_id] = ConversationState(session_id=session_id)
        
        state = SESSIONS[session_id]
        
        # Add user message to history
        state.add_message("user", user_message)
        
        # Decide what to do
        decision = DecisionController.decide_action(state, user_message)
        
        # Generate natural response using Ollama
        bot_response = OllamaClient.generate(
            instruction=decision["ollama_instruction"],
            context=decision.get("context", decision.get("recommendation")),
            history=state.history
        )
        
        # Add bot response to history
        state.add_message("assistant", bot_response)
        
        # Build response
        response = {
            "message": bot_response,
            "sessionId": session_id,
            "state": state.to_dict(),
            "action": decision["action"]
        }
        
        # Include recommendation if complete
        if state.is_complete() and state.recommendation:
            response["recommendation"] = state.recommendation
        
        return response


# =============================================================================
# HTTP SERVER
# =============================================================================

class ChatbotHandler(BaseHTTPRequestHandler):
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_POST(self):
        if self.path == '/chat':
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode())
                
                user_message = data.get("message", "")
                session_id = data.get("sessionId", str(uuid.uuid4()))
                
                # Process message
                response = ConversationManager.process_message(session_id, user_message)
                
                # Send response
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(response).encode())
            
            except Exception as e:
                print(f"❌ Error: {e}")
                traceback.print_exc()
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
        
        elif self.path == '/reset':
            try:
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode())
                
                session_id = data.get("sessionId")
                if session_id and session_id in SESSIONS:
                    del SESSIONS[session_id]
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "reset"}).encode())
            
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
    
    def do_GET(self):
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy"}).encode())
    
    def log_message(self, format, *args):
        pass  # Suppress request logs


# =============================================================================
# MAIN
# =============================================================================

def main():
    port = 5001
    server = HTTPServer(('0.0.0.0', port), ChatbotHandler)
    
    print("\n" + "="*80)
    print("AWS ADVISOR - INTELLIGENT CHATBOT v2 (LOOP-FREE)")
    print("="*80)
    print(f"\nServer: http://localhost:{port}")
    print("\nENDPOINTS:")
    print("  POST /chat    → Send message")
    print("  POST /reset   → Reset session")
    print("  GET  /health  → Health check")
    print("\nFEATURES:")
    print("  ✅ Handles greetings naturally")
    print("  ✅ Detects vague replies, rephrases with examples")
    print("  ✅ Never repeats same question")
    print("  ✅ One-way phase progression (no loops)")
    print("  ✅ Ollama for natural language, not decisions")
    print("  ✅ Rule engine for AWS recommendations")
    print("\nPress Ctrl+C to stop.")
    print("="*80 + "\n")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped.")


if __name__ == "__main__":
    main()
