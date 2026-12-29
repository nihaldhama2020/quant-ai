# Development Workflow

## Branching & Commit Conventions
- Use short-lived feature branches off `main` to isolate ongoing work (e.g., `feature/<topic>`).
- Keep commits small, logical, and verified (`feat(...)`, `fix(...)`, `docs(...)`).
- Never rewrite history, force-push, or commit `.env`, `.db`, `target/`, `dist/`, `node_modules/`, or `.venv/`.

## Making Changes Safely
1. **Python (`ai-engine/`):** Avoid changing `signals.py` strategy rules, `indicators.py`, or original CSVs unless explicitly requested. Output new CSVs to `ai-engine/reports/`.
2. **Java (`backend-java/`):** Stop any running gateway JAR before running `.\mvnw.cmd -B -o clean package` (Windows locks the active JAR). Keep `AiEngineClient` free of automatic POST retries.
3. **Frontend (`frontend/`):** Always route requests through `src/api/client.js` (port `8080` only). Test both `Simple Mode` and `Advanced Mode`, plus Light and Dark themes.
