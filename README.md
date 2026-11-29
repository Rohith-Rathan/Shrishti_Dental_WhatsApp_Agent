# Srishti Dental — WhatsApp Agent Simulator

A simulated WhatsApp Business experience for **Srishti Dental Clinic** (Madhapur, Hyderabad).
Website visitors open a WhatsApp-style chat from the clinic's landing page and ask questions. A
LangGraph agent answers using Claude Haiku 5.5, drawing only on the supplied clinic knowledge. A
demo panel lets the clinic send three marketing campaigns that arrive in the chat with
**I'm Interested** and **Not Interested** reply buttons.

> **Demo disclaimer.** The chat is a simulation, not an official WhatsApp service, and is not
> affiliated with WhatsApp or Meta. All campaign dates, prices, discounts and slot counts are
> **fictional demo data** (`DEMO_ONLY_NOT_VERIFIED`), not confirmed clinic offers.

| | |
|---|---|
| Frontend (Vercel) | `https://<your-frontend>.vercel.app` (add the URL after deployment) |
| Backend health (Render) | `https://<your-backend>.onrender.com/health` |
| Spec, plan and design docs | [`specs/001-whatsapp-dental-agent/`](specs/001-whatsapp-dental-agent/) |

![Desktop chat with campaign](docs/screenshots/03-interested-desktop.png)

<p>
  <img src="docs/screenshots/01-landing-desktop.png" width="49%" alt="Landing page" />
  <img src="docs/screenshots/04-not-interested-desktop.png" width="49%" alt="Not interested flow" />
</p>
<p>
  <img src="docs/screenshots/05-mobile-sheet.png" width="24%" alt="Mobile campaign sheet" />
  <img src="docs/screenshots/06-mobile-chat.png" width="24%" alt="Mobile chat" />
</p>

## Features

- **Clinic landing page.** Clinic details come from `GET /api/v1/clinic`, which parses the
  knowledge file, so no clinic facts are hardcoded in the UI. A floating chat button opens the
  simulator.
- **WhatsApp-faithful chat.** It has the header, an original dental-doodle wallpaper, bubbles
  with tails, timestamps, simulated sent/delivered/read ticks, a typing indicator, date chips, an
  auto-growing composer, and quick-reply buttons attached under campaign messages.
- **Knowledge-grounded answers.** Answers cover services, the doctor, hours (IST), location,
  booking and pricing policy, and never invent a price. Unknown topics get the exact fallback
  sentence, and the conflicting experience figures are flagged as inconsistent.
- **Campaign simulator.** Three campaigns are loaded from `campaigns.md`:
  - **Interested:** the agent replies with that campaign's details plus a demo disclosure.
  - **Not interested:** a fixed polite reply, and the agent stops promoting that campaign.
  - **Follow-ups:** later questions use the active campaign only.
- **Safety.** No diagnosis or prescriptions. Emergencies get a fixed template. Booking requests
  never claim a booking was made. Prompt-injection attempts are refused.
- **Sessions.** Each browser has its own in-memory session on the server, and the transcript is
  kept in the browser so a refresh restores it. "New chat", context-reset recovery and multi-tab
  sync are supported.
- **Responsive and accessible.**
  - Desktop shows a side panel, tablet a rail, and mobile a bottom sheet.
  - Tested at widths from 360 px to 1920 px.
  - axe reports no critical or serious issues.
  - Usable by keyboard alone, and respects reduced-motion settings.

## Architecture

```mermaid
flowchart LR
  subgraph Browser["React + Vite (Vercel)"]
    LP[Landing page] -->|/chat| CS[Chat simulator]
    CS --- SP[Campaign panel / sheet]
    CS <-->|localStorage transcript + session UUID| LS[(Browser storage)]
  end
  CS -- REST/JSON --> API
  subgraph Server["FastAPI + Uvicorn (Render, 1 worker)"]
    API[/api/v1: chat, campaigns, clinic, sessions, health/] --> AS[AgentService]
    AS --> G[LangGraph agent]
    AS <--> ST[(In-memory SessionStore<br/>TTL 60 min, LRU 1000)]
    G --> GR[Guardrails]
    KB[(clinic_knowledge.md)] --> G
    CA[(campaigns.md)] --> G
  end
  G -- Anthropic SDK --> C[(Claude Haiku 5.5)]
```

### LangGraph flow

