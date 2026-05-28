import type {
  AuditEvent,
  CarbonSummary,
  DemandSuggestion,
  FleetNode,
  Playbook,
  Prediction,
  SelfHealRule,
} from "@/lib/api/types";

const minutesAgo = (m: number) => new Date(Date.now() - m * 60_000).toISOString();

export const seedNodes: FleetNode[] = [
  { id: "n1", hostname: "web-01", ip: "10.0.0.11", sshUser: "ops", sshPort: 22, status: "up", cpu: 23, memory: 45, disk: 38, lastSeen: minutesAgo(0), role: "web", region: "IN-WE" },
  { id: "n2", hostname: "web-02", ip: "10.0.0.12", sshUser: "ops", sshPort: 22, status: "up", cpu: 31, memory: 52, disk: 41, lastSeen: minutesAgo(0), role: "web", region: "IN-WE" },
  { id: "n3", hostname: "db-01", ip: "10.0.0.21", sshUser: "ops", sshPort: 22, status: "warning", cpu: 67, memory: 88, disk: 72, lastSeen: minutesAgo(0), role: "db", region: "IN-WE" },
  { id: "n4", hostname: "db-02", ip: "10.0.0.22", sshUser: "ops", sshPort: 22, status: "up", cpu: 44, memory: 61, disk: 55, lastSeen: minutesAgo(0), role: "db", region: "IN-WE" },
  { id: "n5", hostname: "cache-01", ip: "10.0.0.31", sshUser: "ops", sshPort: 22, status: "up", cpu: 12, memory: 33, disk: 18, lastSeen: minutesAgo(0), role: "cache", region: "IN-SO" },
  { id: "n6", hostname: "worker-01", ip: "10.0.0.41", sshUser: "ops", sshPort: 22, status: "up", cpu: 78, memory: 64, disk: 47, lastSeen: minutesAgo(0), role: "worker", region: "IN-SO" },
  { id: "n7", hostname: "worker-02", ip: "10.0.0.42", sshUser: "ops", sshPort: 22, status: "warning", cpu: 94, memory: 71, disk: 62, lastSeen: minutesAgo(0), role: "worker", region: "IN-SO" },
  { id: "n8", hostname: "batch-01", ip: "10.0.0.51", sshUser: "ops", sshPort: 22, status: "down", cpu: 0, memory: 0, disk: 0, lastSeen: minutesAgo(2), role: "batch", region: "IN-WE" },
  { id: "n9", hostname: "ml-01", ip: "10.0.0.61", sshUser: "ops", sshPort: 22, status: "up", cpu: 56, memory: 73, disk: 89, lastSeen: minutesAgo(0), role: "ml", region: "IN-SO" },
  { id: "n10", hostname: "edge-01", ip: "10.0.0.71", sshUser: "ops", sshPort: 22, status: "down", cpu: 0, memory: 0, disk: 0, lastSeen: minutesAgo(7), role: "edge", region: "IN-NO" },
];

function anomalySeries(seed: number) {
  const out: { t: string; score: number }[] = [];
  let v = 0.1 + (seed % 3) * 0.05;
  for (let i = 23; i >= 0; i--) {
    v += (Math.sin(seed + i) + 1) * 0.03;
    out.push({ t: `${i}h`, score: Math.min(1, +v.toFixed(3)) });
  }
  return out;
}

export const seedPredictions: Prediction[] = [
  { id: "p1", nodeId: "n9", hostname: "ml-01", title: "Disk sda failure imminent", detail: "SMART reallocated sector count rising; failure expected within ~2 days.", severity: "critical", confidence: 0.87, etaHours: 48, metric: "disk_smart", history: anomalySeries(1) },
  { id: "p2", nodeId: "n3", hostname: "db-01", title: "Memory leak in postgres", detail: "RSS growing 0.4%/hour over 12h window; OOM risk in 4 days.", severity: "warning", confidence: 0.74, etaHours: 96, metric: "mem_rss", history: anomalySeries(2) },
  { id: "p3", nodeId: "n7", hostname: "worker-02", title: "CPU temperature anomaly", detail: "Core temps trending up; possible cooling degradation.", severity: "info", confidence: 0.61, etaHours: 168, metric: "cpu_temp", history: anomalySeries(3) },
];

