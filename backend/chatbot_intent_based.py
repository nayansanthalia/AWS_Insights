#!/usr/bin/env python3
"""
AWS Advisor Chatbot - INTENT-BASED (No Loops)
==============================================

REDESIGNED ARCHITECTURE:
- Intent detection FIRST, step progression SECOND
- Never forces next step if input is unclear
- Tracks last question to prevent repetition
- Ollama generates natural replies (not overridden)
- Rule engine only validates, doesn't control flow

CONVERSATION PHILOSOPHY:
"Understand first, ask second, never repeat"
"""

import json
import re
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from enum import Enum
import uuid
import traceback

from deterministic_engine import analyze_project

# =============================================================================
# INTENT SYSTEM
# =============================================================================

class UserIntent(Enum):
    """What the user is trying to communicate"""
    GREETING = "greeting"                   # "hi", "hello"
    CONFUSION = "confusion"                 # "what", "huh", "explain"
    VAGUE_REQUEST = "vague_request"        # "suggest something", "help me"
    PROJECT_DESCRIPTION = "project_desc"    # Describes what they want to build
    PROVIDING_INFO = "providing_info"       # Answers a question with info
    QUESTION = "question"                   # Asking about recommendations
    ACKNOWLEDGMENT = "acknowledgment"       # "ok", "sure", "yes"
    CHITCHAT = "chitchat"                  # Off-topic


class IntentDetector:
    """Detects user intent from messages"""
    
    GREETING_PATTERNS = [
        r'^\s*(hi|hello|hey|sup|yo|hola|howdy)\s*!*\s*$',
        r'^\s*(hi|hello|hey)\s+(there|everyone|all|guys?)\s*!*\s*$',
        r'^\s*good\s+(morning|afternoon|evening|day)\s*!*\s*$',
        r'^\s*(greetings|salutations)\s*!*\s*$',
    ]
    
    CONFUSION_PATTERNS = [
        r'^\s*(what|huh|eh)\s*\?*\s*$',
        r'^\s*(what|how|why)\s+(do|does|should|can)\s+(i|you)',
        r'(explain|clarify|not sure|confused|don\'t understand)',
    ]
    
    VAGUE_REQUEST_PATTERNS = [
        r'(suggest|recommend|help|guide|show|tell)\s+(me|something)',
        r'^\s*(anything|something|whatever|idk|i don\'t know)\s*$',
        r'(give|show)\s+me\s+(ideas|examples|options)',
    ]
    
    PROJECT_KEYWORDS = [
        "build", "create", "make", "develop", "design", "want to",
        "app", "application", "website", "system", "platform", "service",
        "api", "database", "mobile", "web", "backend", "frontend"
    ]
    
    ACKNOWLEDGMENT_PATTERNS = [
        r'^\s*(ok|okay|sure|yes|yeah|yep|alright|fine|got it|k|kk)\s*!*\s*$',
    ]
    
    @staticmethod
    def detect(message: str, conversation_history: List[Dict]) -> UserIntent:
        """Detect user intent from message and context"""
        msg = message.strip().lower()
        
        # Greeting (first message or explicit greeting)
        # Check if it's early in conversation (before user message is added)
        if len(conversation_history) == 0:  # Very first message
            for pattern in IntentDetector.GREETING_PATTERNS:
                if re.match(pattern, msg, re.IGNORECASE):
                    return UserIntent.GREETING
        
        # Also check for explicit greetings at any time
        for pattern in IntentDetector.GREETING_PATTERNS:
            if re.match(pattern, msg, re.IGNORECASE) and len(msg.split()) <= 3:
                return UserIntent.GREETING
        
        # Confusion
        for pattern in IntentDetector.CONFUSION_PATTERNS:
            if re.search(pattern, msg, re.IGNORECASE):
                return UserIntent.CONFUSION
        
        # Vague request
        for pattern in IntentDetector.VAGUE_REQUEST_PATTERNS:
            if re.search(pattern, msg, re.IGNORECASE):
                return UserIntent.VAGUE_REQUEST
        
        # Acknowledgment (just "ok" or "yes")
        for pattern in IntentDetector.ACKNOWLEDGMENT_PATTERNS:
            if re.match(pattern, msg, re.IGNORECASE):
                return UserIntent.ACKNOWLEDGMENT
        
        # Project description (has project keywords)
        if any(kw in msg for kw in IntentDetector.PROJECT_KEYWORDS):
            return UserIntent.PROJECT_DESCRIPTION
        
        # Question (ends with ?)
        if msg.endswith('?'):
            return UserIntent.QUESTION
        
        # Providing info (substantial message with some context)
        if len(msg.split()) >= 2:  # Lowered from 3 to catch shorter inputs
            return UserIntent.PROVIDING_INFO
        
        return UserIntent.CHITCHAT


