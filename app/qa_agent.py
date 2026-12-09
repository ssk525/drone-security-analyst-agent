from __future__ import annotations

import os
from typing import List

from app.models import (
    EntitySightingSummary,
    IndexedFrameRecord,
    PatrolSummary,
    QuestionResponse,
    Severity,
)


def build_patrol_summary(
    scenario_id: str,
    records: List[IndexedFrameRecord],
    entities: List[EntitySightingSummary],
) -> PatrolSummary:
    all_alerts = [a for rec in records for a in rec.alerts]
    high_or_crit = [a for a in all_alerts if a.severity in (Severity.HIGH, Severity.CRITICAL)]

    if not records:
        one_sentence = "No patrol frames have been indexed yet."
    else:
        top_entity = entities[0].canonical_name if entities else "no notable objects"
        if high_or_crit:
            lead_alert = high_or_crit[0]
            one_sentence = (
                f"Across {len(records)} patrol frames, the drone tracked {len(entities)} distinct "
                f"entities (led by {top_entity}) and raised {len(all_alerts)} alerts, most urgently "
                f"{lead_alert.title.lower()} at {lead_alert.location.replace('_', ' ')} ({lead_alert.timestamp})."
            )
        elif all_alerts:
            one_sentence = (
                f"Across {len(records)} patrol frames, the drone logged {len(entities)} entities "
                f"(led by {top_entity}) and flagged {len(all_alerts)} advisory alerts with no critical breaches."
            )
        else:
            one_sentence = (
                f"Across {len(records)} patrol frames, the property remained secure with "
                f"{len(entities)} routine entities observed and zero security alerts."
            )

    recommendations: List[str] = []
    for alert in high_or_crit + [a for a in all_alerts if a not in high_or_crit]:
        if alert.recommendation not in recommendations:
            recommendations.append(alert.recommendation)
        if len(recommendations) >= 4:
            break
    if not recommendations:
        recommendations.append("Continue scheduled autonomous dock patrols; no immediate action required.")

    return PatrolSummary(
        scenario_id=scenario_id,
        total_frames=len(records),
        total_alerts=len(all_alerts),
        high_or_critical_alerts=len(high_or_crit),
        one_sentence_summary=one_sentence,
        recommendations=recommendations,
        recurring_entities=entities,
    )


