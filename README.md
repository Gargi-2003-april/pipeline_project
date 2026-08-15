# AI Pipeline Mainline Monitoring System

A working, runnable version of the leak-monitoring system: a simulated pipeline
streams sensor data into a FastAPI backend, an Isolation Forest model (plus a
physics-based mass-balance check) scores every reading for leaks, and a
Streamlit portal shows it all live with alerts.

## What's in this folder

| File | Purpose |
|---|---|
| `config.py` | Pipeline layout (6 stations), thresholds, settings |
| `database.py` | SQLite database setup |
| `models.py` | Database tables (readings, alerts) |
| `schemas.py` | API request/response validation |
| `simulator.py` | Generates realistic sensor data, can inject a leak |
| `ml_model.py` | Isolation Forest anomaly detection logic |
| `train_offline.py` | Trains the model on synthetic normal data, run once first |
| `main.py` | FastAPI backend — ingestion, detection, alerts, API |
| `portal_app.py` | Streamlit web portal (dashboard, map, alerts) |
| `requirements.txt` | Python dependencies |

This has already been built and tested end-to-end — running it below will
work as-is.

---

## Step 1 — Open the project in VS Code

1. Unzip this project folder somewhere on your machine.
2. In VS Code: **File → Open Folder** → select the project folder.
3. Open the built-in terminal: **Terminal → New Terminal** (or `` Ctrl+` ``).

## Step 2 — Create a virtual environment and install dependencies

In the VS Code terminal:

```bash
python -m venv venv
```

Activate it:
- **Windows (PowerShell):** `venv\Scripts\Activate.ps1`
- **Windows (cmd):** `venv\Scripts\activate.bat`
- **Mac/Linux:** `source venv/bin/activate`

Then in VS Code, press `Ctrl+Shift+P` → **Python: Select Interpreter** → choose
the one inside `venv` (so VS Code's editor and terminal use the same
environment).

Install the dependencies:

```bash
pip install -r requirements.txt
```

## Step 3 — Train the AI model (run once)

```bash
python train_offline.py
```

This generates synthetic normal pipeline data and saves `model.pkl`. You'll
see output like `Model saved to model.pkl`.

## Step 4 — Run the system (3 terminals)

You need **three terminals running at the same time**. In VS Code, use the
split-terminal button (top-right of the terminal panel) to open extra
terminals — activate the venv in each one first (`source venv/bin/activate` /
`venv\Scripts\activate`).

**Terminal 1 — start the backend API:**
```bash
uvicorn main:app --reload --port 8000
```
Leave this running. You can check it's alive by opening
`http://127.0.0.1:8000/docs` in a browser — that's the auto-generated API
documentation.

**Terminal 2 — start the sensor simulator:**

Normal operation (no leak):
```bash
python simulator.py
```

Or, to demo a leak being detected live:
```bash
python simulator.py --leak --leak-at 55 --leak-severity 0.35 --leak-after 10
```
This runs 10 normal cycles, then injects a leak at km 55 of the pipeline. You
should see `LEAK FLAGGED` appear in the terminal for stations downstream of
the leak.

**Terminal 3 — start the web portal:**
```bash
streamlit run portal_app.py
```
This opens automatically in your browser at `http://localhost:8501`. You'll
see the live dashboard, pipeline map (stations turn red when a leak is
flagged), pressure/flow history charts, and the alerts panel.

## Step 5 — Try it

1. With all three terminals running, watch the portal at `localhost:8501`.
2. Stop the simulator (Ctrl+C) and restart it with the `--leak` flags above.
3. Watch stations downstream of the injected leak turn red on the pipeline
   map and an alert appear in the Alerts panel — this is your live demo.
4. Click "Acknowledge" on an alert to clear it.

---

## Notes on how the detection works

- **AI layer:** an Isolation Forest trained only on normal pipeline behavior
  flags any reading that deviates significantly from the learned normal
  pattern (relative to each station's baseline pressure/flow).
- **Physics layer:** a mass-balance check compares flow between adjacent
  stations — if flow into a segment consistently exceeds flow out, that's a
  classic leak signature independent of the ML model.
- A reading is flagged as a leak if **either** check trips; if **both** trip
  together the alert is marked `high` severity.
- Alerts are debounced (won't re-fire for the same station within 30 seconds)
  so a sustained leak doesn't spam the alert log.

## Extending this toward a real deployment

- Swap `simulator.py` for a real MQTT/SCADA data feed — the ingestion API
  (`POST /ingest`) doesn't change, just what calls it.
- Swap SQLite (`database.py`) for PostgreSQL + TimescaleDB for real
  production-scale time-series storage — same SQLAlchemy code, just change
  the connection string in `config.py`.
- Add proper authentication to the FastAPI app and Streamlit portal.
- Containerize with Docker so the whole stack starts with one command.
