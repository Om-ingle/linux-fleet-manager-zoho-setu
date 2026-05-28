import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import Base, SessionLocal, engine
from app.migrate import migrate_schema
from app.models import Node
from app.services.background_jobs import start_background_jobs, stop_background_jobs
from app.services.prometheus import sync_prometheus_from_nodes
from app.routers import (
    ansible,
    audit,
    automation,
    carbon,
    demand,
    metrics,
    nodes,
    playbooks,
    predictions,
    settings,
)
from app.seed import seed_if_empty

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    migrate_schema(engine)
    db = SessionLocal()
    try:
        seed_if_empty(db)
        fleet_nodes = db.query(Node).all()
        ok, targets, msg = sync_prometheus_from_nodes(fleet_nodes)
        if ok:
            logger.info("Prometheus synced %d DB target(s) + static: %s", len(targets), targets)
        else:
            logger.warning("Prometheus startup sync failed: %s", msg)
        start_background_jobs()
    finally:
        db.close()
    logger.info("Linux Fleet Manager API started")
    try:
        yield
    finally:
        stop_background_jobs()


app = FastAPI(
    title="Linux Fleet Manager",
    version="2.0.0",
    description="SETU – Linux Fleet Management API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(nodes.router, prefix="/api/nodes", tags=["nodes"])
app.include_router(ansible.router, prefix="/api/ansible", tags=["ansible"])
app.include_router(playbooks.router, prefix="/api/playbooks", tags=["playbooks"])
app.include_router(predictions.router, prefix="/api/predictions", tags=["predictions"])
app.include_router(carbon.router, prefix="/api/carbon", tags=["carbon"])
app.include_router(audit.router, prefix="/api/audit", tags=["audit"])
app.include_router(automation.router, prefix="/api/automation", tags=["automation"])
app.include_router(demand.router, prefix="/api/demand", tags=["demand"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])
app.include_router(settings.router, prefix="/api/settings", tags=["settings"])


@app.get("/")
def root():
    return {"message": "Linux Fleet Manager API", "status": "running", "version": "2.0.0"}


@app.get("/api/health")
def api_health():
    from app.services.background_jobs import get_background_job_status

    jobs = get_background_job_status()
    return {
        "status": "ok",
        "backgroundJobs": {
            "enabled": jobs["enabled"],
            "predictionsLastRun": jobs["jobs"]["predictions"].get("lastFinishedAt"),
            "carbonLastRun": jobs["jobs"]["carbon"].get("lastFinishedAt"),
            "rulesLastRun": jobs["jobs"]["rules"].get("lastFinishedAt"),
        },
    }


@app.get("/health")
def health():
    from app.services.background_jobs import get_background_job_status

    jobs = get_background_job_status()
    return {
        "status": "ok",
        "backgroundJobs": {
            "enabled": jobs["enabled"],
            "predictionsLastRun": jobs["jobs"]["predictions"].get("lastFinishedAt"),
            "carbonLastRun": jobs["jobs"]["carbon"].get("lastFinishedAt"),
            "rulesLastRun": jobs["jobs"]["rules"].get("lastFinishedAt"),
        },
    }
