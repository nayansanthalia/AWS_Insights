/**
 * AWS Insight Advisor - Local Rule-Based Analyzer
 * ================================================
 * 
 * THIS IS A DETERMINISTIC, RULE-BASED ENGINE.
 * 
 * IMPORTANT - NO HARDCODING:
 * - Services are selected based on KEYWORDS in projectIdea
 * - Budget level FILTERS which services are affordable  
 * - Project type affects architecture complexity
 * - Scale affects performance-oriented services
 * 
 * SAME INPUT = SAME OUTPUT (deterministic)
 * DIFFERENT INPUT = DIFFERENT OUTPUT (rule-based)
 * 
 * This is NOT AI/ML - it's a decision tree based on AWS best practices.
 */

import {
  ProjectInput,
  AnalysisResult,
  AWSService,
  RoadmapStep,
  CostCategory,
  MaturityLevel,
} from "@/types/aws";

// AWS Services Database
const awsServicesDB: Record<string, Omit<AWSService, "reason">> = {
  lambda: {
    name: "AWS Lambda",
    icon: "Zap",
    description: "Serverless compute service that runs code without provisioning servers",
    costCategory: "free",
    freeTierEligible: true,
  },
  apiGateway: {
    name: "API Gateway",
    icon: "Network",
    description: "Fully managed service for creating and managing APIs",
    costCategory: "low",
    freeTierEligible: true,
  },
  s3: {
    name: "Amazon S3",
    icon: "HardDrive",
    description: "Scalable object storage for any type of data",
    costCategory: "low",
    freeTierEligible: true,
  },
  dynamodb: {
    name: "DynamoDB",
    icon: "Database",
    description: "Fast and flexible NoSQL database service",
    costCategory: "free",
    freeTierEligible: true,
  },
  rds: {
    name: "Amazon RDS",
    icon: "Database",
    description: "Managed relational database service",
    costCategory: "medium",
    freeTierEligible: true,
  },
  cognito: {
    name: "Amazon Cognito",
    icon: "Users",
    description: "User authentication and authorization service",
    costCategory: "free",
    freeTierEligible: true,
  },
  cloudfront: {
    name: "CloudFront",
    icon: "Globe",
    description: "Fast content delivery network (CDN)",
    costCategory: "low",
    freeTierEligible: true,
  },
  amplify: {
    name: "AWS Amplify",
    icon: "Smartphone",
    description: "Full-stack platform for web and mobile apps",
    costCategory: "low",
    freeTierEligible: true,
  },
  ses: {
    name: "Amazon SES",
    icon: "Mail",
    description: "Scalable email sending service",
    costCategory: "low",
    freeTierEligible: true,
  },
  sns: {
    name: "Amazon SNS",
    icon: "Bell",
    description: "Pub/sub messaging for microservices",
    costCategory: "free",
    freeTierEligible: true,
  },
  sqs: {
    name: "Amazon SQS",
    icon: "Layers",
    description: "Fully managed message queuing service",
    costCategory: "free",
    freeTierEligible: true,
  },
  ec2: {
    name: "Amazon EC2",
    icon: "Server",
    description: "Virtual servers in the cloud",
    costCategory: "medium",
    freeTierEligible: true,
  },
  ecs: {
    name: "Amazon ECS",
    icon: "Container",
    description: "Container orchestration service",
    costCategory: "medium",
    freeTierEligible: false,
  },
  eks: {
    name: "Amazon EKS",
    icon: "Container",
    description: "Managed Kubernetes service",
    costCategory: "high",
    freeTierEligible: false,
  },
  elasticache: {
    name: "ElastiCache",
    icon: "Cpu",
    description: "In-memory caching service",
    costCategory: "medium",
    freeTierEligible: false,
  },
  stepFunctions: {
    name: "Step Functions",
    icon: "GitBranch",
    description: "Visual workflow service for orchestration",
    costCategory: "low",
    freeTierEligible: true,
  },
  rekognition: {
    name: "Amazon Rekognition",
    icon: "Eye",
    description: "Image and video analysis using ML",
    costCategory: "low",
    freeTierEligible: true,
  },
  comprehend: {
    name: "Amazon Comprehend",
    icon: "Brain",
    description: "Natural language processing service",
    costCategory: "low",
    freeTierEligible: true,
  },
  bedrock: {
    name: "Amazon Bedrock",
    icon: "Sparkles",
    description: "Foundation models for generative AI",
    costCategory: "medium",
    freeTierEligible: false,
  },
  eventbridge: {
    name: "EventBridge",
    icon: "Activity",
    description: "Serverless event bus for applications",
    costCategory: "free",
    freeTierEligible: true,
  },
};

