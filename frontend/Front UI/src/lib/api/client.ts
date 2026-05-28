/**
 * Fleet API client — React Query hooks + mutations against the FastAPI backend.
 * Set VITE_USE_MOCK=true to use the in-memory mock store (offline dev).
 */
import { useQuery } from "@tanstack/react-query";
import { toast } from "sonner";

import type {
  BackgroundJobName,
  BackgroundJobHistory,
  BackgroundJobStatus,
  DemandSuggestion,
  FleetNode,
  SelfHealRule,
  Settings,
} from "@/lib/api/types";
import * as fetchers from "@/lib/api/fetchers";
import { queryKeys } from "@/lib/api/keys";
import { queryClient } from "@/lib/api/query-client";
import { getApiBase } from "@/lib/api/http";
import { actions as mockActions, useStore } from "@/lib/store";

const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";

async function invalidate(...keys: (readonly string[])[]) {
  await Promise.all(keys.map((key) => queryClient.invalidateQueries({ queryKey: key })));
}

function useMockNodes() {
  return useStore((s) => s.nodes);
}
function useMockPredictions() {
  return useStore((s) => s.predictions);
}
function useMockCarbon() {
  return useStore((s) => s.carbon);
}
function useMockRules() {
  return useStore((s) => s.rules);
}
function useMockPlaybooks() {
  return useStore((s) => s.playbooks);
}
function useMockAudit() {
  return useStore((s) => s.audit);
}
function useMockDemand() {
  return useStore((s) => s.demand);
}

function useNodesQuery() {
  return useQuery({
    queryKey: queryKeys.nodes,
    queryFn: fetchers.fetchNodes,
    refetchInterval: 5_000,
    enabled: !USE_MOCK,
  });
}

function usePredictionsQuery() {
  return useQuery({
    queryKey: queryKeys.predictions,
    queryFn: fetchers.fetchPredictions,
    refetchInterval: 30_000,
    enabled: !USE_MOCK,
  });
}

function useCarbonQuery() {
  return useQuery({
    queryKey: queryKeys.carbon,
    queryFn: fetchers.fetchCarbon,
    refetchInterval: 60_000,
    enabled: !USE_MOCK,
  });
}

function useRulesQuery() {
  return useQuery({
    queryKey: queryKeys.rules,
    queryFn: fetchers.fetchRules,
    refetchInterval: 15_000,
    enabled: !USE_MOCK,
  });
}

function usePlaybooksQuery() {
  return useQuery({
    queryKey: queryKeys.playbooks,
    queryFn: fetchers.fetchPlaybooks,
    staleTime: 60_000,
    enabled: !USE_MOCK,
  });
}

function useAuditQuery() {
  return useQuery({
    queryKey: queryKeys.audit,
    queryFn: fetchers.fetchAudit,
    refetchInterval: 10_000,
    enabled: !USE_MOCK,
  });
}

function useDemandQuery() {
  return useQuery({
    queryKey: queryKeys.demand,
    queryFn: fetchers.fetchDemand,
    refetchInterval: 30_000,
    enabled: !USE_MOCK,
  });
}

function useSettingsQuery() {
  return useQuery({
    queryKey: queryKeys.settings,
    queryFn: fetchers.fetchSettings,
    staleTime: 60_000,
    enabled: !USE_MOCK,
  });
}

function useBackgroundJobsQuery() {
  return useQuery({
    queryKey: queryKeys.backgroundJobs,
    queryFn: fetchers.fetchBackgroundJobs,
    refetchInterval: 10_000,
    enabled: !USE_MOCK,
  });
}

function useBackgroundJobHistoryQuery(limit = 25) {
  return useQuery({
    queryKey: [...queryKeys.backgroundJobHistory, limit] as const,
    queryFn: () => fetchers.fetchBackgroundJobHistory(limit),
    refetchInterval: 15_000,
    enabled: !USE_MOCK,
  });
}

