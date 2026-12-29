# Local Setup (Windows PowerShell)

## Prerequisites
- **Python** `3.13`
- **OpenJDK / Eclipse Temurin** `21` (`JAVA_HOME` configured)
- **Node.js** & **npm** (used with Vite 6)
- Git

## Step-by-Step Setup
```powershell
# Python engine
cd ai-engine
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env

# Java 21 gateway (uses Maven Wrapper; no global Maven required)
cd ..\backend-java
Copy-Item .env.example .env
.\mvnw.cmd -B test

# Frontend
cd ..\frontend
Copy-Item .env.example .env
npm install
```

## Launch Order
1. **Python FastAPI (`8000`):** `cd ai-engine; .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000`
2. **Java 21 Gateway (`8080`):** `cd backend-java; .\mvnw.cmd -B -o clean package; java -Xms128m -Xmx384m -jar target\quant-ai-gateway-0.1.0.jar`
3. **Frontend (`5173`):** `cd frontend; npm run dev -- --host 127.0.0.1`

Open `http://127.0.0.1:5173/`. All services bind strictly to `127.0.0.1`.
