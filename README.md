# Linux Fleet Manager 🚀

A web-based platform to manage multiple Linux servers remotely with real-time monitoring, predictive failure detection, carbon accounting, and self-healing automation.

**Part of SETU – Zoho Nagpur's project-based learning initiative**

---

## 🎯 Features

### Current (Phase 2)
- ✅ **Node Management** - Add/remove/monitor Linux servers
- ✅ **Real-time Monitoring** - Prometheus + Grafana dashboards
- ✅ **Playbook Execution** - Run Ansible playbooks from UI
- ✅ **Execution History** - Track all playbook runs with logs
- ✅ **Auto-discovery** - Nodes automatically added to Prometheus

### Coming Soon (Phase 3-8)
- 🔮 **Predictive Failure Detection** - Disk/memory anomalies
- 🌍 **Carbon Accounting** - Real-time CO₂ emissions tracking
- ⚡ **Self-Healing Automation** - Auto-fix common issues
- 💡 **Demand Response** - Shift workloads to low-carbon hours
- 📊 **Advanced Analytics** - Trends, forecasts, reports

---

## 🏗️ Architecture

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

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.12+
- Node.js 18+
- Ansible (optional, for local playbook testing)

### 1. Clone & Setup
```bash
cd /home/om/linux-fleet-manager

# Create Python virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

### 2. Start Docker Stack
```bash
docker-compose up -d
```

Check status:
```bash
docker-compose ps
```

### 3. Start Backend (Local Dev)
```bash
cd backend
source ../venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Start Frontend
```bash
cd frontend
npm install
npm run dev
```

### 5. Access Services
- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Prometheus:** http://localhost:9090
- **Grafana:** http://localhost:3001 (admin/admin)

---

## 📖 Usage

### Add a Node

**Via API:**
```bash
curl -X POST http://localhost:8000/api/nodes/ \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "web-server-1",
    "ip_address": "192.168.1.10",
    "ssh_user": "ubuntu",
    "ssh_port": 22
  }'
```

**Via Frontend:**
1. Open http://localhost:5173
2. Click "Add Node"
3. Fill in details
4. Click "Create"

### Run a Playbook

**Via API:**
```bash
curl -X POST http://localhost:8000/api/ansible/run \
  -H "Content-Type: application/json" \
  -d '{
    "playbook": "restart_nginx.yml",
    "hosts": ["192.168.1.10"]
  }'
```

**Via Frontend:**
1. Click on a node
2. Click "Restart nginx" button
3. View run history and logs

### Available Playbooks
- `restart_nginx.yml` - Restart nginx service
- `clear_logs.yml` - Clear system logs
- `update_packages.yml` - Update system packages
- `gather_smart_data.yml` - Gather disk SMART data

---

## 📁 Project Structure

```
linux-fleet-manager/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── models.py            # Database models
│   │   ├── database.py          # DB connection
│   │   ├── routers/
│   │   │   ├── nodes.py         # Node endpoints
│   │   │   └── ansible.py       # Playbook endpoints
│   │   └── services/
│   │       ├── ansible.py       # Ansible execution
│   │       ├── playbook_runner.py # Background jobs
│   │       └── prometheus.py    # Prometheus config
│   ├── ansible/
│   │   ├── restart_nginx.yml
│   │   ├── clear_logs.yml
│   │   ├── update_packages.yml
│   │   └── gather_smart_data.yml
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── pages/
│   │   │   └── Nodes.tsx
│   │   └── styles.css
│   ├── package.json
│   └── vite.config.ts
├── prometheus/
│   └── prometheus.yml
├── docker-compose.yml
├── README.md
├── BUILD_GUIDE.md
└── PROJECT_STATUS.md
```

---

## 🔧 API Endpoints

### Nodes
- `GET /api/nodes/` - List all nodes
- `POST /api/nodes/` - Create node
- `GET /api/nodes/{id}` - Get node details
- `DELETE /api/nodes/{id}` - Delete node
- `PATCH /api/nodes/{id}/status` - Update status
- `GET /api/nodes/{id}/metrics` - Get Prometheus links
- `GET /api/nodes/{id}/runs` - Get playbook runs
- `POST /api/nodes/{id}/playbook` - Run playbook

