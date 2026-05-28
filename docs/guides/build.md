<!-- Moved from /BUILD_GUIDE.md -->
# Linux Fleet Manager - Build & Development Guide

## Quick Start (5 minutes)

### 1. Start the Docker Stack
```bash
cd /home/om/linux-fleet-manager
docker-compose up -d
```

Check status:
```bash
docker-compose ps
```

Expected output:
```
NAME                COMMAND                  SERVICE      STATUS
prometheus          /bin/prometheus ...      prometheus   Up
grafana             /run.sh                  grafana      Up
linux-fleet-backend uvicorn app.main:app ... backend      Up
```

### 2. Start the Backend (Local Development)
```bash
cd /home/om/linux-fleet-manager/backend
source ../venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Expected output:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

### 3. Test the API
```bash
# Health check
curl http://localhost:8000/health

# List nodes (should be empty initially)
curl http://localhost:8000/api/nodes/

# Add a test node
curl -X POST http://localhost:8000/api/nodes/ \
	-H "Content-Type: application/json" \
	-d '{
		"hostname": "web-server-1",
		"ip_address": "192.168.1.10",
		"ssh_user": "ubuntu",
		"ssh_port": 22
	}'

# List nodes again
curl http://localhost:8000/api/nodes/
```

### 4. Start the Frontend
```bash
cd /home/om/linux-fleet-manager/frontend
npm install  # Only needed first time
npm run dev
```

Expected output:
```
	VITE v5.0.0  ready in 123 ms

	➜  Local:   http://localhost:5173/
	➜  press h to show help
```

Open http://localhost:5173 in your browser.

### 5. Access Services
- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Prometheus:** http://localhost:9090
- **Grafana:** http://localhost:3001 (admin/admin)

---

## Development Workflow

### Adding a New Node

1. **Via API:**
```bash
curl -X POST http://localhost:8000/api/nodes/ \
	-H "Content-Type: application/json" \
	-d '{
		"hostname": "app-server-1",
		"ip_address": "192.168.1.20",
		"ssh_user": "root",
		"ssh_port": 22
	}'
```

2. **Via Frontend:**
	 - Open http://localhost:5173
	 - Click "Add Node" button
	 - Fill in hostname, IP, SSH user, SSH port
	 - Click "Create"

3. **Verify in Prometheus:**
	 - Go to http://localhost:9090/targets
	 - Should see new target: `app-server-1:9100`
	 - Status should be "UP" (if node is running)

### Running a Playbook

1. **Via API:**
```bash
curl -X POST http://localhost:8000/api/ansible/run \
	-H "Content-Type: application/json" \
	-d '{
		"playbook": "restart_nginx.yml",
		"hosts": ["192.168.1.10"],
		"extra_vars": {}
	}'
```

Response:
```json
{"run_id": 1}
```

2. **Check Status:**
```bash
curl http://localhost:8000/api/ansible/runs/1
```

3. **Via Frontend:**
	 - Click on a node
	 - Click "Restart nginx" button
	 - View run history and logs

### Database Operations

View all nodes:
```bash
sqlite3 /home/om/linux-fleet-manager/backend/fleet.db
sqlite> SELECT * FROM nodes;
```

View playbook runs:
```bash
sqlite> SELECT * FROM playbook_runs;
```

Clear database (fresh start):
```bash
rm /home/om/linux-fleet-manager/backend/fleet.db
# Restart backend to recreate tables
```

