import { createFileRoute } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { Activity, Clock3, Play, RefreshCcw, Sparkles } from "lucide-react";
import { toast } from "sonner";

import { api } from "@/lib/api/client";
import { formatRelative } from "@/lib/format";
import { PageHeader } from "@/components/fleet/page-header";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import type { BackgroundJobRun } from "@/lib/api/types";

export const Route = createFileRoute("/jobs")({
  head: () => ({
    meta: [
      { title: "Background Jobs — Linux Fleet Manager" },
      { name: "description", content: "Prediction scans, carbon snapshots, and self-healing jobs." },
      { property: "og:title", content: "Background Jobs — Linux Fleet Manager" },
    ],
  }),
  component: JobsPage,
});

function JobsPage() {
  const jobs = api.useBackgroundJobs();
  const history = api.useBackgroundJobHistory(20);
  const [selectedRun, setSelectedRun] = useState<BackgroundJobRun | null>(null);

  const jobEntries = [
    { key: "predictions", label: "Prediction scan", icon: Sparkles },
    { key: "carbon", label: "Carbon snapshot", icon: RefreshCcw },
    { key: "rules", label: "Rule evaluator", icon: Activity },
  ] as const;

  const selectedRunDetails = useMemo(() => {
    if (!selectedRun) return null;
    return {
      title: selectedRun.jobName.replace("_", " "),
      subtitle: `${selectedRun.triggeredBy} · ${selectedRun.status}`,
    };
  }, [selectedRun]);

  return (
    <div>
      <PageHeader
        title="Background jobs"
        description="Live scheduler state for predictions, carbon, and self-healing. Manual triggers included."
      />

      <div className="grid gap-6 p-6 lg:grid-cols-2">
        <Card className="p-5 lg:col-span-2">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Scheduler</p>
              <p className="text-sm text-muted-foreground">
                {jobs?.enabled ? "Enabled and polling in the backend." : "Disabled in the current environment."}
              </p>
            </div>
            <Button
              onClick={async () => {
                await api.runBackgroundJobs("all");
                toast.success("All background jobs queued");
              }}
            >
              <Play className="mr-2 h-4 w-4" /> Run all now
            </Button>
          </div>

          <div className="grid gap-3 md:grid-cols-3">
            {jobEntries.map(({ key, label, icon: Icon }) => {
              const job = jobs?.jobs[key];
              const interval = jobs?.intervals[key] ?? 0;
              return (
                <div key={key} className="rounded-lg border border-border bg-muted/20 p-4">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <div className="flex h-8 w-8 items-center justify-center rounded-md bg-primary/10 text-primary">
                        <Icon className="h-4 w-4" />
                      </div>
                      <p className="text-sm font-medium">{label}</p>
                    </div>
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
                      <span>every {Math.round(interval / 60) || 0}m · runs {job?.runs ?? 0}</span>
                    </div>
                    <div className="flex items-start gap-2">
                      <RefreshCcw className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        last {job?.lastFinishedAt ? formatRelative(job.lastFinishedAt) : "not yet run"}
                      </span>
                    </div>
                    <div className="flex items-start gap-2">
                      <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        {job?.lastResult ? JSON.stringify(job.lastResult) : "waiting for the first pass"}
                      </span>
                    </div>
                    {job?.lastError && <p className="text-destructive">{job.lastError}</p>}
                    <div className="pt-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={async () => {
                          await api.runBackgroundJobs(key);
                          toast.success(`${label} queued`);
                        }}
                      >
                        Run {label}
                      </Button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </Card>

        <Card className="p-5">
          <div className="mb-3">
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Run history</p>
            <p className="text-sm text-muted-foreground">Persisted job executions stored in SQLite.</p>
          </div>
          {history.runs.length === 0 ? (
            <p className="text-sm text-muted-foreground">No background job runs yet.</p>
          ) : (
            <ul className="divide-y divide-border">
              {history.runs.map((run) => (
                <li key={run.id} className="py-3">
                  <button
                    type="button"
                    onClick={() => setSelectedRun(run)}
                    className="w-full text-left transition-opacity hover:opacity-90"
                  >
                    <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium capitalize">{run.jobName}</p>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {run.triggeredBy} · {formatRelative(run.createdAt)}
                      </p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        {run.status}
                        {run.durationSeconds !== null ? ` · ${run.durationSeconds}s` : ""}
                        {run.error ? ` · ${run.error}` : ""}
                      </p>
                    </div>
                    <span className="rounded-full bg-muted px-2.5 py-1 text-[10px] uppercase tracking-wide text-muted-foreground">
                      {run.status}
                    </span>
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="p-5">
          <div className="mb-3">
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Scheduler details</p>
            <p className="text-sm text-muted-foreground">Last-known job metadata from the backend status endpoint.</p>
          </div>
          <div className="grid gap-3">
            {jobEntries.map(({ key, label }) => {
              const job = jobs?.jobs[key];
              return (
                <div key={key} className="rounded-md border border-border p-3">
                  <div className="mb-2 flex items-center justify-between gap-2">
                    <p className="text-sm font-medium">{label}</p>
                    <span className="text-xs text-muted-foreground">{job?.running ? "running" : "idle"}</span>
                  </div>
                  <dl className="grid grid-cols-2 gap-x-3 gap-y-1 text-xs text-muted-foreground">
                    <dt>Started</dt>
                    <dd className="text-right text-foreground">{job?.lastStartedAt ? formatRelative(job.lastStartedAt) : "—"}</dd>
                    <dt>Finished</dt>
                    <dd className="text-right text-foreground">{job?.lastFinishedAt ? formatRelative(job.lastFinishedAt) : "—"}</dd>
                    <dt>Duration</dt>
                    <dd className="text-right text-foreground">{job?.lastDurationSeconds ?? "—"}s</dd>
                    <dt>Runs</dt>
                    <dd className="text-right text-foreground">{job?.runs ?? 0}</dd>
                  </dl>
                </div>
              );
            })}
          </div>
        </Card>
      </div>

      <Dialog open={selectedRun !== null} onOpenChange={(open) => !open && setSelectedRun(null)}>
        <DialogContent className="sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle className="capitalize">
              {selectedRunDetails?.title ?? "Run details"}
            </DialogTitle>
            <DialogDescription>{selectedRunDetails?.subtitle ?? "Inspect a persisted scheduler run."}</DialogDescription>
          </DialogHeader>

          {selectedRun && (
            <div className="grid gap-4">
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-md border border-border p-3">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">Started</p>
                  <p className="mt-1 text-sm">{selectedRun.startedAt ? formatRelative(selectedRun.startedAt) : "—"}</p>
                </div>
                <div className="rounded-md border border-border p-3">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">Finished</p>
                  <p className="mt-1 text-sm">{selectedRun.finishedAt ? formatRelative(selectedRun.finishedAt) : "—"}</p>
                </div>
                <div className="rounded-md border border-border p-3">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">Duration</p>
                  <p className="mt-1 text-sm">{selectedRun.durationSeconds ?? "—"}s</p>
                </div>
                <div className="rounded-md border border-border p-3">
                  <p className="text-xs uppercase tracking-wide text-muted-foreground">Triggered by</p>
                  <p className="mt-1 text-sm">{selectedRun.triggeredBy}</p>
                </div>
              </div>

              <div className="rounded-md border border-border p-3">
                <p className="text-xs uppercase tracking-wide text-muted-foreground">Result</p>
                <pre className="mt-2 max-h-60 overflow-auto whitespace-pre-wrap text-xs text-foreground">
                  {selectedRun.result ? JSON.stringify(selectedRun.result, null, 2) : "No structured result."}
                </pre>
              </div>

              {selectedRun.error && (
                <div className="rounded-md border border-destructive/30 bg-destructive/5 p-3">
                  <p className="text-xs uppercase tracking-wide text-destructive">Error</p>
                  <p className="mt-1 text-sm text-destructive">{selectedRun.error}</p>
                </div>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}