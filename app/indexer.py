from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from app.models import (
    AlertEvent,
    DetectedObject,
    EntitySightingSummary,
    IndexedFrameRecord,
    QueryRequest,
    TelemetryPacket,
)


class FrameIndexer:
    """SQLite + FTS5 frame-by-frame indexer for fast time, object, zone, and text queries."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS frames (
                scenario_id TEXT NOT NULL,
                frame_id INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                location TEXT NOT NULL,
                camera_mode TEXT NOT NULL,
                raw_description TEXT NOT NULL,
                summary_log TEXT NOT NULL,
                activity TEXT NOT NULL,
                objects_json TEXT NOT NULL,
                telemetry_json TEXT NOT NULL,
                alerts_json TEXT NOT NULL,
                object_tokens TEXT NOT NULL,
                has_alert INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (scenario_id, frame_id)
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS frames_fts USING fts5(
                scenario_id UNINDEXED,
                frame_id UNINDEXED,
                timestamp,
                location,
                raw_description,
                summary_log,
                object_tokens,
                alerts_text
            );
            """
        )
        self.conn.commit()

    def clear_scenario(self, scenario_id: str) -> None:
        cur = self.conn.cursor()
        cur.execute("DELETE FROM frames WHERE scenario_id = ?", (scenario_id,))
        cur.execute("DELETE FROM frames_fts WHERE scenario_id = ?", (scenario_id,))
        self.conn.commit()

    def index_frame(self, record: IndexedFrameRecord) -> None:
        object_tokens = " ".join(
            [
                f"{o.canonical_name} {o.label} {o.category} {' '.join(o.attributes)}"
                for o in record.objects
            ]
        ).strip()
        alerts_text = " ".join(f"{a.title} {a.message} {a.severity.value}" for a in record.alerts)

        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT OR REPLACE INTO frames (
                scenario_id, frame_id, timestamp, location, camera_mode,
                raw_description, summary_log, activity,
                objects_json, telemetry_json, alerts_json, object_tokens, has_alert
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.scenario_id,
                record.frame_id,
                record.timestamp,
                record.location,
                record.camera_mode,
                record.raw_description,
                record.summary_log,
                record.activity,
                json.dumps([o.model_dump() for o in record.objects]),
                record.telemetry.model_dump_json(),
                json.dumps([a.model_dump() for a in record.alerts]),
                object_tokens.lower(),
                1 if record.alerts else 0,
            ),
        )
        cur.execute(
            "DELETE FROM frames_fts WHERE scenario_id = ? AND frame_id = ?",
            (record.scenario_id, record.frame_id),
        )
        cur.execute(
            """
            INSERT INTO frames_fts (
                scenario_id, frame_id, timestamp, location,
                raw_description, summary_log, object_tokens, alerts_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.scenario_id,
                record.frame_id,
                record.timestamp,
                record.location,
                record.raw_description,
                record.summary_log,
                object_tokens,
                alerts_text,
            ),
        )
        self.conn.commit()

    def _row_to_record(self, row: sqlite3.Row) -> IndexedFrameRecord:
        return IndexedFrameRecord(
            frame_id=row["frame_id"],
            scenario_id=row["scenario_id"],
            timestamp=row["timestamp"],
            location=row["location"],
            camera_mode=row["camera_mode"],
            raw_description=row["raw_description"],
            summary_log=row["summary_log"],
            activity=row["activity"],
            objects=[DetectedObject(**o) for o in json.loads(row["objects_json"])],
            telemetry=TelemetryPacket.model_validate_json(row["telemetry_json"]),
            alerts=[AlertEvent(**a) for a in json.loads(row["alerts_json"])],
        )

    def get_all_frames(self, scenario_id: str) -> List[IndexedFrameRecord]:
        cur = self.conn.cursor()
        cur.execute(
            "SELECT * FROM frames WHERE scenario_id = ? ORDER BY frame_id ASC",
            (scenario_id,),
        )
        return [self._row_to_record(r) for r in cur.fetchall()]

    def query_frames(self, scenario_id: str, req: QueryRequest) -> List[IndexedFrameRecord]:
        sql = "SELECT f.* FROM frames f WHERE f.scenario_id = ?"
        params: List[object] = [scenario_id]

        if req.q and req.q.strip():
            # Sanitize FTS query tokens
            tokens = [t.strip() for t in req.q.replace('"', "").split() if t.strip()]
            fts_query = " OR ".join(f'"{t}"*' for t in tokens)
            sql += (
                " AND f.frame_id IN ("
                "SELECT frame_id FROM frames_fts WHERE scenario_id = ? AND frames_fts MATCH ?"
                ")"
            )
            params.extend([scenario_id, fts_query])

        if req.object_filter and req.object_filter.strip():
            sql += " AND f.object_tokens LIKE ?"
            params.append(f"%{req.object_filter.strip().lower()}%")

        if req.location and req.location.strip():
            sql += " AND LOWER(f.location) LIKE ?"
            params.append(f"%{req.location.strip().lower()}%")

        if req.start_time and req.start_time.strip():
            sql += " AND f.timestamp >= ?"
            params.append(req.start_time.strip())

        if req.end_time and req.end_time.strip():
            sql += " AND f.timestamp <= ?"
            params.append(req.end_time.strip())

        if req.only_alerts:
            sql += " AND f.has_alert = 1"

        sql += " ORDER BY f.frame_id ASC"
        cur = self.conn.cursor()
        cur.execute(sql, params)
        return [self._row_to_record(r) for r in cur.fetchall()]

    def get_entity_summaries(self, scenario_id: str) -> List[EntitySightingSummary]:
        records = self.get_all_frames(scenario_id)
        agg: Dict[str, Dict[str, object]] = {}
        for rec in records:
            for obj in rec.objects:
                key = obj.canonical_name
                if key not in agg:
                    agg[key] = {
                        "canonical_name": key,
                        "category": obj.category,
                        "sightings": 0,
                        "zones": [],
                        "first_seen": rec.timestamp,
                        "last_seen": rec.timestamp,
                    }
                agg[key]["sightings"] = int(agg[key]["sightings"]) + 1
                zones: List[str] = agg[key]["zones"]  # type: ignore[assignment]
                if rec.location not in zones:
                    zones.append(rec.location)
                agg[key]["last_seen"] = rec.timestamp

        summaries = [EntitySightingSummary(**v) for v in agg.values()]
        summaries.sort(key=lambda s: (-s.sightings, s.canonical_name))
        return summaries

    def close(self) -> None:
        self.conn.close()
