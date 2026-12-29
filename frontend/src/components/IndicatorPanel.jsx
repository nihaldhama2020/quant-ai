import { classifyRsi, formatPrice, formatTimestamp } from '../utils/formatters';
import StatusBadge from './StatusBadge';

export default function IndicatorPanel({ indicators }) {
  if (!indicators) {
    return null;
  }

  const rsiState = classifyRsi(indicators.rsi_14);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div className="indicator-grid">
        <div className="indicator-item">
          <span className="indicator-label">Close Price</span>
          <span className="indicator-val">{formatPrice(indicators.price)}</span>
        </div>
        <div className="indicator-item">
          <span className="indicator-label">EMA 20</span>
          <span className="indicator-val text-accent">{formatPrice(indicators.ema_20)}</span>
        </div>
        <div className="indicator-item">
          <span className="indicator-label">EMA 50</span>
          <span className="indicator-val text-secondary">{formatPrice(indicators.ema_50)}</span>
        </div>
        <div className="indicator-item">
          <span className="indicator-label">RSI (14)</span>
          <span className="indicator-val">
            {indicators.rsi_14 !== null && indicators.rsi_14 !== undefined
              ? Number(indicators.rsi_14).toFixed(2)
              : '—'}
          </span>
          <div style={{ marginTop: 2 }}>
            <StatusBadge label={rsiState.label} tone={rsiState.tone} />
          </div>
        </div>
        <div className="indicator-item">
          <span className="indicator-label">MACD</span>
          <span className="indicator-val">
            {indicators.macd !== undefined ? Number(indicators.macd).toFixed(4) : '—'}
          </span>
        </div>
        <div className="indicator-item">
          <span className="indicator-label">MACD Signal</span>
          <span className="indicator-val text-secondary">
            {indicators.macd_signal !== undefined ? Number(indicators.macd_signal).toFixed(4) : '—'}
          </span>
        </div>
        <div className="indicator-item">
          <span className="indicator-label">ATR (14)</span>
          <span className="indicator-val">
            {indicators.atr_14 !== undefined ? Number(indicators.atr_14).toFixed(4) : '—'}
          </span>
        </div>
      </div>
      <div className="text-muted" style={{ fontSize: 11.5 }}>
        Candle timestamp: <span className="mono">{formatTimestamp(indicators.candle_timestamp)}</span>
        {' · '}RSI condition labels are informational only and do not guarantee future price movement.
      </div>
    </div>
  );
}
