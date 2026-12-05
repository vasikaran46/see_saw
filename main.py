
import asyncio
import os

from contextlib import asynccontextmanager
from fastapi import FastAPI
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware

from monitoring import collect_metrics
from database import save_metrics

load_dotenv()

latest_metrics = {
    "status": "starting"
}


async def monitoring_loop():

    global latest_metrics

    while True:

        try:
            data = await collect_metrics()

            latest_metrics = data

            # Save metrics without blocking the async event loop
            await asyncio.to_thread(save_metrics, data)

            print("Collected:", data)

        except Exception as error:
            print("Sentinel error:", error)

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


app = FastAPI(
    title="Project Sentinel",
    lifespan=lifespan
)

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
        "message": "Project Sentinel is running"
    }


@app.get("/status")
def get_status():

    return latest_metrics


from fastapi import HTTPException
from starlette.concurrency import run_in_threadpool

from agent.orchestrator import investigate_incident
from agent.decision_engine import evaluate_recommendation
from database import get_incident, save_investigation


@app.post("/incidents/{incident_id}/investigate")
async def investigate(incident_id: str):

    try:
        incident = await run_in_threadpool(
            get_incident,
            incident_id
        )

        report = await run_in_threadpool(
            investigate_incident,
            incident
        )

        decision = evaluate_recommendation(report)

        saved = await run_in_threadpool(
            save_investigation,
            incident_id,
            report
        )

        return {
            "status": "completed",
            "incident_id": incident_id,
            "investigation": report,
            "decision": decision,
            "saved": bool(saved)
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Investigation failed: {str(error)}"
        )

@app.get("/incidents/{incident_id}/investigations")
async def get_investigations(incident_id: str):
    try:
        response = await run_in_threadpool(
            lambda: (
                supabase.table("investigations")
                .select("*")
                .eq("incident_id", incident_id)
                .order("created_at", desc=True)
                .limit(10)
                .execute()
            )
        )

        return response.data

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))