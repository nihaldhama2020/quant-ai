"""Shared public Binance WebSocket market-data collector with REST recovery.

Features:
- Single shared combined WebSocket stream (`wss://stream.binance.com:9443/stream`)
  using already-installed `aiohttp`.
- Exponential backoff with random jitter on disconnects.
- Heartbeat ping/pong and idle watchdog.
- Public REST ticker fallback when WS is disconnected.
- Strictly public market data (zero private keys or trading streams).
- Opt-in via `QUANT_AI_ENABLE_REALTIME=true` so offline tests never hit the network.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import threading
import time
from typing import Any, Callable

import aiohttp

from realtime.market_hub import MAX_REALTIME_SYMBOLS, MarketHub, market_hub

logger = logging.getLogger(__name__)

BINANCE_WS_BASE = "wss://stream.binance.com:9443/stream?streams="


def normalize_symbol_to_stream_pair(symbol: str) -> str:
    return symbol.strip().replace("/", "").lower()


def stream_pair_to_symbol(pair: str, known_symbols: list[str]) -> str:
    lookup = {normalize_symbol_to_stream_pair(s): s for s in known_symbols}
    return lookup.get(pair.lower(), pair.upper())


def compute_backoff_delay(attempt: int, base: float = 1.5, cap: float = 60.0) -> float:
    exp = min(cap, base * (2 ** min(attempt, 6)))
    jitter = random.uniform(0.0, min(2.0, exp * 0.25))
    return round(min(cap, exp + jitter), 3)


def parse_binance_stream_message(
    raw_msg: dict[str, Any],
    *,
    hub: MarketHub,
    known_symbols: list[str],
) -> bool:
    """Parse a Binance combined stream envelope and publish into MarketHub."""
    data = raw_msg.get("data")
    if not isinstance(data, dict):
        return False

    event_type = data.get("e")
    raw_symbol = str(data.get("s", ""))
    symbol = stream_pair_to_symbol(raw_symbol, known_symbols)
    event_time_ms = int(data.get("E") or 0)

    if event_type == "24hrTicker":
        return hub.publish_ticker(
            symbol=symbol,
            last_price=data.get("c"),
            change_percent=data.get("P"),
            high_24h=data.get("h"),
            low_24h=data.get("l"),
            volume_24h=data.get("q"),
            event_time_ms=event_time_ms,
            source="binance_ws",
        )

    if event_type == "kline":
        k = data.get("k")
        if not isinstance(k, dict):
            return False
        return hub.publish_candle(
            symbol=symbol,
            timeframe=str(k.get("i", "15m")),
            open_price=k.get("o"),
            high=k.get("h"),
            low=k.get("l"),
            close=k.get("c"),
            volume=k.get("v"),
            open_time_ms=int(k.get("t") or event_time_ms),
            event_time_ms=event_time_ms,
            is_closed=bool(k.get("x", False)),
            source="binance_ws",
        )

    return False


class RealtimeCollector:
    def __init__(
        self,
        hub: MarketHub,
        symbols: list[str],
        timeframe: str = "15m",
        rest_fallback_fn: Callable[[list[str]], dict[str, dict[str, Any]]] | None = None,
    ) -> None:
        self._hub = hub
        self._symbols = [s.strip().upper() for s in symbols][:MAX_REALTIME_SYMBOLS]
        self._timeframe = timeframe
        self._rest_fallback_fn = rest_fallback_fn
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._reconnects = 0

    def build_stream_url(self) -> str:
        streams = []
        for sym in self._symbols:
            pair = normalize_symbol_to_stream_pair(sym)
            streams.append(f"{pair}@ticker")
            streams.append(f"{pair}@kline_{self._timeframe}")
        return BINANCE_WS_BASE + "/".join(streams)

    def _run_rest_fallback(self) -> None:
        if self._rest_fallback_fn is None:
            return
        try:
            tickers = self._rest_fallback_fn(self._symbols)
            now_ms = int(time.time() * 1000)
            for sym, t in (tickers or {}).items():
                if not isinstance(t, dict):
                    continue
                self._hub.publish_ticker(
                    symbol=sym,
                    last_price=t.get("last_price"),
                    change_percent=t.get("change_percent"),
                    high_24h=t.get("high_24h"),
                    low_24h=t.get("low_24h"),
                    volume_24h=t.get("volume_24h"),
                    event_time_ms=now_ms,
                    source="binance_rest_fallback",
                )
        except Exception as exc:
            logger.warning("Realtime REST fallback failed: %s", exc)
            self._hub.set_collector_state(last_error=f"REST fallback error: {exc}")

    async def _loop(self) -> None:
        attempt = 0
        url = self.build_stream_url()
        timeout = aiohttp.ClientTimeout(total=None, sock_connect=10, sock_read=35)

        while not self._stop_event.is_set():
            try:
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.ws_connect(url, heartbeat=20.0) as ws:
                        logger.info("Connected to Binance public WebSocket stream (%d symbols)", len(self._symbols))
                        attempt = 0
                        self._hub.set_collector_state(connected=True, clear_error=True)

                        async for msg in ws:
                            if self._stop_event.is_set():
                                break
                            if msg.type == aiohttp.WSMsgType.TEXT:
                                try:
                                    payload = json.loads(msg.data)
                                    parse_binance_stream_message(
                                        payload, hub=self._hub, known_symbols=self._symbols
                                    )
                                except Exception as parse_err:
                                    logger.debug("Skipping malformed WS frame: %s", parse_err)
                            elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                                break
            except Exception as exc:
                self._hub.set_collector_state(connected=False, last_error=str(exc))
                logger.warning("Binance WS disconnected: %s", exc)

            if self._stop_event.is_set():
                break

            self._hub.set_collector_state(connected=False)
            self._run_rest_fallback()

            attempt += 1
            self._reconnects += 1
            self._hub.set_collector_state(reconnect_count=self._reconnects)
            delay = compute_backoff_delay(attempt)
            logger.info("Reconnecting Binance WS in %.2fs (attempt %d)", delay, attempt)
            await asyncio.sleep(delay)

        self._hub.set_collector_state(connected=False)

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._hub.set_collector_state(enabled=True, clear_error=True)

        def _entry() -> None:
            asyncio.run(self._loop())

        self._thread = threading.Thread(target=_entry, name="quant-realtime-ws", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 3.0) -> None:
        self._stop_event.set()
        self._hub.set_collector_state(enabled=False, connected=False)
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout)


_collector_instance: RealtimeCollector | None = None
_collector_lock = threading.Lock()


def is_realtime_enabled() -> bool:
    return os.getenv("QUANT_AI_ENABLE_REALTIME", "false").strip().lower() in {
        "1", "true", "yes", "on"
    }


def start_global_collector(
    symbols: list[str],
    timeframe: str = "15m",
    rest_fallback_fn: Callable[[list[str]], dict[str, dict[str, Any]]] | None = None,
) -> None:
    global _collector_instance
    with _collector_lock:
        if _collector_instance is not None:
            return
        _collector_instance = RealtimeCollector(
            hub=market_hub,
            symbols=symbols,
            timeframe=timeframe,
            rest_fallback_fn=rest_fallback_fn,
        )
        _collector_instance.start()


def stop_global_collector() -> None:
    global _collector_instance
    with _collector_lock:
        if _collector_instance is not None:
            _collector_instance.stop()
            _collector_instance = None
