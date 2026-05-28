import { createFileRoute } from "@tanstack/react-router";
import { ExternalLink } from "lucide-react";
import { api } from "@/lib/api/client";
import { PageHeader } from "@/components/fleet/page-header";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { BarSeries } from "@/components/fleet/charts";

export const Route = createFileRoute("/metrics")({
  head: () => ({
    meta: [
      { title: "Metrics — Linux Fleet Manager" },
      { name: "description", content: "Deep PromQL dashboards via Grafana plus fleet-wide quick views." },
      { property: "og:title", content: "Metrics — Linux Fleet Manager" },
    ],
  }),
  component: MetricsPage,
});

function MetricsPage() {
  const nodes = api.useNodes();
  const settings = api.useSettings();
  const cpuSeries = nodes.map((n) => ({ hostname: n.hostname, value: n.cpu }));
  const memSeries = nodes.map((n) => ({ hostname: n.hostname, value: n.memory }));
  const grafanaUrl = settings.grafanaUrl.replace(/\/$/, "");
  const grafanaDashboardUrl = `${grafanaUrl}/d/rYdddlPWk/node-exporter-full?orgId=1&from=now-24h&to=now&timezone=browser&var-ds_prometheus=ffmml0qqto7b4d&var-job=node&var-nodename=fleet-node-1&var-node=fleet-node-1:9100&refresh=1m&kiosk`;

  return (
    <div>
      <PageHeader
        title="Detailed metrics"
        description="For power users. Embed Grafana for PromQL, or use the fleet-wide quick views."
        actions={
          <Button asChild variant="outline" size="sm">
            <a href={grafanaDashboardUrl} target="_blank" rel="noreferrer">
              <ExternalLink className="mr-2 h-4 w-4" /> Open in Grafana
            </a>
          </Button>
        }
      />
      <div className="grid gap-4 p-6 lg:grid-cols-2">
        <Card className="p-5 lg:col-span-2">
          <div className="mb-3 flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Grafana panel</p>
              <p className="text-sm text-muted-foreground">Embedded preview from the configured Grafana instance.</p>
            </div>
            <Button asChild variant="ghost" size="sm">
              <a href={grafanaDashboardUrl} target="_blank" rel="noreferrer">
                <ExternalLink className="mr-2 h-4 w-4" /> Open Grafana
              </a>
            </Button>
          </div>
          <div className="overflow-hidden rounded-md border border-border bg-background">
            <iframe
              title="Grafana dashboard preview"
              src={grafanaDashboardUrl}
              className="h-[540px] w-full"
              referrerPolicy="no-referrer"
            />
          </div>
          <p className="mt-2 text-xs text-muted-foreground">
            If the panel is blank, open Grafana in a new tab and use the login credentials from the project docs.
          </p>
        </Card>

        <Card className="p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">CPU usage by node</p>
          <p className="mb-3 text-sm text-muted-foreground">Current snapshot, %</p>
          <BarSeries data={cpuSeries} xKey="hostname" yKey="value" color="var(--primary)" unit="%" height={240} />
        </Card>

        <Card className="p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Memory usage by node</p>
          <p className="mb-3 text-sm text-muted-foreground">Current snapshot, %</p>
          <BarSeries data={memSeries} xKey="hostname" yKey="value" color="var(--predict)" unit="%" height={240} />
        </Card>
      </div>
    </div>
  );
}
