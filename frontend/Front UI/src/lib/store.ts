import { useSyncExternalStore } from "react";
import type {
  AuditEvent,
  CarbonSummary,
  DemandSuggestion,
  FleetNode,
  Playbook,
  Prediction,
  SelfHealRule,
} from "@/lib/api/types";
import {
  seedAudit,
  seedCarbon,
  seedDemand,
  seedNodes,
  seedPlaybooks,
  seedPredictions,
  seedRules,
} from "@/lib/mock/seed";

interface State {
  nodes: FleetNode[];
  predictions: Prediction[];
  carbon: CarbonSummary;
  rules: SelfHealRule[];
  playbooks: Playbook[];
  audit: AuditEvent[];
  demand: DemandSuggestion[];
}

let state: State = {
  nodes: seedNodes,
  predictions: seedPredictions,
  carbon: seedCarbon,
  rules: seedRules,
  playbooks: seedPlaybooks,
  audit: seedAudit,
  demand: seedDemand,
};

const listeners = new Set<() => void>();
const subscribe = (cb: () => void) => {
  listeners.add(cb);
  return () => {
    listeners.delete(cb);
  };
};
const emit = () => listeners.forEach((l) => l());
const set = (updater: (s: State) => State) => {
  state = updater(state);
  emit();
};

export function useStore<T>(selector: (s: State) => T): T {
  return useSyncExternalStore(
    subscribe,
    () => selector(state),
    () => selector(state),
  );
}

const mkId = (p: string) => `${p}-${Math.random().toString(36).slice(2, 8)}`;
const nowIso = () => new Date().toISOString();

function logAudit(ev: Omit<AuditEvent, "id" | "at">) {
  set((s) => ({
    ...s,
    audit: [{ id: mkId("a"), at: nowIso(), ...ev }, ...s.audit].slice(0, 50),
  }));
}

export const actions = {
  addNode(input: Omit<FleetNode, "id" | "status" | "cpu" | "memory" | "disk" | "lastSeen">) {
    const node: FleetNode = {
      id: mkId("n"),
      status: "up",
      cpu: Math.floor(Math.random() * 40) + 10,
      memory: Math.floor(Math.random() * 40) + 20,
      disk: Math.floor(Math.random() * 40) + 20,
      lastSeen: nowIso(),
      ...input,
    };
    set((s) => ({ ...s, nodes: [...s.nodes, node] }));
    logAudit({ actor: "user", actorName: "you", message: `Added node ${node.hostname}.`, status: "ok" });
    return node;
  },
  deleteNode(nodeId: string) {
    const n = state.nodes.find((x) => x.id === nodeId);
    set((s) => ({ ...s, nodes: s.nodes.filter((x) => x.id !== nodeId) }));
    if (n) logAudit({ actor: "user", actorName: "you", message: `Removed node ${n.hostname}.`, status: "ok" });
  },
  restartNode(nodeId: string) {
    const n = state.nodes.find((x) => x.id === nodeId);
    if (!n) return;
    set((s) => ({
      ...s,
      nodes: s.nodes.map((x) =>
        x.id === nodeId
          ? { ...x, status: "up", cpu: Math.min(x.cpu, 35), memory: Math.min(x.memory, 50), lastSeen: nowIso() }
          : x,
      ),
    }));
    logAudit({ actor: "user", actorName: "you", message: `Restarted ${n.hostname}.`, nodeId, status: "ok" });
  },
  runPlaybook(playbookId: string, nodeIds: string[]) {
    const pb = state.playbooks.find((p) => p.id === playbookId);
    if (!pb) return;
    const hostnames = state.nodes.filter((n) => nodeIds.includes(n.id)).map((n) => n.hostname).join(", ");
    logAudit({
      actor: "user",
      actorName: "you",
      message: `Ran ${pb.filename} on ${hostnames || "(no targets)"}.`,
      status: "ok",
    });
  },
  toggleRule(ruleId: string) {
    set((s) => ({ ...s, rules: s.rules.map((r) => (r.id === ruleId ? { ...r, enabled: !r.enabled } : r)) }));
  },
  addRule(rule: Omit<SelfHealRule, "id">) {
    set((s) => ({ ...s, rules: [...s.rules, { id: mkId("r"), ...rule }] }));
  },
  deleteRule(ruleId: string) {
    set((s) => ({ ...s, rules: s.rules.filter((r) => r.id !== ruleId) }));
  },
  dismissPrediction(predictionId: string) {
    set((s) => ({ ...s, predictions: s.predictions.filter((p) => p.id !== predictionId) }));
  },
  autoHealPrediction(predictionId: string) {
    const p = state.predictions.find((x) => x.id === predictionId);
    if (!p) return;
    logAudit({
      actor: "system",
      actorName: "auto-heal",
      message: `Acted on prediction "${p.title}" on ${p.hostname}.`,
      nodeId: p.nodeId,
      status: "ok",
    });
    set((s) => ({ ...s, predictions: s.predictions.filter((x) => x.id !== predictionId) }));
  },
  updateDemand(suggestionId: string, status: DemandSuggestion["status"]) {
    set((s) => ({ ...s, demand: s.demand.map((d) => (d.id === suggestionId ? { ...d, status } : d)) }));
  },
};
