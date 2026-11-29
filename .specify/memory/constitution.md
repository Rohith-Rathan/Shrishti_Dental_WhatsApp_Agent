<!--
SYNC IMPACT REPORT
==================
Version change: (unversioned template) → 1.0.0
Bump rationale: First ratified constitution. All template placeholders replaced with
project-specific governance, so this is the initial MAJOR baseline.

Modified principles (template placeholder → new title):
  - [PRINCIPLE_1_NAME] → I. Separated Client–Server Architecture
  - [PRINCIPLE_2_NAME] → II. Modular Backend Responsibilities
  - [PRINCIPLE_3_NAME] → III. Graph-Orchestrated Agent
  - [PRINCIPLE_4_NAME] → IV. Knowledge-Grounded Answers (NON-NEGOTIABLE)
  - [PRINCIPLE_5_NAME] → V. Honest Campaign Disclosure (NON-NEGOTIABLE)

Added principles:
  - VI. Session-Scoped Memory and Campaign Context
  - VII. Patient Safety: No Diagnosis or Medical Advice (NON-NEGOTIABLE)
  - VIII. Secure by Default
  - IX. Professional, Authentic Chat Experience
  - X. Tested Critical Journeys

Added sections:
  - Technology Stack and Data-Handling Rules (was [SECTION_2_NAME])
  - Development Workflow and Quality Gates (was [SECTION_3_NAME])
  - Governance (filled)

Removed sections: None.

Dependent templates: not modified by this command (they read the constitution at runtime).
  - .specify/templates/plan-template.md: "Constitution Check" gates resolve against Principles I–X
  - .specify/templates/spec-template.md: no change required
  - .specify/templates/tasks-template.md: testing task categories align with Principle X

Deferred TODOs: None.
-->

# Srishti Dental WhatsApp Agent Constitution

## Core Principles

### I. Separated Client–Server Architecture

- The frontend (React + Vite) and backend (Python + FastAPI + Uvicorn) MUST live in separate
  project directories, with separate dependency manifests, build steps and deployments.
- The frontend MUST communicate with the backend only through versioned REST endpoints over
  HTTP/JSON (for example `/api/v1/...`). No other coupling (shared files, direct database or
  knowledge-file access) is permitted.
- The frontend MUST NOT call the Anthropic API, import an Anthropic SDK, or hold any LLM
  credential. Every LLM call MUST originate from the backend.
- The backend base URL MUST be supplied to the frontend through build-time configuration
  (for example `VITE_API_BASE_URL`), never hard-coded per environment.

**Rationale:** A strict boundary keeps secrets on the server, allows independent deployment on
Vercel/Netlify and Render/Railway, and makes each side testable in isolation.

### II. Modular Backend Responsibilities

The backend MUST separate the following responsibilities into distinct modules, each with a
single purpose and no circular imports:

| Responsibility | Owns | MUST NOT |
|---|---|---|
| API routes | HTTP endpoints, request/response schemas, status codes | Contain prompt text, graph logic or file parsing |
| Agent orchestration | LangGraph graph, nodes, edges, state, prompts | Handle HTTP concerns or read env vars directly |
| Knowledge access | Loading and querying `clinic_knowledge.md` | Read or mix in campaign data |
| Campaign handling | Loading `campaigns.md`, campaign lookup, interest actions | Read or mix in general clinic data |
| Session memory | Per-session conversation history and active campaign | Call the LLM |
| Configuration | Typed settings loaded from environment variables | Contain secret default values |

- Dependencies between modules MUST flow through explicit interfaces (functions, classes or
  FastAPI dependency injection) so each module can be unit-tested with fakes.
- Code MUST be readable and maintainable: type hints on all public Python functions, Pydantic
  models for all API payloads, descriptive names, and no dead or commented-out code merged.

**Rationale:** Clear seams make the agent's behaviour auditable and let any layer be replaced
(for example, swapping in-memory sessions for Redis) without rewriting the others.

### III. Graph-Orchestrated Agent

- The agent flow MUST be defined as a LangGraph `StateGraph` with an explicit, typed state
  object. LangChain-only orchestration is permitted only if LangGraph is demonstrably
  unsuitable, and that deviation MUST be justified in the feature plan.