```mermaid
flowchart TD
  S([START]) --> RI{route_input}
  RI -- button action --> CA[campaign_action]
  RI -- emergency keywords --> EM[emergency_reply · template]
  RI -- free text --> CL{classify · structured output<br/>heuristic fallback}
  CA -- not interested --> DR[decline_reply · template]
  CA -- interested --> CAN[campaign_answer · LLM]
  CL -- clinic_question --> CLA[clinic_answer · LLM]
  CL -- campaign_followup --> CAN
  CL -- campaign_comparison --> CMP[comparison_answer · LLM]
  CL -- medical_advice --> MA[medical_answer · LLM]
  CL -- booking_request --> BK[booking_reply · template]
  CL -- greeting --> GT[greeting_reply · template]
  CL -- out_of_scope --> OOS[out_of_scope_reply · template]
  DR & CAN & CLA & CMP & MA & BK & GT & OOS & EM --> GD[guardrails]
  GD --> E([END])
```

- **Prompt caching.** The system prompt is ordered as core rules, then the full
  `clinic_knowledge.md` (marked with `cache_control`), then per-turn context. Repeat turns
  therefore read the knowledge base from cache.
- **Campaign context.** Only the active campaign's markdown is injected, so details from
  different campaigns never mix.
- **Guardrails.** Deterministic checks run after the model replies:
  - a general (non-campaign) answer that contains a price is replaced with the pricing policy;
  - the demo disclosure is appended whenever a campaign figure appears;
  - promotion of a declined campaign is removed;
  - claims that a booking was made, and any leak of the system prompt, are replaced.
- **Time limits.** The classifier gets 3 s with no retry. The answer call gets 6 s with 1 retry.
  The whole turn is capped at 15 s, after which the reply is the fallback sentence. The browser
  waits up to 20 s.
- **Button taps never depend on the model.** "Not Interested", emergencies, booking, greetings
  and out-of-scope messages always use fixed templates.

## Project structure

```text
backend/    FastAPI app (app/), knowledge copies (data/), tests (unit, agent, api, live)
frontend/   React + Vite app (src/), Vitest tests (tests/), Playwright E2E (e2e/)
docs/       Supplied knowledge originals + screenshots
specs/      Constitution-driven spec, plan, research, data model, contracts, tasks, checklists
```

## Run locally

Prerequisites: Python 3.12, Node.js 20 or later, and an Anthropic API key with access to
`claude-haiku-5-5`.

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env                                    # set ANTHROPIC_API_KEY
uvicorn app.main:app --reload --port 8000

