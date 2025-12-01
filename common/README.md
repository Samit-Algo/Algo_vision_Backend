Common Module
==============

Purpose
-------
Holds all shared domain elements used by both `jetson_edge` and `cloud` backends to ensure a unified API, schemas, events, adapters, and agent logic across deployments.

Structure
---------
- `api/` unified API contracts (OpenAPI/JSON schemas, versioning)
- `models/` core domain models/entities
- `schemas/` request/response DTOs and validation (e.g., Pydantic/Marshmallow/Zod)
- `events/` event definitions and protocols (pub/sub contracts)
- `inference_adapters/` abstraction layer over local (TensorRT) and remote (VLM) inference
- `utils/` shared utilities (logging, config, metrics, tracing)
- `agents/` agent framework shared abstractions (memory, tools, execution graph)
- `clients/` client SDKs and external service clients (e.g., VLM client)

Conventions
-----------
- All interfaces and contracts must be deployment-agnostic.
- Strict semantic versioning on schemas and event contracts.
- No hardware or cloud-provider specifics here; use adapters/clients.


