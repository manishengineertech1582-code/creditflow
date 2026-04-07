# Repository Guidelines

## Project Structure & Module Organization
`backend/` contains the FastAPI runtime, config loading, storage adapters, ingestion, retrieval, schemas, and orchestration services. `agents/` holds deterministic underwriting agents and their contracts. `ui/` is the React + TypeScript analyst workspace; feature code lives under `ui/src/features/`, shared UI in `ui/src/components/`, and client utilities in `ui/src/services/`. Tests are split by layer in `tests/unit/`, `tests/integration/`, `tests/smoke/`, and `ui/tests/frontend/`. Operational scripts and runbooks live in `scripts/`, while `docs/`, `ARCHITECTURE.md`, and `PROGRESS.md` capture system context.

## Build, Test, and Development Commands
- `python -m uvicorn backend.main:app --reload`: run the backend locally.
- `python -m pytest -q`: run the full backend test suite.
- `python -m pytest tests/integration -q`: run integration coverage only.
- `.\scripts\run_smoke_tests.ps1`: execute smoke validation on Windows.
- `cd ui; npm run dev`: start the Vite frontend.
- `cd ui; npm run test`: run Vitest frontend tests.
- `cd ui; npm run build`: run `tsc --noEmit` and the production build.

## Coding Style & Naming Conventions
Use existing local style, not a new formatter pass. Python modules and functions use `snake_case`; Pydantic models and React components use `PascalCase`; constants use `UPPER_SNAKE_CASE`. Follow the surrounding indentation: 4 spaces in Python, 2 spaces in TypeScript/TSX. Keep backend contracts explicit and typed in `backend/schemas/` and `ui/src/services/types.ts`. Prefer small service functions over hidden fallbacks; degraded behavior must be explicit.

## Testing Guidelines
Backend tests use `pytest` and must follow `test_*.py` naming from `pytest.ini`. Frontend tests use `vitest` with Testing Library and live in `ui/tests/frontend/`. Add or update tests with every behavior change, especially around upload flows, memo rendering, retrieval diagnostics, and explicit error paths.

## Commit & Pull Request Guidelines
This workspace snapshot does not include `.git`, so commit history is unavailable here. Use short, imperative commit subjects such as `Add skipped-analysis memo metadata` or `Warn before covenant-free submission`. Keep PRs scoped, describe the runtime impact, list validation commands run, and attach screenshots for UI changes like memo banners or underwriting warnings.

## Security & Configuration Tips
Start from `.env.example`; do not commit secrets or local `.env` files. Treat auth headers, tenant overrides, and uploaded documents as sensitive. Do not introduce silent defaults for missing evidence, document types, or tenant context.
