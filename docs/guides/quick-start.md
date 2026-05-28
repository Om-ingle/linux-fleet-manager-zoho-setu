<!-- Moved from /QUICK_START.md -->
# Linux Fleet Manager - Quick Start Card

## 🚀 Start Everything (5 minutes)

### Terminal 1: Docker Stack
```bash
cd /home/om/linux-fleet-manager
docker-compose up -d
```

### Terminal 2: Backend
```bash
cd /home/om/linux-fleet-manager/backend
source ../venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Terminal 3: Frontend
```bash
cd /home/om/linux-fleet-manager/frontend
npm install  # First time only
npm run dev
```

---

## 🌐 Access Services

| Service | URL | Credentials |
|---------|-----|-------------|
| Frontend | http://localhost:5173 | - |
| Backend API | http://localhost:8000 | - |
| API Docs | http://localhost:8000/docs | - |
| Prometheus | http://localhost:9090 | - |
| Grafana | http://localhost:3001 | admin/admin |

---

## 📝 Common Tasks

### Add a Node
```bash
curl -X POST http://localhost:8000/api/nodes/ \
	-H "Content-Type: application/json" \
	-d '{
		"hostname": "web-1",
		"ip_address": "192.168.1.10",
		"ssh_user": "ubuntu",
		"ssh_port": 22
	}'
```

### List Nodes
```bash
curl http://localhost:8000/api/nodes/
```

### Run Playbook
```bash
curl -X POST http://localhost:8000/api/ansible/run \
	-H "Content-Type: application/json" \
	-d '{
		"playbook": "restart_nginx.yml",
		"hosts": ["192.168.1.10"]
	}'
```

### Check Playbook Status
```bash
curl http://localhost:8000/api/ansible/runs/1
```

### View Database
```bash
sqlite3 /home/om/linux-fleet-manager/backend/fleet.db
SELECT * FROM nodes;
```

### View Logs
```bash
docker-compose logs -f backend
docker-compose logs -f prometheus
docker-compose logs -f grafana
```

---

## 🔧 Troubleshooting

### Port Already in Use
```bash
# Kill process on port
kill -9 $(lsof -t -i :8000)  # Backend
kill -9 $(lsof -t -i :5173)  # Frontend
kill -9 $(lsof -t -i :9090)  # Prometheus
```

### Backend Import Error
```bash
# Check Python version
python --version  # Should be 3.12+

# Reinstall dependencies
pip install -r backend/requirements.txt
```

### Frontend Can't Reach Backend
```bash
# Check backend is running
curl http://localhost:8000/health

# Check CORS is enabled in main.py
```

### Database Locked
```bash
# Remove and restart
rm /home/om/linux-fleet-manager/backend/fleet.db
# Restart backend
```

---

## 📚 Documentation

- **Full Guide:** [BUILD_GUIDE.md](../guides/build.md)
- **Project Status:** [PROJECT_STATUS.md](../project/status.md)
- **Tasks:** [TASKS.md](../project/tasks.md)
- **README:** [README.md](../../README.md)

---

## 🎯 Next Steps

1. ✅ Start all services
2. ✅ Add a test node via API
3. ✅ View node in Prometheus
4. ✅ Run a playbook
5. ⏳ Build React frontend
6. ⏳ Add predictive detection
7. ⏳ Add carbon accounting
8. ⏳ Add self-healing rules

---

## 💡 Pro Tips

- **Auto-reload backend:** Already enabled with `--reload`
- **Auto-reload frontend:** Vite watches files automatically
- **API docs:** Visit http://localhost:8000/docs for interactive docs
- **Prometheus reload:** `curl -X POST http://localhost:9090/-/reload`
- **Check Docker:** `docker-compose ps`

---

**Happy building! 🚀**

