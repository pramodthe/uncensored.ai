# Repository Guidelines

## Project Structure & Module Organization
This repository has a Vite/React frontend and a FastAPI backend.

- `frontend/src/app`: app bootstrap and environment wiring.
- `frontend/src/features`: feature modules for chat, citations, generative UI, and offers.
- `frontend/src/components`: shared UI, message parts, and tool UI widgets.
- `frontend/src/assets`: static assets.
- `backend/app/api`: FastAPI routes and request/response schemas.
- `backend/app/agents`, `backend/app/services`, `backend/app/domain`, `backend/app/tools`: orchestration, business logic, domain rules, and search/tool integrations.
- `backend/tests`: durable automated backend tests.
- Root `test_venice*.py`: ad hoc scripts; prefer new automated coverage under `backend/tests`.

## Build, Test, and Development Commands
- `cd frontend && npm install`: install frontend dependencies.
- `cd frontend && npm run dev`: start the Vite dev server.
- `cd frontend && npm run build`: run TypeScript checks and produce a production build.
- `cd frontend && npm run lint`: run ESLint across the frontend.
- `cd backend && pip install -r requirements.txt`: install backend dependencies.
- `cd backend && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`: run the API locally.
- `cd backend && pytest`: run backend tests.

## Coding Style & Naming Conventions
Use TypeScript in the frontend and Python in the backend.

- Frontend: preserve the existing file style, use `PascalCase` for components, `camelCase` for hooks/utilities, and prefer `@/` imports where already configured.
- Backend: follow PEP 8 with 4-space indentation, `snake_case` module names, and clear typed helpers where useful.
- Keep new code close to the feature or domain it belongs to, for example `frontend/src/features/chat/...` or `backend/app/domain/offers/...`.

## Testing Guidelines
Backend tests use `pytest`. Name test files `test_*.py`, keep shared fixtures in `backend/tests/conftest.py`, and add coverage for route behavior, follow-up generation, offers, and generative UI shaping when those areas change. For frontend changes, run `npm run build` and `npm run lint` before opening a PR.

## Commit & Pull Request Guidelines
Git history is not available from this workspace root, so use focused imperative commits such as `feat: add sponsored offer suppression rule` or `fix: normalize zeroclick response shape`. PRs should include a short summary, affected area (`frontend`, `backend`, or both), verification steps, linked issues, and screenshots or response samples for visible UI/API changes.

## Security & Configuration Tips
Copy `backend/.env.example` to `backend/.env` for local setup. Do not commit secrets. Required keys include `OPENAI_API_KEY` and `TAVILY_API_KEY`. Keep machine-specific overrides out of source control.