# =============================================================================
# INFORMATION EXTRACTION
# =============================================================================

class InfoExtractor:
    """Extract structured data from messages"""
    
    PATTERNS = {
        "project_type": {
            "Student Project": ["student", "college", "university", "school", "academic", 
                              "class", "assignment", "learning", "study"],
            "Startup MVP": ["startup", "mvp", "prototype", "launch", "business", 
                          "entrepreneur", "product"],
            "Enterprise": ["enterprise", "corporate", "production", "professional", 
                          "company", "business critical"],
        },
        "budget": {
            "No Budget": ["no budget", "free", "zero", "$0", "free tier", "no money"],
            "Low": ["low", "cheap", "affordable", "under 100", "limited"],
            "Medium": ["medium", "moderate", "reasonable", "few hundred"],
            "High": ["high", "expensive", "unlimited", "well funded"],
        },
        "scale": {
            "Small": ["small", "few", "demo", "prototype", "under 1000", "personal"],
            "Medium": ["medium", "thousands", "1000", "10000", "growing"],
            "Large": ["large", "massive", "millions", "100k", "enterprise"],
        },
    }
    
    @staticmethod
    def extract_field(message: str, field_name: str) -> Optional[str]:
        """Extract a specific field from message"""
        if field_name not in InfoExtractor.PATTERNS:
            return None
        
        msg_lower = message.lower()
        for value, keywords in InfoExtractor.PATTERNS[field_name].items():
            if any(kw in msg_lower for kw in keywords):
                return value
        return None
    
    @staticmethod
    def extract_all(message: str) -> Dict[str, Optional[str]]:
        """Extract all possible fields"""
        result = {
            "project_type": InfoExtractor.extract_field(message, "project_type"),
            "budget": InfoExtractor.extract_field(message, "budget"),
            "scale": InfoExtractor.extract_field(message, "scale"),
        }
        
        # Extract project idea if it looks like a description
        msg_lower = message.lower()
        if len(msg_lower.split()) >= 5 and any(kw in msg_lower for kw in IntentDetector.PROJECT_KEYWORDS):
            result["project_idea"] = message
        
        return result


# =============================================================================
# CONVERSATION STATE
# =============================================================================

@dataclass
class ConversationState:
    """Immutable conversation state"""
    session_id: str
    
    # Gathered information
    project_idea: Optional[str] = None
    project_type: Optional[str] = None
    budget: Optional[str] = None
    scale: Optional[str] = None
    
    # Loop prevention
    last_bot_question: Optional[str] = None
    last_user_intent: Optional[str] = None
    questions_asked: List[str] = field(default_factory=list)
    
    # Context
    history: List[Dict[str, str]] = field(default_factory=list)
    recommendation: Optional[Dict] = None
    
    def is_complete(self) -> bool:
        """All required info gathered?"""
        return all([
            self.project_idea,
            self.project_type,
            self.budget,
            self.scale
        ])
    
    def get_next_missing_field(self) -> Optional[str]:
        """What's the next missing field?"""
        if not self.project_idea:
            return "project_idea"
        if not self.project_type:
            return "project_type"
        if not self.budget:
            return "budget"
        if not self.scale:
            return "scale"
        return None
    
    def already_asked(self, field: str) -> bool:
        """Did we already ask about this field?"""
        return field in self.questions_asked
    
    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "project_idea": self.project_idea,
            "project_type": self.project_type,
            "budget": self.budget,
            "scale": self.scale,
            "is_complete": self.is_complete(),
            "recommendation": self.recommendation,
        }


# Session storage
SESSIONS: Dict[str, ConversationState] = {}


# =============================================================================
# OLLAMA INTEGRATION
# =============================================================================

