Professional project directory layout
=================================

This repository can follow a standard, professional project layout that groups code, infra, docs, and tooling in a predictable way. Below is a recommended structure and a short description of each top-level folder.

Recommended layout
- README.md: high-level project overview and quickstart
- CONTRIBUTING.md: contribution guidelines and developer workflow
- CHANGELOG.md: release notes
- .gitignore: ignore rules for editor/OS/build artifacts
- docs/: long-form documentation, design notes, runbooks
- backend/: backend application code, Dockerfile, tests
  - app/: Python application package
  - tests/: pytest tests and fixtures
  - requirements.txt / pyproject.toml
- frontend/: frontend app (React/Vite) and build config
- infra/ or deploy/: IaC, Ansible playbooks, Kubernetes manifests, docker-compose
- grafana/: dashboards and provisioning (already present)
- prometheus/: prometheus.yml and alert rules (already present)
- scripts/: helper scripts (dev_setup.sh, launch_fleet.sh)
- .github/: CI workflows, issue/pr templates
- docs/architecture/: architecture diagrams, metrics design
- tools/: dev tools and local utilities

Notes and suggested actions
- Keep existing folders (backend, frontend, grafana, prometheus, scripts) as-is when possible.
- Add `CONTRIBUTING.md` and `CHANGELOG.md` when ready.
- Consider moving Ansible playbooks under `infra/ansible/` or `deploy/ansible/` for clarity.
- Keep provisioning files under `grafana/provisioning` so Grafana can use them directly.

If you'd like, I can:
- Create the `docs/`, `.github/`, and `infra/` folders and add starter files.
Move `backend/ansible` into `infra/ansible` (moved in this change). Code now prefers `infra/ansible`.
