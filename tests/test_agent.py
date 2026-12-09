from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.models import QueryRequest, TelemetryPacket, VideoFrameInput
from app.pipeline import DroneSecurityPipeline


def test_truck_logged_correctly_and_repeated_entry_tracked() -> None:
    pipe = DroneSecurityPipeline(db_path=":memory:")
    frames = pipe.get_frames("patrol_24h")

    garage_frame = next(f for f in frames if f.timestamp == "12:00")
    assert "Blue Ford F150" in garage_frame.summary_log
    assert "garage" in garage_frame.summary_log

    # Query all truck/F150 events via the frame-by-frame index
    truck_hits = pipe.query(QueryRequest(q="Ford F150"))
    assert len(truck_hits) == 3

    # Repeated vehicle alert should fire on the later entry
    alerts = pipe.get_alerts("patrol_24h")
    assert any(a.rule_id == "SEC_REPEATED_VEHICLE" for a in alerts)
    pipe.close()


def test_alert_raised_at_midnight_for_loitering() -> None:
    pipe = DroneSecurityPipeline(db_path=":memory:")
    alerts = pipe.get_alerts("patrol_24h")

    midnight_alerts = [
        a for a in alerts
        if a.rule_id == "SEC_AFTER_HOURS_LOITERING" and a.timestamp.startswith("00:")
    ]
    assert len(midnight_alerts) >= 1
    assert "main gate" in midnight_alerts[0].message.lower()
    pipe.close()


def test_frame_indexing_by_time_and_object() -> None:
    pipe = DroneSecurityPipeline(db_path=":memory:")

    # Filter by time window (08:00 to 12:00)
    morning = pipe.query(QueryRequest(start_time="08:00", end_time="12:00"))
    assert len(morning) == 4
    assert all("08:00" <= r.timestamp <= "12:00" for r in morning)

    # Filter by object
    vehicles = pipe.query(QueryRequest(object_filter="vehicle"))
    assert len(vehicles) == 4
    pipe.close()


def test_emergency_fire_and_low_battery_rules() -> None:
    pipe = DroneSecurityPipeline(db_path=":memory:")
    pipe.run_scenario("emergency_response")
    alerts = pipe.get_alerts("emergency_response")
    rule_ids = {a.rule_id for a in alerts}

    assert "SAFETY_FIRE_SMOKE" in rule_ids
    assert "DRONE_LOW_BATTERY" in rule_ids
    assert "SEC_UNATTENDED_OBJECT" in rule_ids
    pipe.close()


def test_follow_up_qa_and_one_sentence_summary() -> None:
    pipe = DroneSecurityPipeline(db_path=":memory:")
    summary = pipe.get_summary("patrol_24h")
    assert summary.total_frames == 10
    assert "patrol frames" in summary.one_sentence_summary

    qa_objects = pipe.ask("What objects were in the video?")
    assert "Blue Ford F150" in qa_objects.answer
    assert len(qa_objects.supporting_frames) > 0

    qa_midnight = pipe.ask("What alerts happened at midnight?")
    assert "loitering" in qa_midnight.answer.lower()
    pipe.close()


def test_custom_dynamic_frame_injection() -> None:
    pipe = DroneSecurityPipeline(db_path=":memory:")
    custom = [
        VideoFrameInput(
            frame_id=1,
            description="Person climbing fence into restricted zone.",
            telemetry=TelemetryPacket(
                timestamp="01:15",
                location="restricted_warehouse",
                battery_pct=15.0,
                altitude_m=50.0,
            ),
        )
    ]
    records = pipe.process_batch("custom_test", custom)
    rule_ids = {a.rule_id for a in records[0].alerts}
    assert "SEC_PERIMETER_BREACH" in rule_ids
    assert "SEC_RESTRICTED_ZONE" in rule_ids
    assert "DRONE_LOW_BATTERY" in rule_ids
    assert "DRONE_ALTITUDE_CEILING" in rule_ids
    pipe.close()


def test_api_endpoints() -> None:
    client = TestClient(app)

    res_health = client.get("/api/health")
    assert res_health.status_code == 200
    assert res_health.json()["status"] == "ok"

    res_frames = client.get("/api/frames", params={"q": "Ford"})
    assert res_frames.status_code == 200
    assert len(res_frames.json()) >= 1

    res_ask = client.post("/api/ask", json={"question": "What objects were in the video?"})
    assert res_ask.status_code == 200
    assert "Blue Ford F150" in res_ask.json()["answer"]