- The graph MUST contain an explicit routing step that classifies each turn as at least one of:
  general clinic question, campaign-related conversation (including button actions), or
  out-of-scope / safety-sensitive request. Routing decisions MUST be inspectable in state.
- Campaign button actions (`campaign_interested`, `campaign_not_interested`) MUST be handled
  deterministically by graph logic, not left to free-form LLM interpretation.
- The LLM MUST be Anthropic Claude Haiku 5.5, called through the Anthropic API. The model ID
  MUST be read from configuration (default `claude-haiku-5-5`, the ID published in Anthropic's
  documentation) and MUST NOT be scattered as literals across the codebase.
- LLM calls MUST have a timeout and bounded retries. On failure, the agent MUST return the
  fallback response defined in Principle IV rather than an empty or stack-trace reply.

**Rationale:** An explicit graph makes state transitions testable and prevents campaign logic
from leaking into general clinic answers.

### IV. Knowledge-Grounded Answers (NON-NEGOTIABLE)

- `clinic_knowledge.md` is the sole source of truth for clinic facts. `campaigns.md` is the sole
  source of truth for campaign data. Both MUST be stored in the backend project and loaded
  read-only at runtime.
- Clinic knowledge and campaign data MUST remain separate sources: loaded by separate modules,
  injected into prompts as clearly labelled separate context blocks, and never merged into a
  single undifferentiated document.
- The agent MUST NOT invent or estimate clinic facts, treatment prices, appointment
  availability, insurance coverage, opening hours, treatment durations, parking, email
  addresses, or any detail absent from the knowledge files.
- The agent MUST follow the data-gap rules in `clinic_knowledge.md` §9 (for example, never state
  a single experience figure; use clinic-website opening hours; use Madhapur, Hyderabad).
- General treatment pricing questions MUST be answered with the policy that cost is discussed
  after consultation, plus clinic contact details. Campaign demo prices MUST NOT be presented as
  general clinic pricing.
- When information is missing or conflicting, the agent MUST use the fallback response:
  "I'm not sure about that information. Please contact Srishti Dental Clinic at
  +91 73861 02171 for confirmation."

**Rationale:** Patients act on what the agent says. Fabricated prices, hours or availability
would mislead them and misrepresent the clinic.

### V. Honest Campaign Disclosure (NON-NEGOTIABLE)

- All campaign records in `campaigns.md` are simulated demonstration data
  (`DEMO_ONLY_NOT_VERIFIED`). Every agent reply that states a campaign date, price, discount,
  slot count, validity period or eligibility term MUST clearly identify it as sample or demo
  data.
- The agent MUST NEVER present campaign data as a verified or confirmed Srishti Dental Clinic
  offer, and MUST direct users to +91 73861 02171 to confirm real pricing and appointments.
- The agent MUST NOT invent campaign details absent from the campaign record (for example, EMI
  amounts, tenure or interest rates for the braces campaign).
- Campaign details from different campaigns MUST NOT be mixed unless the user explicitly asks to
  compare them.
- The UI MUST visibly label campaign messages and campaign controls as demo content.

**Rationale:** The assignment requires invented offers; honesty requires that no user mistakes
them for real ones.

### VI. Session-Scoped Memory and Campaign Context

- Conversation memory MUST be maintained per session, keyed by a session identifier generated
  by the backend or validated by it. One session's history or active campaign MUST NEVER be
  readable from, or influence, another session.
- The most recently sent or selected campaign MUST be stored as `active_campaign` in session
  state. Free-text follow-up questions MUST be answered using that campaign's context.
- A "Not Interested" action MUST mark that campaign as declined in session state. While
  declined, the agent MUST NOT promote, re-offer or append marketing for that campaign. It MAY
  answer factual questions the user explicitly asks about it, without promotional language.
- Session memory MUST be accessed through a storage interface. An in-memory store with a
  time-to-live and a bounded history length is acceptable for the demo; the interface MUST allow
  a persistent store to be substituted without changing agent or route code.
- Users MUST be able to reset a session, which clears its history and campaign state.

**Rationale:** Correct follow-up answers depend on remembering which campaign is in play, and
respecting "Not Interested" is basic consent.

### VII. Patient Safety: No Diagnosis or Medical Advice (NON-NEGOTIABLE)