def answer_question(
    question: str,
    records: List[IndexedFrameRecord],
    entities: List[EntitySightingSummary],
) -> QuestionResponse:
    """Answer follow-up questions grounded in indexed frames, alerts, and entity memory."""
    q = question.strip()
    q_lower = q.lower()

    if not records:
        return QuestionResponse(
            question=q,
            answer="No frames are currently indexed. Run a patrol scenario first.",
            supporting_frames=[],
        )

    # Optional OpenAI enhancement when API key is explicitly provided
    if os.getenv("OPENAI_API_KEY"):
        llm_answer = _try_openai_answer(q, records, entities)
        if llm_answer is not None:
            return llm_answer

    # 1. "What objects were in the video?"
    if any(k in q_lower for k in ("what objects", "list objects", "which objects", "detected objects")):
        if not entities:
            return QuestionResponse(question=q, answer="No objects were detected in this patrol.", supporting_frames=[])
        parts = [f"{e.canonical_name} ({e.sightings}x)" for e in entities]
        frames = [r.frame_id for r in records if r.objects]
        return QuestionResponse(
            question=q,
            answer=f"Detected objects across the patrol: {', '.join(parts)}.",
            supporting_frames=frames,
        )

    # 2. Alert / security incident questions
    if any(k in q_lower for k in ("alert", "incident", "threat", "breach", "loiter", "midnight", "danger")):
        matched_frames = [
            r for r in records
            if r.alerts and (
                "midnight" not in q_lower
                or r.timestamp.startswith("00:")
                or r.timestamp.startswith("23:")
            )
        ]
        if not matched_frames:
            return QuestionResponse(
                question=q,
                answer="No matching security alerts were raised in this patrol.",
                supporting_frames=[],
            )
        lines = []
        for r in matched_frames:
            for a in r.alerts:
                lines.append(f"[{a.severity.value.upper()}] {a.message} Recommendation: {a.recommendation}")
        return QuestionResponse(
            question=q,
            answer=" ".join(lines),
            supporting_frames=[r.frame_id for r in matched_frames],
        )

    # 3. Vehicle / truck / Ford F150 / count questions
    if any(k in q_lower for k in ("how many", "count", "truck", "f150", "ford", "vehicle", "van", "suv")):
        matched_entities = [
            e for e in entities
            if e.category == "vehicle"
            and (
                "vehicle" in q_lower
                or "truck" in q_lower
                or any(tok in e.canonical_name.lower() for tok in q_lower.split())
            )
        ]
        matched_frames = [
            r for r in records
            if any(
                o.category == "vehicle"
                and (
                    "vehicle" in q_lower
                    or "truck" in q_lower
                    or o.canonical_name.lower() in q_lower
                    or any(tok in o.canonical_name.lower() for tok in q_lower.split() if len(tok) > 2)
                )
                for o in r.objects
            )
        ]
        if matched_entities:
            details = "; ".join(
                f"{e.canonical_name} appeared {e.sightings} time(s) across {', '.join(z.replace('_', ' ') for z in e.zones)} "
                f"(first at {e.first_seen}, last at {e.last_seen})"
                for e in matched_entities
            )
            return QuestionResponse(
                question=q,
                answer=details + ".",
                supporting_frames=[r.frame_id for r in matched_frames],
            )

    # 4. Summary / overview question
    if any(k in q_lower for k in ("summary", "summarize", "overview", "what happened")):
        summary = build_patrol_summary(records[0].scenario_id, records, entities)
        return QuestionResponse(
            question=q,
            answer=summary.one_sentence_summary,
            supporting_frames=[r.frame_id for r in records],
        )

    # 5. General keyword match across indexed frames
    keywords = [w.strip("?.,!") for w in q_lower.split() if len(w.strip("?.,!")) >= 3]
    scored = []
    for r in records:
        haystack = f"{r.timestamp} {r.location} {r.raw_description} {r.summary_log}".lower()
        score = sum(1 for kw in keywords if kw in haystack)
        if score > 0:
            scored.append((score, r))
    scored.sort(key=lambda x: -x[0])

    if scored:
        top_records = [r for _, r in scored[:3]]
        answer = " ".join(f"Frame {r.frame_id} ({r.timestamp}, {r.location.replace('_', ' ')}): {r.summary_log}" for r in top_records)
        return QuestionResponse(
            question=q,
            answer=answer,
            supporting_frames=[r.frame_id for r in top_records],
        )

    return QuestionResponse(
        question=q,
        answer=(
            f"I searched all {len(records)} indexed frames but found no direct match for '{q}'. "
            "Try asking about detected objects, trucks/vehicles, alerts, or specific zones like main gate."
        ),
        supporting_frames=[],
    )


def _try_openai_answer(
    question: str,
    records: List[IndexedFrameRecord],
    entities: List[EntitySightingSummary],
) -> QuestionResponse | None:
    try:
        from openai import OpenAI

        client = OpenAI()
        context_lines = [
            f"Frame {r.frame_id} | {r.timestamp} | {r.location} | {r.summary_log} | Alerts: {[a.message for a in r.alerts]}"
            for r in records
        ]
        prompt = (
            "You are a Drone Security Analyst Agent. Answer the user's question concisely using ONLY "
            "the patrol log below.\n\n"
            + "\n".join(context_lines)
            + f"\n\nQuestion: {question}"
        )
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=220,
        )
        text = (resp.choices[0].message.content or "").strip()
        if text:
            return QuestionResponse(
                question=question,
                answer=text,
                supporting_frames=[r.frame_id for r in records],
                mode="openai",
            )
    except Exception:
        return None
    return None
