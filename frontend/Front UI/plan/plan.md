# Linux Fleet Manager — Frontend Plan

Build the full UI as specified: 7 pages, sidebar navigation, dark-first theme with light toggle, all data served from a typed mock layer so swapping to FastAPI later is a one-file change.

## Stack & conventions

- TanStack Start (already configured) + TypeScript + Tailwind v4
- shadcn/ui components, Lucide icons, Recharts for graphs
- All colors via semantic tokens in `src/styles.css` (no hardcoded hex in components)
- Inter font, rounded-lg cards, subtle borders

## Design tokens (added to `src/styles.css`)

Dark-first palette, light variant via `.light` class:
- `--primary` indigo, `--success` emerald, `--warning` amber, `--destructive` rose
- New tokens: `--carbon` (teal), `--predict` (violet), `--chart-1..5`
- Theme toggle persists to `localStorage`, applied on `<html>`

## Route structure (`src/routes/`)

```
__root.tsx              -> SidebarProvider + AppSidebar + topbar (theme toggle)
index.tsx               -> Dashboard
nodes.tsx               -> Nodes table + add/edit modal
predictions.tsx         -> Predicted failures + anomaly history
carbon.tsx              -> Carbon stats, per-node bar, export stub
automation.tsx          -> Rules + playbook library + audit log
metrics.tsx             -> "Grafana embed" placeholder + Recharts demo panels
demand-response.tsx     -> Suggested actions cards
settings.tsx            -> Theme, mock toggles, API base URL field
```

Each route file gets its own `head()` with unique title + description.

## Shared components (`src/components/`)

- `app-sidebar.tsx` — collapsible icon sidebar with active state via `useRouterState`
- `theme-toggle.tsx` — sun/moon button in topbar
- `metric-card.tsx` — title, value, delta, icon, trend color
- `status-badge.tsx` — up / warning / down / predicted variants
- `data-table.tsx` — generic sortable table wrapper around shadcn Table
- `line-chart.tsx`, `bar-chart.tsx` — Recharts wrappers using `--chart-*` tokens
- `action-button.tsx` — primary/ghost/destructive quick actions
- `activity-feed.tsx` — timestamped event list

## Mock data layer (`src/lib/mock/`)

```
src/lib/api/
  client.ts        -> typed functions: getNodes(), getPredictions(), etc.
                      currently delegates to ./mock; swap to fetch() later
  types.ts         -> Node, Prediction, CarbonPoint, Rule, AuditEvent, etc.
src/lib/mock/
  nodes.ts, predictions.ts, carbon.ts, rules.ts, audit.ts, demand.ts
```

10 nodes with realistic hostnames, varied CPU/mem/disk, a couple offline/warning. Predictions include confidence scores. Carbon series for the last 24h. Audit log with mixed manual + auto entries.

## Page details

1. **Dashboard** — 6-card grid (Fleet Health, Active Alerts, Today's Carbon, Self-Healing, Top CPU Node, Demand Response) + Recent Activity feed. Predictions/carbon cards visually emphasized.
2. **Nodes** — DataTable with status badges + inline Restart/SSH/Delete; "Add Node" modal with hostname/IP/SSH user/port + fake "Test connection" spinner; multi-select + "Run playbook" dropdown.
3. **Predictions** — Stacked alert cards (severity-colored left border) with confidence %, ETA, and action buttons; anomaly score LineChart per selected node.
4. **Carbon** — 3 stat cards + per-node BarChart (24h) + "Export Report" card with range picker and Generate (downloads a stub CSV via Blob).
5. **Automation** — Rules list with switch toggles, "Add Rule" modal (metric / threshold / duration / action), playbook library cards with Run buttons, audit log table.
6. **Metrics** — Placeholder iframe slot with explainer + 2 Recharts demo panels (CPU/mem across fleet) so the page isn't empty without Grafana.
7. **Demand Response** — Suggestion cards with CO₂ savings, Accept/Schedule/Dismiss actions (local state only).
8. **Settings** — Theme toggle, "Use mock data" switch (always on for now), API base URL input (disabled w/ tooltip).

## Interactions

- All mutations (add node, toggle rule, accept suggestion) update in-memory state via a small Zustand store so changes feel real across pages during a session.
- Toasts via shadcn `sonner` for every action.
- Empty/loading/error states on every list.

## Out of scope (call out)

- No real SSH, Ansible, Prometheus, or Grafana calls — purely UI with mock data.
- No auth / multi-user.
- PDF export is stubbed as CSV download.

## Deliverable

A polished, demo-ready SaaS-style fleet manager UI. Swapping to your FastAPI later means editing only `src/lib/api/client.ts` to call real endpoints instead of the mock module.

Approve and I'll build it.