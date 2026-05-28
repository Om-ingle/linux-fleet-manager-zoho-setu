"""Prometheus scrape config management (shared volume + lifecycle reload)."""
import logging
import os
from typing import Iterable, List, Optional, Tuple

import requests
import yaml

logger = logging.getLogger(__name__)

NODE_JOB = "node"
DEFAULT_PORT = 9100
STATIC_TARGETS = [
    t.strip()
    for t in os.getenv("PROMETHEUS_STATIC_TARGETS", "test-node-1:9100").split(",")
    if t.strip()
]


def _get_config_path() -> str:
    """Resolve prometheus.yml — same file Prometheus and backend mount in Docker."""
    env_path = os.getenv("PROMETHEUS_CONFIG_PATH")
    if env_path and os.path.isfile(env_path):
        return env_path

    candidates = []
    here = os.path.dirname(__file__)
    # backend/app/services -> backend/
    candidates.append(os.path.join(here, "..", "..", "prometheus", "prometheus.yml"))
    # project root
    candidates.append(
        os.path.join(here, "..", "..", "..", "prometheus", "prometheus.yml")
    )
    candidates.append("/app/prometheus/prometheus.yml")

    for path in candidates:
        normalized = os.path.normpath(path)
        if os.path.isfile(normalized):
            return normalized

    return os.path.normpath(candidates[-1])


def scrape_target(hostname: str, ip_address: str, port: int = DEFAULT_PORT) -> str:
    """Target Prometheus uses — must resolve from the Prometheus container network."""
    host = (ip_address or hostname or "").strip()
    if not host:
        raise ValueError("hostname or ip required for Prometheus target")
    if ":" in host and not host.startswith("["):
        return host
    return f"{host}:{port}"


def read_prometheus_config() -> dict:
    config_path = _get_config_path()
    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    logger.debug("Read Prometheus config from %s", config_path)
    return data


def write_prometheus_config(config: dict) -> str:
    config_path = _get_config_path()
    if not os.access(os.path.dirname(config_path) or ".", os.W_OK):
        raise PermissionError(f"Prometheus config not writable: {config_path}")
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)
    logger.info("Wrote Prometheus config (%s)", config_path)
    return config_path


def _reload_urls() -> List[str]:
    urls: List[str] = []
    explicit = os.getenv("PROMETHEUS_RELOAD_URL", "").strip()
    if explicit:
        urls.append(explicit)
    base = os.getenv("PROMETHEUS_URL", "http://prometheus:9090").rstrip("/")
    urls.append(f"{base}/-/reload")
    urls.extend(
        [
            "http://prometheus:9090/-/reload",
            "http://localhost:9090/-/reload",
            "http://127.0.0.1:9090/-/reload",
        ]
    )
    seen = set()
    out = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def reload_prometheus() -> Tuple[bool, str]:
    """POST to Prometheus lifecycle API (requires --web.enable-lifecycle)."""
    errors = []
    for url in _reload_urls():
        try:
            resp = requests.post(url, timeout=5)
            if resp.status_code == 200:
                logger.info("Prometheus reloaded via %s", url)
                return True, url
            errors.append(f"{url}: HTTP {resp.status_code}")
        except requests.RequestException as exc:
            errors.append(f"{url}: {exc}")
    msg = "; ".join(errors)
    logger.warning("Prometheus reload failed: %s", msg)
    return False, msg


def _find_node_job(config: dict) -> Optional[dict]:
    for job in config.get("scrape_configs") or []:
        if job.get("job_name") == NODE_JOB:
            return job
    return None


def _get_targets(config: dict) -> List[str]:
    job = _find_node_job(config)
    if not job:
        return []
    static = job.get("static_configs") or [{}]
    return list(static[0].get("targets") or [])


def _set_targets(config: dict, targets: Iterable[str]) -> None:
    unique = sorted(set(targets))
    job = _find_node_job(config)
    if job is None:
        config.setdefault("scrape_configs", []).append(
            {
                "job_name": NODE_JOB,
                "static_configs": [{"targets": unique}],
            }
        )
        return
    static = job.setdefault("static_configs", [{}])
    if not static:
        static.append({})
    static[0]["targets"] = unique


def sync_prometheus_targets(targets: Iterable[str]) -> Tuple[bool, List[str], str]:
    """Replace node job targets and reload. Returns (ok, targets, reload_message)."""
    config = read_prometheus_config()
    merged = sorted(set(STATIC_TARGETS) | set(targets))
    _set_targets(config, merged)
    write_prometheus_config(config)
    ok, msg = reload_prometheus()
    return ok, merged, msg


def sync_prometheus_from_nodes(nodes) -> Tuple[bool, List[str], str]:
    """Rebuild scrape targets from DB nodes + static extras."""
    targets = []
    for node in nodes:
        try:
            targets.append(scrape_target(node.hostname, node.ip_address))
        except ValueError:
            logger.warning("Skipping node %s: no scrape address", getattr(node, "id", "?"))
    return sync_prometheus_targets(targets)


def add_node_to_prometheus(hostname: str, ip_address: str, port: int = DEFAULT_PORT) -> Tuple[bool, str]:
    """Add one scrape target (uses ip_address — Docker DNS name or IP)."""
    target = scrape_target(hostname, ip_address, port)
    config = read_prometheus_config()
    current = set(_get_targets(config))
    if target in current:
        logger.debug("Prometheus target already present: %s", target)
        ok, msg = reload_prometheus()
        return ok, msg or "already present"
    current.add(target)
    _set_targets(config, current)
    write_prometheus_config(config)
    ok, msg = reload_prometheus()
    if ok:
        logger.info("Added Prometheus target %s", target)
    return ok, msg


def remove_node_from_prometheus(hostname: str, ip_address: str = "", port: int = DEFAULT_PORT) -> Tuple[bool, str]:
    """Remove scrape target(s) for this node (hostname and ip variants)."""
    to_remove = {
        scrape_target(hostname, ip_address or hostname, port),
        scrape_target(hostname, hostname, port),
    }
    if ip_address:
        to_remove.add(scrape_target(ip_address, ip_address, port))

    config = read_prometheus_config()
    current = set(_get_targets(config))
    before = len(current)
    current -= to_remove
    if len(current) == before:
        logger.debug("No Prometheus targets removed for %s", hostname)
        return True, "not in config"

    _set_targets(config, current)
    write_prometheus_config(config)
    ok, msg = reload_prometheus()
    if ok:
        logger.info("Removed Prometheus targets for %s", hostname)
    return ok, msg
