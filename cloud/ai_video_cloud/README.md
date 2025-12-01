AI Video Processing Cloud
=========================

Architecture (mirrors Jetson agent)
-----------------------------------
- agents/
  - `agents_runner.py` — Orchestrator: fetch config, start publishers and agent workers
  - `agent_worker.py` — Per-agent processing (YOLO, rules, event reporting)
- rule_engine/
  - `engine.py` — Rule evaluation core
  - `registry.py` — Rule registry and decorators (auto-loads built-ins)
  - rules/
    - `class_presence.py`, `class_count.py` — Built-in rules
- streaming/
  - `frame_hub.py` — One publisher per camera; shared-memory frames
- services/
  - `config_service.py` — Fetch device configuration from app_cloud
  - `agent_builder.py` — Convert configuration → agents
  - `event_reporter.py` — Report events back to app_cloud
- model/
  - `yolov8n.pt` — Hardcoded YOLOv8 model

Processing flow
---------------
1) Runner pulls `/devices/{device_id}/configuration` from `app_cloud`.
2) Groups agents by `camera_id` and launches one `CameraPublisher` per camera at max requested FPS.
3) Starts one worker per agent (`agents/agent_worker.py`), each sampling shared frames and running YOLO.
4) Rules are evaluated via `rule_engine/engine.py`.
5) When a rule triggers, the worker annotates the frame (filtered by the triggering class) and posts the event to `app_cloud`.

Run
---
```bash
set API_BASE_URL=http://localhost:8000
set DEVICE_ID=DEV-...
set DEVICE_TOKEN=...
python -m cloud.ai_video_cloud.agents.agents_runner
```

Notes
-----
- Requires `ultralytics` for YOLO and `av` for RTSP frame hub.
- Event images include only the triggering class, full resolution, JPEG quality 90.