class OllamaClient:
    """Natural language generation with Ollama"""
    
    SYSTEM_PROMPT = """You are a friendly AWS Advisor chatbot assistant.

Your personality:
- Warm, helpful, and conversational
- Expert in AWS services but explain things simply
- Patient and encouraging
- Use emojis occasionally (not too many)

Your role:
- Help users find the right AWS services for their projects
- Ask questions naturally to understand their needs
- Provide clear, actionable recommendations
- Never be robotic or repetitive

Guidelines:
- Keep responses concise (2-3 sentences usually)
- Be encouraging and positive
- Use natural language, not formal templates
- When asking questions, provide context
- When confused input, gently guide the user

Remember: You're a helpful friend, not a form wizard!"""

    @staticmethod
    def generate(context: str, user_message: str = "", history: List[Dict] = None) -> str:
        """Generate natural response using Ollama"""
        try:
            messages = [{"role": "system", "content": OllamaClient.SYSTEM_PROMPT}]
            
            # Add recent history for context
            if history:
                messages.extend(history[-6:])  # Last 3 exchanges
            
            # Add the context/instruction
            if user_message:
                messages.append({"role": "user", "content": user_message})
            
            messages.append({"role": "system", "content": context})
            
            req_data = {
                "model": "llama3",
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.8,
                    "top_p": 0.9,
                    "num_predict": 150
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
            return None  # Will use fallback


# =============================================================================
# OLLAMA INTEGRATION
# =============================================================================

class OllamaGenerator:
    """Generate natural responses using Ollama"""
    
    @staticmethod
    def generate(prompt: str, context: str = "") -> Optional[str]:
        """Generate response using Ollama"""
        try:
            system_prompt = """You are a friendly AWS Advisor chatbot. Keep responses:
- Short and conversational (2-3 sentences max)
- Helpful and encouraging
- Focused on AWS cloud services
- Clear and simple language"""
            
            full_prompt = f"{system_prompt}\n\nContext: {context}\n\nUser: {prompt}\n\nRespond naturally:"
            
            req_data = {
                "model": "llama3",
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_predict": 100
                }
            }
            
            req = urllib.request.Request(
                "http://localhost:11434/api/generate",
                data=json.dumps(req_data).encode(),
                headers={"Content-Type": "application/json"}
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode())
                return result.get("response", "").strip()
        
        except Exception as e:
            # Ollama not available, return None to use fallback
            return None


# =============================================================================
# RESPONSE GENERATOR
# =============================================================================

