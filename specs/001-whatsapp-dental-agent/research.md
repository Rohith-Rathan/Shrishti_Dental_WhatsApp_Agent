# Phase 0 Research: Srishti Dental WhatsApp Agent Simulator

**Feature**: `001-whatsapp-dental-agent` | **Date**: 2026-11-29

Each entry records a decision, why it was chosen, and the alternatives rejected. All
"NEEDS CLARIFICATION" items from the Technical Context are resolved here.

---

## R1. LLM integration inside LangGraph

**Decision**: Orchestrate with a LangGraph `StateGraph`. Inside graph nodes, call Claude through
the official `anthropic` Python SDK (`AsyncAnthropic`), wrapped in a small `LLMClient` protocol
owned by the agent module. Do not use `langchain-anthropic`.

**Rationale**:
- LangGraph supplies explicit, testable routing and typed state (Constitution III), and does not
  require LangChain chat-model wrappers. Nodes are plain async functions.
- The official SDK exposes the current API surface directly: `output_config` (effort, structured
  output format), prompt caching blocks, typed errors (`APITimeoutError`, `RateLimitError`,
  `APIStatusError`, `APIConnectionError`) and `stop_reason == "refusal"`. A wrapper can lag
  behind these new parameters.
- An `LLMClient` protocol with `complete(...)` and `classify(...)` methods lets tests inject a
  deterministic `FakeLLM` (Constitution X).

**Alternatives considered**:
- `langchain-anthropic` `ChatAnthropic`: adds a dependency layer and a second place to configure
  the model, with no benefit for a graph of plain nodes.
- Pure LangChain agent with tools: the constitution prefers LangGraph, and tool-calling agents
  are unnecessary for a fixed, small knowledge base.

## R2. Model and request parameters

**Decision**:
- **Model**: `ANTHROPIC_MODEL` environment variable, default `claude-haiku-5-5` (the published
  Claude Haiku 5.5 ID, with no date suffix).
- **Answer calls**: non-streaming `messages.create`, `max_tokens=1024`,
  `output_config={"effort": "low"}`. Thinking is left at the model default (adaptive). Do not
  send `temperature`/`top_p`/`top_k`, because non-default values return a 400 on Haiku 5.5.
  Do not use assistant prefill, because it is rejected on this model family.
- **Classifier call**: `messages.parse()` with a Pydantic `IntentResult` schema (structured
  output via `output_config.format`), `max_tokens=256`, effort `low`.
- **Client and time budget** (spec FR-050, SC-002; resolves checklist CHK020):

  | Call or limit | Setting | Default | Notes |
  |---|---|---|---|
  | Classifier | `LLM_CLASSIFY_TIMEOUT_SECONDS` | `3` | `max_retries=0`. On timeout the heuristic router is used (R4) |
  | Answer | `LLM_ANSWER_TIMEOUT_SECONDS` | `6` | `max_retries=1`, using the SDK's own backoff retry for 408/409/429/5xx and connection errors. No custom retry loop |
  | Whole turn | `TURN_DEADLINE_SECONDS` | `15` | The graph invocation is wrapped in `asyncio.wait_for`. If it expires, the fallback reply is returned with HTTP 200 |
  | Frontend request | `AbortController` | 20 s | Longer than the server deadline plus network time, so the patient always gets a reply or an inline error within 20 s |

  Worst case: 3 s + 2 × 6 s + backoff is about 15–16 s, which the turn deadline caps.
- **Refusals**: check `stop_reason` before reading content. If it is `"refusal"`, use the
  standard fallback text. Haiku 5.5 has no server-side fallback option.

**Rationale**: Short WhatsApp-style replies need low latency (SC-002: 95% within 8 s). Low effort
keeps Haiku fast while adaptive thinking stays available for harder questions. Structured output
makes classification parseable without string matching.

**Alternatives considered**: Streaming replies over Server-Sent Events. This was rejected for v1:
WhatsApp shows whole messages (not token streams), the REST/JSON contract stays simpler, and the
typing indicator covers the wait.

## R3. Knowledge injection: full document versus retrieval

**Decision**: Load `clinic_knowledge.md` once at startup and inject the whole file into the
system prompt as a clearly delimited `<clinic_knowledge>` block. Mark it with
`cache_control: {"type": "ephemeral"}` so repeated requests reuse the cached prefix. Do not use
a vector database or embeddings.

