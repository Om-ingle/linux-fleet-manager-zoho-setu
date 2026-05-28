# Frontend Buttons Reference

Quick guide to all interactive buttons in the frontend and what they do.

---

## 📊 Dashboard Page (`/`)

### Buttons
- **Refresh** - Manually refresh all data
- **Settings** - Open settings modal

### Data Loaded
- Fleet overview (nodes count, status)
- Recent activity feed
- Quick stats (CPU, memory, disk usage)

---

## 🖥️ Nodes Page (`/nodes`)

### Buttons
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Restart** | Restart a node | `POST /nodes/{id}/restart` | Node status changes to "active" |
| **SSH Terminal** | Open SSH connection | N/A (frontend only) | Opens terminal in new window |
| **Delete** | Remove node from fleet | `DELETE /nodes/{id}` | Node removed from list |
| **Add Node** | Add new node | `POST /nodes/` | New node appears in list |
| **Refresh** | Reload nodes list | `GET /nodes/` | Updates node list |

### Data Loaded
- List of all nodes with status (active/offline/maintenance)
- CPU, memory, disk usage per node
- Last seen timestamp
- Region and role

---

## 🔮 Predictions Page (`/predictions`)

### Buttons
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Auto-heal** | Trigger auto-remediation | `POST /predictions/{id}/auto-heal` | Prediction marked as "healing" |
| **Dismiss** | Dismiss prediction | `POST /predictions/{id}/dismiss` | Prediction removed from list |
| **Refresh** | Reload predictions | `GET /predictions/` | Updates prediction list |
| **Filter** | Filter by severity | `GET /predictions/?severity=...` | Shows only selected severity |

### Data Loaded
- List of predicted failures
- Severity (critical, warning, info)
- Confidence score (0-100%)
- Affected node
- Prediction reason

---

## 🌍 Carbon Page (`/carbon`)

### Buttons
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Export** | Download carbon report | `GET /carbon/export?range=7d` | Downloads CSV/PDF |
| **Refresh** | Reload carbon data | `GET /carbon/summary` | Updates carbon stats |
| **Time Range** | Change chart range | `GET /carbon/summary` | Updates chart data |

### Data Loaded
- Today's CO₂ emissions (kg)
- Yesterday's CO₂ emissions
- Grid intensity (g CO₂/kWh)
- Region
- Carbon trend chart (7d, 30d, 90d)
- Per-node carbon breakdown

---

## ⚙️ Automation Page (`/automation`)

### Buttons

#### Playbooks Section
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Run** | Execute playbook on nodes | `POST /playbooks/{id}/run` | Playbook queued, run ID returned |
| **Select Nodes** | Choose target nodes | N/A (frontend) | Nodes selected for playbook |
| **View History** | Show playbook runs | `GET /nodes/{id}/runs` | Shows run history |

#### Self-Healing Rules Section
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Toggle** | Enable/disable rule | `PATCH /automation/rules/{id}` | Rule enabled/disabled |
| **Add Rule** | Create new rule | `POST /automation/rules/` | New rule appears in list |
| **Edit** | Modify rule | `PATCH /automation/rules/{id}` | Rule updated |
| **Delete** | Remove rule | `DELETE /automation/rules/{id}` | Rule removed from list |

### Data Loaded
- List of available playbooks (restart_nginx, clear_logs, etc.)
- List of self-healing rules
- Rule conditions and actions
- Rule execution history

---

## 📈 Metrics Page (`/metrics`)

### Buttons
- **Grafana Link** - Opens Grafana dashboard
- **Refresh** - Reload metrics
- **Time Range** - Change chart range

### Data Loaded
- Embedded Grafana dashboard
- Node metrics (CPU, memory, disk, network)
- Fleet-wide metrics

---

## 🤖 Jobs Page (`/jobs`)

### Buttons
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Run All** | Trigger all background jobs | `POST /automation/jobs/run?job=all` | All jobs start running |
| **Run Predictions** | Trigger prediction scan | `POST /automation/jobs/run?job=predictions` | Prediction job starts |
| **Run Carbon** | Trigger carbon calculation | `POST /automation/jobs/run?job=carbon` | Carbon job starts |
| **Run Rules** | Trigger rule evaluation | `POST /automation/jobs/run?job=rules` | Rules job starts |
| **Refresh** | Reload job status | `GET /automation/jobs/status` | Updates job status |

