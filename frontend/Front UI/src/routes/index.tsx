import { createFileRoute, Link } from "@tanstack/react-router";
import { Activity, AlertTriangle, Clock3, Cpu, Leaf, Play, RefreshCcw, Server, Sparkles, Zap } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api/client";
import { MetricCard } from "@/components/fleet/metric-card";
import { ActivityFeed } from "@/components/fleet/activity-feed";
import { PageHeader } from "@/components/fleet/page-header";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AreaTrend } from "@/components/fleet/charts";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Dashboard — Linux Fleet Manager" },
      { name: "description", content: "Fleet health, predictions, and carbon at a glance." },
      { property: "og:title", content: "Dashboard — Linux Fleet Manager" },
    ],
  }),
  component: Dashboard,
});

function Dashboard() {
  const nodes = api.useNodes();
  const predictions = api.usePredictions();
  const carbon = api.useCarbon();
  const audit = api.useAudit();
  const backgroundJobs = api.useBackgroundJobs();

  const up = nodes.filter((n) => n.status === "up").length;
  const down = nodes.filter((n) => n.status === "down").length;
  const critical = predictions.filter((p) => p.severity === "critical").length;
  const topCpu = [...nodes].sort((a, b) => b.cpu - a.cpu)[0];
  const carbonDelta =
    carbon.yesterdayKg > 0
      ? (((carbon.todayKg - carbon.yesterdayKg) / carbon.yesterdayKg) * 100).toFixed(1)
      : "0";
  const autoHeals = audit.filter((a) => a.actorName === "auto-heal" && a.status === "ok").length;

  return (
    <div>
      <PageHeader
        title="Fleet overview"
        description="Predictions and carbon footprint first — raw metrics second."
      />
      <div className="grid gap-4 p-6 md:grid-cols-2 lg:grid-cols-3">
        <MetricCard
          title="Fleet health"
          value={
            <span>
              {up}
              <span className="text-muted-foreground">/{nodes.length}</span>
            </span>
          }
          delta={down > 0 ? { value: `${down} offline`, trend: "up" } : { value: "All up", trend: "down" }}
          icon={Server}
          tone={down > 0 ? "warning" : "success"}
          hint="nodes reporting"
        />
        <MetricCard
          title="Predicted failures"
          value={predictions.length}
          delta={critical > 0 ? { value: `${critical} critical`, trend: "up" } : undefined}
          icon={Sparkles}
          tone="predict"
          hint="next 7 days"
        />
        <MetricCard
          title="Today's carbon"
          value={`${carbon.todayKg.toFixed(1)} kg`}
          delta={{
            value: `${carbonDelta}% vs yesterday`,
            trend: carbon.todayKg < carbon.yesterdayKg ? "down" : "up",
          }}
          icon={Leaf}
          tone="carbon"
          hint={`grid ${carbon.gridIntensity} gCO₂/kWh`}
        />
        <MetricCard
          title="Self-healing today"
          value={autoHeals}
          icon={Activity}
          tone="success"
          hint="actions executed"
        />
        <MetricCard
          title="Top CPU node"
          value={topCpu ? topCpu.hostname : "—"}
          delta={topCpu ? { value: `${topCpu.cpu}% load`, trend: topCpu.cpu > 80 ? "up" : "flat" } : undefined}
          icon={Cpu}
          tone={topCpu && topCpu.cpu > 80 ? "warning" : "default"}
          hint={
            topCpu && (
              <Link to="/nodes" className="text-primary hover:underline">
                View nodes →
              </Link>
            )
          }
        />
        <MetricCard
          title="Demand response"
          value="0.6 kg"
          delta={{ value: "shift backup window", trend: "down" }}
          icon={Zap}
          tone="carbon"
          hint={
            <Link to="/demand-response" className="text-primary hover:underline">
              Review →
            </Link>
          }
        />

        <Card className="p-5 md:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Carbon last 24h</p>
              <p className="text-sm text-muted-foreground">kg CO₂ emitted across the fleet</p>
            </div>
            <Button asChild variant="ghost" size="sm">
              <Link to="/carbon">Open carbon →</Link>
            </Button>
          </div>
          <AreaTrend data={carbon.series} xKey="t" yKey="kg" color="var(--carbon)" unit=" kg" />
        </Card>

        <Card className="p-5">
          <div className="mb-3 flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Critical predictions</p>
            <AlertTriangle className="h-4 w-4 text-destructive" />
          </div>
          <ul className="space-y-3">
            {predictions.slice(0, 3).map((p) => (
              <li key={p.id} className="rounded-md border border-border p-3">
                <p className="text-sm font-medium">{p.title}</p>
                <p className="text-xs text-muted-foreground">
                  {p.hostname} · {Math.round(p.confidence * 100)}% confidence
                </p>
              </li>
            ))}
          </ul>
          <Button asChild variant="ghost" size="sm" className="mt-3 w-full">
            <Link to="/predictions">All predictions →</Link>
          </Button>
        </Card>

        <Card className="p-5 md:col-span-2 lg:col-span-3">
          <div className="mb-2 flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Recent activity</p>
            <Button asChild variant="ghost" size="sm">
              <Link to="/automation">Audit log →</Link>
            </Button>
          </div>
          <ActivityFeed events={audit} limit={6} />
        </Card>

        <Card className="p-5 md:col-span-2 lg:col-span-3">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Background jobs</p>
              <p className="text-sm text-muted-foreground">Prediction scans, carbon snapshots, and rule evaluation.</p>
            </div>
            <Button
              size="sm"
              variant="outline"
              onClick={async () => {
                await api.runBackgroundJobs("all");
                toast.success("Background jobs queued");
              }}
            >
              <Play className="mr-2 h-4 w-4" /> Run now
            </Button>
          </div>

          <div className="grid gap-3 md:grid-cols-3">
            {(["predictions", "carbon", "rules"] as const).map((jobName) => {
              const job = backgroundJobs?.jobs[jobName];
              const interval = backgroundJobs?.intervals[jobName] ?? 0;
              return (
                <div key={jobName} className="rounded-lg border border-border bg-muted/20 p-4">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <p className="text-sm font-medium capitalize">{jobName}</p>
                    <span
                      className={[
                        "inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium",
                        job?.running
                          ? "bg-warning/15 text-warning"
                          : job?.lastError
                            ? "bg-destructive/10 text-destructive"
                            : "bg-success/10 text-success",
                      ].join(" ")}
                    >
                      {job?.running ? "running" : job?.lastError ? "error" : "idle"}
                    </span>
                  </div>
                  <div className="space-y-2 text-xs text-muted-foreground">
                    <div className="flex items-start gap-2">
                      <Clock3 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        every {Math.round(interval / 60) || 0}m · runs {job?.runs ?? 0}
                      </span>
                    </div>
                    <div className="flex items-start gap-2">
                      <RefreshCcw className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        last {job?.lastFinishedAt ? new Date(job.lastFinishedAt).toLocaleString() : "not yet run"}
                      </span>
                    </div>
                    <div className="flex items-start gap-2">
                      <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        {job?.lastResult ? JSON.stringify(job.lastResult) : "waiting for the first pass"}
                      </span>
                    </div>
                    {job?.lastError && <p className="text-destructive">{job.lastError}</p>}
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      </div>
    </div>
  );
}
