# Frontend Integration - Quick Start (30 Minutes)

## 🎯 Goal
Replace the old frontend scaffold with your professional "Front UI" build and get it running with the backend.

---

## ⚡ Step 1: Backup & Rename (2 min)

```bash
cd /home/om/linux-fleet-manager

# Backup old frontend
mv frontend frontend.backup

# Rename new frontend
mv "Front UI" frontend

# Verify
ls -la frontend/
```

Expected output:
```
drwxr-xr-x  src/
drwxr-xr-x  plan/
-rw-r--r--  package.json
-rw-r--r--  vite.config.ts
-rw-r--r--  tsconfig.json
...
```

---

## ⚡ Step 2: Install Dependencies (5 min)

```bash
cd /home/om/linux-fleet-manager/frontend

# Option A: Using npm (slower)
npm install

# Option B: Using bun (faster - recommended)
# First install bun if you don't have it:
# curl -fsSL https://bun.sh/install | bash
bun install
```

Expected: No errors, `node_modules/` created

---

## ⚡ Step 3: Start Frontend Dev Server (2 min)

```bash
# Still in frontend directory
npm run dev
# or
bun run dev
```

Expected output:
```
  VITE v7.3.1  ready in 234 ms

  ➜  Local:   http://localhost:5173/
  ➜  press h to show help
```

**Open http://localhost:5173 in your browser** ✅

You should see:
- Dashboard with mock data
- Sidebar navigation
- All pages working (Nodes, Carbon, Predictions, etc.)

---

## ⚡ Step 4: Start Backend (in new terminal, 2 min)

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

---

## ⚡ Step 5: Start Docker Stack (in new terminal, 2 min)

```bash
cd /home/om/linux-fleet-manager
docker-compose up -d
```

Expected output:
```
✓ Container prometheus  Started
✓ Container grafana     Started
```

---

## ✅ Verification (5 min)

### Check Frontend
- [ ] http://localhost:5173 loads
- [ ] Dashboard displays
- [ ] Sidebar navigation works
- [ ] All pages accessible
- [ ] Dark mode toggle works

### Check Backend
- [ ] http://localhost:8000/health returns `{"status":"ok"}`
- [ ] http://localhost:8000/docs shows API docs
- [ ] http://localhost:8000/api/nodes/ returns `[]`

### Check Infrastructure
- [ ] http://localhost:9090 (Prometheus)
- [ ] http://localhost:3001 (Grafana, admin/admin)

---

## 🎉 Success!

You now have:
- ✅ Professional frontend running
- ✅ Backend API running
- ✅ Monitoring stack running
- ✅ All services connected

---

## 📝 Next: Connect Frontend to Backend

The frontend currently uses **mock data**. To connect to the real backend:

### Option A: Quick (Use Mock Data for Now)
- Keep using mock data while building backend endpoints
- Allows parallel development
- Easy to test UI without backend

### Option B: Full Integration (1-2 hours)
- Update API client in `src/lib/api/client.ts`
- Create missing backend endpoints
- Test all pages with real data

**Recommendation:** Start with Option A (mock data), then gradually add real endpoints.

---

## 🔧 Useful Commands

```bash
# Frontend
cd frontend
npm run dev          # Start dev server
npm run build        # Build for production
npm run preview      # Preview production build
npm run lint         # Run linter
npm run format       # Format code

# Backend
cd backend
source ../venv/bin/activate
uvicorn app.main:app --reload

# Docker
docker-compose up -d      # Start stack
docker-compose down       # Stop stack
docker-compose logs -f    # View logs

# Database
sqlite3 backend/fleet.db
SELECT * FROM nodes;
```

---

## 📊 Architecture Now

```
┌─────────────────────────────────────────────────────────────┐
│                    Browser (User)                           │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP
┌────────────────────────▼────────────────────────────────────┐
│    React Frontend (http://localhost:5173)                   │
│    - TanStack Start + React Router                          │
│    - 8 pages (Dashboard, Nodes, Carbon, etc.)               │
│    - Radix UI components                                    │
│    - Mock data store (Zustand)                              │
└────────────────────────┬────────────────────────────────────┘
                         │ API calls (when connected)
┌────────────────────────▼────────────────────────────────────┐
│    FastAPI Backend (http://localhost:8000)                  │
│    - Node CRUD                                              │
│    - Playbook execution                                     │
│    - Prometheus integration                                 │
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
```

---

## 🚀 What's Next?

1. **Explore the Frontend** (10 min)
   - Click through all pages
   - Try adding a node
   - Run a playbook
   - Check dark mode

2. **Connect to Backend** (1-2 hours)
   - Update `src/lib/api/client.ts`
   - Create missing endpoints
   - Test with real data

3. **Build Missing Features** (ongoing)
   - Predictions engine
   - Carbon calculation
   - Self-healing rules
   - Demand response

---

## 💡 Pro Tips

1. **Keep Mock Data** - It's useful for:
   - Offline development
   - Testing UI without backend
   - Faster iteration

2. **Use React Query DevTools** - Add for debugging:
   ```bash
   npm install @tanstack/react-query-devtools
   ```

3. **Environment Variables** - Create `.env.local`:
   ```
   VITE_API_BASE=http://localhost:8000/api
   ```

4. **Bun is Faster** - If you have it:
   ```bash
   bun install
   bun run dev
   ```

---

## ❓ Troubleshooting

### Frontend won't start
```bash
# Clear node_modules and reinstall
rm -rf node_modules
npm install
npm run dev
```

### Port 5173 already in use
```bash
# Kill process on port 5173
kill -9 $(lsof -t -i :5173)
npm run dev
```

### Backend won't connect
```bash
# Check backend is running
curl http://localhost:8000/health

# Check CORS is enabled (should be in main.py)
```

### Docker services won't start
```bash
# Check what's running
docker-compose ps

# View logs
docker-compose logs -f

# Restart
docker-compose down
docker-compose up -d
```

---

## 📞 Need Help?

1. Check [FRONTEND_INTEGRATION_PLAN.md](FRONTEND_INTEGRATION_PLAN.md) for detailed steps
2. Check [BUILD_GUIDE.md](BUILD_GUIDE.md) for development guide
3. Check logs: `docker-compose logs -f`
4. Check browser console for errors

---

**Ready? Let's go! 🚀**

**Next:** Run the commands above and open http://localhost:5173
