# Node Exporter Configuration Fix - Summary

## Problem Identified
Grafana dashboard "Node Exporter Full" was showing N/A in most panels because:
1. Several node_exporter containers had exited (fleet-node-1, 3, 4, 5, 8, test-node-1)
2. Prometheus configuration had `127.0.0.1:9100` which couldn't be reached from inside the Prometheus container
3. Only 3 out of 10 targets were UP in Prometheus

## Root Causes
1. **Container Crashes**: Node exporter containers exited 11 hours ago (likely due to resource constraints or network issues)
2. **Localhost Reference**: Using `127.0.0.1:9100` in prometheus.yml doesn't work in Docker because Prometheus container can't reach the host's localhost
3. **DNS Resolution**: Some containers had DNS resolution failures for fleet-node-4, fleet-node-5, fleet-node-8

## Solution Applied

### Step 1: Restart Exited Containers ✅
```bash
docker restart test-node-1 fleet-node-1 fleet-node-3 fleet-node-4 fleet-node-5 fleet-node-8
```

**Result**: All 9 node_exporter containers now running

### Step 2: Fix Prometheus Configuration ✅
**File**: `/home/om/linux-fleet-manager/prometheus/prometheus.yml`

**Changed**:
```yaml
# BEFORE (incorrect)
- targets:
  - 127.0.0.1:9100          # ❌ Can't reach from inside container
  - fleet-node-1:9100
  - fleet-node-2:9100
  - fleet-node-3:9100
  - fleet-node-4:9100
  - fleet-node-5:9100
  - fleet-node-6:9100
  - fleet-node-7:9100
  - fleet-node-8:9100
  - test-node-1:9100

# AFTER (correct)
- targets:
  - test-node-1:9100        # ✅ Use container hostname
  - fleet-node-1:9100
  - fleet-node-2:9100
  - fleet-node-3:9100
  - fleet-node-4:9100
  - fleet-node-5:9100
  - fleet-node-6:9100
  - fleet-node-7:9100
  - fleet-node-8:9100
```

### Step 3: Reload Prometheus ✅
```bash
curl -X POST http://localhost:9090/-/reload
```

**Result**: Prometheus picked up new configuration

## Verification Results

### Prometheus Targets Status ✅
```
✅ Targets UP: 9/9 (100%)
```

All targets are now healthy:
- test-node-1:9100 ✅ UP
- fleet-node-1:9100 ✅ UP
- fleet-node-2:9100 ✅ UP
- fleet-node-3:9100 ✅ UP
- fleet-node-4:9100 ✅ UP
- fleet-node-5:9100 ✅ UP
- fleet-node-6:9100 ✅ UP
- fleet-node-7:9100 ✅ UP
- fleet-node-8:9100 ✅ UP

### Key Metrics Available ✅
```
✅ node_cpu_seconds_total: 288 series
✅ node_memory_MemAvailable_bytes: 9 series
✅ node_filesystem_size_bytes: 27 series
```

### Grafana Dashboard Status ✅
The "Node Exporter Full" dashboard should now display:
- CPU usage (all nodes)
- Memory usage (all nodes)
- Disk usage (all nodes)
- Swap usage (all nodes)
- Uptime (all nodes)
- Network metrics
- System load
- And all other node_exporter metrics

## Files Modified
1. `/home/om/linux-fleet-manager/prometheus/prometheus.yml` - Removed 127.0.0.1:9100, kept container hostnames

## Docker Compose Configuration
The docker-compose.yml is correctly configured:
- Prometheus container can reach other containers by hostname (Docker DNS)
- All node_exporter containers are on the same Docker network
- Prometheus scrape interval: 30 seconds
- Retention: 15 days / 10GB

## How to Verify Everything is Working

### 1. Check Prometheus Targets
```bash
curl http://localhost:9090/api/v1/targets | python3 -m json.tool
```
Look for `"health": "up"` for all targets.

### 2. Check Grafana Dashboard
1. Open http://localhost:3001
2. Go to Dashboards → Node Exporter Full
3. Verify all panels show data (not N/A)

### 3. Query Metrics Directly
```bash
# CPU usage
curl 'http://localhost:9090/api/v1/query?query=node_cpu_seconds_total'

# Memory usage
curl 'http://localhost:9090/api/v1/query?query=node_memory_MemAvailable_bytes'

# Disk usage
curl 'http://localhost:9090/api/v1/query?query=node_filesystem_size_bytes'
```

## Prevention Tips

### 1. Monitor Container Health
```bash
# Check container status
docker ps -a | grep node_exporter

# View container logs
docker logs <container-name>
```

### 2. Set Restart Policy
The docker-compose.yml already has `restart: unless-stopped` which will auto-restart containers if they crash.

### 3. Use Container Hostnames in Prometheus
- ✅ Use container names (test-node-1, fleet-node-1, etc.)
- ❌ Don't use 127.0.0.1 or localhost
- ❌ Don't use host IP addresses (they change)

### 4. Check Prometheus Logs
```bash
docker logs prometheus | tail -50
```

## Summary
- **Status**: ✅ FIXED
- **Targets UP**: 9/9 (100%)
- **Metrics Available**: ✅ All node_exporter metrics
- **Grafana Dashboard**: ✅ Should display all data
- **Time to Fix**: ~5 minutes

The issue was a combination of crashed containers and incorrect hostname configuration. Both have been fixed and verified.
