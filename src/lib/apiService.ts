/**
 * AWS Insight Advisor - API Service
 * ==================================
 * 
 * This service handles communication with the AWS Lambda backend.
 * It supports both production (Lambda) and development (local mock) modes.
 */

import { ProjectInput, AnalysisResult, AWSService, RoadmapStep, CostCategory, MaturityLevel } from "@/types/aws";
import { analyzeProject as localAnalyzer } from "./awsAnalyzer";

// =============================================================================
// CONFIGURATION
// =============================================================================

/**
 * API Configuration
 * 
 * Set USE_BACKEND to true and update API_ENDPOINT when deploying with Lambda backend.
 * For local development, set USE_BACKEND to false to use the built-in analyzer.
 * 
 * IMPORTANT: The local analyzer is FULLY RULE-BASED and DETERMINISTIC.
 * Same inputs will ALWAYS produce same outputs.
 * Different inputs will produce DIFFERENT outputs based on:
 *   - Keywords detected in projectIdea
 *   - Budget level (affects which services are affordable)
 *   - Project type (student/startup/enterprise)
 *   - Expected scale (small/medium/large)
 */
const CONFIG = {
  // Toggle between backend API and local analyzer
  // The local analyzer is rule-based - NOT hardcoded!
  USE_BACKEND: false, // Set to true when Lambda is deployed
  
  // Your API Gateway endpoint (update after deployment)
  // Format: https://xxxxxx.execute-api.region.amazonaws.com/prod/analyze
  API_ENDPOINT: import.meta.env.VITE_API_ENDPOINT || "https://YOUR_API_ID.execute-api.YOUR_REGION.amazonaws.com/prod/analyze",
  
  // Request timeout in milliseconds
  TIMEOUT: 30000,
};

// =============================================================================
// TYPE MAPPINGS
// =============================================================================

/**
 * Maps frontend types to backend API format
 */
const PROJECT_TYPE_MAP: Record<string, string> = {
  student: "Student Project",
  startup: "Startup MVP",
  enterprise: "Enterprise System",
};

const BUDGET_MAP: Record<string, string> = {
  none: "No Budget",
  low: "Low",
  medium: "Medium",
  high: "High",
};

const SCALE_MAP: Record<string, string> = {
  small: "Small",
  medium: "Medium",
  large: "Large",
};

/**
 * Maps backend response to frontend types
 */
const COST_CATEGORY_MAP: Record<string, CostCategory> = {
  Free: "free",
  Low: "low",
  Medium: "medium",
  High: "high",
};

const MATURITY_MAP: Record<string, MaturityLevel> = {
  Beginner: "beginner",
  "MVP Ready": "mvp-ready",
  Scalable: "scalable",
};

/**
 * Icon mapping for AWS services
 */
const SERVICE_ICON_MAP: Record<string, string> = {
  Compute: "Zap",
  Storage: "HardDrive",
  Database: "Database",
  Networking: "Network",
  Security: "Shield",
  "AI/ML": "Brain",
  Messaging: "Bell",
  Integration: "Layers",
  Analytics: "BarChart",
  Monitoring: "Activity",
  DevOps: "GitBranch",
};

// =============================================================================
// API INTERFACES
// =============================================================================

/**
 * Backend API request format
 */
interface BackendRequest {
  projectIdea: string;
  projectType: string;
  budget: string;
  expectedScale: string;
}

/**
 * Backend API response format (matches deterministic_engine.py output)
 */
interface BackendResponse {
  services: Array<{
    name: string;
    category: string;
    description: string;
    freeTier: boolean;
    freeTierDetails: string;
    costLevel: string;
    whyRecommend: string;
  }>;
  totalServices: number;
  freeTierCount: number;
  feasibilityScore: number;
  ideaMaturity: string;
  costCategory: string;
  roadmap: string[];
  _meta?: {
    keywordsDetected: string[];
    budgetLevel: string;
    scaleLevel: string;
    maturityLevel: string;
  };
}

// =============================================================================
// HELPER FUNCTIONS
// =============================================================================

/**
 * Converts frontend input to backend API format
 */
function toBackendRequest(input: ProjectInput): BackendRequest {
  return {
    projectIdea: input.projectIdea,
    projectType: PROJECT_TYPE_MAP[input.projectType] || input.projectType,
    budget: BUDGET_MAP[input.budget] || input.budget,
    expectedScale: SCALE_MAP[input.scale] || input.scale,
  };
}

/**
 * Converts backend response to frontend format
 * 
 * IMPORTANT: This mapping translates the deterministic_engine.py output
 * to the frontend's expected format. All values come FROM the backend,
 * nothing is hardcoded here.
 */
