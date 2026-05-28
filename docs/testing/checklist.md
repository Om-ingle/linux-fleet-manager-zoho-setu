<!-- Moved from /TESTING_CHECKLIST.md -->
# Linux Fleet Manager - Testing Checklist

**Purpose:** Verify all components are working correctly before moving to Phase 3

---

## 🔍 Pre-Testing Setup

### 1. Verify Environment
- [ ] Python 3.12+ installed: `python --version`
- [ ] Virtual environment created: `ls -la venv/`
- [ ] Dependencies installed: `pip list | grep fastapi`
- [ ] Docker running: `docker ps`
- [ ] Docker Compose available: `docker-compose --version`

### 2. Verify Project Structure
- [ ] Backend folder exists: `ls backend/app/`
- [ ] Frontend folder exists: `ls frontend/src/`
- [ ] Prometheus config exists: `ls prometheus/prometheus.yml`
- [ ] Docker Compose file exists: `ls docker-compose.yml`
- [ ] Ansible playbooks exist: `ls infra/ansible/`

---

## 🐳 Docker Stack Testing

### 1. Start Docker Stack
```bash
cd /home/om/linux-fleet-manager
docker-compose up -d
```

... (checklist continues)

