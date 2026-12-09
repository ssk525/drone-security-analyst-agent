from __future__ import annotations

from typing import Dict, List
from app.models import DockStatus, TelemetryPacket, VideoFrameInput


SCENARIO_CATALOG: Dict[str, Dict[str, str]] = {
    "patrol_24h": {
        "name": "24-Hour Property Patrol",
        "description": (
            "Full-day autonomous patrol covering routine deliveries, repeated vehicle entry "
            "(Blue Ford F150), evening perimeter checks, and midnight loitering at the main gate."
        ),
    },
    "midnight_intrusion": {
        "name": "Midnight Perimeter Breach",
        "description": (
            "Thermal night-watch sequence with an unidentified person scaling the north fence, "
            "entering a restricted warehouse zone, and triggering critical alerts."
        ),
    },
    "emergency_response": {
        "name": "Emergency Smoke & Low-Battery RTH",
        "description": (
            "Safety-focused run featuring unattended package detection, smoke near the generator "
            "yard, and an automated low-battery return-to-dock recommendation."
        ),
    },
}


def get_scenario_frames(scenario_id: str) -> List[VideoFrameInput]:
    if scenario_id == "patrol_24h":
        return _patrol_24h_frames()
    if scenario_id == "midnight_intrusion":
        return _midnight_intrusion_frames()
    if scenario_id == "emergency_response":
        return _emergency_response_frames()
    raise ValueError(f"Unknown scenario_id: {scenario_id}")


def _patrol_24h_frames() -> List[VideoFrameInput]:
    return [
        VideoFrameInput(
            frame_id=1,
            description="Dock hatch open; property driveway clear with no vehicles or people.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="08:00",
                location="drone_dock",
                latitude=18.5204,
                longitude=73.8567,
                altitude_m=2.0,
                battery_pct=100.0,
                speed_mps=0.0,
                heading_deg=0.0,
                dock_status=DockStatus.DOCKED,
            ),
        ),
        VideoFrameInput(
            frame_id=2,
            description="Blue Ford F150 pickup truck entering through main gate.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="08:15",
                location="main_gate",
                latitude=18.5209,
                longitude=73.8571,
                altitude_m=18.0,
                battery_pct=96.0,
                speed_mps=4.2,
                heading_deg=85.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=3,
            description="Delivery courier in yellow vest placing a cardboard package at front porch.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="10:30",
                location="front_porch",
                latitude=18.5206,
                longitude=73.8569,
                altitude_m=14.0,
                battery_pct=89.0,
                speed_mps=1.5,
                heading_deg=110.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=4,
            description="Blue Ford F150 spotted parked near garage bay doors.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="12:00",
                location="garage",
                latitude=18.5205,
                longitude=73.8565,
                altitude_m=16.0,
                battery_pct=83.0,
                speed_mps=2.0,
                heading_deg=180.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=5,
            description="White delivery van exiting main gate onto access road.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="14:45",
                location="main_gate",
                latitude=18.5209,
                longitude=73.8571,
                altitude_m=18.0,
                battery_pct=78.0,
                speed_mps=3.5,
                heading_deg=90.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=6,
            description="Blue Ford F150 entering main gate for a second time today.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="17:20",
                location="main_gate",
                latitude=18.5209,
                longitude=73.8571,
                altitude_m=17.5,
                battery_pct=71.0,
                speed_mps=3.8,
                heading_deg=88.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=7,
            description="Security guard patrolling east perimeter fence with flashlight.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="21:10",
                location="perimeter_east",
                latitude=18.5211,
                longitude=73.8576,
                altitude_m=20.0,
                battery_pct=64.0,
                speed_mps=3.0,
                heading_deg=140.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=8,
            description="Unidentified person loitering near main gate holding a dark backpack.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="00:01",
                location="main_gate",
                latitude=18.5209,
                longitude=73.8571,
                altitude_m=15.0,
                battery_pct=58.0,
                speed_mps=0.6,
                heading_deg=92.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=9,
            description="Same person still loitering at main gate and testing gate latch.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="00:04",
                location="main_gate",
                latitude=18.5209,
                longitude=73.8571,
                altitude_m=12.0,
                battery_pct=55.0,
                speed_mps=0.2,
                heading_deg=92.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=10,
            description="Person departs south along access road; main gate clear.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="00:08",
                location="main_gate",
                latitude=18.5209,
                longitude=73.8571,
                altitude_m=18.0,
                battery_pct=52.0,
                speed_mps=2.4,
                heading_deg=190.0,
                dock_status=DockStatus.RETURNING,
            ),
        ),
    ]


