# Gridmind – GitHub Copilot Instructions (v3)

This is the authoritative Copilot instruction set for Gridmind. It includes fixed decisions to avoid ambiguity. These rules are mandatory.

## 0. Fixed Decisions (No Further Clarification Needed)

- **Async vs Sync**: ALL plugin capability methods are async (awaitable). Core calls them with `await` and enforces timeouts.
- **Entry point group**: `gridmind.plugins`
- **Persistent root**: `/config`
- **DB path (MVP)**: `/config/app.db` (SQLite)
- **Drop-in plugins**: `/config/plugins/local`
- **Installed plugins** (optional): `/config/plugins/installed`
- **Plugin persistent data path**: `/config/plugins/data/{plugin_id}/{instance_id}/`
- **Plugin cache path** (optional): `/config/plugins/cache/{plugin_id}/`
- **Multiple instances**: YES. Users may create multiple instances per `plugin_id` (e.g., two Octopus accounts). `instance_id` is a core-generated UUID.
- **Encryption keys**: `GRIDMIND_DATA_KEY_FILE` preferred; else `GRIDMIND_DATA_KEYS` (comma-separated); else `GRIDMIND_DATA_KEY`.
- **HTTP timeout default**: `httpx`: total=30s (connect=5s, read=25s). Retries max 2 with exponential backoff for transient network errors.
- **Logging**: Python standard logging with structured fields via `extra=...`; secrets never logged.
- **Frontend**: React + TypeScript SPA (Vite). Built assets served by FastAPI from `/static`. No server-side templates.
- **Action execution model**: Actions are async. If operation may exceed 5s, return a `job_id` and run via core job runner; otherwise return immediate result.

## Decisions added to remove ambiguity

The following values are fixed for this project and must be used consistently:

- Plugin entry point group: `gridmind.plugins`
- Persistent root: `/config`
- Plugin drop-in dir: `/config/plugins/local`
- Plugin installed dir (optional): `/config/plugins/installed`
- Per-plugin persistent data dir: `/config/plugins/data/{plugin_id}/{instance_id}/`
- Per-plugin cache dir (optional): `/config/plugins/cache/{plugin_id}/`
- Primary encryption key env var: `GRIDMIND_DATA_KEYS` (comma-separated Fernet keys; first is active)
- Fallback encryption key env var: `GRIDMIND_DATA_KEY` (single Fernet key)
- Preferred encryption key file var: `GRIDMIND_DATA_KEY_FILE` (e.g., `/run/secrets/gridmind_data_key`)
- HTTP client timeout default: Total 30s (connect 5s, read 25s), retries max 2 with backoff
- Logging: Python standard logging; structured fields via `extra=dict`; never log secrets
- OIDC: Optional; any standards-compliant provider. Tested targets: Entra ID, Google, Auth0, Keycloak; PKCE required

## 1. Project Purpose

Gridmind is a local-first, security-focused power orchestration platform. It integrates pricing providers, smart devices, EV chargers, and other energy-related systems via plugins. All first-party integrations MUST be implemented as plugins, and the core MUST remain provider-agnostic.

## 2. Core Technology Stack

- Python 3.12+
- FastAPI backend
- Docker (single container)
- Persistence: SQLite (MVP) under `/config/app.db`
- Auth: Passkeys (WebAuthn / FIDO2). Optional OIDC.
- Encryption: App-layer encryption for sensitive fields.
- CI/CD: GitHub Actions builds multi-arch image to GHCR.

## 3. Persistence Rules (`/config`)

- ALL persistent data MUST be stored under `/config`.
- **Core owns the database schema**. Plugins MUST NOT create database tables.
- Plugins MUST store persistent files ONLY under `/config/plugins/data/{plugin_id}/{instance_id}/`
- The app MUST start cleanly with an empty `/config` directory and create required subfolders.
- Default paths:
  - DB: `/config/app.db`
  - Logs: `/config/logs/`
  - Plugins: `/config/plugins/`
- No persistent writes outside `/config` (no `/app`, no `/root`, no `/tmp` reliance).

## 4. Non‑Negotiable Security Rules

- NEVER introduce username/password auth. Passkeys or OIDC only.
- NEVER store secrets/tokens/credentials in plaintext. Encrypt at rest.
- Encryption keys MUST NOT be committed. Use `GRIDMIND_DATA_KEY(S)` or `GRIDMIND_DATA_KEY_FILE`.
- Decrypt secrets only in-memory and NEVER log them.
- Cookies must be Secure+HttpOnly+SameSite; require HTTPS in production.
- External API calls MUST use timeouts and bounded retries.
- Fail safe: when uncertain, turn things OFF / do nothing, never ON.
- Manual overrides ALWAYS take precedence over automation.

## 5. Plugin System (Required)

- Plugins are discovered via:
  1. Python entry points group: `gridmind.plugins`
  2. Drop-in folder: `/config/plugins/local` (importable packages)
