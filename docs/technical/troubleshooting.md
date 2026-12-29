# Troubleshooting

- **`Failed to delete target\quant-ai-gateway-0.1.0.jar` on Windows:** An existing Java gateway process is still holding the JAR open. Stop it before running `.\mvnw.cmd -B -o clean package`, or run `.\mvnw.cmd -B -o test` to compile/test without deleting the JAR.
- **Port `8000` or `8080` already in use (`WinError 10048` / `Port 8080 was already in use`):** Inspect with `Get-NetTCPConnection -State Listen -LocalPort 8000,8080,5173` and stop the stale process.
- **`DATA: STALE` badge in top bar:** Expected when `QUANT_AI_ENABLE_UPDATER=false` (default). The UI intentionally labels old SQLite candles honestly instead of claiming live data.
- **New SaaS routes returning `404` on port `8080`:** Rebuild the Java JAR after switching branches so the latest controllers are packaged, then restart Java and Python.
- **`AI_ENGINE_TIMEOUT` on first Home load:** Occasional cold-start latency on Windows right after booting FastAPI/Java; clicking **Refresh** resolves it once caches warm.
- **PowerShell `&&` / `||` syntax error:** Windows PowerShell 5.1 does not support `&&`; use `;` and check `$LASTEXITCODE`.
