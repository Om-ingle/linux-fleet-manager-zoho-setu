# Demand Response & Workload Optimization Guide

## Overview

The Demand Response system analyzes your fleet and generates suggestions to reduce carbon emissions and operational costs. It identifies three types of optimization opportunities:

1. **Workload Consolidation** - Consolidate workloads to fewer nodes and power down underutilized nodes
2. **Time-Shifting** - Move batch jobs to low-carbon hours
3. **Resource Optimization** - Enable power-saving modes on underutilized nodes

## How It Works

### Suggestion Generation

The system automatically analyzes your fleet and generates suggestions based on:

- **Current utilization** - CPU, memory, and disk usage across all nodes
- **Grid intensity** - Carbon intensity of the electricity grid (varies by hour)
- **Node power profiles** - Hardware specs and power consumption estimates

### Suggestion Lifecycle

```
Generated (pending)
    ↓
Accept / Dismiss / Schedule
    ↓
Accepted / Dismissed / Scheduled
```

**States:**
- `pending` - New suggestion, awaiting action
- `accepted` - User accepted the suggestion
- `scheduled` - User scheduled for later execution
- `dismissed` - User dismissed the suggestion

## API Endpoints

### Base URL
```
http://localhost:8000/api/demand
```

### List Suggestions

```
GET /suggestions?status=pending
```

**Query Parameters:**
- `status` (optional) - Filter by status: pending, accepted, scheduled, dismissed

**Response:**
```json
[
  {
    "id": 1,
    "title": "Consolidate Workloads",
    "detail": "Current average CPU: 25.3%, Memory: 35.2%. Consider consolidating workloads to 7 nodes and powering down 3 nodes.",
    "savingsKg": 2.45,
    "status": "pending",
    "scheduledTime": null,
    "createdAt": "2026-05-27T10:30:00Z"
  }
]
```

### Generate Suggestions

```
POST /suggestions/generate
```

**Response:** List of newly generated suggestions

**Note:** Automatically called by background job every hour. Can be manually triggered to get fresh suggestions.

### Accept Suggestion

```
POST /suggestions/{suggestion_id}/accept
Content-Type: application/json

{
  "scheduledTime": "2026-05-28T02:00:00Z"  // optional
}
```

**Response:** Updated suggestion with status "accepted"

### Dismiss Suggestion

```
POST /suggestions/{suggestion_id}/dismiss
```

**Response:** Updated suggestion with status "dismissed"

### Schedule Suggestion

```
POST /suggestions/{suggestion_id}/schedule
Content-Type: application/json

{
  "scheduledTime": "2026-05-28T02:00:00Z"
}
```

**Response:** Updated suggestion with status "scheduled"

### Get Statistics

```
GET /stats
```

**Response:**
```json
{
  "totalSuggestions": 15,
  "pending": 3,
  "accepted": 5,
  "dismissed": 4,
  "scheduled": 3,
  "totalPotentialSavingsKg": 12.5,
  "acceptedSavingsKg": 8.3
}
```

## Suggestion Types

### 1. Workload Consolidation

**When:** Average CPU < 30% AND Average Memory < 40%

**What:** Consolidate workloads to fewer nodes and power down underutilized nodes

**Savings:** ~100W per powered-down node × 24 hours = ~2.4 kg CO₂/day (for India grid)

**Example:**
```
Title: Consolidate Workloads
Detail: Current average CPU: 25.3%, Memory: 35.2%. 
        Consider consolidating workloads to 7 nodes and powering down 3 nodes.
Savings: 2.45 kg CO₂/day
```

### 2. Time-Shifting

**When:** Peak grid intensity > 1.2× off-peak intensity

**What:** Move batch jobs to low-carbon hours

**Savings:** Depends on workload and grid intensity difference

**Example:**
```
Title: Time-Shift Workloads
Detail: Peak carbon intensity at 18:00 (450 g CO₂/kWh). 
        Off-peak at 02:00 (280 g CO₂/kWh). 
        Consider shifting batch jobs to off-peak hours.
Savings: 1.2 kg CO₂/day
```

### 3. Resource Optimization