function carbonSeries() {
  const out = [];
  for (let i = 23; i >= 0; i--) {
    const base = 0.3 + Math.sin(i / 3) * 0.15 + (i < 8 ? 0.2 : 0);
    out.push({ t: `${i}h`, kg: +Math.max(0.1, base).toFixed(2) });
  }
  return out;
}

export const seedCarbon: CarbonSummary = {
  todayKg: 12.4,
  yesterdayKg: 13.5,
  gridIntensity: 342,
  region: "IN-WE",
  series: carbonSeries(),
  perNode: [
    { nodeId: "n6", hostname: "worker-01", kg: 2.4 },
    { nodeId: "n3", hostname: "db-01", kg: 2.1 },
    { nodeId: "n9", hostname: "ml-01", kg: 1.9 },
    { nodeId: "n7", hostname: "worker-02", kg: 1.6 },
    { nodeId: "n1", hostname: "web-01", kg: 1.2 },
    { nodeId: "n4", hostname: "db-02", kg: 1.1 },
    { nodeId: "n2", hostname: "web-02", kg: 0.9 },
    { nodeId: "n5", hostname: "cache-01", kg: 0.7 },
    { nodeId: "n8", hostname: "batch-01", kg: 0.3 },
    { nodeId: "n10", hostname: "edge-01", kg: 0.2 },
  ],
};

export const seedRules: SelfHealRule[] = [
  { id: "r1", enabled: true, metric: "cpu", comparator: ">", threshold: 90, durationMin: 10, action: "restart_service", target: "nginx" },
  { id: "r2", enabled: true, metric: "disk", comparator: ">", threshold: 85, durationMin: 5, action: "cleanup", target: "/tmp" },
  { id: "r3", enabled: false, metric: "memory_leak", comparator: ">", threshold: 0.3, durationMin: 60, action: "restart_service", target: "postgres" },
];

export const seedPlaybooks: Playbook[] = [
  { id: "pb1", name: "Restart nginx", description: "Graceful reload then full restart if needed.", filename: "restart-nginx.yml" },
  { id: "pb2", name: "Clean logs", description: "Rotate and prune /var/log older than 14 days.", filename: "clean-logs.yml" },
  { id: "pb3", name: "Gather SMART data", description: "Pull SMART attributes from all block devices.", filename: "smart-gather.yml" },
  { id: "pb4", name: "Update packages", description: "Apply security updates only, no reboots.", filename: "security-updates.yml" },
];

export const seedAudit: AuditEvent[] = [
  { id: "a1", at: minutesAgo(8), actor: "system", actorName: "auto-heal", message: "Restarted nginx on web-01 after CPU > 90% for 10m.", nodeId: "n1", status: "ok" },
  { id: "a2", at: minutesAgo(25), actor: "system", actorName: "predictor", message: "Predicted disk failure on ml-01 — notification sent to #ops-alerts.", nodeId: "n9", status: "ok" },
  { id: "a3", at: minutesAgo(47), actor: "user", actorName: "om", message: "Ran clean-logs.yml on db-01.", nodeId: "n3", status: "ok" },
  { id: "a4", at: minutesAgo(112), actor: "system", actorName: "auto-heal", message: "Cleanup on /tmp triggered on worker-02.", nodeId: "n7", status: "ok" },
  { id: "a5", at: minutesAgo(180), actor: "system", actorName: "auto-heal", message: "Attempted restart of batch-01 — node unreachable.", nodeId: "n8", status: "failed" },
  { id: "a6", at: minutesAgo(300), actor: "user", actorName: "priya", message: "Added node edge-01.", status: "ok" },
];

export const seedDemand: DemandSuggestion[] = [
  { id: "d1", title: "Shift daily backup window", detail: "Move 3pm backup → 2am when grid intensity is lowest.", savingsKg: 0.6, status: "pending" },
  { id: "d2", title: "Weekend-only ML training", detail: "Restrict ml-01 training jobs to Sat/Sun off-peak hours.", savingsKg: 2.1, status: "pending" },
  { id: "d3", title: "Consolidate batch workers", detail: "Power down worker-02 between 1am–5am; batch can wait.", savingsKg: 0.9, status: "pending" },
];
