export type NodeStatus = "up" | "warning" | "down";

export interface FleetNode {
  id: string;
  hostname: string;
  ip: string;
  sshUser?: string;
  sshPort?: number;
  status: NodeStatus;
  cpu: number;
  memory: number;
  disk: number;
  lastSeen: string;
  role: string;
  region: string;
}

export type PredictionSeverity = "critical" | "warning" | "info";

export interface Prediction {
  id: string;
  nodeId: string;
  hostname: string;
  title: string;
  detail: string;
  severity: PredictionSeverity;
  confidence: number;
  etaHours: number;
  metric: string;
  history: { t: string; score: number }[];
}

export interface CarbonPoint { t: string; kg: number; }
export interface NodeCarbon { nodeId: string; hostname: string; kg: number; }

export interface CarbonSummary {
  todayKg: number;
  yesterdayKg: number;
  gridIntensity: number;
  region: string;
  series: CarbonPoint[];
  perNode: NodeCarbon[];
}

export type RuleAction = "restart_service" | "cleanup" | "throttle" | "notify";

export interface SelfHealRule {
  id: string;
  enabled: boolean;
  metric: string;
  comparator: ">" | "<";
  threshold: number;
  durationMin: number;
  action: RuleAction;
  target: string;
}

export interface Playbook {
  id: string;
  name: string;
  description: string;
  filename: string;
}

export interface AuditEvent {
  id: string;
  at: string;
  actor: "system" | "user";
  actorName: string;
  message: string;
  nodeId?: string;
  status: "ok" | "failed";
}

export interface DemandSuggestion {
  id: string;
  title: string;
  detail: string;
  savingsKg: number;
  status: "pending" | "accepted" | "scheduled" | "dismissed";
}

export type BackgroundJobName = "predictions" | "carbon" | "rules" | "all";

export interface BackgroundJobState {
  running: boolean;
  lastStartedAt: string | null;
  lastFinishedAt: string | null;
  lastDurationSeconds: number | null;
  lastResult: Record<string, unknown> | null;
  lastError: string | null;
  runs: number;
}

export interface BackgroundJobStatus {
  enabled: boolean;
  intervals: {
    predictions: number;
    carbon: number;
    rules: number;
  };
  jobs: {
    predictions: BackgroundJobState;
    carbon: BackgroundJobState;
    rules: BackgroundJobState;
  };
}

export interface BackgroundJobRun {
  id: number;
  jobName: "predictions" | "carbon" | "rules";
  status: "running" | "success" | "failed" | "queued";
  triggeredBy: "scheduler" | "manual";
  startedAt: string | null;
  finishedAt: string | null;
  durationSeconds: number | null;
  result: Record<string, unknown> | null;
  error: string | null;
  createdAt: string;
}

export interface BackgroundJobHistory {
  runs: BackgroundJobRun[];
}

export interface Settings {
  apiBase: string;
  prometheusUrl: string;
  grafanaUrl: string;
  refreshInterval: number;
  theme: string;
}
