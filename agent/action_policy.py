
ALLOWED_ACTIONS = {
    "restart_service",
    "reduce_cpu_load",
    "investigate_logs",
    "monitor",
    "none"
}

def validate_action(report: dict):
    recommendation = report.get("recommended_action", {})

    action = recommendation.get("action", "none")

    if action not in ALLOWED_ACTIONS:
        return {
            "allowed": False,
            "action": "none",
            "reason": "Action is not permitted."
        }

    if action in {"restart_service", "reduce_cpu_load"}:
        return {
            "allowed": True,
            "action": action,
            "requires_approval": True,
            "reason": "Recovery requires authorization."
        }

    return {
        "allowed": True,
        "action": action,
        "requires_approval": False,
        "reason": "No recovery execution required."
    }