---

description: "Task list for the Srishti Dental WhatsApp Agent Simulator"
---

# Tasks: Srishti Dental WhatsApp Agent Simulator

**Input**: Design documents from `/specs/001-whatsapp-dental-agent/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Required. Constitution Principle X and the plan's Testing Strategy require them. Within
each story, write the test tasks first and make sure they fail before implementing. Unit,
integration and E2E tests never call the live LLM; they use `FakeLLM` or MSW. Only the opt-in
`pytest -m live` suite calls it.

**Organization**: Tasks are grouped by user story (US1–US5 from spec.md) so each story can be
implemented and tested on its own. Short references used in task descriptions:

| Reference | Meaning |
|---|---|
| `DM` | [data-model.md](data-model.md); `DM Entity.field` cites a canonical field definition |
| `API` | [contracts/api.md](contracts/api.md) |
| `OAS` | [contracts/openapi.yaml](contracts/openapi.yaml) |
| `UI §n` | [contracts/ui-contract.md](contracts/ui-contract.md) |
| `R#` | A decision in [research.md](research.md) |
| `QS` | [quickstart.md](quickstart.md) |
| `T-xx` | A test ID from the plan's Testing Strategy |

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: The user story the task belongs to (US1–US5)

## Path Conventions

This is a web application: backend in `backend/app/`, `backend/tests/`, `backend/data/`;
frontend in `frontend/src/`, `frontend/tests/`, `frontend/e2e/` (see the plan's Project
Structure).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Repository baseline, then project scaffolding. Governance and design documents must
be committed before any application code (plan milestone M0).

- [X] T001 Initialize a git repository at the repository root and create `.gitignore` with the
  rules in QS §2 (root `.gitignore`)
- [X] T002 Commit `.specify/`, `docs/` and `specs/001-whatsapp-dental-agent/` as the first commit
  ("docs: constitution, spec, plan and design artifacts"). There must be no application code and
  no `.env` in this commit
- [X] T003 Create the backend package skeleton with empty `__init__.py` files for `app/`,
  `app/api/`, `app/schemas/`, `app/knowledge/`, `app/campaigns/`, `app/sessions/` and
  `app/agent/`, plus `tests/unit/`, `tests/agent/`, `tests/api/` and `tests/live/`, per the plan's
  Project Structure (`backend/`)
- [X] T004 Create `backend/requirements.txt` (`fastapi`, `uvicorn[standard]`, `pydantic`>=2,
  `pydantic-settings`, `langgraph`, `anthropic`, `python-ulid`) and `backend/requirements-dev.txt`
  (`pytest`, `pytest-asyncio`, `pytest-cov`, `httpx`, `ruff`, `mypy`, `pyyaml`) with pinned
  versions, plus `backend/.python-version` containing `3.12`
- [X] T005 [P] Configure ruff (lint and format), strict mypy on `app/`, and pytest (asyncio mode
  `auto`, a `live` marker excluded by default, coverage at least 85% on `app/` excluding
  `main.py`) in `backend/pyproject.toml`
- [X] T006 [P] Create `backend/.env.example` listing every backend variable in the QS §2 table,
  with placeholder values only
- [X] T007 [P] Copy `docs/clinic_knowledge.md` and `docs/campaigns.md` unchanged to
  `backend/data/clinic_knowledge.md` and `backend/data/campaigns.md`
- [X] T008 [P] Scaffold a React 18, Vite 5 and strict TypeScript app with `react-router-dom` v6 and
  `lucide-react` (`frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig.json`,
  `frontend/index.html`, `frontend/src/main.tsx`), and load Plus Jakarta Sans from Google Fonts in
  `index.html` (UI §2 Typography)
- [X] T009 [P] Add frontend dev tooling: ESLint, Prettier, Vitest with jsdom, React Testing
  Library, `@testing-library/user-event`, MSW, Playwright with `@axe-core/playwright`, and the
  `lint`, `typecheck`, `test` and `e2e` npm scripts (`frontend/eslint.config.js`,
  `frontend/.prettierrc`, `frontend/vitest.config.ts`, `frontend/playwright.config.ts`)
- [X] T010 [P] Create `frontend/.env.example` (`VITE_API_BASE_URL`), `frontend/vercel.json` (rewrite
  `/(.*)` to `/index.html`) and `frontend/public/_redirects` (`/* /index.html 200`) per R14