### Ansible
- `POST /api/ansible/run` - Run playbook
- `GET /api/ansible/runs/{id}` - Get run status

### Health
- `GET /health` - Health check
- `GET /` - Root endpoint

---

## 🛠️ Development

### Backend Development
```bash
cd backend
source ../venv/bin/activate

# Run with auto-reload
uvicorn app.main:app --reload

# Run tests
pytest tests/

# Format code
black app/

# Lint
flake8 app/
```

### Frontend Development
```bash
cd frontend

# Start dev server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

### Database
```bash
# View database
sqlite3 backend/fleet.db

# List tables
.tables

# Query nodes
SELECT * FROM nodes;

# Query playbook runs
SELECT * FROM playbook_runs;
```

---

## 🐳 Docker

### Build Backend Image
```bash
cd backend
docker build -t linux-fleet-backend:latest .
```

### Run Full Stack
```bash
docker-compose up -d
```

### View Logs
```bash
docker-compose logs -f
docker-compose logs -f backend
docker-compose logs -f prometheus
docker-compose logs -f grafana
```

### Stop Stack
```bash
docker-compose down
```

---

## 📊 Monitoring

### Prometheus
- **URL:** http://localhost:9090
- **Targets:** http://localhost:9090/targets
- **Graph:** http://localhost:9090/graph

### Grafana
- **URL:** http://localhost:3001
- **Username:** admin
- **Password:** admin
- **Datasource:** Prometheus (http://prometheus:9090)

### Useful Queries
```promql
# Node up status
up{job="node"}

# CPU usage
100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# Memory usage
(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100

# Disk usage
(1 - (node_filesystem_avail_bytes / node_filesystem_size_bytes)) * 100
```

---

## 🚨 Troubleshooting

### Backend won't start
```bash
# Check Python version
python --version

# Check imports
python -c "from app.main import app"

# Kill process on port 8000
kill -9 $(lsof -t -i :8000)
```

### Prometheus can't reach node
```bash
# Check node is running
docker ps | grep node_exporter

# Test connection
curl http://test-node-1:9100/metrics
```

### Frontend can't reach backend
```bash
# Check backend is running
curl http://localhost:8000/health

# Check CORS is enabled
# Check frontend API URL
```

### Database locked
```bash
# Remove and restart
rm backend/fleet.db
# Restart backend
```

---

## 📚 Documentation

- [BUILD_GUIDE.md](BUILD_GUIDE.md) - Detailed development guide
- [PROJECT_STATUS.md](PROJECT_STATUS.md) - Project status & roadmap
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

---

## 📈 Roadmap

| Phase | Duration | Status |
|-------|----------|--------|
| 0: Environment | 1 week | ✅ Done |
| 1: Monitoring | 1 week | ✅ Done |
| 2: Backend API | 1 week | 🔄 90% |
| 3: Ansible | 3-4 days | ⏳ Ready |
| 4: Frontend | 3-4 days | ⏳ Ready |
| 5: Predictions | 3-4 days | ⏳ Ready |
| 6: Carbon | 3-4 days | ⏳ Ready |
| 7: Self-Healing | 3-4 days | ⏳ Ready |
| 8: Polish | 2-3 days | ⏳ Ready |

---

## 🤝 Contributing

This is a learning project. Feel free to:
- Add new features
- Improve documentation
- Optimize performance
- Add tests
- Report issues

---

## 📝 License

This project is part of SETU by Zoho Nagpur.

---

## 🙋 Support

For questions or issues:
1. Check [BUILD_GUIDE.md](BUILD_GUIDE.md)
2. Check [PROJECT_STATUS.md](PROJECT_STATUS.md)
3. Review API docs at http://localhost:8000/docs
4. Check logs: `docker-compose logs -f`

---

## 🚀 Next Steps

1. ✅ Backend is working
2. ⏳ Create Ansible playbooks (done!)
3. ⏳ Build React frontend
4. ⏳ Implement predictive detection
5. ⏳ Add carbon accounting
6. ⏳ Build self-healing rules
7. ⏳ Add tests & CI/CD
8. ⏳ Deploy to production

**Happy building! 🎉**
