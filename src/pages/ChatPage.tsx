import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import ChatInterface from "@/components/ChatInterface";
import ChatbotErrorBoundary from "@/components/ChatbotErrorBoundary";
import ResultsDashboard from "@/components/ResultsDashboard";
import { AnalysisResult } from "@/types/aws";

// Reuse the "Structure" of AnalyzerSection but focusing on displaying results 
// because AnalyzerSection includes the input form which we don't need here.
// Actually, AnalyzerSection handles "result" state internally or via props? 
// Checking AnalyzerSection code: it has local state "result". 
// It doesn't seem to accept "result" as a prop to display immediately. 
// It has "ProjectForm" and "ResultsDashboard".
// I should just render "ResultsDashboard" directly if I have the result! 
// And maybe wrap it in a nice container similar to AnalyzerSection's output.

export default function ChatPage() {
  const [analysisResult, setAnalysisResult] = useState<AnalysisResult | null>(null);

  return (
    <div className="min-h-screen bg-background flex flex-col">
      {/* Simple Header */}
      <header className="border-b border-border/50 bg-background/80 backdrop-blur-xl sticky top-0 z-10">
        <div className="container mx-auto flex h-14 items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" asChild>
              <Link to="/" className="flex items-center gap-2">
                <ArrowLeft className="h-4 w-4" />
                Back
              </Link>
            </Button>
          </div>
          <div className="font-semibold flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            AWS Insight Advisor
          </div>
          <div className="w-20" /> {/* Spacer for centering */}
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8 flex-1 flex flex-col">
        <ChatbotErrorBoundary>
          {!analysisResult ? (
            <div className="flex-1 flex flex-col items-center justify-center">
              <div className="w-full max-w-4xl mb-6 text-center">
                <h1 className="text-3xl font-bold tracking-tight mb-2">Architect Your Cloud</h1>
                <p className="text-muted-foreground">Chat with our AI to build the perfect AWS stack.</p>
              </div>
              <ChatInterface onAnalyze={setAnalysisResult} />
            </div>
          ) : (
            <div className="animate-in fade-in slide-in-from-bottom-4 duration-700">
              <div className="mb-8 flex justify-between items-center">
                <div>
                  <h2 className="text-2xl font-bold">Your Architecture Plan</h2>
                  <p className="text-muted-foreground">Generated based on our conversation.</p>
                </div>
                <Button variant="outline" onClick={() => setAnalysisResult(null)}>
                  Start Over
                </Button>
              </div>

              {/* Render Result Dashboard directly */}
              <ResultsDashboard result={analysisResult} />

              {/* AI Explanation Block (Manual Rendering or reusable component?) */}
              {analysisResult._explanations && (
                <div className="mt-8 rounded-xl border border-primary/20 bg-primary/5 p-6">
                  <h3 className="font-semibold text-lg mb-2 flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-primary" />
                    AI Architect Notes
                  </h3>
                  <div className="space-y-4 text-sm">
                    <div>
                      <span className="font-medium text-muted-foreground">Summary:</span>
                      <p className="mt-1">{analysisResult._explanations.main}</p>
                    </div>
                    {analysisResult._explanations.scalability && (
                      <div>
                        <span className="font-medium text-muted-foreground">Scalability Strategy:</span>
                        <p className="mt-1">{analysisResult._explanations.scalability}</p>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
        </ChatbotErrorBoundary>
      </main>
    </div>
  );
}
