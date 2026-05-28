"""Application settings stored in SQLite."""
import json
import os

from sqlalchemy.orm import Session

from app.models import AppSettings
from app.schemas import SettingsOut, SettingsPatch

DEFAULTS = {
    "api_base": os.getenv("API_BASE", "http://localhost:8000"),
    "prometheus_url": os.getenv("PROMETHEUS_URL", "http://localhost:9090"),
    "grafana_url": os.getenv("GRAFANA_URL", "http://localhost:3001"),
    "refresh_interval": "5000",
    "theme": "auto",
}


def _get(db: Session, key: str) -> str:
    row = db.query(AppSettings).filter(AppSettings.key == key).first()
    if row:
        return row.value
    return DEFAULTS.get(key, "")


def _set(db: Session, key: str, value: str) -> None:
    row = db.query(AppSettings).filter(AppSettings.key == key).first()
    if row:
        row.value = value
    else:
        db.add(AppSettings(key=key, value=value))
    db.commit()


def get_settings(db: Session) -> SettingsOut:
    return SettingsOut(
        apiBase=_get(db, "api_base"),
        prometheusUrl=_get(db, "prometheus_url"),
        grafanaUrl=_get(db, "grafana_url"),
        refreshInterval=int(_get(db, "refresh_interval") or 5000),
        theme=_get(db, "theme") or "auto",
    )


def patch_settings(db: Session, patch: SettingsPatch) -> SettingsOut:
    if patch.refresh_interval is not None:
        _set(db, "refresh_interval", str(patch.refresh_interval))
    if patch.theme is not None:
        _set(db, "theme", patch.theme)
    return get_settings(db)
