import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

PROJECT_ROOT = Path(__file__).resolve().parent
BACKEND_ROOT = PROJECT_ROOT / "sentinel-backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_ROOT / ".env")

from agent.decision_engine import evaluate_recommendation
from agent.orchestrator import investigate_incident
from agent.tools import check_target_health, get_recent_logs
from database import (
    get_incident,
    get_incident_investigations,
    get_open_incident,
    get_recent_incidents,
    get_recent_investigations,
    get_recent_metrics,
    resolve_incident,
    save_incident,
    save_investigation,
    save_metrics,
    update_incident,
)
from detection import CPU_CRITICAL, CPU_WARNING, LATENCY_CRITICAL, LATENCY_WARNING, detect_incident
from monitoring import collect_metrics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sentinel")

latest_metrics = {"status": "starting"}
active_incident = None


async def sync_incident(metrics: dict):
    global active_incident

    detected = detect_incident(metrics)
    if detected is None:
        if active_incident:
            await asyncio.to_thread(resolve_incident, active_incident["id"])
            logger.info("Resolved incident %s", active_incident["id"])
            active_incident = None
        return

    if active_incident is None:
        active_incident = await asyncio.to_thread(
            get_open_incident,
            "target-app",
        )

    if active_incident is None:
        active_incident = await asyncio.to_thread(save_incident, detected)
        if active_incident:
            logger.warning(
                "Opened %s incident %s",
                detected["severity"],
                active_incident["id"],
            )
        return

    changes = {
        "severity": detected["severity"],
        "description": detected["description"],
    }
    if any(active_incident.get(key) != value for key, value in changes.items()):
        await asyncio.to_thread(update_incident, active_incident["id"], changes)
        active_incident.update(changes)


async def monitoring_loop():
    global latest_metrics, active_incident

    try:
        active_incident = await asyncio.to_thread(
            get_open_incident,
            "target-app",
        )
    except Exception:
        logger.exception("Could not load active incidents")

    while True:
        try:
            data = await collect_metrics()
            data["collected_at"] = datetime.now(timezone.utc).isoformat()
            latest_metrics = data

            try:
                await asyncio.to_thread(save_metrics, data)
            except Exception:
                logger.exception("Could not save metrics")

            try:
                await sync_incident(data)
            except Exception:
                logger.exception("Could not update incident state")
        except Exception:
            logger.exception("Monitoring collection failed")

        await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(monitoring_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="Project Sentinel", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Project Sentinel is running",
        "endpoints": [
            "/status",
            "/services",
            "/metrics",
            "/logs",
            "/incidents",
            "/audit",
            "/recovery",
            "/settings",
        ],
    }


@app.get("/status")
def get_status():
    return latest_metrics


@app.get("/services")
async def services():
    health = await run_in_threadpool(check_target_health)
    return [{
        "service_name": "target-app",
        "status": "healthy" if health.get("is_healthy") else "unhealthy",
        "checked_at": latest_metrics.get("collected_at"),
        "health": health,
        "metrics": latest_metrics,
    }]


@app.get("/metrics")
async def metrics(limit: int = Query(default=100, ge=1, le=500)):
    return await run_in_threadpool(get_recent_metrics, limit)


@app.get("/logs")
async def logs(limit: int = Query(default=50, ge=1, le=100)):
    return await run_in_threadpool(get_recent_logs, limit)


@app.get("/incidents")
async def incidents(limit: int = Query(default=100, ge=1, le=500)):
    return await run_in_threadpool(get_recent_incidents, limit)


@app.get("/audit")
async def audit(limit: int = Query(default=100, ge=1, le=500)):
    incident_rows, investigation_rows = await asyncio.gather(
        run_in_threadpool(get_recent_incidents, limit),
        run_in_threadpool(get_recent_investigations, limit),
    )
    events = []
    for incident in incident_rows:
        events.append({
            "id": f"incident-{incident['id']}",
            "event_type": f"incident_{incident.get('status', 'opened')}",
            "occurred_at": incident.get("resolved_at") or incident.get("created_at"),
            "description": incident.get("description"),
            "service_name": incident.get("service_name"),
            "severity": incident.get("severity"),
            "incident_id": incident["id"],
        })
    for investigation in investigation_rows:
        events.append({
            "id": f"investigation-{investigation['id']}",
            "event_type": "investigation_completed",
            "occurred_at": investigation.get("created_at"),
            "description": investigation.get("summary"),
            "service_name": "target-app",
            "incident_id": investigation.get("incident_id"),
            "model_used": investigation.get("model_used"),
        })
    events.sort(key=lambda event: event.get("occurred_at") or "", reverse=True)
    return events[:limit]


@app.get("/recovery")
async def recovery(limit: int = Query(default=100, ge=1, le=500)):
    investigations = await run_in_threadpool(get_recent_investigations, limit)
    actions = []
    for investigation in investigations:
        report = investigation.get("report") or {}
        recommendation = report.get("recommended_action") or {}
        if not recommendation:
            continue
        actions.append({
            "id": investigation["id"],
            "incident_id": investigation.get("incident_id"),
            "created_at": investigation.get("created_at"),
            "summary": investigation.get("summary"),
            "recommended_action": recommendation,
            "decision": report.get("decision") or evaluate_recommendation(report),
            "execution_status": "not_executed",
        })
    return actions


@app.get("/settings")
def settings():
    return {
        "service_name": "target-app",
        "monitoring_interval_seconds": 5,
        "target_configured": bool(os.getenv("TARGET_URL")),
        "llm_configured": bool(os.getenv("ADAPTION_API_KEY")),
        "primary_model": os.getenv("LLM_PRIMARY_MODEL", "glm-5.2"),
        "fallback_model": os.getenv("LLM_FALLBACK_MODEL", "deepseek-v4-flash"),
        "thresholds": {
            "cpu_warning": CPU_WARNING,
            "cpu_critical": CPU_CRITICAL,
            "latency_warning_ms": LATENCY_WARNING,
            "latency_critical_ms": LATENCY_CRITICAL,
        },
    }


@app.post("/incidents/{incident_id}/investigate")
async def investigate(incident_id: str):
    incident = await run_in_threadpool(get_incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    try:
        report = await run_in_threadpool(investigate_incident, incident)
        decision = evaluate_recommendation(report)
        report["decision"] = decision
        saved = await run_in_threadpool(
            save_investigation,
            incident_id,
            report,
        )
        return {
            "status": "completed",
            "incident_id": incident_id,
            "investigation": report,
            "decision": decision,
            "saved": bool(saved),
        }
    except Exception as error:
        logger.exception("Investigation failed for incident %s", incident_id)
        raise HTTPException(
            status_code=500,
            detail=f"Investigation failed: {error}",
        ) from error


@app.get("/incidents/{incident_id}/investigations")
async def investigations(incident_id: str):
    return await run_in_threadpool(get_incident_investigations, incident_id)
