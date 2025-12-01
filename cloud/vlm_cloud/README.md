VLM Cloud (Vision-Language Reasoning)
=====================================

Responsibilities
----------------
- Frame-level reasoning and descriptions
- “Explain what’s happening” in videos/frames
- High-level reasoning for agents and workflows
- Uncertain-frame validation and double checking
- Chat-based Q&A grounded on video/image context
- Behavior/activity interpretation

Suggested Structure
-------------------
- `api/` endpoints for reasoning, chat, and streaming/batch interfaces
- `models/` prompts, safety, routing, and configuration
- `services/` orchestration and reasoning pipelines
- `adapters/` backends to specific model providers/engines
- `storage/` logs, prompts, audit trails
- `config/` environment and provider settings
- `tests/` unit/integration tests


