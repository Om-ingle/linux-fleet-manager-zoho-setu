docker-compose up -d
docker-compose ps
This document has moved to `docs/testing/checklist.md`.

Please see: [docs/testing/checklist.md](docs/testing/checklist.md)

## 🔧 Backend Testing

### 1. Start Backend
```bash
cd /home/om/linux-fleet-manager/backend
source ../venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- [ ] Command completes without errors
- [ ] Output shows "Application startup complete"
- [ ] No import errors
- [ ] No database errors

### 2. Test Health Endpoint
```bash
curl http://localhost:8000/health
```

- [ ] Returns 200 status
- [ ] Response: `{"status":"ok"}`

### 3. Test Root Endpoint
```bash
curl http://localhost:8000/
```

- [ ] Returns 200 status
- [ ] Response contains "Linux Fleet Manager API"
- [ ] Response contains "running"

### 4. Test API Documentation
```bash
curl http://localhost:8000/docs
```

- [ ] Returns 200 status
- [ ] HTML contains Swagger UI
- [ ] All endpoints are listed

### 5. Test Node CRUD Operations

#### 5a. List Nodes (Empty)
```bash
curl http://localhost:8000/api/nodes/
```

- [ ] Returns 200 status
- [ ] Response is empty array: `[]`

#### 5b. Create Node
```bash
curl -X POST http://localhost:8000/api/nodes/ \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "test-web-1",
    "ip_address": "192.168.1.100",
    "ssh_user": "ubuntu",
    "ssh_port": 22
  }'
```

- [ ] Returns 200 status
- [ ] Response contains id, hostname, ip_address
- [ ] Response contains status: "active"
- [ ] Response contains created_at timestamp

#### 5c. List Nodes (With Data)
```bash
curl http://localhost:8000/api/nodes/
```

- [ ] Returns 200 status
- [ ] Response contains 1 node
- [ ] Node has all required fields

#### 5d. Get Node Details
```bash
curl http://localhost:8000/api/nodes/1
```

- [ ] Returns 200 status
- [ ] Response contains all node details
- [ ] Response matches created node

#### 5e. Update Node Status
```bash
curl -X PATCH http://localhost:8000/api/nodes/1/status \
  -H "Content-Type: application/json" \
  -d '{"status": "maintenance"}'
```

- [ ] Returns 200 status
- [ ] Response status is "maintenance"

#### 5f. Get Node Metrics
```bash
curl http://localhost:8000/api/nodes/1/metrics
```

- [ ] Returns 200 status
- [ ] Response contains prometheus_target
- [ ] Response contains prometheus_graph
- [ ] Response contains grafana_url

#### 5g. Delete Node
```bash
curl -X DELETE http://localhost:8000/api/nodes/1
```

- [ ] Returns 200 status
- [ ] Response contains "Node deleted"

#### 5h. Verify Node Deleted
```bash
curl http://localhost:8000/api/nodes/
```

- [ ] Returns 200 status
- [ ] Response is empty array: `[]`

### 6. Test Ansible Endpoints

#### 6a. Create Node for Playbook Testing
```bash
curl -X POST http://localhost:8000/api/nodes/ \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "app-server-1",
    "ip_address": "192.168.1.101",
    "ssh_user": "root",
    "ssh_port": 22
  }'
```

- [ ] Returns 200 status
- [ ] Node created successfully

#### 6b. Run Playbook
```bash
curl -X POST http://localhost:8000/api/ansible/run \
  -H "Content-Type: application/json" \
  -d '{
    "playbook": "restart_nginx.yml",
    "hosts": ["192.168.1.101"]
  }'
```

- [ ] Returns 200 status
- [ ] Response contains run_id
- [ ] run_id is a positive integer

#### 6c. Check Playbook Status
```bash
curl http://localhost:8000/api/ansible/runs/1
```

- [ ] Returns 200 status
- [ ] Response contains playbook name
- [ ] Response contains status (queued/running/success/failed)
- [ ] Response contains hosts list

#### 6d. Run Playbook on Node
```bash
curl -X POST http://localhost:8000/api/nodes/1/playbook \
  -H "Content-Type: application/json" \
  -d '{
    "playbook": "clear_logs.yml",
    "extra_vars": {}
  }'
