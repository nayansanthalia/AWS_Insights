import { useState } from "react";
import { Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { ProjectInput, ProjectType, BudgetLevel, ScaleLevel } from "@/types/aws";

interface ProjectFormProps {
  onSubmit: (data: ProjectInput) => void;
  isLoading?: boolean;
}

const ProjectForm = ({ onSubmit, isLoading }: ProjectFormProps) => {
  const [projectIdea, setProjectIdea] = useState("");
  const [projectType, setProjectType] = useState<ProjectType>("student");
  const [budget, setBudget] = useState<BudgetLevel>("low");
  const [scale, setScale] = useState<ScaleLevel>("small");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectIdea.trim()) return;
    onSubmit({ projectIdea, projectType, budget, scale });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-8">
      {/* Project Idea */}
      <div className="space-y-3">
        <Label htmlFor="projectIdea" className="text-base font-medium">
          Describe Your Project Idea
        </Label>
        <Textarea
          id="projectIdea"
          placeholder="e.g., A mobile app for tracking fitness goals with user authentication, storing workout data, and sending daily reminders..."
          value={projectIdea}
          onChange={(e) => setProjectIdea(e.target.value)}
          className="min-h-[120px] resize-none bg-secondary/50 border-border/50 focus:border-primary transition-colors"
          required
        />
        <p className="text-xs text-muted-foreground">
          Be specific about features like authentication, databases, file uploads, notifications, etc.
        </p>
      </div>

      {/* Project Type */}
      <div className="space-y-3">
        <Label className="text-base font-medium">Project Type</Label>
        <RadioGroup
          value={projectType}
          onValueChange={(v) => setProjectType(v as ProjectType)}
          className="grid grid-cols-1 gap-3 sm:grid-cols-3"
        >
          {[
            { value: "student", label: "Student Project", desc: "Learning & experimentation" },
            { value: "startup", label: "Startup MVP", desc: "Production-ready prototype" },
            { value: "enterprise", label: "Enterprise System", desc: "Scalable business app" },
          ].map((option) => (
            <Label
              key={option.value}
              className={`flex cursor-pointer flex-col rounded-xl border p-4 transition-all ${
                projectType === option.value
                  ? "border-primary bg-primary/5"
                  : "border-border/50 bg-secondary/30 hover:border-border"
              }`}
            >
              <div className="flex items-center gap-2">
                <RadioGroupItem value={option.value} id={option.value} />
                <span className="font-medium">{option.label}</span>
              </div>
              <span className="mt-1 text-xs text-muted-foreground pl-6">{option.desc}</span>
            </Label>
          ))}
        </RadioGroup>
      </div>

      {/* Budget */}
      <div className="space-y-3">
        <Label className="text-base font-medium">Budget Level</Label>
        <RadioGroup
          value={budget}
          onValueChange={(v) => setBudget(v as BudgetLevel)}
          className="grid grid-cols-2 gap-3 sm:grid-cols-4"
        >
          {[
            { value: "none", label: "No Budget", color: "text-success" },
            { value: "low", label: "Low", color: "text-success" },
            { value: "medium", label: "Medium", color: "text-warning" },
            { value: "high", label: "High", color: "text-primary" },
          ].map((option) => (
            <Label
              key={option.value}
              className={`flex cursor-pointer items-center gap-2 rounded-xl border p-4 transition-all ${
                budget === option.value
                  ? "border-primary bg-primary/5"
                  : "border-border/50 bg-secondary/30 hover:border-border"
              }`}
            >
              <RadioGroupItem value={option.value} id={`budget-${option.value}`} />
              <span className={`font-medium ${option.color}`}>{option.label}</span>
            </Label>
          ))}
        </RadioGroup>
      </div>

      {/* Scale */}
      <div className="space-y-3">
        <Label className="text-base font-medium">Expected Scale (Users)</Label>
        <RadioGroup
          value={scale}
          onValueChange={(v) => setScale(v as ScaleLevel)}
          className="grid grid-cols-1 gap-3 sm:grid-cols-3"
        >
          {[
            { value: "small", label: "Small", desc: "< 1,000 users" },
            { value: "medium", label: "Medium", desc: "1,000 - 100,000 users" },
            { value: "large", label: "Large", desc: "100,000+ users" },
          ].map((option) => (
            <Label
              key={option.value}
              className={`flex cursor-pointer flex-col rounded-xl border p-4 transition-all ${
                scale === option.value
                  ? "border-primary bg-primary/5"
                  : "border-border/50 bg-secondary/30 hover:border-border"
              }`}
            >
              <div className="flex items-center gap-2">
                <RadioGroupItem value={option.value} id={`scale-${option.value}`} />
                <span className="font-medium">{option.label}</span>
              </div>
              <span className="mt-1 text-xs text-muted-foreground pl-6">{option.desc}</span>
            </Label>
          ))}
        </RadioGroup>
      </div>

      {/* Submit Button */}
      <Button
        type="submit"
        variant="hero"
        size="xl"
        className="w-full"
        disabled={isLoading || !projectIdea.trim()}
      >
        {isLoading ? (
          <>
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary-foreground border-t-transparent" />
            Analyzing...
          </>
        ) : (
          <>
            Analyze My Project
            <Send className="h-5 w-5" />
          </>
        )}
      </Button>
    </form>
  );
};

export default ProjectForm;
