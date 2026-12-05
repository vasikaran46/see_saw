
import os
import re
import time
import httpx

from pathlib import Path
from dotenv import load_dotenv

# Load the project root .env file
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

TARGET_URL = os.getenv("TARGET_URL", "").rstrip("/")

# Previous CPU reading, used to calculate CPU usage
_previous_cpu_seconds = None
_previous_cpu_time = None


def parse_prometheus_metrics(metrics_text: str):
    """Extract required values from Prometheus text exposition."""

    global _previous_cpu_seconds, _previous_cpu_time

    memory_bytes = None
    cpu_seconds = None
    buckets = {}

    for line in metrics_text.splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        parts = line.split()

        if len(parts) < 2:
            continue

        metric_name = parts[0]

        try:
            value = float(parts[1])
        except ValueError:
            continue

        if metric_name == "process_resident_memory_bytes":
            memory_bytes = value

        elif metric_name == "process_cpu_seconds_total":
            cpu_seconds = value

        elif metric_name.startswith(
            "http_request_duration_seconds_bucket"
        ):
            match = re.search(r'le="([^"]+)"', metric_name)

            if match:
                le = match.group(1)

                if le == "+Inf":
                    bucket_key = float("inf")
                else:
                    bucket_key = float(le)

                buckets[bucket_key] = (
                    buckets.get(bucket_key, 0) + value
                )

    # Convert memory bytes to MB
    memory_mb = (
        round(memory_bytes / (1024 * 1024), 2)
        if memory_bytes is not None else None
    )

    # Calculate CPU percentage from counter difference
    now = time.monotonic()
    cpu_percent = None

    if cpu_seconds is not None:
        if (
            _previous_cpu_seconds is not None
            and _previous_cpu_time is not None
        ):
            elapsed = now - _previous_cpu_time
            cpu_delta = cpu_seconds - _previous_cpu_seconds

            if elapsed > 0 and cpu_delta >= 0:
                # Percentage of one CPU core
                cpu_percent = round(
                    (cpu_delta / elapsed) * 100, 2
                )

        _previous_cpu_seconds = cpu_seconds
        _previous_cpu_time = now

    # Calculate approximate P95 latency from histogram buckets
    p95_latency_ms = calculate_histogram_quantile(
        buckets, 0.95
    )

    return {
        "cpu_percent": cpu_percent,
        "memory_mb": memory_mb,
        "p95_latency_ms": p95_latency_ms
    }


def calculate_histogram_quantile(buckets, quantile=0.95):
    """Approximate a percentile using cumulative histogram buckets."""

    if float("inf") not in buckets:
        return None

    ordered = sorted(buckets.items(), key=lambda item: item[0])
    total_count = buckets[float("inf")]

    if total_count <= 0:
        return None

    target_count = quantile * total_count
    previous_bound = 0.0
    previous_count = 0.0

    for upper_bound, cumulative_count in ordered:
        if cumulative_count >= target_count:
            if upper_bound == float("inf"):
                return round(previous_bound * 1000, 2)

            bucket_count = cumulative_count - previous_count

            if bucket_count <= 0:
                return round(upper_bound * 1000, 2)

            fraction = (
                (target_count - previous_count) / bucket_count
            )

            estimate = previous_bound + (
                (upper_bound - previous_bound) * fraction
            )

            return round(estimate * 1000, 2)

        previous_bound = upper_bound
        previous_count = cumulative_count

    return None


async def collect_metrics():
    """Collect health and metrics from the Target App."""

    start = time.perf_counter()
    if not TARGET_URL:
        return {
            "cpu_percent": None,
            "memory_mb": None,
            "p95_latency_ms": None,
            "monitoring_latency_ms": round(
                (time.perf_counter() - start) * 1000, 2
            ),
            "is_healthy": False,
            "monitoring_error": "TARGET_URL is missing from environment",
        }

    try:
        async with httpx.AsyncClient(timeout=15) as client:

            # 1. Check application health
            health_response = await client.get(
                f"{TARGET_URL}/health"
            )
            health_response.raise_for_status()

            health_data = health_response.json()
            if not isinstance(health_data, dict):
                raise ValueError("Target health response must be a JSON object.")

            is_healthy = (
                health_data.get("status") == "healthy"
            )

            # 2. Fetch Prometheus metrics
            metrics_response = await client.get(
                f"{TARGET_URL}/metrics"
            )
            metrics_response.raise_for_status()

            parsed = parse_prometheus_metrics(
                metrics_response.text
            )

            monitoring_latency = round(
                (time.perf_counter() - start) * 1000, 2
            )

            return {
                "cpu_percent": parsed["cpu_percent"],
                "memory_mb": parsed["memory_mb"],
                "p95_latency_ms": parsed["p95_latency_ms"],
                "monitoring_latency_ms": monitoring_latency,
                "is_healthy": is_healthy
            }

    except (httpx.HTTPError, ValueError) as error:
        return {
            "cpu_percent": None,
            "memory_mb": None,
            "p95_latency_ms": None,
            "monitoring_latency_ms": round(
                (time.perf_counter() - start) * 1000, 2
            ),
            "is_healthy": False,
            "monitoring_error": str(error),
        }
