from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class Severity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class DockStatus(str, Enum):
    DOCKED = "docked"
    AIRBORNE = "airborne"
    RETURNING = "returning"
    CHARGING = "charging"


class TelemetryPacket(BaseModel):
    timestamp: str = Field(..., description="Timestamp in HH:MM or ISO-8601 format")
    location: str = Field(..., description="Named property zone, e.g. main_gate, garage, perimeter_north")
    latitude: float = Field(default=18.5204)
    longitude: float = Field(default=73.8567)
    altitude_m: float = Field(default=15.0, ge=0.0)
    battery_pct: float = Field(default=92.0, ge=0.0, le=100.0)
    speed_mps: float = Field(default=2.5, ge=0.0)
    heading_deg: float = Field(default=90.0, ge=0.0, le=360.0)
    dock_status: DockStatus = Field(default=DockStatus.AIRBORNE)


class VideoFrameInput(BaseModel):
    frame_id: int = Field(..., ge=1)
    description: str = Field(..., min_length=1)
    telemetry: TelemetryPacket
    camera_mode: str = Field(default="RGB", description="RGB or Thermal")


class DetectedObject(BaseModel):
    label: str
    category: str  # vehicle, person, hazard, package, animal, other
    attributes: List[str] = Field(default_factory=list)
    canonical_name: str
    confidence: float = Field(default=0.92, ge=0.0, le=1.0)


class AlertEvent(BaseModel):
    alert_id: str
    frame_id: int
    timestamp: str
    location: str
    rule_id: str
    severity: Severity
    title: str
    message: str
    recommendation: str
    related_entities: List[str] = Field(default_factory=list)


class IndexedFrameRecord(BaseModel):
    frame_id: int
    scenario_id: str
    timestamp: str
    location: str
    camera_mode: str
    raw_description: str
    summary_log: str
    activity: str
    objects: List[DetectedObject] = Field(default_factory=list)
    telemetry: TelemetryPacket
    alerts: List[AlertEvent] = Field(default_factory=list)


class EntitySightingSummary(BaseModel):
    canonical_name: str
    category: str
    sightings: int
    zones: List[str]
    first_seen: str
    last_seen: str


class PatrolSummary(BaseModel):
    scenario_id: str
    total_frames: int
    total_alerts: int
    high_or_critical_alerts: int
    one_sentence_summary: str
    recommendations: List[str]
    recurring_entities: List[EntitySightingSummary]


class QueryRequest(BaseModel):
    q: Optional[str] = None
    object_filter: Optional[str] = None
    location: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    only_alerts: bool = False


class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=2)


class QuestionResponse(BaseModel):
    question: str
    answer: str
    supporting_frames: List[int] = Field(default_factory=list)
    mode: str = Field(default="deterministic")


class RunScenarioRequest(BaseModel):
    scenario_id: str = Field(default="patrol_24h")


class CustomFrameBatchRequest(BaseModel):
    scenario_id: str = Field(default="custom_session")
    frames: List[VideoFrameInput]


class HealthResponse(BaseModel):
    status: str
    active_scenario: str
    indexed_frames: int
    total_alerts: int
    llm_enabled: bool
    metadata: Dict[str, Any] = Field(default_factory=dict)
