# Component Architecture

```mermaid
flowchart LR
    subgraph Frontend["frontend/src/"]
        Pages["Pages\nHome · Markets · AI Insights\nPortfolio · Learn · SaaS"]
        Ctx["Contexts\nAppContext · AuthContext"]
        Hooks["Hooks\nusePollingQuery · useRealtimeMarket"]
        API["API Layer\nclient.js · quantApi.js · saasApi.js"]
    end

    subgraph Java["backend-java/.../gateway/"]
        Filters["SecurityHeadersFilter\nCorsConfig"]
        Ctrl["Controllers\nMarket · Paper · Dashboard\nAgent · Realtime · Saas"]
        Svc["Services\nDashboard · Paper · Agent\nAuth · Entitlement · Payment"]
        Cli["AiEngineClient\nSymbolPathEncoder"]
    end

    subgraph Python["ai-engine/"]
        Main["main.py + paper_router.py"]
        RT["realtime/\nws_collector · market_hub"]
        Agent["ai_agent/\ncore · researcher · optimizer · risk"]
        Paper["paper_service · paper_risk"]
    end

    Pages --> Ctx --> API
    Hooks --> API
    API --> Filters --> Ctrl --> Svc --> Cli --> Main
    Main --> Paper
    Main --> Agent
    Main --> RT
```

## Key Design Patterns
- **Progressive Disclosure:** UI separates Simple and Advanced views while reusing identical backend contracts.
- **No Duplication:** Java delegates all quantitative calculations, risk checks, and SQLite writes to Python.
- **Fail-Closed Validation:** Unknown symbols, malformed tenant headers, invalid signatures, and unauthorized roles are rejected explicitly (`400`/`401`/`402`/`403`/`409`).
