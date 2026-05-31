# Frontend Button Test Script

This script tests all the interactive buttons in the frontend to verify they're properly connected to the backend API.

## How to Use

1. Open the frontend at `http://localhost:8080`
2. Open the browser console (F12 or Cmd+Option+I)
3. Copy and paste the entire script below into the console
4. Press Enter and watch the results

## Test Script

```javascript
// Frontend Button Test Suite
// Tests all interactive buttons against the backend API

const API_BASE = 'http://localhost:8000/api';
const results = [];

async function test(name, fn) {
  try {
    console.log(`\n🧪 Testing: ${name}...`);
    const result = await fn();
    console.log(`✅ PASS: ${name}`, result);
    results.push({ name, status: 'PASS', result });
    return true;
  } catch (e) {
    console.error(`❌ FAIL: ${name}`, e.message);
    results.push({ name, status: 'FAIL', error: e.message });
    return false;
  }
}

async function runTests() {
  console.log('🚀 Starting Frontend Button Tests...\n');

  // Test 1: Get Nodes (Dashboard loads this)
  await test('GET /nodes/ - Load nodes list', async () => {
    const res = await fetch(`${API_BASE}/nodes/`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('Expected array');
    if (data.length === 0) throw new Error('No nodes found');
    return `${data.length} nodes loaded`;
  });

  // Test 2: Get Predictions (Predictions page)
  await test('GET /predictions/ - Load predictions', async () => {
    const res = await fetch(`${API_BASE}/predictions/`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('Expected array');
    return `${data.length} predictions loaded`;
  });

  // Test 3: Get Carbon Summary (Carbon page)
  await test('GET /carbon/summary - Load carbon data', async () => {
    const res = await fetch(`${API_BASE}/carbon/summary`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!data.todayKg) throw new Error('Missing carbon data');
    return `Carbon: ${data.todayKg}kg today`;
  });

  // Test 4: Get Rules (Automation page)
  await test('GET /automation/rules/ - Load self-heal rules', async () => {
    const res = await fetch(`${API_BASE}/automation/rules/`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('Expected array');
    return `${data.length} rules loaded`;
  });

  // Test 5: Get Playbooks (Automation page)
  await test('GET /playbooks/ - Load playbooks', async () => {
    const res = await fetch(`${API_BASE}/playbooks/`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('Expected array');
    if (data.length === 0) throw new Error('No playbooks found');
    return `${data.length} playbooks available`;
  });

  // Test 6: Get Audit Log (Audit page)
  await test('GET /audit/ - Load audit log', async () => {
    const res = await fetch(`${API_BASE}/audit/?limit=50`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('Expected array');
    return `${data.length} audit events loaded`;
  });

  // Test 7: Get Demand Suggestions (Demand Response page)
  await test('GET /demand/suggestions - Load demand suggestions', async () => {
    const res = await fetch(`${API_BASE}/demand/suggestions`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!Array.isArray(data)) throw new Error('Expected array');
    return `${data.length} demand suggestions loaded`;
  });

  // Test 8: Get Background Jobs Status (Jobs page)
  await test('GET /automation/jobs/status - Load job status', async () => {
    const res = await fetch(`${API_BASE}/automation/jobs/status`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!data.jobs) throw new Error('Missing jobs data');
    return `Jobs status loaded`;
  });

  // Test 9: Get Background Jobs History (Jobs page)
  await test('GET /automation/jobs/history - Load job history', async () => {
    const res = await fetch(`${API_BASE}/automation/jobs/history?limit=25`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!data.runs) throw new Error('Missing runs data');
    return `${data.runs.length} job runs in history`;
  });

  // Test 10: Run Background Jobs (Jobs page - "Run All" button)
  await test('POST /automation/jobs/run - Trigger background jobs', async () => {
    const res = await fetch(`${API_BASE}/automation/jobs/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ job: 'all' }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return `Jobs triggered: ${JSON.stringify(data).substring(0, 50)}...`;
  });

  // Test 11: Restart Node (Nodes page - "Restart" button)
  await test('POST /nodes/{id}/restart - Restart a node', async () => {
    // First get a node
    const nodesRes = await fetch(`${API_BASE}/nodes/`);
    const nodes = await nodesRes.json();
    if (nodes.length === 0) throw new Error('No nodes to restart');
    const nodeId = nodes[0].id;
    
    const res = await fetch(`${API_BASE}/nodes/${nodeId}/restart`, {
      method: 'POST',
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return `Node ${nodeId} restart initiated`;
  });

  // Test 12: Run Playbook (Automation page - "Run" button on playbook)
  await test('POST /playbooks/{id}/run - Run a playbook', async () => {
    // Get playbooks and nodes
    const pbRes = await fetch(`${API_BASE}/playbooks/`);
    const playbooks = await pbRes.json();
    if (playbooks.length === 0) throw new Error('No playbooks found');
    
    const nodesRes = await fetch(`${API_BASE}/nodes/`);
    const nodes = await nodesRes.json();
    if (nodes.length === 0) throw new Error('No nodes found');
    
    const playbookId = playbooks[0].id;
    const nodeIds = [nodes[0].id];
    
    const res = await fetch(`${API_BASE}/playbooks/${playbookId}/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nodeIds }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return `Playbook ${playbookId} queued on ${nodeIds.length} node(s)`;
  });

  // Test 13: Toggle Rule (Automation page - toggle switch on rule)
  await test('PATCH /automation/rules/{id} - Toggle rule enabled', async () => {
    const res = await fetch(`${API_BASE}/automation/rules/`);
    const rules = await res.json();
    if (rules.length === 0) throw new Error('No rules found');
    
    const rule = rules[0];
    const patchRes = await fetch(`${API_BASE}/automation/rules/${rule.id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: !rule.enabled }),
    });
    if (!patchRes.ok) throw new Error(`HTTP ${patchRes.status}`);
    const updated = await patchRes.json();
    return `Rule ${rule.id} toggled to enabled=${updated.enabled}`;
  });

  // Test 14: Auto-heal Prediction (Predictions page - "Auto-heal" button)
  await test('POST /predictions/{id}/auto-heal - Auto-heal a prediction', async () => {
    const res = await fetch(`${API_BASE}/predictions/`);
    const predictions = await res.json();
    if (predictions.length === 0) throw new Error('No predictions found');
    
    const pred = predictions[0];
    const healRes = await fetch(`${API_BASE}/predictions/${pred.id}/auto-heal`, {
      method: 'POST',
    });
    if (!healRes.ok) throw new Error(`HTTP ${healRes.status}`);
    const data = await healRes.json();
    return `Prediction ${pred.id} auto-heal triggered`;
  });

  // Test 15: Dismiss Prediction (Predictions page - "Dismiss" button)
  await test('POST /predictions/{id}/dismiss - Dismiss a prediction', async () => {
    const res = await fetch(`${API_BASE}/predictions/`);
    const predictions = await res.json();
    if (predictions.length === 0) throw new Error('No predictions found');
    
    const pred = predictions[0];
    const dismissRes = await fetch(`${API_BASE}/predictions/${pred.id}/dismiss`, {
      method: 'POST',
    });
    if (!dismissRes.ok) throw new Error(`HTTP ${dismissRes.status}`);
    const data = await dismissRes.json();
    return `Prediction ${pred.id} dismissed`;
  });

  // Test 16: Update Demand Suggestion (Demand Response page - accept/dismiss buttons)
  await test('POST /demand/suggestions/{id}/accept - Accept demand suggestion', async () => {
    const res = await fetch(`${API_BASE}/demand/suggestions`);
    const suggestions = await res.json();
    if (suggestions.length === 0) throw new Error('No demand suggestions found');
    
    const sugg = suggestions[0];
    const acceptRes = await fetch(`${API_BASE}/demand/suggestions/${sugg.id}/accept`, {
      method: 'POST',
    });
    if (!acceptRes.ok) throw new Error(`HTTP ${acceptRes.status}`);
    return `Demand suggestion ${sugg.id} accepted`;
  });

  // Print Summary
  console.log('\n\n📊 TEST SUMMARY\n' + '='.repeat(50));
  const passed = results.filter(r => r.status === 'PASS').length;
  const failed = results.filter(r => r.status === 'FAIL').length;
  console.log(`✅ Passed: ${passed}/${results.length}`);
  console.log(`❌ Failed: ${failed}/${results.length}`);
  
  if (failed > 0) {
    console.log('\n❌ Failed Tests:');
    results.filter(r => r.status === 'FAIL').forEach(r => {
      console.log(`  - ${r.name}: ${r.error}`);
    });
  }
  
  console.log('\n' + '='.repeat(50));
  console.log('📋 Full Results:', results);
  
  return { passed, failed, total: results.length };
}

