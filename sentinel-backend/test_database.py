import database


def test_sqlite_store_persists_metrics_incidents_and_investigations(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setattr(database, "supabase", None)
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "sentinel-test.db")
    database._initialize_sqlite()
    service_name = "live-target"

    database.save_metrics({
        "cpu_percent": 12.5,
        "memory_mb": 40,
        "p95_latency_ms": 100,
        "monitoring_latency_ms": 2,
        "is_healthy": True,
        "collected_at": "2026-01-01T00:00:00+00:00",
    }, service_name)
    incident = database.save_incident({
        "incident_type": "performance_degradation",
        "severity": "high",
        "description": "High CPU usage",
    }, service_name)
    database.save_investigation(incident["id"], {
        "summary": "CPU load increased",
        "recommended_action": {"action": "monitor"},
    })

    metrics = database.get_recent_metrics(5)
    assert len(metrics) == 1
    assert metrics[0]["service_name"] == service_name
    assert database.get_open_incident(service_name)["id"] == incident["id"]
    investigations = database.get_incident_investigations(incident["id"])
    assert investigations[0]["report"]["summary"] == "CPU load increased"

    database.resolve_incident(incident["id"])

    assert database.get_open_incident(service_name) is None
    assert database.get_incident(incident["id"])["status"] == "resolved"


def test_normalize_supabase_url_strips_rest_suffix():
    assert (
        database._normalize_supabase_url("https://example.supabase.co/rest/v1/")
        == "https://example.supabase.co"
    )
    assert (
        database._normalize_supabase_url("https://example.supabase.co")
        == "https://example.supabase.co"
    )


def test_update_investigation_persists_recovery_state(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "supabase", None)
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "sentinel-test.db")
    database._initialize_sqlite()

    saved = database.save_investigation("inc-1", {
        "summary": "CPU spike",
        "recommended_action": {"action": "restart_service"},
    })
    inv_id = saved[0]["id"]
    database.update_investigation(inv_id, {
        "summary": "CPU spike",
        "recommended_action": {"action": "restart_service"},
        "recovery_execution": {"success": True, "action": "restart_service"},
    })

    loaded = database.get_investigation(inv_id)
    assert loaded["report"]["recovery_execution"]["success"] is True
