import sys
from pathlib import Path

# Locate the project and backend directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "sentinel-backend"

# Add backend directory to Python's module search path
sys.path.insert(0, str(BACKEND_DIR))

import os
import httpx
from dotenv import load_dotenv
from database import get_recent_metrics as read_recent_metrics

load_dotenv()

TARGET_URL = os.getenv("TARGET_URL", "").rstrip("/")

def get_recent_metrics(limit: int = 10):
    """Retrieve recent monitoring records from the configured store."""
    limit = max(1, min(int(limit), 50))
    return read_recent_metrics(limit)

def get_recent_logs(limit: int = 20):
    """Retrieve recent application logs from Target App."""

    if not TARGET_URL:
        return {"error": "TARGET_URL is not configured"}

    limit = max(1, min(int(limit), 100))

    try:
        response = httpx.get(
            f"{TARGET_URL}/logs/recent",
            params={"limit": limit},
            timeout=10
        )

        response.raise_for_status()

        return response.json()

    except httpx.HTTPError as error:
        return {"error": str(error)}

def check_target_health():
    """Check the health endpoint of Target App."""

    if not TARGET_URL:
        return {"error": "TARGET_URL is not configured"}

    try:
        response = httpx.get(
            f"{TARGET_URL}/health",
            timeout=10
        )

        try:
            health_data = response.json()
        except ValueError:
            health_data = {}

        application_is_healthy = (
            health_data.get("status") == "healthy"
            if isinstance(health_data, dict) and "status" in health_data
            else response.is_success
        )

        return {
            "http_status": response.status_code,
            "is_healthy": response.is_success and application_is_healthy,
            "response": response.text[:2000]
        }

    except httpx.HTTPError as error:
        return {
            "is_healthy": False,
            "error": str(error)
        }

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_recent_metrics",
            "description": "Get recent CPU, memory, latency and health monitoring records.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of recent metric records, maximum 50."
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_logs",
            "description": "Retrieve recent logs from the monitored application.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of log records, maximum 100."
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_target_health",
            "description": "Check whether the monitored application is healthy.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]

AVAILABLE_TOOLS = {
    "get_recent_metrics": get_recent_metrics,
    "get_recent_logs": get_recent_logs,
    "check_target_health": check_target_health
}