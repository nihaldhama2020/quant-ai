# QUANT AI — User Guide

## Getting Started (Local Development)
1. **Python Quant Engine:** `cd ai-engine && .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000`
2. **Java 21 Gateway:** `cd backend-java && java -Xms128m -Xmx384m -jar target\quant-ai-gateway-0.1.0.jar`
3. **React Frontend:** `cd frontend && npm run dev -- --host 127.0.0.1`
4. Open **`http://127.0.0.1:5173/`**.

## Simple Mode vs Advanced Mode
- **Simple Mode (Default):** Clean **Home**, **Markets**, **AI Insights**, **My Portfolio**, and **Learn** pages with plain-language explanations and optional `"Technical details"` toggles.
- **Advanced Mode:** Full quantitative workspace including **Trading Signals**, **AI Research Lab**, **Positions**, **Orders**, **Trade History**, and **Risk Management**.
- Switch anytime from the top bar or **Settings**. Replay the welcome tour from **Settings → Replay Welcome Tour**.

## Optional SaaS Accounts & Plans
- Local single-user paper trading works without signing in.
- Create an account at `/register` for personal watchlists, notifications, profile settings, and sandbox subscription plans at `/pricing` (proposed pricing only — live payments are disabled).

## Safety Reminder
QUANT AI is **100% simulated paper trading only**. It provides educational and research tools — never financial advice or guaranteed returns.