class ResponseGenerator:
    """Generate natural conversational responses"""
    
    PROJECT_SUGGESTIONS = [
        "a mobile app with user authentication and cloud storage",
        "a REST API backend with a database for data management",
        "a serverless web application with real-time features",
        "an e-commerce platform with payment processing",
        "a data analytics dashboard with visualizations",
    ]
    
    @staticmethod
    def for_greeting(history: List[Dict] = None) -> str:
        """Response to greeting"""
        context = (
            "The user just greeted you. Greet them warmly and briefly explain that you're an AWS Advisor "
            "who helps find the perfect AWS services for their project. Ask what they'd like to build "
            "in a friendly, conversational way. Mention they can describe their idea or ask for suggestions."
        )
        
        response = OllamaClient.generate(context, history=history)
        
        if response:
            return response
        
        # Fallback
        return (
            "Hi there! 👋 I'm your AWS Advisor. I help you find the perfect AWS services "
            "for your project.\n\n"
            "What would you like to build? You can describe your idea, or I can suggest some options!"
        )
    
    @staticmethod
    def for_confusion(last_question: str, user_message: str, history: List[Dict] = None) -> str:
        """Response to confusion"""
        context = (
            f"The user seems confused and said: '{user_message}'. "
            f"The last question you asked was: '{last_question}'. "
            "Gently clarify what you're asking for. Give 2-3 simple examples. "
            "Be encouraging and patient. Keep it conversational and friendly."
        )
        
        response = OllamaClient.generate(context, user_message, history)
        
        if response:
            return response
        
        # Fallback
        if "project" in last_question.lower():
            return (
                "No worries! Let me clarify. I'm asking what kind of project you'd like to build. "
                "For example:\n"
                "• A mobile app\n"
                "• A website or web app\n"
                "• An API or backend service\n\n"
                "Just describe your idea in simple terms!"
            )
        return "Let me rephrase that. " + last_question
    
    @staticmethod
    def for_vague_request(user_message: str, history: List[Dict] = None) -> str:
        """Response to vague request like 'suggest something'"""
        context = (
            f"The user said: '{user_message}' - they want suggestions. "
            "Suggest 3 popular AWS project ideas in a friendly way. "
            "Make the suggestions concrete and appealing. "
            "Then ask which one interests them or if they have their own idea. "
            "Keep it conversational and enthusiastic!"
        )
        
        response = OllamaClient.generate(context, user_message, history)
        
        if response:
            return response
        
        # Fallback
        suggestions = "\n".join(f"• {s}" for s in ResponseGenerator.PROJECT_SUGGESTIONS[:3])
        return (
            "Sure! Here are some popular project ideas:\n\n"
            f"{suggestions}\n\n"
            "Which one sounds interesting, or would you like to tell me your own idea?"
        )
    
    @staticmethod
    def for_acknowledgment(next_field: str, history: List[Dict] = None) -> str:
        """Response to acknowledgment like 'ok'"""
        context = (
            f"The user acknowledged. Now you need to ask about: {next_field}. "
            "Ask the question naturally and conversationally. "
            "If it's budget, mention options like: no budget/free tier, low, medium, high. "
            "If it's scale, mention: small (<1K users), medium (1K-100K), large (100K+). "
            "If it's project type, mention: student project, startup MVP, or enterprise system. "
            "Keep it friendly and concise!"
        )
        
        response = OllamaClient.generate(context, history=history)
        
        if response:
            return response
        
        # Fallback
        if next_field == "project_idea":
            return "Great! What project would you like to build?"
        elif next_field == "project_type":
            return "Perfect! Is this a student project, startup MVP, or enterprise system?"
        elif next_field == "budget":
            return "Got it! What's your budget? (No budget/free tier, Low, Medium, or High)"
        elif next_field == "scale":
            return "Understood! How many users do you expect? (Small: <1K, Medium: 1K-100K, Large: 100K+)"
        return "Let me know more details!"
    
    @staticmethod
    def ask_field(field: str, context_info: str = None, history: List[Dict] = None) -> str:
        """Ask about a specific field"""
        context = (
            f"You need to ask about: {field}. "
            f"{'Context: ' + context_info if context_info else ''} "
            "Ask the question naturally and conversationally. "
            "Provide clear options or examples to help the user. "
            "Be friendly and encouraging!"
        )
        
        if field == "project_type":
            context += " Options: student project, startup MVP, or enterprise system."
        elif field == "budget":
            context += " Options: no budget (free tier), low ($0-100/mo), medium ($100-500/mo), high (unlimited)."
        elif field == "scale":
            context += " Options: small (<1K users), medium (1K-100K users), large (100K+ users)."
        
        response = OllamaClient.generate(context, history=history)
        
        if response:
            return response
        
        # Fallback
        if field == "project_idea":
            return "What kind of project would you like to build? (e.g., mobile app, website, API, etc.)"
        elif field == "project_type":
            return "Sounds great! Is this a **student project**, **startup MVP**, or **enterprise system**?"
        elif field == "budget":
            return (
                "What's your budget situation?\n"
                "• No budget (free tier only)\n"
                "• Low ($0-100/month)\n"
                "• Medium ($100-500/month)\n"
                "• High (no limit)"
            )
        elif field == "scale":
            return (
                "How many users do you expect?\n"
                "• Small (under 1,000 users)\n"
                "• Medium (1,000-100,000 users)\n"
                "• Large (100,000+ users)"
            )
        return "Tell me more!"
    
    @staticmethod
    def acknowledge_and_continue(extracted_field: str, extracted_value: str, next_field: str, history: List[Dict] = None) -> str:
        """Acknowledge extracted info and ask next question"""
        context = (
            f"The user just told you: {extracted_field} = {extracted_value}. "
            f"Acknowledge this briefly and naturally, then ask about {next_field}. "
            "Be conversational and smooth in the transition. "
            "Keep it concise - one sentence to acknowledge, then ask the next question."
        )
        
        if next_field == "budget":
            context += " Ask about their budget with options."
        elif next_field == "scale":
            context += " Ask about expected number of users."
        elif next_field == "project_type":
            context += " Ask if it's a student project, startup, or enterprise."
        
        response = OllamaClient.generate(context, history=history)
        
        if response:
            return response
        
        # Fallback
        acknowledgments = {
            "project_type": f"Got it, a {extracted_value}! ",
            "budget": f"Perfect, {extracted_value} budget. ",
            "scale": f"Understood, {extracted_value} scale. ",
        }
        
        ack = acknowledgments.get(extracted_field, "Thanks! ")
        next_q = ResponseGenerator.ask_field(next_field)
        
        return ack + next_q


