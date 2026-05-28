import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Sparkles, Wand2, X, RefreshCw, TrendingUp, TrendingDown, Minus } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api/client";
import { queryClient } from "@/lib/api/query-client";
import { queryKeys } from "@/lib/api/keys";
import { PageHeader } from "@/components/fleet/page-header";
import { SeverityBadge } from "@/components/fleet/status-badge";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AreaTrend } from "@/components/fleet/charts";
import { formatHours } from "@/lib/format";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/predictions")({
  head: () => ({
    meta: [
      { title: "Predictions — Linux Fleet Manager" },
      { name: "description", content: "Predicted failures with confidence scores and one-click remediation." },
      { property: "og:title", content: "Predictions — Linux Fleet Manager" },
    ],
  }),
  component: PredictionsPage,
});

function PredictionsPage() {
  const predictions = api.usePredictions();
  const [selected, setSelected] = useState<string | null>(predictions[0]?.id ?? null);
  const active = predictions.find((p) => p.id === selected) ?? predictions[0];

  const borderTone = (s: string) =>
    s === "critical" ? "border-l-destructive" : s === "warning" ? "border-l-warning" : "border-l-predict";

  // Determine trend from history
  const getTrendIndicator = (history: any[]) => {
    if (!history || history.length < 2) return { icon: Minus, label: "stable", color: "text-muted-foreground" };
    
    const first = history[0]?.score ?? 0;
    const last = history[history.length - 1]?.score ?? 0;
    const change = last - first;
    
    if (change > 0.1) {
      return { icon: TrendingUp, label: "rising", color: "text-destructive" };
    } else if (change < -0.1) {
      return { icon: TrendingDown, label: "falling", color: "text-green-600" };
    } else {
      return { icon: Minus, label: "stable", color: "text-muted-foreground" };
    }
  };

  return (
    <div>
      <PageHeader
        title="Predictions & health"
        description="Detected anomalies and forecast failures. Act before alerts fire."
        actions={
          <Button
            size="sm"
            variant="outline"
            onClick={async () => {
              try {
                await queryClient.invalidateQueries({ queryKey: queryKeys.predictions });
                toast.success("Predictions refreshed");
              } catch (e) {
                toast.error("Failed to refresh predictions");
              }
            }}
          >
            <RefreshCw className="mr-2 h-4 w-4" /> Refresh
          </Button>
        }
      />
      <div className="grid gap-6 p-6 lg:grid-cols-[1fr_1.2fr]">
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Sparkles className="h-4 w-4 text-predict" />
            {predictions.length} predicted issue{predictions.length === 1 ? "" : "s"} in next 7 days
          </div>
          {predictions.length === 0 && (
            <Card className="p-8 text-center text-sm text-muted-foreground">
              No predictions right now. Your fleet looks healthy.
            </Card>
          )}
          {predictions.map((p) => {
            const trend = getTrendIndicator(p.history);
            const TrendIcon = trend.icon;
            return (
              <Card
                key={p.id}
                className={cn(
                  "cursor-pointer border-l-4 p-4 transition-colors hover:bg-accent/40",
                  borderTone(p.severity),
                  selected === p.id && "bg-accent/60",
                )}
                onClick={() => setSelected(p.id)}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <SeverityBadge severity={p.severity} />
                      <span className="text-xs text-muted-foreground">{p.hostname}</span>
                    </div>
                    <p className="mt-1.5 font-medium">{p.title}</p>
                    <p className="mt-0.5 text-sm text-muted-foreground">{p.detail}</p>
                  </div>
                  <div className="text-right">
                    <div className="text-2xl font-semibold tabular-nums">{Math.round(p.confidence * 100)}%</div>
                    <div className="text-[10px] uppercase tracking-wide text-muted-foreground">confidence</div>
                  </div>
                </div>
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <span className="text-xs text-muted-foreground">ETA {formatHours(p.etaHours)}</span>
                  <span className="text-xs text-muted-foreground">·</span>
                  <span className="font-mono text-xs text-muted-foreground">{p.metric}</span>
                  <TrendIcon className={cn("h-3.5 w-3.5", trend.color)} />
                  <div className="ml-auto flex gap-1.5">
                    <Button
                      size="sm"
                      variant="default"
                      onClick={(e) => {
                        e.stopPropagation();
                        api.autoHealPrediction(p.id);
                        toast.success("Auto-heal triggered");
                      }}
                    >
                      <Wand2 className="mr-1.5 h-3.5 w-3.5" /> Auto-heal
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={(e) => {
                        e.stopPropagation();
                        api.dismissPrediction(p.id);
                        toast.message("Prediction dismissed");
                      }}
                    >
                      <X className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>

        <Card className="p-5">
          {active ? (
            <>
              <div className="mb-4">
                <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Anomaly score (24h)</p>
                <p className="mt-0.5 text-sm">
                  <span className="font-semibold">{active.hostname}</span> · {active.metric}
                </p>
              </div>
              <AreaTrend data={active.history} xKey="t" yKey="score" color="var(--predict)" height={260} />
              <div className="mt-6 grid grid-cols-3 gap-3 text-sm">
                <div className="rounded-md border border-border p-3">
                  <div className="text-xs uppercase text-muted-foreground">Severity</div>
                  <div className="mt-1"><SeverityBadge severity={active.severity} /></div>
                </div>
                <div className="rounded-md border border-border p-3">
                  <div className="text-xs uppercase text-muted-foreground">Confidence</div>
                  <div className="mt-1 text-lg font-semibold">{Math.round(active.confidence * 100)}%</div>
                </div>
                <div className="rounded-md border border-border p-3">
                  <div className="text-xs uppercase text-muted-foreground">ETA</div>
                  <div className="mt-1 text-lg font-semibold">{formatHours(active.etaHours)}</div>
                </div>
              </div>
            </>
          ) : (
            <p className="text-sm text-muted-foreground">Select a prediction to see history.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