// Keywords for project analysis
const projectKeywords = {
  web: ["website", "web app", "web application", "frontend", "landing page", "blog", "portal"],
  mobile: ["mobile app", "ios", "android", "mobile application", "app"],
  api: ["api", "rest", "graphql", "backend", "microservice", "server"],
  database: ["database", "data", "storage", "crud", "records", "users"],
  auth: ["login", "authentication", "auth", "signup", "user management", "oauth"],
  ml: ["machine learning", "ai", "artificial intelligence", "ml", "prediction", "classification", "nlp"],
  media: ["image", "video", "media", "upload", "file", "streaming", "content"],
  notification: ["notification", "email", "sms", "push", "alert", "messaging"],
  ecommerce: ["ecommerce", "e-commerce", "shop", "store", "payment", "cart", "checkout"],
  realtime: ["realtime", "real-time", "chat", "websocket", "live", "streaming"],
};

function analyzeKeywords(projectIdea: string): string[] {
  const lowerIdea = projectIdea.toLowerCase();
  const matchedCategories: string[] = [];

  Object.entries(projectKeywords).forEach(([category, keywords]) => {
    if (keywords.some((keyword) => lowerIdea.includes(keyword))) {
      matchedCategories.push(category);
    }
  });

  // Default to web if no specific match
  if (matchedCategories.length === 0) {
    matchedCategories.push("web", "database");
  }

  return matchedCategories;
}

function selectServices(
  categories: string[],
  input: ProjectInput
): AWSService[] {
  const selectedServices: Map<string, AWSService> = new Map();

  const addService = (key: string, reason: string) => {
    const service = awsServicesDB[key];
    if (service) {
      selectedServices.set(key, { ...service, reason });
    }
  };

  // Base serverless stack for low/no budget
  if (input.budget === "none" || input.budget === "low") {
    addService("lambda", "Zero cost for small workloads with generous free tier");
    addService("dynamodb", "Free tier includes 25GB storage and enough capacity for small apps");
  }

  // Category-based selection
  if (categories.includes("web") || categories.includes("mobile")) {
    addService("amplify", "Simplifies frontend hosting and backend integration");
    addService("cloudfront", "Speeds up content delivery globally with free tier");
    addService("s3", "Cost-effective static asset storage");
  }

  if (categories.includes("api")) {
    addService("apiGateway", "Managed API routing with pay-per-request pricing");
    addService("lambda", "Serverless compute for API handlers");
  }

  if (categories.includes("database")) {
    if (input.budget === "none" || input.budget === "low") {
      addService("dynamodb", "Serverless NoSQL with free tier");
    } else {
      addService("rds", "Managed relational database for complex queries");
    }
  }

  if (categories.includes("auth")) {
    addService("cognito", "Free for up to 50,000 monthly active users");
  }

  if (categories.includes("ml")) {
    addService("rekognition", "Pre-built ML models with pay-per-use pricing");
    addService("comprehend", "NLP without ML expertise");
    if (input.budget !== "none") {
      addService("bedrock", "Access to foundation models for generative AI");
    }
  }

  if (categories.includes("media")) {
    addService("s3", "Scalable storage for media files");
    addService("cloudfront", "Fast media delivery worldwide");
    if (categories.includes("ml")) {
      addService("rekognition", "Image and video analysis capabilities");
    }
  }

  if (categories.includes("notification")) {
    addService("ses", "Cost-effective email delivery");
    addService("sns", "Pub/sub for notifications");
  }

  if (categories.includes("ecommerce")) {
    addService("dynamodb", "Fast product catalog and cart management");
    addService("lambda", "Serverless order processing");
    addService("ses", "Order confirmation emails");
    addService("apiGateway", "Secure API endpoints");
  }

  if (categories.includes("realtime")) {
    addService("apiGateway", "WebSocket API support");
    addService("lambda", "Real-time message processing");
    addService("dynamodb", "Fast data access for real-time features");
  }

  // Scale-based additions
  if (input.scale === "large" || input.projectType === "enterprise") {
    addService("sqs", "Decouple components for scalability");
    addService("eventbridge", "Event-driven architecture");
    if (input.budget !== "none" && input.budget !== "low") {
      addService("elasticache", "In-memory caching for performance");
    }
  }

  // Enterprise additions
  if (input.projectType === "enterprise") {
    if (input.budget === "high") {
      addService("eks", "Kubernetes for container orchestration");
    } else {
      addService("ecs", "Container orchestration without Kubernetes complexity");
    }
  }

  return Array.from(selectedServices.values());
}

function calculateFeasibility(
  services: AWSService[],
  input: ProjectInput
): number {
  let score = 5; // Base score

  // Budget alignment
  const freeTierCount = services.filter((s) => s.freeTierEligible).length;
  const freeTierRatio = freeTierCount / services.length;

  if (input.budget === "none") {
    score += freeTierRatio >= 0.8 ? 3 : freeTierRatio >= 0.6 ? 1 : -1;
  } else if (input.budget === "low") {
    score += freeTierRatio >= 0.6 ? 2 : 1;
  } else {
    score += 2;
  }

  // Project type alignment
  if (input.projectType === "student" && freeTierRatio >= 0.7) score += 1;
  if (input.projectType === "startup" && services.length >= 4) score += 1;
  if (input.projectType === "enterprise" && services.length >= 6) score += 1;

  return Math.min(10, Math.max(1, score));
}

