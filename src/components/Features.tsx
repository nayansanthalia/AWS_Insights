import { DollarSign, Layers, BarChart3, Map, BookOpen, Zap } from "lucide-react";

const features = [
  {
    icon: DollarSign,
    title: "Cost Optimization",
    description: "Get free tier-first recommendations to minimize your AWS spending.",
  },
  {
    icon: Layers,
    title: "Service Matching",
    description: "Intelligent matching of AWS services to your specific project needs.",
  },
  {
    icon: BarChart3,
    title: "Feasibility Score",
    description: "Understand how realistic your project is with our 1-10 scoring system.",
  },
  {
    icon: Map,
    title: "Implementation Roadmap",
    description: "Step-by-step guide to build and deploy your architecture.",
  },
  {
    icon: BookOpen,
    title: "Beginner Friendly",
    description: "Clear explanations of why each service is recommended for your use case.",
  },
  {
    icon: Zap,
    title: "Serverless First",
    description: "Prioritize serverless solutions for lower costs and easier management.",
  },
];

const Features = () => {
  return (
    <section id="features" className="py-24">
      <div className="container mx-auto px-4">
        <div className="mb-16 text-center">
          <h2 className="mb-4 text-3xl font-bold sm:text-4xl">
            Everything You <span className="text-primary">Need</span>
          </h2>
          <p className="mx-auto max-w-2xl text-muted-foreground">
            Comprehensive analysis tools designed for developers at every level.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {features.map((feature, index) => (
            <div
              key={index}
              className="group rounded-2xl border border-border/50 bg-card/50 p-6 backdrop-blur-sm transition-all hover:border-primary/50 hover:shadow-lg hover:shadow-primary/5"
            >
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-primary/20 to-accent/20 transition-all group-hover:from-primary/30 group-hover:to-accent/30">
                <feature.icon className="h-6 w-6 text-primary" />
              </div>
              <h3 className="mb-2 text-lg font-semibold">{feature.title}</h3>
              <p className="text-sm text-muted-foreground">{feature.description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default Features;