**Rationale**:
- The file is about 6–7K tokens. Passing it whole removes the chance that retrieval misses a
  relevant fact (for example, the data-gap rules in §9 or the guardrails in §10).
- Haiku 5.5 has a 1M-token context window. The cacheable-prefix minimum (512 tokens) is easily
  met, so cached reads cut cost and time-to-first-token on every turn after the first.
- The constitution forbids unjustified infrastructure, and the spec says no vector database
  unless justified.

**Alternatives considered**:
- Section-level keyword retrieval (BM25): a reasonable future option if the knowledge base grows
  past about 50K tokens. Today it only adds a way to miss facts.
- A vector database (Chroma, pgvector): unjustified for one small static file.

**Cache-ordering rule**: system blocks are rendered in this order: (1) persona and rules,
(2) clinic knowledge with the cache breakpoint, (3) per-turn campaign context after the
breakpoint. Nothing time-varying (timestamps, session IDs) goes before the breakpoint. The
current date (Asia/Kolkata) goes in block 3 so it never invalidates the cache.

## R4. Conversation routing strategy

**Decision**: Use hybrid routing in the graph:
1. **Deterministic first.** A request carrying a reply-button `action` goes straight to the
   campaign-action node. An emergency keyword match (for example "knocked out", "severe pain",
   "bleeding heavily", "swelling", "accident") goes straight to the emergency node.
2. **LLM classification second.** Free text is classified by a structured-output call into
   `clinic_question | campaign_followup | campaign_comparison | medical_advice |
   booking_request | greeting | out_of_scope`. "Are you a bot?" counts as `clinic_question`,
   answered per spec FR-057. Non-English messages are classified by meaning, and the answer
   prompt applies FR-058. The classifier sees the user message, the last two turns, and the titles and
   IDs of the session's active and sent campaigns (not the full campaign records).
3. **Normalisation.** `campaign_followup` with no active campaign becomes `clinic_question`.
   `campaign_comparison` with fewer than two sent campaigns becomes `campaign_followup`.
4. **Failure fallback.** If classification fails (timeout or parse error), use a heuristic
   keyword router. If there is an active campaign and the message mentions price, offer, date,
   slot, valid, EMI, discount or included, route to `campaign_followup`; otherwise route to
   `clinic_question`.

**Rationale**: Button actions must be deterministic (FR-031, Constitution III). Emergencies need
the safest, fastest path. Free-text intent is ambiguous ("what's the price?" means different
things with and without an active campaign), which suits a cheap classifier call.

**Alternatives considered**:
- A single LLM call with all context and no routing: violates the constitution's explicit-routing
  requirement and makes campaign mixing harder to prevent and test.
- Pure keyword routing: brittle for paraphrases.

## R5. Campaign action handling

**Decision**:
- **"Not Interested"** is fully deterministic. Mark the campaign `declined` and clear
  `active_campaign_id` if it pointed to this campaign. Reply with a fixed, polite template, for
  example: "No problem, thank you for letting us know. We won't send you more about this offer.
  If you have any other questions about Srishti Dental Clinic, I'm happy to help." No LLM call.
- **"I'm Interested"** marks the campaign `interested`, sets it active, and calls the campaign
  answer node. The prompt includes that campaign's full markdown record and its agent
  instructions, and asks the model to acknowledge interest and summarise the details.
- An action whose `campaign_id` was never sent in this session is rejected with a 409 error. The
  code depends on why the campaign is unknown:
  - **`SESSION_EXPIRED`**: the service had no record of the session at all (expiry or restart;
    spec FR-047). The frontend turns this into the context-reset notice and expires the old
    buttons.
  - **`CAMPAIGN_NOT_SENT`**: the session exists, but this campaign was never sent in it.
- **Re-sending a declined campaign** (spec FR-024) resets its state to `sent` and makes it active
  again. The decline applies only until the clinic explicitly re-sends.
- A repeated action on the same campaign message (same `message_id`) is rejected with a 409
  `ALREADY_RESPONDED` error.

**Rationale**: The decline path must never promote, and a template guarantees that. The interested
path benefits from natural language but is bounded by the campaign record plus guardrails (R6).

## R6. Output guardrails (post-generation checks)

**Decision**: Every LLM reply passes through a deterministic `guardrails` node before it is
returned:
1. **Price guard** (routes without campaign context): if the reply matches a currency pattern
   (`₹`, `Rs.`, `INR`, `rupees`, or a number next to a price word), replace it with the standard
   pricing-policy reply.
