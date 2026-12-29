import { Activity, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { formatCurrency, formatPercent } from '../../utils/formatters';
import StatusBadge from '../StatusBadge';

export default function MonitoringPanel({ monitoring }) {
  if (!monitoring) {
    return null;
  }

  const alerts = Array.isArray(monitoring.alerts) ? monitoring.alerts : [];
  const deterioration = Boolean(monitoring.deterioration_detected);

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">
          <Activity size={15} className="text-accent" />
          Forward Paper-Trading Monitor
        </h3>
        <StatusBadge
          label={deterioration ? 'Alert Active' : 'Within Guardrails'}
          tone={deterioration ? 'warning' : 'positive'}
        />
      </div>
      <div className="card-body">
        <div className="kv-list">
          <div className="kv-row">
            <span className="text-secondary">Paper Portfolio Equity</span>
            <span className="mono">{formatCurrency(monitoring.paper_equity)}</span>
          </div>
          <div className="kv-row">
            <span className="text-secondary">Realized / Unrealized P&amp;L</span>
            <span className="mono">
              {formatCurrency(monitoring.paper_realized_pnl)} / {formatCurrency(monitoring.paper_unrealized_pnl)}
            </span>
          </div>
          <div className="kv-row">
            <span className="text-secondary">Paper Drawdown / Daily Loss</span>
            <span className="mono">
              {formatPercent(monitoring.paper_drawdown_pct)} / {formatPercent(monitoring.paper_daily_loss_pct)}
            </span>
          </div>
          <div className="kv-row">
            <span className="text-secondary">Completed Forward Paper Trades</span>
            <span className="mono">{monitoring.paper_trade_count ?? 0}</span>
          </div>
          <div className="kv-row">
            <span className="text-secondary">Paper Profit Factor</span>
            <span className="mono">
              {monitoring.paper_profit_factor !== null && monitoring.paper_profit_factor !== undefined
                ? Number(monitoring.paper_profit_factor).toFixed(2)
                : 'Not available (0 trades)'}
            </span>
          </div>
          <div className="kv-row">
            <span className="text-secondary">Expected Best OOS PF (Research)</span>
            <span className="mono">
              {monitoring.expected_oos_pf !== null && monitoring.expected_oos_pf !== undefined
                ? Number(monitoring.expected_oos_pf).toFixed(2)
                : '—'}
            </span>
          </div>
        </div>

        {alerts.length > 0 ? (
          <div className="alert alert-warning" style={{ marginTop: 12, marginBottom: 0 }}>
            <AlertTriangle size={15} />
            <div>
              {alerts.map((a, idx) => (
                <div key={idx}>{a}</div>
              ))}
            </div>
          </div>
        ) : (
          <div className="alert alert-success" style={{ marginTop: 12, marginBottom: 0 }}>
            <CheckCircle2 size={15} />
            <span>{monitoring.recommendation}</span>
          </div>
        )}

        <div className="card-meta" style={{ marginTop: 8 }}>
          {monitoring.note}
        </div>
      </div>
    </div>
  );
}
