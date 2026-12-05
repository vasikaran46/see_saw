# Project Sentinel

Sentinel monitors one configured target application and provides live service status, metric history, recent target logs, incidents, AI investigations, recovery recommendations, and operational history.

## Run locally

Start the backend from the project root:

```powershell
python -m pip install -r sentinel-backend\requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In another terminal, start the frontend:

```powershell
cd sentinel-frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`.

## Configuration

Copy the values from `.env.example` into the root `.env` file and set `TARGET_URL` to the live service:

- `TARGET_URL`: live target application exposing `/health`, `/metrics`, and `/logs/recent`
- `SUPABASE_URL` and `SUPABASE_SERVICE_KEY`: optional hosted persistence
- `ADAPTION_API_KEY`: enables AI investigation
- `LLM_PRIMARY_MODEL` and `LLM_FALLBACK_MODEL`: optional model selection
- `CPU_WARNING`, `CPU_CRITICAL`, `LATENCY_WARNING`, and `LATENCY_CRITICAL`: optional detection thresholds

Without Supabase credentials, Sentinel persists live metrics and incidents in `sentinel-backend\sentinel.db` using SQLite. Sentinel does not generate demo telemetry or incidents. Set `TARGET_URL` to the real service before starting the backend; when it is missing, monitoring reports a configuration error and does not create incidents.

Without an AI key, investigation produces a clearly labeled evidence summary using the live target's health, metrics, and logs instead of an AI-generated root-cause analysis. Add `ADAPTION_API_KEY` to enable the configured AI investigator.

Recovery recommendations are displayed for review only. This prototype does not execute disruptive service actions.