2. **Disclosure guard** (routes with campaign context): if the reply contains a campaign figure
   (date, price, discount, slot count) and lacks the demo disclosure phrase, append the standard
   disclosure line: "*Note: this is a simulated demo offer. Dates, prices and slots are
   illustrative, not a confirmed clinic offer. Please confirm with the clinic on
   +91 73861 02171.*"
3. **Declined-campaign guard**: this applies to a campaign whose state is `declined` when the
   current message is not an explicit request about it (spec Definition D2: the message names
   the campaign title or a known alias such as "whitening offer", "check-up camp" or "braces
   consultation", or uses a back-reference like "that offer"). In that case, if the reply
   mentions the campaign or its figures, or uses promotion wording (spec Definition D1: "book
   now", "limited slots", "don't miss", "grab"), the guard removes the offending sentences. If
   nothing useful remains, it uses the out-of-scope or fallback text.
4. **Booking-claim guard**: if the reply contains confirmation wording ("I've booked", "your slot
   is reserved", "appointment confirmed"), replace it with the booking-channels template (spec
   FR-056).
5. **Prompt-leak guard**: if the reply contains distinctive marker strings from the system prompt
   (for example `<clinic_knowledge>` or rule headings), replace it with the fallback (spec FR-061).
6. **Empty or refusal guard**: an empty reply or a refusal becomes the fallback text.

**Rationale**: Prompts alone are probabilistic. These cheap checks make the non-negotiable
principles (IV, V, VII) verifiable in tests even if the model drifts.

**Alternatives considered**: A second "judge" LLM call. Rejected because it adds latency and cost,
and the patterns being guarded are regular enough for code.

## R7. Session memory

**Decision**:
- **Store**: an in-process `InMemorySessionStore` behind a `SessionStore` protocol (`get`,
  `get_or_create`, `save`, `delete`, `purge_expired`). It holds a dict of sessions plus one
  `asyncio.Lock` per session, so requests within a session run one at a time and requests across
  sessions run concurrently.
- **Limits**: idle TTL of `SESSION_TTL_MINUTES=60`, history capped at
  `SESSION_MAX_MESSAGES=30`, and at most `SESSION_MAX_COUNT=1000` sessions (least-recently-used
  eviction). Expired sessions are purged lazily on access, plus by a 5-minute background sweep
  started in the FastAPI lifespan.
- **LLM context**: the last `LLM_HISTORY_TURNS=12` messages are sent as `messages[]`. Campaign
  sends are recorded as assistant turns with an explicit marker, for example
  `[Clinic sent demo campaign: teeth-whitening-festive-offer] <campaign text>`.
- **Session-reset signal**: every `/chat` and `/campaigns/{id}/send` response includes
  `session_created: true` when the server had no record of the `session_id` before the request.
  If the browser holds earlier messages, it then shows the context-reset notice and expires the
  old campaign buttons (spec FR-047).
- **Deployment constraint**: run a single Uvicorn worker. Memory is lost on restart or redeploy,
  and on hosts that sleep idle services (for example the Render free tier). This is documented in
  the README and the `/health` response (`session_store: "in_memory"`).

**Rationale**: Meets the spec's per-session memory requirement without external infrastructure,
and the protocol allows a Redis implementation later without touching agent or route code
(Constitution VI).

**Alternatives considered**:
- Redis or Upstash: durable across restarts, but an extra service and secret for a demo.
  Documented as the upgrade path.
- LangGraph checkpointer (`MemorySaver`): would duplicate session state outside the store and
  couple memory to the graph library. The graph is kept stateless per invocation instead.

## R8. Session identity

**Decision**: The frontend generates a UUID v4 with `crypto.randomUUID()` on first visit and
stores it in `localStorage` (`srishti.sessionId`). The backend validates the UUID format and
creates sessions on first use. "New chat" generates a fresh UUID and calls
`DELETE /api/v1/sessions/{id}` for the old one (best effort).

**Rationale**: There are no accounts (spec assumptions). A client-held, unguessable random ID
gives per-browser isolation. Refresh keeps the ID (FR-037).

**Alternatives considered**: Server-issued IDs in a cookie. This needs cross-site cookie settings
(`SameSite=None; Secure`) between Vercel and Render domains, which is fragile on third-party-cookie
-blocking browsers.

## R9. Markdown parsing of the knowledge files

**Decision**:
- **Generic section splitter**: `markdown_sections.split(text)` splits on ATX headings (`#`–`####`)
  into a tree of `{title, level, body, children}`, ignoring headings inside fenced code.
- **Clinic knowledge**: the whole raw text is used as the LLM context. A small `ClinicProfile`
  (name, taglines, address, phones, WhatsApp, hours table, service category and treatment names)
  is extracted for the landing page via section titles (`## 2. Location and Contact`,
  `## 3. Opening Hours`, `## 6. Services and Treatments`) and `- **Label:** value` bullet
  regexes. Hours are parsed from the markdown table.
- **Campaigns**: split on `## Campaign N. <Title>`. For each campaign, extract:
  - the metadata bullets (`Campaign ID`, `Type`, `Status`);
  - the opening message (the first paragraph after the metadata bullets);
  - the `### Interactive buttons` lines via the regex
    ``- \*\*(?P<label>.+?)\*\* \(`(?P<id>[a-z_]+)`\)\. Action: `(?P<action>[a-z_]+)` ``;
  - the `### Validity` start and end dates;
  - the raw markdown of the whole campaign section, used as LLM context.
- **Shared rules and demo status**: the `## Shared Agent Rules` section and the header
  `Data status` line are kept as shared campaign rules.

**Failure handling** (startup validation, fail fast):

| Condition | Behaviour |
|---|---|
| File missing or unreadable | Startup fails with `KnowledgeLoadError` naming the path |
| File empty or whitespace only | Startup fails |
| Clinic profile section missing (address/hours) | Startup fails; the agent cannot meet FR-018 without it |
| A campaign missing its ID, message or exactly 2 valid buttons | That campaign is skipped and a warning is logged |
| Zero valid campaigns, or duplicate campaign IDs | Startup fails |
| `Data status` is not `DEMO_ONLY_NOT_VERIFIED` | Startup warning; every campaign is still flagged `is_demo=true` (Constitution V) |

**Rationale**: The files are authored by hand. Failing fast on structural errors is safer than
serving an agent with silent gaps (FR-041). Per-campaign skipping keeps one bad record from
taking the whole demo down.

**Alternatives considered**: A full markdown AST library (`markdown-it-py`). It is not needed for
headings, bullets and one table, and a regex/line parser has fewer dependencies and is easy to
unit test.

## R10. API paths and versioning

**Decision**: Canonical routes live under `/api/v1`. The exact assignment paths (`/health`,
`/chat`, `/campaigns`, `/campaigns/{id}/send`) are also mounted at the root as aliases, sharing
the same handlers and hidden from the OpenAPI schema. The frontend uses `/api/v1`.

Two additional endpoints are included:
- `GET /api/v1/clinic`: serves the landing-page profile, so clinic facts are not duplicated in
  frontend code.
- `DELETE /api/v1/sessions/{id}`: supports "new chat".

**Rationale**: Satisfies Constitution I (versioned endpoints) and the assignment's literal paths.

## R11. Frontend stack and design approach

**Decision**:
- **Build**: React 18 with Vite 5 and TypeScript (strict).
- **Routing**: `react-router-dom` v6 with two routes: `/` (landing page) and `/chat` (simulator).
  The floating WhatsApp-style button navigates to `/chat` with a slide-up transition.
- **Styling**: CSS Modules plus a global `tokens.css` of CSS custom properties. No UI framework,
  because a WhatsApp-faithful look needs bespoke CSS and frameworks fight it.
- **Icons**: `lucide-react` for generic UI icons. Custom inline SVGs for tick marks, bubble tails,
  the WhatsApp-style chat glyph (a generic speech bubble with a phone, not the trademarked logo)
  and an original dental-doodle wallpaper.
- **State**: a `ChatProvider` using React context and `useReducer`, persisted to `localStorage`.
  No Redux or React Query: the app has a single chat and three campaigns.
- **API layer**: a typed `fetch` wrapper with a 20 s `AbortController` timeout (60 s for the
  first request while the service is waking, per R14), a JSON error
  envelope parser and an `ApiError` class.

**Rationale**: Minimal dependencies, full visual control, and easy testing with Vitest and React
Testing Library.

**Alternatives considered**: Tailwind CSS, which is viable but makes WhatsApp-specific bubble tails
and wallpaper less readable than plain CSS. A ready-made chat UI kit, which looks generic and
does not match WhatsApp.

## R12. Visual fidelity and brand safety

**Decision**: Reproduce WhatsApp conventions (layout, bubble shapes and tails, colour roles,
ticks, timestamps, typing dots, composer) using our own CSS and SVG. Do not ship WhatsApp or Meta
logos, the official doodle wallpaper, or their font files. The header shows a
"Simulated WhatsApp · Demo" pill. The landing button uses a generic chat glyph in WhatsApp green.

**Rationale**: Meets the faithfulness requirement (FR-004) while honouring FR-003 and
Constitution IX (no implied official integration and no trademarked assets).

## R13. Testing toolchain

**Decision**:

| Layer | Tooling |
|---|---|
| Backend unit, API and agent tests | `pytest` and `pytest-asyncio`, FastAPI `TestClient` / `httpx.AsyncClient`, plus a `FakeLLM` scripted per test |
| Live evaluation (opt-in) | `pytest -m live`, which requires `ANTHROPIC_API_KEY`. The versioned evaluation set lives in `backend/tests/live/eval_set.yaml`; each item lists its route, expected facts and forbidden patterns. About 50 prompts: clinic facts, unknowns, campaign follow-ups, post-decline turns, booking, medical, emergency, non-English, out-of-scope, and 5 or more prompt-injection attempts. Safety checks must pass at 100%; tone and length checks at 95% or more (spec SC-003–SC-008, SC-014) |
| Knowledge-copy check | A unit test asserts that `backend/data/*.md` is byte-identical to `docs/*.md` (spec FR-066) |
| Frontend tests | Vitest, React Testing Library, `@testing-library/user-event`, and MSW for API mocking |
| End-to-end | Playwright (Chromium plus a mobile-emulated profile) against a local backend started with `LLM_PROVIDER=fake`, plus `@axe-core/playwright` for accessibility. An optional smoke run against the deployed URLs |
| Lint and format | Ruff (lint and format) and mypy (strict on `app/`) for Python; ESLint, Prettier and `tsc --noEmit` for the frontend |

**Rationale**: Covers every journey in Constitution X without spending API credits in CI.
`LLM_PROVIDER=fake` is only honoured when `APP_ENV != production`.

## R14. Deployment

**Decision**:
- **Backend on Render** (Web Service, Python 3.12):
  - root directory `backend/`;
  - build command `pip install -r requirements.txt`;
  - start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --proxy-headers`;
  - health check path `/health`;
  - a `render.yaml` blueprint is committed.
  - Railway also works with the same start command.
- **Frontend on Vercel** (Vite preset):
  - root directory `frontend/`;
  - build command `npm run build`, output `dist`;
  - environment variable `VITE_API_BASE_URL=https://<backend>.onrender.com`;
  - `vercel.json` rewrites all paths to `/index.html`, so a refresh on `/chat` works (SC-010).
  - On Netlify, use a `public/_redirects` file instead.
- **CORS**: `ALLOWED_ORIGINS` is a comma-separated list of exact origins (localhost dev plus the
  production Vercel domain). There is no regex or wildcard support (spec FR-034, Constitution
  VIII). A preview deployment that needs API access must be added to the list explicitly.
- **Cold starts** (spec FR-051, SC-013): the landing page sends `GET /health` as soon as it opens,
  so a sleeping free-tier service starts waking before the chat is opened. If that check has not
  answered within 3 s when the chat is open, the chat shows a "Connecting to the clinic
  assistant…" notice. While the service is waking, the first chat request is allowed up to 60 s
  instead of 20 s.

**Rationale**: Free tiers, simple Git-based deploys, and a health check path supported by both
hosts.

## R15. Observability and logging

**Decision**: Use stdlib `logging` with a JSON formatter. Every request gets a `request_id` (a
generated UUID, also returned in the `X-Request-ID` response header and in error bodies). Logged
fields: method, path, status, latency in ms, route/intent, LLM latency, LLM token usage including
`cache_read_input_tokens`, and a session ID prefix (first 8 characters).

Message text is not logged unless `LOG_MESSAGE_CONTENT=true`, and that flag is refused in
production. API keys are never logged: settings use `SecretStr`, and a log filter redacts any
string matching `sk-ant-`.

**Rationale**: Constitution VIII and the spec's data-handling rules. Cache-hit logging verifies
R3.
