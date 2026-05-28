import { createFileRoute } from "@tanstack/react-router";
import { PageHeader } from "@/components/fleet/page-header";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ThemeToggle } from "@/components/fleet/theme-toggle";
import { getApiBase, USE_MOCK } from "@/lib/api/client";

export const Route = createFileRoute("/settings")({
  head: () => ({
    meta: [
      { title: "Settings — Linux Fleet Manager" },
      { name: "description", content: "Theme, backend, and integration settings." },
      { property: "og:title", content: "Settings — Linux Fleet Manager" },
    ],
  }),
  component: SettingsPage,
});

function SettingsPage() {
  return (
    <div>
      <PageHeader title="Settings" description="Theme and backend wiring." />
      <div className="grid gap-4 p-6 lg:grid-cols-2">
        <Card className="p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Appearance</p>
          <div className="mt-3 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium">Theme</p>
              <p className="text-xs text-muted-foreground">Dark default. Toggle for light.</p>
            </div>
            <ThemeToggle />
          </div>
        </Card>

        <Card className="p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Data source</p>
          <div className="mt-3">
            <p className="text-sm font-medium">{USE_MOCK ? "Mock (in-memory)" : "Live FastAPI backend"}</p>
            <p className="text-xs text-muted-foreground">
              {USE_MOCK
                ? "Set VITE_USE_MOCK=false in .env.local to use the API."
                : "Fetching from the backend with React Query."}
            </p>
          </div>
          <div className="mt-4 space-y-1.5">
            <Label htmlFor="api">API base URL</Label>
            <Input id="api" readOnly value={getApiBase()} className="font-mono text-xs" />
            <p className="text-xs text-muted-foreground">
              Override with <code className="font-mono text-foreground">VITE_API_BASE</code> in{" "}
              <code className="font-mono text-foreground">.env.local</code>
            </p>
          </div>
        </Card>

        <Card className="p-5 lg:col-span-2">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Integrations</p>
          <div className="mt-3 grid gap-3 sm:grid-cols-3">
            {[
              { name: "Prometheus", desc: "Time-series metrics" },
              { name: "Grafana", desc: "Embedded dashboards" },
              { name: "Ansible", desc: "Playbook execution" },
              { name: "Alertmanager", desc: "Notifications fanout" },
              { name: "Slack", desc: "Alert routing" },
              { name: "ElectricityMaps", desc: "Grid CO₂ intensity" },
            ].map((i) => (
              <div key={i.name} className="rounded-md border border-border p-3">
                <p className="text-sm font-medium">{i.name}</p>
                <p className="text-xs text-muted-foreground">{i.desc}</p>
                <p className="mt-2 text-[10px] uppercase tracking-wide text-muted-foreground">Not connected</p>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
