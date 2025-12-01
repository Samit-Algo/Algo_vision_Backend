App Cloud (Primary App Backend)
===============================

Responsibilities
----------------
- User registration and login
- Organization and team management
- Jetson device onboarding
- Camera onboarding
- Agent creation and lifecycle endpoints
- Alerts and notifications management
- App dashboard data aggregation
- Auth tokens and session management
- Billing (future-ready)
- Live stream URL generation (P2P/TURN/Cloud gateway)
- Event history access

Suggested Structure
-------------------
- `api/` REST/WebSocket endpoints implementing `common/api` contracts
- `services/` domain services (orgs, onboarding, agents, alerts, billing)
- `notifications/` push/email/webhook integrations
- `streaming/` URL generation, session brokering, TURN/P2P negotiation
- `storage/` repositories and integrations (db, cache, object storage)
- `config/` environment and runtime configuration
- `tests/` unit/integration tests


