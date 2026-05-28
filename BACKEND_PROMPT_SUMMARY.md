# Backend Development Prompt - Summary

**For:** Building the complete backend for Linux Fleet Manager  
**Frontend Status:** 95% complete (8 pages, all UI components)  
**Backend Status:** 30% complete (basic CRUD, needs expansion)  
**Timeline:** 2-3 weeks  
**Difficulty:** Medium-High

---

## 📋 What You Need to Build

### 1. **9 API Routers** (3 new, 6 enhanced)
- `/api/nodes/` - Node management
- `/api/predictions/` - Failure predictions
- `/api/carbon/` - CO₂ tracking
- `/api/audit/` - Event logging
- `/api/automation/` - Self-healing rules
- `/api/demand/` - Optimization suggestions
- `/api/metrics/` - Fleet metrics
- `/api/playbooks/` - Playbook management
- `/api/settings/` - Configuration

### 2. **6 Services** (Business Logic)
- `predictions.py` - EWMA anomaly detection, disk/memory/CPU predictions
- `carbon.py` - Power estimation, CO₂ calculation, grid intensity API
- `audit.py` - Event logging, audit trail
- `self_healing.py` - Rule evaluation, auto-remediation
- `demand_response.py` - Optimization suggestions, workload shifting
- `metrics.py` - Prometheus queries, fleet aggregation

### 3. **6 Database Tables** (New)
- `predictions` - Predicted failures
- `prediction_history` - Anomaly scores over time
- `carbon_data` - CO₂ emissions per node
- `audit_log` - Event trail
- `self_heal_rules` - Auto-healing rules
- `demand_suggestions` - Optimization suggestions

---

## 🎯 Frontend Pages & What They Need

| Page | Endpoints Needed | Status |
|------|------------------|--------|
| Dashboard | `/metrics/fleet`, `/predictions/`, `/carbon/summary`, `/audit/` | ⏳ |
| Nodes | `/nodes/`, `/playbooks/`, `/nodes/{id}/restart` | ⏳ |
| Carbon | `/carbon/summary`, `/carbon/history`, `/carbon/export` | ⏳ |
| Predictions | `/predictions/`, `/predictions/{id}/auto-heal` | ⏳ |
| Automation | `/automation/rules/`, `/audit/` | ⏳ |
| Demand Response | `/demand/suggestions`, `/demand/suggestions/{id}/accept` | ⏳ |
| Settings | `/settings/` | ⏳ |

---

## 🚀 Quick Start

### Files to Create
```
app/services/
  ├── predictions.py
  ├── carbon.py
  ├── audit.py
  ├── self_healing.py
  ├── demand_response.py
  └── metrics.py

app/routers/
  ├── predictions.py
  ├── carbon.py
  ├── audit.py
  ├── automation.py
  ├── demand.py
  ├── metrics.py
  └── settings.py
```

### Database Migrations
```sql
-- Create 6 new tables
-- See BACKEND_QUICK_REFERENCE.md for full schema
```

### Key Functions to Implement
```python
# Predictions
detect_anomalies()
predict_disk_failure()
predict_memory_leak()

# Carbon
estimate_power_consumption()
calculate_carbon()
get_grid_intensity()

# Audit
log_event()
get_audit_log()

# Self-Healing
evaluate_rules()
trigger_auto_heal()

# Demand Response
generate_suggestions()
calculate_savings()

# Metrics
get_node_metrics()
get_fleet_metrics()
```

---

## 📊 Implementation Roadmap

### Week 1: Foundation (40 hours)
- [ ] Create database tables
- [ ] Create Pydantic models
- [ ] Create base services
- [ ] Create API router stubs
- [ ] Set up testing framework

### Week 2: Core Features (40 hours)
- [ ] Implement metrics service (Prometheus queries)
- [ ] Implement carbon service (power estimation, CO₂ calc)
- [ ] Implement audit service (event logging)
- [ ] Implement predictions service (EWMA detection)
- [ ] Connect to external APIs

### Week 3: Advanced Features (40 hours)
- [ ] Implement self-healing service (rule evaluation)
- [ ] Implement demand response service (suggestions)
- [ ] Add caching layer
- [ ] Add error handling
- [ ] Performance optimization

### Week 4: Testing & Polish (20 hours)
- [ ] Unit tests (80%+ coverage)
- [ ] Integration tests
- [ ] Load testing
- [ ] Documentation
- [ ] Deployment

---

## 💡 Key Implementation Details

### Predictions Service
- **Algorithm:** EWMA (Exponential Weighted Moving Average)
- **Metrics:** Disk health, memory usage, CPU load
- **Output:** Confidence score (0.0-1.0), ETA in hours
- **Data Source:** Prometheus metrics + SMART data

### Carbon Service
- **Power Estimation:** CPU% × TDP + Memory% × 10W
- **Grid Intensity:** External API (ElectricityMap or WattTime)
- **CO₂ Calculation:** Power (kW) × Grid Intensity (gCO₂/kWh)
- **Caching:** 1 hour for grid intensity, 5 min for power

### Audit Service
- **Events:** Node add/delete, playbook run, rule trigger, auto-heal
- **Retention:** 90 days (archive older data)
- **Queries:** By node, by actor, by status

### Self-Healing Service
- **Rules:** Metric + threshold + duration + action
- **Evaluation:** Every 5 minutes
- **Actions:** restart_service, cleanup, throttle, notify
- **Safety:** Only execute safe actions automatically

