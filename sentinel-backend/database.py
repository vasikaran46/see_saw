import os
from datetime import datetime, timezone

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


def get_recent_metrics(limit: int = 100):
    limit = max(1, min(int(limit), 500))
    response = (
        supabase.table("metrics")
        .select("*")
        .order("recorded_at", desc=True)
        .limit(limit)
        .execute()
    )
    return response.data


def get_recent_incidents(limit: int = 100):
    limit = max(1, min(int(limit), 500))
    response = (
        supabase.table("incidents")
        .select("*")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return response.data


def get_recent_investigations(limit: int = 100):
    limit = max(1, min(int(limit), 500))
    response = (
        supabase.table("investigations")
        .select("*")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return response.data


def get_incident_investigations(incident_id: str, limit: int = 10):
    limit = max(1, min(int(limit), 100))
    response = (
        supabase.table("investigations")
        .select("*")
        .eq("incident_id", incident_id)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return response.data


def get_open_incident(service_name: str):
    response = (
        supabase.table("incidents")
        .select("*")
        .eq("service_name", service_name)
        .eq("status", "open")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


def save_incident(incident: dict, service_name: str = "target-app"):
    response = supabase.table("incidents").insert({
        "service_name": service_name,
        "incident_type": incident["incident_type"],
        "severity": incident["severity"],
        "description": incident["description"],
        "status": "open",
    }).execute()
    return response.data[0] if response.data else None


def update_incident(incident_id: str, changes: dict):
    response = (
        supabase.table("incidents")
        .update(changes)
        .eq("id", incident_id)
        .execute()
    )
    return response.data


def resolve_incident(incident_id: str):
    return update_incident(incident_id, {
        "status": "resolved",
        "resolved_at": datetime.now(timezone.utc).isoformat(),
    })


def get_incident(incident_id: str):
    response = (
        supabase.table("incidents")
        .select("*")
        .eq("id", incident_id)
        .limit(1)
        .execute()
    )

    return response.data[0] if response.data else None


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
