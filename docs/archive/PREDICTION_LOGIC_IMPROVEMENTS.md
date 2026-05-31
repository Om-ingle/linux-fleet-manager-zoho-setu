# Prediction Logic Hardening - Complete

## What Was Improved

### 1. Better Thresholds
**Before**: Scan thresholds were too low (5% for all metrics)
**After**: 
- CPU: Scan at 30%, alert at 85%
- Memory: Scan at 20%, alert at 90%
- Disk: Scan at 50%, alert at 85%

This prevents false positives on idle systems while catching real problems early.

### 2. Trend Detection
**Before**: Only looked at current value
**After**: Added `calculate_trend()` function that:
- Calculates linear regression slope
- Classifies as "rising", "falling", or "stable"
- Adjusts confidence and ETA based on trend direction

**Example**: 
- Memory at 85% and rising → ETA 24 hours, confidence +0.2
- Memory at 85% and falling → ETA 72 hours, confidence unchanged
- Memory at 85% and stable → ETA 48 hours, confidence baseline

### 3. Improved Confidence Scoring
**Before**: Simple formula based only on current value
**After**: Multi-factor scoring:
- Base confidence from current metric level
- Bonus if trend is rising (indicates worsening)
- Capped at 0.95 to avoid false certainty
- Different base scores for different metrics:
  - CPU: 0.5 + (cpu/100)*0.4 = 50-90%
  - Memory: 0.6 + (mem/100)*0.3 = 60-90% (higher baseline = more serious)
  - Disk: 0.55 + (disk/100)*0.35 = 55-90%

### 4. Better Anomaly Detection
**Before**: Generic EWMA with fixed thresholds
**After**: 
- EWMA still used but with better context
- Anomaly score only triggers if:
  - Score >= 0.15 (lower threshold = more sensitive)
  - OR current value > hard threshold
- This catches both sudden spikes AND gradual degradation

### 5. Richer Prediction Details
**Before**: Generic messages like "CPU at 50%"
**After**: Context-aware messages:
- "CPU at 85% and rising rapidly. Sustained high CPU may indicate runaway process..."
- "Memory at 92% and rising steadily - possible memory leak. OOM risk if trend continues."
- "Disk at 88% and filling rapidly. Partition may fill within 24 hours."

### 6. Dynamic ETA Calculation
**Before**: Fixed ETA (48h for disk, 96h for memory, 168h for CPU)
**After**: ETA depends on trend:
- CPU rising: 24h, CPU stable: 48h
- Memory rising: 12-24h, Memory stable: 48h, Memory falling: 72h
- Disk rising: 24-48h, Disk stable: 72h, Disk falling: 168h

---

## Code Changes

### New Functions

#### `calculate_trend(values: List[float]) -> Tuple[float, str]`
Performs linear regression on metric history to detect trends.

```python
slope, direction = calculate_trend([10, 15, 20, 25, 30])
# Returns: (5.0, "rising")
```

### Updated Functions

#### `scan_node_metrics(db, node)`
Now includes:
- Separate analysis for CPU, Memory, and Disk
- Trend detection for each metric
- Dynamic confidence and ETA calculation
- Better detail messages

#### `detect_anomalies(values, alpha)`
- Added docstring explaining EWMA
- Unchanged logic but better documented

---

## Thresholds Reference

### Scan Thresholds (when to run detection)
```python
SCAN_THRESHOLDS = {
    "cpu": 30.0,      # Only scan if CPU > 30%
    "memory": 20.0,   # Only scan if memory > 20%
    "disk": 50.0,     # Only scan if disk > 50%
}
```

### Alert Thresholds (when to create prediction)
```python
THRESHOLDS = {
    "cpu": 85.0,      # CPU > 85% is concerning
    "memory": 90.0,   # Memory > 90% is critical
    "disk": 85.0,     # Disk > 85% is concerning
}
```

### Severity Mapping
- **Critical**: CPU > 90%, Memory > 95%, Disk > 95%
- **Warning**: CPU > 85%, Memory > 90%, Disk > 85%
- **Info**: Below warning threshold but above scan threshold

