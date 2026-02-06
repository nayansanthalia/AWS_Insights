import { useState, useRef, useEffect } from "react";
import { Send, Bot, User, RotateCcw, Loader2, Cloud, CheckCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

interface GatheredInfo {
  projectIdea: string | null;
  projectType: string | null;
  budget: string | null;
  expectedScale: string | null;
}

interface ServiceRecommendation {
  name: string;
  category: string;
  freeTier: boolean;
}

interface Recommendation {
  services: ServiceRecommendation[];
  totalServices: number;
  freeTierCount: number;
  feasibilityScore: number;
  ideaMaturity: string;
  costCategory: string;
}

interface ConversationState {
  session_id: string;
  project_idea: string | null;
  project_type: string | null;
  budget: string | null;
  scale: string | null;
  chat_mode: string;
  is_complete: boolean;
  recommendation: Recommendation | null;
}

interface ChatResponse {
  message: string;
  sessionId: string;
  state: ConversationState;
  action: string;
  recommendation?: Recommendation | null;
}

const CHATBOT_API = "http://localhost:5001";

// Default/empty state to prevent undefined errors
const DEFAULT_GATHERED_INFO: GatheredInfo = {
  projectIdea: null,
  projectType: null,
  budget: null,
  expectedScale: null,
};

// Safe state merger - never overwrites existing values with undefined/null
const safelyMergeState = (
  current: GatheredInfo,
  incoming: Partial<ConversationState> | undefined
): GatheredInfo => {
  if (!incoming) return current;

  return {
    projectIdea: incoming.project_idea ?? current.projectIdea,
    projectType: incoming.project_type ?? current.projectType,
    budget: incoming.budget ?? current.budget,
    expectedScale: incoming.scale ?? current.expectedScale,
  };
};

export default function Chatbot() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [gathered, setGathered] = useState<GatheredInfo>(DEFAULT_GATHERED_INFO);
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [phase, setPhase] = useState("initial");
  
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  
  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);
  
  // Focus input on mount
  useEffect(() => {
    inputRef.current?.focus();
  }, []);
  
  const sendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return;
    
    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: text.trim(),
      timestamp: new Date(),
    };
    
    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);
    
    try {
      const response = await fetch(`${CHATBOT_API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text.trim(),
          sessionId: sessionId,
        }),
      });
      
      if (!response.ok) throw new Error("Chat API error");
      
      const data: ChatResponse = await response.json();
      
      // Update session ID
      if (data.sessionId) setSessionId(data.sessionId);
      
      // Safely merge gathered info from backend state
      // Never overwrite existing values with undefined
      const newGathered = safelyMergeState(gathered, data.state);
      setGathered(newGathered);
      
      // Update phase from action or state
      if (data.action) {
        setPhase(data.action);
      } else if (data.state?.is_complete) {
        setPhase("complete");
      }
      
      // Update recommendation if present
      if (data.recommendation) {
        setRecommendation(data.recommendation);
      } else if (data.state?.recommendation) {
        setRecommendation(data.state.recommendation);
      }
      
      // Add assistant message
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content: data.message,
        timestamp: new Date(),
      };
      
      setMessages((prev) => [...prev, assistantMessage]);
      
    } catch (error) {
      console.error("Chat error:", error);
      
      // Add error message
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "assistant",
        content: "Sorry, I'm having trouble connecting. Please make sure the chatbot server is running on port 5001.",
        timestamp: new Date(),
      };
      
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  };
  
  const resetChat = async () => {
    if (sessionId) {
      try {
        await fetch(`${CHATBOT_API}/reset`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ sessionId }),
        });
      } catch (e) {
        // Ignore reset errors
      }
    }
    
    setMessages([]);
    setSessionId(null);
    setGathered(DEFAULT_GATHERED_INFO);
    setRecommendation(null);
    setPhase("initial");
    inputRef.current?.focus();
  };
  
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(input);
    }
  };
  
  // Progress indicator - defensive against undefined state
  const getProgress = (): number => {
    // Ensure gathered is defined and has expected structure
    if (!gathered || typeof gathered !== 'object') return 0;
    
    let count = 0;
    if (gathered.projectIdea) count++;
    if (gathered.projectType) count++;
    if (gathered.budget) count++;
    if (gathered.expectedScale) count++;
    return count;
  };
  
  return (
    <div className="flex flex-col h-[calc(100vh-8rem)] max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-border/50">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-primary to-accent">
            <Bot className="h-5 w-5 text-primary-foreground" />
          </div>
          <div>
            <h2 className="font-semibold">AWS Advisor Chat</h2>
            <p className="text-xs text-muted-foreground">
              {phase === "complete" || phase === "follow_up" 
                ? "✓ Recommendation ready" 
                : `Progress: ${getProgress()}/4 details gathered`}
            </p>
          </div>
        </div>
        
        <Button variant="ghost" size="sm" onClick={resetChat}>
          <RotateCcw className="h-4 w-4 mr-2" />
          New Chat
        </Button>
      </div>
      
      {/* Progress Bar */}
      <div className="px-4 py-2 bg-muted/30">
        <div className="flex gap-2">
          {[
            { key: "projectIdea", label: "Project" },
            { key: "projectType", label: "Type" },
            { key: "budget", label: "Budget" },
            { key: "expectedScale", label: "Scale" },
          ].map((item) => (
            <div
              key={item.key}
              className={cn(
                "flex-1 h-1.5 rounded-full transition-all",
                gathered[item.key as keyof GatheredInfo]
                  ? "bg-primary"
                  : "bg-border"
              )}
            />
          ))}
        </div>
        <div className="flex justify-between mt-1">
          {[
            { key: "projectIdea", label: "Project" },
            { key: "projectType", label: "Type" },
            { key: "budget", label: "Budget" },
            { key: "expectedScale", label: "Scale" },
          ].map((item) => (
            <span
              key={item.key}
              className={cn(
                "text-[10px]",
                gathered[item.key as keyof GatheredInfo]
                  ? "text-primary font-medium"
                  : "text-muted-foreground"
              )}
            >
              {item.label}
              {gathered[item.key as keyof GatheredInfo] && " ✓"}
            </span>
          ))}
        </div>
      </div>
      
      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-primary/20 to-accent/20 mb-4">
              <Cloud className="h-8 w-8 text-primary" />
            </div>
            <h3 className="text-lg font-medium mb-2">Welcome to AWS Advisor!</h3>
            <p className="text-muted-foreground text-sm max-w-sm">
              I'll help you find the perfect AWS services for your project.
              Just say hi to get started!
            </p>
            <div className="flex gap-2 mt-4">
              {["Hi!", "Hello there", "Hey, need help"].map((suggestion) => (
                <Button
                  key={suggestion}
                  variant="outline"
                  size="sm"
                  onClick={() => sendMessage(suggestion)}
                >
                  {suggestion}
                </Button>
              ))}
            </div>
          </div>
        )}
        
        {messages.map((message) => (
          <div
            key={message.id}
            className={cn(
              "flex gap-3",
              message.role === "user" ? "justify-end" : "justify-start"
            )}
          >
            {message.role === "assistant" && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-accent">
                <Bot className="h-4 w-4 text-primary-foreground" />
              </div>
            )}
            
            <div
              className={cn(
                "max-w-[80%] rounded-2xl px-4 py-3",
                message.role === "user"
                  ? "bg-primary text-primary-foreground"
                  : "bg-muted"
              )}
            >
              <p className="text-sm whitespace-pre-wrap">{message.content}</p>
            </div>
            
            {message.role === "user" && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-muted">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}
        
        {/* Typing Indicator */}
        {isLoading && (
          <div className="flex gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-accent">
              <Bot className="h-4 w-4 text-primary-foreground" />
            </div>
            <div className="bg-muted rounded-2xl px-4 py-3">
              <div className="flex gap-1">
                <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
                <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
                <span className="w-2 h-2 bg-muted-foreground/50 rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>
      
      {/* Recommendation Card */}
      {recommendation && (
        <div className="px-4 pb-2">
          <Card className="p-4 bg-gradient-to-br from-primary/5 to-accent/5 border-primary/20">
            <div className="flex items-center gap-2 mb-3">
              <CheckCircle className="h-5 w-5 text-green-500" />
              <span className="font-semibold">Recommended AWS Services</span>
              <Badge variant="outline" className="ml-auto">
                Score: {recommendation.feasibilityScore}/10
              </Badge>
            </div>
            
            <div className="flex flex-wrap gap-2">
              {recommendation.services.slice(0, 6).map((service) => (
                <Badge
                  key={service.name}
                  variant={service.freeTier ? "default" : "secondary"}
                  className="text-xs"
                >
                  {service.name}
                  {service.freeTier && " 🆓"}
                </Badge>
              ))}
              {recommendation.services.length > 6 && (
                <Badge variant="outline" className="text-xs">
                  +{recommendation.services.length - 6} more
                </Badge>
              )}
            </div>
            
            <div className="flex gap-4 mt-3 text-xs text-muted-foreground">
              <span>Free Tier: {recommendation.freeTierCount}/{recommendation.totalServices}</span>
              <span>•</span>
              <span>Cost: {recommendation.costCategory}</span>
              <span>•</span>
              <span>Maturity: {recommendation.ideaMaturity}</span>
            </div>
          </Card>
        </div>
      )}
      
      {/* Input Area */}
      <div className="p-4 border-t border-border/50">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="flex gap-2"
        >
          <Input
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              phase === "initial"
                ? "Say hi to get started..."
                : phase === "complete" || phase === "follow_up"
                ? "Ask a follow-up question..."
                : "Type your response..."
            }
            disabled={isLoading}
            className="flex-1"
          />
          <Button type="submit" disabled={isLoading || !input.trim()}>
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </form>
      </div>
    </div>
  );
}
