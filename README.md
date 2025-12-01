Algo Vision Backend
===================

A unified hybrid backend supporting both Jetson edge deployments and cloud-only deployments with a consistent API, shared schemas, and a common agent framework. The goal is identical behavior across web and mobile clients, regardless of where inference runs.


Top-level Structure
-------------------
- `common/` shared, deployment-agnostic building blocks used by both backends
- `jetson_edge/` on-device, low-latency video analytics using TensorRT/YOLO
- `cloud/` cloud services for auth, org/team management, device onboarding, cloud inference, and optional event backup


How the Modules Fit Together
----------------------------
- `common/api/`: Unified API contracts (OpenAPI/JSON Schema). Both `jetson_edge` and `cloud` implement these same contracts so clients work identically in both modes.
- `common/models/`: Core domain entities (camera, detection, activity, alert, agent state). These are pure business objects, independent of transport or storage.
- `common/schemas/`: DTOs and validation schemas used at API and event boundaries. These map to/from `common/models`.
- `common/events/`: Canonical event definitions (detections, tracks, activities, alerts, agent updates) to keep producers and consumers decoupled and versioned.
- `common/inference_adapters/`: Abstractions for inference providers (local TensorRT YOLO vs. remote VLM). Pipelines depend on these interfaces, not concrete runtimes.
- `common/agents/`: Shared agent framework primitives (agent lifecycle, memory, tool interfaces, execution graph). Both edge and cloud agents extend these.
- `common/clients/`: Reusable clients for external services (e.g., `vlm/` for the cloud VLM microservice). Edge and cloud use the same client and contracts.
- `common/utils/`: Cross-cutting utilities (config, logging, tracing, metrics, time/video helpers).

- `jetson_edge/api/`: Local REST/WebSocket endpoints for live streaming, analytics, alerts, and device status.
- `jetson_edge/pipelines/`: Real-time pipelines: object detection (YOLO TensorRT), pose estimation, activity recognition, event generation. On uncertainty, selected frames are optionally sent to cloud VLM via `common/clients/vlm`.
- `jetson_edge/services/`: Rule evaluation, alerting, device onboarding, and local caches. Uses shared schemas and events from `common/`.
- `jetson_edge/adapters/`: GStreamer/RTSP ingest, hardware accelerators, TensorRT engine loading.
- `jetson_edge/streaming/`: RTSP/WebRTC serving, muxing, transcoding, snapshots.
- `jetson_edge/trt_engines/`: TensorRT engine artifacts metadata (binary artifacts stored outside git).
- `jetson_edge/agents/`: Edge-hosted agents built on `common/agents`.
- `jetson_edge/config/`: Device and pipeline configuration (sources, thresholds, uncertainty rules).

- `cloud/api/`: Endpoints for auth, organization/team management, device onboarding, analytics access, and event backup retrieval—following `common/api` contracts.
- `cloud/pipelines/`: Cloud GPU inference using the same pipeline interfaces and `common/inference_adapters`. Optional VLM fallback for ambiguous cases.
- `cloud/services/`: Business services such as event handling, alerts, model update distribution, and backups.
- `cloud/workers/`: Asynchronous jobs for uploaded video analysis, report generation, and maintenance tasks.
- `cloud/streaming/`: Live stream ingest/egress (RTSP/WebRTC), transcoding, adaptive delivery.
- `cloud/services/vlm/`: The shared cloud VLM microservice consumed by both edge and cloud via `common/clients/vlm`.
- `cloud/agents/`: Cloud-hosted agents using `common/agents`.
- `cloud/storage/`: Storage abstractions and repositories (object store, databases, message brokers).
- `cloud/config/`: Environment and runtime configuration.