// Run all tests
runTests().then(summary => {
  console.log(`\n🎉 Test run complete! ${summary.passed}/${summary.total} tests passed.`);
});
```

## What Each Test Does

| # | Test | Button Location | Expected Result |
|---|------|-----------------|-----------------|
| 1 | GET /nodes/ | Dashboard loads | Shows 9 nodes |
| 2 | GET /predictions/ | Predictions page | Shows predictions list |
| 3 | GET /carbon/summary | Carbon page | Shows carbon data |
| 4 | GET /automation/rules/ | Automation page | Shows rules list |
| 5 | GET /playbooks/ | Automation page | Shows 4 playbooks |
| 6 | GET /audit/ | Audit log | Shows audit events |
| 7 | GET /demand/suggestions | Demand Response page | Shows suggestions |
| 8 | GET /automation/jobs/status | Jobs page | Shows job status |
| 9 | GET /automation/jobs/history | Jobs page | Shows job history |
| 10 | POST /automation/jobs/run | Jobs page "Run All" button | Triggers all jobs |
| 11 | POST /nodes/{id}/restart | Nodes page "Restart" button | Restarts a node |
| 12 | POST /playbooks/{id}/run | Automation page "Run" button | Runs a playbook |
| 13 | PATCH /automation/rules/{id} | Automation page toggle | Toggles rule enabled |
| 14 | POST /predictions/{id}/auto-heal | Predictions "Auto-heal" button | Triggers auto-heal |
| 15 | POST /predictions/{id}/dismiss | Predictions "Dismiss" button | Dismisses prediction |
| 16 | POST /demand/suggestions/{id}/accept | Demand Response "Accept" button | Accepts suggestion |

## Expected Output

If all tests pass, you should see:
```
✅ Passed: 16/16
❌ Failed: 0/16
```

If any tests fail, the error message will tell you which endpoint is not working.

## Troubleshooting

- **CORS errors**: Make sure backend is running at `http://localhost:8000`
- **404 errors**: Check that the endpoint exists in the backend
- **No data errors**: Make sure the backend has seed data (nodes, predictions, etc.)
- **Connection refused**: Backend is not running - start it with `python -m app.main`

## Next Steps After Testing

1. **If all tests pass**: Move to Step 2 - Prediction Logic Hardening
2. **If some tests fail**: 
   - Note which endpoints fail
   - Check backend logs for errors
   - Verify the endpoint exists in the backend router
   - Check CORS configuration

