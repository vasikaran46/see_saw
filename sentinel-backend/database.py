import json
import logging
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger("sentinel.database")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(Path(__file__).resolve().parent / ".env")

DATABASE_PATH = Path(__file__).resolve().parent / "sentinel.db"

supabase_url = os.getenv("SUPABASE_URL", "").strip()
supabase_key = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
supabase = None
storage_fallback_reason: str | None = None


def _normalize_supabase_url(url: str) -> str:
    return re.sub(r"/rest/v1/?$", "", url.strip().rstrip("/"))


def _init_supabase():
    global supabase, storage_fallback_reason
    if not (supabase_url and supabase_key):
        return
    try:
        from supabase import create_client

        client = create_client(_normalize_supabase_url(supabase_url), supabase_key)
        for table in ("metrics", "incidents", "investigations"):
            client.table(table).select("*").limit(1).execute()
        supabase = client
        storage_fallback_reason = None
    except Exception as error:
        logger.warning("Supabase unavailable (%s); falling back to SQLite.", error)
        supabase = None
        storage_fallback_reason = f"Supabase unavailable ({error}); using SQLite fallback."


def _connect():
    connection = sqlite3.connect(DATABASE_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def _connection():
    connection = _connect()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _initialize_sqlite():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _connection() as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service_name TEXT NOT NULL,
                cpu_percent REAL,
                memory_mb REAL,
                p95_latency_ms REAL,
                monitoring_latency_ms REAL,
                is_healthy INTEGER NOT NULL,
                recorded_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS incidents (
                id TEXT PRIMARY KEY,
                service_name TEXT NOT NULL,
                incident_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                resolved_at TEXT
            );
            CREATE TABLE IF NOT EXISTS investigations (
                id TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL,
                model_used TEXT,
                summary TEXT,
                root_cause TEXT,
                confidence REAL,
                report TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
        """)


def _sqlite_rows(query: str, values: tuple = ()):
    with _connection() as connection:
        rows = connection.execute(query, values).fetchall()
    return [dict(row) for row in rows]


def _read_investigation_rows(rows: list[dict]):
    for row in rows:
        if isinstance(row.get("report"), str):
            row["report"] = json.loads(row["report"])
    return rows


_init_supabase()
if supabase is None:
    _initialize_sqlite()


def save_metrics(data: dict, service_name: str = "target-app"):
    values = {
        "service_name": service_name,
        "cpu_percent": data.get("cpu_percent"),
        "memory_mb": data.get("memory_mb"),
        "p95_latency_ms": data.get("p95_latency_ms"),
        "monitoring_latency_ms": data.get("monitoring_latency_ms"),
        "is_healthy": data.get("is_healthy", False),
    }

    if supabase is not None:
        response = supabase.table("metrics").insert(values).execute()
        return response.data

    recorded_at = data.get("collected_at") or datetime.now(timezone.utc).isoformat()
    with _connection() as connection:
        cursor = connection.execute(
            """INSERT INTO metrics
            (service_name, cpu_percent, memory_mb, p95_latency_ms,
             monitoring_latency_ms, is_healthy, recorded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                values["service_name"],
                values["cpu_percent"],
                values["memory_mb"],
                values["p95_latency_ms"],
                values["monitoring_latency_ms"],
                int(bool(values["is_healthy"])),
                recorded_at,
            ),
        )
        return [{"id": cursor.lastrowid}]


def get_recent_metrics(limit: int = 100, service_name: str | None = None):
    limit = max(1, min(int(limit), 500))
    if supabase is not None:
        query = supabase.table("metrics").select("*")
        if service_name:
            query = query.eq("service_name", service_name)
        response = query.order("recorded_at", desc=True).limit(limit).execute()
        return response.data

    if service_name:
        rows = _sqlite_rows(
            "SELECT * FROM metrics WHERE service_name = ? ORDER BY recorded_at DESC LIMIT ?",
            (service_name, limit),
        )
    else:
        rows = _sqlite_rows(
            "SELECT * FROM metrics ORDER BY recorded_at DESC LIMIT ?",
            (limit,),
        )
    for row in rows:
        row["is_healthy"] = bool(row["is_healthy"])
    return rows


def get_recent_incidents(limit: int = 100):
    limit = max(1, min(int(limit), 500))
    if supabase is not None:
        response = (
            supabase.table("incidents")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return response.data

    return _sqlite_rows(
        "SELECT * FROM incidents ORDER BY created_at DESC LIMIT ?",
        (limit,),
    )


def get_recent_investigations(limit: int = 100):
    limit = max(1, min(int(limit), 500))
    if supabase is not None:
        response = (
            supabase.table("investigations")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return _read_investigation_rows(response.data or [])

    return _read_investigation_rows(_sqlite_rows(
        "SELECT * FROM investigations ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ))


def get_incident_investigations(incident_id: str, limit: int = 10):
    limit = max(1, min(int(limit), 100))
    if supabase is not None:
        response = (
            supabase.table("investigations")
            .select("*")
            .eq("incident_id", incident_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return _read_investigation_rows(response.data or [])

    return _read_investigation_rows(_sqlite_rows(
        """SELECT * FROM investigations
        WHERE incident_id = ? ORDER BY created_at DESC LIMIT ?""",
        (incident_id, limit),
    ))


def get_open_incident(service_name: str):
    if supabase is not None:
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

    rows = _sqlite_rows(
        """SELECT * FROM incidents
        WHERE service_name = ? AND status = 'open'
        ORDER BY created_at DESC LIMIT 1""",
        (service_name,),
    )
    return rows[0] if rows else None


def save_incident(incident: dict, service_name: str = "target-app"):
    values = {
        "service_name": service_name,
        "incident_type": incident["incident_type"],
        "severity": incident["severity"],
        "description": incident["description"],
        "status": "open",
    }
    if supabase is not None:
        response = supabase.table("incidents").insert(values).execute()
        return response.data[0] if response.data else None

    record = {
        "id": str(uuid.uuid4()),
        **values,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "resolved_at": None,
    }
    with _connection() as connection:
        connection.execute(
            """INSERT INTO incidents
            (id, service_name, incident_type, severity, description, status, created_at, resolved_at)
            VALUES (:id, :service_name, :incident_type, :severity, :description, :status, :created_at, :resolved_at)""",
            record,
        )
    return record


def update_incident(incident_id: str, changes: dict):
    allowed_fields = {"severity", "description", "status", "resolved_at"}
    updates = {key: value for key, value in changes.items() if key in allowed_fields}
    if not updates:
        return []
    if supabase is not None:
        response = (
            supabase.table("incidents")
            .update(updates)
            .eq("id", incident_id)
            .execute()
        )
        return response.data

    assignments = ", ".join(f"{key} = ?" for key in updates)
    with _connection() as connection:
        cursor = connection.execute(
            f"UPDATE incidents SET {assignments} WHERE id = ?",
            (*updates.values(), incident_id),
        )
        return [{"id": incident_id}] if cursor.rowcount else []


def resolve_incident(incident_id: str):
    return update_incident(incident_id, {
        "status": "resolved",
        "resolved_at": datetime.now(timezone.utc).isoformat(),
    })


def get_incident(incident_id: str):
    if supabase is not None:
        response = (
            supabase.table("incidents")
            .select("*")
            .eq("id", incident_id)
            .limit(1)
            .execute()
        )
        return response.data[0] if response.data else None

    rows = _sqlite_rows(
        "SELECT * FROM incidents WHERE id = ? LIMIT 1",
        (incident_id,),
    )
    return rows[0] if rows else None


def save_investigation(incident_id: str, report: dict):
    values = {
        "incident_id": incident_id,
        "model_used": report.get("model_used"),
        "summary": report.get("summary"),
        "root_cause": report.get("root_cause"),
        "confidence": report.get("confidence"),
        "report": report,
    }
    if supabase is not None:
        response = supabase.table("investigations").insert(values).execute()
        return _read_investigation_rows(response.data or [])

    record = {
        "id": str(uuid.uuid4()),
        **values,
        "report": json.dumps(report, default=str),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with _connection() as connection:
        connection.execute(
            """INSERT INTO investigations
            (id, incident_id, model_used, summary, root_cause, confidence, report, created_at)
            VALUES (:id, :incident_id, :model_used, :summary, :root_cause, :confidence, :report, :created_at)""",
            record,
        )
    record["report"] = report
    return [record]


def get_investigation(investigation_id: str):
    if supabase is not None:
        response = (
            supabase.table("investigations")
            .select("*")
            .eq("id", investigation_id)
            .limit(1)
            .execute()
        )
        rows = _read_investigation_rows(response.data or [])
        return rows[0] if rows else None

    rows = _read_investigation_rows(_sqlite_rows(
        "SELECT * FROM investigations WHERE id = ? LIMIT 1",
        (investigation_id,),
    ))
    return rows[0] if rows else None


def update_investigation(investigation_id: str, report: dict):
    if supabase is not None:
        response = (
            supabase.table("investigations")
            .update({"report": report})
            .eq("id", investigation_id)
            .execute()
        )
        return _read_investigation_rows(response.data or [])

    serialized = json.dumps(report, default=str)
    with _connection() as connection:
        cursor = connection.execute(
            "UPDATE investigations SET report = ? WHERE id = ?",
            (serialized, investigation_id),
        )
        return [{"id": investigation_id}] if cursor.rowcount else []
