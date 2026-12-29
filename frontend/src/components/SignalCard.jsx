import { classifyRsi, formatPrice, formatTimestamp, signalTone } from '../utils/formatters';
import StatusBadge from './StatusBadge';

export default function SignalCard({ signal, timeframe, onExecuteManual }) {
  const rsiState = classifyRsi(signal.rsi);
  const canExecuteLong = signal.signal === 'LONG' && typeof onExecuteManual === 'function';

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3 className="card-title mono">{signal.symbol}</h3>
          <div className="card-meta">{timeframe || signal.timeframe || '—'}</div>
        </div>
        <StatusBadge label={signal.signal} tone={signalTone(signal.signal)} dot />
      </div>
      <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        <div style={{ fontSize: 12.5, color: 'var(--text-secondary)', minHeight: 34 }}>
          {signal.reason || 'No reason provided.'}
        </div>

        {signal.signal !== 'INSUFFICIENT_DATA' && (
          <div className="indicator-grid" style={{ gridTemplateColumns: 'repeat(2, minmax(0, 1fr))' }}>
            <div className="indicator-item">
              <span className="indicator-label">Price</span>
              <span className="indicator-val">{formatPrice(signal.price)}</span>
            </div>
            <div className="indicator-item">
              <span className="indicator-label">RSI (14)</span>
              <span className="indicator-val">
                {signal.rsi !== undefined && signal.rsi !== null ? Number(signal.rsi).toFixed(2) : '—'}
              </span>
              <span className="text-muted" style={{ fontSize: 10.5 }}>{rsiState.label}</span>
            </div>
            <div className="indicator-item">
              <span className="indicator-label">EMA 20 / 50</span>
              <span className="mono" style={{ fontSize: 11.5 }}>
                {formatPrice(signal.ema_20)} / {formatPrice(signal.ema_50)}
              </span>
            </div>
            <div className="indicator-item">
              <span className="indicator-label">MACD / Sig</span>
              <span className="mono" style={{ fontSize: 11.5 }}>
                {signal.macd !== undefined && signal.macd !== null ? Number(signal.macd).toFixed(3) : '—'}
                {' / '}
                {signal.macd_signal !== undefined && signal.macd_signal !== null
                  ? Number(signal.macd_signal).toFixed(3)
                  : '—'}
              </span>
            </div>
          </div>
        )}

        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, marginTop: 2 }}>
          <span className="text-muted mono" style={{ fontSize: 10.5 }}>
            {formatTimestamp(signal.candle_timestamp)}
          </span>
          {canExecuteLong && (
            <button
              type="button"
              className="btn btn-buy btn-sm"
              onClick={() => onExecuteManual(signal)}
            >
              Simulate BUY
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
