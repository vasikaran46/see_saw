import asyncio
import sys
import types

import pytest

import agent.autonomous_orchestrator as autonomous_orchestrator
from agent.autonomous_orchestrator import run_autonomous_agent


def test_autonomous_agent_requires_a_live_incident_id():
    with pytest.raises(ValueError, match="live incident with an id"):
        asyncio.run(run_autonomous_agent({}))


def test_investigate_logs_recommendation_does_not_call_recovery(monkeypatch):
    orchestrator = types.ModuleType("agent.orchestrator")
    orchestrator.investigate_incident = lambda incident: {
        "recommended_action": {"action": "investigate_logs"}
    }
    monkeypatch.setitem(sys.modules, "agent.orchestrator", orchestrator)

    result = asyncio.run(run_autonomous_agent({"id": "live-incident-1"}))

    assert result["decision"]["allowed"] is True
    assert result["decision"]["action"] == "investigate_logs"
    assert result["recovery"] is None


def test_restart_recommendation_waits_for_approval(monkeypatch):
    orchestrator = types.ModuleType("agent.orchestrator")
    orchestrator.investigate_incident = lambda incident: {
        "recommended_action": {"action": "restart_service"}
    }
    monkeypatch.setitem(sys.modules, "agent.orchestrator", orchestrator)
    monkeypatch.setattr(
        autonomous_orchestrator,
        "execute_recovery",
        lambda *args: pytest.fail("Recovery must wait for human approval."),
    )

    result = asyncio.run(run_autonomous_agent({"id": "live-incident-2"}))

    assert result["decision"]["requires_approval"] is True
    assert result["recovery"]["status"] == "awaiting_approval"