### Demand Response Service
- **Suggestions:** Shift backups, batch jobs to low-carbon hours
- **Savings:** Calculate CO₂ and cost savings
- **Status:** pending, accepted, scheduled, dismissed

### Metrics Service
- **Queries:** CPU, memory, disk, network per node
- **Aggregation:** Fleet-wide statistics
- **Caching:** 5 minutes for Prometheus queries

---

## 🔌 External Integrations

### Prometheus (Already Integrated)
```python
# Query metrics
GET http://localhost:9090/api/v1/query?query=node_cpu_seconds_total
GET http://localhost:9090/api/v1/query_range?query=...&start=...&end=...
```

### Grid Intensity API (New)
```python
# ElectricityMap
GET https://api.electricitymap.org/v3/carbon-intensity/latest?zone=IN-WE
Response: { "carbonIntensity": 450 }

# WattTime
GET https://api.watttime.org/v3/carbon-intensity/latest?region=IN
Response: { "percent": 45, "moer": 450 }
```

### Ansible (Already Integrated)
```python
# Run playbook
ansible-playbook -i inventory.ini playbook.yml
```

---

## 🧪 Testing Strategy

### Unit Tests
```python
# test_predictions.py
test_ewma_calculation()
test_disk_failure_detection()
test_confidence_scoring()

# test_carbon.py
test_power_estimation()
test_carbon_calculation()
test_grid_intensity_fetch()

# test_audit.py
test_event_logging()
test_audit_retrieval()
```

### Integration Tests
```python
# test_api_predictions.py
test_get_predictions()
test_auto_heal_prediction()

# test_api_carbon.py
test_get_carbon_summary()
test_export_csv()
```

### Load Tests
- 100+ nodes
- 1000+ predictions
- 10000+ audit events

---

## 📈 Performance Targets

- **API Response Time:** <200ms
- **Prometheus Query:** <1s
- **Database Query:** <100ms
- **External API Call:** <2s (with timeout)
- **Memory Usage:** <500MB
- **CPU Usage:** <20% idle

---

## 🔒 Security Checklist

- [ ] Input validation on all endpoints
- [ ] SQL injection prevention (use ORM)
- [ ] CORS properly configured
- [ ] Rate limiting on endpoints
- [ ] Error messages don't leak info
- [ ] Sensitive data not logged
- [ ] API keys not in code
- [ ] HTTPS ready (for production)

---

## 📚 Documentation Needed

### API Documentation
- OpenAPI/Swagger specs
- Example requests/responses
- Error codes and messages
- Rate limits

### Code Documentation
- Docstrings for all functions
- Type hints throughout
- README for each service
- Architecture diagram

### Deployment Documentation
- Setup instructions
- Configuration guide
- Troubleshooting guide
- Scaling guide

---

## ✅ Success Criteria

- [ ] All 9 routers implemented
- [ ] All 6 services implemented
- [ ] All 6 database tables created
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

## 🎓 Learning Resources

### EWMA (Exponential Weighted Moving Average)
- Used for anomaly detection
- Formula: `EMA = (value × α) + (previous_EMA × (1 - α))`
- Typical α = 0.3 for 24-hour window

### Power Estimation
- CPU Power = CPU% × TDP (Thermal Design Power)
- Memory Power = Memory% × 10W (typical)
- Total Power = CPU Power + Memory Power + Base Power

### CO₂ Calculation
- CO₂ = Power (kW) × Grid Intensity (gCO₂/kWh) / 1000
- Grid intensity varies by region and time

### Self-Healing Rules
- Metric: CPU, memory, disk, network
- Comparator: >, <, ==
- Threshold: numeric value
- Duration: minutes to trigger
- Action: what to do when triggered

---

## 💬 Questions to Answer

1. **EWMA Window:** How many hours? (Suggest: 24)
2. **Confidence Threshold:** When to alert? (Suggest: 0.7)
3. **Grid Intensity API:** Which one? (Suggest: ElectricityMap)
4. **Audit Retention:** How long? (Suggest: 90 days)
5. **Auto-Heal Actions:** Which are safe? (Suggest: restart, cleanup)
6. **Workload Shifting:** What can move? (Suggest: backups, batch jobs)

---

## 🚀 Ready to Start?

1. **Read:** [BACKEND_DEVELOPMENT_PROMPT.md](BACKEND_DEVELOPMENT_PROMPT.md) (detailed)
2. **Reference:** [BACKEND_QUICK_REFERENCE.md](BACKEND_QUICK_REFERENCE.md) (quick lookup)
3. **Start:** Week 1 tasks (database + models + stubs)
4. **Build:** Week 2-3 tasks (services + endpoints)
5. **Test:** Week 4 tasks (tests + polish)

---

## 📞 Support

- **Detailed Spec:** [BACKEND_DEVELOPMENT_PROMPT.md](BACKEND_DEVELOPMENT_PROMPT.md)
- **Quick Reference:** [BACKEND_QUICK_REFERENCE.md](BACKEND_QUICK_REFERENCE.md)
- **Frontend Integration:** [FRONTEND_INTEGRATION_PLAN.md](FRONTEND_INTEGRATION_PLAN.md)
- **Build Guide:** [BUILD_GUIDE.md](BUILD_GUIDE.md)

---

**You have everything you need to build a production-ready backend! 🚀**

**Start with Week 1 and work systematically through the roadmap.**

**Good luck! 💪**
