import { createFileRoute } from "@tanstack/react-router";
import { Calendar, Check, Lightbulb, RefreshCw, TrendingDown, X } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api/client";
import { PageHeader } from "@/components/fleet/page-header";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/demand-response")({
  head: () => ({
    meta: [
      { title: "Demand Response — Linux Fleet Manager" },
      { name: "description", content: "Shift non-urgent workloads to greener hours. GreenOps, built in." },
      { property: "og:title", content: "Demand Response — Linux Fleet Manager" },
    ],
  }),
  component: DemandPage,
});

function DemandPage() {
  const items = api.useDemand();
  const carbon = api.useCarbon();
  const pending = items.filter((i) => i.status === "pending");
  const accepted = items.filter((i) => i.status === "accepted");
  const scheduled = items.filter((i) => i.status === "scheduled");
  const dismissed = items.filter((i) => i.status === "dismissed");
  
  const totalPotentialSavings = items.reduce((acc, i) => acc + i.savingsKg, 0);
  const totalAcceptedSavings = accepted.reduce((acc, i) => acc + i.savingsKg, 0);

  return (
    <div>
      <PageHeader
        title="Demand response"
        description="Nudge workloads toward cleaner grid windows. Carbon savings compound."
      />
      <div className="space-y-6 p-6">
        {/* Statistics Cards */}
        <div className="grid gap-4 md:grid-cols-4">
          <Card className="p-4">
            <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Pending</div>
            <div className="mt-2 text-2xl font-bold">{pending.length}</div>
            <div className="mt-1 text-xs text-muted-foreground">suggestions awaiting action</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Accepted</div>
            <div className="mt-2 text-2xl font-bold">{accepted.length}</div>
            <div className="mt-1 text-xs text-muted-foreground">suggestions approved</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Scheduled</div>
            <div className="mt-2 text-2xl font-bold">{scheduled.length}</div>
            <div className="mt-1 text-xs text-muted-foreground">for later execution</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs font-medium uppercase tracking-wide text-muted-foreground">Potential Savings</div>
            <div className="mt-2 text-2xl font-bold text-carbon">{totalPotentialSavings.toFixed(1)}</div>
            <div className="mt-1 text-xs text-muted-foreground">kg CO₂/day</div>
          </Card>
        </div>

        {/* Summary Card */}
        <Card className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-md bg-carbon/15 text-carbon">
                <TrendingDown className="h-5 w-5" />
              </div>
              <div>
                <p className="font-medium">
                  Accepted suggestions save{" "}
                  <span className="text-carbon">{totalAcceptedSavings.toFixed(1)} kg CO₂</span> per day
                </p>
                <p className="text-sm text-muted-foreground">
                  Grid intensity: {carbon.gridIntensity} gCO₂/kWh in {carbon.region}
                </p>
              </div>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={async () => {
                try {
                  await api.runBackgroundJobs("all");
                  toast.success("Generating fresh suggestions...");
                } catch (e) {
                  toast.error("Failed to generate suggestions");
                }
              }}
            >
              <RefreshCw className="mr-2 h-4 w-4" /> Refresh
            </Button>
          </div>
        </Card>

        {/* Pending Suggestions */}
        {pending.length > 0 && (
          <div>
            <h3 className="mb-3 text-sm font-semibold">Pending Suggestions</h3>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {pending.map((s) => (
                <SuggestionCard key={s.id} suggestion={s} />
              ))}
            </div>
          </div>
        )}

        {/* Accepted Suggestions */}
        {accepted.length > 0 && (
          <div>
            <h3 className="mb-3 text-sm font-semibold">Accepted Suggestions</h3>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {accepted.map((s) => (
                <SuggestionCard key={s.id} suggestion={s} />
              ))}
            </div>
          </div>
        )}

        {/* Scheduled Suggestions */}
        {scheduled.length > 0 && (
          <div>
            <h3 className="mb-3 text-sm font-semibold">Scheduled Suggestions</h3>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {scheduled.map((s) => (
                <SuggestionCard key={s.id} suggestion={s} />
              ))}
            </div>
          </div>
        )}

        {/* Dismissed Suggestions */}
        {dismissed.length > 0 && (
          <div>
            <h3 className="mb-3 text-sm font-semibold text-muted-foreground">Dismissed Suggestions</h3>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {dismissed.map((s) => (
                <SuggestionCard key={s.id} suggestion={s} />
              ))}
            </div>
          </div>
        )}

        {items.length === 0 && (
          <Card className="p-8 text-center">
            <Lightbulb className="mx-auto h-8 w-8 text-muted-foreground/50" />
            <p className="mt-2 text-sm text-muted-foreground">No suggestions yet. Check back soon!</p>
          </Card>
        )}
      </div>
    </div>
  );
}

function SuggestionCard({ suggestion }: { suggestion: any }) {
  const isPending = suggestion.status === "pending";

  return (
    <Card className={cn("flex flex-col p-5", !isPending && "opacity-75")}>
      <div className="mb-2 flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
          {suggestion.status}
        </span>
        <span className="rounded-full bg-carbon/15 px-2 py-0.5 text-xs font-medium text-carbon">
          −{suggestion.savingsKg.toFixed(2)} kg/day
        </span>
      </div>
      <p className="font-medium">{suggestion.title}</p>
      <p className="mt-2 text-sm text-muted-foreground line-clamp-3">{suggestion.detail}</p>
      <div className="mt-4 flex gap-1.5">
        <Button
          size="sm"
          disabled={!isPending}
          onClick={() => {
            api.updateDemand(suggestion.id, "accepted");
            toast.success("Accepted");
          }}
        >
          <Check className="mr-1.5 h-3.5 w-3.5" /> Accept
        </Button>
        <Button
          size="sm"
          variant="outline"
          disabled={!isPending}
          onClick={() => {
            api.updateDemand(suggestion.id, "scheduled");
            toast.message("Scheduled for later");
          }}
        >
          <Calendar className="mr-1.5 h-3.5 w-3.5" /> Later
        </Button>
        <Button
          size="sm"
          variant="ghost"
          disabled={!isPending}
          onClick={() => {
            api.updateDemand(suggestion.id, "dismissed");
            toast.message("Dismissed");
          }}
        >
          <X className="h-3.5 w-3.5" />
        </Button>
      </div>
    </Card>
  );
}
