# Contributing to QUANT AI

Thank you for your interest in QUANT AI. This repository is currently a solo-maintained technical MVP evolving toward a fintech SaaS platform.

## Ground Rules
- **Paper trading only:** Never submit PRs introducing live exchange order execution, private exchange API keys, or hardcoded secrets.
- **Preserve historical baselines:** Never overwrite or alter the 12 original CSV files in `ai-engine/`.
- **Keep architecture boundaries intact:** React talks only to Java (`8080`); Java never opens `quant_ai.db`; Python FastAPI remains the sole SQLite writer.
- **Honesty in research:** Do not manipulate splits, fees, slippage, or look-ahead rules to inflate backtest numbers.

## Workflow
1. Fork or branch from the active development branch.
2. Make small, focused changes with tests.
3. Run all relevant checks before opening a Pull Request:
   - Python: `cd ai-engine; .\.venv\Scripts\python.exe -m pytest -v`
   - Java: `cd backend-java; .\mvnw.cmd -B -o test`
   - Frontend: `cd frontend; npm run lint; npm test -- --run; npm run build`
4. Verify `git diff` contains no `.env`, `.db`, `node_modules`, `target`, `dist`, or secrets.

## Reporting Bugs & Suggesting Features
Use the issue templates under `.github/ISSUE_TEMPLATE/`. Please redact any tokens, personal data, or local paths before posting logs.
