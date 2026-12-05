
import asyncio
import monitoring
from monitoring import collect_metrics


def test_missing_target_is_reported_without_raising(monkeypatch):
    monkeypatch.setattr(monitoring, "TARGET_URL", "")

    metrics = asyncio.run(collect_metrics())

    assert metrics["is_healthy"] is False
    assert metrics["monitoring_error"] == "TARGET_URL is missing from environment"
    assert metrics["cpu_percent"] is None

async def main():
    print("Connecting to Target App...")

    for i in range(3):
        metrics = await collect_metrics()

        print(f"\nSample {i + 1}")
        for key, value in metrics.items():
            print(f"{key}: {value}")

        await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
