import { Compass } from 'lucide-react';
import EmptyState from '../EmptyState';
import StatusBadge from '../StatusBadge';

function regimeTone(regime) {
  if (regime === 'BULLISH_TREND') return 'positive';
  if (regime === 'BEARISH_TREND') return 'negative';
  if (regime === 'HIGH_VOLATILITY') return 'warning';
  if (regime === 'LOW_VOLATILITY') return 'accent';
  return 'neutral';
}

export default function RegimePanel({ analysis, timeframe, onTimeframeChange }) {
  const symbols = analysis?.symbols ? Object.entries(analysis.symbols) : [];

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">
          <Compass size={15} className="text-accent" />
          Market Regime &amp; Technical Snapshot
        </h3>
        <div className="toolbar">
          {['15m', '1h', '4h'].map((tf) => (
            <button
              key={tf}
              type="button"
              className={`btn btn-sm ${timeframe === tf ? 'btn-primary' : ''}`}
              onClick={() => onTimeframeChange(tf)}
            >
              {tf}
            </button>
          ))}
        </div>
      </div>
      <div className="card-body">
        {symbols.length === 0 ? (
          <EmptyState
            title="No market analysis loaded"
            description="Click 'Run Market Analysis' to compute explainable regimes from completed SQLite candles."
          />
        ) : (
          <div className="agent-regime-grid">
            {symbols.map(([sym, data]) => {
              const reg = data?.regime || {};
              const ind = data?.indicators || {};
              return (
                <div key={sym} className="agent-regime-tile">
                  <div className="agent-regime-head">
                    <strong className="mono">{sym}</strong>
                    <StatusBadge label={reg.primary_regime || 'UNKNOWN'} tone={regimeTone(reg.primary_regime)} />
                  </div>
                  <div className="card-meta">
                    Vol: <span className="text-secondary">{reg.volatility_regime || '—'}</span>
                    {' · '}RSI: <span className="mono">{ind.rsi_14 ?? '—'}</span>
                    {' · '}ATR%: <span className="mono">{ind.atr_pct ?? '—'}%</span>
                  </div>
                  <div className="card-meta" style={{ fontSize: 11 }}>
                    {reg.explanation || data.summary}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
