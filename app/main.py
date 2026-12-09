from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.analyzer import is_llm_configured
from app.models import (
    AlertEvent,
    CustomFrameBatchRequest,
    HealthResponse,
    IndexedFrameRecord,
    PatrolSummary,
    QueryRequest,
    QuestionRequest,
    QuestionResponse,
    RunScenarioRequest,
    VideoFrameInput,
)
from app.pipeline import DroneSecurityPipeline
from app.simulator import SCENARIO_CATALOG


STATIC_DIR = Path(__file__).parent / "static"
DB_PATH = os.getenv("DRONE_DB_PATH", "data/drone_index.db")

app = FastAPI(
    title="Drone Security Analyst Agent",
    description="Autonomous docked-drone telemetry and video frame security analyst.",
    version="1.0.0",
)

pipeline = DroneSecurityPipeline(db_path=DB_PATH)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_dashboard() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    frames = pipeline.get_frames()
    alerts = pipeline.get_alerts()
    return HealthResponse(
        status="ok",
        active_scenario=pipeline.active_scenario,
        indexed_frames=len(frames),
        total_alerts=len(alerts),
        llm_enabled=is_llm_configured(),
        metadata={"scenarios": list(SCENARIO_CATALOG.keys())},
    )


@app.get("/api/scenarios")
def list_scenarios() -> Dict[str, Dict[str, str]]:
    return SCENARIO_CATALOG


@app.post("/api/scenarios/run", response_model=PatrolSummary)
def run_scenario(req: RunScenarioRequest) -> PatrolSummary:
    if req.scenario_id not in SCENARIO_CATALOG:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {req.scenario_id}")
    pipeline.run_scenario(req.scenario_id)
    return pipeline.get_summary(req.scenario_id)


@app.post("/api/frames/ingest", response_model=PatrolSummary)
def ingest_custom_batch(req: CustomFrameBatchRequest) -> PatrolSummary:
    if not req.frames:
        raise HTTPException(status_code=400, detail="At least one frame is required.")
    pipeline.process_batch(scenario_id=req.scenario_id, frames=req.frames)
    return pipeline.get_summary(req.scenario_id)


@app.post("/api/frames/append", response_model=IndexedFrameRecord)
def append_live_frame(frame: VideoFrameInput) -> IndexedFrameRecord:
    """Append a single live frame to the active scenario and re-evaluate context."""
    existing = pipeline.get_frames()
    all_inputs = [
        VideoFrameInput(
            frame_id=r.frame_id,
            description=r.raw_description,
            telemetry=r.telemetry,
            camera_mode=r.camera_mode,
        )
        for r in existing
    ]
    next_id = max((f.frame_id for f in all_inputs), default=0) + 1
    frame.frame_id = next_id
    all_inputs.append(frame)
    records = pipeline.process_batch(scenario_id=pipeline.active_scenario, frames=all_inputs)
    return records[-1]


@app.get("/api/summary", response_model=PatrolSummary)
def get_summary(scenario_id: Optional[str] = None) -> PatrolSummary:
    return pipeline.get_summary(scenario_id)


@app.get("/api/frames", response_model=List[IndexedFrameRecord])
def list_or_query_frames(
    q: Optional[str] = Query(default=None),
    object_filter: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    start_time: Optional[str] = Query(default=None),
    end_time: Optional[str] = Query(default=None),
    only_alerts: bool = Query(default=False),
    scenario_id: Optional[str] = Query(default=None),
) -> List[IndexedFrameRecord]:
    req = QueryRequest(
        q=q,
        object_filter=object_filter,
        location=location,
        start_time=start_time,
        end_time=end_time,
        only_alerts=only_alerts,
    )
    return pipeline.query(req, scenario_id=scenario_id)


@app.get("/api/alerts", response_model=List[AlertEvent])
def list_alerts(scenario_id: Optional[str] = None) -> List[AlertEvent]:
    return pipeline.get_alerts(scenario_id)


@app.post("/api/ask", response_model=QuestionResponse)
def ask_agent(req: QuestionRequest, scenario_id: Optional[str] = None) -> QuestionResponse:
    return pipeline.ask(req.question, scenario_id=scenario_id)