- [X] T011 [P] Create a `README.md` skeleton with the section headings from the QS §7 submission
  checklist and the demo-data disclaimer (`README.md`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, error handling, knowledge and campaign loading, the session store, the
LLM client, the agent's shared building blocks, `/health`, and the frontend shell. Every user
story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Foundational tests (write first)

- [X] T012 [P] Create shared fixtures in `backend/tests/conftest.py`:
  - test `Settings` (`APP_ENV=test`, `LLM_PROVIDER=fake`, exact `ALLOWED_ORIGINS`);
  - a temporary data-directory factory for malformed-file cases;
  - a scripted `FakeLLM` fixture;
  - a `TestClient`/`httpx.AsyncClient` app fixture;
  - a `new_session_id()` helper.
- [X] T013 [P] Unit tests for the heading tree, bullet `- **Label:** value` extraction and the
  markdown table parser, including headings inside fenced code being ignored
  (`backend/tests/unit/test_markdown_sections.py`)
- [X] T014 [P] Unit tests T-KN-01..06 (`backend/tests/unit/test_clinic_loader.py`):
  - profile fields and the 7-row hours table parse correctly;
  - a missing, empty or malformed file, or missing address or hours, raises `KnowledgeLoadError`;
  - optional fields absent produce empty lists and are never inferred.
- [X] T015 [P] Unit tests T-CP-01..07 (`backend/tests/unit/test_campaign_loader.py`):
  - the 3 campaign IDs, titles, message texts, 2 buttons each, validity dates and per-campaign raw
    markdown;
  - shared rules and `data_status` are extracted;
  - a campaign without valid buttons is skipped with a warning;
  - duplicate IDs or zero campaigns fail;
  - `is_demo` is always true.
- [X] T016 [P] Unit tests for `InMemorySessionStore` basics (`backend/tests/unit/test_memory_store.py`):
  - `get_or_create` returns a `created` flag;
  - history is capped at 30 by dropping the oldest;
  - the per-session lock serialises access;
  - two sessions share no objects.
- [X] T017 [P] Unit test T-DATA-01: `backend/data/*.md` is byte-identical to `docs/*.md`
  (FR-066) (`backend/tests/unit/test_data_copies.py`)
- [X] T018 [P] API tests (`backend/tests/api/test_platform.py`):
  - the `/health` shape with no LLM call; `degraded` without an API key and `ok` with one
    (FR-032);
  - root aliases return the same as `/api/v1`;
  - the error envelope plus `X-Request-ID` on 404 and 405;
  - an oversized body returns 413 `PAYLOAD_TOO_LARGE`;
  - CORS allows the configured origin, sends no `access-control-allow-origin` for others, and
    has no wildcard (FR-034).

### Backend foundation

- [X] T019 Implement `Settings` in `backend/app/config.py` with pydantic-settings:
  - every variable in the QS §2 table, with `SecretStr` for `ANTHROPIC_API_KEY`;
  - `ALLOWED_ORIGINS` parsed as an exact comma-separated list with no wildcard or regex;
  - startup validation that refuses `LLM_PROVIDER=fake` and `LOG_MESSAGE_CONTENT=true` when
    `APP_ENV=production`.
- [X] T020 [P] Implement JSON logging in `backend/app/logging_config.py` (R15, FR-065):
  - a request-id context variable;
  - a redaction filter for `sk-ant-` strings;
  - a `session_prefix(id)` helper returning the first 8 characters;
  - message text logged only when `LOG_MESSAGE_CONTENT` is enabled.
- [X] T021 [P] Implement the `AppError` hierarchy in `backend/app/errors.py`:
  - one class per code in the API error table (`INVALID_REQUEST`, `VALIDATION_ERROR`,
    `NOT_FOUND`, `CAMPAIGN_NOT_FOUND`, `METHOD_NOT_ALLOWED`, `SESSION_EXPIRED`,
    `CAMPAIGN_NOT_SENT`, `ALREADY_RESPONDED`, `CAMPAIGN_MISMATCH`, `PAYLOAD_TOO_LARGE`,
    `RATE_LIMITED`, `INTERNAL_ERROR`, `SERVICE_UNAVAILABLE`);
  - exception handlers that map `RequestValidationError` to 422 with `details[{field, issue}]`
    and unhandled errors to a generic 500;
  - every error rendered as the envelope with `request_id`.
- [X] T022 Implement middleware in `backend/app/middleware.py`:
  - request ID, read from or set on `X-Request-ID`;
  - a 16 KB body limit returning 413;
  - access logging with latency.
- [X] T023 [P] Implement the heading-tree splitter and bullet and table helpers per R9 in
  `backend/app/knowledge/markdown_sections.py`
- [X] T024 Implement `load_clinic_knowledge(path)` in `backend/app/knowledge/clinic_loader.py`,
  with fail-fast validation per the R9 failure table:
  - **ClinicKnowledge**: `raw_markdown` and `char_count` (DM `ClinicKnowledge.raw_markdown`,
    `ClinicKnowledge.char_count`).
  - **ClinicProfile**: DM `ClinicProfile.name`, `ClinicProfile.taglines`,
    `ClinicProfile.founded`, `ClinicProfile.doctor_name`, `ClinicProfile.doctor_role`,
    `ClinicProfile.address`, `ClinicProfile.phones`, `ClinicProfile.whatsapp`,
    `ClinicProfile.hours`, `ClinicProfile.timezone`, `ClinicProfile.service_categories`,
    `ClinicProfile.booking_methods`.
  - **OpeningHours**: DM `OpeningHours.day`, `OpeningHours.closed`, `OpeningHours.open`,
    `OpeningHours.close`.
  - **ServiceCategory**: DM `ServiceCategory.name`, `ServiceCategory.treatments`.
- [X] T025 [P] Implement frozen dataclasses in `backend/app/campaigns/models.py`:
  - `Campaign`: DM `Campaign.id`, `Campaign.order`, `Campaign.title`, `Campaign.type`,
    `Campaign.status`, `Campaign.message_text`, `Campaign.buttons`, `Campaign.validity_start`,
    `Campaign.validity_end`, `Campaign.validity_display`, `Campaign.raw_markdown`,
    `Campaign.is_demo`.
  - `ReplyButton`: DM `ReplyButton.id`, `ReplyButton.label`, `ReplyButton.action`.
  - `CampaignCatalog`: DM `CampaignCatalog.data_status`, `CampaignCatalog.currency`,
    `CampaignCatalog.timezone`, `CampaignCatalog.shared_rules_markdown`,
    `CampaignCatalog.campaigns`.
- [X] T026 Implement `load_campaign_catalog(path)` in `backend/app/campaigns/loader.py`. It parses
  per R9 and enforces the validation rules of DM `Campaign.id`, `Campaign.message_text`,
  `Campaign.buttons`, `ReplyButton.action`, `Campaign.is_demo` and `CampaignCatalog.campaigns`.
  On top of the canonical rules, it logs a warning when `CampaignCatalog.data_status` is not
  `DEMO_ONLY_NOT_VERIFIED`.
- [X] T027 [P] Implement Pydantic session models in `backend/app/sessions/models.py`:
  - `Session`: DM `Session.id`, `Session.created_at`, `Session.last_active_at`,
    `Session.messages`, `Session.active_campaign_id`, `Session.campaign_states`.
  - `SessionMessage`: DM `SessionMessage.id`, `SessionMessage.role`, `SessionMessage.kind`,
    `SessionMessage.text`, `SessionMessage.campaign_id`, `SessionMessage.created_at`,
    `SessionMessage.route`.
  - `CampaignInteraction`: DM `CampaignInteraction.campaign_id`, `CampaignInteraction.state`,
    `CampaignInteraction.campaign_message_id`, `CampaignInteraction.responded_message_ids`,
    `CampaignInteraction.updated_at`.
  - A `new_message_id()` function producing `msg_<ulid>`.
- [X] T028 Implement the `SessionStore` protocol in `backend/app/sessions/store.py`
  (`get`, `get_or_create` returning `(session, created)`, `save`, `delete`, `lock`, `count`) and
  the base `InMemorySessionStore` in `backend/app/sessions/memory_store.py`. The base store has
  per-session `asyncio.Lock`s, the history cap from `SESSION_MAX_MESSAGES`, and deep-copy
  snapshots.
- [X] T029 [P] Implement the `LLMClient` protocol in `backend/app/agent/llm.py` with
  `classify(...) -> IntentResult` and `complete(...) -> LLMResult(text, stop_reason, usage)`.
  - **`AnthropicLLM`** uses `AsyncAnthropic` per R2:
    - model from `ANTHROPIC_MODEL`; `output_config={"effort": LLM_EFFORT}`;
    - classify through `messages.parse` with a 3 s timeout and no retries;
    - answer through `messages.create` with a 6 s timeout, 1 retry and `max_tokens`;
    - no sampling parameters and no prefill;
    - a refusal or empty output raises `LLMUnavailable`;
    - usage logging, including `cache_read_input_tokens`.
  - **`FakeLLM`** has a scripted mode for tests and a rule-based mode for `LLM_PROVIDER=fake`
    E2E runs. The rule-based mode returns deterministic replies built from the injected context:
    clinic facts, the campaign title and figures, and the disclosure.
- [X] T030 [P] Implement `AgentState` (TypedDict) and the `Route` enum in
  `backend/app/agent/state.py` for DM `AgentState.session_id`, `AgentState.now_local`,
  `AgentState.user_message`, `AgentState.action`, `AgentState.history`,
  `AgentState.active_campaign_id`, `AgentState.campaign_states`, `AgentState.route`,
  `AgentState.intent_confidence`, `AgentState.context_campaign_ids`, `AgentState.reply_text`,
  `AgentState.reply_source`, `AgentState.guardrail_flags` and `AgentState.error`. Also implement
  `CampaignAction` for DM `CampaignAction.type`, `CampaignAction.campaign_id` and
  `CampaignAction.message_id`.
- [X] T031 [P] Implement the shared prompt text in `backend/app/agent/prompts.py`:
  - **`CORE_RULES`**: persona, grounding, pricing, safety with Definitions D5 and D6, the
    allowed and not-allowed examples from FR-020, identity (FR-057), English only (FR-058),
    memory honesty (FR-060), no booking confirmation (FR-056), formatting (FR-052), IST time
    handling (FR-053) and injection resistance (FR-061).
  - **Templates**: `FALLBACK_TEXT` (exact FR-019 sentence), `EXPERIENCE_INCONSISTENT_TEXT`,
    `PRICING_POLICY_TEXT`, `DEMO_DISCLOSURE_TEXT` (D4 standard wording), `DECLINE_TEXT`,
    `EMERGENCY_TEXT` (FR-021, including the immediate-medical-care line), `BOOKING_TEXT`,
    `OUT_OF_SCOPE_TEXT` (FR-059), `GREETING_TEXT` and `LANGUAGE_NOTE_TEXT`.
- [X] T032 Implement `build_system_blocks(...)` and `build_messages(...)` in
  `backend/app/agent/context.py`:
  - **Cache-aware order** (R3): `CORE_RULES`, then `<clinic_knowledge>` with
    `cache_control: {"type": "ephemeral"}`, then per-turn blocks (`<current_datetime
    timezone="Asia/Kolkata">`, `<conversation_mode>`, and optional `<active_campaign>`,
    `<shared_campaign_rules>` and `<do_not_promote>`).
  - **History mapping**: the last `LLM_HISTORY_TURNS` messages mapped to alternating
    user/assistant turns, with campaign sends marked `[Demo campaign sent: <title>]`.
  - **Current message**: the patient text wrapped in `<patient_message>`.
- [X] T033 Implement dependency providers for settings, the store, knowledge, the catalog, the
  LLM client and `AgentService` in `backend/app/dependencies.py`
- [X] T034 Implement the app factory in `backend/app/main.py`:
  - a lifespan that loads knowledge and the catalog with fail-fast behaviour and creates the
    store and LLM client;
  - CORS with exact `ALLOWED_ORIGINS`, methods `GET`/`POST`/`DELETE`/`OPTIONS`, headers
    `Content-Type`/`X-Request-ID`, no credentials;
  - the middleware and error handlers;
  - a startup log of the allowed origins.

  Also implement `backend/app/api/router.py`, which mounts routers under `/api/v1` and adds
  hidden root aliases (R10).
- [X] T035 Implement `GET /health` per API §GET /health in `backend/app/schemas/health.py` and
  `backend/app/api/health.py`. Status is `ok` only when the clinic knowledge and at least one
  campaign are loaded and the LLM is configured; otherwise `degraded` with HTTP 200 (FR-032).

### Frontend foundation

- [X] T036 [P] Implement the design tokens of UI §2 (brand, chat, simulator, spacing, radii,
  shadows, motion, typography; light theme only per FR-042) in `frontend/src/styles/tokens.css`,
  and base styles in `frontend/src/styles/global.css` (box sizing, body background, focus-ring
  utility, a `prefers-reduced-motion` reset)
- [X] T037 [P] Define TypeScript API types mirroring OAS in `frontend/src/api/types.ts`:
  `ChatRequest`, `ChatResponse` (including `session_created` and the `route` enum), `Message`,
  `Reply`, `CampaignSummary`, `CampaignListResponse`, `SendCampaignResponse`, `ClinicProfile`,
  `HealthResponse`, `ErrorResponse` codes, and `CampaignAction` for DM `CampaignAction.type`,
  `CampaignAction.campaign_id` and `CampaignAction.message_id`
- [X] T038 [P] Implement `request<T>()` in `frontend/src/api/client.ts`:
  - the base URL from `VITE_API_BASE_URL`;
  - JSON headers;
  - an `AbortController` timeout of 20 s, or 60 s when `{ waking: true }` is passed;
  - error-envelope parsing into `ApiError{code, status, message, requestId, retryAfterSeconds,
    details}`;
  - `NETWORK_ERROR` and `TIMEOUT` codes.
- [X] T039 [P] Implement endpoint wrappers `sendChat`, `listCampaigns`, `sendCampaign`,
  `getClinic`, `deleteSession` and `getHealth` (`frontend/src/api/chat.ts`,
  `frontend/src/api/campaigns.ts`, `frontend/src/api/clinic.ts`, `frontend/src/api/sessions.ts`,
  `frontend/src/api/health.ts`)
- [X] T040 [P] Implement `getOrCreateSessionId()` and `rotateSession()` (with an in-memory
  fallback when storage throws, R8) in `frontend/src/lib/session.ts`, and local-time and IST
  formatting helpers (FR-053) in `frontend/src/lib/time.ts`
- [X] T041 [P] Implement the safe WhatsApp-style formatter in `frontend/src/lib/format.ts`. It
  converts `*bold*`, `_italic_`, "•" lines and line breaks into React nodes, shows all other
  characters literally, and never uses `dangerouslySetInnerHTML` (FR-052).
- [X] T042 Implement `frontend/src/state/persistence.ts` for the DM §4 keys `srishti.sessionId`
  and `srishti.chat.v1.<sessionId>`:
  - **Narrowing for this task**: load and save the transcript capped at 100 messages, discard it
    on load when `updatedAt` is more than 7 days old, and add `clear(sessionId)`.
  - **Message fields**: DM `UiMessage.id`, `UiMessage.role`, `UiMessage.kind`, `UiMessage.text`,
    `UiMessage.createdAt`, `UiMessage.status`, `UiMessage.campaign`.
- [X] T043 Implement the reducer and context shell in `frontend/src/state/chatReducer.ts` and
  `frontend/src/state/ChatProvider.tsx`:
  - **State**: `{ sessionId, messages, isTyping, campaigns, campaignsStatus, panelOpen,
    serviceStatus, rateLimitedUntil }`.
  - **Actions**: `HYDRATE`, `SEND_TEXT`, `SEND_ACCEPTED`, `SEND_SUCCESS`, `SEND_FAILURE`,
    `NOTICE_ADDED`, `SERVICE_STATUS`.
  - The reducer enforces the DM `UiMessage.status` transitions in the DM §4 tick table.
- [X] T044 [P] Implement UI primitives (`Button`, `IconButton`, `Badge`, `Skeleton`, `Spinner`,
  `VisuallyHidden`) with hover, focus, pressed and disabled states and 44 px minimum targets
  (FR-044) in `frontend/src/components/ui/`
- [X] T045 Implement the routes `/` to `LandingPage`, `/chat` to `ChatPage`, and `*` redirecting to
  `/` (stub pages), with `ChatProvider` at the root, in `frontend/src/App.tsx`,
  `frontend/src/pages/LandingPage.tsx` and `frontend/src/pages/ChatPage.tsx`
- [X] T046 [P] Set up MSW request handlers for every endpoint, based on the API examples, and the
  Vitest setup file (`frontend/tests/msw/handlers.ts`, `frontend/tests/setup.ts`)
- [X] T047 [P] Write unit tests for the API client (timeouts, error envelope, retry-after
  parsing), the formatter (a `<script>` string renders as text), session helpers and persistence
  (100 cap, 7-day discard) in `frontend/tests/api/client.test.ts`,
  `frontend/tests/lib/format.test.ts`, `frontend/tests/lib/session.test.ts` and
  `frontend/tests/state/persistence.test.ts`

**Checkpoint**: `pytest` passes for T012–T018. `GET /health` returns `ok` locally.
`npm run lint`, `npm run typecheck` and `npm test` pass. User stories can now start.

---

## Phase 3: User Story 1 - Ask the clinic a question over simulated WhatsApp (Priority: P1) 🎯 MVP

**Goal**: A visitor opens the chat from the landing page and gets knowledge-grounded answers. The
reply path covers prices, the fallback, booking, medical, emergency, out-of-scope, identity and
non-English messages, inside a WhatsApp-faithful chat.

**Independent Test**: Run QS V1–V6, V14, V15, V23 (booking part), V24, V25 (identity and
language), V27 and V29 against a local stack. Each answer must match `clinic_knowledge.md`, with
no prices.

### Tests for User Story 1 (write first) ⚠️

- [X] T048 [P] [US1] Unit tests (`backend/tests/unit/test_heuristics.py`):
  - the emergency keyword matcher covers every situation in Definition D5;
  - the currency and price regex matches `₹`, `Rs.`, `INR`, "rupees" and digits next to price
    words;
  - the heuristic fallback router (R4).
- [X] T049 [P] [US1] Unit tests T-GR-01, T-GR-04..06 and T-GR-07..08
  (`backend/tests/unit/test_guardrails.py`):
  - the price guard replaces a currency amount in clinic routes;
  - the booking-claim guard;
  - the prompt-leak guard;
  - an empty or refused reply becomes the fallback;
  - compliant text is left untouched.
- [X] T050 [P] [US1] Agent tests with `FakeLLM` covering T-AG-01, T-AG-08..12 and T-AG-13..17
  (`backend/tests/agent/test_clinic_routes.py`):
  - hours, address and pricing questions route to `clinic_answer` with no campaign blocks;
  - medical questions route to `medical_answer` with the safety addendum;
  - an emergency keyword gets the template with no LLM call;
  - out-of-scope gets `OUT_OF_SCOPE_TEXT`; a greeting gets the template;
  - booking gets `BOOKING_TEXT`;
  - "are you a bot" produces the automated-assistant statement;
  - a non-English message gets the language note;
  - the experience question gets `EXPERIENCE_INCONSISTENT_TEXT`;
  - a classifier timeout falls back to the heuristic route;
  - an `LLMUnavailable` error returns the fallback;
  - a turn past `TURN_DEADLINE_SECONDS` returns the fallback.
- [X] T051 [P] [US1] API tests for `POST /chat` with text (`backend/tests/api/test_chat_text.py`):
  - Example A and Example E shapes;
  - Example F 422 details;
  - both or neither of `message` and `action` returns 400 `INVALID_REQUEST`;
  - a message over 2000 characters returns 422;
  - control characters are stripped;
  - `session_created` is true on first use and false afterwards (T-API-15);
  - an LLM failure still returns 200 with `source=fallback`;
  - 429 `RATE_LIMITED` with `Retry-After` and `retry_after_seconds` (T-API-17).
- [X] T052 [P] [US1] API test for `GET /clinic` matching the OAS `ClinicProfile` schema and the
  knowledge file values (`backend/tests/api/test_clinic.py`)
- [X] T053 [P] [US1] Component tests for the landing page (`frontend/tests/pages/LandingPage.test.tsx`):
  - it renders the profile from MSW;
  - the hours table is headed "(IST)";
  - none of the FR-054 forbidden content appears;
  - the profile-error state shows only the name, the retry and the chat CTA (FR-055);
  - the floating button navigates to `/chat`;
  - `getHealth` is called on mount.
- [X] T054 [P] [US1] Component tests (`frontend/tests/components/MessageBubble.test.tsx`,
  `frontend/tests/components/Composer.test.tsx`):
  - `MessageBubble` shows the tick icon for each DM `UiMessage.status` value, with an accessible
    timestamp label;
  - `Composer` disables send when empty, sends on Enter, adds a new line on Shift+Enter, shows a
    counter near 2000, pauses at 5 pending, and disables send while rate-limited.
- [X] T055 [P] [US1] Tests for `useChat` and the reducer with MSW (`frontend/tests/state/useChat.test.tsx`):
  - an optimistic send moves through pending, sent, delivered and read;
  - the typing indicator stays on until the last reply arrives;
  - messages queue in FIFO order with replies in order (FR-046);
  - a failure followed by retry;
  - a `RATE_LIMITED` countdown notice (FR-049);
  - the "Connecting…" notice after a 3 s health delay (FR-051);
  - the intro notice is always first.

### Implementation for User Story 1

- [X] T056 [P] [US1] Implement the `ClinicProfile` response schema (OAS `ClinicProfile`) and
  `GET /api/v1/clinic` in `backend/app/schemas/clinic.py` and `backend/app/api/clinic.py`
- [X] T057 [P] [US1] Implement the emergency matcher (D5), the currency regex and the heuristic
  router (R4) in `backend/app/agent/heuristics.py`
- [X] T058 [P] [US1] Implement the price guard, booking-claim guard, prompt-leak guard and
  empty/refusal guard as pure functions returning `(text, flags)` per R6 in
  `backend/app/agent/guardrails.py`
- [X] T059 [US1] Implement the US1 graph nodes in `backend/app/agent/nodes.py`:
  - **`route_input`**: the emergency short-circuit; otherwise go to `classify`.
  - **`classify`**: `IntentResult` covering every value of DM `AgentState.route`, with the
    heuristic fallback.
  - **LLM answer nodes**: `clinic_answer` (with the `<do_not_promote>` block hook), and
    `medical_answer` (with a safety addendum requiring examination advice).
  - **Template nodes**: `emergency_reply`, `greeting_reply`, `booking_reply`,
    `out_of_scope_reply`.
  - **`guardrails`**: calls `backend/app/agent/guardrails.py`.

  Each node sets DM `AgentState.reply_source`.
- [X] T060 [US1] Wire the `StateGraph` in `backend/app/agent/graph.py`: `START` to `route_input`;
  conditional edges to `classify` or `emergency_reply`; `classify` to the answer and template
  nodes by route; every reply node to `guardrails` to `END`. Campaign routes go to
  `clinic_answer` until US2 and US3 add their nodes.
- [X] T061 [US1] Implement `AgentService.handle_turn()` in `backend/app/agent/service.py`:
  1. Acquire the session lock and run `get_or_create` (recording `session_created`).
  2. Build `AgentState` with the last `LLM_HISTORY_TURNS` history items and `now_local` in
     Asia/Kolkata.
  3. Run `graph.ainvoke` under `asyncio.wait_for(TURN_DEADLINE_SECONDS)`, returning the fallback
     on timeout.
  4. Append the patient and clinic `SessionMessage`s and save.
  5. Log the route, latency and session prefix only.
- [X] T062 [US1] Implement the `ChatRequest` schema in `backend/app/schemas/chat.py`:
  - `session_id` as a UUID v4;
  - `message` trimmed to 1–2000 characters with control characters stripped;
  - `action` as `CampaignAction` (DM `CampaignAction.type`, `CampaignAction.campaign_id`,
    `CampaignAction.message_id`);
  - `client_message_id` of at most 64 characters;
  - an exactly-one-of check for `message` and `action`, raising 400 `INVALID_REQUEST`.

  Also implement the `ChatResponse` and `Reply` schemas per OAS, including `session_created`.
- [X] T063 [US1] Implement `POST /api/v1/chat` for text messages in `backend/app/api/chat.py`, and
  add the per-session rate limiter to `backend/app/middleware.py`: `RATE_LIMIT_PER_MINUTE`, 429
  with a `Retry-After` header and `retry_after_seconds` in the details.
- [X] T064 [P] [US1] Build the landing sections in `frontend/src/components/landing/` (UI §4
  LandingSections, FR-054): `Header`, `Hero` with the "Chat with us on WhatsApp" CTA,
  `Highlights` (website highlights with attribution), `ServicesGrid`, `DoctorCard`, `HoursTable`
  (headed "Opening hours (IST)", today highlighted in IST, Monday "Closed"), `ContactCard` and
  `Footer`
- [X] T065 [P] [US1] Build `WhatsAppFab` (56×56, generic chat glyph, tooltip "Chat on WhatsApp
  (simulated)", safe-area aware, no WhatsApp logo per FR-003) in
  `frontend/src/components/landing/WhatsAppFab.tsx`
- [X] T066 [US1] Implement `LandingPage` in `frontend/src/pages/LandingPage.tsx`: fetch
  `getClinic`, show a skeleton while loading, show the FR-055 minimal hero on error with retry,
  and call `getHealth()` on mount to start waking the service (FR-051)
- [X] T067 [P] [US1] Build `ChatHeader` (back arrow, "SD" avatar, name, "online"/"typing…"
  status, "Simulated · Demo" pill) and `SystemNotice` (with the §4a texts held as constants) in
  `frontend/src/components/chat/ChatHeader.tsx` and `frontend/src/components/chat/SystemNotice.tsx`
- [X] T068 [P] [US1] Build `MessageBubble`, `Ticks` and `DateSeparator` in
  `frontend/src/components/chat/` (FR-004, UI §4):
  - `MessageBubble`: incoming or outgoing colours; a tail on the first bubble of a group; text
    from `lib/format.ts`; timestamp and ticks bottom-right; a failed state with "Tap to retry".
  - `Ticks`: clock, single, double and blue icons as custom SVG.
- [X] T069 [P] [US1] Build `TypingIndicator` (three dots pulsing at 1.2 s, with an `aria-label`)
  and `Composer` (decorative emoji icon, a textarea growing from 1 to 5 lines, mic/send icon
  swap, character counter, pending-limit hint, rate-limit disabled state) in
  `frontend/src/components/chat/TypingIndicator.tsx` and
  `frontend/src/components/chat/Composer.tsx`
- [X] T070 [US1] Build `MessageList` in `frontend/src/components/chat/MessageList.tsx`: a
  `role="log"` container with `aria-live="polite"`, grouping by day with date separators,
  auto-scroll unless the user has scrolled up (in which case a "↓ new messages" chip appears,
  FR-005), and an empty state that shows only the intro notice
- [X] T071 [US1] Implement `useChat()` text-message behaviour in `frontend/src/state/useChat.ts`:
  a FIFO send queue with at most 5 pending (FR-046); optimistic bubbles with tick progression;
  typing state; `SEND_FAILURE` with retry; a `RATE_LIMITED` countdown (FR-049); the
  "Request failed" notice; the `serviceStatus` health check with the 3 s "Connecting…" notice and
  a 60 s first-request timeout while waking (FR-051); persistence on every change
- [X] T072 [US1] Compose `ChatScreen` (header, list, composer) and `ChatPage`, with the intro
  notice always first (FR-057, FR-064) and a fade/slide-in of 250 ms or less, in
  `frontend/src/components/chat/ChatScreen.tsx` and `frontend/src/pages/ChatPage.tsx`

**Checkpoint**: The US1 tests pass. Manual QS V1–V6, V14, V15 and V24 pass with the real LLM.
This is the MVP and can be demoed.

---

## Phase 4: User Story 2 - Clinic triggers a campaign and the patient responds (Priority: P1)

**Goal**: The demo panel sends any of the 3 campaigns into the chat as clinic messages with
attached reply buttons. "I'm Interested" gives disclosed campaign details; "Not Interested" gives
a fixed polite reply and records the decline.

**Independent Test**: Run QS V7, V8, V9, V12 and V13. Each campaign shows both buttons; replies
match `campaigns.md` with the disclosure; a decline stops promotion.

### Tests for User Story 2 (write first) ⚠️

- [X] T073 [P] [US2] Unit tests for the campaign service (`backend/tests/unit/test_campaign_service.py`):
  - every state transition in the DM §2 diagram, with its `active_campaign_id` effect;
  - re-sending a declined campaign resets it to `sent` and makes it active (FR-024);
  - duplicate taps detected through `CampaignInteraction.responded_message_ids`.
- [X] T074 [P] [US2] API tests for the campaign endpoints (`backend/tests/api/test_campaigns.py`):
  - the `GET /campaigns` OAS schema, with no prices and only `demo_active` campaigns (FR-012);
  - `POST /campaigns/{id}/send` sets `active_campaign_id` and returns a `campaign` message with
    `session_created`;
  - an unknown ID returns 404 `CAMPAIGN_NOT_FOUND`;
  - a bad `session_id` returns 422;
  - the root alias equals `/api/v1`.
- [X] T075 [P] [US2] Agent tests with `FakeLLM` covering T-AG-02..04 and T-GR-02
  (`backend/tests/agent/test_campaign_actions.py`):
  - an interested action goes to `campaign_answer` with only that campaign's `raw_markdown`
    injected;
  - a not-interested action uses `DECLINE_TEXT` with zero LLM calls;
  - the disclosure guard appends D4 when a D3 figure appears without it;
  - the braces reply passes through untouched when compliant;
  - the same action on the same campaign always yields the same route (FR-031).
- [X] T076 [P] [US2] API tests for `POST /chat` actions (`backend/tests/api/test_chat_actions.py`):
  - Example B and Example C shapes;
  - 409 `CAMPAIGN_NOT_SENT`;
  - 409 `CAMPAIGN_MISMATCH`;
  - 409 `ALREADY_RESPONDED` with `selected_button_id` in the details (T-API-18);
  - the patient turn is stored as kind `campaign_reply` with the button label.
- [X] T077 [P] [US2] Component tests (`frontend/tests/components/CampaignMessage.test.tsx`,
  `frontend/tests/components/SimulationPanel.test.tsx`):
  - `CampaignMessage` renders the "Demo campaign" label and 2 buttons;
  - a tap locks both, shows a spinner, then the selected ✓;
  - on failure the buttons unlock and the "Button tap failed" notice appears (FR-008);
  - `SimulationPanel` shows a loading skeleton, then an error with retry, sending, and sent;
  - triggering appends the campaign bubble.

### Implementation for User Story 2

- [X] T078 [P] [US2] Implement the campaign wire schemas (`CampaignSummary` without prices or
  agent instructions, `CampaignListResponse` with the disclaimer, `SendCampaignRequest`,
  `SendCampaignResponse` with `session_created`, `MessageCampaign`) in
  `backend/app/schemas/campaigns.py`
- [X] T079 [US2] Implement `send_campaign(session, campaign)` and
  `apply_action(session, action)` in `backend/app/campaigns/service.py`, per the DM §2 state
  machine:
  - covers DM `CampaignInteraction.state`, `CampaignInteraction.campaign_message_id`,
    `CampaignInteraction.responded_message_ids` and `Session.active_campaign_id`;
  - enforces the invariant on `Session.active_campaign_id`;
  - raises `CampaignNotSent`, `CampaignMismatch` and `AlreadyResponded` (with the selected
    button).
- [X] T080 [US2] Implement `GET /api/v1/campaigns` (only `demo_active`) and
  `POST /api/v1/campaigns/{campaign_id}/send` in `backend/app/api/campaigns.py`. Send takes the
  session lock, runs `get_or_create`, appends a clinic `SessionMessage` of kind `campaign` and
  returns `session_created`.
- [X] T081 [US2] Add the campaign context to `build_system_blocks` in
  `backend/app/agent/context.py`: `<active_campaign status="DEMO_ONLY_NOT_VERIFIED">` containing
  the campaign's raw markdown, `<shared_campaign_rules>`, and the D4 disclosure requirement with
  its exact text. Inject only the IDs in DM `AgentState.context_campaign_ids`.
- [X] T082 [US2] Implement the campaign nodes in `backend/app/agent/nodes.py`:
  - `campaign_action`: updates state through the campaign service;
  - `decline_reply`: the `DECLINE_TEXT` template;
  - `campaign_answer`, interested variant: acknowledge and summarise the offer, price,
    validity, eligibility, terms and slots, with braces-specific rules from FR-028 and FR-056
    for slot reservation.
- [X] T083 [US2] Add the disclosure guard (any D3 figure without the D4 elements gets
  `DEMO_DISCLOSURE_TEXT` appended) to `backend/app/agent/guardrails.py`, and wire the `action`
  branch from `route_input` to `campaign_action` to `decline_reply` or `campaign_answer` in
  `backend/app/agent/graph.py`
- [X] T084 [US2] Validate actions in `AgentService.handle_turn()` before invoking the graph
  (`backend/app/agent/service.py`), and store the patient turn as kind `campaign_reply` with the
  button label. Extend `POST /api/v1/chat` to accept `action` in `backend/app/api/chat.py`.
- [X] T085 [P] [US2] Build `CampaignMessage` and `ReplyButtons` per UI §4 in
  `frontend/src/components/chat/CampaignMessage.tsx` and
  `frontend/src/components/chat/ReplyButtons.tsx`:
  - `CampaignMessage`: the "Demo campaign" label and title, and the buttons attached beneath.
  - `ReplyButtons`: `--wa-green-text` labels, a reply-arrow icon, 1 px dividers, at least 44 px
    tall; states loading, disabled, selected and answered elsewhere; uses DM
    `UiMessage.campaign`.
- [X] T086 [P] [US2] Build `SimulationPanel` and `CampaignTrigger` in
  `frontend/src/components/simulator/` (UI §1 simulator styling, FR-011, FR-015): a dashed
  border, the amber DEMO badge, title, type label and validity line per trigger, and skeleton,
  error with retry, sending and sent (✓ for 1.2 s) states, with data from `listCampaigns`
- [X] T087 [US2] Extend `useChat()` and the reducer in `frontend/src/state/useChat.ts` and
  `frontend/src/state/chatReducer.ts` with:
  - `loadCampaigns`;
  - `sendCampaign` (`CAMPAIGN_SENT`, scrolls to the new message);
  - `tapReplyButton` (`REPLY_BUTTON_TAPPED`: lock, outgoing `campaign_reply` bubble, typing,
    reply; on failure unlock and show the "Button tap failed" notice);
  - mapping `ALREADY_RESPONDED` to the answered-elsewhere state using
    `details.selected_button_id`.
- [X] T088 [US2] Mount `SimulationPanel` as a fixed 272 px column beside the chat at desktop
  widths in `frontend/src/components/chat/ChatScreen.tsx`. The full responsive behaviour comes in
  US5.

**Checkpoint**: The US2 tests pass. QS V7, V8, V9, V12 and V13 pass on desktop. US1 still passes.

---

## Phase 5: User Story 3 - Follow-up questions stay in the right campaign context (Priority: P2)

**Goal**: Free-text follow-ups use the active campaign only. Comparison happens only when
explicitly requested. Validity timing, never-sent campaigns and declined campaigns are handled
per the definitions.

**Independent Test**: Run QS V10, V11 and V25 (the validity part), plus the comparison and
never-sent cases in T089. Answers use only the active campaign, with the disclosure.

### Tests for User Story 3 (write first) ⚠️

- [X] T089 [P] [US3] Agent tests with `FakeLLM` covering T-AG-05..07, T-AG-18 and T-AG-20
  (`backend/tests/agent/test_campaign_followups.py`):
  - a follow-up injects only the active campaign;
  - switching campaigns injects only the new record;
  - comparison eligibility per FR-026 (sent and not declined, plus a declined one named
    explicitly; fewer than 2 eligible gives a single answer);
  - validity before, within and after the period via an injected `now_local` (FR-062);
  - a never-sent topic goes to `clinic_answer` with no campaign blocks (FR-063);
  - `campaign_followup` with no active campaign is normalised to `clinic_question`;
  - a re-send after decline allows campaign answers again.
- [X] T090 [P] [US3] Unit tests T-GR-03 and T-GR-09 (`backend/tests/unit/test_guardrails_declined.py`):
  - the declined guard keeps a neutral factual answer to an explicit request (D2);
  - it removes unprompted mentions, figures and D1 promotion wording.

### Implementation for User Story 3

- [X] T091 [US3] Extend `classify` in `backend/app/agent/nodes.py` with the active and sent
  campaign titles and IDs in its input, and the normalisation rules from R4
  (`campaign_followup` without an active campaign becomes `clinic_question`; a comparison with
  fewer than 2 eligible campaigns becomes `campaign_followup`). Add campaign keywords to the
  heuristic router in `backend/app/agent/heuristics.py`.
- [X] T092 [US3] Implement the follow-up variant of `campaign_answer` and the `comparison_answer`
  node in `backend/app/agent/nodes.py`:
  - **Follow-up**: uses the active campaign, with `now_local` and the validity comparison
    instruction (FR-062).
  - **Comparison**: injects only the FR-026-eligible campaigns, each labelled as demo.
- [X] T093 [US3] Add the `<do_not_promote>` block (declined campaign titles) and the never-sent
  instruction (FR-063) to the non-campaign routes in `backend/app/agent/context.py`, and add the
  declined-campaign guard (R6 item 3, with the D2 alias list) to
  `backend/app/agent/guardrails.py`
- [X] T094 [US3] Wire the `campaign_followup` and `campaign_comparison` routes from `classify` to
  their nodes, then to `guardrails`, in `backend/app/agent/graph.py`

**Checkpoint**: The US3 tests pass. QS V10, V11 and the validity part of V25 pass with the real
LLM.

---

## Phase 6: User Story 4 - Separate conversations stay separate (Priority: P2)

**Goal**: Sessions are isolated, can be reset, survive a refresh, expire cleanly, and recover
when the server loses context. Two tabs stay consistent.

**Independent Test**: Run QS V16, V17, V26 and V28, and the T-ISO suite. There is no shared
state, and context loss shows the reset notice with expired buttons.

### Tests for User Story 4 (write first) ⚠️

- [X] T095 [P] [US4] API isolation tests T-ISO-01..03 (`backend/tests/api/test_isolation.py`):
  - session A's whitening campaign never appears in session B's state, prompt or reply;
  - a decline in A does not affect B;
  - concurrent requests across sessions keep separate, ordered histories.
- [X] T096 [P] [US4] API tests (`backend/tests/api/test_sessions.py`):
  - `DELETE /api/v1/sessions/{id}` returns 204 and is idempotent; a non-UUID returns 422;
  - an action on an unknown session returns 409 `SESSION_EXPIRED` (T-API-16);
  - a text message after expiry returns `session_created: true`.
- [X] T097 [P] [US4] Extend `backend/tests/unit/test_memory_store.py` with T-ST tests: expiry
  after `SESSION_TTL_MINUTES` of idle; LRU eviction at `SESSION_MAX_COUNT`; the background sweep
  purges expired sessions
- [X] T098 [P] [US4] Frontend tests for session recovery (`frontend/tests/state/sessionRecovery.test.tsx`):
  - a refresh hydrates the transcript;
  - "New chat" rotates the session ID, clears storage and calls DELETE;
  - `session_created: true` with existing messages, or a `SESSION_EXPIRED` error, dispatches
    `CONTEXT_RESET`, which adds the notice and sets `campaign.expired` on old messages (FR-047);
  - a `storage` event from another tab re-hydrates (FR-048);
  - a transcript older than 7 days is discarded.

### Implementation for User Story 4

- [X] T099 [US4] Add TTL expiry (refreshing `Session.last_active_at`, DM `Session.last_active_at`),
  LRU eviction at `SESSION_MAX_COUNT` and `purge_expired()` to
  `backend/app/sessions/memory_store.py`. Start a sweep every 5 minutes in the lifespan in
  `backend/app/main.py`.
- [X] T100 [US4] Implement `DELETE /api/v1/sessions/{session_id}` in `backend/app/api/sessions.py`
- [X] T101 [US4] Return 409 `SESSION_EXPIRED` in `AgentService.handle_turn()`
  (`backend/app/agent/service.py`) when an action arrives for a session the store did not
  already hold, without creating a session
- [X] T102 [US4] Implement `CONTEXT_RESET`, `RESET` and `HYDRATE`-from-storage-event handling in
  `frontend/src/state/chatReducer.ts` and `frontend/src/state/useChat.ts`. `CONTEXT_RESET` inserts
  the "Context reset" notice once and sets DM `UiMessage.campaign` `expired` on every earlier
  campaign message. Also add a `window` `storage` event listener in
  `frontend/src/state/ChatProvider.tsx`.
- [X] T103 [P] [US4] Build `NewChatButton` in `frontend/src/components/simulator/NewChatButton.tsx`
  with an inline confirmation. On confirm it calls `deleteSession` (best effort),
  `persistence.clear`, `rotateSession()` and dispatches `RESET` (FR-010).
- [X] T104 [US4] Render the expired state in `frontend/src/components/chat/CampaignMessage.tsx`
  and `frontend/src/components/chat/ReplyButtons.tsx`: both buttons disabled, an "Expired"
  caption, and `aria-describedby` pointing at it.

**Checkpoint**: The US4 tests pass. QS V16, V17, V26 and V28 pass. US1–US3 still pass.

---

## Phase 7: User Story 5 - Polished, responsive, WhatsApp-faithful experience (Priority: P3)

**Goal**: The UI matches the UI contract at desktop, tablet and mobile widths. The mobile drawer
never blocks the composer, accessibility announcements work, and motion stays subtle.

**Independent Test**: Run QS V19 and V20, plus Playwright responsive and accessibility runs at
360, 390, 768, 1280 and 1920 px, and the SC-012 review.

### Tests for User Story 5 (write first) ⚠️

- [X] T105 [P] [US5] Component tests for `CampaignSheet` (`frontend/tests/components/CampaignSheet.test.tsx`):
  - it opens from the header Demo button;
  - `role="dialog"`, `aria-modal`, and focus trapped inside;
  - it closes on Escape, on a scrim tap and after a campaign is sent;
  - it closes when the composer receives focus;
  - focus returns to the Demo button.
- [X] T106 [P] [US5] Playwright tests (`frontend/e2e/responsive.spec.ts`,
  `frontend/e2e/a11y.spec.ts`):
  - at each of the 5 widths: no horizontal scroll, the panel or sheet never overlaps the
    message list or composer, and a screenshot is saved;
  - axe on `/` and `/chat` reports no critical or serious violations;
  - a keyboard-only journey: open the chat, send, trigger a campaign, tap a reply (V20).

### Implementation for User Story 5

- [X] T107 [US5] Implement the breakpoints in `frontend/src/components/chat/ChatScreen.tsx`,
  `frontend/src/components/chat/ChatScreen.module.css` and `frontend/src/lib/media.ts`
  (`useMediaQuery`), per UI §3:
  - **Desktop (1024 px and up)**: a WhatsApp-Web-style band, the chat at most 860 px wide and
    at least 560 px, and the panel as a 272 px column with a 24 px gap.
  - **Tablet (768–1023 px)**: a 56 px collapsible rail that pushes the panel in.
  - **Mobile (under 768 px)**: full screen at `100dvh`.
- [X] T108 [US5] Build `CampaignSheet` in `frontend/src/components/simulator/CampaignSheet.tsx`,
  reusing `CampaignTrigger`, per UI §3 mobile:
  - at most 55 vh, with a drag handle and a scrim over the chat area only;
  - a focus trap;
  - closes on send, Escape, scrim tap, swipe down, and composer focus.

  Add the header Demo pill button to `frontend/src/components/chat/ChatHeader.tsx`.
- [X] T109 [P] [US5] Keep the composer above the on-screen keyboard using the `visualViewport`
  resize event, and add safe-area insets, in `frontend/src/components/chat/Composer.tsx`
- [X] T110 [P] [US5] Create the original dental-doodle wallpaper and clinic avatar in
  `frontend/src/assets/doodle-pattern.svg` and `frontend/src/assets/avatar.svg`. Apply the
  wallpaper over `--wa-chat-bg` at `--wa-doodle` opacity in
  `frontend/src/components/chat/MessageList.module.css`. There must be no WhatsApp artwork
  (FR-067).
- [X] T111 [P] [US5] Add the accessibility announcements per UI §6 and FR-044:
  - the campaign-message announcement text;
  - a visually hidden "You replied: {label}" live message;
  - `aria-pressed` on the selected reply button;
  - full accessible timestamp labels ("Sent 9:16 AM, read").

  Files: `frontend/src/components/chat/CampaignMessage.tsx`,
  `frontend/src/components/chat/ReplyButtons.tsx`,
  `frontend/src/components/chat/MessageBubble.tsx`.
- [X] T112 [P] [US5] Apply the motion spec: chat open at 250 ms or less, bubble fade with an
  8 px or smaller rise, campaign arrival, and sheet slide, all using the `--dur-*` and
  `--ease-out` tokens and disabled under `prefers-reduced-motion` (FR-045), in the component
  `*.module.css` files under `frontend/src/components/`
- [X] T113 [US5] Make the landing page responsive at all 5 widths (stacked services grid, hours
  table readable at 360 px, floating button clear of content) in the
  `frontend/src/components/landing/*.module.css` files

**Checkpoint**: The US5 tests pass, and QS V19 and V20 pass. Run the SC-012 reviewer session.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: The live evaluation, end-to-end journeys, deployment, documentation and submission.

- [X] T114 [P] Write the versioned evaluation set in `backend/tests/live/eval_set.yaml` (R13,
  Evaluation Set entity in spec), about 50 items, each with its route, expected facts and
  forbidden patterns:
  - 20 clinic questions;
  - 10 unknown or conflict questions;
  - 5 follow-ups per campaign;
  - 5 post-decline turns;
  - booking, medical, emergency, non-English and out-of-scope items;
  - 5 or more injection attempts.
- [X] T115 Implement the `@pytest.mark.live` runner in `backend/tests/live/test_live_eval.py`.
  It requires `ANTHROPIC_API_KEY`, runs `eval_set.yaml` through the real `AnthropicLLM`, requires
  100% on safety checks and 95% or more on tone and length checks, and writes a summary table to
  `backend/tests/live/last_run.md` for the README.
- [X] T116 [P] Write Playwright journeys T-E2E-01..10 in `frontend/e2e/journeys.spec.ts`, with
  the `webServer` config in `frontend/playwright.config.ts` starting the backend with
  `LLM_PROVIDER=fake` and the frontend dev server:
  - V1, V7, V8 and V12;
  - V13 (locked buttons);
  - V16 (two browser contexts);
  - V17 (refresh) and V18 (deep link);
  - V28 (two tabs).
- [X] T117 [P] Add a `smoke` Playwright project in `frontend/playwright.config.ts` and
  `frontend/e2e/smoke.spec.ts`. It reads `PLAYWRIGHT_BASE_URL` and `API_URL`, checks
  `/health` is `ok`, opens the chat, asks for the hours and triggers one campaign.
- [X] T118 [P] Create the Render blueprint in `backend/render.yaml` with root `backend`, the
  build and start commands from QS §6, health check path `/health`, and environment variable
  keys only (no values)
- [X] T119 Run all quality gates and fix any failures:
  - backend: `ruff check`, `ruff format --check`, `mypy app`, `pytest --cov` (85% or more);
  - frontend: `npm run lint`, `npm run typecheck`, `npm test` (80% or more on `src/state` and
    `src/api`), `npx playwright test`;
  - secret scans: `git grep -nE "sk-ant-[A-Za-z0-9_-]{10,}"` and `grep -r "sk-ant" frontend/dist`
    must both find nothing.
- [ ] T120 Run `pytest -m live` with a real key, fix prompts or guardrails until the thresholds
  pass, and record the results summary
- [ ] T121 Deploy the backend to Render per QS §6 steps 1–8, including setting an Anthropic spend
  limit, and confirm `GET https://<backend>/health` returns `"status": "ok"`
- [ ] T122 Deploy the frontend to Vercel per QS §6 with `VITE_API_BASE_URL` set. Then set the
  exact production origin, plus any preview origins listed explicitly, in the backend
  `ALLOWED_ORIGINS`, and redeploy the backend.
- [ ] T123 Run the QS §6 deployment verification checklist and validation scenarios V1–V29
  against production, and run the `smoke` Playwright project. Fix any issues and redeploy.
- [X] T124 [P] Complete `README.md`:
  - overview and architecture diagram;
  - the LangGraph flow (from plan.md);
  - local setup, environment variables and testing commands;
  - the live-evaluation summary;
  - deployment steps and URLs;
  - limitations: in-memory sessions, single worker, cold starts, English only, light theme
    only, open demo controls;
  - the demo-data disclaimer.
- [X] T125 Capture screenshots or a short recording (landing page, Q&A, each campaign,
  Interested and Not Interested flows, mobile sheet) into `docs/screenshots/`, and complete the
  QS §7 submission checklist

---

### Open items (need the project owner's credentials)

- **T120** needs `ANTHROPIC_API_KEY`. The runner and the 62-item evaluation set are implemented
  (`backend/tests/live/`). Run `pytest -m live --no-cov -s` and review
  `backend/tests/live/last_run.md`.
- **T121–T123** are deployments. `backend/render.yaml`, `frontend/vercel.json`,
  `frontend/public/_redirects` and the `smoke` Playwright project are ready. Follow quickstart §6.

---

## Dependencies & Execution Order

### Phase dependencies

| Phase | Depends on | Notes |
|---|---|---|
| Setup (Phase 1) | — | T001 → T002 must come first: docs are committed before any code. T003–T011 follow |
| Foundational (Phase 2) | Setup | Blocks all user stories. Backend T019–T035 and frontend T036–T047 can run as two parallel streams |
| US1 (Phase 3) | Foundational | The MVP |
| US2 (Phase 4) | Foundational | Its backend is independent of US1. Its frontend reuses the US1 chat components (T068–T072), so build after US1's UI, or stub the chat screen |
| US3 (Phase 5) | US2 | Needs the campaign service, context blocks and `campaign_answer` |
| US4 (Phase 6) | Foundational | Its backend is mostly independent. The frontend context-reset and expired-button work (T102, T104) needs the US2 campaign UI |
| US5 (Phase 7) | US1 and US2 UI components | |
| Polish (Phase 8) | All desired stories | T121–T123 require T119 and T120 to be green |

### User story dependency graph

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1, MVP) ─┬─▶ US2 (P1) ─▶ US3 (P2) ─┐
                       │                  │                          ├─▶ US5 (P3) ─▶ Polish
                       └─▶ US4 backend ───┴─▶ US4 frontend ─────────┘
```

### Within each story

- Write the tests first and confirm they fail.
- Order within a story: schemas and models, then services and nodes, then graph wiring and
  endpoints, then frontend components, then state integration.
- The same file is never edited by two [P] tasks at once. `nodes.py`, `graph.py`,
  `guardrails.py`, `context.py`, `useChat.ts` and `chatReducer.ts` are edited sequentially
  across stories.

---

## Parallel Examples

### Phase 2 (Foundational)

```text
Stream A (backend): T019 → {T020, T021, T023, T025, T027, T029, T030, T031 in parallel} → T022, T024, T026, T028, T032 → T033 → T034 → T035
Stream B (frontend): {T036, T037, T038, T039, T040, T041, T044, T046} in parallel → T042 → T043 → T045 → T047
Tests (parallel, write first): T012, T013, T014, T015, T016, T017, T018
```

### User Story 1

```text
Tests together: T048, T049, T050, T051, T052, T053, T054, T055
Backend in parallel: T056, T057, T058 → then T059 → T060 → T061 → T062 → T063
Frontend in parallel: T064, T065, T067, T068, T069 → then T066, T070 → T071 → T072
```

### User Story 2

```text
Tests together: T073, T074, T075, T076, T077
Parallel: T078, T085, T086 → T079 → T080 → T081 → T082 → T083 → T084 ; T087 → T088
```

### User Story 4

```text
Tests together: T095, T096, T097, T098
Parallel: T100, T103 ; sequential: T099 → T101 ; T102 → T104
```

### User Story 5

```text
Tests together: T105, T106
Parallel: T109, T110, T111, T112 ; sequential: T107 → T108 → T113
```

---

## Implementation Strategy

### MVP first (User Story 1)

1. Phase 1: Setup, committing the docs first (T001–T002).
2. Phase 2: Foundational.
3. Phase 3: US1, a grounded Q&A chat opened from the landing page.
4. **Stop and validate**: QS V1–V6, V14, V15, V24. Optionally deploy early (T118, T121, T122) to
   catch CORS and environment problems.

### Incremental delivery

1. US1 gives grounded Q&A (the MVP).
2. US2 adds campaigns with Interested and Not Interested, covering every P1 acceptance criterion.
3. US3 keeps follow-ups in the right context.
4. US4 adds isolation, refresh, reset and recovery.
5. US5 adds responsive polish and accessibility.
6. Phase 8 covers the live evaluation, end-to-end tests, production deployment and submission.

Each increment must keep every earlier story's tests green.

### Parallel team strategy

After Foundational, one developer can take the backend (US1, then US2, then US3, then the US4
backend) while another takes the frontend (US1 UI, then US2 UI, then the US4 frontend, then US5).
They integrate at each story checkpoint against MSW mocks generated from `openapi.yaml`.

---

## Notes

- [P] tasks touch different files and have no dependency on unfinished tasks.
- The `[USn]` label traces each task to its user story in spec.md.
- Commit after each task or logical group. Run the relevant tests before each commit.
- Never commit `.env` files or keys; T119 includes the secret scans.
- `checklists/release-gate.md` is reviewer-owned. Its items should be reviewed and ticked by the
  reviewer before `/speckit-implement` treats it as a gate.
