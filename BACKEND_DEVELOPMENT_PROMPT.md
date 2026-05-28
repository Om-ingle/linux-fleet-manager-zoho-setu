# Backend Development Prompt - Linux Fleet Manager

**Project:** SETU – Linux Fleet Management System  
**Phase:** 2-3 (Backend Enhancement & Integration)  
**Status:** Core API exists, needs expansion for frontend integration  
**Timeline:** 2-3 weeks  
**Tech Stack:** FastAPI, SQLite, SQLAlchemy, Prometheus, Ansible

---

## 🎯 Executive Summary

The frontend is **95% complete** with 8 pages and all UI components. The backend needs to be **expanded and enhanced** to support the frontend's features. This prompt provides complete specifications for building a production-ready backend.

**Current State:**
- ✅ Basic node CRUD API exists
- ✅ Playbook execution works
- ✅ Prometheus integration works
- ✅ SQLite database configured
- ⏳ Missing: Predictions, Carbon, Audit, Demand Response, Advanced Metrics

**Goal:** Build a complete backend that powers all 8 frontend pages with real data.

---

## 📊 Frontend Pages & Required Backend Endpoints

### 1. Dashboard (`/`)
**Frontend Needs:**
- Fleet health metrics (up/down nodes)
- Predicted failures (next 7 days)
- Carbon footprint (today vs yesterday)
- Self-healing stats (actions executed today)
- Top CPU node
- Demand response savings
- Activity feed (recent events)

**Backend Endpoints Required:**
```
GET /api/metrics/fleet
  Response: {
    "total": 10,
    "up": 8,
    "down": 2,
    "critical_predictions": 3,
    "auto_heals_today": 5
  }

GET /api/predictions?limit=5&severity=critical
  Response: [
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
      "history": [{"t": "2026-05-24T12:00Z", "score": 0.85}]
    }
  ]

GET /api/carbon/summary
  Response: {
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

GET /api/audit?limit=10
  Response: [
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

GET /api/demand/suggestions
  Response: [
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

### 2. Nodes Page (`/nodes`)
**Frontend Needs:**
- List all nodes with status, CPU, memory, disk
- Add new node
- Delete node
- Run playbook on selected nodes
- SSH connection info
- Last seen timestamp

**Backend Endpoints Required:**
```
GET /api/nodes/
  Response: [
    {
      "id": "node-1",
      "hostname": "web-01",
      "ip": "10.0.0.1",
      "sshUser": "ops",
      "sshPort": 22,
      "status": "up",
      "cpu": 45.2,
      "memory": 62.1,
      "disk": 78.5,
      "lastSeen": "2026-05-24T12:30Z",
      "role": "web",
      "region": "IN-WE"
    }
  ]

POST /api/nodes/
  Request: {
    "hostname": "web-02",
    "ip": "10.0.0.2",
    "sshUser": "ops",
    "sshPort": 22,
    "role": "web",
    "region": "IN-WE"
  }
  Response: { "id": "node-2", ...node data }

DELETE /api/nodes/{nodeId}
  Response: { "message": "Node deleted" }

POST /api/nodes/{nodeId}/restart
  Response: { "status": "ok", "message": "Restart initiated" }

GET /api/playbooks/
  Response: [
    {
      "id": "pb-1",
      "name": "Restart nginx",
      "description": "Restart nginx service",
      "filename": "restart_nginx.yml"
    }
  ]

POST /api/playbooks/{playbookId}/run
  Request: {
    "nodeIds": ["node-1", "node-2"]
  }
  Response: {
    "runId": "run-1",
    "status": "queued",
    "message": "Playbook queued for execution"
  }
```

---

### 3. Carbon Page (`/carbon`)
**Frontend Needs:**
- Real-time CO₂ tracking
- 24-hour trend chart
- Per-node breakdown
- CSV export
- Grid intensity display

**Backend Endpoints Required:**
```
GET /api/carbon/summary
  (Already defined above)

GET /api/carbon/history?range=7d
  Response: {
    "series": [
      {"t": "2026-05-24T00:00Z", "kg": 120.5},
      {"t": "2026-05-24T01:00Z", "kg": 118.3}
    ],
    "perNode": [
      {"nodeId": "node-1", "hostname": "web-01", "kg": 45.2},
      {"nodeId": "node-2", "hostname": "web-02", "kg": 38.1}
    ]
  }