- Plugins MUST NOT require special installation steps beyond `pip install` or dropping into local.
- Plugins MUST declare:
  - `plugin_id` (stable, lowercase, e.g. `'octopus'`, `'smartthings'`)
  - `name`, `version`
  - `capabilities` (list of dot-namespaced strings: `domain.capability.subcapability`)
    - Examples: `pricing.import`, `devices.switch`, `ev.charge_control`
  - a Pydantic config model (for auto-generated UI forms)
- Plugins MUST be pure integrations: no provider-specific logic in core.
- Plugins MUST NOT access encryption keys directly. Plugins use core secrets API.
- **Multiple instances**: Users can create multiple instances of the same `plugin_id` (e.g., two accounts). `instance_id` is generated by core as a UUID string.
- Plugins MUST store any plugin-owned persistent files ONLY under:
  `/config/plugins/data/{plugin_id}/{instance_id}/`

## 6. Required PluginBase Interface

ALL plugin methods below are ASYNC (`async def`) and must be awaitable.

Every plugin MUST implement these methods (names are fixed):

- `meta() -> PluginMeta`
- `config_model() -> type[pydantic.BaseModel]`
- `capabilities() -> list[str]`
- `async validate_config(cfg, core, instance_id) -> None` (raise on error)
- `async startup(core) -> None` (optional)
- `async shutdown() -> None` (optional)

Capability-specific methods (implement only those you advertise):

**Pricing:**
- `async fetch_prices(cfg, start_utc, end_utc) -> list[PriceInterval]`

**Devices:**
- `async list_entities(cfg) -> list[Entity]`
- `async poll(cfg) -> list[EntityState]`

**Actions:**
- `async list_actions(cfg) -> list[ActionDescriptor]`
- `async execute_action(cfg, action_id, params) -> ActionResult | JobQueued`

## 7. Normalized Models (Core-Owned)

Plugins MUST map their provider-specific data into these normalized core models.

### 7.1 PriceInterval (Normalized)

`PriceInterval` Pydantic model fields (fixed):

- `interval_start_utc: datetime` (timezone-aware, UTC)
- `interval_end_utc: datetime` (timezone-aware, UTC)
- `price_minor: int` (minor units; e.g. pence for GBP)
- `currency: str` (e.g. `'GBP'`)
- `unit: Literal['kWh']` (fixed for electricity pricing)
- `direction: Literal['import','export'] = 'import'`
- `region: Optional[str] = None`
- `tariff_code: Optional[str] = None`
- `meta: dict = {}` (raw provider refs; never secrets)

Rules:

- Never store floats for money.
- Never assume half-hourly; support arbitrary intervals.

### 7.2 Entity (Normalized)

Minimum normalized entity fields:

- `entity_id: str` (`plugin_id:external_id`)
- `kind: str` (switch, meter, thermostat, ev, battery, etc.)
- `name: str`
- `capabilities: list[str]`
- `state: dict` (current values)
- `updated_at_utc: datetime`

## 8. Core Secrets API (Plugins MUST use this)

Plugins MUST NOT handle encryption keys. Plugins MUST store and retrieve sensitive secrets (tokens, refresh tokens, API keys) ONLY via the core Secrets API.

Core exposes (names are fixed):

- `await core.secrets.set(instance_id: str, key: str, value: str) -> None`
- `await core.secrets.get(instance_id: str, key: str) -> str | None`
- `await core.secrets.delete(instance_id: str, key: str) -> None`
- `await core.secrets.list_keys(instance_id: str) -> list[str]`

Rules:

- Core encrypts values at rest using `GRIDMIND_DATA_KEY_FILE` / `GRIDMIND_DATA_KEYS` / `GRIDMIND_DATA_KEY`.
- Plugins receive decrypted values only in memory.
- Plugins MUST NEVER log secret values and MUST redact Authorization headers.

## 9. Configuration Lifecycle

**Storage:**

- Plugin configuration is stored in core DB as JSON.
- Sensitive values (tokens, API keys) are stored via `core.secrets` API (encrypted at rest).
- Non-sensitive config values are stored in the config JSON.

**Validation timing:**

`validate_config()` is called:

1. On UI 'Save' of integration instance configuration (must fail fast and show errors).
2. On application startup for every enabled integration instance (to detect broken configs early).
3. When a user presses 'Test connection' in UI (explicit validation).

If validation fails on startup:

- Core must mark the instance unhealthy and stop polling/actions for it until fixed.

## 10. Error Handling & Exceptions

Plugins MUST raise specific exception types so core can handle and report accurately.

Core defines (names are fixed):

- `PluginError(Exception)` # base
- `PluginConfigError(PluginError)` # invalid/missing config
- `PluginAuthError(PluginError)` # auth expired/invalid
- `PluginRateLimitError(PluginError)` # rate limited
- `PluginAPIError(PluginError)` # upstream API failure
- `PluginTemporaryError(PluginError)` # retryable network/timeout
- `PluginPermanentError(PluginError)` # not retryable

