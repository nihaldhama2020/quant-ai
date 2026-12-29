import { useEffect, useState } from 'react';
import { DEFAULT_API_BASE_URL } from '../utils/constants';

/**
 * Connects to Java gateway Server-Sent Events (/api/v1/realtime/stream).
 * - NEVER connects directly to Python port 8000 or Binance private streams.
 * - Pauses automatically when browser tab is hidden to save CPU/RAM.
 * - Falls back honestly to DISCONNECTED when stream is unavailable (no fake prices).
 */
export function useRealtimeMarket({ enabled = true } = {}) {
  const [state, setState] = useState({
    status: 'DISCONNECTED',
    lastUpdateAt: null,
    tickers: {},
    formingCandles: {},
    completedCandles: {},
  });

  useEffect(() => {
    if (!enabled || typeof window === 'undefined' || typeof window.EventSource !== 'function') {
      return undefined;
    }

    let source = null;
    let closed = false;

    const connect = () => {
      if (closed || document.hidden) return;
      if (source) source.close();

      source = new window.EventSource(`${DEFAULT_API_BASE_URL}/api/v1/realtime/stream`);
      source.addEventListener('market', (event) => {
        try {
          const data = JSON.parse(event.data);
          if (!data || typeof data !== 'object') return;
          setState({
            status: data.status || 'DISCONNECTED',
            lastUpdateAt: data.last_update_at || null,
            tickers: data.tickers || {},
            formingCandles: data.forming_candles || {},
            completedCandles: data.completed_candles || {},
          });
        } catch {
          // Ignore malformed event payloads cleanly.
        }
      });

      source.onerror = () => {
        setState((prev) => ({ ...prev, status: 'DISCONNECTED' }));
      };
    };

    const handleVisibility = () => {
      if (document.hidden) {
        if (source) {
          source.close();
          source = null;
        }
      } else {
        connect();
      }
    };

    connect();
    document.addEventListener('visibilitychange', handleVisibility);

    return () => {
      closed = true;
      document.removeEventListener('visibilitychange', handleVisibility);
      if (source) source.close();
    };
  }, [enabled]);

  return state;
}