# =============================================================================
# INTENT-BASED CONTROLLER
# =============================================================================

class IntentBasedController:
    """
    Intent-based conversation controller
    
    Philosophy:
    1. Detect intent FIRST
    2. Handle intent appropriately
    3. Extract info if present
    4. Only ask next question if we should
    5. NEVER repeat same question
    """
    
    @staticmethod
    def process(state: ConversationState, user_message: str) -> Dict[str, Any]:
        """
        Process user message based on intent
        
        Returns response dict with:
        - message: what to say
        - state_updates: what to update
        - action: what we did
        """
        
        # Step 1: Detect intent
        intent = IntentDetector.detect(user_message, state.history)
        
        # Step 2: Extract information
        extracted = InfoExtractor.extract_all(user_message)
        
        # Step 3: Handle based on intent
        
        # === GREETING ===
        if intent == UserIntent.GREETING:
            return {
                "message": ResponseGenerator.for_greeting(state.history),
                "state_updates": {
                    "last_user_intent": "greeting"
                },
                "action": "greeted"
            }
        
        # === CONFUSION ===
        if intent == UserIntent.CONFUSION:
            last_q = state.last_bot_question or "What would you like to build?"
            return {
                "message": ResponseGenerator.for_confusion(last_q, user_message, state.history),
                "state_updates": {
                    "last_user_intent": "confusion"
                },
                "action": "clarified"
            }
        
        # === VAGUE REQUEST ===
        if intent == UserIntent.VAGUE_REQUEST:
            return {
                "message": ResponseGenerator.for_vague_request(user_message, state.history),
                "state_updates": {
                    "last_user_intent": "vague_request"
                },
                "action": "suggested"
            }
        
        # === ACKNOWLEDGMENT ===
        if intent == UserIntent.ACKNOWLEDGMENT:
            # Just "ok" - ask next question
            next_field = state.get_next_missing_field()
            if next_field and not state.already_asked(next_field):
                msg = ResponseGenerator.for_acknowledgment(next_field, state.history)
                return {
                    "message": msg,
                    "state_updates": {
                        "last_user_intent": "acknowledgment",
                        "last_bot_question": msg,
                        "questions_asked": state.questions_asked + [next_field]
                    },
                    "action": "asked_field"
                }
        
        # === PROJECT DESCRIPTION or PROVIDING INFO ===
        if intent in [UserIntent.PROJECT_DESCRIPTION, UserIntent.PROVIDING_INFO]:
            # Try to extract info
            updates = {}
            extracted_something = False
            
            for field, value in extracted.items():
                if value and getattr(state, field) is None:
                    updates[field] = value
                    extracted_something = True
            
            # Update state with extracted info
            if extracted_something:
                # Check if complete
                temp_state = ConversationState(
                    session_id=state.session_id,
                    project_idea=updates.get("project_idea", state.project_idea),
                    project_type=updates.get("project_type", state.project_type),
                    budget=updates.get("budget", state.budget),
                    scale=updates.get("scale", state.scale),
                    questions_asked=state.questions_asked,
                )
                
                if temp_state.is_complete():
                    # All info gathered! Generate recommendation
                    try:
                        result = analyze_project(
                            project_idea=temp_state.project_idea,
                            project_type=temp_state.project_type,
                            budget=temp_state.budget,
                            expected_scale=temp_state.scale
                        )
                        
                        updates["recommendation"] = result
                        
                        msg = (
                            f"🎉 Perfect! I've analyzed your project. Based on your requirements:\n\n"
                            f"**Recommended Services:** {', '.join(s['name'] for s in result['services'][:5])}\n"
                            f"**Feasibility Score:** {result['feasibilityScore']}/10\n"
                            f"**Cost Category:** {result['costCategory']}\n\n"
                            f"I found {result['totalServices']} AWS services for your project, "
                            f"with {result['freeTierCount']} available in the free tier. "
                            f"Your project looks {result['ideaMaturity'].lower()}!\n\n"
                            f"Would you like me to explain why I chose these services?"
                        )
                        
                        return {
                            "message": msg,
                            "state_updates": updates,
                            "action": "completed",
                            "recommendation": result
                        }
                    except Exception as e:
                        print(f"Error running rule engine: {e}")
                
                # Not complete yet - ask next question
                next_field = temp_state.get_next_missing_field()
                if next_field and not state.already_asked(next_field):
                    # Find what we just extracted
                    extracted_field = None
                    extracted_value = None
                    for k, v in extracted.items():
                        if k in updates:
                            extracted_field = k
                            extracted_value = v
                            break
                    
                    if extracted_field:
                        msg = ResponseGenerator.acknowledge_and_continue(
                            extracted_field, extracted_value, next_field, state.history
                        )
                    else:
                        msg = ResponseGenerator.ask_field(next_field, history=state.history)
                    
                    updates["last_bot_question"] = msg
                    updates["last_user_intent"] = intent.value
                    updates["questions_asked"] = state.questions_asked + [next_field]
                    
                    return {
                        "message": msg,
                        "state_updates": updates,
                        "action": "asked_field"
                    }
            
            # Didn't extract anything meaningful
            next_field = state.get_next_missing_field()
            if next_field and not state.already_asked(next_field):
                msg = ResponseGenerator.ask_field(next_field, history=state.history)
                return {
                    "message": msg,
                    "state_updates": {
                        "last_bot_question": msg,
                        "last_user_intent": intent.value,
                        "questions_asked": state.questions_asked + [next_field]
                    },
                    "action": "asked_field"
                }
        
        # === QUESTION (after recommendation) ===
        if intent == UserIntent.QUESTION and state.recommendation:
            return {
                "message": "I'd be happy to explain more about the recommendations! What specifically would you like to know?",
                "state_updates": {
                    "last_user_intent": "question"
                },
                "action": "follow_up"
            }
        
        # === FALLBACK ===
        return {
            "message": "I'm here to help you find AWS services for your project. What would you like to build?",
            "state_updates": {
                "last_user_intent": "chitchat"
            },
            "action": "fallback"
        }


