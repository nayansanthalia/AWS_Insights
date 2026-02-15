import { useState, useRef, useEffect } from "react";
import { Send, Bot, RotateCcw, Cloud, CheckCircle, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { AnalysisResult } from "@/types/aws";
import { mapRagToAnalysisResult } from "@/lib/ragMapper";

interface Message {
    id: string;
    role: "user" | "assistant";
    content: string;
    timestamp: Date;
}

interface ChatInterfaceProps {
    onAnalyze: (result: AnalysisResult) => void;
}

const API_Base = "http://localhost:8000/api";

export default function ChatInterface({ onAnalyze }: ChatInterfaceProps) {
    const [messages, setMessages] = useState<Message[]>([]);
    const [input, setInput] = useState("");
    const [isLoading, setIsLoading] = useState(false);
    const [sessionId, setSessionId] = useState<string | null>(null);
    const [pendingAnalysis, setPendingAnalysis] = useState<AnalysisResult | null>(null);
    const [debugInfo, setDebugInfo] = useState<any>(null);

    const messagesEndRef = useRef<HTMLDivElement>(null);
    const inputRef = useRef<HTMLInputElement>(null);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages]);

    useEffect(() => {
        inputRef.current?.focus();
    }, []);

    const sendMessage = async (text: string) => {
        if (!text.trim() || isLoading) return;

        const userMsg: Message = {
            id: Date.now().toString(),
            role: "user",
            content: text.trim(),
            timestamp: new Date(),
        };

        setMessages(prev => [...prev, userMsg]);
        setInput("");
        setIsLoading(true);

        try {
            const res = await fetch(`${API_Base}/chat`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message: text.trim(),
                    sessionId: sessionId
                })
            });

            if (!res.ok) throw new Error("API Error");

            const data = await res.json();

            if (data.sessionId) setSessionId(data.sessionId);
            if (data.debug_info) setDebugInfo(data.debug_info);

            const aiMsg: Message = {
                id: (Date.now() + 1).toString(),
                role: "assistant",
                content: data.message,
                timestamp: new Date()
            };

            setMessages(prev => [...prev, aiMsg]);

            if (data.ready && data.analysis) {
                const mappedResult = mapRagToAnalysisResult(data.analysis);
                setPendingAnalysis(mappedResult);

                setMessages(prev => [...prev, {
                    id: "system-ready",
                    role: "assistant",
                    content: "Analysis Ready",
                    timestamp: new Date()
                }]);
            }

        } catch (err) {
            console.error(err);
            setMessages(prev => [...prev, {
                id: "error",
                role: "assistant",
                content: "Sorry, I encountered an error connecting to the server.",
                timestamp: new Date()
            }]);
        } finally {
            setIsLoading(false);
            setTimeout(() => inputRef.current?.focus(), 100);
        }
    };

    const handleKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendMessage(input);
        }
    };

    const startNewChat = () => {
        setMessages([]);
        setSessionId(null);
        setDebugInfo(null);
        setPendingAnalysis(null);
    };

    return (
        <div className="flex flex-col h-[600px] w-full max-w-4xl mx-auto border rounded-xl overflow-hidden bg-background shadow-sm">
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b bg-muted/30">
                <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                        <Bot className="h-6 w-6 text-primary" />
                    </div>
                    <div>
                        <h2 className="font-semibold">AWS Architect Assistant</h2>
                        <p className="text-xs text-muted-foreground">
                            {sessionId ? "Session Active" : "Start a new conversation"}
                        </p>
                    </div>
                </div>
                <Button variant="ghost" size="sm" onClick={startNewChat}>
                    <RotateCcw className="h-4 w-4 mr-2" />
                    Reset
                </Button>
            </div>

            {/* Debug Info */}
            {debugInfo && (
                <div className="px-4 py-2 bg-muted/20 border-b text-xs flex gap-4 overflow-x-auto">
                    <span className={cn(
                        "font-medium",
                        debugInfo.confidence_score >= 0.75 ? "text-green-600" : "text-amber-600"
                    )}>
                        Confidence: {Math.round(debugInfo.confidence_score * 100)}%
                    </span>
                    {debugInfo.missing_fields?.length > 0 && (
                        <span className="text-muted-foreground">
                            Missing: {debugInfo.missing_fields.join(", ")}
                        </span>
                    )}
                </div>
            )}

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.length === 0 && (
                    <div className="text-center py-10 space-y-4">
                        <div className="inline-flex h-16 w-16 items-center justify-center rounded-full bg-primary/5">
                            <Cloud className="h-8 w-8 text-primary" />
                        </div>
                        <h3 className="text-lg font-medium">How can I help you today?</h3>
                        <p className="text-sm text-muted-foreground max-w-sm mx-auto">
                            I can help design secure, scalable AWS architectures. Tell me about your project idea.
                        </p>
                        <div className="flex flex-wrap justify-center gap-2 mt-4">
                            {["I want to build a streaming app", "E-commerce site with high traffic", "Internal HR tool"].map(suggestion => (
                                <Button
                                    key={suggestion} variant="outline" size="sm"
                                    onClick={() => sendMessage(suggestion)}
                                >
                                    {suggestion}
                                </Button>
                            ))}
                        </div>
                    </div>
                )}

                {messages.map(msg => {
                    if (msg.id === "system-ready") {
                        return (
                            <div key={msg.id} className="flex justify-center my-4 w-full">
                                <Button
                                    className="bg-green-600 hover:bg-green-700 text-white shadow-lg animate-in zoom-in gap-2"
                                    onClick={() => {
                                        if (pendingAnalysis) onAnalyze(pendingAnalysis);
                                    }}
                                >
                                    <CheckCircle className="h-4 w-4" />
                                    View Architecture Plan
                                    <ArrowRight className="h-4 w-4" />
                                </Button>
                            </div>
                        );
                    }
                    return (
                        <div key={msg.id} className={cn("flex gap-3", msg.role === "user" ? "justify-end" : "justify-start")}>
                            {msg.role === "assistant" && (
                                <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                                    <Bot className="h-4 w-4 text-primary" />
                                </div>
                            )}
                            <div className={cn(
                                "max-w-[80%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap shadow-sm",
                                msg.role === "user" ? "bg-primary text-primary-foreground" : "bg-card border"
                            )}>
                                {msg.content}
                            </div>
                        </div>
                    );
                })}

                {isLoading && (
                    <div className="flex gap-3">
                        <div className="h-8 w-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
                            <Bot className="h-4 w-4 text-primary" />
                        </div>
                        <div className="bg-card border rounded-2xl px-4 py-3 flex items-center gap-1">
                            <span className="w-1.5 h-1.5 bg-muted-foreground rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                            <span className="w-1.5 h-1.5 bg-muted-foreground rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                            <span className="w-1.5 h-1.5 bg-muted-foreground rounded-full animate-bounce"></span>
                        </div>
                    </div>
                )}
                <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <div className="p-4 border-t bg-background">
                <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); sendMessage(input); }}>
                    <Input
                        ref={inputRef}
                        value={input}
                        onChange={e => setInput(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder="Type your message..."
                        disabled={isLoading}
                        className="flex-1"
                    />
                    <Button type="submit" disabled={isLoading || !input.trim()}>
                        <Send className="h-4 w-4" />
                    </Button>
                </form>
            </div>
        </div>
    );
}