const backendActions = {
  async addNode(input: Omit<FleetNode, "id" | "status" | "cpu" | "memory" | "disk" | "lastSeen">) {
    try {
      const node = await fetchers.createNode(input);
      await invalidate(queryKeys.nodes, queryKeys.audit);
      return node;
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to add node");
      throw e;
    }
  },

  async deleteNode(nodeId: string) {
    try {
      await fetchers.deleteNodeApi(nodeId);
      await invalidate(queryKeys.nodes, queryKeys.audit, queryKeys.carbon);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to delete node");
    }
  },

  async restartNode(nodeId: string) {
    try {
      await fetchers.restartNodeApi(nodeId);
      await invalidate(queryKeys.nodes, queryKeys.audit);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to restart node");
    }
  },

  async runPlaybook(playbookId: string, nodeIds: string[]) {
    try {
      await fetchers.runPlaybookApi(playbookId, nodeIds);
      await invalidate(queryKeys.audit);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to run playbook");
    }
  },

  async toggleRule(ruleId: string) {
    const rules = queryClient.getQueryData<SelfHealRule[]>(queryKeys.rules) ?? [];
    const rule = rules.find((r) => r.id === ruleId);
    if (!rule) return;
    try {
      await fetchers.patchRuleApi(ruleId, { enabled: !rule.enabled });
      await invalidate(queryKeys.rules);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to update rule");
    }
  },

  async addRule(rule: Omit<SelfHealRule, "id">) {
    try {
      await fetchers.createRuleApi(rule);
      await invalidate(queryKeys.rules, queryKeys.audit);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to add rule");
    }
  },

  async deleteRule(ruleId: string) {
    try {
      await fetchers.deleteRuleApi(ruleId);
      await invalidate(queryKeys.rules, queryKeys.audit);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to delete rule");
    }
  },

  async dismissPrediction(predictionId: string) {
    try {
      await fetchers.dismissPredictionApi(predictionId);
      await invalidate(queryKeys.predictions, queryKeys.audit);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to dismiss prediction");
    }
  },

  async autoHealPrediction(predictionId: string) {
    try {
      await fetchers.autoHealPredictionApi(predictionId);
      await invalidate(queryKeys.predictions, queryKeys.audit);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Auto-heal failed");
    }
  },

  async updateDemand(suggestionId: string, status: DemandSuggestion["status"]) {
    try {
      await fetchers.updateDemandApi(suggestionId, status);
      await invalidate(queryKeys.demand, queryKeys.audit);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to update suggestion");
    }
  },

  async runBackgroundJobs(job: BackgroundJobName = "all") {
    try {
      const result = await fetchers.runBackgroundJobsApi(job);
      await invalidate(
        queryKeys.backgroundJobs,
        queryKeys.backgroundJobHistory,
        queryKeys.predictions,
        queryKeys.carbon,
        queryKeys.rules,
        queryKeys.audit,
      );
      return result;
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to run background jobs");
      throw e;
    }
  },
};

export const api = {
  getApiBase,

  useNodes: () => {
    const mock = useMockNodes();
    const q = useNodesQuery();
    if (USE_MOCK) return mock;
    return q.data ?? [];
  },

  usePredictions: () => {
    const mock = useMockPredictions();
    const q = usePredictionsQuery();
    if (USE_MOCK) return mock;
    return q.data ?? [];
  },

  useCarbon: () => {
    const mock = useMockCarbon();
    const q = useCarbonQuery();
    if (USE_MOCK) return mock;
    return q.data ?? fetchers.emptyCarbon;
  },

  useRules: () => {
    const mock = useMockRules();
    const q = useRulesQuery();
    if (USE_MOCK) return mock;
    return q.data ?? [];
  },

  usePlaybooks: () => {
    const mock = useMockPlaybooks();
    const q = usePlaybooksQuery();
    if (USE_MOCK) return mock;
    return q.data ?? [];
  },

  useAudit: () => {
    const mock = useMockAudit();
    const q = useAuditQuery();
    if (USE_MOCK) return mock;
    return q.data ?? [];
  },

  useDemand: () => {
    const mock = useMockDemand();
    const q = useDemandQuery();
    if (USE_MOCK) return mock;
    return q.data ?? [];
  },

  useSettings: () => {
    const q = useSettingsQuery();
    if (USE_MOCK) {
      return {
        apiBase: getApiBase(),
        prometheusUrl: "http://localhost:9090",
        grafanaUrl: "http://localhost:3001",
        refreshInterval: 5000,
        theme: "auto",
      } as Settings;
    }
    return q.data ?? {
      apiBase: getApiBase(),
      prometheusUrl: "http://localhost:9090",
      grafanaUrl: "http://localhost:3001",
      refreshInterval: 5000,
      theme: "auto",
    };
  },

  useBackgroundJobs: () => {
    const q = useBackgroundJobsQuery();
    if (USE_MOCK) {
      return {
        enabled: false,
        intervals: { predictions: 300, carbon: 3600, rules: 300 },
        jobs: {
          predictions: {
            running: false,
            lastStartedAt: null,
            lastFinishedAt: null,
            lastDurationSeconds: null,
            lastResult: null,
            lastError: null,
            runs: 0,
          },
          carbon: {
            running: false,
            lastStartedAt: null,
            lastFinishedAt: null,
            lastDurationSeconds: null,
            lastResult: null,
            lastError: null,
            runs: 0,
          },
          rules: {
            running: false,
            lastStartedAt: null,
            lastFinishedAt: null,
            lastDurationSeconds: null,
            lastResult: null,
            lastError: null,
            runs: 0,
          },
        },
      } as BackgroundJobStatus;
    }
    return q.data ?? null;
  },

  useBackgroundJobHistory: (limit = 25) => {
    const q = useBackgroundJobHistoryQuery(limit);
    if (USE_MOCK) {
      return { runs: [] } as BackgroundJobHistory;
    }
    return q.data ?? { runs: [] };
  },

  /** Loading state for dashboard shells (live API only). */
  useIsLoading: () => {
    const q = useNodesQuery();
    if (USE_MOCK) return false;
    return q.isLoading && !q.data;
  },

  useQueryError: () => {
    const q = useNodesQuery();
    if (USE_MOCK) return null;
    return q.error;
  },

  ...(USE_MOCK ? mockActions : backendActions),
};

export { USE_MOCK, getApiBase };
