#!/bin/bash
# Launch simulated fleet nodes (node_exporter) and register them with the API + Prometheus.
set -euo pipefail

FLEET_SIZE=${1:-5}
API_BASE=${API_BASE:-http://localhost:8000/api}
NETWORK="${FLEET_NETWORK:-linux-fleet-manager_default}"

echo "Launching $FLEET_SIZE nodes on network: $NETWORK"
echo "API: $API_BASE"

for i in $(seq 1 "$FLEET_SIZE"); do
  NODE_NAME="fleet-node-$i"
  echo "Creating $NODE_NAME..."

  if docker ps -a --format '{{.Names}}' | grep -qx "$NODE_NAME"; then
    echo "  $NODE_NAME already exists, skipping docker run"
  else
    docker run -d \
      --name "$NODE_NAME" \
      --hostname "$NODE_NAME" \
      --network "$NETWORK" \
      prom/node-exporter
  fi

  # Optional CPU load on nodes 3 and 5 for prediction demos
  if [[ "$i" -eq 3 || "$i" -eq 5 ]]; then
    docker exec -d "$NODE_NAME" sh -c "dd if=/dev/zero of=/dev/null 2>/dev/null" || true
  fi

  sleep 1
  echo "  Registering $NODE_NAME with API..."
  curl -sf -X POST "${API_BASE}/nodes/" \
    -H "Content-Type: application/json" \
    -d "{\"hostname\":\"${NODE_NAME}\",\"ip\":\"${NODE_NAME}\",\"sshUser\":\"ops\",\"sshPort\":22,\"role\":\"worker\",\"region\":\"IN-WE\"}" \
    || echo "  WARN: API registration failed (node may already exist)"

done

echo ""
echo "Rebuilding Prometheus targets from database..."
curl -sf -X POST "${API_BASE}/nodes/sync-prometheus" | python3 -m json.tool 2>/dev/null || true

echo ""
echo "Running background jobs (predictions, carbon, rules)..."
curl -sf -X POST "${API_BASE}/automation/jobs/run" \
  -H "Content-Type: application/json" \
  -d '{"job":"all"}' | python3 -m json.tool 2>/dev/null || true

echo ""
echo "Done. Nodes: ${API_BASE}/nodes/"
echo "Prometheus targets: http://localhost:9090/targets"
echo "Background jobs: ${API_BASE}/automation/jobs/status"
