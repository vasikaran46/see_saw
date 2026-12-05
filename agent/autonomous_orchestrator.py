
import asyncio

from agent.action_policy import validate_action
from recovery.executor import execute_recovery
from recovery.verifier import verify_recovery

async def run_autonomous_agent(incident: dict):
    if not isinstance(incident, dict) or not incident.get("id"):
        raise ValueError("A live incident with an id is required.")

    incident_id = str(incident["id"])

    result = {
        "incident_id": incident_id,
        "investigation": None,
        "decision": None,
        "recovery": None,
        "verification": None
    }

    # 1. INVESTIGATE
    from agent.orchestrator import investigate_incident

    report = await asyncio.to_thread(
        investigate_incident,
        incident
    )

    result["investigation"] = report

    # 2. DECIDE
    decision = validate_action(report)
    result["decision"] = decision

    if not decision["allowed"]:
        return result

    action = decision["action"]

    if action in {"investigate_logs", "monitor", "none"}:
        return result

    # 3. ENFORCE APPROVAL
    # Do not execute until an explicit approval mechanism exists.
    if decision["requires_approval"]:
        result["recovery"] = {
            "executed": False,
            "status": "awaiting_approval",
            "action": action
        }
        return result

    # 4. EXECUTE
    recovery = await execute_recovery(
        action,
        incident_id
    )

    result["recovery"] = recovery

    if not recovery["success"]:
        return result

    # 5. VERIFY
    verification = await verify_recovery()

    result["verification"] = verification

    return result