import type {
  AuditEvent,
  BackgroundJobName,
  BackgroundJobHistory,
  BackgroundJobStatus,
  CarbonSummary,
  DemandSuggestion,
  FleetNode,
  Playbook,
  Prediction,
  SelfHealRule,
  Settings,
} from "@/lib/api/types";
import { apiFetch, getApiBase } from "@/lib/api/http";

export async function fetchNodes(): Promise<FleetNode[]> {
  return apiFetch<FleetNode[]>("/nodes/");
}

export async function fetchPredictions(): Promise<Prediction[]> {
  return apiFetch<Prediction[]>("/predictions/");
}

export async function fetchCarbon(): Promise<CarbonSummary> {
  return apiFetch<CarbonSummary>("/carbon/summary");
}

export async function fetchRules(): Promise<SelfHealRule[]> {
  return apiFetch<SelfHealRule[]>("/automation/rules/");
}

export async function fetchPlaybooks(): Promise<Playbook[]> {
  return apiFetch<Playbook[]>("/playbooks/");
}

export async function fetchAudit(): Promise<AuditEvent[]> {
  return apiFetch<AuditEvent[]>("/audit/?limit=50");
}

export async function fetchDemand(): Promise<DemandSuggestion[]> {
  return apiFetch<DemandSuggestion[]>("/demand/suggestions");
}

export async function fetchSettings(): Promise<Settings> {
  return apiFetch<Settings>("/settings/");
}

export async function fetchBackgroundJobs(): Promise<BackgroundJobStatus> {
  return apiFetch<BackgroundJobStatus>("/automation/jobs/status");
}

export async function runBackgroundJobsApi(job: BackgroundJobName = "all"): Promise<Record<string, unknown>> {
  return apiFetch<Record<string, unknown>>("/automation/jobs/run", {
    method: "POST",
    body: JSON.stringify({ job }),
  });
}

export async function fetchBackgroundJobHistory(limit = 25): Promise<BackgroundJobHistory> {
  return apiFetch<BackgroundJobHistory>(`/automation/jobs/history?limit=${limit}`);
}

export async function createNode(
  input: Omit<FleetNode, "id" | "status" | "cpu" | "memory" | "disk" | "lastSeen">,
): Promise<FleetNode> {
  return apiFetch<FleetNode>("/nodes/", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function deleteNodeApi(nodeId: string): Promise<void> {
  await apiFetch(`/nodes/${nodeId}`, { method: "DELETE" });
}

export async function restartNodeApi(nodeId: string): Promise<void> {
  await apiFetch(`/nodes/${nodeId}/restart`, { method: "POST" });
}

export async function runPlaybookApi(playbookId: string, nodeIds: string[]): Promise<void> {
  await apiFetch(`/playbooks/${playbookId}/run`, {
    method: "POST",
    body: JSON.stringify({ nodeIds }),
  });
}

export async function patchRuleApi(ruleId: string, patch: Partial<SelfHealRule>): Promise<SelfHealRule> {
  return apiFetch<SelfHealRule>(`/automation/rules/${ruleId}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
}

export async function createRuleApi(rule: Omit<SelfHealRule, "id">): Promise<SelfHealRule> {
  return apiFetch<SelfHealRule>("/automation/rules/", {
    method: "POST",
    body: JSON.stringify(rule),
  });
}

export async function deleteRuleApi(ruleId: string): Promise<void> {
  await apiFetch(`/automation/rules/${ruleId}`, { method: "DELETE" });
}

export async function dismissPredictionApi(predictionId: string): Promise<void> {
  await apiFetch(`/predictions/${predictionId}/dismiss`, { method: "POST" });
}

export async function autoHealPredictionApi(predictionId: string): Promise<void> {
  await apiFetch(`/predictions/${predictionId}/auto-heal`, { method: "POST" });
}

export async function updateDemandApi(
  suggestionId: string,
  status: DemandSuggestion["status"],
): Promise<void> {
  if (status === "accepted") {
    await apiFetch(`/demand/suggestions/${suggestionId}/accept`, { method: "POST" });
    return;
  }
  if (status === "dismissed") {
    await apiFetch(`/demand/suggestions/${suggestionId}/dismiss`, { method: "POST" });
    return;
  }
  if (status === "scheduled") {
    const scheduledTime = new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString();
    await apiFetch(`/demand/suggestions/${suggestionId}/schedule`, {
      method: "POST",
      body: JSON.stringify({ scheduledTime }),
    });
  }
}

export function carbonExportUrl(range = "7d"): string {
  return `${getApiBase()}/carbon/export?range=${range}`;
}

export const emptyCarbon: CarbonSummary = {
  todayKg: 0,
  yesterdayKg: 0,
  gridIntensity: 0,
  region: "—",
  series: [],
  perNode: [],
};
