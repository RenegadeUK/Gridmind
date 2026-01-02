# Gridmind Project Plan

This document tracks implementation phases, deliverables, and success criteria.

---

## Phase 1: Foundation & Core Plugin System

**Goal**: Establish project structure and core plugin architecture.

### Deliverables

1. **Project Configuration**
   - [x] `pyproject.toml` with dependencies (FastAPI, Pydantic, httpx, cryptography, pytest)
   - [x] `.gitignore` (Python, Docker, `/config`, IDE files)
   - [x] `Dockerfile` (Python 3.12+, non-root user, `/config` volume)
   - [x] `.dockerignore`
   - [x] Basic `README.md` with setup instructions

2. **Directory Structure**
   ```
   /core              # Core application code
   /plugins           # First-party plugins
   /tests             # Test suite
   /ui                # Frontend (placeholder for now)
   /config            # Runtime data (gitignored)
   ```

3. **Core Plugin System**
   - [x] `core/plugins/base.py` - `PluginBase` abstract class
   - [x] `core/plugins/models.py` - All normalized models:
     - `PluginMeta`, `PriceInterval`, `Entity`, `EntityState`
     - Exception types: `PluginError`, `PluginConfigError`, `PluginAuthError`, etc.
   - [x] `core/plugins/registry.py` - Plugin discovery (entry points + drop-in)
   - [ ] `core/plugins/loader.py` - Plugin instantiation and validation (merged into registry)

4. **Core Secrets API**
   - [x] `core/secrets.py` - Fernet-based encryption
   - [x] Environment variable handling (`GRIDMIND_DATA_KEY_FILE`, `GRIDMIND_DATA_KEYS`, `GRIDMIND_DATA_KEY`)
   - [x] API methods: `set()`, `get()`, `delete()`, `list_keys()`

5. **Database Foundation**
   - [x] `core/database.py` - SQLite connection management
   - [x] Initial schema: `plugin_instances` table
   - [x] Migration strategy (SQLAlchemy)

6. **Minimal FastAPI App**
   - [x] `core/app.py` - FastAPI application
   - [x] Startup: initialize `/config`, create subdirs, setup DB
   - [x] Serve static files from `/static` (placeholder)
   - [x] Health check endpoint: `GET /health`

### Success Criteria

- ✅ App starts cleanly with empty `/config` directory
- ✅ Creates required subdirectories on first run
- ✅ Discovers plugins from entry points
- ✅ Secrets API encrypts/decrypts values correctly
- ✅ Database initializes and schema is created
- ✅ Docker builds successfully
- ✅ `pytest tests/core` passes (basic unit tests)

### Testing Checklist

- [x] Test plugin discovery from entry points
- [x] Test plugin discovery from `/config/plugins/local`
- [x] Test secrets encryption round-trip
- [x] Test key rotation (multiple keys in `GRIDMIND_DATA_KEYS`)
- [ ] Test `/config` initialization (need to run app)
- [ ] Test database schema creation (need to run app)

---

## Phase 2: First Plugin (Octopus Agile)

**Goal**: Validate plugin system with real-world integration.

### Deliverables

1. **Octopus Plugin**
   - [ ] `plugins/octopus/__init__.py` - Plugin implementation
   - [ ] `plugins/octopus/client.py` - Octopus API client (httpx)
   - [ ] Entry point registration in `pyproject.toml`
   - [ ] Pydantic config model (API key, product code, tariff code, region)
   - [ ] Capability: `pricing.import`
   - [ ] Method: `async fetch_prices(cfg, start_utc, end_utc) -> list[PriceInterval]`

2. **Plugin Configuration API**
   - [ ] `POST /api/plugins/{plugin_id}/instances` - Create instance
   - [ ] `GET /api/plugins/{plugin_id}/instances/{instance_id}` - Get config
   - [ ] `PUT /api/plugins/{plugin_id}/instances/{instance_id}` - Update config
   - [ ] `DELETE /api/plugins/{plugin_id}/instances/{instance_id}` - Delete instance
   - [ ] `POST /api/plugins/{plugin_id}/instances/{instance_id}/validate` - Test connection

3. **Pricing Data Storage**
   - [ ] `pricing_intervals` table in database
   - [ ] API endpoint: `GET /api/pricing` - Query price data
   - [ ] Background task to fetch/update pricing data

### Success Criteria

- ✅ Octopus plugin discovered and loaded
- ✅ Config validation works (catches invalid API keys)
- ✅ Can create multiple Octopus instances with different configs
- ✅ `fetch_prices()` returns normalized `PriceInterval` objects
- ✅ API keys stored encrypted via secrets API
- ✅ Handles API errors gracefully (raises appropriate `PluginError` subclasses)
- ✅ Plugin tests pass with mocked API responses
- ✅ Optional integration test works with real Octopus API (when `GRIDMIND_INTEGRATION_TESTS=1`)

