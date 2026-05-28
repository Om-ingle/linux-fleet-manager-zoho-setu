This document has moved to `docs/project/status.md`.

Please see: [docs/project/status.md](docs/project/status.md)

```
┌─────────────────────────────────────────────────────────────┐
│                    Browser (User)                           │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP/REST
┌────────────────────────▼────────────────────────────────────┐
│         React Frontend (port 3000)                          │
│  - Node list & details                                      │
│  - Playbook execution UI                                    │
│  - Status monitoring                                        │
└────────────────────────┬────────────────────────────────────┘
                         │ API calls
┌────────────────────────▼────────────────────────────────────┐
│         FastAPI Backend (port 8000)                         │
│  - Node CRUD operations                                     │
│  - Playbook execution                                       │
│  - Prometheus config management                             │
│  - Database operations                                      │
└────────────────────────┬────────────────────────────────────┘
                    ┌────┴────┐
                    │          │
        ┌───────────▼──┐  ┌────▼──────────┐
        │   SQLite DB  │  │  Prometheus   │
        │  (fleet.db)  │  │  (port 9090)  │
        └──────────────┘  └────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │  Grafana (port 3001)│
                    │  (dashboards)       │
                    └─────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │  Ansible (CLI)      │
                    │  (playbook runner)  │
                    └─────────────────────┘
                               │ SSH
                    ┌──────────▼──────────┐
                    │  Managed Nodes      │
                    │  (node_exporter)    │
                    └─────────────────────┘
```

---

## 📁 Project Structure

```
linux-fleet-manager/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app entry point
│   │   ├── models.py               # SQLAlchemy models
│   │   ├── database.py             # DB connection & session
│   │   ├── nodes.py                # (Duplicate - can remove)
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── nodes.py            # Node CRUD endpoints
│   │   │   └── ansible.py          # Playbook endpoints
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── ansible.py          # Ansible execution
│   │       ├── playbook_runner.py  # Background job runner
│   │       └── prometheus.py       # Prometheus config mgmt
│   ├── ansible/
│   │   └── restart_nginx.yml       # (To be created)
│   ├── Dockerfile
│   ├── requirements.txt
│   └── fleet.db                    # SQLite database
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── pages/
│   │   │   └── Nodes.tsx           # Node management UI
│   │   ├── lib/
│   │   │   └── api.ts              # API client (optional)
│   │   └── styles.css
│   ├── package.json
│   ├── vite.config.ts
│   └── tsconfig.json
├── prometheus/
│   └── prometheus.yml              # Prometheus config
├── docker-compose.yml              # Full stack orchestration
├── TASKS.md                        # Task checklist
└── PROJECT_STATUS.md               # This file
```

---

## 🚀 Next Immediate Steps (Priority Order)

### 1. **Test Backend Locally** (5 min)
```bash
cd /home/om/linux-fleet-manager/backend
source ../venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Expected: `INFO: Application startup complete`

### 2. **Test API Endpoints** (10 min)
```bash
# Add a node
curl -X POST http://localhost:8000/api/nodes/ \
  -H "Content-Type: application/json" \
  -d '{"hostname":"web-server-1","ip_address":"192.168.1.10","ssh_user":"ubuntu","ssh_port":22}'

# List nodes
curl http://localhost:8000/api/nodes/

