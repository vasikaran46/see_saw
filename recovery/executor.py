
import os
import httpx

from dotenv import load_dotenv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=True)

TARGET_URL = os.getenv("TARGET_URL", "").rstrip("/")
RECOVERY_TOKEN = os.getenv("RECOVERY_TOKEN")

async def execute_recovery(action: str, incident_id: str):
    allowed_actions = {
        "restart_service",
        "reduce_cpu_load"
    }

    if action not in allowed_actions:
        return {
            "success": False,
            "error": f"Action not permitted: {action}"
        }

    if not TARGET_URL or not RECOVERY_TOKEN:
        return {
            "success": False,
            "error": "Target URL or recovery token is missing."
        }

    payload = {
        "action": action,
        "incident_id": incident_id
    }

    headers = {
        "Authorization": f"Bearer {RECOVERY_TOKEN}"
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{TARGET_URL}/recovery/execute",
                json=payload,
                headers=headers
            )

            response.raise_for_status()
            result = response.json()

            return {
                "success": bool(result.get("success")),
                "action": action,
                "result": result
            }

    except Exception as error:
        return {
            "success": False,
            "action": action,
            "error": str(error)
        }