GET /api/carbon/export?range=7d&format=csv
  Response: CSV file download
  Content: hour,kg_co2
           2026-05-24T00:00Z,120.5
           2026-05-24T01:00Z,118.3
```

---

### 4. Predictions Page (`/predictions`)
**Frontend Needs:**
- List predicted failures
- Confidence scores
- ETA display
- Anomaly score charts
- Auto-heal buttons
- Dismiss/acknowledge

**Backend Endpoints Required:**
```
GET /api/predictions/
  (Already defined above)

GET /api/predictions/{predictionId}
  Response: {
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
      {"t": "2026-05-24T00:00Z", "score": 0.65},
      {"t": "2026-05-24T01:00Z", "score": 0.72},
      {"t": "2026-05-24T02:00Z", "score": 0.85}
    ]
  }

POST /api/predictions/{predictionId}/auto-heal
  Response: { "status": "ok", "message": "Auto-heal triggered" }

POST /api/predictions/{predictionId}/dismiss
  Response: { "status": "ok", "message": "Prediction dismissed" }
```

---

### 5. Automation Page (`/automation`)
**Frontend Needs:**
- Self-healing rules list
- Rule creation/editing
- Enable/disable rules
- Execution history
- Audit log

**Backend Endpoints Required:**
```
GET /api/automation/rules/
  Response: [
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

POST /api/automation/rules/
  Request: {
    "metric": "memory_usage",
    "comparator": ">",
    "threshold": 85,
    "durationMin": 5,
    "action": "cleanup",
    "target": "cache"
  }
  Response: { "id": "rule-2", ...rule data }

PATCH /api/automation/rules/{ruleId}
  Request: { "enabled": false }
  Response: { "id": "rule-1", ...updated rule }

DELETE /api/automation/rules/{ruleId}
  Response: { "message": "Rule deleted" }

GET /api/audit/
  (Already defined above)
```

---

### 6. Demand Response Page (`/demand-response`)
**Frontend Needs:**
- Optimization suggestions
- Carbon savings
- Cost savings
- Accept/dismiss/schedule

**Backend Endpoints Required:**
```
GET /api/demand/suggestions
  (Already defined above)

POST /api/demand/suggestions/{suggestionId}/accept
  Response: { "status": "ok", "message": "Suggestion accepted" }

POST /api/demand/suggestions/{suggestionId}/dismiss
  Response: { "status": "ok", "message": "Suggestion dismissed" }

POST /api/demand/suggestions/{suggestionId}/schedule
  Request: { "scheduledTime": "2026-05-24T04:00Z" }
  Response: { "status": "ok", "message": "Scheduled" }
```

---

### 7. Settings Page (`/settings`)
**Frontend Needs:**
- Configuration options
- API settings
- Preferences

**Backend Endpoints Required:**
```
GET /api/settings/
  Response: {
    "apiBase": "http://localhost:8000",
    "prometheusUrl": "http://localhost:9090",
    "grafanaUrl": "http://localhost:3001",
    "refreshInterval": 5000,
    "theme": "auto"
  }

PATCH /api/settings/
  Request: { "refreshInterval": 10000 }
  Response: { ...updated settings }
```

---

## 🏗️ Database Schema

### Existing Tables
- `nodes` - Fleet nodes
- `users` - User accounts
- `playbook_runs` - Playbook execution history

### New Tables Needed

#### `predictions`
```sql
CREATE TABLE predictions (
  id INTEGER PRIMARY KEY,
  node_id INTEGER NOT NULL,
  hostname TEXT NOT NULL,
  title TEXT NOT NULL,
  detail TEXT,
  severity TEXT NOT NULL,  -- critical, warning, info
  confidence REAL NOT NULL,  -- 0.0-1.0
  eta_hours INTEGER,
  metric TEXT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  dismissed_at DATETIME,
  FOREIGN KEY (node_id) REFERENCES nodes(id)
);

CREATE TABLE prediction_history (
  id INTEGER PRIMARY KEY,
  prediction_id INTEGER NOT NULL,
  timestamp DATETIME NOT NULL,
  score REAL NOT NULL,
  FOREIGN KEY (prediction_id) REFERENCES predictions(id)
);
```

#### `carbon_data`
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

#### `audit_log`
```sql
CREATE TABLE audit_log (
  id INTEGER PRIMARY KEY,
  timestamp DATETIME NOT NULL,
  actor TEXT NOT NULL,  -- system, user
  actor_name TEXT NOT NULL,
  message TEXT NOT NULL,
  node_id INTEGER,
  status TEXT NOT NULL,  -- ok, failed
  details TEXT,
  FOREIGN KEY (node_id) REFERENCES nodes(id)
);
```

#### `self_heal_rules`
```sql
CREATE TABLE self_heal_rules (
  id INTEGER PRIMARY KEY,
  enabled BOOLEAN DEFAULT TRUE,
  metric TEXT NOT NULL,
  comparator TEXT NOT NULL,  -- >, <, ==
  threshold REAL NOT NULL,
  duration_min INTEGER NOT NULL,
  action TEXT NOT NULL,  -- restart_service, cleanup, throttle, notify
  target TEXT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  last_triggered DATETIME
);
```

#### `demand_suggestions`
```sql
CREATE TABLE demand_suggestions (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  detail TEXT,
  savings_kg REAL NOT NULL,
  status TEXT NOT NULL,  -- pending, accepted, scheduled, dismissed
  scheduled_time DATETIME,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 🔧 Services to Build

### 1. Prediction Service (`app/services/predictions.py`)
**Responsibilities:**
- EWMA anomaly detection
- Linear regression for trends
- Disk SMART data parsing
- Memory leak detection
- CPU spike alerts
- Confidence scoring

**Key Functions:**
```python
def detect_anomalies(node_id: int, metric: str, values: List[float]) -> float
def predict_disk_failure(node_id: int) -> Prediction
def predict_memory_leak(node_id: int) -> Prediction
def predict_cpu_spike(node_id: int) -> Prediction
def get_predictions(severity: str = None) -> List[Prediction]
def dismiss_prediction(prediction_id: int) -> None
def auto_heal_prediction(prediction_id: int) -> None
```

### 2. Carbon Service (`app/services/carbon.py`)
**Responsibilities:**
- Power consumption estimation
- Grid intensity API integration
- Real-time CO₂ calculation
- Per-node carbon tracking
- Historical data aggregation

**Key Functions:**
```python
def estimate_power_consumption(node_id: int) -> float
def get_grid_intensity(region: str) -> int
def calculate_carbon(power_watts: float, grid_intensity: int) -> float
def get_carbon_summary() -> CarbonSummary
def get_carbon_history(range: str) -> List[CarbonPoint]
def export_carbon_csv(range: str) -> str
```

### 3. Audit Service (`app/services/audit.py`)
**Responsibilities:**
- Log all system events
- Track user actions
- Record playbook executions
- Monitor auto-healing actions
- Provide audit trail

**Key Functions:**
```python
def log_event(actor: str, actor_name: str, message: str, node_id: int = None, status: str = "ok") -> None
def get_audit_log(limit: int = 100) -> List[AuditEvent]
def get_node_audit(node_id: int) -> List[AuditEvent]
```

### 4. Self-Healing Service (`app/services/self_healing.py`)
**Responsibilities:**
- Evaluate rules against metrics
- Trigger auto-remediation
- Execute playbooks
- Track execution history
- Manage rule lifecycle

**Key Functions:**
```python
def evaluate_rules() -> None
def create_rule(rule: SelfHealRule) -> SelfHealRule
def update_rule(rule_id: int, rule: SelfHealRule) -> SelfHealRule
def delete_rule(rule_id: int) -> None
def get_rules() -> List[SelfHealRule]
def trigger_auto_heal(rule_id: int, node_id: int) -> None
```

### 5. Demand Response Service (`app/services/demand_response.py`)
**Responsibilities:**
- Generate optimization suggestions
- Calculate carbon savings
- Calculate cost savings
- Track suggestion acceptance
- Schedule workload shifts

**Key Functions:**
```python
def generate_suggestions() -> List[DemandSuggestion]
def accept_suggestion(suggestion_id: int) -> None
def dismiss_suggestion(suggestion_id: int) -> None
def schedule_suggestion(suggestion_id: int, scheduled_time: datetime) -> None
def calculate_savings(action: str) -> Dict[str, float]
```

### 6. Metrics Service (`app/services/metrics.py`)
**Responsibilities:**
- Query Prometheus for metrics
- Aggregate node metrics
- Calculate fleet-wide statistics
- Cache frequently accessed data

**Key Functions:**
```python
def get_node_metrics(node_id: int) -> NodeMetrics
def get_fleet_metrics() -> FleetMetrics
def get_cpu_usage(node_id: int) -> float
def get_memory_usage(node_id: int) -> float
def get_disk_usage(node_id: int) -> float
def get_network_stats(node_id: int) -> NetworkStats
```

---

## 📋 API Routers to Create/Enhance

### 1. `/api/nodes/` (Enhance)
```python
# Existing
GET /api/nodes/
POST /api/nodes/
GET /api/nodes/{id}
DELETE /api/nodes/{id}
PATCH /api/nodes/{id}/status

# New
GET /api/nodes/{id}/metrics
POST /api/nodes/{id}/restart
GET /api/nodes/{id}/audit
```

### 2. `/api/predictions/` (New)
```python
GET /api/predictions/
GET /api/predictions/{id}
POST /api/predictions/{id}/auto-heal
POST /api/predictions/{id}/dismiss
```

### 3. `/api/carbon/` (New)
```python
GET /api/carbon/summary
GET /api/carbon/history
GET /api/carbon/export
```

### 4. `/api/audit/` (New)
```python
GET /api/audit/
GET /api/audit/node/{nodeId}
```

### 5. `/api/automation/` (New)
```python
GET /api/automation/rules/
POST /api/automation/rules/
PATCH /api/automation/rules/{id}
DELETE /api/automation/rules/{id}
```

### 6. `/api/demand/` (New)
```python
GET /api/demand/suggestions
POST /api/demand/suggestions/{id}/accept
POST /api/demand/suggestions/{id}/dismiss
POST /api/demand/suggestions/{id}/schedule
```

### 7. `/api/metrics/` (New)
```python
GET /api/metrics/fleet
GET /api/metrics/node/{nodeId}
```

### 8. `/api/playbooks/` (Enhance)
```python
GET /api/playbooks/
POST /api/playbooks/{id}/run
GET /api/playbooks/{id}/runs
```

### 9. `/api/settings/` (New)
```python
GET /api/settings/
PATCH /api/settings/
```

---

## 🔌 External Integrations

### 1. Prometheus Integration
**Already Exists:** Node discovery, config management
**Needs Enhancement:**
- Query historical metrics
- Calculate aggregates
- Cache query results
- Handle query timeouts

### 2. Grid Intensity API
**Options:**
- ElectricityMap (free tier available)
- WattTime (free tier available)
- Local grid data (if available)

**Implementation:**
```python
async def get_grid_intensity(region: str) -> int:
    # Call external API
    # Cache result for 1 hour
    # Return gCO2/kWh
```

### 3. Ansible Integration
**Already Exists:** Playbook execution
**Needs Enhancement:**
- Better error handling
- Timeout management
- Retry logic
- Execution tracking

---

## 📊 Data Models (Pydantic)

```python
# Predictions
class Prediction(BaseModel):
    id: str
    nodeId: str
    hostname: str
    title: str
    detail: str
    severity: str  # critical, warning, info
    confidence: float  # 0.0-1.0
    etaHours: int
    metric: str
    history: List[Dict[str, Any]]

# Carbon
class CarbonSummary(BaseModel):
    todayKg: float
    yesterdayKg: float
    gridIntensity: int
    region: str
    series: List[Dict[str, Any]]
    perNode: List[Dict[str, Any]]

# Audit
class AuditEvent(BaseModel):
    id: str
    at: str
    actor: str
    actorName: str
    message: str
    nodeId: Optional[str]
    status: str

# Self-Healing
class SelfHealRule(BaseModel):
    id: str
    enabled: bool
    metric: str
    comparator: str
    threshold: float
    durationMin: int
    action: str
    target: str

# Demand Response
class DemandSuggestion(BaseModel):
    id: str
    title: str
    detail: str
    savingsKg: float
    status: str
```

---

## 🚀 Implementation Roadmap

### Week 1: Foundation
- [ ] Create database tables
- [ ] Create data models (Pydantic)
- [ ] Create base services
- [ ] Create API routers (stubs)

### Week 2: Core Features
- [ ] Implement prediction service
- [ ] Implement carbon service
- [ ] Implement audit service
- [ ] Implement metrics service
- [ ] Connect to Prometheus

### Week 3: Advanced Features
- [ ] Implement self-healing service
- [ ] Implement demand response service
- [ ] Add external API integrations
- [ ] Add caching layer
- [ ] Add error handling

### Week 4: Testing & Polish
- [ ] Unit tests
- [ ] Integration tests
- [ ] Performance optimization
- [ ] Documentation
- [ ] Deployment

---

## 🧪 Testing Strategy

### Unit Tests
```python
# test_predictions.py
def test_ewma_anomaly_detection()
def test_disk_failure_prediction()
def test_confidence_scoring()

# test_carbon.py
def test_power_estimation()
def test_carbon_calculation()
def test_grid_intensity_fetch()

# test_audit.py
def test_event_logging()
def test_audit_retrieval()
```

### Integration Tests
```python
# test_api_predictions.py
def test_get_predictions()
def test_auto_heal_prediction()
def test_dismiss_prediction()

# test_api_carbon.py
def test_get_carbon_summary()
def test_export_carbon_csv()
```

### Load Tests
- Test with 100+ nodes
- Test with 1000+ predictions
- Test with 10000+ audit events

---

## 📈 Performance Considerations

### Caching
- Cache Prometheus queries (5 min)
- Cache grid intensity (1 hour)
- Cache predictions (10 min)
- Cache audit log (1 min)

### Database Optimization
- Index on `node_id`, `timestamp`
- Partition large tables by date
- Archive old data (>90 days)

### API Optimization
- Pagination for list endpoints
- Lazy loading for related data
- Compression for large responses

---

## 🔒 Security Considerations

### Authentication
- JWT tokens for API access
- API key for external integrations
- Rate limiting on endpoints

### Authorization
- Role-based access control (RBAC)
- Node-level permissions
- Audit trail for sensitive operations

### Data Protection
- Encrypt sensitive data at rest
- HTTPS for all API calls
- Sanitize user inputs

---

## 📝 Documentation Requirements

### API Documentation
- OpenAPI/Swagger specs
- Example requests/responses
- Error codes and messages

### Code Documentation
- Docstrings for all functions
- Type hints throughout
- README for each service

### Deployment Documentation
- Setup instructions
- Configuration guide
- Troubleshooting guide

---

## 🎯 Success Criteria

- [ ] All 9 API routers implemented
- [ ] All 6 services implemented
- [ ] All database tables created
- [ ] Frontend connects and displays real data
- [ ] All pages load without errors
- [ ] Predictions working (EWMA detection)
- [ ] Carbon tracking working
- [ ] Audit log recording events
- [ ] Self-healing rules evaluating
- [ ] Demand response generating suggestions
- [ ] 80%+ test coverage
- [ ] Performance acceptable (<200ms per request)
- [ ] Documentation complete

---

## 💡 Key Implementation Tips

1. **Start with Data Models** - Define Pydantic models first
2. **Use Mock Data** - Implement with mock data, then connect to real sources
3. **Test Early** - Write tests as you build
4. **Cache Aggressively** - Prometheus queries are expensive
5. **Log Everything** - Audit trail is critical
6. **Handle Errors Gracefully** - External APIs can fail
7. **Document as You Go** - Don't leave it for the end

---

## 📞 Questions to Answer During Implementation

1. **Predictions:** What EWMA window size? What confidence threshold?
2. **Carbon:** Which grid intensity API? How often to update?
3. **Audit:** How long to retain logs? Archive strategy?
4. **Self-Healing:** What actions are safe to auto-execute?
5. **Demand Response:** What workloads can be shifted?

---

## 🚀 Ready to Build?

This prompt provides everything needed to build a complete, production-ready backend. Start with Week 1 tasks and work through systematically.

**Key Files to Create:**
- `app/services/predictions.py`
- `app/services/carbon.py`
- `app/services/audit.py`
- `app/services/self_healing.py`
- `app/services/demand_response.py`
- `app/services/metrics.py`
- `app/routers/predictions.py`
- `app/routers/carbon.py`
- `app/routers/audit.py`
- `app/routers/automation.py`
- `app/routers/demand.py`
- `app/routers/metrics.py`
- `app/routers/settings.py`

**Good luck! 🚀**
