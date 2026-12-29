import { useCallback, useEffect, useRef, useState } from 'react';
import { extractApiError } from '../api/client';

/**
 * Lightweight, AbortController-aware polling hook.
 * Pauses automatically when the tab is hidden to protect 8 GB RAM systems.
 */
export function usePollingQuery(queryFn, { intervalMs = 0, deps = [], enabled = true } = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(enabled);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  const abortRef = useRef(null);
  const hasLoadedRef = useRef(false);
  const fnRef = useRef(queryFn);
  fnRef.current = queryFn;

  const execute = useCallback(async ({ isManual = false } = {}) => {
    if (!enabled) return;
    if (abortRef.current) {
      abortRef.current.abort();
    }
    const controller = new AbortController();
    abortRef.current = controller;

    if (!hasLoadedRef.current && !isManual) {
      setLoading(true);
    } else {
      setRefreshing(true);
    }

    try {
      const result = await fnRef.current({ signal: controller.signal });
      if (!controller.signal.aborted) {
        setData(result);
        setError(null);
        hasLoadedRef.current = true;
        setLastUpdated(new Date().toISOString());
      }
    } catch (err) {
      const parsed = extractApiError(err);
      if (!parsed.cancelled && !controller.signal.aborted) {
        setError(parsed);
      }
    } finally {
      if (!controller.signal.aborted) {
        setLoading(false);
        setRefreshing(false);
      }
    }
  }, [enabled]);

  useEffect(() => {
    hasLoadedRef.current = false;
    execute();
    return () => {
      if (abortRef.current) abortRef.current.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, ...deps]);

  useEffect(() => {
    if (!enabled || !intervalMs || intervalMs <= 0) return undefined;
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') {
        execute();
      }
    }, intervalMs);
    return () => clearInterval(timer);
  }, [enabled, intervalMs, execute]);

  const refetch = useCallback(() => execute({ isManual: true }), [execute]);

  return { data, loading, refreshing, error, lastUpdated, refetch };
}
