#!/usr/bin/env bash
set -euo pipefail

# Dev setup helper for linux-fleet-manager
# - builds & brings up docker-compose services (prometheus, grafana, backend)
# - ensures test-node-1 node_exporter is running on the compose network
# - triggers Prometheus config reload
# - falls back to starting backend locally if Docker isn't available

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/docker-compose.yml"

echo "Project root: $ROOT_DIR"

has_cmd() { command -v "$1" >/dev/null 2>&1; }

run_compose() {
  if has_cmd docker && docker info >/dev/null 2>&1; then
    if has_cmd docker && docker compose version >/dev/null 2>&1; then
      echo "Using 'docker compose'"
      docker compose -f "$COMPOSE_FILE" up -d --build
    elif has_cmd docker-compose; then
      echo "Using 'docker-compose'"
      docker-compose -f "$COMPOSE_FILE" up -d --build
    else
      echo "Docker Compose plugin not found. Try installing docker compose or docker-compose." >&2
      return 2
    fi
    return 0
  else
    return 1
  fi
}

ensure_exporter() {
  # derive compose default network name: <project>_default
  project_name="$(basename "$ROOT_DIR")"
  network_name="${project_name}_default"

  # check if container exists
  if docker ps -a --format '{{.Names}}' | grep -q '^test-node-1$'; then
    status=$(docker inspect -f '{{.State.Status}}' test-node-1 2>/dev/null || true)
    echo "Found existing container test-node-1 (status: ${status:-unknown})"
    if [ "$status" = "exited" ] || [ "$status" = "created" ]; then
      echo "Starting test-node-1..."
      docker start test-node-1
    fi
    # connect to network if not connected
    if ! docker inspect -f '{{json .NetworkSettings.Networks}}' test-node-1 | grep -q "${network_name}"; then
      echo "Connecting test-node-1 to network $network_name"
      docker network connect "$network_name" test-node-1 || true
    fi
  else
    echo "Creating and running test-node-1 on network $network_name"
    docker run -d --name test-node-1 --hostname test-node-1 --network "$network_name" prom/node-exporter
  fi
}

reload_prometheus() {
  echo "Reloading Prometheus config..."
  if curl -fsS -X POST http://localhost:9090/-/reload; then
    echo "Prometheus reload triggered"
  else
    echo "Could not reach Prometheus reload endpoint (it may not be running in Docker)." >&2
  fi
}

start_backend_local() {
  echo "Starting backend locally with uvicorn (fallback)"
  if [ -f "$ROOT_DIR/venv/bin/activate" ]; then
    # shellcheck source=/dev/null
    source "$ROOT_DIR/venv/bin/activate"
  fi
  cd "$ROOT_DIR/backend"
  # run uvicorn in background and detach
  nohup uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 > /tmp/linux-fleet-backend.log 2>&1 &
  echo "Backend started in background; logs: /tmp/linux-fleet-backend.log"
}

main() {
  echo "Starting dev setup..."

  if run_compose; then
    echo "Docker Compose started services"
    # give containers a moment to come up
    sleep 2
    ensure_exporter
    sleep 1
    reload_prometheus || true
    echo "You can check Prometheus targets at http://localhost:9090/targets"
  else
    echo "Docker not available or failed to start compose — falling back to local backend start"
    start_backend_local
  fi

  echo "Done. Backend health:"
  curl -fsS http://localhost:8000/health || echo "backend health check failed"
  echo
  echo "Prometheus targets (short):"
  curl -fsS http://localhost:9090/api/v1/targets | jq '.data.activeTargets[] | {scrapeUrl,labels,state,lastScrapeDurationSeconds}' 2>/dev/null || true
}

main "$@"
