import asyncio

import database
import main


def test_detection_opens_deduplicates_and_resolves_incident(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "supabase", None)
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "sentinel-test.db")
    monkeypatch.setattr(main, "active_incident", None)
    database._initialize_sqlite()

    high_cpu = {
        "is_healthy": True,
        "cpu_percent": 91,
        "memory_mb": 40,
        "p95_latency_ms": 100,
    }
    healthy = {
        "is_healthy": True,
        "cpu_percent": 20,
        "memory_mb": 40,
        "p95_latency_ms": 100,
    }

    asyncio.run(main.sync_incident(high_cpu))
    incident_id = main.active_incident["id"]
    asyncio.run(main.sync_incident(high_cpu))

    assert len(database.get_recent_incidents(10)) == 1

    asyncio.run(main.sync_incident(healthy))

    assert database.get_incident(incident_id)["status"] == "resolved"