def _midnight_intrusion_frames() -> List[VideoFrameInput]:
    return [
        VideoFrameInput(
            frame_id=1,
            description="Thermal sweep of north perimeter shows clear fence line.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="23:40",
                location="perimeter_north",
                latitude=18.5215,
                longitude=73.8568,
                altitude_m=22.0,
                battery_pct=90.0,
                speed_mps=4.0,
                heading_deg=0.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=2,
            description="Dark SUV idling outside north perimeter fence with headlights off.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="23:55",
                location="perimeter_north",
                latitude=18.5216,
                longitude=73.8569,
                altitude_m=20.0,
                battery_pct=86.0,
                speed_mps=1.2,
                heading_deg=10.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=3,
            description="Person climbing over north perimeter fence into restricted zone.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="00:03",
                location="perimeter_north",
                latitude=18.5215,
                longitude=73.8568,
                altitude_m=15.0,
                battery_pct=83.0,
                speed_mps=0.5,
                heading_deg=15.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=4,
            description="Person moving toward restricted warehouse loading bay.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="00:05",
                location="restricted_warehouse",
                latitude=18.5212,
                longitude=73.8564,
                altitude_m=14.0,
                battery_pct=80.0,
                speed_mps=2.8,
                heading_deg=230.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=5,
            description="Person loitering beside restricted warehouse door with crowbar.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="00:07",
                location="restricted_warehouse",
                latitude=18.5212,
                longitude=73.8564,
                altitude_m=12.0,
                battery_pct=77.0,
                speed_mps=0.3,
                heading_deg=235.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
    ]


def _emergency_response_frames() -> List[VideoFrameInput]:
    return [
        VideoFrameInput(
            frame_id=1,
            description="Red pickup truck parked near loading dock; driver unloading crates.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="15:10",
                location="loading_dock",
                latitude=18.5208,
                longitude=73.8562,
                altitude_m=18.0,
                battery_pct=42.0,
                speed_mps=2.0,
                heading_deg=270.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=2,
            description="Unattended metal toolbox and suspicious package left beside main gate.",
            camera_mode="RGB",
            telemetry=TelemetryPacket(
                timestamp="15:18",
                location="main_gate",
                latitude=18.5209,
                longitude=73.8571,
                altitude_m=16.0,
                battery_pct=31.0,
                speed_mps=1.0,
                heading_deg=90.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=3,
            description="Dense gray smoke plume rising from generator yard.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="15:24",
                location="generator_yard",
                latitude=18.5203,
                longitude=73.8561,
                altitude_m=24.0,
                battery_pct=21.0,
                speed_mps=4.5,
                heading_deg=310.0,
                dock_status=DockStatus.AIRBORNE,
            ),
        ),
        VideoFrameInput(
            frame_id=4,
            description="Thermal hotspot and fire sparks visible near backup generator.",
            camera_mode="Thermal",
            telemetry=TelemetryPacket(
                timestamp="15:26",
                location="generator_yard",
                latitude=18.5203,
                longitude=73.8561,
                altitude_m=25.0,
                battery_pct=16.0,
                speed_mps=0.5,
                heading_deg=310.0,
                dock_status=DockStatus.RETURNING,
            ),
        ),
    ]