Rules:

- Do not return error dicts; raise exceptions.
- Core catches `PluginError` and translates to:
  - UI-friendly message
  - audit log entry
  - health status for the integration instance

## 11. Action Execution Model

Actions are async and may be:

A) **Immediate (fast)**: return `ActionResult` within 5 seconds.
B) **Long-running**: return `JobQueued(job_id=...)` and let core job runner execute.

Core provides:

- `await core.jobs.enqueue(instance_id, plugin_id, action_id, params) -> job_id`
- `await core.jobs.get(job_id) -> JobStatus`

Plugins should:

- Prefer immediate results for simple actions.
- Queue jobs for operations that may block (firmware calls, slow cloud APIs, multi-step workflows).

## 12. Webhooks & Inbound HTTP

Plugins that need to receive webhooks (e.g., push notifications from providers) use a single ingress pattern:

**Endpoint:** `POST /webhooks/{plugin_id}/{instance_id}`

Core:

- Verifies the request
- Routes to plugin's `async handle_webhook(request, cfg, instance_id) -> WebhookResponse`

Plugins MUST implement `handle_webhook()` if they advertise webhook capability.

## 13. Scheduling & Background Tasks

Plugins MUST NOT run background loops or threads.

For periodic tasks, plugins use core's scheduler API:

- `await core.scheduler.register_poll(instance_id, interval_seconds, callback)` - for regular polling
- `await core.scheduler.register_cron(instance_id, cron_expr, callback)` - for cron-style scheduling

Core manages execution, retries, and lifecycle.

## 14. Health Model

Core manages plugin instance health with three states:

- **healthy**: Operating normally
- **degraded**: Partial failures, retries in progress
- **unhealthy**: Disabled until issue resolved

Core automatically:

- Tracks error rates and response times
- Applies exponential backoff on transient errors
- Disables instances that consistently fail
- Re-enables after successful validation

Plugins should raise appropriate `PluginError` subclasses; core handles the rest.

## 15. Testing Strategy

Tests must be deterministic and fast by default.

Structure:

- `tests/core/...`
- `tests/plugins/{plugin_id}/...`
- `plugins/{plugin_id}/...` contains plugin code (first-party)
- Third-party plugins should ship their own tests in their repo.

Rules:

- Default tests use mocks (pytest + respx/httpx mocking).
- Integration tests are optional and must be explicitly enabled via env var: `GRIDMIND_INTEGRATION_TESTS=1`
- No real API calls in CI unless integration tests are enabled and secrets are provided.

## 16. Frontend Rules

Frontend is a React + TypeScript single-page app built with Vite.

- Source lives under `/ui`
- Build output goes to `/static` and is served by FastAPI
- UI forms are generated from Pydantic JSON Schema for plugin config models
- No server-side templating (no Jinja)

## 17. OIDC Guidance (Optional)

- OIDC is optional and additive to passkeys.
- Accept any standards-compliant OIDC provider.
- Must support:
  - PKCE
  - issuer allowlist
  - HTTPS-only redirect URIs in production
- Known-good targets: Microsoft Entra ID, Google, Auth0, Keycloak.

## 18. HTTP Client Rules

- Use `httpx.AsyncClient` with a standard timeout:
  - connect=5s, read=25s, total=30s
- Retries: max 2, exponential backoff (e.g., 0.5s, 1.5s) for transient network errors only.
- All outbound requests must set a user-agent identifying Gridmind and `plugin_id`.

## 19. Logging Rules

- Use Python standard logging.
- Prefer structured fields via `logger.info(msg, extra={'key': value})`.
- NEVER log:
  - access tokens, refresh tokens, API keys, auth headers
  - decrypted secrets
  - passkey challenges
- Redact sensitive headers and payload fragments.

## 20. Coding Standards

- Prefer explicit, readable code over clever abstractions.
- Pydantic models must be used for all external inputs.
- Avoid global state except for controlled registries.
- No silent failures. Errors must be explicit and logged.
- Logging must never include secrets or tokens.

## 21. Docker & Runtime Rules

- The container must run as non-root where feasible.
- No persistent writes outside `/config`.
- The application must start cleanly with an empty `/config` directory.
- Reasonable defaults must be auto-created on first run.

## 22. What Copilot Should Do When Unsure

- Ask for clarification rather than guessing.
- Default to extensible, plugin-based designs.
- Prefer safety, reversibility, and auditability.

## 23. Absolute Prohibitions

Copilot must NEVER:

- Add password-based auth
- Store secrets in plaintext
- Write persistent data outside `/config`
- Bake Octopus/Agile assumptions into core
- Let plugins access encryption keys
- Add cloud dependencies without explicit instruction
- Add hard-coded provider assumptions (e.g., Octopus-only, UK-only)
- Bypass the plugin system

**Failure to follow these instructions is a defect, not a suggestion.**
