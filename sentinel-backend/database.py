import os

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase_url = os.getenv("SUPABASE_URL")
supabase_key = os.getenv("SUPABASE_SERVICE_KEY")

if not supabase_url or not supabase_key:
    raise RuntimeError("Missing Supabase credentials")

supabase = create_client(
    supabase_url,
    supabase_key
)


def save_metrics(data: dict):

    response = supabase.table("metrics").insert({
        "service_name": "target-app",
        "cpu_percent": data["cpu_percent"],
        "memory_mb": data["memory_mb"],
        "p95_latency_ms": data["p95_latency_ms"],
        "monitoring_latency_ms": data["monitoring_latency_ms"],
        "is_healthy": data["is_healthy"]
    }).execute()

    return response.data


def get_incident(incident_id: str):
    response = (
        supabase.table("incidents")
        .select("*")
        .eq("id", incident_id)
        .single()
        .execute()
    )

    return response.data


def save_investigation(incident_id: str, report: dict):
    response = supabase.table("investigations").insert({
        "incident_id": incident_id,
        "model_used": report.get("model_used"),
        "summary": report.get("summary"),
        "root_cause": report.get("root_cause"),
        "confidence": report.get("confidence"),
        "report": report
    }).execute()

    return response.data
