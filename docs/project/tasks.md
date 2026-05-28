# Linux Fleet Manager Task List

## Phase 0: Environment Setup ✅
- [x] WSL2 + Docker Desktop
- [x] Python 3.12 venv
- [x] Git repository
- [x] Project structure

## Phase 1: Monitoring Stack ✅
- [x] Prometheus (port 9090)
- [x] Grafana (port 3001)
- [x] Test node (test-node-1:9100)
- [x] Prometheus config with lifecycle API

## Phase 2: Backend API ✅ (90% - Testing Needed)
- [x] FastAPI application
- [x] SQLite database
- [x] Node CRUD endpoints
- [x] Ansible integration endpoints
- [x] Prometheus config management
- [x] Playbook execution service
- [x] Background job runner (predictions / carbon / rules scheduler)
- [x] Dockerfile
- [x] Docker Compose integration
- [ ] Test all endpoints
- [ ] Add error handling
- [ ] Add logging

## Phase 2.5: Ansible Playbooks ✅
- [x] restart_nginx.yml
- [x] clear_logs.yml
- [x] update_packages.yml
- [x] gather_smart_data.yml

## Phase 2.6: Frontend Scaffold ✅
- [x] React + TypeScript + Vite
- [x] Node management page
- [x] Playbook execution UI
- [x] Run history display
- [x] Links to Prometheus/Grafana

## Phase 3: Frontend Build ⏳
- [ ] Install dependencies (npm install)
- [ ] Build production bundle (npm run build)
- [ ] Add real-time updates
- [ ] Add error handling
- [ ] Add loading states
- [ ] Style with Tailwind CSS
- [ ] Add responsive design

## Phase 4: Predictive Failure Detection ⏳
- [ ] EWMA anomaly detection
- [ ] Linear regression for trends
- [ ] Disk SMART data parsing
- [ ] Memory leak detection
- [ ] CPU spike alerts
- [ ] Confidence scoring
- [ ] Alert notifications

## Phase 5: Carbon Accounting ⏳
- [ ] Power consumption estimation
- [ ] Grid intensity API integration
- [ ] Real-time CO₂ calculation
- [ ] Carbon dashboard
- [ ] PDF report generation
- [ ] Audit trail

## Phase 6: Self-Healing Rules ⏳
- [ ] Rule engine
- [ ] Metric threshold triggers
- [ ] Auto-remediation playbooks
- [ ] Rule management UI
- [ ] Execution history

## Phase 7: Demand Response ⏳
- [ ] Workload scheduling
- [ ] Cost/carbon optimization
- [ ] User nudges
- [ ] Acceptance tracking

## Phase 8: Polish & Deployment ⏳
- [ ] Unit tests
- [ ] Integration tests
- [ ] CI/CD pipeline
- [ ] Documentation
- [ ] README
- [ ] Demo scripts
- [ ] Performance optimization
- [ ] Security audit

## Documentation ✅
- [x] README.md
- [x] BUILD_GUIDE.md
- [x] PROJECT_STATUS.md
- [x] This file (TASKS.md)