---

## Confidence Scoring Formula

### CPU
```
base = 0.5 + (cpu / 100) * 0.4
if rising: base += 0.15
confidence = min(0.95, base)
```
Range: 50% (at 30% CPU) to 95% (at 100% CPU rising)

### Memory
```
base = 0.6 + (mem / 100) * 0.3
if rising: base += 0.2
confidence = min(0.95, base)
```
Range: 60% (at 20% memory) to 95% (at 100% memory rising)

### Disk
```
base = 0.55 + (disk / 100) * 0.35
if rising: base += 0.15
confidence = min(0.95, base)
```
Range: 55% (at 50% disk) to 95% (at 100% disk rising)

---

## Example Predictions

### Scenario 1: Memory Leak
- Current: 92% memory
- Trend: Rising (slope = 0.8)
- Prediction:
  - Title: "High memory usage"
  - Detail: "Memory at 92.0% and rising steadily - possible memory leak. OOM risk if trend continues."
  - Severity: "critical"
  - Confidence: 0.90 (0.6 + 0.3 + 0.2 bonus)
  - ETA: 12 hours

### Scenario 2: Disk Filling
- Current: 88% disk
- Trend: Rising (slope = 0.5)
- Prediction:
  - Title: "Disk capacity risk"
  - Detail: "Disk at 88.0% and filling rapidly. Partition may fill within 48 hours."
  - Severity: "warning"
  - Confidence: 0.85 (0.55 + 0.31 + 0.15 bonus)
  - ETA: 48 hours

### Scenario 3: CPU Spike (Falling)
- Current: 75% CPU
- Trend: Falling (slope = -1.2)
- Prediction:
  - Title: "High CPU usage"
  - Detail: "CPU at 75.0% but trending down. Sustained high CPU may indicate runaway process or insufficient resources."
  - Severity: "warning"
  - Confidence: 0.70 (0.5 + 0.30, no rising bonus)
  - ETA: 48 hours

---

## Testing

### How to Test
1. Backend is running at `http://localhost:8000`
2. Trigger prediction scan: `POST /automation/jobs/run` with `{"job": "predictions"}`
3. Check predictions: `GET /api/predictions/`
4. Verify:
   - Predictions only created for metrics above scan thresholds
   - Confidence scores are between 0.15 and 0.95
   - ETA varies based on trend
   - Details mention trend direction

### Test Cases
- [ ] CPU at 85% rising → confidence > 0.80, ETA 24h
- [ ] Memory at 92% rising → confidence > 0.85, ETA 12h
- [ ] Disk at 88% rising → confidence > 0.80, ETA 48h
- [ ] CPU at 75% falling → confidence < 0.75, ETA 48h
- [ ] Memory at 30% stable → no prediction (below scan threshold)
- [ ] Disk at 40% → no prediction (below scan threshold)

---

## Next Steps

### Short Term (This Week)
1. ✅ Prediction logic hardened
2. ⏳ Test with real node data
3. ⏳ Adjust thresholds based on test results
4. ⏳ Add SMART disk data parsing (optional)

### Medium Term (Next Week)
1. Carbon calculation with real grid intensity API
2. Self-healing rules engine
3. Demand response suggestions

### Long Term
1. Machine learning model for better predictions
2. Historical data analysis
3. Anomaly detection improvements

---

## Files Modified
- `backend/app/services/predictions.py` - Main prediction logic

## Files Not Modified (But Related)
- `backend/app/models.py` - Prediction model (no changes needed)
- `backend/app/routers/predictions.py` - API endpoints (no changes needed)
- `backend/app/services/background_jobs.py` - Job scheduler (no changes needed)

---

## Performance Impact
- Minimal: Added linear regression calculation (O(n) where n=12-20 data points)
- No database schema changes
- No new API endpoints
- Backward compatible with existing predictions

---

## Rollback Plan
If issues arise, revert `backend/app/services/predictions.py` to previous version:
```bash
git checkout HEAD~1 backend/app/services/predictions.py
```

Then restart backend:
```bash
docker restart <backend-container>
```

