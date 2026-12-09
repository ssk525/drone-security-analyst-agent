# 5-Minute Voiceover Script — Drone Security Analyst Agent

> **Timing guide**: ~700–750 words total (~145 words/minute = ~5 minutes).
> **Split**: ~4 minutes live demo (80%) + ~1 minute engineering process & testing (20%).

---

## [0:00 – 0:30] Intro & Problem Statement (On Dashboard Home)

"Hi everyone, I'm Saswat. Today I'm walking you through my prototype for the **Drone Security Analyst Agent**.

The core problem is straightforward: a docked autonomous drone can patrol a property 24/7, but raw video frames and telemetry streams quickly overwhelm a human operator. My agent ingests synchronized drone telemetry—like GPS zone, altitude, battery, and RGB or thermal camera mode—alongside video frame descriptions. It extracts structured entities, keeps cross-frame memory across the entire patrol, raises real-time security and safety alerts, indexes every frame in SQLite FTS5, and lets an operator ask natural-language follow-up questions."

---

## [0:30 – 1:30] 24-Hour Property Patrol, Summary & Cross-Frame Memory

*(Show the top KPI strip, Executive Summary, and Cross-Frame Entity Memory panel on the right.)*

"Right now we're looking at the **24-Hour Property Patrol** scenario. Across the top, we see 10 indexed frames, 3 alerts, 2 high or critical alerts, and 7 tracked entities.

Right below that is the **one-sentence executive summary** generated from the full patrol: it immediately tells the property owner what happened—how many entities were tracked, the lead recurring entity, and the most urgent alert—followed by deduplicated **Recommended Actions**.

If you look at the **Cross-Frame Entity Memory** panel on the right, you can see why stateful reasoning matters. Instead of treating each frame in isolation, the agent tracks the **Blue Ford F150** across 3 separate sightings—entering the main gate at 08:15, parked at the garage at 12:00, and entering the main gate again at 17:20—and automatically raises a repeated-vehicle advisory so security can verify it against the authorized visitor list."

---

## [1:30 – 2:30] Frame-by-Frame Indexing & Search

*(Click into the search bar on the left panel.)*

"Next, let's test the **frame-by-frame index**, which is backed by SQLite and an FTS5 full-text search virtual table.

If an operator wants to see all truck activity, I can type `Ford F150` and hit **Query**—and instantly we get the exact 3 frames with their timestamps, zones, altitude, battery, and human-readable logs like *'Blue Ford F150 spotted at garage, 12:00.'*

Let me hit **Reset** and filter by time window instead—say `08:00` to `12:00`—and we get only the morning patrol frames.

Now I'll set the time window to `00:00` to `00:59` and toggle **Alerts only**. This isolates the two midnight thermal frames at `00:01` and `00:04` where an unidentified person is loitering near the main gate and testing the latch. Notice that because the agent tracks consecutive loitering streaks per zone, it escalates the second frame from **HIGH** to **CRITICAL** and recommends switching to thermal zoom and issuing an audio warning."

---

## [2:30 – 3:30] Follow-Up Q&A, Emergency Scenario & Live Injection

*(Scroll to **Ask the Analyst Agent** on the right.)*

"For follow-up investigation, I built an interactive Q&A panel grounded directly in the indexed frames. I'll click **'What objects were in the video?'**—it returns every tracked entity with sighting counts and cites the exact supporting frame IDs. If I ask **'What alerts were raised at midnight?'**, it summarizes the loitering alerts along with their recommended actions. Out of the box this runs deterministically with zero API latency, and if an `OPENAI_API_KEY` is configured, it seamlessly upgrades to LLM synthesis over the retrieved context.

Now let's switch the scenario dropdown at the top right to **Emergency Smoke & Low-Battery RTH** and click **Run Patrol**.

Immediately, the agent flags three different classes of risk: an unattended package at the main gate, a **CRITICAL** fire and smoke hazard at the generator yard, and a **HIGH** drone-safety alert because battery dropped to 16%—recommending an automated Return-to-Dock and handoff to fixed perimeter cameras.

Finally, to prove this handles dynamic inputs live, I'll use the **Inject Live Frame + Telemetry** form at the bottom right to submit a new event—for example, a person climbing the fence at `00:15`—and click **Process & Index Frame**. The index, alerts, and executive summary all update in real time."

---

## [3:30 – 4:00] Scalability

"To scale this from one docked drone to a multi-site fleet, I designed the pipeline to be cleanly decoupled: in production, we'd stream telemetry and keyframes through Kafka partitioned by `site_id`, run lightweight object detection at the dock edge to filter empty frames before calling a cloud VLM, and swap SQLite FTS5 for PostgreSQL with `pgvector` and TimescaleDB so operators can run both exact geofence/time filters and semantic visual search across millions of frames."

---

## [4:00 – 5:00] Engineering Process & Testing (20%)

*(Switch briefly to your IDE / terminal showing the project structure and running `pytest -v`.)*

"To wrap up, here's how I structured and verified the build. Before writing code, I broke the system into clean, single-responsibility modules: `models.py` for typed telemetry and frame schemas, `analyzer.py` for entity and activity extraction, `rules.py` for stateful security and drone-safety rules, `indexer.py` for SQLite FTS5 indexing, `qa_agent.py` for summaries and follow-up Q&A, and `pipeline.py` to orchestrate everything behind FastAPI.

As I iterated, I wrote an automated `pytest` suite in `tests/test_agent.py` covering vehicle logging, midnight loitering escalation, time and object queries, emergency scenarios, dynamic frame injection, and all API endpoints. In fact, running the tests caught a subtle substring bug where the word *'cardboard'* matched *'car'*—which I fixed with regex word-boundary matching.

*(Run `.venv/bin/pytest -v` in terminal.)*

All 7 tests pass cleanly. Thanks for watching!"
