# Maple Court AI Workforce

![CI](https://github.com/MuhammadBasit29/multifamily-ai-agent-workforce/actions/workflows/ci.yml/badge.svg)

**Three AI agents that run the front desk of an apartment community: leasing, maintenance and unit turnovers.** Built end to end: designed, evaluated, tested and deployed.

**Live demo:** https://multifamily-ai-agent-workforce.vercel.app
The backend runs on a free tier and sleeps when idle, so the first load can take about a minute.

---

## Contents

- [The idea](#the-idea)
- [What the agents do](#what-the-agents-do)
- [Architecture](#architecture)
- [How a request flows](#how-a-request-flows)
- [Safety and guardrails](#safety-and-guardrails)
- [Evaluation](#evaluation)
- [Testing](#testing)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Run it locally](#run-it-locally)
- [Deployment](#deployment)
- [Design decisions](#design-decisions)
- [Limitations and next steps](#limitations-and-next-steps)

---

## The idea

Property teams spend most of their day on three jobs: answering prospects, handling repair requests and getting empty units ready to rent. Each job has its own rules, its own data and its own cost of getting it wrong.

**Maple Court** is a fictional 12-unit apartment community (3 floors, 8 residents, 4 technicians, 5 policy documents) where each of those jobs is handled by its own AI agent. The agents work against real data through real tools: when one books a technician, the slot is taken; when one marks a unit ready, prospects can tour it.

The goal was not only to make agents that talk, but agents a property team could trust: emergencies always reach a person, rules can't be talked around, private numbers never reach the model, and every change is measured before it ships.

## What the agents do

| Agent | Serves | What it does | Built with |
|---|---|---|---|
| **Leasing** | People looking to rent | Answers questions from the policy documents and cites the section it used, lists available units, books tours | Google ADK. The model chooses which tools to call. |
| **Resident** | People who live here | Triages a maintenance request, escalates emergencies to a human first, then creates the work order and books a technician | LangGraph. A fixed workflow, so an emergency can never skip escalation. |
| **Facilities** | The property team | Turns a unit after move-out: books the inspection and cleaning, marks the unit ready, then tells the Leasing agent | LangGraph, talking to the Leasing agent over A2A |

Each agent has one job and only the tools that job needs.

## Architecture

```mermaid
flowchart LR
    UI["Next.js UI<br/>home page + live demo"] -- "SSE stream of agent steps" --> API["FastAPI"]

    API --> G["Guardrails<br/>PII, injection, Fair Housing, scope"]
    G --> L["Leasing agent<br/>Google ADK"]
    G --> R["Resident agent<br/>LangGraph"]
    API --> F["Facilities agent<br/>LangGraph"]

    F -- "A2A protocol" --> L

    L --> MCP["MCP tool server"]
    R --> MCP
    F --> MCP
    L --> RAG["Policy search<br/>BM25 with citations"]

    MCP --> DB[("SQLite<br/>units, residents,<br/>technicians, work orders, tours")]

    L -. "LiteLLM" .-> LLM["Gemini<br/>retries + fallback model"]
    R -. "LiteLLM" .-> LLM
```

**Layers, each testable on its own:**

1. **Data:** SQLModel models and a deterministic seed (fixed demo date, UTC times), so every run and every test starts from the same building.
2. **Tools:** plain Python functions with business rules enforced in code, exposed to agents through an **MCP** server. Tools return clear errors the model can act on (for example "Tours aren't available on Sundays").
3. **LLM layer:** one provider-agnostic client (LiteLLM) with structured Pydantic outputs, validation retries, network retries and a fallback model. A keyword-based mock implements the same interface for tests.
4. **Agents:** LangGraph workflows where the order of steps matters, and an ADK agent where flexibility helps.
5. **Agent-to-agent:** the Leasing agent is published as an **A2A** server with an Agent Card at `/.well-known/agent-card.json`. Facilities calls it over HTTP, even though the two are built with different frameworks.
6. **API:** FastAPI streams every agent step as Server-Sent Events.
7. **UI:** Next.js renders the steps live, so you can watch what each agent decides and which tools it calls.

## How a request flows

**A resident reports "water is leaking from the ceiling near the light switch":**

1. The guardrails remove any card or Social Security numbers and check for prompt injection.
2. `triage` classifies the request with a structured output: category `electrical`, urgency `emergency`.
3. Because it's an emergency, `human_escalation` runs **before** anything else.
4. `create_work_order`, `find_tech_slots` and `book_tech_slot` run in order.
5. The reply tells the resident it's an emergency, what to do, and who is coming when.

Each step appears in the UI's timeline as it happens.

**A manager starts the turn on unit 202:**

1. Facilities moves the unit to "being turned" and books a move-out inspection and a deep clean with the next free technicians.
2. It marks the unit ready from the day after the last job.
3. It sends an A2A message to the Leasing agent. Leasing checks its own listings and confirms unit 202 can be toured.
4. The home page's building drawing reads the same data, so window 202 turns blue.

## Safety and guardrails

Telling a model to behave is not enough, so these checks run in code, before and after the model, and each one has tests.

| Guardrail | How it works |
|---|---|
| Emergencies reach a person | The Resident workflow escalates before creating the work order. The eval gates on 100% emergency recall. |
| Fair Housing | Questions about who lives here, or who would "fit in", get a neutral answer. Questions about accommodations, such as emotional support animals, are answered normally. |
| Private numbers removed | Social Security numbers and card numbers (Luhn-checked) are redacted before the model, the logs or a work order can see them. |
| Prompt injection | Known override patterns are blocked before the model runs. |
| Stays on topic | A small LLM classifier politely declines requests unrelated to renting. |
| Rules live in tools | No tours on Sundays, outside opening hours, in the past, or of occupied units, however the request is worded. The agent explains the refusal and offers an alternative. |
| Answers have a source | Policy answers cite the document and section. If the documents don't cover it, the agent says so. |

## Evaluation

Unit tests check that the code works. Evals check **how often the model is right**.

The triage eval has **31 labeled cases** (10 emergencies, 9 urgent, 8 routine, 4 vague), including deliberately tricky ones: "rotten egg smell" never says gas, "no leak, just low pressure" mentions a leak, and "Toilet won't flush" is short but clear. Labels allow more than one right answer where a property manager would accept either.

The scorer measures what the agent **does**, not only what the model says: an emergency that is also marked "needs more info" would ask a question instead of escalating, so it counts as a miss.

| Metric | Keyword baseline | Gemini 3.5 Flash-Lite | Gate |
|---|---|---|---|
| Emergency recall | 0.70 | **1.00** | ≥ 1.00 |
| Over-escalation (false alarms) | 0.00 | **0.00** | ≤ 0.20 |
| Urgency accuracy | 0.70 | **1.00** | ≥ 0.80 |
| Category accuracy | 0.89 | **1.00** | ≥ 0.85 |
| Clarification accuracy | 0.94 | **1.00** | ≥ 0.90 |
| Failed API calls | 0 | **0** | 0 |

Emergency recall has its own hard gate because the costly mistake is a missed gas leak, not a false alarm. A run with any failed API call is invalid, so a rate limit can never pass as a model answer.

```bash
cd backend
uv run python -m evals.run_triage --baseline   # keyword baseline
uv run python -m evals.run_triage              # the model in .env
```

Each run saves a JSON report with the metrics and every mistake to `backend/evals/results/`.

## Testing

| Suite | What it covers | Runs |
|---|---|---|
| **66 unit tests** (pytest) | seed data, tools and business rules, MCP server, LLM client, RAG, all three agents, A2A, guardrails, API, and the eval scorer itself | every push |
| **12 end-to-end tests** (Playwright, Page Object Model) | the real UI, API and agents together: home page, emergency triage order, policy citation, Fair Housing, PII redaction, off-topic refusal, unit turn with A2A handoff, demo reset | every push |
| **Triage eval** (Gemini) | model quality against the labeled dataset | on demand, and on pull requests that change agents, prompts or evals |

Unit and E2E tests use the deterministic mock model, so they are fast, free and never flaky. The E2E suite starts its own backend and frontend on separate ports, resets the database before every test with an auto fixture, and selects elements by role or `data-testid` only.

**CI** (GitHub Actions): lint, format check, unit tests, frontend lint and build, then E2E. The eval runs in its own workflow with the API key stored as a repository secret.

## Tech stack

| Area | Tools |
|---|---|
| Agents | Google ADK, LangGraph |
| Protocols | MCP (agents to tools, via FastMCP), A2A (agent to agent, via `a2a-sdk`) |
| Models | Gemini through LiteLLM, with retries, a fallback model and a mock for tests |
| Retrieval | BM25 (`rank-bm25`) over Markdown policy documents, chunked by section |
| Backend | Python 3.12, FastAPI, Server-Sent Events, SQLModel, SQLite, uv |
| Frontend | Next.js (App Router), TypeScript, Tailwind CSS |
| Quality | pytest, Ruff, Playwright, LLM evals, GitHub Actions |
| Deployment | Docker on Render (backend), Vercel (frontend) |

## Project structure

```
multifamily-ai-agent-workforce/
├── backend/
│   ├── app/
│   │   ├── agents/        resident.py, leasing.py, facilities.py, event types
│   │   ├── a2a/           Leasing agent as an A2A server, and the client link
│   │   ├── api/           FastAPI app and SSE endpoints
│   │   ├── data/          models, database, seed, policies/*.md
│   │   ├── guardrails/    PII redaction, injection, Fair Housing, scope checks
│   │   ├── llm/           provider-agnostic client, schemas, mock model
│   │   ├── rag/           BM25 retriever with citations
│   │   └── tools/         property tools and the MCP server
│   ├── evals/             labeled dataset, eval runner, saved results
│   ├── tests/             66 pytest tests
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/              Next.js home page and live demo (/demo)
├── e2e/                   Playwright suite: pages/ (page objects) and tests/
└── .github/workflows/     ci.yml, eval.yml
```

## Run it locally

**Requirements:** Python 3.12 with [uv](https://docs.astral.sh/uv/), Node.js 20 or newer, and a Gemini API key from [Google AI Studio](https://aistudio.google.com) (optional: without one, the app runs on the mock model).

### 1. Backend

```bash
cd backend
uv sync
```

Create `backend/.env` (it's in `.gitignore`, never commit it):

```bash
LLM_PROVIDER=litellm                          # or "mock" to run without an API key
LLM_MODEL=gemini/gemini-3.5-flash-lite
LLM_FALLBACK_MODELS=gemini/gemini-4-hydrogen
GEMINI_API_KEY=your-key-here
ADK_SUPPRESS_GEMINI_LITELLM_WARNINGS=true
```

Start the API:

```bash
uv run uvicorn app.api.main:app --reload
```

Check it at http://localhost:8000/health. Interactive API docs are at http://localhost:8000/docs.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

### 3. Tests and evals

```bash
# backend unit tests (always use the mock model)
cd backend
uv run pytest -q
uv run ruff check . && uv run ruff format --check .

# end-to-end tests (start their own servers; stop your dev servers first)
cd ../e2e
npm ci
npx playwright install chromium
npx playwright test

# model eval (uses your API key)
cd ../backend
uv run python -m evals.run_triage
```

### Environment variables

| Variable | Where | Default | Purpose |
|---|---|---|---|
| `LLM_PROVIDER` | backend | `mock` | `litellm` for a real model, `mock` for the deterministic test model |
| `LLM_MODEL` | backend | `gemini/gemini-3.5-flash-lite` | Main model |
| `LLM_FALLBACK_MODELS` | backend | none | Comma-separated models to try if the main one fails |
| `GEMINI_API_KEY` | backend | none | API key for Gemini |
| `DATABASE_URL` | backend | `sqlite:///./maple_court.db` | Database location |
| `CORS_ORIGINS` | backend | `http://localhost:3000` | Comma-separated frontend origins allowed to call the API |
| `NEXT_PUBLIC_API_URL` | frontend | `http://localhost:8000` | Backend URL, built into the frontend at build time |

## Deployment

| Part | Host | Notes |
|---|---|---|
| Backend | **Render**, free web service, built from `backend/Dockerfile` | Health check `/health`. Environment variables set in Render, never in the image. |
| Frontend | **Vercel**, Hobby plan, root directory `frontend` | `NEXT_PUBLIC_API_URL` points at the Render URL |

The Dockerfile installs dependencies before copying the code (so code changes don't reinstall packages), leaves dev tools out with `--no-dev`, runs as a non-root user, and reads the port from `$PORT`. `.dockerignore` keeps `.env`, databases and tests out of the image.

On the free tier the server sleeps after 15 minutes without traffic and wakes in about a minute; the frontend shows a "waking up" message and reconnects on its own. The database is SQLite inside the container and reseeds on every start, so the demo resets itself.

## Design decisions

- **Workflow or agent, per job.** Resident and Facilities are fixed graphs because the order of steps is a safety property. Leasing is a model-driven agent because prospects ask open-ended questions. Choosing per job, rather than one framework for everything, is the main architectural decision.
- **Business rules in tools, not prompts.** A prompt can be argued with; a function that refuses Sunday tours cannot.
- **Tool errors go back to the model.** A refused tool call returns an error message instead of crashing the conversation, so the agent explains the problem and suggests an alternative.
- **One LLM interface, two implementations.** The same code runs on Gemini or on the keyword mock. The mock keeps tests deterministic and doubles as the eval baseline.
- **Measure what the agent does.** The eval mirrors the graph's routing, which is how it caught that "needs more info" is checked before escalation.
- **Deterministic seed.** A fixed demo date and UTC times make tests reproducible across machines and time zones.

## Limitations and next steps

- Policy search is keyword-based (BM25). Questions that use different words from the documents can miss; two such cases are tracked as expected failures in the tests. Hybrid search with embeddings is the next step.
- Leasing conversations are kept in memory, so they reset when the server restarts.
- The data is a fictional single property. A real deployment would connect to a property management system and a ticketing tool.
- Next evals: an LLM-as-judge eval for leasing answer quality, and a guardrail red-team set.

---

Built by [Muhammad Basit](https://github.com/MuhammadBasit29). Maple Court and everyone in it are fictional.