### Testing Checklist

- [ ] Mock Octopus API responses (pytest-httpx/respx)
- [ ] Test price normalization (half-hourly intervals → `PriceInterval`)
- [ ] Test error handling (401, 403, 429, 500)
- [ ] Test config validation (missing required fields)
- [ ] Test timeout enforcement
- [ ] Test retry logic on transient failures
- [ ] Integration test: fetch real data from Octopus API

---

## Phase 3: Job Runner & Scheduler

**Goal**: Support long-running actions and background tasks.

### Deliverables

1. **Job Runner**
   - [ ] `core/jobs.py` - Job queue and execution
   - [ ] `jobs` table in database (job_id, status, result, error, timestamps)
   - [ ] API methods: `enqueue()`, `get()`, `cancel()`
   - [ ] Background worker to process jobs
   - [ ] Job lifecycle: pending → running → completed/failed

2. **Scheduler**
   - [ ] `core/scheduler.py` - APScheduler or custom
   - [ ] API methods: `register_poll()`, `register_cron()`
   - [ ] Store schedules in database
   - [ ] Automatic polling for enabled plugin instances

3. **Job API Endpoints**
   - [ ] `GET /api/jobs/{job_id}` - Get job status
   - [ ] `GET /api/jobs` - List jobs (with filtering)
   - [ ] `DELETE /api/jobs/{job_id}` - Cancel job

### Success Criteria

- ✅ Long-running plugin actions queue jobs correctly
- ✅ Background worker processes jobs
- ✅ Scheduler executes periodic tasks (e.g., fetch prices every hour)
- ✅ Job status visible via API
- ✅ Graceful shutdown stops workers without losing jobs

### Testing Checklist

- [ ] Test job queueing and execution
- [ ] Test job failure handling
- [ ] Test scheduled polling
- [ ] Test cron expression parsing
- [ ] Test concurrent job execution

---

## Phase 4: Authentication (Passkeys)

**Goal**: Secure the application with WebAuthn passkeys.

### Deliverables

1. **Passkey Backend**
   - [ ] `core/auth/passkeys.py` - WebAuthn implementation (py_webauthn)
   - [ ] `users` table (user_id, username, credentials)
   - [ ] Session management (signed cookies or JWT)
   - [ ] Endpoints:
     - `POST /api/auth/register/begin` - Start passkey registration
     - `POST /api/auth/register/complete` - Complete registration
     - `POST /api/auth/login/begin` - Start authentication
     - `POST /api/auth/login/complete` - Complete authentication
     - `POST /api/auth/logout`
     - `GET /api/auth/me` - Current user info

2. **Middleware**
   - [ ] Authentication middleware to protect API routes
   - [ ] Exclude health check and auth endpoints

3. **First-Run Setup**
   - [ ] If no users exist, redirect to registration flow

### Success Criteria

- ✅ User can register with passkey (fingerprint/Face ID/hardware key)
- ✅ User can log in with passkey
- ✅ API routes protected (401 without valid session)
- ✅ Sessions persist across browser restarts
- ✅ Cookies are Secure+HttpOnly+SameSite
- ✅ Works in production with HTTPS

### Testing Checklist

- [ ] Test WebAuthn registration flow (mocked authenticator)
- [ ] Test authentication flow
- [ ] Test session validation
- [ ] Test logout
- [ ] Test middleware protection

---

## Phase 5: Frontend Foundation

**Goal**: Build React UI for configuration and monitoring.

### Deliverables

1. **React App Setup**
   - [ ] Vite project in `/ui`
   - [ ] TypeScript configuration
   - [ ] Routing (React Router)
   - [ ] API client (fetch/axios)
   - [ ] Build script outputs to `/static`

2. **Core Pages**
   - [ ] Dashboard (status overview)
   - [ ] Integrations list (available plugins)
   - [ ] Integration config page (auto-generated forms from Pydantic models)
   - [ ] Instance management (enable/disable, test, delete)
   - [ ] Pricing view (graph/table)

3. **Form Generation**
   - [ ] Parse Pydantic JSON Schema
   - [ ] Render form fields (text, number, select, checkbox)
   - [ ] Handle validation errors
   - [ ] Mark sensitive fields (show/hide password)

### Success Criteria

- ✅ UI loads in browser
- ✅ Can browse available plugins
- ✅ Can create and configure plugin instances via auto-generated forms
- ✅ Can test connection to provider
- ✅ Can view pricing data in table/graph
- ✅ Error messages display clearly

### Testing Checklist

- [ ] Component tests (Vitest)
- [ ] E2E tests (Playwright)
- [ ] Form validation works
- [ ] API integration works

---

## Phase 6: Devices & Actions

