from __future__ import annotations

from typing import Dict, List

from app.analyzer import analyze_frame
from app.indexer import FrameIndexer
from app.models import (
    AlertEvent,
    IndexedFrameRecord,
    PatrolSummary,
    QueryRequest,
    QuestionResponse,
    VideoFrameInput,
)
from app.qa_agent import answer_question, build_patrol_summary
from app.rules import TrackerState, evaluate_rules
from app.simulator import get_scenario_frames


class DroneSecurityPipeline:
    """End-to-end orchestrator: telemetry + frame ingestion -> analysis -> rules -> indexing -> Q&A."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.indexer = FrameIndexer(db_path=db_path)
        self.active_scenario: str = "patrol_24h"
        self.run_scenario(self.active_scenario)

    def run_scenario(self, scenario_id: str) -> List[IndexedFrameRecord]:
        frames = get_scenario_frames(scenario_id)
        return self.process_batch(scenario_id=scenario_id, frames=frames)

    def process_batch(
        self,
        scenario_id: str,
        frames: List[VideoFrameInput],
    ) -> List[IndexedFrameRecord]:
        self.indexer.clear_scenario(scenario_id)
        state = TrackerState(entity_counts={}, loiter_streaks={})
        results: List[IndexedFrameRecord] = []

        for frame in frames:
            objects, activity, summary_log = analyze_frame(frame)
            for obj in objects:
                state.entity_counts[obj.canonical_name] = (
                    state.entity_counts.get(obj.canonical_name, 0) + 1
                )

            alerts = evaluate_rules(frame, objects, activity, state)
            record = IndexedFrameRecord(
                frame_id=frame.frame_id,
                scenario_id=scenario_id,
                timestamp=frame.telemetry.timestamp,
                location=frame.telemetry.location,
                camera_mode=frame.camera_mode,
                raw_description=frame.description,
                summary_log=summary_log,
                activity=activity,
                objects=objects,
                telemetry=frame.telemetry,
                alerts=alerts,
            )
            self.indexer.index_frame(record)
            results.append(record)

        self.active_scenario = scenario_id
        return results

    def get_frames(self, scenario_id: str | None = None) -> List[IndexedFrameRecord]:
        sid = scenario_id or self.active_scenario
        return self.indexer.get_all_frames(sid)

    def get_alerts(self, scenario_id: str | None = None) -> List[AlertEvent]:
        records = self.get_frames(scenario_id)
        return [a for rec in records for a in rec.alerts]

    def query(self, req: QueryRequest, scenario_id: str | None = None) -> List[IndexedFrameRecord]:
        sid = scenario_id or self.active_scenario
        return self.indexer.query_frames(sid, req)

    def get_summary(self, scenario_id: str | None = None) -> PatrolSummary:
        sid = scenario_id or self.active_scenario
        records = self.indexer.get_all_frames(sid)
        entities = self.indexer.get_entity_summaries(sid)
        return build_patrol_summary(sid, records, entities)

    def ask(self, question: str, scenario_id: str | None = None) -> QuestionResponse:
        sid = scenario_id or self.active_scenario
        records = self.indexer.get_all_frames(sid)
        entities = self.indexer.get_entity_summaries(sid)
        return answer_question(question, records, entities)

    def close(self) -> None:
        self.indexer.close()
