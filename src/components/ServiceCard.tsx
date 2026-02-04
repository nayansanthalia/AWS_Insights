import {
  Zap, Network, HardDrive, Database, Users, Globe, Smartphone,
  Mail, Bell, Layers, Server, Container, Cpu, GitBranch,
  Eye, Brain, Sparkles, Activity
} from "lucide-react";
import { AWSService, CostCategory } from "@/types/aws";

const iconMap: Record<string, React.ComponentType<{ className?: string }>> = {
  Zap, Network, HardDrive, Database, Users, Globe, Smartphone,
  Mail, Bell, Layers, Server, Container, Cpu, GitBranch,
  Eye, Brain, Sparkles, Activity,
};

const costColors: Record<CostCategory, { bg: string; text: string; label: string }> = {
  free: { bg: "bg-success/10", text: "text-success", label: "Free Tier" },
  low: { bg: "bg-success/10", text: "text-success", label: "Low Cost" },
  medium: { bg: "bg-warning/10", text: "text-warning", label: "Medium Cost" },
  high: { bg: "bg-destructive/10", text: "text-destructive", label: "High Cost" },
};

interface ServiceCardProps {
  service: AWSService;
  index: number;
}

const ServiceCard = ({ service, index }: ServiceCardProps) => {
  const IconComponent = iconMap[service.icon] || Zap;
  const costInfo = costColors[service.costCategory];

  return (
    <div
      className="group rounded-2xl border border-border/50 bg-card/50 p-6 backdrop-blur-sm transition-all hover:border-primary/50 hover:shadow-lg hover:shadow-primary/5 animate-fade-in"
      style={{ animationDelay: `${index * 0.1}s` }}
    >
      {/* Header */}
      <div className="mb-4 flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br from-primary/20 to-accent/20">
            <IconComponent className="h-6 w-6 text-primary" />
          </div>
          <div>
            <h3 className="font-semibold">{service.name}</h3>
            <p className="text-xs text-muted-foreground">{service.description}</p>
          </div>
        </div>
      </div>

      {/* Cost Badge */}
      <div className="mb-4 flex items-center gap-2">
        <span className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-medium ${costInfo.bg} ${costInfo.text}`}>
          {costInfo.label}
        </span>
        {service.freeTierEligible && (
          <span className="inline-flex items-center gap-1 rounded-full border border-success/30 bg-success/5 px-3 py-1 text-xs font-medium text-success">
            ✓ Free Tier
          </span>
        )}
      </div>

      {/* Reason */}
      <div className="rounded-lg bg-secondary/50 p-3">
        <p className="text-sm text-muted-foreground">
          <span className="font-medium text-foreground">Why: </span>
          {service.reason}
        </p>
      </div>
    </div>
  );
};

export default ServiceCard;