**Goal**: Support smart device integrations and controllable actions.

### Deliverables

1. **Device Plugin Support**
   - [ ] Capability: `devices.*` (switch, meter, thermostat, ev, battery)
   - [ ] Methods: `list_entities()`, `poll()`
   - [ ] `entities` and `entity_states` tables
   - [ ] Scheduled polling for device plugins

2. **Actions Support**
   - [ ] Capability: `actions`
   - [ ] Methods: `list_actions()`, `execute_action()`
   - [ ] API endpoint: `POST /api/plugins/{plugin_id}/instances/{instance_id}/actions/{action_id}`

3. **Example Plugin: SmartThings**
   - [ ] `plugins/smartthings/` - Devices and actions
   - [ ] OAuth2 flow for authentication
   - [ ] Webhook support for push updates

### Success Criteria

- ✅ Device entities discovered and stored
- ✅ Entity states updated via polling
- ✅ Can execute actions (e.g., turn on switch)
- ✅ Webhooks update entity state in real-time
- ✅ UI displays device list and states
- ✅ UI can trigger actions

---

## Phase 7: Webhooks & Real-time Updates

**Goal**: Support push notifications from providers.

### Deliverables

1. **Webhook Ingress**
   - [ ] `POST /webhooks/{plugin_id}/{instance_id}` endpoint
   - [ ] Request verification (signatures, tokens)
   - [ ] Route to plugin's `handle_webhook()` method

2. **WebSocket Support**
   - [ ] WebSocket endpoint for UI real-time updates
   - [ ] Push entity state changes to connected clients
   - [ ] Push job status updates

### Success Criteria

- ✅ Plugins receive and process webhooks
- ✅ UI updates in real-time when entity states change
- ✅ Webhook signatures verified

---

## Phase 8: Health Monitoring & Error Handling

**Goal**: Robust plugin health tracking and user-visible diagnostics.

### Deliverables

1. **Health Tracking**
   - [ ] `plugin_instance_health` table
   - [ ] Track error rates, response times
   - [ ] Automatic state transitions (healthy → degraded → unhealthy)
   - [ ] Exponential backoff on failures
   - [ ] Automatic re-enable after successful validation

2. **Audit Logging**
   - [ ] `audit_log` table
   - [ ] Log all config changes, action executions, errors
   - [ ] API endpoint: `GET /api/audit`

3. **UI Error Display**
   - [ ] Show instance health status
   - [ ] Display recent errors
   - [ ] "Retry now" button

### Success Criteria

- ✅ Failing instances automatically disabled
- ✅ Retry logic prevents rate-limit abuse
- ✅ UI shows clear error messages
- ✅ Audit log captures all relevant events

---

## Phase 9: OIDC (Optional)

**Goal**: Support enterprise SSO providers.

### Deliverables

1. **OIDC Implementation**
   - [ ] PKCE flow
   - [ ] Issuer allowlist configuration
   - [ ] Provider discovery (/.well-known/openid-configuration)
   - [ ] Token validation
   - [ ] Coexist with passkeys (users can choose)

### Success Criteria

- ✅ Can authenticate with Entra ID, Google, Auth0, Keycloak
- ✅ HTTPS-only redirect URIs enforced in production
- ✅ PKCE prevents authorization code interception

---

## Phase 10: Production Hardening

**Goal**: Make production-ready.

### Deliverables

1. **CI/CD**
   - [ ] GitHub Actions workflow
   - [ ] Run tests on PR
   - [ ] Build multi-arch Docker image (amd64, arm64)
   - [ ] Push to GHCR

2. **Documentation**
   - [ ] Installation guide
   - [ ] Configuration reference
   - [ ] Plugin development guide
   - [ ] API documentation (OpenAPI)

3. **Observability**
   - [ ] Structured logging to stdout (JSON)
   - [ ] Prometheus metrics endpoint
   - [ ] Performance profiling

4. **Security Review**
   - [ ] Dependency scanning (Dependabot)
   - [ ] Static analysis (Bandit, Semgrep)
   - [ ] Secret redaction audit

### Success Criteria

- ✅ Docker image builds and runs on amd64 and arm64
- ✅ CI tests pass
- ✅ Documentation complete
- ✅ Security scan passes

---

## Progress Tracking

**Current Phase**: Phase 1 (Foundation & Core Plugin System) - IN PROGRESS

**Completed Phases**: None

**Next Milestone**: Complete Phase 1 testing and validation, then move to Phase 2 (First Plugin)

---

## Notes

- Phases can overlap slightly (e.g., start Phase 2 while finishing Phase 1 tests)
- Integration tests are optional throughout but should be written for CI when secrets available
- Each phase should be merged to `main` via PR with passing tests
- Document any deviations from `.github/copilot-instructions.md` immediately
