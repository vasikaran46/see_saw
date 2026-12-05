
import os
import asyncio
import httpx

from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=True)

TARGET_URL = os.getenv("TARGET_URL", "").rstrip(" /")

async def verify_recovery(
    attempts: int = 5,
    delay: int = 3
):
    if not TARGET_URL:
        return {
            "verified": False,
            "reason": "TARGET_URL is missing"
        }

    async with httpx.AsyncClient(timeout=15) as client:
        for attempt in range(attempts):
            try:
                response = await client.get(
                    f"{TARGET_URL}/health"
                )

                if response.status_code == 200:
                    data = response.json()

                    if data.get("status") == "healthy":
                        return {
                            "verified": True,
                            "attempt": attempt + 1,
                            "health": data
                        }

            except httpx.HTTPError:
                pass

            if attempt < attempts - 1:
                await asyncio.sleep(delay)

    return {
        "verified": False,
        "reason": "Application did not become healthy."
    }