# Check health
curl http://localhost:8000/health
```

### 3. **Build Frontend** (10 min)
```bash
cd /home/om/linux-fleet-manager/frontend
npm install
npm run build
```

### 4. **Create Ansible Playbooks** (15 min)
- `restart_nginx.yml`
- `clear_logs.yml`
- `update_packages.yml`

### 5. **Dockerize Backend** (10 min)
- Dockerfile already exists
- Update docker-compose.yml to include backend service
- Test full stack: `docker-compose up -d`

### 6. **Build React Frontend** (30 min)
- Integrate with backend API
- Add real-time updates
- Style with Tailwind CSS

### 7. **Implement Predictive Failure Detection** (2-3 hours)
- EWMA anomaly detection
- Disk SMART data parsing
- Memory trend analysis

### 8. **Add Carbon Accounting** (2-3 hours)
- Power estimation model
- Grid intensity API integration
- Dashboard & reports

### 9. **Self-Healing Rules Engine** (2-3 hours)
- Rule definition & storage
- Metric evaluation loop
- Auto-remediation triggers

### 10. **Final Polish** (2-3 hours)
- Tests & CI/CD
- Documentation
- Demo & presentation

---

## 🔧 Key Technologies

| Component | Technology | Version | Why |
|-----------|-----------|---------|-----|
| Backend | FastAPI | 0.104.1 | Fast, async, auto-docs |
| Database | SQLite | Built-in | Lightweight, no setup |
| ORM | SQLAlchemy | 2.0.23 | Flexible, powerful |
| Monitoring | Prometheus | Latest | Industry standard |
| Visualization | Grafana | Latest | Beautiful dashboards |
| Automation | Ansible | CLI | Agentless, simple |
| Frontend | React | 18.2.0 | Modern, component-based |
| Build | Vite | 5.0.0 | Fast, modern |
| Containerization | Docker | Latest | Easy deployment |

---

## 📊 Estimated Timeline

| Phase | Duration | Status |
|-------|----------|--------|
| 0: Environment | 1 week | ✅ Done |
| 1: Monitoring | 1 week | ✅ Done |
| 2: Backend API | 1 week | 🔄 90% (testing needed) |
| 3: Ansible | 3-4 days | ⏳ Ready to start |
| 4: Frontend | 3-4 days | ⏳ Ready to start |
| 5: Predictions | 3-4 days | ⏳ Ready to start |
| 6: Carbon | 3-4 days | ⏳ Ready to start |
| 7: Self-Healing | 3-4 days | ⏳ Ready to start |
| 8: Polish | 2-3 days | ⏳ Ready to start |
| **Total** | **~8 weeks** | **60% Complete** |

---

## 🎯 Success Criteria

- [ ] Backend API fully functional with all CRUD operations
- [ ] Frontend dashboard displays nodes and metrics
- [ ] Playbooks execute successfully from UI
- [ ] Prometheus auto-discovers new nodes
- [ ] Predictive alerts trigger before failures
- [ ] Carbon dashboard shows real-time emissions
- [ ] Self-healing rules auto-remediate issues
- [ ] Full test coverage (>80%)
- [ ] Documentation complete
- [ ] Demo video recorded

---

## 🐛 Known Issues & Workarounds

| Issue | Status | Workaround |
|-------|--------|-----------|
| Prometheus reload in local dev | ⚠️ Expected | Uses try/except, prints warning |
| nodes.py duplicate | ⚠️ Minor | Can be removed (routers/nodes.py is used) |
| Frontend API client not implemented | ⚠️ Minor | Using fetch() directly in components |
| No authentication yet | ⚠️ Planned | Will add JWT in Phase 8 |

---

## 💡 Tips for Development

1. **Always activate venv before running Python:**
   ```bash
   source /home/om/linux-fleet-manager/venv/bin/activate
   ```

2. **Check Docker logs:**
   ```bash
   docker-compose logs -f prometheus
   docker-compose logs -f grafana
   ```

3. **Access services:**
   - Prometheus: http://localhost:9090
   - Grafana: http://localhost:3001 (admin/admin)
   - Backend: http://localhost:8000 (when running)
   - Frontend: http://localhost:3000 (when running)

4. **Reload Prometheus config:**
   ```bash
   curl -X POST http://localhost:9090/-/reload
   ```

5. **View database:**
   ```bash
   sqlite3 /home/om/linux-fleet-manager/backend/fleet.db
   .tables
   SELECT * FROM nodes;
   ```

---

## 📚 Resources

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [SQLAlchemy Docs](https://docs.sqlalchemy.org/)
- [Prometheus Docs](https://prometheus.io/docs/)
- [Grafana Docs](https://grafana.com/docs/)
- [Ansible Docs](https://docs.ansible.com/)
- [React Docs](https://react.dev/)

---

## 🎓 Learning Outcomes

By completing this project, you'll have demonstrated:
- **DevOps:** Docker, Prometheus, Grafana, Ansible
- **Backend:** REST API design, FastAPI, SQLAlchemy, async Python
- **Frontend:** React, TypeScript, real-time data
- **Data Science:** Anomaly detection, time-series analysis
- **Green Computing:** Carbon estimation, energy-aware scheduling
- **System Design:** Microservices, observability, automation

This is a **standout portfolio project** for SRE/DevOps roles! 🚀

---

**Next Action:** Run the backend and test the API endpoints. Reply with results!
