# Backend Development - Quick Reference

## 🎯 What to Build

### New API Endpoints (9 Routers)

```
/api/nodes/              (enhance existing)
/api/predictions/        (new)
/api/carbon/             (new)
/api/audit/              (new)
/api/automation/         (new)
/api/demand/             (new)
/api/metrics/            (new)
/api/playbooks/          (enhance existing)
/api/settings/           (new)
```

### New Services (6 Services)

```
app/services/predictions.py       - EWMA anomaly detection
app/services/carbon.py            - CO₂ calculation
app/services/audit.py             - Event logging
app/services/self_healing.py      - Auto-remediation
app/services/demand_response.py   - Optimization suggestions
app/services/metrics.py           - Prometheus queries
```

### New Database Tables (5 Tables)

```
predictions              - Predicted failures
prediction_history      - Anomaly scores over time
carbon_data             - CO₂ emissions per node
audit_log               - Event trail
self_heal_rules         - Auto-healing rules
demand_suggestions      - Optimization suggestions
```

---

## 📋 Endpoint Specifications

### GET /api/metrics/fleet
```json
{
  "total": 10,
  "up": 8,
  "down": 2,
  "critical_predictions": 3,
  "auto_heals_today": 5
}
```

### GET /api/predictions/
```json
[
  {
    "id": "pred-1",
    "nodeId": "node-1",
    "hostname": "web-01",
    "title": "Disk failure predicted",
    "detail": "SMART data shows degradation",
    "severity": "critical",
    "confidence": 0.92,
    "etaHours": 48,
    "metric": "disk_health",
    "history": [
      {"t": "2026-05-24T12:00Z", "score": 0.85}
    ]
  }
]
```

### GET /api/carbon/summary
```json
{
  "todayKg": 125.5,
  "yesterdayKg": 118.3,
  "gridIntensity": 450,
  "region": "IN-WE",
  "series": [
    {"t": "2026-05-24T00:00Z", "kg": 5.2},
    {"t": "2026-05-24T01:00Z", "kg": 4.8}
  ],
  "perNode": [
    {"nodeId": "node-1", "hostname": "web-01", "kg": 45.2}
  ]
}
```

### GET /api/audit/
```json
[
  {
    "id": "audit-1",
    "at": "2026-05-24T12:30Z",
    "actor": "system",
    "actorName": "auto-heal",
    "message": "Restarted nginx on web-01",
    "nodeId": "node-1",
    "status": "ok"
  }
]
```

### GET /api/automation/rules/
```json
[
  {
    "id": "rule-1",
    "enabled": true,
    "metric": "cpu_usage",
    "comparator": ">",
    "threshold": 90,
    "durationMin": 10,
    "action": "restart_service",
    "target": "nginx"
  }
]
```

### GET /api/demand/suggestions
```json
[
  {
    "id": "demand-1",
    "title": "Shift backup window",
    "detail": "Move 2AM backup to 4AM for 0.6kg CO2 savings",
    "savingsKg": 0.6,
    "status": "pending"
  }
]
```

---

## 🗄️ Database Schema

### predictions
```sql
CREATE TABLE predictions (
  id INTEGER PRIMARY KEY,
  node_id INTEGER NOT NULL,
  hostname TEXT NOT NULL,
  title TEXT NOT NULL,
  detail TEXT,
  severity TEXT NOT NULL,
  confidence REAL NOT NULL,
  eta_hours INTEGER,
  metric TEXT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  dismissed_at DATETIME,
  FOREIGN KEY (node_id) REFERENCES nodes(id)
);
```

### prediction_history
```sql
CREATE TABLE prediction_history (
  id INTEGER PRIMARY KEY,
  prediction_id INTEGER NOT NULL,
  timestamp DATETIME NOT NULL,
  score REAL NOT NULL,
  FOREIGN KEY (prediction_id) REFERENCES predictions(id)
);
```