### Data Loaded
- Job status (running, idle, error)
- Last run time and duration
- Last result/error message
- Job history (last 25 runs)
- Job configuration (intervals)

---

## 💡 Demand Response Page (`/demand-response`)

### Buttons
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Accept** | Accept suggestion | `POST /demand/suggestions/{id}/accept` | Suggestion marked as accepted |
| **Dismiss** | Reject suggestion | `POST /demand/suggestions/{id}/dismiss` | Suggestion marked as dismissed |
| **Schedule** | Schedule for later | `POST /demand/suggestions/{id}/schedule` | Suggestion scheduled for 24h later |
| **Refresh** | Reload suggestions | `GET /demand/suggestions` | Updates suggestion list |

### Data Loaded
- List of demand response suggestions
- Suggested action (reduce load, shift workload, etc.)
- Estimated cost/carbon savings
- Urgency level
- Acceptance status

---

## ⚡ Settings Page (`/settings`)

### Buttons
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Save** | Save settings | `PATCH /settings/` | Settings updated |
| **Reset** | Reset to defaults | N/A | Settings reset |
| **Test Connection** | Test backend connection | `GET /health` | Shows connection status |

### Data Loaded
- API base URL
- Prometheus URL
- Grafana URL
- Refresh interval
- Theme (light/dark/auto)
- Background job intervals

---

## 📋 Audit Log Page (`/audit`)

### Buttons
| Button | Action | API Endpoint | Expected Result |
|--------|--------|--------------|-----------------|
| **Refresh** | Reload audit log | `GET /audit/?limit=50` | Updates audit events |
| **Filter** | Filter by action type | `GET /audit/?action=...` | Shows filtered events |
| **Export** | Download audit log | `GET /audit/export` | Downloads CSV |

### Data Loaded
- List of all actions (node restart, playbook run, rule change, etc.)
- Timestamp
- User who performed action
- Action details
- Result (success/failure)

---

## 🎨 Theme Toggle

### Button
- **Theme Toggle** (top-right corner) - Switch between light/dark/auto mode

---

## Summary Table

| Page | Total Buttons | Critical Buttons | API Calls |
|------|---------------|------------------|-----------|
| Dashboard | 2 | 0 | 1 (GET nodes) |
| Nodes | 5 | 2 (Restart, Delete) | 3 |
| Predictions | 4 | 2 (Auto-heal, Dismiss) | 2 |
| Carbon | 3 | 1 (Export) | 1 |
| Automation | 8 | 4 (Run, Toggle, Add, Delete) | 3 |
| Metrics | 3 | 1 (Grafana Link) | 1 |
| Jobs | 5 | 4 (Run All, Run X) | 3 |
| Demand Response | 4 | 3 (Accept, Dismiss, Schedule) | 2 |
| Settings | 3 | 1 (Save) | 1 |
| Audit | 3 | 1 (Export) | 1 |
| **TOTAL** | **40+** | **19** | **18** |

---

## Testing Priority

### High Priority (Test First)
1. ✅ Nodes → Restart button
2. ✅ Predictions → Auto-heal button
3. ✅ Jobs → Run All button
4. ✅ Automation → Run Playbook button
5. ✅ Automation → Toggle Rule button

### Medium Priority (Test Second)
6. ✅ Predictions → Dismiss button
7. ✅ Demand Response → Accept button
8. ✅ Nodes → Delete button
9. ✅ Automation → Add Rule button

### Low Priority (Test Last)
10. ✅ Carbon → Export button
11. ✅ Audit → Export button
12. ✅ Settings → Save button

---

## Notes

- All buttons should show a loading state while the API call is in progress
- All buttons should show a success/error toast notification after completion
- All buttons should be disabled while loading
- All buttons should have a tooltip on hover explaining what they do
- All buttons should be keyboard accessible (Tab, Enter)

