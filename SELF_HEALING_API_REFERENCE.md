# Self-Healing Rules Engine - API Reference

## Base URL
```
http://localhost:8000/api/automation
```

---

## Rule Management

### List All Rules
```
GET /rules/
```

**Response**:
```json
[
  {
    "id": "rule-1",
    "enabled": true,
    "metric": "cpu",
    "comparator": ">",
    "threshold": 75.0,
    "durationMin": 5,
    "action": "restart_service",
    "target": "nginx"
  }
]
```

### Create Rule
```
POST /rules/
Content-Type: application/json

{
  "enabled": true,
  "metric": "cpu",
  "comparator": ">",
  "threshold": 75.0,
  "duration_min": 5,
  "action": "restart_service",
  "target": "nginx"
}
```

**Response**: Created rule (201)

**Errors**:
- 400: Invalid metric, comparator, threshold, action, or target

### Update Rule
```
PATCH /rules/{rule_id}
Content-Type: application/json

{
  "threshold": 80.0,
  "enabled": false
}
```

**Response**: Updated rule

### Delete Rule
```
DELETE /rules/{rule_id}
```

**Response**:
```json
{
  "message": "Rule deleted"
}
```

---

## Execution History

### Get Rule Execution History
```
GET /rules/{rule_id}/history?days=7
```

**Query Parameters**:
- `days` (optional): Number of days to look back (default: 7)

**Response**:
```json
[
  {
    "id": 1,
    "rule_id": 1,
    "node_id": 5,
    "timestamp": "2026-05-27T10:30:00Z",
    "metric_value": 85.5,
    "action_taken": "restart_service",
    "success": true,
    "error_message": null,
    "before_value": 85.5,
    "after_value": 45.2,
    "improvement_percent": 47.2
  }
]
```

---

## Success Statistics

### Get Rule Success Statistics
```
GET /rules/{rule_id}/success-stats
```

**Response**:
```json
{
  "rule_id": 1,
  "total_executions": 10,
  "successful": 8,
  "failed": 2,
  "success_rate": 80.0,
  "avg_improvement": 42.5
}
```

---

## Dry-Run Testing

### Test Rule Against All Nodes
```
POST /rules/{rule_id}/dry-run
```

**Response**:
```json
[
  {
    "rule_id": 1,
    "node_id": 1,
    "would_trigger": true,
    "reason": "Metric cpu=78.5 > 75",
    "metric_value": 78.5,
    "threshold": 75.0,
    "action": "restart_service",
    "target": "nginx"
  },
  {
    "rule_id": 1,
    "node_id": 2,
    "would_trigger": false,
    "reason": "Condition not met",
    "metric_value": 45.2,
    "threshold": 75.0,
    "action": null,
    "target": null
  }
]
```

---

## Rule Templates

### List All Templates
```
GET /templates
```

**Response**:
```json
[
  {
    "id": 1,
    "name": "High CPU Usage",
    "description": "Restart service when CPU exceeds 75%",
    "metric": "cpu",
    "comparator": ">",
    "threshold": 75.0,
    "action": "restart_service",
    "target": "nginx",
    "category": "performance",
    "duration_min": 5
  },
  {
    "id": 2,
    "name": "High Memory Usage",
    "description": "Clear logs when memory exceeds 85%",
    "metric": "memory",
    "comparator": ">",
    "threshold": 85.0,
    "action": "cleanup",
    "target": "logs",
    "category": "performance",
    "duration_min": 5
  }
]
```

### Create Rule from Template
```
POST /templates/{template_id}/create
Content-Type: application/json

{
  "threshold": 80.0,
  "target": "apache"
}
```

**Request Body** (all fields optional):
- `metric` - Override metric
- `comparator` - Override comparator
- `threshold` - Override threshold
- `action` - Override action
- `target` - Override target
- `duration_min` - Override cooldown period

**Response**: Created rule (201)

**Example**: Create High CPU rule with custom threshold
```bash
curl -X POST http://localhost:8000/api/automation/templates/1/create \
  -H "Content-Type: application/json" \
  -d '{"threshold": 80.0}'
```

---

## Available Metrics