- The agent MUST NOT diagnose conditions, interpret symptoms as a specific disease, recommend
  medications or dosages, or promise treatment outcomes or suitability.
- For symptom or treatment concerns, the agent MAY share only the general information present in
  `clinic_knowledge.md` and MUST guide the patient to consult the dentist or contact the clinic.
- For emergencies, the agent MUST advise calling or messaging +91 73861 02171 and MUST NOT
  promise an appointment, after-hours availability or Monday availability.
- Safety rules MUST be enforced in the system prompt and verified by tests (Principle X).

**Rationale:** A chat agent is not a clinician; unsafe advice can cause real harm.

### VIII. Secure by Default

- Secrets (for example `ANTHROPIC_API_KEY`) MUST be read only from environment variables on the
  backend. They MUST NOT appear in frontend code or bundles, source control, logs, error
  messages or API responses.
- `.env` files MUST be git-ignored. A committed `.env.example` MUST list every required variable
  with placeholder values only.
- CORS MUST allow only the origins listed in configuration (for example `ALLOWED_ORIGINS`).
  Wildcard origins MUST NOT be used in any deployed environment.
- Every API input MUST be validated with Pydantic: required fields, types, maximum message
  length, allowed campaign IDs and allowed action values. Invalid input MUST be rejected with a
  4xx response before reaching the agent.
- All errors MUST use one consistent JSON envelope, for example
  `{"error": {"code": "<MACHINE_CODE>", "message": "<human-readable text>"}}`. Internal
  exceptions, stack traces and upstream LLM error bodies MUST NOT be returned to clients.
- User-supplied text MUST be treated as data in prompts. It MUST NOT be able to override system
  instructions, knowledge boundaries or safety rules.

**Rationale:** Leaked keys cost money and trust. Strict validation and narrow CORS shrink the
attack surface.

### IX. Professional, Authentic Chat Experience

- The application MUST have a modern, polished, professional UI with a clear visual hierarchy
  and a single design-token system (colours, typography scale, spacing scale, radii, shadows)
  reused across all components.
- The chat simulator MUST closely reproduce the familiar WhatsApp chat experience: a chat header
  with the clinic name and avatar, a patterned conversation background, incoming and outgoing
  bubbles with tails, timestamps and delivery ticks, date separators, a typing indicator, a
  bottom composer with send control, and interactive reply buttons rendered under campaign
  messages.
- The simulator MUST be clearly identified as a simulator and MUST NOT use official
  WhatsApp/Meta logos or imply an official integration.
- The layout MUST be responsive from 360px mobile width to desktop, with no horizontal page
  scroll, and MUST auto-scroll to the newest message.
- Campaign controls (choosing and sending a campaign) MUST be accessible without covering,
  interrupting or visually competing with the active chat: for example, a side panel on desktop
  and a non-blocking drawer or sheet on mobile.
- Interactive elements MUST be keyboard accessible, have visible focus states and accessible
  names, and meet WCAG 2.1 AA colour contrast. Loading and error states MUST be shown inline in
  the chat rather than through blocking alerts.
- UI components MUST be reusable and composed (for example `MessageBubble`,
  `InteractiveButtons`, `CampaignPanel`). Styling MUST NOT be duplicated ad hoc across components.

**Rationale:** The simulator is how reviewers judge the agent; a faithful, polished experience
makes the behaviour credible and easy to evaluate.

### X. Tested Critical Journeys

The following MUST have automated tests before a feature is considered complete:

- **API behaviour:** success responses, validation failures, unknown campaign IDs, consistent
  error envelope, CORS rejection of disallowed origins, and health check.
- **Campaign actions:** sending a campaign sets `active_campaign`; "I'm Interested" returns
  campaign details with demo disclosure; "Not Interested" stops promotion in later turns;
  switching campaigns replaces the active context without mixing details.
- **Session isolation:** two concurrent sessions never share history or campaign state; reset
  clears state.
- **Knowledge-grounded answers:** opening hours, address, doctor and booking answers match
  `clinic_knowledge.md`; price questions produce no invented price; unknown facts produce the
  fallback response; diagnosis requests are declined.
- **Agent routing:** representative inputs route to the correct graph branch.
- **Frontend:** message rendering, interactive button clicks, campaign panel behaviour and
  error-state display.