**When:** 2+ nodes with CPU < 20% AND Memory < 30% AND Disk < 50%

**What:** Enable power-saving modes or consolidate workloads

**Savings:** ~50W per optimized node × 24 hours = ~1.2 kg CO₂/day

**Example:**
```
Title: Optimize Resource Usage
Detail: Found 4 underutilized nodes: node-1, node-2, node-3, and 1 more. 
        Consider enabling power-saving modes or consolidating workloads.
Savings: 1.15 kg CO₂/day
```

## Usage Examples

### Example 1: Accept a Consolidation Suggestion

```bash
# Get pending suggestions
curl http://localhost:8000/api/demand/suggestions?status=pending

# Accept the consolidation suggestion
curl -X POST http://localhost:8000/api/demand/suggestions/1/accept \
  -H "Content-Type: application/json" \
  -d '{}'

# Verify it was accepted
curl http://localhost:8000/api/demand/suggestions?status=accepted
```

### Example 2: Schedule a Time-Shift Suggestion

```bash
# Schedule for tomorrow at 2 AM
curl -X POST http://localhost:8000/api/demand/suggestions/2/schedule \
  -H "Content-Type: application/json" \
  -d '{"scheduledTime": "2026-05-28T02:00:00Z"}'

# Check scheduled suggestions
curl http://localhost:8000/api/demand/suggestions?status=scheduled
```

### Example 3: Monitor Savings

```bash
# Get statistics
curl http://localhost:8000/api/demand/stats

# Response:
# {
#   "totalSuggestions": 15,
#   "pending": 3,
#   "accepted": 5,
#   "dismissed": 4,
#   "scheduled": 3,
#   "totalPotentialSavingsKg": 12.5,
#   "acceptedSavingsKg": 8.3
# }
```

## Calculation Details

### Workload Consolidation Savings

```
Nodes to consolidate = 30% of total nodes
Power saved per node = 100W (typical server idle power)
Hours per day = 24
kWh per day = (power_saved_watts × hours_per_day) / 1000
Carbon saved = kWh_per_day × 342 g CO₂/kWh (India grid average)
```

**Example:** 3 nodes × 100W × 24h = 7.2 kWh/day × 342 = 2.46 kg CO₂/day

### Time-Shifting Savings

```
Power shifted = 20% of average load (500W) = 100W
Hours shifted = 8 hours
kWh shifted = (power_shifted × hours_shifted) / 1000
Carbon saved = kWh_shifted × (peak_intensity - off_peak_intensity)
```

**Example:** 100W × 8h = 0.8 kWh × (450 - 280) g CO₂/kWh = 0.136 kg CO₂

### Resource Optimization Savings

```
Underutilized nodes = nodes with CPU < 20%, Memory < 30%, Disk < 50%
Idle power saved per node = 50W
Hours per day = 24
kWh per day = (idle_power_saved × hours_per_day) / 1000
Carbon saved = kWh_per_day × 342 g CO₂/kWh
```

**Example:** 4 nodes × 50W × 24h = 4.8 kWh/day × 342 = 1.64 kg CO₂/day

## Configuration

### Grid Intensity

Default grid intensity for India: **342 g CO₂/kWh**

This is used as fallback when ElectricityMap API is unavailable.

