# Quick Fix Reference - Node Exporter & Grafana

## 🎯 TL;DR - What Was Done

1. **Restarted crashed containers**: `docker restart test-node-1 fleet-node-1 fleet-node-3 fleet-node-4 fleet-node-5 fleet-node-8`
2. **Fixed prometheus.yml**: Removed `127.0.0.1:9100`, kept container hostnames
3. **Reloaded Prometheus**: `curl -X POST http://localhost:9090/-/reload`

**Result**: ✅ All 9/9 targets UP, all metrics available, Grafana dashboard working

---

## 📊 Current Status

```
✅ Containers: 11/11 running
✅ Prometheus Targets: 9/9 UP
✅ CPU Metrics: 288 series
✅ Memory Metrics: 9 series
✅ Disk Metrics: 27 series
✅ Grafana: Connected & working
```

---

## 🔧 Quick Commands

### Check Everything
```bash
# All containers running?
docker ps | grep -E "prometheus|grafana|node_exporter|fleet-node|test-node"

# All targets UP?
curl -s http://localhost:9090/api/v1/targets | python3 -c "import sys, json; data = json.load(sys.stdin); targets = data['data']['activeTargets']; up = sum(1 for t in targets if t['health'] == 'up'); print(f'UP: {up}/{len(targets)}')"

# Metrics available?
curl 'http://localhost:9090/api/v1/query?query=node_cpu_seconds_total' | python3 -c "import sys, json; data = json.load(sys.stdin); print(f'CPU series: {len(data[\"data\"][\"result\"])}')"
```

### Restart Services
```bash
# Restart all node exporters
docker restart test-node-1 fleet-node-1 fleet-node-2 fleet-node-3 fleet-node-4 fleet-node-5 fleet-node-6 fleet-node-7 fleet-node-8

# Restart Prometheus
docker restart prometheus

# Reload Prometheus config
curl -X POST http://localhost:9090/-/reload

# Restart Grafana
docker restart grafana
```

### View Logs
```bash
docker logs prometheus | tail -20
docker logs grafana | tail -20
docker logs test-node-1 | tail -20
```

---

## 🐛 Common Issues

| Issue | Fix |
|-------|-----|
| Targets show "DOWN" | `docker restart <container>` then `curl -X POST http://localhost:9090/-/reload` |
| Connection refused (127.0.0.1:9100) | Edit prometheus.yml, remove 127.0.0.1:9100, reload |
| Grafana shows N/A | Hard refresh (Ctrl+Shift+R), check Prometheus targets |
| Prometheus won't reload | Check config: `docker exec prometheus promtool check config /etc/prometheus/prometheus.yml` |
| Container keeps crashing | Check logs: `docker logs <container>` |

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `/home/om/linux-fleet-manager/prometheus/prometheus.yml` | Prometheus config (targets, scrape interval) |
| `/home/om/linux-fleet-manager/docker-compose.yml` | Docker services (Prometheus, Grafana, backend) |
| `GRAFANA_DASHBOARD_FIXED.md` | Complete fix documentation |
| `PROMETHEUS_TROUBLESHOOTING.md` | Detailed troubleshooting guide |
| `NODE_EXPORTER_FIX_SUMMARY.md` | Technical summary of the fix |

---

## 🌐 Access Points

| Service | URL | Credentials |
|---------|-----|-------------|
| Grafana | http://localhost:3001 | admin / admin |
| Prometheus | http://localhost:9090 | (no auth) |
| Backend API | http://localhost:8000 | (no auth) |
| Node Exporter (test-node-1) | http://localhost:9100/metrics | (no auth) |

---

## ✅ Verification Checklist

- [ ] All 11 containers running: `docker ps | wc -l`
- [ ] All 9 targets UP: `curl http://localhost:9090/api/v1/targets`
- [ ] CPU metrics available: `curl 'http://localhost:9090/api/v1/query?query=node_cpu_seconds_total'`
- [ ] Memory metrics available: `curl 'http://localhost:9090/api/v1/query?query=node_memory_MemAvailable_bytes'`
- [ ] Disk metrics available: `curl 'http://localhost:9090/api/v1/query?query=node_filesystem_size_bytes'`
- [ ] Grafana dashboard loads: http://localhost:3001
- [ ] "Node Exporter Full" dashboard shows data (not N/A)

---

## 🚀 Next Steps

1. **Monitor**: Keep an eye on the Grafana dashboard
2. **Alert**: Set up alerts for high CPU/memory/disk (optional)
3. **Backup**: Backup Prometheus config and Grafana dashboards
4. **Document**: Keep this reference handy for future troubleshooting

---

## 📞 Need Help?

1. Check logs: `docker logs <container>`
2. Verify config: `cat /home/om/linux-fleet-manager/prometheus/prometheus.yml`
3. Test connectivity: `docker exec prometheus curl http://test-node-1:9100/metrics`
4. Reload: `curl -X POST http://localhost:9090/-/reload`
5. Restart: `docker restart <container>`

---

**Last Updated**: 2026-05-27  
**Status**: ✅ All systems operational  
**Verified**: 9/9 targets UP, all metrics available
