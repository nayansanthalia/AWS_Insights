export type ProjectType = "student" | "startup" | "enterprise";
export type BudgetLevel = "none" | "low" | "medium" | "high";
export type ScaleLevel = "small" | "medium" | "large";
export type CostCategory = "free" | "low" | "medium" | "high";
export type MaturityLevel = "beginner" | "mvp-ready" | "scalable";

export interface ProjectInput {
  projectIdea: string;
  projectType: ProjectType;
  budget: BudgetLevel;
  scale: ScaleLevel;
}

export interface AWSService {
  name: string;
  icon: string;
  description: string;
  reason: string;
  costCategory: CostCategory;
  freeTierEligible: boolean;
}

export interface AnalysisResult {
  services: AWSService[];
  feasibilityScore: number;
  maturityLevel: MaturityLevel;
  roadmap: RoadmapStep[];
  summary: string;
}

export interface RoadmapStep {
  step: number;
  title: string;
  description: string;
  services: string[];
  duration: string;
}