```

- [ ] Returns 200 status
- [ ] Response contains run_id

### 7. Test Database

#### 7a. Check Database File
```bash
ls -la /home/om/linux-fleet-manager/backend/fleet.db
```

- [ ] File exists
- [ ] File size > 0

#### 7b. Query Nodes Table
```bash
sqlite3 /home/om/linux-fleet-manager/backend/fleet.db "SELECT * FROM nodes;"
```

- [ ] Returns node records
- [ ] Columns match model definition

#### 7c. Query PlaybookRun Table
```bash
sqlite3 /home/om/linux-fleet-manager/backend/fleet.db "SELECT * FROM playbook_runs;"
```

- [ ] Returns playbook run records
- [ ] Columns match model definition

### 8. Test Prometheus Integration

#### 8a. Check Prometheus Config
```bash
curl http://localhost:9090/api/v1/query?query=up
```

- [ ] Returns 200 status
- [ ] Response contains metrics

#### 8b. Verify Node Added to Prometheus
```bash
curl http://localhost:9090/api/v1/targets
```

- [ ] Returns 200 status
- [ ] Contains app-server-1:9100 target
- [ ] Target health is "up" or "down" (depending on if node exists)

---

## 🎨 Frontend Testing

### 1. Install Dependencies
```bash
cd /home/om/linux-fleet-manager/frontend
npm install
```

- [ ] Command completes without errors
- [ ] node_modules folder created
- [ ] package-lock.json updated

### 2. Start Dev Server
```bash
npm run dev
```

- [ ] Command completes without errors
- [ ] Output shows "Local: http://localhost:5173"
- [ ] No build errors

### 3. Access Frontend
```bash
curl http://localhost:5173
```

- [ ] Returns 200 status
- [ ] HTML contains React app

### 4. Test in Browser
Open http://localhost:5173 in browser

- [ ] Page loads without errors
- [ ] Header shows "Linux Fleet Manager"
- [ ] Nodes table is visible
- [ ] Table is empty (no nodes yet)

### 5. Test Node Management UI

#### 5a. Add Node via UI
- [ ] Click "Add Node" button (if exists)
- [ ] Or use API to add node
- [ ] Refresh page
- [ ] Node appears in table

#### 5b. View Node Details
- [ ] Click on node row
- [ ] Modal opens with node details
- [ ] Details match API response

#### 5c. Run Playbook from UI
- [ ] Click "Restart nginx" button
- [ ] Playbook execution starts
- [ ] Run appears in history

#### 5d. View Run Details
- [ ] Click on run in history
- [ ] Run details modal opens
- [ ] Shows stdout/stderr

### 6. Test Links
- [ ] Prometheus link works
- [ ] Grafana link works
- [ ] Graph link works

---

## 📊 Integration Testing

### 1. Full Workflow Test

#### Step 1: Add Node via API
```bash
curl -X POST http://localhost:8000/api/nodes/ \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "integration-test-1",
    "ip_address": "192.168.1.200",
    "ssh_user": "root",
    "ssh_port": 22
  }'
```

- [ ] Node created successfully

#### Step 2: Verify in Prometheus
```bash
curl http://localhost:9090/api/v1/targets
```

- [ ] New node appears in targets

#### Step 3: View in Frontend
- [ ] Refresh http://localhost:5173
- [ ] New node appears in table

#### Step 4: Run Playbook
```bash
curl -X POST http://localhost:8000/api/ansible/run \
  -H "Content-Type: application/json" \
  -d '{
    "playbook": "update_packages.yml",
    "hosts": ["192.168.1.200"]
  }'