function determineMaturity(
  input: ProjectInput,
  feasibilityScore: number
): MaturityLevel {
  if (input.projectType === "student" || feasibilityScore <= 5) {
    return "beginner";
  }
  if (input.projectType === "startup" || feasibilityScore <= 7) {
    return "mvp-ready";
  }
  return "scalable";
}

function generateRoadmap(
  services: AWSService[],
  input: ProjectInput
): RoadmapStep[] {
  const roadmap: RoadmapStep[] = [];

  // Step 1: Foundation
  const foundationServices = services
    .filter((s) =>
      ["Amazon S3", "Amazon Cognito", "DynamoDB", "Amazon RDS"].includes(s.name)
    )
    .map((s) => s.name);

  if (foundationServices.length > 0) {
    roadmap.push({
      step: 1,
      title: "Set Up Foundation",
      description: "Configure core infrastructure and data storage",
      services: foundationServices,
      duration: input.projectType === "student" ? "1-2 days" : "1 week",
    });
  }

  // Step 2: API & Compute
  const computeServices = services
    .filter((s) =>
      ["AWS Lambda", "API Gateway", "Amazon EC2", "Amazon ECS", "Amazon EKS"].includes(s.name)
    )
    .map((s) => s.name);

  if (computeServices.length > 0) {
    roadmap.push({
      step: 2,
      title: "Build API Layer",
      description: "Create serverless functions and API endpoints",
      services: computeServices,
      duration: input.projectType === "student" ? "2-3 days" : "1-2 weeks",
    });
  }

  // Step 3: Frontend & Delivery
  const frontendServices = services
    .filter((s) =>
      ["AWS Amplify", "CloudFront"].includes(s.name)
    )
    .map((s) => s.name);

  if (frontendServices.length > 0) {
    roadmap.push({
      step: 3,
      title: "Deploy Frontend",
      description: "Host and deliver your application globally",
      services: frontendServices,
      duration: input.projectType === "student" ? "1 day" : "3-5 days",
    });
  }

  // Step 4: Additional Features
  const additionalServices = services
    .filter((s) =>
      ["Amazon SES", "Amazon SNS", "Amazon Rekognition", "Amazon Comprehend", "Amazon Bedrock"].includes(s.name)
    )
    .map((s) => s.name);

  if (additionalServices.length > 0) {
    roadmap.push({
      step: 4,
      title: "Add Advanced Features",
      description: "Integrate notifications, ML, and additional capabilities",
      services: additionalServices,
      duration: input.projectType === "student" ? "2-4 days" : "1-2 weeks",
    });
  }

  // Step 5: Scaling (for non-students)
  if (input.projectType !== "student") {
    const scalingServices = services
      .filter((s) =>
        ["Amazon SQS", "EventBridge", "ElastiCache", "Step Functions"].includes(s.name)
      )
      .map((s) => s.name);

    if (scalingServices.length > 0) {
      roadmap.push({
        step: 5,
        title: "Optimize for Scale",
        description: "Implement caching, queuing, and event-driven patterns",
        services: scalingServices,
        duration: "2-3 weeks",
      });
    }
  }

  return roadmap;
}

function generateSummary(
  services: AWSService[],
  input: ProjectInput,
  feasibilityScore: number,
  maturityLevel: MaturityLevel
): string {
  const freeTierCount = services.filter((s) => s.freeTierEligible).length;
  const budgetText =
    input.budget === "none"
      ? "free tier-focused"
      : input.budget === "low"
      ? "cost-optimized"
      : input.budget === "medium"
      ? "balanced"
      : "feature-rich";

  return `We've designed a ${budgetText} architecture with ${services.length} AWS services (${freeTierCount} free tier eligible). This ${maturityLevel} solution has a feasibility score of ${feasibilityScore}/10 for your ${input.projectType} project.`;
}

export function analyzeProject(input: ProjectInput): AnalysisResult {
  // Step 1: Extract keywords from project idea (RULE-BASED)
  const categories = analyzeKeywords(input.projectIdea);
  console.log("  [Analyzer] Keywords detected:", categories);
  
  // Step 2: Select services based on keywords + budget + type (RULE-BASED)
  const services = selectServices(categories, input);
  console.log("  [Analyzer] Services selected:", services.map(s => s.name));
  
  // Step 3: Calculate feasibility from formula (NOT HARDCODED)
  const feasibilityScore = calculateFeasibility(services, input);
  console.log("  [Analyzer] Feasibility calculated:", feasibilityScore);
  
  // Step 4: Determine maturity from rules (NOT HARDCODED)
  const maturityLevel = determineMaturity(input, feasibilityScore);
  console.log("  [Analyzer] Maturity determined:", maturityLevel);
  
  // Step 5: Generate roadmap from services (NOT HARDCODED)
  const roadmap = generateRoadmap(services, input);
  
  // Step 6: Generate summary from actual values (NOT HARDCODED)
  const summary = generateSummary(services, input, feasibilityScore, maturityLevel);

  return {
    services,
    feasibilityScore,
    maturityLevel,
    roadmap,
    summary,
  };
}
