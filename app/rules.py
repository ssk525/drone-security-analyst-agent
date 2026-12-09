from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set

from app.models import AlertEvent, DetectedObject, Severity, VideoFrameInput


RESTRICTED_ZONES: Set[str] = {"restricted_warehouse", "server_room", "vault_yard"}
LOW_BATTERY_THRESHOLD = 20.0
MAX_SAFE_ALTITUDE_M = 45.0


@dataclass
class TrackerState:
    entity_counts: Dict[str, int]
    loiter_streaks: Dict[str, int]


def parse_hour(timestamp: str) -> int:
    """Extract hour (0-23) from HH:MM or ISO timestamp."""
    cleaned = timestamp.strip()
    if "T" in cleaned:
        cleaned = cleaned.split("T", 1)[1]
    parts = cleaned.split(":")
    try:
        return int(parts[0]) % 24
    except (ValueError, IndexError):
        return 12


def is_after_hours(timestamp: str) -> bool:
    hour = parse_hour(timestamp)
    return hour >= 22 or hour < 5


def evaluate_rules(
    frame: VideoFrameInput,
    objects: List[DetectedObject],
    activity: str,
    state: TrackerState,
) -> List[AlertEvent]:
    """Evaluate security and drone-safety rules against the current frame and cross-frame state."""
    alerts: List[AlertEvent] = []
    desc_lower = frame.description.lower()
    loc = frame.telemetry.location
    ts = frame.telemetry.timestamp
    after_hours = is_after_hours(ts)

    def add_alert(
        rule_id: str,
        severity: Severity,
        title: str,
        message: str,
        recommendation: str,
        entities: List[str],
    ) -> None:
        alerts.append(
            AlertEvent(
                alert_id=f"ALT-{frame.frame_id:03d}-{len(alerts) + 1}",
                frame_id=frame.frame_id,
                timestamp=ts,
                location=loc,
                rule_id=rule_id,
                severity=severity,
                title=title,
                message=message,
                recommendation=recommendation,
                related_entities=entities,
            )
        )

    person_objs = [o for o in objects if o.category == "person"]
    vehicle_objs = [o for o in objects if o.category == "vehicle"]
    hazard_objs = [o for o in objects if o.category == "hazard"]

    # Rule 1: Fire or smoke hazard (immediate critical safety alert)
    if hazard_objs or any(k in desc_lower for k in ("smoke", "fire", "flame", "sparks")):
        add_alert(
            rule_id="SAFETY_FIRE_SMOKE",
            severity=Severity.CRITICAL,
            title="Fire / Smoke Hazard Detected",
            message=f"Thermal/visual hazard detected at {loc.replace('_', ' ')}, {ts}.",
            recommendation="Trigger site fire alarm, notify emergency responders, and maintain safe hover distance.",
            entities=[o.canonical_name for o in hazard_objs] or ["smoke/fire"],
        )

    # Rule 2: Perimeter breach (climbing fence / forcing entry)
    if any(k in desc_lower for k in ("climbing", "scaling", "breach", "crowbar", "forcing")):
        add_alert(
            rule_id="SEC_PERIMETER_BREACH",
            severity=Severity.CRITICAL,
            title="Active Perimeter Breach",
            message=f"Unauthorized entry attempt at {loc.replace('_', ' ')}, {ts}.",
            recommendation="Dispatch security response immediately, lock adjacent access points, and keep drone tracking target.",
            entities=[o.canonical_name for o in person_objs] or ["intruder"],
        )

    # Rule 3: Restricted zone intrusion
    if loc in RESTRICTED_ZONES and person_objs:
        add_alert(
            rule_id="SEC_RESTRICTED_ZONE",
            severity=Severity.CRITICAL,
            title="Restricted Zone Intrusion",
            message=f"Person detected inside {loc.replace('_', ' ')}, {ts}.",
            recommendation="Verify staff credentials; if unauthorized, dispatch guard and activate spotlight/siren.",
            entities=[o.canonical_name for o in person_objs],
        )

    # Rule 4: After-hours loitering (tracks persistence across consecutive frames)
    is_loitering = "loiter" in desc_lower or activity == "loitering" or "testing gate latch" in desc_lower
    if person_objs and is_loitering:
        state.loiter_streaks[loc] = state.loiter_streaks.get(loc, 0) + 1
        streak = state.loiter_streaks[loc]
        if after_hours or streak >= 2:
            sev = Severity.CRITICAL if streak >= 2 and after_hours else Severity.HIGH
            suffix = f" (persisted across {streak} frames)" if streak >= 2 else ""
            add_alert(
                rule_id="SEC_AFTER_HOURS_LOITERING",
                severity=sev,
                title="Loitering Detected" + (" (After Hours)" if after_hours else ""),
                message=f"Person loitering at {loc.replace('_', ' ')}, {ts}{suffix}.",
                recommendation="Switch to thermal zoom, issue audio warning from dock speaker, and alert night watch.",
                entities=[o.canonical_name for o in person_objs],
            )
    else:
        state.loiter_streaks[loc] = 0

    # Rule 5: Unattended or suspicious package
    if any(k in desc_lower for k in ("unattended", "suspicious package", "abandoned")):
        add_alert(
            rule_id="SEC_UNATTENDED_OBJECT",
            severity=Severity.MEDIUM,
            title="Unattended Object Near Access Point",
            message=f"Unattended item reported at {loc.replace('_', ' ')}, {ts}.",
            recommendation="Keep perimeter clear and request on-site guard visual verification.",
            entities=["unattended package"],
        )

    # Rule 6: Repeated vehicle entry tracking
    for vehicle in vehicle_objs:
        count = state.entity_counts.get(vehicle.canonical_name, 0)
        if count >= 2 and any(k in desc_lower for k in ("enter", "second", "again", "gate")):
            add_alert(
                rule_id="SEC_REPEATED_VEHICLE",
                severity=Severity.MEDIUM,
                title="Repeated Vehicle Activity",
                message=f"{vehicle.canonical_name} spotted {count} times today (latest at {loc.replace('_', ' ')}, {ts}).",
                recommendation="Cross-check vehicle plate against authorized visitor/fleet list.",
                entities=[vehicle.canonical_name],
            )

    # Rule 7: Drone safety — low battery
    if frame.telemetry.battery_pct <= LOW_BATTERY_THRESHOLD:
        add_alert(
            rule_id="DRONE_LOW_BATTERY",
            severity=Severity.HIGH,
            title="Drone Low Battery — Return to Dock",
            message=f"Drone battery at {frame.telemetry.battery_pct:.0f}% over {loc.replace('_', ' ')}, {ts}.",
            recommendation="Initiate automated Return-to-Dock (RTH) and hand over monitoring to fixed perimeter cameras.",
            entities=["drone_telemetry"],
        )

    # Rule 8: Drone safety — altitude ceiling
    if frame.telemetry.altitude_m > MAX_SAFE_ALTITUDE_M:
        add_alert(
            rule_id="DRONE_ALTITUDE_CEILING",
            severity=Severity.MEDIUM,
            title="Altitude Ceiling Exceeded",
            message=f"Drone altitude {frame.telemetry.altitude_m:.1f}m exceeds {MAX_SAFE_ALTITUDE_M:.0f}m limit at {ts}.",
            recommendation="Descend to permitted patrol altitude envelope.",
            entities=["drone_telemetry"],
        )

    return alerts
