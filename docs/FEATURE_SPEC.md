# Feature Specification: Drone Security Analyst Agent

## 1. Value to a Property Owner

Docked autonomous drones can patrol large commercial or residential properties around the clock, but raw video feeds and telemetry logs overwhelm human operators. The **Drone Security Analyst Agent** turns continuous drone patrols into actionable security intelligence:

- **Immediate Threat Detection**: Flags after-hours loitering, perimeter breaches, restricted-zone access, and fire/smoke hazards in real time with concrete operator recommendations.
- **Cross-Patrol Memory**: Connects events separated by hours (e.g., recognizing that a `Blue Ford F150` entered twice today) instead of treating every frame in isolation.
- **Instant Post-Incident Search**: Replaces hours of manual video scrubbing with sub-second frame-by-frame queries by time window, zone, or object type.
- **Drone Health & Safety Awareness**: Monitors battery and altitude telemetry alongside visual feeds to recommend automated Return-to-Dock (RTH) before a safety incident occurs.

## 2. Key Requirements

1. **Synchronized Telemetry & Frame Processing**
   - Ingest timestamped video frame descriptions (`RGB` and `Thermal`) paired with drone telemetry (`location`, GPS coordinates, `altitude_m`, `battery_pct`, `dock_status`).
   - Extract structured entities (vehicles with color/make/model, people, packages, hazards) and generate concise human-readable event logs (e.g., `"Blue Ford F150 spotted at garage, 12:00."`).

2. **Rule-Based & Context-Aware Alerting**
   - Maintain cross-frame state for recurring entities and consecutive loitering streaks.
   - Emit prioritized alerts (`critical`, `high`, `medium`) with actionable recommendations for security incidents and drone safety thresholds.

3. **Frame-by-Frame Indexing, Summary & Follow-Up Q&A**
   - Persist every analyzed frame into an indexed store (`SQLite + FTS5`) supporting queries by time range, zone, object type, and natural-language keywords.
   - Provide a one-sentence executive summary of each patrol and answer follow-up questions grounded in indexed frame evidence.
