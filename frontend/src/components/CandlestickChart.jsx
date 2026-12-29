import { useEffect, useRef } from 'react';
import { CandlestickSeries, ColorType, createChart } from 'lightweight-charts';
import EmptyState from './EmptyState';

function toUnixSeconds(ts) {
  if (!ts) return null;
  const normalized = typeof ts === 'string' && !/[zZ]|[+-]\d{2}:\d{2}$/.test(ts)
    ? `${ts}Z`
    : ts;
  const ms = new Date(normalized).getTime();
  return Number.isNaN(ms) ? null : Math.floor(ms / 1000);
}

/**
 * TradingView Lightweight Charts v5 candlestick component.
 * Renders real backend OHLCV candles only — never fabricates data.
 */
export default function CandlestickChart({ candles = [], height = 320 }) {
  const containerRef = useRef(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || !Array.isArray(candles) || candles.length === 0) return undefined;

    const chart = createChart(el, {
      width: el.clientWidth || 600,
      height,
      layout: {
        background: { type: ColorType.Solid, color: '#0a101b' },
        textColor: '#94a3b8',
        fontFamily: "'JetBrains Mono', Consolas, monospace",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: '#1a2438' },
        horzLines: { color: '#1a2438' },
      },
      rightPriceScale: {
        borderColor: '#26344d',
      },
      timeScale: {
        borderColor: '#26344d',
        timeVisible: true,
        secondsVisible: false,
      },
      crosshair: {
        vertLine: { color: '#334566' },
        horzLine: { color: '#334566' },
      },
    });

    const series = chart.addSeries(CandlestickSeries, {
      upColor: '#10b981',
      downColor: '#ef4444',
      borderVisible: false,
      wickUpColor: '#10b981',
      wickDownColor: '#ef4444',
    });

    const uniqueByTime = new Map();
    for (const c of candles) {
      const time = toUnixSeconds(c.timestamp);
      if (time === null) continue;
      uniqueByTime.set(time, {
        time,
        open: Number(c.open),
        high: Number(c.high),
        low: Number(c.low),
        close: Number(c.close),
      });
    }

    const formatted = Array.from(uniqueByTime.values()).sort((a, b) => a.time - b.time);
    series.setData(formatted);
    chart.timeScale().fitContent();

    let ro = null;
    if (typeof ResizeObserver !== 'undefined') {
      ro = new ResizeObserver((entries) => {
        const width = entries[0]?.contentRect?.width;
        if (width && width > 0) {
          chart.applyOptions({ width: Math.floor(width) });
        }
      });
      ro.observe(el);
    }

    return () => {
      if (ro) ro.disconnect();
      chart.remove();
    };
  }, [candles, height]);

  if (!Array.isArray(candles) || candles.length === 0) {
    return (
      <EmptyState
        title="No candle history available"
        description="No completed OHLCV candles were returned by the gateway for this symbol and timeframe."
      />
    );
  }

  return <div ref={containerRef} className="chart-host" style={{ height }} data-testid="candlestick-chart" />;
}
