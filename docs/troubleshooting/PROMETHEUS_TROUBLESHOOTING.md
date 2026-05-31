# Prometheus & Node Exporter Troubleshooting Guide

## Quick Diagnostics

### 1. Check All Containers Are Running
```bash
docker ps | grep -E "prometheus|grafana|node_exporter|fleet-node|test-node"
```

**Expected Output**: 11 containers (1 prometheus, 1 grafana, 9 node_exporter)

### 2. Check Prometheus Targets
```bash
curl http://localhost:9090/api/v1/targets | python3 -m json.tool
```

**Look for**:
- `"health": "up"` for all targets
- `"lastError": ""` (empty error)
- `"lastScrape"` is recent (within 30 seconds)

### 3. Check Specific Metrics
```bash
# CPU
curl 'http://localhost:9090/api/v1/query?query=node_cpu_seconds_total' | python3 -m json.tool

# Memory
curl 'http://localhost:9090/api/v1/query?query=node_memory_MemAvailable_bytes' | python3 -m json.tool

# Disk
curl 'http://localhost:9090/api/v1/query?query=node_filesystem_size_bytes' | python3 -m json.tool
```

**Expected**: Each query returns multiple series (one per node)

---

## Common Issues & Fixes

### Issue 1: Targets Show "DOWN"

**Symptoms**:
- Prometheus shows targets with `"health": "down"`
- Error: "dial tcp: lookup fleet-node-X on 127.0.0.1:53: no such host"

**Causes**:
1. Node exporter container crashed
2. Container not on same Docker network
3. Hostname typo in prometheus.yml

**Fix**:
```bash
# 1. Check if container is running
docker ps | grep fleet-node-1

# 2. If not running, restart it
docker restart fleet-node-1

# 3. If still down, check logs
docker logs fleet-node-1

# 4. Verify hostname in prometheus.yml
cat /home/om/linux-fleet-manager/prometheus/prometheus.yml

# 5. Reload Prometheus
curl -X POST http://localhost:9090/-/reload
```

### Issue 2: Connection Refused (127.0.0.1:9100)

**Symptoms**:
- Error: "dial tcp 127.0.0.1:9100: connect: connection refused"

**Cause**: Using localhost/127.0.0.1 in prometheus.yml doesn't work in Docker

**Fix**:
```bash
# Edit prometheus.yml
nano /home/om/linux-fleet-manager/prometheus/prometheus.yml

# Change:
# - 127.0.0.1:9100
# To:
# - test-node-1:9100

# Reload Prometheus
curl -X POST http://localhost:9090/-/reload
```

### Issue 3: Grafana Dashboard Shows N/A

**Symptoms**:
- All panels in "Node Exporter Full" dashboard show N/A
- Metrics are available in Prometheus Explore

**Causes**:
1. Dashboard queries are wrong
2. Prometheus datasource not configured
3. Metrics not available

**Fix**:
```bash
# 1. Verify Prometheus datasource in Grafana
# Go to http://localhost:3001 → Configuration → Data Sources
# Click "Prometheus" and test connection

# 2. Check if metrics exist
curl 'http://localhost:9090/api/v1/query?query=node_cpu_seconds_total'

# 3. If metrics exist but dashboard shows N/A:
# - Go to dashboard
# - Click on a panel
# - Check the query (should use node_* metrics)
# - Verify the query returns data in Prometheus Explore
```

### Issue 4: Prometheus Can't Reach Grafana or Backend

**Symptoms**:
- Prometheus health check fails
- Backend can't query Prometheus

**Fix**:
```bash
# Check if Prometheus is accessible
curl http://localhost:9090/api/v1/query?query=up

# Check if backend can reach Prometheus
docker exec linux-fleet-backend curl http://prometheus:9090/api/v1/query?query=up

# Check Docker network
docker network ls
docker network inspect bridge
```

---

## Restart Procedures

### Restart All Services
```bash
cd /home/om/linux-fleet-manager

# Stop all
docker-compose down

# Start all
docker-compose up -d

# Wait for startup
sleep 10

# Verify
docker ps
```

### Restart Just Prometheus
```bash
docker restart prometheus

# Wait for startup
sleep 5

# Verify
curl http://localhost:9090/api/v1/targets
```

### Restart Just Node Exporters
```bash
# Restart all
docker restart test-node-1 fleet-node-1 fleet-node-2 fleet-node-3 fleet-node-4 fleet-node-5 fleet-node-6 fleet-node-7 fleet-node-8

# Wait for startup
sleep 5

# Verify
curl http://localhost:9090/api/v1/targets
```

