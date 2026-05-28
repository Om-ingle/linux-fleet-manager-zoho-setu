import { cn } from "@/lib/utils";
import type { NodeStatus, PredictionSeverity } from "@/lib/api/types";

const dot = "inline-block h-1.5 w-1.5 rounded-full";

export function NodeStatusBadge({ status }: { status: NodeStatus }) {
  const map = {
    up: { label: "Up", cls: "bg-success/15 text-success", d: "bg-success" },
    warning: { label: "Warning", cls: "bg-warning/15 text-warning", d: "bg-warning" },
    down: { label: "Offline", cls: "bg-destructive/15 text-destructive", d: "bg-destructive" },
  }[status];
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium", map.cls)}>
      <span className={cn(dot, map.d)} />
      {map.label}
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: PredictionSeverity }) {
  const map = {
    critical: { label: "Critical", cls: "bg-destructive/15 text-destructive", d: "bg-destructive" },
    warning: { label: "Warning", cls: "bg-warning/15 text-warning", d: "bg-warning" },
    info: { label: "Info", cls: "bg-predict/15 text-predict", d: "bg-predict" },
  }[severity];
  return (
    <span className={cn("inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium", map.cls)}>
      <span className={cn(dot, map.d)} />
      {map.label}
    </span>
  );
}
