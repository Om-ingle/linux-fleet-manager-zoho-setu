# 🚀 Linux Fleet Manager - START HERE

Welcome! This is your complete guide to the Linux Fleet Manager project.

---

## 📚 Documentation Map

### Quick References
1. **[QUICK_START.md](QUICK_START.md)** ⭐ START HERE
   - 5-minute setup
   - Common commands
   - Troubleshooting

2. **[README.md](README.md)**
   - Project overview
   - Features
   - Architecture
   - Usage guide

### Detailed Guides
3. **[BUILD_GUIDE.md](BUILD_GUIDE.md)**
   - Development workflow
   - Creating playbooks
   - Frontend development
   - Backend development
   - Docker deployment

4. **[PROJECT_STATUS.md](PROJECT_STATUS.md)**
   - Complete project status
   - What's been built
   - What's next
   - Timeline & roadmap

### Implementation Details
5. **[IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)**
   - What's been completed
   - Architecture details
   - Technology stack
   - Skills demonstrated

### Testing & Verification
6. **[TESTING_CHECKLIST.md](TESTING_CHECKLIST.md)**
   - Pre-testing setup
   - Docker stack testing
   - Backend testing
   - Frontend testing
   - Integration testing

### Task Management
7. **[TASKS.md](TASKS.md)**
   - Complete task list
   - Phase breakdown
   - Progress tracking

---

## 🎯 Your First 5 Minutes

### 1. Open 3 Terminals

**Terminal 1: Docker Stack**
```bash
cd /home/om/linux-fleet-manager
docker-compose up -d
```

**Terminal 2: Backend**
```bash
cd /home/om/linux-fleet-manager/backend
source ../venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 3: Frontend**
```bash
cd /home/om/linux-fleet-manager/frontend
npm install  # First time only
npm run dev
```

### 2. Access Services
- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001 (admin/admin)

### 3. Test the API
```bash
# Add a node
curl -X POST http://localhost:8000/api/nodes/ \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "web-1",
    "ip_address": "192.168.1.10",
    "ssh_user": "ubuntu",
    "ssh_port": 22
  }'

# List nodes
curl http://localhost:8000/api/nodes/
```

---

## 📊 Project Status

**Overall Progress:** 60% Complete (Phase 2 of 8)

### ✅ Completed
- Environment setup (WSL2, Docker, Python)
- Monitoring stack (Prometheus, Grafana)
- Backend API (FastAPI, SQLite)
- Ansible integration
- Frontend scaffold
- Comprehensive documentation

### ⏳ Next Steps
1. Test backend thoroughly
2. Build React frontend
3. Implement predictive failure detection
4. Add carbon accounting
5. Build self-healing rules
6. Add demand response
7. Polish & deploy

---

## 🏗️ What You Have

### Backend (✅ Ready)
- FastAPI REST API
- SQLite database
- Node management (CRUD)
- Playbook execution
- Prometheus integration
- 4 Ansible playbooks
1. Read [README.md](README.md)
This document has moved to `docs/guides/getting-started.md`.

Please see: docs/guides/getting-started.md
- Playbook execution UI
