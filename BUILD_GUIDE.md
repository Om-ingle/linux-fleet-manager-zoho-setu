docker-compose up -d
This document has moved to `docs/guides/build.md`.

Please see: ../docs/guides/build.md

---

## Creating Ansible Playbooks

### 1. Create Playbook File

Create `/home/om/linux-fleet-manager/infra/ansible/restart_nginx.yml`:

```yaml
---
- name: Restart nginx service
  hosts: all
  gather_facts: no
  tasks:
    - name: Restart nginx
      service:
        name: nginx
        state: restarted
      become: yes
```

### 2. Create Other Playbooks

**clear_logs.yml:**
```yaml
---
- name: Clear system logs
  hosts: all
  gather_facts: no
  tasks:
    - name: Clear syslog
      shell: |
        > /var/log/syslog
        > /var/log/auth.log
      become: yes
```

**update_packages.yml:**
```yaml
---
- name: Update system packages
  hosts: all
  gather_facts: no
  tasks:
    - name: Update apt cache
      apt:
        update_cache: yes
      become: yes
    - name: Upgrade packages
      apt:
        upgrade: dist
      become: yes
```

**gather_smart_data.yml:**
```yaml
---
- name: Gather SMART data
  hosts: all
  gather_facts: no
  tasks:
    - name: Install smartmontools
      apt:
        name: smartmontools
        state: present
      become: yes
    - name: Get SMART status
      shell: smartctl -a /dev/sda
      register: smart_output
      become: yes
    - name: Display SMART data
      debug:
        msg: "{{ smart_output.stdout }}"
```

### 3. Test Playbook

```bash
# Test on a node
curl -X POST http://localhost:8000/api/ansible/run \
  -H "Content-Type: application/json" \
  -d '{
    "playbook": "restart_nginx.yml",
    "hosts": ["192.168.1.10"]
  }'
```

---

## Frontend Development

### Project Structure
```
frontend/
├── src/
│   ├── App.tsx              # Main component
│   ├── main.tsx             # Entry point
│   ├── pages/
│   │   └── Nodes.tsx        # Node management page
│   ├── lib/
│   │   └── api.ts           # API client (optional)
│   └── styles.css           # Global styles
├── package.json
├── vite.config.ts
└── tsconfig.json
```

### Adding a New Page

1. Create `src/pages/NewPage.tsx`:
```tsx
import React from 'react'

export default function NewPage() {
  return (
    <div className="page">
      <h2>New Page</h2>
      <p>Content here</p>
    </div>
  )
}
```

2. Import in `src/App.tsx`:
```tsx
import NewPage from './pages/NewPage'

export default function App() {
  return (
    <div className="app">
      <header className="header">
        <h1>Linux Fleet Manager</h1>
      </header>
      <main>
        <NewPage />
      </main>
    </div>
  )
}
```

### Styling

Add to `src/styles.css`:
```css
.page {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.page h2 {
  color: #333;
  margin-bottom: 20px;
}
```

### API Integration

Example fetch in component:
```tsx
const [data, setData] = useState(null)

useEffect(() => {
  fetch('/api/nodes/')
    .then(res => res.json())
    .then(data => setData(data))
    .catch(err => console.error(err))
}, [])
```

---

## Backend Development

### Adding a New Endpoint

1. Create router in `app/routers/new_router.py`:
```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db

router = APIRouter()

@router.get("/")
def list_items(db: Session = Depends(get_db)):
    return {"items": []}

@router.post("/")
def create_item(item: dict, db: Session = Depends(get_db)):
    return {"id": 1, **item}
```

2. Include in `app/main.py`:
```python
from app.routers import new_router

app.include_router(new_router.router, prefix="/api/items", tags=["items"])
```

3. Test:
```bash
curl http://localhost:8000/api/items/
```

### Adding a New Model

1. Add to `app/models.py`:
```python
class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
```

2. Tables are auto-created on startup (see `main.py`):
```python
Base.metadata.create_all(bind=engine)
```

### Running Tests

Create `tests/test_api.py`:
```python
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_list_nodes():
    response = client.get("/api/nodes/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
```

Run tests:
```bash
pip install pytest
pytest tests/
```

---

## Docker Deployment

### Build Backend Image

```bash
cd /home/om/linux-fleet-manager/backend
docker build -t linux-fleet-backend:latest .
```

### Update docker-compose.yml

Already configured! Just run:
```bash
docker-compose up -d
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f prometheus
docker-compose logs -f grafana
```

### Stop Stack

```bash
docker-compose down
```

### Remove Volumes (Clean Slate)

```bash
docker-compose down -v
```

---

## Troubleshooting

### Backend won't start
```bash
# Check Python version
python --version  # Should be 3.12+

# Check imports
python -c "from app.main import app"

# Check port 8000 is free
lsof -i :8000

# Kill process on port 8000
kill -9 $(lsof -t -i :8000)
```

### Prometheus can't reach node
```bash
# Check node is running
docker ps | grep node_exporter

# Check network
docker network ls
docker network inspect linux-fleet-manager_default

# Manually test connection
curl http://test-node-1:9100/metrics
```

### Frontend can't reach backend
```bash
# Check backend is running
curl http://localhost:8000/health

# Check CORS is enabled (should be in main.py)
# Check frontend is using correct API URL

# Browser console should show fetch errors
```

### Database locked
```bash
# SQLite can have locking issues
# Solution: Restart backend
# Or: Remove fleet.db and restart
rm /home/om/linux-fleet-manager/backend/fleet.db
```

---

## Performance Tips

1. **Prometheus retention:** Currently 15 days, 10GB max
   - Edit `docker-compose.yml` to adjust
   - Reduce for limited storage

2. **Playbook timeout:** Currently 120 seconds
   - Edit `app/services/ansible.py` to adjust
   - Increase for long-running playbooks

3. **Database:** SQLite is fine for <1000 nodes
   - For production, migrate to PostgreSQL

4. **Frontend:** Vite is fast, but optimize images
   - Use `npm run build` for production

---

## Next Steps

1. ✅ Backend is working
2. ⏳ Create Ansible playbooks
3. ⏳ Build React frontend
4. ⏳ Implement predictive detection
5. ⏳ Add carbon accounting
6. ⏳ Build self-healing rules
7. ⏳ Add tests & CI/CD
8. ⏳ Deploy to production

---

## Useful Commands

```bash
# Activate venv
source /home/om/linux-fleet-manager/venv/bin/activate

# Start backend
cd /home/om/linux-fleet-manager/backend && uvicorn app.main:app --reload

# Start frontend
cd /home/om/linux-fleet-manager/frontend && npm run dev

# Start Docker stack
cd /home/om/linux-fleet-manager && docker-compose up -d

# View logs
docker-compose logs -f

# Test API
curl http://localhost:8000/health
curl http://localhost:8000/api/nodes/

# Access database
sqlite3 /home/om/linux-fleet-manager/backend/fleet.db

# Reload Prometheus
curl -X POST http://localhost:9090/-/reload
```

---

**Happy building! 🚀**
