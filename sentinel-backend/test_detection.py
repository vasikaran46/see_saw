
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "sentinel-backend"
sys.path.insert(0, str(BACKEND_DIR))

from detection import detect_incident


test_cases = [
    {
        "name": "Normal application",
        "metrics": {
            "cpu_percent": 30,
            "memory_mb": 250,
            "p95_latency_ms": 200,
            "is_healthy": True,
        },
    },
    {
        "name": "High CPU",
        "metrics": {
            "cpu_percent": 90,
            "memory_mb": 400,
            "p95_latency_ms": 300,
            "is_healthy": True,
        },
    },
    {
        "name": "Critical latency",
        "metrics": {
            "cpu_percent": 40,
            "memory_mb": 300,
            "p95_latency_ms": 3500,
            "is_healthy": True,
        },
    },
    {
        "name": "Application unavailable",
        "metrics": {
            "cpu_percent": None,
            "memory_mb": None,
            "p95_latency_ms": None,
            "is_healthy": False,
        },
    },
]


for case in test_cases:
    result = detect_incident(case["metrics"])

    print(f"\nTest: {case['name']}")
    print("Result:", result)

