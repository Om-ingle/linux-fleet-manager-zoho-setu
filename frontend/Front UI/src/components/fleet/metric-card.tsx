import type { LucideIcon } from "lucide-react";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface Props {
  title: string;
  value: React.ReactNode;
  delta?: { value: string; trend: "up" | "down" | "flat" };
  icon: LucideIcon;
  tone?: "default" | "success" | "warning" | "destructive" | "carbon" | "predict";
  hint?: React.ReactNode;
  children?: React.ReactNode;
}

const toneMap: Record<NonNullable<Props["tone"]>, string> = {
  default: "text-primary bg-primary/10",
  success: "text-success bg-success/10",
  warning: "text-warning bg-warning/15",
  destructive: "text-destructive bg-destructive/10",
  carbon: "text-carbon bg-carbon/15",
  predict: "text-predict bg-predict/15",
};

export function MetricCard({ title, value, delta, icon: Icon, tone = "default", hint, children }: Props) {
  return (
    <Card className="flex flex-col gap-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-1">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{title}</p>
          <div className="text-2xl font-semibold leading-tight">{value}</div>
        </div>
        <div className={cn("flex h-9 w-9 items-center justify-center rounded-md", toneMap[tone])}>
          <Icon className="h-4 w-4" />
        </div>
      </div>
      {(delta || hint) && (
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          {delta && (
            <span
              className={cn(
                delta.trend === "down" && "text-success",
                delta.trend === "up" && "text-destructive",
              )}
            >
              {delta.value}
            </span>
          )}
          {hint && <span>{hint}</span>}
        </div>
      )}
      {children}
    </Card>
  );
}