### Restart Just Grafana
```bash
docker restart grafana

# Wait for startup
sleep 5

# Verify
curl http://localhost:3001
```

---

## Configuration Files

### Prometheus Configuration
**File**: `/home/om/linux-fleet-manager/prometheus/prometheus.yml`

**Key Settings**:
```yaml
global:
  scrape_interval: 30s        # How often to scrape targets
  
scrape_configs:
- job_name: node              # Job name
  static_configs:
  - targets:
    - test-node-1:9100        # Use container hostnames
    - fleet-node-1:9100       # NOT 127.0.0.1 or localhost
    - fleet-node-2:9100
    # ... etc
```

**Important**: Use container hostnames, not IP addresses or localhost

### Docker Compose
**File**: `/home/om/linux-fleet-manager/docker-compose.yml`

**Key Settings**:
```yaml
prometheus:
  volumes:
    - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml
  command:
    - '--web.enable-lifecycle'  # Allows reload via HTTP
    
backend:
  environment:
    - PROMETHEUS_URL=http://prometheus:9090  # Use container name
```

---

## Monitoring Commands

### Watch Prometheus Targets
```bash
watch -n 5 'curl -s http://localhost:9090/api/v1/targets | python3 -c "import sys, json; data = json.load(sys.stdin); targets = data[\"data\"][\"activeTargets\"]; up = sum(1 for t in targets if t[\"health\"] == \"up\"); print(f\"UP: {up}/{len(targets)}\")"'
```

### Watch Container Status
```bash
watch -n 5 'docker ps | grep -E "prometheus|grafana|node_exporter|fleet-node|test-node"'
```

### Watch Prometheus Logs
```bash
docker logs -f prometheus
```

### Watch Node Exporter Logs
```bash
docker logs -f test-node-1
```

---

## Performance Tuning

### Increase Scrape Interval (if Prometheus is slow)
```yaml
global:
  scrape_interval: 60s  # Changed from 30s
```

### Increase Retention (if running out of disk space)
```yaml
command:
  - '--storage.tsdb.retention.time=7d'  # Changed from 15d
  - '--storage.tsdb.retention.size=5GB'  # Changed from 10GB
```

### Reduce Number of Metrics (if Prometheus is slow)
```yaml
scrape_configs:
- job_name: node
  metric_relabel_configs:
  - source_labels: [__name__]
    regex: 'node_(cpu|memory|filesystem).*'  # Only keep these metrics
    action: keep
```

---

## Useful Queries

### Check Node Exporter Version
```bash
curl http://localhost:9100/metrics | grep node_exporter_build_info
```

### Check Prometheus Version
```bash
curl http://localhost:9090/api/v1/query?query=prometheus_build_info
```

### List All Metrics
```bash
curl http://localhost:9090/api/v1/label/__name__/values
```

### Count Metrics per Node
```bash
curl 'http://localhost:9090/api/v1/query?query=count(node_cpu_seconds_total) by (instance)'
```

---

## Emergency Procedures

### If Prometheus Won't Start
```bash
# Check logs
docker logs prometheus

# Check config syntax
docker run --rm -v /home/om/linux-fleet-manager/prometheus:/etc/prometheus prom/prometheus --config.file=/etc/prometheus/prometheus.yml --dry-run

# Rebuild container
docker-compose down
docker-compose up -d prometheus
```

### If All Containers Crashed
```bash
# Check Docker daemon
docker ps

# Restart Docker daemon
sudo systemctl restart docker

# Restart all containers
docker-compose down
docker-compose up -d

# Wait and verify
sleep 10
docker ps
```

### If Disk Space is Full
```bash
# Check disk usage
df -h

# Clean up old Prometheus data
docker exec prometheus rm -rf /prometheus/wal/*

# Restart Prometheus
docker restart prometheus
```

---

## Verification Checklist

- [ ] All 9 node_exporter containers running
- [ ] Prometheus targets: 9/9 UP
- [ ] node_cpu_seconds_total: >0 series
- [ ] node_memory_MemAvailable_bytes: 9 series
- [ ] node_filesystem_size_bytes: >0 series
- [ ] Grafana datasource connected
- [ ] "Node Exporter Full" dashboard shows data
- [ ] No errors in Prometheus logs
- [ ] No errors in Grafana logs

---

## Support

If issues persist:
1. Check all logs: `docker logs <container-name>`
2. Verify network: `docker network inspect bridge`
3. Test connectivity: `docker exec prometheus curl http://test-node-1:9100/metrics`
4. Check Prometheus config: `cat /home/om/linux-fleet-manager/prometheus/prometheus.yml`
5. Reload Prometheus: `curl -X POST http://localhost:9090/-/reload`
