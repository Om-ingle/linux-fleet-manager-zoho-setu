import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Activity, Clock3, Play, Plus, RefreshCcw, Sparkles, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api/client";
import { PageHeader } from "@/components/fleet/page-header";
import { ActivityFeed } from "@/components/fleet/activity-feed";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { RuleAction } from "@/lib/api/types";

export const Route = createFileRoute("/automation")({
  head: () => ({
    meta: [
      { title: "Automation — Linux Fleet Manager" },
      { name: "description", content: "Self-healing rules, playbook library, and audit log in one place." },
      { property: "og:title", content: "Automation — Linux Fleet Manager" },
    ],
  }),
  component: AutomationPage,
});

function AutomationPage() {
  const rules = api.useRules();
  const playbooks = api.usePlaybooks();
  const audit = api.useAudit();
  const nodes = api.useNodes();
  const backgroundJobs = api.useBackgroundJobs();

  return (
    <div>
      <PageHeader
        title="Automation & self-healing"
        description="Alerts that act. Rules trigger Ansible playbooks; everything is audited."
      />
      <div className="grid gap-6 p-6 lg:grid-cols-2">
        <Card className="p-5 lg:col-span-2">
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
              <Play className="mr-2 h-4 w-4" /> Run all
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
                      <span>every {Math.round(interval / 60) || 0}m · runs {job?.runs ?? 0}</span>
                    </div>
                    <div className="flex items-start gap-2">
                      <RefreshCcw className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        last {job?.lastFinishedAt ? new Date(job.lastFinishedAt).toLocaleString() : "not yet run"}
                      </span>
                    </div>
                    <div className="flex items-start gap-2">
                      <Activity className="mt-0.5 h-3.5 w-3.5 shrink-0" />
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

        <Card className="p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Self-healing rules</p>
              <p className="text-sm text-muted-foreground">When X, do Y. Toggle each on/off.</p>
            </div>
            <AddRuleDialog />
          </div>
          <ul className="divide-y divide-border">
            {rules.map((r) => (
              <li key={r.id} className="flex items-center gap-3 py-3">
                <Switch checked={r.enabled} onCheckedChange={() => api.toggleRule(r.id)} />
                <div className="min-w-0 flex-1">
                  <p className="text-sm">
                    if <span className="font-mono text-foreground">{r.metric}</span>{" "}
                    {r.comparator} {r.threshold} for {r.durationMin}m →{" "}
                    <span className="font-medium">{labelFor(r.action)}</span>{" "}
                    <span className="font-mono text-muted-foreground">{r.target}</span>
                  </p>
                </div>
                <Button variant="ghost" size="icon" onClick={() => api.deleteRule(r.id)}>
                  <Trash2 className="h-3.5 w-3.5 text-destructive" />
                </Button>
              </li>
            ))}
            {rules.length === 0 && (
              <li className="py-8 text-center text-sm text-muted-foreground">No rules yet.</li>
            )}
          </ul>
        </Card>

        <Card className="p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Playbook library</p>
              <p className="text-sm text-muted-foreground">Reusable Ansible playbooks.</p>
            </div>
            <Button variant="outline" size="sm" onClick={() => toast.info("Upload coming soon")}>
              <Upload className="mr-2 h-4 w-4" /> Upload
            </Button>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            {playbooks.map((pb) => (
              <div key={pb.id} className="rounded-md border border-border p-3">
                <p className="text-sm font-medium">{pb.name}</p>
                <p className="mt-0.5 text-xs text-muted-foreground line-clamp-2">{pb.description}</p>
                <div className="mt-2 flex items-center justify-between">
                  <code className="text-[10px] text-muted-foreground">{pb.filename}</code>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => {
                      api.runPlaybook(pb.id, nodes.map((n) => n.id));
                      toast.success(`Queued ${pb.name} on ${nodes.length} nodes`);
                    }}
                  >
                    <Play className="mr-1.5 h-3.5 w-3.5" /> Run
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5 lg:col-span-2">
          <div className="mb-3">
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Audit log</p>
            <p className="text-sm text-muted-foreground">Every automated and manual action, with status.</p>
          </div>
          <ActivityFeed events={audit} />
        </Card>
      </div>
    </div>
  );
}

function labelFor(a: RuleAction) {
  switch (a) {
    case "restart_service": return "restart";
    case "cleanup": return "cleanup";
    case "throttle": return "throttle";
    case "notify": return "notify";
  }
}

function AddRuleDialog() {
  const [open, setOpen] = useState(false);
  const [metric, setMetric] = useState("cpu");
  const [threshold, setThreshold] = useState("90");
  const [duration, setDuration] = useState("10");
  const [action, setAction] = useState<RuleAction>("restart_service");
  const [target, setTarget] = useState("nginx");

  const submit = () => {
    api.addRule({
      enabled: true,
      metric,
      comparator: ">",
      threshold: Number(threshold) || 0,
      durationMin: Number(duration) || 1,
      action,
      target,
    });
    toast.success("Rule added");
    setOpen(false);
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm">
          <Plus className="mr-2 h-4 w-4" /> Add rule
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader><DialogTitle>New self-healing rule</DialogTitle></DialogHeader>
        <div className="grid gap-4 py-2">
          <div className="grid grid-cols-3 gap-3">
            <div className="space-y-1.5">
              <Label>Metric</Label>
              <Select value={metric} onValueChange={setMetric}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="cpu">cpu</SelectItem>
                  <SelectItem value="memory">memory</SelectItem>
                  <SelectItem value="disk">disk</SelectItem>
                  <SelectItem value="load">load</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="th">Threshold &gt;</Label>
              <Input id="th" value={threshold} onChange={(e) => setThreshold(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="du">For (min)</Label>
              <Input id="du" value={duration} onChange={(e) => setDuration(e.target.value)} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label>Action</Label>
              <Select value={action} onValueChange={(v) => setAction(v as RuleAction)}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="restart_service">Restart service</SelectItem>
                  <SelectItem value="cleanup">Cleanup</SelectItem>
                  <SelectItem value="throttle">Throttle</SelectItem>
                  <SelectItem value="notify">Notify only</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="tg">Target</Label>
              <Input id="tg" value={target} onChange={(e) => setTarget(e.target.value)} placeholder="nginx" />
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="ghost" onClick={() => setOpen(false)}>Cancel</Button>
          <Button onClick={submit}>Add rule</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