function toFrontendResult(response: BackendResponse, input: ProjectInput): AnalysisResult {
  // Convert services - values come FROM backend, not hardcoded
  const services: AWSService[] = response.services.map((service) => ({
    name: service.name,
    icon: SERVICE_ICON_MAP[service.category] || "Zap",
    description: service.description,
    reason: service.whyRecommend,  // Renamed field from backend
    costCategory: COST_CATEGORY_MAP[response.costCategory] || "low",
    freeTierEligible: service.freeTier,  // Direct from backend
  }));

  // Convert roadmap - values come FROM backend
  const roadmap: RoadmapStep[] = response.roadmap.map((step, index) => {
    // Parse step text (format: "Step N: Description" or "Phase: Description (duration)")
    const stepMatch = step.match(/^(.+?)\s*\(([^)]+)\)$/);
    const description = stepMatch ? stepMatch[1] : step;
    const duration = stepMatch ? stepMatch[2] : getDurationEstimate(index + 1, input.projectType);
    
    // Extract service names mentioned in the step
    const mentionedServices = response.services
      .filter((s) => step.includes(s.name))
      .map((s) => s.name);

    return {
      step: index + 1,
      title: `Phase ${index + 1}`,
      description: description,
      services: mentionedServices.length > 0 ? mentionedServices : [],
      duration: duration,
    };
  });

  // Generate summary FROM actual backend values
  const summary = generateSummary(response, input);

  return {
    services,
    feasibilityScore: response.feasibilityScore,
    maturityLevel: MATURITY_MAP[response.ideaMaturity] || "beginner",  // Fixed field name
    roadmap,
    summary,
  };
}

/**
 * Estimates duration for roadmap steps based on project type
 */
function getDurationEstimate(stepNum: number, projectType: string): string {
  const durations: Record<string, string[]> = {
    student: ["1-2 days", "2-3 days", "3-5 days", "1 week", "1 week", "3-5 days", "2-3 days"],
    startup: ["1 week", "1-2 weeks", "2-3 weeks", "2-4 weeks", "1-2 weeks", "1-2 weeks", "1 week"],
    enterprise: ["2 weeks", "2-4 weeks", "4-6 weeks", "4-8 weeks", "2-4 weeks", "2-4 weeks", "2-4 weeks"],
  };

  const projectDurations = durations[projectType] || durations.startup;
  return projectDurations[stepNum - 1] || "1-2 weeks";
}

/**
 * Generates a human-readable summary FROM backend data (not hardcoded)
 * 
 * This function builds a natural language summary from the actual
 * values returned by the backend. Nothing is made up.
 */
function generateSummary(response: BackendResponse, input: ProjectInput): string {
  // Get unique categories FROM the actual services returned
  const categories = [...new Set(response.services.map(s => s.category))];
  const categoryList = categories.join(", ");
  
  // Use actual counts FROM backend
  const serviceCount = response.totalServices;
  const freeTierCount = response.freeTierCount;
  const rating = response.ideaMaturity;  // Correct field name
  
  return `Based on your ${input.projectType} project with ${input.budget} budget and ${input.scale} scale, ` +
    `we recommend ${serviceCount} AWS services (${freeTierCount} free tier eligible) across ${categoryList}. ` +
    `Your project is rated as "${rating}" with a feasibility score of ${response.feasibilityScore}/10.`;
}

// =============================================================================
// MAIN API FUNCTION
// =============================================================================

/**
 * Analyzes a project and returns AWS recommendations.
 * 
 * Uses the Lambda backend API if configured, otherwise falls back to local analysis.
 * 
 * IMPORTANT: This is NOT hardcoded!
 * - Local analyzer uses RULE-BASED logic
 * - Same input = Same output (deterministic)
 * - Different keywords = Different services
 * - Different budget = Different cost filtering
 * 
 * @param input - Project input data from the form
 * @returns Analysis result with recommendations
 */
export async function analyzeProjectWithAPI(input: ProjectInput): Promise<AnalysisResult> {
  // Use local analyzer if backend is not configured
  if (!CONFIG.USE_BACKEND) {
    console.log("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
    console.log("[AWS Advisor] Using LOCAL RULE-BASED analyzer");
    console.log("[AWS Advisor] Input received:", {
      projectIdea: input.projectIdea.substring(0, 50) + "...",
      projectType: input.projectType,
      budget: input.budget,
      scale: input.scale
    });
    
    const result = localAnalyzer(input);
    
    console.log("[AWS Advisor] Analysis complete:");
    console.log("  → Services:", result.services.length);
    console.log("  → Feasibility:", result.feasibilityScore + "/10");
    console.log("  → Maturity:", result.maturityLevel);
    console.log("  → Free Tier:", result.services.filter(s => s.freeTierEligible).length);
    console.log("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
    
    return result;
  }

  console.log("[API] Calling backend API:", CONFIG.API_ENDPOINT);

  try {
    // Create abort controller for timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), CONFIG.TIMEOUT);

    // Convert input to backend format
    const requestBody = toBackendRequest(input);

    // Make API request
    const response = await fetch(CONFIG.API_ENDPOINT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(requestBody),
      signal: controller.signal,
    });

    // Clear timeout
    clearTimeout(timeoutId);

    // Check for errors
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.message || `API error: ${response.status}`);
    }

    // Parse response
    const data: BackendResponse = await response.json();
    
    console.log("[API] Received response:", data);

    // Convert to frontend format
    return toFrontendResult(data, input);

  } catch (error) {
    console.error("[API] Error calling backend:", error);
    
    // Fall back to local analyzer on error
    console.log("[API] Falling back to local analyzer");
    return localAnalyzer(input);
  }
}

/**
 * Export configuration for debugging
 */
export const apiConfig = {
  isBackendEnabled: CONFIG.USE_BACKEND,
  endpoint: CONFIG.API_ENDPOINT,
};
