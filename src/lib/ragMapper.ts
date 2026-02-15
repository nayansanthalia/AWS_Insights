import { AnalysisResult, AWSService, MaturityLevel, RoadmapStep } from "@/types/aws";

// Helper to map RAG response to Frontend AnalysisResult
export function mapRagToAnalysisResult(ragData: any): AnalysisResult {
    // ragData is the JSON object from backend "analysis" field

    const services: AWSService[] = (ragData.recommended_services || []).map((s: any) => ({
        name: s.service,
        icon: "aws-icon", // Placeholder, ideally map to actual icons or use a generic AWS icon
        description: s.reason, // Use reason as description for now
        reason: s.reason,
        costCategory: s.cost_implication?.toLowerCase() || "medium",
        freeTierEligible: false // RAG doesn't provide this yet, default false
    }));

    const confidenceStr = ragData.confidence || "Medium";
    const score = confidenceStr.toLowerCase() === "high" ? 9 : confidenceStr.toLowerCase() === "low" ? 5 : 7;

    const maturity: MaturityLevel = "mvp-ready"; // Default

    // Construct roadmap from architecture notes if possible, or generic
    const roadmap: RoadmapStep[] = [
        {
            step: 1,
            title: "Core Infrastructure",
            description: "Set up the foundational services.",
            services: services.slice(0, 2).map(s => s.name),
            duration: "1-2 Weeks"
        },
        {
            step: 2,
            title: "Application Layer",
            description: "Deploy the main application logic.",
            services: services.slice(2, 4).map(s => s.name),
            duration: "2-4 Weeks"
        },
        {
            step: 3,
            title: "Optimization & Scale",
            description: "Optimize for cost and performance.",
            services: services.slice(4).map(s => s.name),
            duration: "Ongoing"
        }
    ];

    return {
        services,
        feasibilityScore: score,
        maturityLevel: maturity,
        roadmap,
        summary: ragData.architecture_notes || "No summary provided.",
        _explanations: {
            main: ragData.architecture_notes,
            cost: "See service cost categories.",
            scalability: ragData.scalability,
            ollamaAvailable: true
        }
    };
}
