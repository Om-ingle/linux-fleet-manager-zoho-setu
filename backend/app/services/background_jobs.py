"""Daemon scheduler for predictions, carbon snapshots, and self-healing evaluation."""
from __future__ import annotations

import logging
import os
import threading
import time
from datetime import datetime
from typing import Any, Dict, Literal

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import BackgroundJobRun, Node
from app.services import audit as audit_service
from app.services import carbon as carbon_service
from app.services import metrics as metrics_service
from app.services import predictions as pred_service
from app.services import self_healing as heal_service
from app.utils import isoformat

logger = logging.getLogger(__name__)

JobName = Literal["predictions", "carbon", "rules", "all"]
HistoryJobName = Literal["predictions", "carbon", "rules"]


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_bool(name: str, default: bool = True) -> bool:
    return os.getenv(name, "true" if default else "false").lower() in ("1", "true", "yes", "on")


class BackgroundJobScheduler:
    def __init__(self) -> None:
        self.prediction_interval = _env_int("PREDICTION_SCAN_INTERVAL_SECONDS", 300)
        self.carbon_interval = _env_int("CARBON_SNAPSHOT_INTERVAL_SECONDS", 3600)
        self.rule_interval = _env_int("RULE_EVALUATION_INTERVAL_SECONDS", 300)
        self.enabled = _env_bool("BACKGROUND_JOBS_ENABLED", True)
        self.run_on_startup = _env_bool("BACKGROUND_JOBS_RUN_ON_STARTUP", True)
        self.startup_delay = _env_int("BACKGROUND_JOBS_STARTUP_DELAY_SECONDS", 15)

        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._state: Dict[str, Dict[str, Any]] = {
            "predictions": self._job_state(),
            "carbon": self._job_state(),
            "rules": self._job_state(),
        }

    def _job_state(self) -> Dict[str, Any]:
        return {
            "running": False,
            "lastStartedAt": None,
            "lastFinishedAt": None,
            "lastDurationSeconds": None,
            "lastResult": None,
            "lastError": None,
            "runs": 0,
        }

    def start(self) -> None:
        if not self.enabled:
            logger.info("Background jobs disabled (BACKGROUND_JOBS_ENABLED=false)")
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, name="fleet-background-jobs", daemon=True)
        self._thread.start()
        logger.info(
            "Background jobs started (pred=%ss carbon=%ss rules=%ss)",
            self.prediction_interval,
            self.carbon_interval,
            self.rule_interval,
        )
        if self.run_on_startup:
            threading.Thread(
                target=self._startup_run,
                name="fleet-jobs-startup",
                daemon=True,
            ).start()

    def _startup_run(self) -> None:
        time.sleep(self.startup_delay)
        if self._stop_event.is_set() or not self.enabled:
            return
        logger.info("Running initial background job cycle (startup)")
        self.run_now("all")

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def status(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "enabled": self.enabled,
                "intervals": {
                    "predictions": self.prediction_interval,
                    "carbon": self.carbon_interval,
                    "rules": self.rule_interval,
                },
                "jobs": self._state,
            }

    def run_now(self, job: JobName = "all") -> Dict[str, Any]:
        if not self.enabled:
            return {"error": "Background jobs are disabled"}
        if job == "all":
            return {
                "predictions": self._run_job("predictions", triggered_by="manual"),
                "carbon": self._run_job("carbon", triggered_by="manual"),
                "rules": self._run_job("rules", triggered_by="manual"),
            }
        return {job: self._run_job(job, triggered_by="manual")}

    def _set_state(self, job: str, **kwargs: Any) -> None:
        with self._lock:
            self._state[job].update(kwargs)

    def _loop(self) -> None:
        next_run = {
            "predictions": time.monotonic() + self.prediction_interval,
            "carbon": time.monotonic() + self.carbon_interval,
            "rules": time.monotonic() + self.rule_interval,
        }
        intervals = {
            "predictions": self.prediction_interval,
            "carbon": self.carbon_interval,
            "rules": self.rule_interval,
        }

        while not self._stop_event.is_set():
            if not self.enabled:
                self._stop_event.wait(1.0)
                continue
            now = time.monotonic()
            for job, due_at in next_run.items():
                if now >= due_at:
                    self._run_job(job, triggered_by="scheduler")
                    next_run[job] = time.monotonic() + intervals[job]
            self._stop_event.wait(1.0)

    def _create_history(self, db: Session, job: HistoryJobName, triggered_by: str) -> BackgroundJobRun:
        row = BackgroundJobRun(
            job_name=job,
            status="running",
            triggered_by=triggered_by,
            started_at=datetime.utcnow(),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    def _finish_history(
        self,
        db: Session,
        run_id: int,
        *,
        status: str,
        duration_seconds: float,
        result: Dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        row = db.query(BackgroundJobRun).filter(BackgroundJobRun.id == run_id).first()
        if not row:
            return
        row.status = status
        row.finished_at = datetime.utcnow()
        row.duration_seconds = duration_seconds
        row.result = result
        row.error = error
        db.commit()

    def _run_job(self, job: HistoryJobName, triggered_by: str = "scheduler") -> Dict[str, Any]:
        started = datetime.utcnow()
        self._set_state(job, running=True, lastStartedAt=isoformat(started), lastError=None)
        db = SessionLocal()
        history_row = None
        try:
            history_row = self._create_history(db, job, triggered_by)
            if job == "predictions":
                result = self._run_predictions(db)
            elif job == "carbon":
                result = self._run_carbon(db)
            else:
                result = self._run_rules(db)

            finished = datetime.utcnow()
            duration = round((finished - started).total_seconds(), 3)
            self._finish_history(db, history_row.id, status="success", duration_seconds=duration, result=result)
            with self._lock:
                runs = self._state[job]["runs"] + 1
            self._set_state(
                job,
                running=False,
                lastFinishedAt=isoformat(finished),
                lastDurationSeconds=duration,
                lastResult=result,
                runs=runs,
            )
            result_with_id = dict(result)
            result_with_id["runId"] = history_row.id
            result_with_id["triggeredBy"] = triggered_by
            logger.info("Background job %s finished in %ss: %s", job, duration, result)
            return result_with_id
        except Exception as exc:
            finished = datetime.utcnow()
            logger.exception("Background job %s failed", job)
            duration = round((finished - started).total_seconds(), 3)
            try:
                if history_row is not None:
                    self._finish_history(
                        db, history_row.id, status="failed", duration_seconds=duration, error=str(exc)
                    )
            except Exception:
                logger.exception("Failed to persist background job failure for %s", job)
            with self._lock:
                runs = self._state[job]["runs"] + 1
            self._set_state(
                job,
                running=False,
                lastFinishedAt=isoformat(finished),
                lastDurationSeconds=duration,
                lastError=str(exc),
                runs=runs,
            )
            return {"error": str(exc)}
        finally:
            db.close()

    def _run_predictions(self, db: Session) -> Dict[str, Any]:
        result = pred_service.scan_fleet(db)
        if result.get("newPredictions", 0) > 0:
            audit_service.log_event(
                db,
                "system",
                "background-jobs",
                (
                    f"Prediction scan: {result['newPredictions']} new prediction(s) "
                    f"({result['scanned']} scanned, {result['skipped']} skipped)."
                ),
                status="ok",
            )
        return result

    def _run_carbon(self, db: Session) -> Dict[str, Any]:
        nodes = db.query(Node).all()
        processed = 0
        skipped = 0
        total_kg = 0.0
        for node in nodes:
            if node.status == "offline":
                skipped += 1
                continue
            metrics = metrics_service.get_node_metrics(node)
            if not metrics["up"]:
                skipped += 1
                continue
            row = carbon_service.record_node_carbon(db, node, metrics["cpu"], metrics["memory"])
            processed += 1
            total_kg += row.kg_co2
        result = {
            "nodes": len(nodes),
            "processed": processed,
            "skipped": skipped,
            "kgCo2": round(total_kg, 3),
        }
        if processed > 0:
            audit_service.log_event(
                db,
                "system",
                "background-jobs",
                f"Carbon snapshot: {processed} node(s), {result['kgCo2']} kg CO₂.",
                status="ok",
            )
        return result

    def _run_rules(self, db: Session) -> Dict[str, Any]:
        nodes = db.query(Node).all()
        triggered = heal_service.evaluate_rules(db, nodes, queue_playbooks=True)
        result = {"nodes": len(nodes), "triggered": triggered}
        if triggered > 0:
            audit_service.log_event(
                db,
                "system",
                "background-jobs",
                f"Rule evaluation: {triggered} trigger(s), playbooks queued where configured.",
                status="ok",
            )
        return result


def list_background_job_runs(limit: int = 50, job_name: HistoryJobName | None = None) -> list[BackgroundJobRun]:
    db = SessionLocal()
    try:
        q = db.query(BackgroundJobRun)
        if job_name:
            q = q.filter(BackgroundJobRun.job_name == job_name)
        return q.order_by(BackgroundJobRun.created_at.desc()).limit(limit).all()
    finally:
        db.close()


scheduler = BackgroundJobScheduler()


def start_background_jobs() -> None:
    scheduler.start()


def stop_background_jobs() -> None:
    scheduler.stop()


def get_background_job_status() -> Dict[str, Any]:
    return scheduler.status()


def run_background_job(job: JobName = "all") -> Dict[str, Any]:
    return scheduler.run_now(job)


def background_jobs_enabled() -> bool:
    return scheduler.enabled