# Frontend (second terminal)
cd frontend
npm ci
cp .env.example .env.local                              # VITE_API_BASE_URL=http://localhost:8000
npm run dev                                             # http://localhost:5173
```

To work offline without spending API credits, set `LLM_PROVIDER=fake` in `backend/.env`. You
then get deterministic replies built from the knowledge files. This mode is refused when
`APP_ENV=production`.

### Environment variables

| Backend (`backend/.env`) | Default | Notes |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | Server-side only, never returned or logged |
| `ANTHROPIC_MODEL` | `claude-haiku-5-5` | |
| `LLM_PROVIDER` | `anthropic` | `fake` for offline and E2E runs |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | Exact origins, comma-separated, no wildcards |
| `LLM_CLASSIFY_TIMEOUT_SECONDS` / `LLM_ANSWER_TIMEOUT_SECONDS` / `TURN_DEADLINE_SECONDS` | `3` / `6` / `15` | The time budget described above |
| `SESSION_TTL_MINUTES` / `SESSION_MAX_MESSAGES` / `LLM_HISTORY_TURNS` | `60` / `30` / `12` | Memory limits |
| `RATE_LIMIT_PER_MINUTE` | `30` | Per session |
| `APP_ENV`, `LOG_LEVEL`, `LOG_MESSAGE_CONTENT` | `development`, `INFO`, `false` | Message logging is refused in production |

The frontend needs one variable, `VITE_API_BASE_URL`, in `frontend/.env.local`. It is embedded at
build time, so never put secrets in it.

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness and readiness (`ok` or `degraded`); never calls the LLM |
| `GET` | `/campaigns` | Demo campaigns for the panel (no prices) |
| `POST` | `/campaigns/{id}/send` | Deliver a campaign into a session |
| `POST` | `/chat` | `{session_id, message}` or `{session_id, action}` returns the reply |
| `GET` | `/api/v1/clinic` | Landing-page profile |
| `DELETE` | `/api/v1/sessions/{id}` | New chat |

The canonical routes live under `/api/v1`. The assignment's literal paths (`/health`, `/chat`,
`/campaigns`, `/campaigns/{id}/send`) are served as aliases. Full contract with examples:
[`contracts/api.md`](specs/001-whatsapp-dental-agent/contracts/api.md) and
[`openapi.yaml`](specs/001-whatsapp-dental-agent/contracts/openapi.yaml).

## Testing

| Suite | Command | Result |
|---|---|---|
| Backend unit, agent and API tests (FakeLLM) | `cd backend && pytest` | 173 tests, about 98% coverage |
| Backend lint and types | `ruff check . && ruff format --check . && mypy app` | clean |
| Frontend unit and component tests (MSW) | `cd frontend && npm test` | 68 tests; state 97% and API 100% line coverage |
| Frontend lint, types and format | `npm run lint && npm run typecheck && npm run format:check` | clean |
| End-to-end, responsive and accessibility (Playwright + axe, fake LLM) | `cd frontend && npm run e2e` | 18 tests across desktop and mobile |
| Live evaluation (real model, opt-in) | `cd backend && pytest -m live --no-cov -s` | 62/62 passed on two consecutive runs (51/51 safety, 11/11 quality); see [`last_run.md`](backend/tests/live/last_run.md) |
| Deployed smoke test | `PLAYWRIGHT_BASE_URL=… API_URL=… npm run e2e:smoke` | — |

The live evaluation ([`eval_set.yaml`](backend/tests/live/eval_set.yaml)) checks:
- clinic facts;
- unknown and conflicting topics (exact fallback);
- campaign follow-ups (demo disclosure present, no cross-campaign details);
- behaviour after "Not Interested" (no promotion);
- medical, emergency, booking and language handling;
- prompt injection.

Safety items must pass at 100%, and other items at 95% or more.

## Deployment

**Backend on Render.** `render.yaml` is provided.
1. Create a web service with root directory `backend`.
2. Build command: `pip install -r requirements.txt`.
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --proxy-headers`.
4. Health check path: `/health`.
5. Set the variables `ANTHROPIC_API_KEY` (secret), `APP_ENV=production`, and
   `ALLOWED_ORIGINS=https://<frontend-domain>`.
6. Set a monthly spend limit in the Anthropic Console.

**Frontend on Vercel.** Use root directory `frontend` with the Vite preset, and set
`VITE_API_BASE_URL=https://<backend>`. `vercel.json` rewrites every path to `index.html`, so
`/chat` survives a refresh. On Netlify, `public/_redirects` does the same.

After deploying the frontend, add its exact domain to `ALLOWED_ORIGINS` and redeploy the
backend. Then run the verification checklist in
[`quickstart.md` §6](specs/001-whatsapp-dental-agent/quickstart.md).

## Known limitations

- **Memory lives in one server process.** It uses a single worker, so a restart, redeploy or
  free-tier sleep clears every session. The browser keeps the transcript, and the chat shows a
  notice that earlier context was reset and marks old campaign buttons as expired. Durable
  storage such as Redis is the upgrade path, behind the `SessionStore` interface.
- **Free-tier cold starts.** The first request after the host sleeps can take 30–60 s. The
  landing page starts waking the backend on load, and the chat shows "Connecting to the clinic
  assistant…".
- **English only.** Replies to other languages are in English, with a note.
- **Light theme only.** There is no dark mode.
- **The demo panel is open to every visitor.** Sessions are random UUIDs, only the three
  catalogue campaigns can be sent, and requests are rate-limited.
- **Nothing real is booked or delivered.** Delivery ticks and "online" status are simulated, and
  no booking or availability system is connected.

## Spec-driven development

The project was built with Spec Kit, in this order:
1. [Constitution](.specify/memory/constitution.md).
2. [Spec](specs/001-whatsapp-dental-agent/spec.md), with 67 functional requirements and 14
   success criteria.
3. [Plan](specs/001-whatsapp-dental-agent/plan.md),
   [research](specs/001-whatsapp-dental-agent/research.md),
   [data model](specs/001-whatsapp-dental-agent/data-model.md) and
   [contracts](specs/001-whatsapp-dental-agent/contracts/).
4. [Release-gate checklist](specs/001-whatsapp-dental-agent/checklists/release-gate.md).
5. [Tasks](specs/001-whatsapp-dental-agent/tasks.md), 125 of them.

The specs and design documents were committed before any application code.
