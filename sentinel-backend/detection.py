import os


# Configurable thresholds
CPU_WARNING = float(os.getenv("CPU_WARNING", "85"))
CPU_CRITICAL = float(os.getenv("CPU_CRITICAL", "95"))

LATENCY_WARNING = float(os.getenv("LATENCY_WARNING", "1000"))
LATENCY_CRITICAL = float(os.getenv("LATENCY_CRITICAL", "3000"))


def detect_incident(metrics: dict) -> dict | None:
    """
    Analyse application metrics.

    Returns an incident description if abnormal behaviour
    is detected. Otherwise, returns None.
    """

    problems = []
    severity = "low"

    # 1. Application health check
    if not metrics.get("is_healthy", False):
        return {
            "incident_type": "application_unreachable",
            "severity": "critical",
            "description": "Target application is unreachable or unhealthy.",
        }

    # 2. CPU analysis
    cpu = metrics.get("cpu_percent")

    if cpu is not None:
        if cpu >= CPU_CRITICAL:
            problems.append(f"Critical CPU usage: {cpu}%")
            severity = "critical"

        elif cpu >= CPU_WARNING:
            problems.append(f"High CPU usage: {cpu}%")
            severity = "high"

    # 3. Latency analysis
    latency = metrics.get("p95_latency_ms")

    if latency is not None:
        if latency >= LATENCY_CRITICAL:
            problems.append(f"Critical P95 latency: {latency} ms")
            severity = "critical"

        elif latency >= LATENCY_WARNING:
            problems.append(f"High P95 latency: {latency} ms")

            if severity != "critical":
                severity = "high"

    # 4. Return incident if problems exist
    if not problems:
        return None

    return {
        "incident_type": "performance_degradation",
        "severity": severity,
        "description": "; ".join(problems),
    }
