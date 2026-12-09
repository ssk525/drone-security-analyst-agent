# Technical Report: Drone Security Analyst Agent

## 1. Problem Framing & Approach
Docked autonomous drones generate continuous streams of video and telemetry. A useful security analyst agent must do three things reliably:
1. **Perceive & Log**: Convert raw frames + telemetry into structured entities and concise event logs.
2. **Reason Over Time**: Maintain cross-frame memory so repeated vehicle entries and multi-frame loitering are caught automatically.
3. **Retrieve & Explain**: Index every frame so operators can search by time/object/zone and ask follow-up questions without scrubbing video.

## 2. Architecture & Design Decisions
- **FastAPI + Vanilla JS SOC Dashboard**: Chosen over heavier frontend frameworks so the prototype has zero build-step friction, fast cold starts, and clean one-click deployment to Render/Docker.
- **SQLite + FTS5 Frame Indexer**: Provides ACID storage, zero external infrastructure overhead for the prototype, and sub-millisecond full-text + structured filtering (`time`, `zone`, `object`, `alerts`).
- **Deterministic Core + Optional LLM Upgrade**: Core entity extraction, rule evaluation, and grounded Q&A run deterministically with zero API latency or hallucination risk; setting `OPENAI_API_KEY` seamlessly enables LLM-synthesized Q&A over the retrieved frame context.

## 3. Assumptions
- Simulated video frames are represented as structured text descriptions paired with `RGB`/`Thermal` camera modes and drone telemetry (`latitude`, `longitude`, `altitude_m`, `battery_pct`, `dock_status`).
- After-hours window is defined as `22:00–05:00` local site time; low-battery RTH threshold is `20%`; safe patrol altitude ceiling is `45m`.

## 4. Testing & Validation
Automated `pytest` suite (`tests/test_agent.py`) verifies:
- Vehicle logging (`Blue Ford F150 spotted at garage, 12:00.`) and repeated-entry detection across the 24-hour patrol.
- Midnight loitering alert escalation across consecutive frames at `main_gate`.
- Frame-by-frame indexing queries by time range (`08:00–12:00`) and object category (`vehicle`).
- Emergency scenarios: smoke/fire hazard, unattended package, perimeter breach, restricted zone intrusion, low battery, and altitude ceiling violations.
- Live dynamic frame injection and FastAPI endpoint contracts.

## 5. Scalability & Next Steps
- **Edge VLM/Detector Integration**: Pair an edge detector on the drone dock with a VLM for real video frame captioning.
- **Multimodal Vector Search**: Add CLIP/SigLIP embeddings in `pgvector` alongside SQL/FTS5 for visual similarity queries.
- **Multi-Drone Fleet Coordination**: Partition streams by `site_id` and add automatic handoff when one drone returns to dock to charge.