### carbon_data
```sql
CREATE TABLE carbon_data (
  id INTEGER PRIMARY KEY,
  node_id INTEGER,
  timestamp DATETIME NOT NULL,
  kg_co2 REAL NOT NULL,
  power_watts REAL,
  grid_intensity INTEGER,
  region TEXT,
  FOREIGN KEY (node_id) REFERENCES nodes(id)
);
```

### audit_log
```sql
CREATE TABLE audit_log (
  id INTEGER PRIMARY KEY,
  timestamp DATETIME NOT NULL,
  actor TEXT NOT NULL,
  actor_name TEXT NOT NULL,
  message TEXT NOT NULL,
  node_id INTEGER,
  status TEXT NOT NULL,
  details TEXT,
  FOREIGN KEY (node_id) REFERENCES nodes(id)
);
```

### self_heal_rules
```sql
CREATE TABLE self_heal_rules (
  id INTEGER PRIMARY KEY,
  enabled BOOLEAN DEFAULT TRUE,
  metric TEXT NOT NULL,
  comparator TEXT NOT NULL,
  threshold REAL NOT NULL,
  duration_min INTEGER NOT NULL,
  action TEXT NOT NULL,
  target TEXT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  last_triggered DATETIME
);
```

### demand_suggestions
```sql
CREATE TABLE demand_suggestions (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  detail TEXT,
  savings_kg REAL NOT NULL,
  status TEXT NOT NULL,
  scheduled_time DATETIME,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 🔧 Service Functions

### predictions.py
```python
def detect_anomalies(node_id: int, metric: str, values: List[float]) -> float
def predict_disk_failure(node_id: int) -> Prediction
def predict_memory_leak(node_id: int) -> Prediction
def predict_cpu_spike(node_id: int) -> Prediction
def get_predictions(severity: str = None) -> List[Prediction]
def dismiss_prediction(prediction_id: int) -> None
def auto_heal_prediction(prediction_id: int) -> None
```

### carbon.py
```python
def estimate_power_consumption(node_id: int) -> float
def get_grid_intensity(region: str) -> int
def calculate_carbon(power_watts: float, grid_intensity: int) -> float
def get_carbon_summary() -> CarbonSummary
def get_carbon_history(range: str) -> List[CarbonPoint]
def export_carbon_csv(range: str) -> str
```

### audit.py
```python
def log_event(actor: str, actor_name: str, message: str, node_id: int = None, status: str = "ok") -> None
def get_audit_log(limit: int = 100) -> List[AuditEvent]
def get_node_audit(node_id: int) -> List[AuditEvent]
```

### self_healing.py
```python
def evaluate_rules() -> None
def create_rule(rule: SelfHealRule) -> SelfHealRule
def update_rule(rule_id: int, rule: SelfHealRule) -> SelfHealRule
def delete_rule(rule_id: int) -> None
def get_rules() -> List[SelfHealRule]
def trigger_auto_heal(rule_id: int, node_id: int) -> None
```

### demand_response.py
```python
def generate_suggestions() -> List[DemandSuggestion]
def accept_suggestion(suggestion_id: int) -> None
def dismiss_suggestion(suggestion_id: int) -> None
def schedule_suggestion(suggestion_id: int, scheduled_time: datetime) -> None
def calculate_savings(action: str) -> Dict[str, float]
```

### metrics.py
```python
def get_node_metrics(node_id: int) -> NodeMetrics
def get_fleet_metrics() -> FleetMetrics
def get_cpu_usage(node_id: int) -> float
def get_memory_usage(node_id: int) -> float
def get_disk_usage(node_id: int) -> float
def get_network_stats(node_id: int) -> NetworkStats
```

---

## 📝 Pydantic Models

```python
class Prediction(BaseModel):
    id: str
    nodeId: str
    hostname: str
    title: str
    detail: str
    severity: str
    confidence: float
    etaHours: int
    metric: str
    history: List[Dict[str, Any]]

