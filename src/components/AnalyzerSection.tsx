import { useState } from "react";
import { Sparkles, RotateCcw, Info, Bot, Cpu } from "lucide-react";
import { Button } from "@/components/ui/button";
import ProjectForm from "./ProjectForm";
import ResultsDashboard from "./ResultsDashboard";
import { ProjectInput, AnalysisResult } from "@/types/aws";
import { analyzeProjectHybrid, hybridConfig } from "@/lib/hybridApiService";
import { analyzeProjectWithAPI } from "@/lib/apiService";

/**
 * AnalyzerSection Component
 * 
 * ARCHITECTURE:
 * This component implements the hybrid architecture:
 * 1. Rule Engine: Makes deterministic decisions (services, scores)
 * 2. Ollama (optional): Generates natural language explanations
 * 
 * WHY THIS IS VIVA-SAFE:
 * - All decisions are traceable to rules
 * - Same input always produces same output
 * - LLM only explains, never decides
 * - No hardcoded values in UI
 */
const AnalyzerSection = () => {
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [lastInput, setLastInput] = useState<ProjectInput | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [useHybrid, setUseHybrid] = useState(false); // Toggle for hybrid mode

  const handleSubmit = async (data: ProjectInput) => {
    setIsLoading(true);
    setError(null);
    setLastInput(data);
    
    try {
      let analysisResult: AnalysisResult;
      
      if (useHybrid) {
        // HYBRID MODE: Rule Engine + Ollama
        // Step 1: Rule engine makes decisions (deterministic)
        // Step 2: Ollama generates explanations (natural language)
        console.log("[AnalyzerSection] Using HYBRID mode (Rule Engine + Ollama)");
        analysisResult = await analyzeProjectHybrid(data);
      } else {
        // LOCAL MODE: Rule engine only (built into frontend)
        // Still deterministic, just no LLM explanations
        console.log("[AnalyzerSection] Using LOCAL mode (built-in rule engine)");
        analysisResult = await analyzeProjectWithAPI(data);
      }
      
      setResult(analysisResult);
    } catch (err) {
      console.error("Analysis failed:", err);
      setError("Failed to analyze project. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleReset = () => {
    setResult(null);
    setLastInput(null);
    setError(null);
  };

  return (
    <section id="analyzer" className="py-24">
      <div className="container mx-auto px-4">
        <div className="mb-12 text-center">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/5 px-4 py-2 text-sm">
            <Sparkles className="h-4 w-4 text-primary" />
            <span>Rule-Based + AI Analysis</span>
          </div>
          <h2 className="mb-4 text-3xl font-bold sm:text-4xl">
            {result ? "Your AWS " : "Start Your "}
            <span className="text-primary">{result ? "Recommendations" : "Analysis"}</span>
          </h2>
          <p className="mx-auto max-w-2xl text-muted-foreground">
            {result
              ? "Here's a personalized AWS architecture based on your requirements."
              : "Fill in the details below to get personalized AWS service recommendations."}
          </p>
          
          {/* Mode Toggle - Shows architecture explanation */}
          <div className="mt-4 flex justify-center">
            <div className="inline-flex items-center gap-4 rounded-lg border border-border/50 bg-secondary/30 p-2">
              <button
                onClick={() => setUseHybrid(false)}
                className={`flex items-center gap-2 rounded-md px-3 py-2 text-sm transition-colors ${
                  !useHybrid 
                    ? "bg-primary text-primary-foreground" 
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <Cpu className="h-4 w-4" />
                <span>Rule Engine Only</span>
              </button>
              <button
                onClick={() => setUseHybrid(true)}
                className={`flex items-center gap-2 rounded-md px-3 py-2 text-sm transition-colors ${
                  useHybrid 
                    ? "bg-primary text-primary-foreground" 
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <Bot className="h-4 w-4" />
                <span>Hybrid (+ Ollama)</span>
              </button>
            </div>
          </div>
          
          {/* Architecture explanation */}
          <p className="mt-2 text-xs text-muted-foreground">
            {useHybrid 
              ? "Rule engine makes decisions → Ollama explains in natural language" 
              : "Deterministic rule-based analysis (no LLM required)"}
          </p>
        </div>

        <div className="mx-auto max-w-4xl">
          {/* Error Display */}
          {error && (
            <div className="mb-6 rounded-lg border border-red-500/50 bg-red-500/10 p-4 text-red-400">
              <p>{error}</p>
            </div>
          )}
          
          {result ? (
            <div className="space-y-6">
              {/* Input Summary - Shows what parameters were analyzed */}
              {lastInput && (
                <div className="rounded-xl border border-border/50 bg-secondary/30 p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div className="flex items-center gap-2">
                      <Info className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm font-medium text-muted-foreground">Analysis Parameters</span>
                    </div>
                    {/* Show which mode was used */}
                    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-1 text-xs ${
                      result._explanations?.ollamaAvailable 
                        ? "bg-success/10 text-success" 
                        : "bg-secondary text-muted-foreground"
                    }`}>
                      {result._explanations?.ollamaAvailable ? (
                        <><Bot className="h-3 w-3" /> Ollama Active</>
                      ) : (
                        <><Cpu className="h-3 w-3" /> Rule Engine</>
                      )}
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <span className="rounded-full bg-primary/10 px-3 py-1 text-xs font-medium text-primary">
                      {lastInput.projectType.charAt(0).toUpperCase() + lastInput.projectType.slice(1)} Project
                    </span>
                    <span className="rounded-full bg-success/10 px-3 py-1 text-xs font-medium text-success">
                      {lastInput.budget === "none" ? "No" : lastInput.budget.charAt(0).toUpperCase() + lastInput.budget.slice(1)} Budget
                    </span>
                    <span className="rounded-full bg-info/10 px-3 py-1 text-xs font-medium text-info">
                      {lastInput.scale.charAt(0).toUpperCase() + lastInput.scale.slice(1)} Scale
                    </span>
                  </div>
                  <p className="mt-2 text-xs text-muted-foreground italic truncate">
                    "{lastInput.projectIdea.substring(0, 80)}..."
                  </p>
                </div>
              )}
              
              {/* AI Explanation Panel - Only shows if Ollama provided explanations */}
              {result._explanations && (
                <div className="rounded-xl border border-info/30 bg-info/5 p-4">
                  <div className="flex items-center gap-2 mb-3">
                    <Bot className="h-5 w-5 text-info" />
                    <span className="font-medium text-info">
                      {result._explanations.ollamaAvailable ? "AI Explanation" : "Generated Explanation"}
                    </span>
                  </div>
                  {result._explanations.cost && (
                    <div className="mb-2">
                      <span className="text-xs font-medium text-muted-foreground">Cost Analysis:</span>
                      <p className="text-sm">{result._explanations.cost}</p>
                    </div>
                  )}
                  {result._explanations.scalability && (
                    <div>
                      <span className="text-xs font-medium text-muted-foreground">Scalability:</span>
                      <p className="text-sm">{result._explanations.scalability}</p>
                    </div>
                  )}
                </div>
              )}
              
              <Button
                variant="outline"
                onClick={handleReset}
                className="mb-4"
              >
                <RotateCcw className="h-4 w-4" />
                Analyze Another Project
              </Button>
              <ResultsDashboard result={result} />
            </div>
          ) : (
            <div className="rounded-2xl border border-border/50 bg-card/50 p-6 backdrop-blur-sm sm:p-8">
              <ProjectForm onSubmit={handleSubmit} isLoading={isLoading} />
            </div>
          )}
        </div>
      </div>
    </section>
  );
};

export default AnalyzerSection;
