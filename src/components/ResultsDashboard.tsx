import { AnalysisResult, MaturityLevel } from "@/types/aws";
import ServiceCard from "./ServiceCard";
import { CheckCircle2, TrendingUp, Target, ArrowRight, Coins } from "lucide-react";

const maturityConfig: Record<MaturityLevel, { label: string; color: string; bg: string }> = {
  beginner: { label: "Beginner", color: "text-info", bg: "bg-info/10" },
  "mvp-ready": { label: "MVP Ready", color: "text-warning", bg: "bg-warning/10" },
  scalable: { label: "Scalable", color: "text-success", bg: "bg-success/10" },
};

interface ResultsDashboardProps {
  result: AnalysisResult;
}

const ResultsDashboard = ({ result }: ResultsDashboardProps) => {
  const maturityInfo = maturityConfig[result.maturityLevel];
  
  // CALCULATED from actual data - not hardcoded!
  const freeTierCount = result.services.filter(s => s.freeTierEligible).length;
  const freeTierPercent = Math.round((freeTierCount / result.services.length) * 100);

  return (
    <div className="space-y-8 animate-fade-in">
      {/* Summary Card */}
      <div className="rounded-2xl border border-primary/30 bg-gradient-to-r from-primary/5 to-accent/5 p-6">
        <p className="text-lg">{result.summary}</p>
      </div>

      {/* Stats Grid - Now 4 columns */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {/* Feasibility Score */}
        <div className="rounded-2xl border border-border/50 bg-card/50 p-6 text-center backdrop-blur-sm">
          <div className="mb-2 flex justify-center">
            <Target className="h-8 w-8 text-primary" />
          </div>
          <div className="mb-1 text-4xl font-bold text-primary">{result.feasibilityScore}/10</div>
          <p className="text-sm text-muted-foreground">Feasibility Score</p>
        </div>

        {/* Maturity Level */}
        <div className="rounded-2xl border border-border/50 bg-card/50 p-6 text-center backdrop-blur-sm">
          <div className="mb-2 flex justify-center">
            <TrendingUp className={`h-8 w-8 ${maturityInfo.color}`} />
          </div>
          <div className={`mb-1 text-2xl font-bold ${maturityInfo.color}`}>{maturityInfo.label}</div>
          <p className="text-sm text-muted-foreground">Idea Maturity</p>
        </div>

        {/* Services Count */}
        <div className="rounded-2xl border border-border/50 bg-card/50 p-6 text-center backdrop-blur-sm">
          <div className="mb-2 flex justify-center">
            <CheckCircle2 className="h-8 w-8 text-success" />
          </div>
          <div className="mb-1 text-4xl font-bold text-success">{result.services.length}</div>
          <p className="text-sm text-muted-foreground">Recommended Services</p>
        </div>

        {/* Free Tier Count - DERIVED from services data */}
        <div className="rounded-2xl border border-border/50 bg-card/50 p-6 text-center backdrop-blur-sm">
          <div className="mb-2 flex justify-center">
            <Coins className="h-8 w-8 text-warning" />
          </div>
          <div className="mb-1 text-4xl font-bold text-warning">{freeTierCount}</div>
          <p className="text-sm text-muted-foreground">Free Tier ({freeTierPercent}%)</p>
        </div>
      </div>

      {/* Services Grid */}
      <div>
        <h3 className="mb-6 text-2xl font-bold">
          Recommended <span className="text-primary">Services</span>
        </h3>
        <div className="grid gap-6 md:grid-cols-2">
          {result.services.map((service, index) => (
            <ServiceCard key={service.name} service={service} index={index} />
          ))}
        </div>
      </div>

      {/* Implementation Roadmap */}
      <div>
        <h3 className="mb-6 text-2xl font-bold">
          Implementation <span className="text-primary">Roadmap</span>
        </h3>
        <div className="space-y-4">
          {result.roadmap.map((step, index) => (
            <div
              key={step.step}
              className="group relative rounded-2xl border border-border/50 bg-card/50 p-6 backdrop-blur-sm transition-all hover:border-primary/50 animate-fade-in"
              style={{ animationDelay: `${(index + result.services.length) * 0.1}s` }}
            >
              {/* Step Number */}
              <div className="absolute -left-3 top-6 flex h-8 w-8 items-center justify-center rounded-full bg-primary text-sm font-bold text-primary-foreground">
                {step.step}
              </div>

              <div className="ml-4">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <h4 className="text-lg font-semibold">{step.title}</h4>
                  <span className="rounded-full bg-secondary px-3 py-1 text-xs text-muted-foreground">
                    {step.duration}
                  </span>
                </div>
                <p className="mb-3 text-sm text-muted-foreground">{step.description}</p>
                <div className="flex flex-wrap gap-2">
                  {step.services.map((serviceName) => (
                    <span
                      key={serviceName}
                      className="inline-flex items-center gap-1 rounded-lg bg-primary/10 px-3 py-1 text-xs font-medium text-primary"
                    >
                      {serviceName}
                    </span>
                  ))}
                </div>
              </div>

              {/* Connector */}
              {index < result.roadmap.length - 1 && (
                <div className="absolute -bottom-4 left-1 z-10 flex h-8 items-center justify-center">
                  <ArrowRight className="h-4 w-4 rotate-90 text-muted-foreground" />
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default ResultsDashboard;