class CarbonSummary(BaseModel):
    todayKg: float
    yesterdayKg: float
    gridIntensity: int
    region: str
    series: List[Dict[str, Any]]
    perNode: List[Dict[str, Any]]

class AuditEvent(BaseModel):
    id: str
    at: str
    actor: str
    actorName: str
    message: str
    nodeId: Optional[str]
    status: str

class SelfHealRule(BaseModel):
    id: str
    enabled: bool
    metric: str
    comparator: str
    threshold: float
    durationMin: int
    action: str
    target: str

class DemandSuggestion(BaseModel):
    id: str
    title: str
    detail: str
    savingsKg: float
    status: str
```

---

## 🚀 Implementation Order

### Week 1: Foundation
1. Create database tables
2. Create Pydantic models
3. Create base services
4. Create API router stubs

### Week 2: Core Features
1. Implement metrics service (query Prometheus)
2. Implement carbon service
3. Implement audit service
4. Implement predictions service

### Week 3: Advanced Features
1. Implement self-healing service
2. Implement demand response service
3. Add external API integrations
4. Add caching

### Week 4: Testing & Polish
1. Unit tests
2. Integration tests
3. Performance optimization
4. Documentation

---

## 🧪 Testing Checklist

- [ ] All endpoints return correct data
- [ ] All endpoints handle errors gracefully
- [ ] Database queries are optimized
- [ ] Prometheus integration works
- [ ] External APIs integrate correctly
- [ ] Caching works as expected
- [ ] Audit logging captures all events
- [ ] Predictions are accurate
- [ ] Carbon calculations are correct
- [ ] Self-healing rules evaluate correctly
- [ ] Demand response suggestions are useful

---

## 📊 Frontend Integration Points

### Dashboard
- Needs: `/api/metrics/fleet`, `/api/predictions/`, `/api/carbon/summary`, `/api/audit/`

### Nodes
- Needs: `/api/nodes/`, `/api/playbooks/`, `/api/nodes/{id}/restart`

### Carbon
- Needs: `/api/carbon/summary`, `/api/carbon/history`, `/api/carbon/export`

### Predictions
- Needs: `/api/predictions/`, `/api/predictions/{id}`, `/api/predictions/{id}/auto-heal`

### Automation
- Needs: `/api/automation/rules/`, `/api/audit/`

### Demand Response
- Needs: `/api/demand/suggestions`, `/api/demand/suggestions/{id}/accept`

### Settings
- Needs: `/api/settings/`

---

## 💡 Key Implementation Notes

1. **Predictions:** Use EWMA (Exponential Weighted Moving Average) for anomaly detection
2. **Carbon:** Estimate power from CPU/memory usage, multiply by grid intensity
3. **Audit:** Log every action (node add/delete, playbook run, rule trigger, etc.)
4. **Self-Healing:** Only auto-execute safe actions (restart service, cleanup)
5. **Demand Response:** Suggest shifting non-critical workloads to low-carbon hours
6. **Caching:** Cache Prometheus queries (5 min), grid intensity (1 hour)
7. **Error Handling:** Gracefully handle external API failures
8. **Performance:** Use pagination for list endpoints, lazy loading for related data

---

## 🔗 External APIs

### Grid Intensity
- **ElectricityMap:** https://api.electricitymap.org/
- **WattTime:** https://api.watttime.org/
- **Free tier available for both**

### Prometheus
- **Already integrated**
- **Query metrics:** CPU, memory, disk, network
- **Cache queries for performance**

---

## 📞 Questions to Answer

1. What EWMA window size for anomaly detection? (Suggest: 24 hours)
2. What confidence threshold for predictions? (Suggest: 0.7)
3. Which grid intensity API to use? (Suggest: ElectricityMap)
4. How long to retain audit logs? (Suggest: 90 days)
5. What actions are safe to auto-execute? (Suggest: restart service, cleanup)
6. What workloads can be shifted? (Suggest: backups, batch jobs)

---

**Ready to build? Start with Week 1 tasks! 🚀**