To use real-time grid intensity:
1. Get API key from [ElectricityMap](https://api.electricitymap.org/)
2. Set environment variable: `ELECTRICITY_MAP_API_KEY=your_key`
3. System will cache grid intensity for 1 hour to reduce API calls

### Thresholds

Current thresholds for suggestion generation:

| Metric | Threshold | Reason |
|--------|-----------|--------|
| Consolidation CPU | < 30% | Low utilization |
| Consolidation Memory | < 40% | Low utilization |
| Time-shift intensity ratio | > 1.2× | Significant difference |
| Optimization CPU | < 20% | Very low utilization |
| Optimization Memory | < 30% | Very low utilization |
| Optimization Disk | < 50% | Low utilization |

## Frontend Integration

### Demand Response Page

The frontend should display:

1. **Pending Suggestions** - New suggestions awaiting action
2. **Accepted Suggestions** - Suggestions user has accepted
3. **Scheduled Suggestions** - Suggestions scheduled for later
4. **Statistics** - Total savings, acceptance rate, etc.

### UI Components

- **Suggestion Card** - Shows title, detail, savings, and action buttons
- **Accept Button** - Accept suggestion immediately
- **Schedule Button** - Schedule for later with date/time picker
- **Dismiss Button** - Dismiss suggestion
- **Statistics Panel** - Shows total savings and acceptance metrics

### Example UI Flow

```
┌─────────────────────────────────────────┐
│ Demand Response Dashboard               │
├─────────────────────────────────────────┤
│ Statistics:                             │
│ • Total Suggestions: 15                 │
│ • Pending: 3                            │
│ • Accepted: 5                           │
│ • Potential Savings: 12.5 kg CO₂/day   │
│ • Accepted Savings: 8.3 kg CO₂/day     │
├─────────────────────────────────────────┤
│ Pending Suggestions:                    │
│                                         │
│ ┌─────────────────────────────────────┐ │
│ │ Consolidate Workloads               │ │
│ │ Current avg CPU: 25.3%, Mem: 35.2% │ │
│ │ Savings: 2.45 kg CO₂/day            │ │
│ │ [Accept] [Schedule] [Dismiss]       │ │
│ └─────────────────────────────────────┘ │
│                                         │
│ ┌─────────────────────────────────────┐ │
│ │ Time-Shift Workloads                │ │
│ │ Peak: 18:00 (450 g CO₂/kWh)        │ │
│ │ Off-peak: 02:00 (280 g CO₂/kWh)    │ │
│ │ Savings: 1.2 kg CO₂/day             │ │
│ │ [Accept] [Schedule] [Dismiss]       │ │
│ └─────────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

## Monitoring

### Background Job

Suggestions are automatically generated every hour by the background job scheduler.

To manually trigger:
```bash
curl -X POST http://localhost:8000/api/automation/jobs/run \
  -H "Content-Type: application/json" \
  -d '{"job": "demand"}'
```

### Audit Trail

All suggestion actions are logged to the audit trail:
- Suggestion generated
- Suggestion accepted
- Suggestion scheduled
- Suggestion dismissed

View audit trail:
```bash
curl http://localhost:8000/api/audit/events?actor=system
```

## Best Practices

1. **Review Regularly** - Check for new suggestions daily
2. **Accept High-Impact** - Prioritize suggestions with high savings
3. **Schedule Carefully** - Schedule time-shifts during maintenance windows
4. **Monitor Results** - Track actual savings after implementing suggestions
5. **Adjust Thresholds** - Tune thresholds based on your fleet characteristics

## Troubleshooting

### No Suggestions Generated

**Possible causes:**
- Fleet is well-optimized (no opportunities)
- Utilization is too high (>30% CPU or >40% memory)
- Grid intensity is uniform (no time-shift opportunities)

**Solution:** Check statistics and audit trail to verify generation ran

### Suggestions Not Appearing

**Possible causes:**
- Background job not running
- Database connection issue
- Suggestions were dismissed

**Solution:** 
1. Check background job status: `GET /api/automation/jobs/status`
2. Manually trigger: `POST /api/automation/jobs/run`
3. Check audit trail for errors

### Savings Estimates Seem Wrong

**Possible causes:**
- Power profile not set for nodes
- Grid intensity data missing
- Utilization metrics not updating

**Solution:**
1. Verify node power profiles are set
2. Check grid intensity cache: `GET /api/carbon/grid-intensity`
3. Verify metrics are updating: `GET /api/metrics`

## Future Enhancements

Planned features:
- [ ] Machine learning to predict optimal consolidation
- [ ] Integration with workload scheduler
- [ ] Automatic execution of accepted suggestions
- [ ] Cost-based optimization (not just carbon)
- [ ] Multi-region optimization
- [ ] Predictive suggestions based on forecast

## References

- [ElectricityMap API](https://api.electricitymap.org/)
- [Carbon Accounting Guide](./CARBON_ACCOUNTING_GUIDE.md)
- [Self-Healing Rules Guide](./SELF_HEALING_IMPLEMENTATION.md)
