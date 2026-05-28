import os
import json
import tempfile
import subprocess
from typing import List, Dict, Any

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# Repository root (one level above backend). Prefer infra/ansible there.
REPO_ROOT = os.path.abspath(os.path.join(ROOT, ".."))
# Path where playbooks live. If infra/ansible exists at repo root, use it;
# otherwise fall back to backend/ansible for backwards compatibility.
ANSIBLE_ROOT = os.path.join(REPO_ROOT, "infra", "ansible")
if not os.path.exists(ANSIBLE_ROOT):
    ANSIBLE_ROOT = os.path.join(ROOT, "ansible")


def _write_inventory(hosts: List[str]) -> str:
    fd, path = tempfile.mkstemp(prefix="inventory_", suffix=".ini")
    with os.fdopen(fd, "w") as f:
        f.write("[targets]\n")
        for h in hosts:
            f.write(f"{h}\n")
    return path


def is_ansible_available() -> bool:
    try:
        subprocess.run(["ansible-playbook", "--version"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def run_playbook(playbook_path: str, hosts: List[str], extra_vars: Dict[str, Any] = None, timeout: int = 120) -> Dict[str, Any]:
    """Run an ansible-playbook against the provided hosts.

    Returns a dict with `rc`, `stdout`, `stderr`.
    """
    if extra_vars is None:
        extra_vars = {}

    if not os.path.exists(playbook_path):
        return {"rc": 1, "error": f"playbook not found: {playbook_path}"}

    if not is_ansible_available():
        return {"rc": 1, "error": "ansible-playbook not found on PATH"}

    inv_path = _write_inventory(hosts)
    try:
        cmd = ["ansible-playbook", "-i", inv_path, playbook_path]
        if extra_vars:
            cmd += ["--extra-vars", json.dumps(extra_vars)]

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {"rc": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
    except subprocess.TimeoutExpired:
        return {"rc": 124, "error": "playbook run timed out"}
    except Exception as e:
        return {"rc": 1, "error": str(e)}
    finally:
        try:
            os.remove(inv_path)
        except Exception:
            pass
