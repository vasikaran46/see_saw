
import asyncio
from monitoring import collect_metrics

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
