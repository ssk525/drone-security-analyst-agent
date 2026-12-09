# Drone Security Analyst Agent

Autonomous docked-drone security analyst that ingests synchronized telemetry and video frame streams, tracks recurring entities across patrols, raises real-time security and drone-safety alerts, indexes every frame in SQLite FTS5, and answers natural-language follow-up questions through a live operations dashboard.

## Features

- **Telemetry + Video Frame Ingestion**: Processes synchronized GPS, zone, altitude, battery, and camera mode (`RGB` / `Thermal`) alongside frame descriptions.
- **Cross-Frame Context & Entity Memory**: Tracks recurring vehicles (e.g., `Blue Ford F150` re-entries), consecutive loitering streaks, and zone transitions across an entire patrol.
- **Security & Drone-Safety Rules Engine**: Raises prioritized alerts (`critical`, `high`, `medium`) with actionable recommendations for after-hours loitering, perimeter breaches, restricted zone intrusions, fire/smoke hazards, unattended packages, repeated vehicle activity, low battery RTH, and altitude violations.
- **Frame-by-Frame Index (SQLite + FTS5)**: Full-text and structured indexing queryable by keyword, object category, property zone, time window (`HH:MM`), and alert status.
- **Operations Dashboard + Follow-Up Q&A**: Interactive web UI with one-sentence patrol summaries, live frame injection, and grounded Q&A (deterministic out of the box, with optional `OPENAI_API_KEY` upgrade).

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000` in your browser.

## Run Tests

```bash
pytest -v
```

## Deploy (Live Public URL)

This repository includes `render.yaml` and `Dockerfile` for one-click deployment on Render, Railway, or Fly.io:

- **Render**: Connect repo -> Blueprint (`render.yaml`) -> auto-deploys `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- **Docker**: `docker build -t drone-analyst . && docker run -p 8000:8000 drone-analyst`

## Project Structure

```text
app/
  main.py          # FastAPI server & REST API
  pipeline.py      # End-to-end ingestion, analysis, alerting, indexing orchestrator
  analyzer.py      # Object extraction, activity detection, summary logging
  rules.py         # Security & drone-safety rules engine with cross-frame state
  indexer.py       # SQLite + FTS5 frame-by-frame indexer
  qa_agent.py      # One-sentence patrol summary & follow-up Q&A agent
  simulator.py     # Multi-scenario docked drone patrol simulator
  models.py        # Pydantic data schemas
  static/          # Dark-mode SOC dashboard (HTML/CSS/JS)
tests/
  test_agent.py    # End-to-end & unit test suite
docs/
  FEATURE_SPEC.md
  ARCHITECTURE.md
  REPORT.md
  VIDEO_WALKTHROUGH_SCRIPT.md
```
