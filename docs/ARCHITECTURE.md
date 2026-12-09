# System Architecture: Drone Security Analyst Agent

## 1. High-Level Data Pipeline

```mermaid
flowchart LR
    A[Docked Drone Stream\nTelemetry + Video Frames] --> B[Frame Analyzer\nObject & Activity Extraction]
    B --> C[Cross-Frame State\nEntity Counts & Loiter Streaks]
    C --> D[Rules Engine\nSecurity & Drone Safety Alerts]
    B --> E[SQLite + FTS5\nFrame-by-Frame Index]
    D --> E
    E --> F[Summary & Q&A Agent\nGrounded Retrieval + Optional LLM]
    E --> G[SOC Web Dashboard\nFastAPI + Live Query UI]
    F --> G
```

## 2. Core Components

- **Ingestion (`app/simulator.py`, `app/main.py`)**: Accepts either pre-built patrol scenarios (`patrol_24h`, `midnight_intrusion`, `emergency_response`) or live/custom JSON frame batches via `/api/frames/ingest` and `/api/frames/append`.
- **Analysis (`app/analyzer.py`)**: Parses structured `DetectedObject` instances (category, color/attributes, canonical name), classifies activity, and emits standardized logs.
- **Cross-Frame Memory & Rules (`app/rules.py`)**: Tracks per-entity sighting counts and per-zone loitering streaks across the patrol timeline. Evaluates 8 deterministic security and drone-safety rules.
- **Indexing (`app/indexer.py`)**: Stores structured telemetry/object JSON in SQLite alongside an `FTS5` virtual table for fast full-text and filtered queries (`q`, `object_filter`, `location`, `start_time`, `end_time`, `only_alerts`).
- **Summary & Follow-Up Q&A (`app/qa_agent.py`)**: Generates a one-sentence patrol summary, deduplicated operator recommendations, and answers follow-up questions with supporting frame citations. Supports optional OpenAI LLM synthesis when `OPENAI_API_KEY` is configured.

## 3. Scaling to Production Fleets

To scale this prototype from a single docked drone to a multi-site fleet:

1. **Streaming Ingestion**: Replace synchronous HTTP batching with Kafka / Redpanda topics partitioned by `site_id` and `drone_id`.
2. **Edge + Cloud Vision**: Run lightweight object detection (e.g., TensorRT YOLO / RT-DETR) on the drone or dock edge box to filter empty frames, sending only keyframe crops + metadata to a cloud VLM (e.g., Qwen2.5-VL / GPT-4o) for semantic captioning.
3. **Hybrid Vector + Relational Indexing**: Upgrade SQLite FTS5 to PostgreSQL (`pgvector` + `TimescaleDB`) or OpenSearch so operators can run both exact time/geofence filters and semantic visual similarity searches (CLIP/SigLIP embeddings) across millions of frames.
4. **Alert Deduplication & Dispatch**: Route alerts through a stateful incident manager (webhook/Slack/PagerDuty/VMS) with cooldown windows to prevent alert fatigue.
