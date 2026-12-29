# Testing & Verification

## Automated Commands
```powershell
# Python offline suite (62 tests)
cd ai-engine
.\.venv\Scripts\python.exe -m pytest -v

# Java offline suite (47 tests)
cd backend-java
.\mvnw.cmd -B -o test

# Frontend lint, unit/route tests (29 tests), production build
cd frontend
npm run lint
npm test -- --run
npm run build
```

## Latest Verified Results
| Suite | Command | Result |
|---|---|---|
| Python | `pytest -v` | **62/62 passed** (1 preexisting Starlette `httpx2` warning) |
| Java 21 | `.\mvnw.cmd -B -o test` | **47/47 passed**, `BUILD SUCCESS` *(1 non-failing Netty `ByteBuf` leak notice logged in `DashboardOrchestrationServiceTest`)* |
| Frontend ESLint | `npm run lint` | **0 errors, 0 warnings** |
| Frontend Vitest | `npm test -- --run` | **29/29 passed** (5 test files) |
| Frontend Build | `npm run build` | **Succeeded** (`19.17s`) |
| Baseline CSV Integrity | `Get-FileHash -Algorithm SHA256 ai-engine\*.csv` | **12/12 unchanged** |
