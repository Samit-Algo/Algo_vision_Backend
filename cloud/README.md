Cloud Backend
=============

Purpose
-------
Cloud deployment comprised of three independent backend services for clean separation of concerns and scalability.

Top-level Services
------------------
- `app_cloud/` App Cloud: primary API for mobile/web apps (auth, orgs/teams, onboarding, agents, alerts, dashboard, tokens, billing, live stream URLs, event history)
- `ai_video_cloud/` AI Video Processing Cloud: GPU-heavy video intelligence (cloud inference pipelines, uploads processing, fallback, monitoring without Jetson, transcoding/recording, TURN support)
- `vlm_cloud/` VLM Cloud: vision-language reasoning and Q&A (frame-level reasoning, explanations, agent reasoning, uncertain-frame double-checking, chat Q&A)

Notes
-----
- Each service is deployable and scalable independently.
- All services follow contracts in `common/` (API schemas, events, DTOs, clients).
- Legacy single-folder structure (e.g., `api/`, `pipelines/`, `services/`, `workers/`, `streaming/`, `services/vlm/`) is superseded by the three-module layout below.