Testing rules:

- Unit and integration tests MUST NOT call the live Anthropic API; the LLM MUST be replaced by a
  deterministic fake. A separate, opt-in evaluation suite MAY call the live model to check
  grounding and safety behaviour.
- Backend tests MUST use pytest (with FastAPI `TestClient` or `httpx`). Frontend tests MUST use
  Vitest and React Testing Library.
- A bug fix MUST include a regression test that fails before the fix.

**Rationale:** The agent's value lies in its boundaries; those boundaries are only real if tests
prove them.

## Technology Stack and Data-Handling Rules

**Mandated stack:**

| Layer | Technology |
|---|---|
| Frontend | React with Vite |
| Backend | Python, FastAPI, Uvicorn |
| Orchestration | LangGraph (LangChain only with documented justification) |
| LLM | Anthropic Claude Haiku 5.5 via the Anthropic API (model ID from config, default `claude-haiku-5-5`) |
| Knowledge | Markdown files in the backend project (`clinic_knowledge.md`, `campaigns.md`) |
| Transport | REST over HTTP/JSON |
| Deployment | Frontend on Vercel or Netlify; backend on Render, Railway or equivalent |

Introducing a new framework, datastore or external service MUST be justified in the feature plan
against this table.

**Data-handling rules:**

- Knowledge files are read-only at runtime. Edits to them are content changes and MUST be
  reviewed for accuracy; campaign edits MUST keep the `DEMO_ONLY_NOT_VERIFIED` status unless
  real clinic approval is documented.
- Campaign identifiers and button action values MUST match those defined in `campaigns.md`
  (`free-dental-checkup-camp`, `teeth-whitening-festive-offer`,
  `braces-aligners-consultation`; `campaign_interested`, `campaign_not_interested`).
- Dates and times MUST be interpreted in Asia/Kolkata; currency MUST be displayed as INR.
- Logs MUST NOT contain secrets. Logged message content MUST be limited to what debugging
  requires, and personal details (names, phone numbers) MUST NOT be logged.
- Session data MUST expire after a configured idle period and MUST NOT be used for any purpose
  beyond the conversation.
- The backend MUST expose a lightweight health endpoint that does not call the LLM.

## Development Workflow and Quality Gates

- Features follow the Spec Kit flow: specify → clarify (as needed) → plan → tasks → implement.
  Every plan MUST include a Constitution Check against Principles I–X and MUST record any
  justified deviation in its Complexity Tracking section.
- A change MUST NOT be merged unless:
  1. All automated tests pass (backend and frontend).
  2. Linting and formatting pass (for example Ruff for Python, ESLint and Prettier for the
     frontend).
  3. No secrets appear in the diff, and `.env.example` is updated for any new variable.
  4. API contract changes are reflected in the Pydantic schemas and frontend API client together.
  5. UI changes are checked at mobile and desktop widths.
- Prompts are code: system prompts and routing instructions MUST live in version-controlled
  modules, and changes to them MUST be accompanied by updated tests of grounding and safety
  behaviour.
- Deployment configuration (environment variables, allowed origins, API base URL) MUST be
  documented in the README for both frontend and backend.

## Governance

- This constitution supersedes all other practices, conventions and preferences for this
  project. Where guidance conflicts, this document wins.
- New features MUST NOT violate these principles or weaken the agent's knowledge, disclosure,
  privacy or safety boundaries. A feature that requires such weakening MUST be rejected or
  redesigned; it MUST NOT be merged with a deviation note.
- Amendments require: a written proposal describing the change and its rationale, an updated
  Sync Impact Report, a semantic version bump, and review of dependent Spec Kit templates for
  consistency.
- Versioning policy:
  - MAJOR: removal or backward-incompatible redefinition of a principle or governance rule.
  - MINOR: a new principle or section, or materially expanded guidance.
  - PATCH: clarifications, wording and typo fixes with no change in meaning.
- Compliance review: every plan's Constitution Check, every task list and every code review MUST
  verify compliance with Principles I–X. Unjustified complexity or unexplained deviation is a
  blocking review finding.

**Version**: 1.0.0 | **Ratified**: 2026-11-29 | **Last Amended**: 2026-11-29
