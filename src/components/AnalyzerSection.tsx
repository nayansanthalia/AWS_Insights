import { useState } from "react";
import { Sparkles, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import ProjectForm from "./ProjectForm";
import ResultsDashboard from "./ResultsDashboard";
import { ProjectInput, AnalysisResult } from "@/types/aws";
import { analyzeProject } from "@/lib/awsAnalyzer";

const AnalyzerSection = () => {
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (data: ProjectInput) => {
    setIsLoading(true);
    // Simulate processing time for better UX
    await new Promise((resolve) => setTimeout(resolve, 1500));
    const analysisResult = analyzeProject(data);
    setResult(analysisResult);
    setIsLoading(false);
  };

  const handleReset = () => {
    setResult(null);
  };

  return (
    <section id="analyzer" className="py-24">
      <div className="container mx-auto px-4">
        <div className="mb-12 text-center">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary/5 px-4 py-2 text-sm">
            <Sparkles className="h-4 w-4 text-primary" />
            <span>AI-Powered Analysis</span>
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
        </div>

        <div className="mx-auto max-w-4xl">
          {result ? (
            <div className="space-y-6">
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
