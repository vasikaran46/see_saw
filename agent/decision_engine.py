
ALLOWED_ACTIONS = {
    "restart_service",
    "investigate_logs",
    "monitor",
    "none"
}

def evaluate_recommendation(report: dict):

    recommendation = report.get("recommended_action", {})

    action = recommendation.get("action", "none")

    if action not in ALLOWED_ACTIONS:
        return {
            "allowed": False,
            "requires_approval": True,
            "reason": "Action is not in the backend allowlist."
        }

    # No destructive operation is executed here.
    # Even an allowed restart needs a separate approval flow.

    if action == "restart_service":
        return {
            "allowed": True,
            "requires_approval": True,
            "status": "awaiting_approval",
            "reason": "Service restart requires human approval."
        }

    return {
        "allowed": True,
        "requires_approval": False,
        "status": "recommendation_only",
        "reason": "This action does not execute a destructive operation."
    }