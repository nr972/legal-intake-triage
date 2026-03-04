# CLAUDE.md — AI-Powered Legal Intake & Triage System

## Project Summary

Legal request intake portal where business teams submit requests via a web form. AI (Claude Haiku) auto-classifies request type, assesses urgency, extracts key details, and routes to the appropriate team member. Dashboard shows queue depth, cycle times, and request volume by type. Works without an API key using keyword-based fallback.

## Portfolio Context

- Project #3 in the Legal Quant portfolio (`legal-intake-triage`)
- Follows NDA Generator (Project #11) and Contract Playbook Enforcement Engine (Project #1)
- Reference `PORTFOLIO_STANDARDS.md` for cross-project patterns and requirements
- MIT License, open-source with synthetic data only. The copyright line in the LICENSE file must read: `Copyright (c) 2026 Noam Raz and Pleasant Secret Labs`.

## Tech Stack

- **Backend:** Python 3.11+, FastAPI
- **LLM:** Anthropic API (Claude Haiku `claude-haiku-4-5-20251001`) for classification, urgency assessment, detail extraction — with keyword fallback when no API key
- **Database:** SQLAlchemy 2.0 ORM with SQLite (prototype), designed for PostgreSQL migration
- **Validation:** Pydantic v2
- **Frontend:** Streamlit (thin client calling the API via HTTP)
- **Testing:** pytest (52 tests)
- **Deployment:** Docker + Railway
- **Package management:** pyproject.toml (PEP 621)

## Architecture

**API-first:** FastAPI backend handles all business logic. Streamlit is a thin HTTP client.

- All classification, routing, and triage logic lives in the API
- Streamlit only renders UI and makes HTTP calls to the API
- The API is independently usable (Swagger docs at `/docs`, curl, integrations)
- Multiple frontends can coexist (web form, dashboard, future Slack bot)

**Triage pipeline:** On request submission: classify (AI or fallback) → urgency + extraction in parallel (`asyncio.gather`) → routing via DB rules

## Project Structure

```
legal-intake-triage/
├── src/legal_intake/
│   ├── main.py              # FastAPI app, lifespan, router registration
│   ├── config.py            # Settings via pydantic-settings (env vars)
│   ├── models.py            # ORM: LegalRequest, TeamMember, RequestType, RoutingRule
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── database.py          # Engine, SessionLocal, get_db dependency, init_db
│   ├── seed.py              # Sample data seeding from data/sample/
│   ├── routers/
│   │   ├── requests.py      # POST/GET/PATCH legal requests
│   │   ├── request_types.py # CRUD for configurable request types
│   │   ├── team.py          # CRUD for team members
│   │   ├── routing.py       # CRUD for routing rules
│   │   └── dashboard.py     # Stats, volume-by-type, cycle-times
│   └── services/
│       ├── ai_client.py     # Shared async Anthropic client wrapper
│       ├── classifier.py    # AI + keyword fallback classification
│       ├── urgency.py       # AI + keyword fallback urgency assessment
│       ├── extractor.py     # AI + regex fallback detail extraction
│       ├── router.py        # Rule-based routing (DB lookup)
│       └── triage.py        # Orchestrator: classify → (urgency || extract) → route
├── lit_frontend/
│   ├── app.py               # Streamlit main app, sidebar nav
│   └── pages/
│       ├── submit_request.py # Request submission form + triage results
│       ├── dashboard.py      # Charts, metrics, recent requests table
│       └── admin.py          # CRUD for request types, team, routing rules
├── tests/                    # 52 pytest tests (all pass without API key)
├── data/sample/              # Synthetic JSON seed data
├── start.sh / start.bat      # One-command launch scripts
├── Dockerfile, Dockerfile.frontend, Dockerfile.railway
├── docker-compose.yml, railway.json, railway_start.sh
├── pyproject.toml, README.md, LICENSE, .env.example
└── .gitignore
```

## Coding Conventions

- Type hints on all function signatures
- Pydantic v2 for all request/response validation
- SQLAlchemy 2.0 style (`mapped_column`, `DeclarativeBase`)
- FastAPI dependency injection for DB sessions
- Keep modules small and focused — one responsibility per file
- No real company data, client names, or internal policies in any committed file

## Security

- API keys from environment variables only, never hardcoded or logged
- All user input validated through Pydantic schemas (length limits enforced)
- SQLAlchemy ORM exclusively — no raw SQL with user input
- CORS origins configured explicitly (no wildcard)
- Error responses return generic messages, never stack traces
- `.env` in .gitignore, `.env.example` provided with placeholders

## Testing

- Run: `pytest tests/ -v` (52 tests, all pass without API key)
- Uses in-memory SQLite with `StaticPool` for shared connections
- `SEED_ON_STARTUP=false` in test env to prevent auto-seeding
- `ANTHROPIC_API_KEY=""` in test env to force keyword fallback
- Monkeypatches `database.engine` and `database.SessionLocal` for isolation
- Tests cover: all API endpoints, keyword classifier, urgency assessment, routing logic, dashboard stats

## Commands

- **Start everything:** `./start.sh` (or `start.bat` on Windows)
- **Start API only:** `uvicorn legal_intake.main:app --reload --port 8000`
- **Start frontend only:** `streamlit run lit_frontend/app.py --server.port 8501`
- **Run tests:** `pytest tests/ -v`
- **Docker:** `docker compose up`

## Key Design Decisions

- Request types are DB-backed and manageable via admin UI (not hardcoded)
- Team member routing rules are DB-backed with priority-based matching
- Triage uses 3 separate AI calls: classify first, then urgency + extraction in parallel
- All timestamps stored in UTC
- Request lifecycle: new → in_progress → resolved (+ cancelled)
- Sample data auto-seeds on first startup (controlled by `SEED_ON_STARTUP` env var)
- Dashboard analytics computed from DB queries directly (no separate cache)
