from __future__ import annotations

import os
import re
from typing import List, Tuple

from app.models import DetectedObject, VideoFrameInput


COLORS = ("blue", "red", "white", "black", "dark", "silver", "gray", "grey", "yellow", "green")
VEHICLE_MODELS = (
    ("ford f150", "Ford F150"),
    ("ford f-150", "Ford F150"),
    ("pickup truck", "Pickup Truck"),
    ("delivery van", "Delivery Van"),
    ("truck", "Truck"),
    ("van", "Van"),
    ("suv", "SUV"),
    ("sedan", "Sedan"),
    ("car", "Car"),
)


def _extract_color(text: str, anchor: str) -> str:
    pattern = rf"\b({'|'.join(COLORS)})\s+(?:\w+\s+)?{re.escape(anchor)}\b"
    match = re.search(pattern, text)
    if match:
        return match.group(1).capitalize()
    for color in COLORS:
        if re.search(rf"\b{color}\b", text):
            return color.capitalize()
    return ""


def extract_objects(description: str) -> List[DetectedObject]:
    """Parse structured objects and attributes from a frame description."""
    text = description.lower()
    objects: List[DetectedObject] = []
    seen_canonical = set()

    # 1. Vehicles (prefer specific make/model over generic truck/car)
    for raw_key, display_name in VEHICLE_MODELS:
        if re.search(rf"\b{re.escape(raw_key)}\b", text):
            color = _extract_color(text, raw_key.split()[0])
            canonical = f"{color} {display_name}".strip()
            # Avoid adding generic "Truck" if "Ford F150" or "Pickup Truck" was already matched
            if any(o.category == "vehicle" and raw_key in ("truck", "van", "car") for o in objects):
                continue
            if canonical not in seen_canonical:
                attrs = [color.lower()] if color else []
                if "truck" in text or "f150" in text:
                    attrs.append("truck")
                objects.append(
                    DetectedObject(
                        label=display_name,
                        category="vehicle",
                        attributes=attrs,
                        canonical_name=canonical,
                        confidence=0.95,
                    )
                )
                seen_canonical.add(canonical)
            break

    # 2. People
    if any(k in text for k in ("person", "intruder", "courier", "guard", "driver")):
        role = "Person"
        attrs = []
        if "guard" in text:
            role = "Security Guard"
            attrs.append("authorized")
        elif "courier" in text:
            role = "Delivery Courier"
            attrs.append("delivery")
        elif "driver" in text:
            role = "Driver"
        elif "unidentified" in text:
            role = "Unidentified Person"
            attrs.append("unidentified")
        if "backpack" in text:
            attrs.append("backpack")
        if "crowbar" in text:
            attrs.append("crowbar")
        objects.append(
            DetectedObject(
                label=role,
                category="person",
                attributes=attrs,
                canonical_name=role,
                confidence=0.93,
            )
        )

    # 3. Packages / Objects
    if any(k in text for k in ("package", "toolbox", "crates")):
        label = "Package" if "package" in text else ("Toolbox" if "toolbox" in text else "Crates")
        attrs = ["unattended"] if ("unattended" in text or "suspicious" in text) else []
        objects.append(
            DetectedObject(
                label=label,
                category="package",
                attributes=attrs,
                canonical_name=f"{'Unattended ' if attrs else ''}{label}".strip(),
                confidence=0.89,
            )
        )

    # 4. Hazards
    if any(k in text for k in ("smoke", "fire", "sparks", "hotspot")):
        label = "Fire / Thermal Hotspot" if any(k in text for k in ("fire", "sparks", "hotspot")) else "Smoke Plume"
        objects.append(
            DetectedObject(
                label=label,
                category="hazard",
                attributes=["thermal"],
                canonical_name=label,
                confidence=0.96,
            )
        )

    return objects


def detect_activity(description: str) -> str:
    text = description.lower()
    if any(k in text for k in ("climbing", "scaling", "crowbar", "breach")):
        return "perimeter_breach"
    if "loiter" in text or "testing gate latch" in text:
        return "loitering"
    if any(k in text for k in ("smoke", "fire", "sparks")):
        return "hazard_detected"
    if "enter" in text:
        return "entering"
    if "exit" in text or "departs" in text:
        return "exiting"
    if "parked" in text or "idling" in text:
        return "parked"
    if "patrol" in text:
        return "patrolling"
    if "placing" in text or "unloading" in text:
        return "delivery"
    if "clear" in text:
        return "clear"
    return "observed"


def build_summary_log(
    frame: VideoFrameInput,
    objects: List[DetectedObject],
    activity: str,
) -> str:
    """Produce a concise, human-readable event log line."""
    loc = frame.telemetry.location.replace("_", " ")
    ts = frame.telemetry.timestamp
    if not objects:
        return f"No objects detected at {loc}, {ts} (area clear)."

    primary = objects[0].canonical_name
    verb_map = {
        "entering": "entered",
        "exiting": "exited",
        "loitering": "loitering at",
        "perimeter_breach": "breaching perimeter at",
        "hazard_detected": "detected at",
        "parked": "spotted at",
        "delivery": "active at",
        "patrolling": "patrolling",
    }
    verb = verb_map.get(activity, "spotted at")
    if verb in ("entered", "exited", "patrolling"):
        return f"{primary} {verb} {loc}, {ts}."
    return f"{primary} {verb} {loc}, {ts}."


def analyze_frame(frame: VideoFrameInput) -> Tuple[List[DetectedObject], str, str]:
    """Analyze a single video frame + telemetry packet."""
    objects = extract_objects(frame.description)
    activity = detect_activity(frame.description)
    summary_log = build_summary_log(frame, objects, activity)
    return objects, activity, summary_log


def is_llm_configured() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))