- `cpu` - CPU usage percentage
- `cpu_usage` - Alias for cpu
- `memory` - Memory usage percentage
- `memory_usage` - Alias for memory
- `memory_leak` - Memory leak detection
- `disk` - Disk usage percentage
- `disk_usage` - Alias for disk

---

## Available Comparators

- `>` - Greater than
- `<` - Less than
- `==` - Equal to

---

## Available Actions

- `restart_service` - Restart a service (nginx, apache, etc.)
- `restart_node` - Restart entire node
- `scale_up` - Add resources (CPU, memory)
- `scale_down` - Remove resources
- `alert` - Send notification (email, Slack, etc.)
- `custom` - Run custom playbook
- `throttle` - Limit resource usage
- `migrate` - Move workload to another node
- `cleanup` - Clean up old files/logs
- `notify` - Send notification

---

## Pre-Built Templates

1. **High CPU Usage** (ID: 1)
   - Metric: cpu > 75%
   - Action: restart_service (nginx)

2. **High Memory Usage** (ID: 2)
   - Metric: memory > 85%
   - Action: cleanup (logs)

3. **High Disk Usage** (ID: 3)
   - Metric: disk > 80%
   - Action: notify (admin)

4. **CPU Spike** (ID: 4)
   - Metric: cpu > 90%
   - Action: restart_service (nginx)

5. **Memory Leak** (ID: 5)
   - Metric: memory > 90%
   - Action: restart_service (app)

6. **Disk Full Warning** (ID: 6)
   - Metric: disk > 90%
   - Action: notify (admin)

7. **Low Disk Space** (ID: 7)
   - Metric: disk > 85%
   - Action: cleanup (old_files)

8. **CPU Throttle** (ID: 8)
   - Metric: cpu > 80%
   - Action: throttle (cpu)

9. **Memory Pressure** (ID: 9)
   - Metric: memory > 80%
   - Action: scale_down (memory)

10. **Disk Pressure** (ID: 10)
    - Metric: disk > 75%
    - Action: scale_down (disk)

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Invalid metric: xyz. Must be one of: cpu, memory, disk, ..."
}
```

### 404 Not Found
```json
{
  "detail": "Rule not found"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## Example Workflows

### Workflow 1: Create Rule from Template
```bash
# 1. Get templates
curl http://localhost:8000/api/automation/templates

# 2. Create rule from template (High CPU)
curl -X POST http://localhost:8000/api/automation/templates/1/create \
  -H "Content-Type: application/json" \
  -d '{"threshold": 80.0}'

# 3. Get the created rule
curl http://localhost:8000/api/automation/rules/
```

### Workflow 2: Test Rule Before Enabling
```bash
# 1. Create rule (disabled)
curl -X POST http://localhost:8000/api/automation/rules/ \
  -H "Content-Type: application/json" \
  -d '{
    "enabled": false,
    "metric": "cpu",
    "comparator": ">",
    "threshold": 75.0,
    "duration_min": 5,
    "action": "restart_service",
    "target": "nginx"
  }'

# 2. Dry-run the rule
curl -X POST http://localhost:8000/api/automation/rules/1/dry-run

# 3. If dry-run looks good, enable the rule
curl -X PATCH http://localhost:8000/api/automation/rules/1 \
  -H "Content-Type: application/json" \
  -d '{"enabled": true}'
```

### Workflow 3: Monitor Rule Effectiveness
```bash
# 1. Get execution history
curl http://localhost:8000/api/automation/rules/1/history?days=30

# 2. Get success statistics
curl http://localhost:8000/api/automation/rules/1/success-stats

# 3. If success rate is low, adjust threshold
curl -X PATCH http://localhost:8000/api/automation/rules/1 \
  -H "Content-Type: application/json" \
  -d '{"threshold": 80.0}'
```

---

## Rate Limiting

No rate limiting currently implemented. All endpoints are available.

---

## Authentication

No authentication currently implemented. All endpoints are public.

---

## Pagination

No pagination currently implemented. All results are returned in full.

---

## Sorting

Results are sorted by:
- Execution history: timestamp (descending)
- Templates: category, then name (ascending)
- Rules: id (ascending)
