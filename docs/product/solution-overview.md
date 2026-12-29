# Solution Overview

QUANT AI pairs a **beginner-friendly surface (`Simple Mode`, default)** with a **full quantitative engine (`Advanced Mode`)**:
- Plain-language translation layer (`frontend/src/utils/plainLanguage.js`) converting technical indicators into understandable sentences while keeping raw values expandable.
- Honest data labeling (`LIVE`, `UPDATING`, `DELAYED`, `STALE`, `DISCONNECTED`).
- Strictly separated metrics: (1) Historical IS/Val/Baseline, (2) Untouched Out-of-Sample, (3) Forward Paper Trading.
- Zero-risk simulated spot LONG-only paper trading (`500 USDT` default virtual capital) with mandatory confirmation dialogs.
- Reproducible research engine publishing negative findings openly (`0` validated strategies so far).