```

- [ ] Playbook runs successfully

#### Step 5: Check Status
```bash
curl http://localhost:8000/api/ansible/runs/1
```

- [ ] Status is success/failed/running
- [ ] Logs are captured

#### Step 6: View in Frontend
- [ ] Refresh http://localhost:5173
- [ ] Click on node
- [ ] Run appears in history

### 2. Error Handling Test

#### Test Invalid Node Creation
```bash
curl -X POST http://localhost:8000/api/nodes/ \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "integration-test-1",
    "ip_address": "invalid-ip"
  }'
```

- [ ] Returns 422 status (validation error)
- [ ] Error message is clear

#### Test Duplicate Node
```bash
curl -X POST http://localhost:8000/api/nodes/ \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "integration-test-1",
    "ip_address": "192.168.1.201"
  }'
```

- [ ] Returns 400 status
- [ ] Error message: "Node already exists"

#### Test Non-existent Node
```bash
curl http://localhost:8000/api/nodes/999
```

- [ ] Returns 404 status
- [ ] Error message: "Node not found"

---

## 🐛 Troubleshooting Tests

### 1. Port Conflicts
```bash
lsof -i :8000
lsof -i :5173
lsof -i :9090
lsof -i :3001
```

- [ ] No unexpected processes on ports
- [ ] Kill any conflicts: `kill -9 <PID>`

### 2. Database Issues
```bash
rm /home/om/linux-fleet-manager/backend/fleet.db
# Restart backend
```

- [ ] Database recreates successfully
- [ ] Tables are created
- [ ] No errors on startup

### 3. Import Errors
```bash
python -c "from app.main import app"
```

- [ ] No import errors
- [ ] All modules load successfully

### 4. CORS Issues
- [ ] Frontend can reach backend
- [ ] No CORS errors in browser console
- [ ] API calls succeed

---

## ✅ Final Verification

### 1. All Services Running
```bash
docker-compose ps
```

- [ ] Prometheus: Up
- [ ] Grafana: Up
- [ ] Backend: Up (if in Docker)

### 2. All Endpoints Responding
- [ ] http://localhost:8000/health ✅
- [ ] http://localhost:8000/api/nodes/ ✅
- [ ] http://localhost:9090 ✅
- [ ] http://localhost:3001 ✅
- [ ] http://localhost:5173 ✅

### 3. Database Intact
```bash
sqlite3 /home/om/linux-fleet-manager/backend/fleet.db ".tables"
```

- [ ] nodes table exists
- [ ] playbook_runs table exists
- [ ] users table exists

### 4. Documentation Complete
- [ ] README.md exists
- [ ] BUILD_GUIDE.md exists
- [ ] PROJECT_STATUS.md exists
- [ ] QUICK_START.md exists
- [ ] TASKS.md updated
- [ ] TESTING_CHECKLIST.md (this file)

---

## 📝 Test Results Summary

| Component | Status | Notes |
|-----------|--------|-------|
| Docker Stack | ⏳ | |
| Prometheus | ⏳ | |
| Grafana | ⏳ | |
| Backend API | ⏳ | |
| Node CRUD | ⏳ | |
| Ansible Integration | ⏳ | |
| Database | ⏳ | |
| Frontend | ⏳ | |
| Integration | ⏳ | |
| Error Handling | ⏳ | |

---

## 🎯 Success Criteria

All tests pass when:
- ✅ All Docker services running
- ✅ All API endpoints responding
- ✅ Node CRUD operations working
- ✅ Playbook execution working
- ✅ Database persisting data
- ✅ Frontend displaying data
- ✅ Prometheus discovering nodes
- ✅ Grafana accessible
- ✅ No errors in logs
- ✅ Documentation complete

---

## 🚀 Next Steps After Testing

1. ✅ All tests pass
2. ⏳ Build React frontend (Phase 3)
3. ⏳ Implement predictive detection (Phase 4)
4. ⏳ Add carbon accounting (Phase 5)
5. ⏳ Build self-healing rules (Phase 6)
6. ⏳ Add demand response (Phase 7)
7. ⏳ Polish & deploy (Phase 8)

---

**Test Date:** _______________  
**Tester:** _______________  
**Result:** ✅ PASS / ❌ FAIL  
**Notes:** _______________

---

**Happy testing! 🧪**