# =============================================================================
# CONVERSATION MANAGER
# =============================================================================

class ConversationManager:
    """Manages conversations"""
    
    @staticmethod
    def process_message(session_id: str, user_message: str) -> Dict[str, Any]:
        """Process a user message"""
        
        # Get or create session
        if session_id not in SESSIONS:
            SESSIONS[session_id] = ConversationState(session_id=session_id)
        
        state = SESSIONS[session_id]
        
        # Add user message to history
        state.history.append({"role": "user", "content": user_message})
        
        # Process with intent-based controller
        result = IntentBasedController.process(state, user_message)
        
        # Update state immutably
        for key, value in result.get("state_updates", {}).items():
            if hasattr(state, key):
                setattr(state, key, value)
        
        # Add bot message to history
        state.history.append({"role": "assistant", "content": result["message"]})
        
        # Build response
        response = {
            "message": result["message"],
            "sessionId": session_id,
            "state": state.to_dict(),
            "action": result["action"],
        }
        
        if "recommendation" in result:
            response["recommendation"] = result["recommendation"]
        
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
                
                response = ConversationManager.process_message(session_id, user_message)
                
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
        pass


def main():
    port = 5001
    server = HTTPServer(('0.0.0.0', port), ChatbotHandler)
    
    print("\n" + "="*80)
    print("AWS ADVISOR - INTENT-BASED CHATBOT (No Loops!)")
    print("="*80)
    print(f"\nServer: http://localhost:{port}")
    print("\n🎯 INTENT-BASED FEATURES:")
    print("  ✅ Understands greetings naturally")
    print("  ✅ Detects confusion and clarifies")
    print("  ✅ Suggests project ideas on vague requests")
    print("  ✅ Never repeats the same question")
    print("  ✅ Extracts multiple fields from one message")
    print("  ✅ Conversational, not form-based")
    print("\n📝 EXAMPLE:")
    print("  User: 'suggest something'")
    print("  Bot: [Suggests 3 project ideas]")
    print("  ")
    print("  User: 'what'")
    print("  Bot: [Clarifies the question with examples]")
    print("\nPress Ctrl+C to stop.")
    print("="*80 + "\n")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped.")


if __name__ == "__main__":
    main()
