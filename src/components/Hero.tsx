import { ArrowRight, Sparkles, Zap, Shield } from "lucide-react";
import { Button } from "@/components/ui/button";

const Hero = () => {
  return (
    <section className="relative min-h-screen overflow-hidden pt-16">
      {/* Background Effects */}
      <div className="absolute inset-0 -z-10">
        <div className="absolute left-1/4 top-1/4 h-96 w-96 rounded-full bg-primary/10 blur-3xl" />
        <div className="absolute right-1/4 bottom-1/4 h-96 w-96 rounded-full bg-accent/10 blur-3xl" />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-primary/5 via-transparent to-transparent" />
      </div>

      <div className="container mx-auto flex min-h-[calc(100vh-4rem)] flex-col items-center justify-center px-4 text-center">
        {/* Badge */}
        <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-border/50 bg-secondary/50 px-4 py-2 text-sm backdrop-blur-sm animate-fade-in">
          <Sparkles className="h-4 w-4 text-primary" />
          <span className="text-muted-foreground">AI-Powered AWS Recommendations</span>
        </div>

        {/* Main Heading */}
        <h1 className="mb-6 max-w-4xl text-4xl font-bold tracking-tight sm:text-5xl md:text-6xl lg:text-7xl animate-fade-in" style={{ animationDelay: "0.1s" }}>
          Find the <span className="bg-gradient-to-r from-primary via-primary to-accent bg-clip-text text-transparent">Right AWS Services</span> for Your Project
        </h1>

        {/* Subtitle */}
        <p className="mb-8 max-w-2xl text-lg text-muted-foreground sm:text-xl animate-fade-in" style={{ animationDelay: "0.2s" }}>
          Stop guessing. Get personalized AWS architecture recommendations based on your project requirements, budget, and scale. Perfect for students, startups, and enterprises.
        </p>

        {/* CTA Buttons */}
        <div className="mb-12 flex flex-col gap-4 sm:flex-row animate-fade-in" style={{ animationDelay: "0.3s" }}>
          <Button variant="hero" size="xl" asChild>
            <a href="#analyzer">
              Start Analyzing
              <ArrowRight className="h-5 w-5" />
            </a>
          </Button>
          <Button variant="glass" size="xl" asChild>
            <a href="#how-it-works">
              Learn More
            </a>
          </Button>
        </div>

        {/* Feature Pills */}
        <div className="flex flex-wrap justify-center gap-4 animate-fade-in" style={{ animationDelay: "0.4s" }}>
          <div className="flex items-center gap-2 rounded-full bg-secondary/50 px-4 py-2 text-sm">
            <Zap className="h-4 w-4 text-primary" />
            <span>Free Tier Optimized</span>
          </div>
          <div className="flex items-center gap-2 rounded-full bg-secondary/50 px-4 py-2 text-sm">
            <Shield className="h-4 w-4 text-success" />
            <span>Best Practices</span>
          </div>
          <div className="flex items-center gap-2 rounded-full bg-secondary/50 px-4 py-2 text-sm">
            <Sparkles className="h-4 w-4 text-accent" />
            <span>Smart Analysis</span>
          </div>
        </div>
      </div>

      {/* Scroll Indicator */}
      <div className="absolute bottom-8 left-1/2 -translate-x-1/2 animate-bounce">
        <div className="h-10 w-6 rounded-full border-2 border-muted-foreground/30 p-1">
          <div className="h-2 w-1 rounded-full bg-muted-foreground/50 mx-auto animate-pulse" />
        </div>
      </div>
    </section>
  );
};

export default Hero;
