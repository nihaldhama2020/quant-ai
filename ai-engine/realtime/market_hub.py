"""Bounded, thread-safe in-memory pub/sub hub for real-time market events.

Design invariants:
- No SQLite writes per tick (prevents write-lock contention on 8 GB RAM Windows).
- Rejects malformed, non-finite, negative, future-skewed, or duplicate events.
- Separates forming candles from completed candles (`is_closed` flag).
- Reports honest freshness state: LIVE, UPDATING, DELAYED, STALE, DISCONNECTED.
- Uses bounded subscriber queues (drop-oldest) so slow clients never leak memory.
"""

from __future__ import annotations

import asyncio
from collections import deque
import math
import threading
import time
from datetime import datetime, timezone
from typing import Any

MAX_REALTIME_SYMBOLS = 50
STALE_AFTER_SECONDS = 30.0
DELAYED_AFTER_SECONDS = 10.0
MAX_FUTURE_SKEW_MS = 60_000
DEDUP_CACHE_SIZE = 512


def utc_iso_from_ms(ms: int | float | None) -> str | None:
    if ms is None:
        return None
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).isoformat()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class MarketHub:
    def __init__(self, symbols: list[str] | None = None) -> None:
        self._lock = threading.Lock()
        self._symbols: list[str] = list(symbols or [])[:MAX_REALTIME_SYMBOLS]
        self._tickers: dict[str, dict[str, Any]] = {}
        self._forming_candles: dict[str, dict[str, Any]] = {}
        self._completed_candles: dict[str, dict[str, Any]] = {}
        self._last_event_monotonic: dict[str, float] = {}
        self._last_global_event_monotonic: float | None = None
        self._last_global_event_iso: str | None = None
        self._ws_connected: bool = False
        self._collector_enabled: bool = False
        self._reconnect_count: int = 0
        self._last_error: str | None = None
        self._rejected_events: int = 0
        self._duplicate_events: int = 0
        self._accepted_events: int = 0
        self._dedup_ring: deque[tuple[str, str, int]] = deque(maxlen=DEDUP_CACHE_SIZE)
        self._dedup_set: set[tuple[str, str, int]] = set()
        self._subscribers: list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[dict[str, Any]]]] = []

    def set_collector_state(
        self,
        *,
        enabled: bool | None = None,
        connected: bool | None = None,
        reconnect_count: int | None = None,
        last_error: str | None = None,
        clear_error: bool = False,
    ) -> None:
        with self._lock:
            if enabled is not None:
                self._collector_enabled = enabled
            if connected is not None:
                self._ws_connected = connected
            if reconnect_count is not None:
                self._reconnect_count = reconnect_count
            if clear_error:
                self._last_error = None
            elif last_error is not None:
                self._last_error = last_error

    def subscribe(self, loop: asyncio.AbstractEventLoop, maxsize: int = 64) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=maxsize)
        with self._lock:
            self._subscribers.append((loop, q))
        return q

    def unsubscribe(self, q: asyncio.Queue[dict[str, Any]]) -> None:
        with self._lock:
            self._subscribers = [(lp, sq) for lp, sq in self._subscribers if sq is not q]

    def _broadcast(self, message: dict[str, Any]) -> None:
        with self._lock:
            subs = list(self._subscribers)
        for loop, q in subs:
            if loop.is_closed():
                continue

            def _push(target_q: asyncio.Queue[dict[str, Any]] = q, msg: dict[str, Any] = message) -> None:
                if target_q.full():
                    try:
                        target_q.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                try:
                    target_q.put_nowait(msg)
                except asyncio.QueueFull:
                    pass

            try:
                loop.call_soon_threadsafe(_push)
            except RuntimeError:
                pass

    def _validate_event(self, price: Any, volume: Any, event_time_ms: int) -> bool:
        try:
            p = float(price)
            if not math.isfinite(p) or p <= 0.0:
                return False
            if volume is not None:
                v = float(volume)
                if not math.isfinite(v) or v < 0.0:
                    return False
        except (TypeError, ValueError):
            return False

        now_ms = int(time.time() * 1000)
        if event_time_ms <= 0 or event_time_ms > now_ms + MAX_FUTURE_SKEW_MS:
            return False
        return True

    def _record_dedup(self, symbol: str, event_type: str, event_time_ms: int) -> bool:
        """Return True if event is duplicate and should be skipped."""
        key = (symbol, event_type, event_time_ms)
        if key in self._dedup_set:
            self._duplicate_events += 1
            return True
        if len(self._dedup_ring) == self._dedup_ring.maxlen:
            oldest = self._dedup_ring.popleft()
            self._dedup_set.discard(oldest)
        self._dedup_ring.append(key)
        self._dedup_set.add(key)
        return False

    def publish_ticker(
        self,
        *,
        symbol: str,
        last_price: float,
        change_percent: float | None,
        high_24h: float | None,
        low_24h: float | None,
        volume_24h: float | None,
        event_time_ms: int,
        source: str = "binance_ws",
    ) -> bool:
        norm_sym = symbol.strip().upper()
        if not self._validate_event(last_price, volume_24h, event_time_ms):
            with self._lock:
                self._rejected_events += 1
            return False

        with self._lock:
            if self._record_dedup(norm_sym, "ticker", event_time_ms):
                return False
            payload = {
                "type": "ticker",
                "symbol": norm_sym,
                "last_price": float(last_price),
                "change_percent": float(change_percent) if change_percent is not None else None,
                "high_24h": float(high_24h) if high_24h is not None else None,
                "low_24h": float(low_24h) if low_24h is not None else None,
                "volume_24h": float(volume_24h) if volume_24h is not None else None,
                "event_time_ms": int(event_time_ms),
                "timestamp": utc_iso_from_ms(event_time_ms),
                "source": source,
            }
            self._tickers[norm_sym] = payload
            now_mono = time.monotonic()
            self._last_event_monotonic[norm_sym] = now_mono
            self._last_global_event_monotonic = now_mono
            self._last_global_event_iso = payload["timestamp"]
            self._accepted_events += 1

        self._broadcast(payload)
        return True

    def publish_candle(
        self,
        *,
        symbol: str,
        timeframe: str,
        open_price: float,
        high: float,
        low: float,
        close: float,
        volume: float,
        open_time_ms: int,
        event_time_ms: int,
        is_closed: bool,
        source: str = "binance_ws",
    ) -> bool:
        norm_sym = symbol.strip().upper()
        if not self._validate_event(close, volume, event_time_ms):
            with self._lock:
                self._rejected_events += 1
            return False

        try:
            open_f = float(open_price)
            high_f = float(high)
            low_f = float(low)
            close_f = float(close)
            vol_f = float(volume)
        except (TypeError, ValueError):
            with self._lock:
                self._rejected_events += 1
            return False

        if not (
            math.isfinite(open_f) and math.isfinite(high_f) and math.isfinite(low_f)
            and high_f >= low_f and high_f > 0 and low_f > 0 and open_f > 0
        ):
            with self._lock:
                self._rejected_events += 1
            return False

        event_type = "candle_closed" if is_closed else "candle_forming"
        with self._lock:
            if self._record_dedup(norm_sym, event_type, event_time_ms):
                return False
            payload = {
                "type": event_type,
                "symbol": norm_sym,
                "timeframe": timeframe,
                "open_time_ms": int(open_time_ms),
                "timestamp": utc_iso_from_ms(open_time_ms),
                "open": open_f,
                "high": high_f,
                "low": low_f,
                "close": close_f,
                "volume": vol_f,
                "is_closed": bool(is_closed),
                "event_time_ms": int(event_time_ms),
                "source": source,
            }
            if is_closed:
                self._completed_candles[norm_sym] = payload
            else:
                self._forming_candles[norm_sym] = payload
            now_mono = time.monotonic()
            self._last_event_monotonic[norm_sym] = now_mono
            self._last_global_event_monotonic = now_mono
            self._last_global_event_iso = utc_iso_from_ms(event_time_ms)
            self._accepted_events += 1

        self._broadcast(payload)
        return True

    def _compute_freshness_locked(self) -> str:
        if not self._collector_enabled:
            return "DISCONNECTED"
        if not self._ws_connected:
            if self._last_global_event_monotonic is None:
                return "UPDATING"
            age = time.monotonic() - self._last_global_event_monotonic
            return "STALE" if age >= STALE_AFTER_SECONDS else "DELAYED"
        if self._last_global_event_monotonic is None:
            return "UPDATING"
        age = time.monotonic() - self._last_global_event_monotonic
        if age <= DELAYED_AFTER_SECONDS:
            return "LIVE"
        if age <= STALE_AFTER_SECONDS:
            return "DELAYED"
        return "STALE"

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            state = self._compute_freshness_locked()
            age_s = (
                round(time.monotonic() - self._last_global_event_monotonic, 2)
                if self._last_global_event_monotonic is not None
                else None
            )
            return {
                "status": state,
                "collector_enabled": self._collector_enabled,
                "ws_connected": self._ws_connected,
                "tracked_symbols": list(self._symbols),
                "max_symbols": MAX_REALTIME_SYMBOLS,
                "active_subscribers": len(self._subscribers),
                "last_update_at": self._last_global_event_iso,
                "seconds_since_last_event": age_s,
                "reconnect_count": self._reconnect_count,
                "accepted_events": self._accepted_events,
                "duplicate_events": self._duplicate_events,
                "rejected_events": self._rejected_events,
                "last_error": self._last_error,
                "checked_at": utc_now_iso(),
            }

    def get_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "type": "snapshot",
                "status": self._compute_freshness_locked(),
                "last_update_at": self._last_global_event_iso,
                "tickers": dict(self._tickers),
                "forming_candles": dict(self._forming_candles),
                "completed_candles": dict(self._completed_candles),
                "generated_at": utc_now_iso(),
            }


# Process-wide singleton shared by all WS/SSE subscribers.
market_hub = MarketHub(
    symbols=["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT"]
)