Unified Behavior Across Deployment Modes
----------------------------------------
Jetson Mode (edge-first):
1) Ingest: Camera → `jetson_edge/adapters` (RTSP/GStreamer).
2) Inference: `jetson_edge/pipelines` use `common/inference_adapters` to run local YOLO TensorRT for detection, with optional pose/activity modules.
3) Uncertainty Handling: Low-confidence cases forward selected frames to the cloud VLM via `common/clients/vlm`, receiving refined labels/reasoning.
4) Events: Pipelines publish standardized events (`common/events`) consumed by `jetson_edge/services` (rules/alerts) and exposed via `jetson_edge/api`.
5) Clients: Web/Mobile connect directly to Jetson for live streaming, analytics, alerts, and device health. Cloud is still used for auth, org/team, onboarding, model updates, and optional event backup.

Cloud Mode (cloud-first):
1) Ingest: Customer cameras stream directly to `cloud/streaming`.
2) Inference: `cloud/pipelines` use the same abstractions from `common/inference_adapters` (GPU-backed). Ambiguity optionally triggers VLM reasoning.
3) Events: Standardized `common/events` flow into `cloud/services` for rules/alerts and into storage for analytics/backup.
4) Clients: Web/Mobile call `cloud/api` for streaming access, analytics, alerts, and management.

Consistency:
- Both modes implement the same `common/api` contracts and emit the same `common/events` schemas. Clients and agents behave identically in either mode.
- The choice of runtime (TensorRT vs. GPU cloud vs. VLM) is hidden behind `common/inference_adapters`.


AI Agent Framework
------------------
- Agents are created from chat (similar to “agent mode”). Each agent has its own memory, tools, and execution state.
- Shared primitives live in `common/agents`. Edge and cloud host their own agent implementations (`jetson_edge/agents`, `cloud/agents`) that plug into local pipelines and services.
- Agents can run workflows like camera monitoring, rule-based detection, custom analysis, and report generation, consuming `common/events` and using `common/clients`.


Live Video Q&A and Uploaded Video Analysis
------------------------------------------
- Live Video Q&A: Queries against active camera feeds route to the active pipeline (edge or cloud). Answers can include VLM reasoning when enabled.
- Uploaded Video Analysis: Files are processed frame-by-frame via the same pipeline abstractions. In cloud mode, long-running analysis typically runs in `cloud/workers`.


Versioning and Contracts
------------------------
- API and event schemas are versioned under `common/api` and `common/events`. Changes must be backwards compatible or versioned explicitly.
- DTOs in `common/schemas` map to domain models in `common/models`. Mappers live at the boundary (API/services), not inside models.
- Adapters in `common/inference_adapters` define stable interfaces to swap runtimes without touching business logic.


Typical Development Workflows
-----------------------------
- Add a new detection/event type:
  1) Define/extend models in `common/models`.
  2) Add/extend schemas in `common/schemas` and update OpenAPI in `common/api`.
  3) Add/extend event contracts in `common/events`.
  4) Update pipelines (`jetson_edge/pipelines` and/or `cloud/pipelines`) to emit the new events.
  5) Update services/agents to consume the new events.

- Introduce a new inference runtime:
  1) Add a new adapter under `common/inference_adapters`.
  2) Wire it into `jetson_edge/pipelines` and/or `cloud/pipelines` via configuration.
  3) If remote, add a client under `common/clients` and expose a service (e.g., in `cloud/services`).

- Add an agent tool/workflow:
  1) Define the tool interface in `common/agents`.
  2) Implement edge/cloud-specific behavior in `jetson_edge/agents` or `cloud/agents`.
  3) Expose results through the unified API/events.


Deployment Notes
----------------
- Jetson artifacts (`jetson_edge/trt_engines`) should be stored in external artifact repositories; keep only metadata in git.
- Use environment-driven configuration in `jetson_edge/config` and `cloud/config` to select pipelines, thresholds, and VLM usage.
- Centralized logging/metrics/tracing patterns should come from `common/utils` and be consistent across services.


Where to Start
--------------
1) Finalize the initial `common/api` (OpenAPI v1) and `common/events` contracts.
2) Implement `common/clients/vlm` and stub the `cloud/services/vlm` endpoints.
3) Add baseline pipelines in `jetson_edge/pipelines` and `cloud/pipelines` using `common/inference_adapters`.
4) Stand up minimal `jetson_edge/api` and `cloud/api` that strictly follow `common/api` contracts.


