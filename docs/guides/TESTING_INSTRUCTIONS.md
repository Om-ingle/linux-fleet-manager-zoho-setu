# Frontend Testing Instructions

## Quick Start (5 minutes)

### Prerequisites
- Backend running at `http://localhost:8000`
- Frontend running at `http://localhost:8080`
- Browser with developer console access

### Step 1: Open Frontend
```
http://localhost:8080
```

### Step 2: Open Browser Console
- **Windows/Linux**: Press `F12`
- **Mac**: Press `Cmd + Option + I`

### Step 3: Copy Test Script
Open `FRONTEND_BUTTON_TEST.md` and copy the entire test script from the code block.

### Step 4: Paste & Run
1. Click in the console
2. Paste the script
3. Press Enter
4. Wait ~10 seconds for results

### Step 5: Check Results
Look for:
```
✅ Passed: 16/16
❌ Failed: 0/16
```

---

## What Gets Tested

### Data Loading Tests (Read Operations)
These test that pages can load data from the backend:

1. **Dashboard** - Load nodes list
2. **Predictions** - Load predictions
3. **Carbon** - Load carbon data
4. **Automation** - Load rules
5. **Automation** - Load playbooks
6. **Audit** - Load audit log
7. **Demand Response** - Load suggestions
8. **Jobs** - Load job status
9. **Jobs** - Load job history

### Button Action Tests (Write Operations)
These test that buttons can perform actions:

10. **Jobs Page** - "Run All" button
11. **Nodes Page** - "Restart" button
12. **Automation Page** - "Run Playbook" button
13. **Automation Page** - Toggle rule enabled/disabled
14. **Predictions Page** - "Auto-heal" button
15. **Predictions Page** - "Dismiss" button
16. **Demand Response Page** - "Accept" button

---

## Interpreting Results

### All Tests Pass ✅
```
✅ Passed: 16/16
❌ Failed: 0/16
```
**Action**: Move to Step 2 - Prediction Logic Hardening

### Some Tests Fail ❌
```
✅ Passed: 14/16
❌ Failed: 2/16

❌ Failed Tests:
  - POST /nodes/{id}/restart - HTTP 404
  - POST /predictions/{id}/auto-heal - HTTP 404
```

**Action**: 
1. Note which tests failed
2. Check the error message
3. Verify the endpoint exists in backend
4. Check backend logs for errors
5. Fix the issue
6. Re-run tests

### Common Errors

#### "CORS error" or "Failed to fetch"
- **Cause**: Backend not running or wrong URL
- **Fix**: 
  ```bash
  cd backend
  python -m app.main
  ```

#### "HTTP 404"
- **Cause**: Endpoint doesn't exist
- **Fix**: Check `backend/app/routers/` for the endpoint

#### "No nodes found"
- **Cause**: Database is empty
- **Fix**: Restart backend to run seed data

#### "No predictions found"
- **Cause**: Background jobs haven't run yet
- **Fix**: Wait 5 minutes or manually trigger jobs

---

## Manual Testing (If Script Fails)

If the automated script doesn't work, you can test manually:

### Test 1: Load Nodes
```javascript
fetch('http://localhost:8000/api/nodes/')
  .then(r => r.json())
  .then(d => console.log('Nodes:', d))
  .catch(e => console.error('Error:', e))
```

### Test 2: Restart a Node
```javascript
// First get a node ID
fetch('http://localhost:8000/api/nodes/')
  .then(r => r.json())
  .then(nodes => {
    const nodeId = nodes[0].id;
    return fetch(`http://localhost:8000/api/nodes/${nodeId}/restart`, {
      method: 'POST'
    });
  })
  .then(r => r.json())
  .then(d => console.log('Restart result:', d))
  .catch(e => console.error('Error:', e))
```

### Test 3: Run Background Jobs
```javascript
fetch('http://localhost:8000/api/automation/jobs/run', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ job: 'all' })
})
  .then(r => r.json())
  .then(d => console.log('Jobs result:', d))
  .catch(e => console.error('Error:', e))
```

---

## Checking Backend Logs

If tests fail, check backend logs:

### Docker Logs
```bash
# Find container ID
docker ps

# View logs
docker logs <container-id> -f
```

### Direct Python Logs
```bash
cd backend
python -m app.main
# Logs will print to console
```

### Look for
- `ERROR` messages
- `CORS` errors
- `404` errors
- Database connection errors
- Ansible errors

---

## Verifying Each Page

After tests pass, manually verify each page loads correctly:

### Dashboard
- [ ] Shows 9 nodes
- [ ] Shows recent activity
- [ ] Shows quick stats

### Nodes Page
- [ ] Lists all nodes
- [ ] Shows node status (active/offline)
- [ ] Restart button works
- [ ] Delete button works

### Predictions Page
- [ ] Shows predictions list
- [ ] Shows severity badges
- [ ] Shows confidence scores
- [ ] Auto-heal button works
- [ ] Dismiss button works

### Carbon Page
- [ ] Shows carbon data
- [ ] Shows chart
- [ ] Shows per-node breakdown

### Automation Page
- [ ] Shows playbooks list
- [ ] Shows rules list
- [ ] Run button works
- [ ] Toggle rule works
- [ ] Add rule button works

### Jobs Page
- [ ] Shows job status
- [ ] Shows job history
- [ ] Run All button works
- [ ] Run individual job buttons work

### Demand Response Page
- [ ] Shows suggestions list
- [ ] Accept button works
- [ ] Dismiss button works
- [ ] Schedule button works

### Settings Page
- [ ] Shows current settings
- [ ] Save button works
- [ ] Settings persist after reload

### Audit Page
- [ ] Shows audit log
- [ ] Shows recent actions
- [ ] Filter works

---

## Next Steps

### If All Tests Pass ✅
1. Verify each page manually (see above)
2. Check that loading states appear while data loads
3. Check that error messages appear if API fails
4. Move to Step 2: Prediction Logic Hardening

### If Some Tests Fail ❌
1. Note which tests failed
2. Check backend logs
3. Fix the failing endpoint
4. Re-run tests
5. Repeat until all pass

### If You Need Help
1. Share the test output
2. Share the backend logs
3. Tell me which page/button is failing
4. I'll help debug

---

## Performance Notes

- Tests should complete in ~10 seconds
- If tests take >30 seconds, backend might be slow
- If tests timeout, backend might be down

---

## Troubleshooting Checklist

- [ ] Backend is running (`http://localhost:8000/api/nodes/` returns data)
- [ ] Frontend is running (`http://localhost:8080` loads)
- [ ] Browser console is open (F12)
- [ ] Test script is copied correctly
- [ ] No typos in pasted script
- [ ] Waiting for all tests to complete
- [ ] Checking results carefully

---

## Files Reference

- **Test Script**: `FRONTEND_BUTTON_TEST.md`
- **Buttons Reference**: `FRONTEND_BUTTONS_REFERENCE.md`
- **Next Steps**: `NEXT_STEPS.md`
- **API Client**: `frontend/Front UI/src/lib/api/client.ts`
- **Backend Routers**: `backend/app/routers/`

---

## Questions?

If you have questions:
1. Check the error message in the test output
2. Look at the backend logs
3. Verify the endpoint exists
4. Check CORS is enabled
5. Ask me for help with the specific error

Let's get testing! 🚀
