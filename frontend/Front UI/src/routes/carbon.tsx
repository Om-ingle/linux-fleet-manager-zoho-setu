import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Download, Leaf, Zap, TrendingDown } from "lucide-react";
import { toast } from "sonner";
import { api, USE_MOCK } from "@/lib/api/client";
import { carbonExportUrl } from "@/lib/api/fetchers";
import { PageHeader } from "@/components/fleet/page-header";
import { MetricCard } from "@/components/fleet/metric-card";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { BarSeries, AreaTrend } from "@/components/fleet/charts";

export const Route = createFileRoute("/carbon")({
  head: () => ({
    meta: [
      { title: "Carbon — Linux Fleet Manager" },
      { name: "description", content: "Real-time and historical CO₂ emissions for your fleet, with exports." },
      { property: "og:title", content: "Carbon — Linux Fleet Manager" },
    ],
  }),
  component: CarbonPage,
});

function CarbonPage() {
  const carbon = api.useCarbon();
  const [range, setRange] = useState<"7d" | "30d" | "custom">("7d");

  const delta =
    carbon.yesterdayKg > 0
      ? (((carbon.todayKg - carbon.yesterdayKg) / carbon.yesterdayKg) * 100).toFixed(1)
      : "0";
  const top = carbon.perNode[0];

  const exportCsv = () => {
    if (!USE_MOCK) {
      const a = document.createElement("a");
      a.href = carbonExportUrl(range === "custom" ? "7d" : range);
      a.download = `fleet-carbon-${range}.csv`;
      a.click();
      toast.success(`Exported ${range} report`);
      return;
    }
    const rows = [["hour", "kg_co2"], ...carbon.series.map((p) => [p.t, p.kg.toString()])];
    const csv = rows.map((r) => r.join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `fleet-carbon-${range}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success(`Exported ${range} report`);
  };

  return (
    <div>
      <PageHeader
        title="Carbon & sustainability"
        description="Treat CO₂ like CPU. Surface it everywhere, report on it monthly."
      />
      <div className="grid gap-4 p-6 md:grid-cols-3">
        <MetricCard
          title="Fleet carbon today"
          value={`${carbon.todayKg.toFixed(1)} kg`}
          delta={{ value: `${delta}% vs yesterday`, trend: carbon.todayKg < carbon.yesterdayKg ? "down" : "up" }}
          icon={Leaf}
          tone="carbon"
        />
        <MetricCard
          title="Top emitter"
          value={top?.hostname ?? "—"}
          delta={top ? { value: `${top.kg} kg`, trend: "up" } : undefined}
          icon={TrendingDown}
          tone="warning"
          hint="last 24h"
        />
        <MetricCard
          title="Grid intensity"
          value={`${carbon.gridIntensity}`}
          icon={Zap}
          tone="predict"
          hint={`gCO₂/kWh · ${carbon.region}`}
        />

        <Card className="p-5 md:col-span-2">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Emissions trend (24h)</p>
          <p className="mb-3 text-sm text-muted-foreground">kg CO₂ per hour</p>
          <AreaTrend data={carbon.series} xKey="t" yKey="kg" color="var(--carbon)" height={220} unit=" kg" />
        </Card>

        <Card className="p-5">
          <p className="mb-1 text-xs font-medium uppercase tracking-wide text-muted-foreground">Export report</p>
          <p className="mb-4 text-sm text-muted-foreground">ESG-ready CSV for compliance.</p>
          <div className="mb-4 flex gap-1.5">
            {(["7d", "30d", "custom"] as const).map((r) => (
              <Button
                key={r}
                size="sm"
                variant={range === r ? "default" : "outline"}
                onClick={() => setRange(r)}
              >
                {r === "7d" ? "Last 7 days" : r === "30d" ? "Last 30 days" : "Custom"}
              </Button>
            ))}
          </div>
          <Button className="w-full" onClick={exportCsv}>
            <Download className="mr-2 h-4 w-4" /> Generate report
          </Button>
        </Card>

        <Card className="p-5 md:col-span-3">
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Carbon per node (24h)</p>
          <p className="mb-3 text-sm text-muted-foreground">Identify your highest-emitting workloads.</p>
          <BarSeries data={carbon.perNode} xKey="hostname" yKey="kg" color="var(--carbon)" height={260} unit=" kg" />
        </Card>
      </div>
    </div>
  );
}
