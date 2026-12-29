import { Download, Layers } from 'lucide-react';
import { useState } from 'react';
import EmptyState from '../EmptyState';
import StatusBadge from '../StatusBadge';

function acceptanceTone(status) {
  if (status === 'VALIDATED FOR PAPER TRADING') return 'positive';
  if (status === 'RESEARCH CANDIDATE') return 'accent';
  if (status === 'INSUFFICIENT DATA') return 'warning';
  return 'negative';
}

function fmtPf(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return '—';
  return Number(val).toFixed(2);
}

function fmtPct(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return '—';
  const n = Number(val);
  return `${n > 0 ? '+' : ''}${n.toFixed(2)}%`;
}

export default function StrategyComparisonTable({
  strategies,
  tfFilter,
  statusFilter,
  onTfFilterChange,
  onStatusFilterChange,
}) {
  const [selected, setSelected] = useState(null);

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">
          <Layers size={15} className="text-accent" />
          Strategy Research Matrix (IS / Val / Untouched OOS Separated)
        </h3>
        <div className="toolbar">
          <select
            className="select select-sm"
            value={tfFilter}
            onChange={(e) => onTfFilterChange(e.target.value)}
            aria-label="Filter timeframe"
          >
            <option value="ALL">All Timeframes</option>
            <option value="15m">15m</option>
            <option value="1h">1h</option>
            <option value="4h">4h</option>
          </select>
          <select
            className="select select-sm"
            value={statusFilter}
            onChange={(e) => onStatusFilterChange(e.target.value)}
            aria-label="Filter validation status"
          >
            <option value="ALL">All Statuses</option>
            <option value="VALIDATED FOR PAPER TRADING">Validated</option>
            <option value="RESEARCH CANDIDATE">Research Candidate</option>
            <option value="INSUFFICIENT DATA">Insufficient Data</option>
            <option value="REJECTED">Rejected</option>
          </select>
        </div>
      </div>
      <div className="card-body">
        {strategies.length === 0 ? (
          <EmptyState
            title="No strategy experiments match filter"
            description="Run a bounded RESEARCH or OPTIMIZATION job to populate chronological backtest and out-of-sample results."
          />
        ) : (
          <>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Strategy</th>
                    <th>TF</th>
                    <th className="right">IS PF</th>
                    <th className="right">Val PF</th>
                    <th className="right">OOS PF</th>
                    <th className="right">OOS Ret</th>
                    <th className="right">OOS DD</th>
                    <th className="right">WR</th>
                    <th className="right">Trades</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {strategies.map((s) => {
                    const oosPf = Number(s.oos_profit_factor);
                    const isSelected = selected?.id === s.id;
                    return (
                      <tr
                        key={s.id}
                        className={`clickable ${isSelected ? 'selected' : ''}`}
                        onClick={() => setSelected(isSelected ? null : s)}
                      >
                        <td>
                          <strong>{s.strategy_name}</strong>
                          <div className="card-meta mono">{s.strategy_family}</div>
                        </td>
                        <td className="mono">{s.timeframe}</td>
                        <td className="right mono">{fmtPf(s.is_profit_factor)}</td>
                        <td className="right mono">{fmtPf(s.val_profit_factor)}</td>
                        <td
                          className={`right mono ${
                            !Number.isNaN(oosPf) && oosPf > 1.0
                              ? 'text-positive'
                              : !Number.isNaN(oosPf)
                                ? 'text-negative'
                                : ''
                          }`}
                        >
                          <strong>{fmtPf(s.oos_profit_factor)}</strong>
                        </td>
                        <td className={`right mono ${(s.oos_net_return_pct ?? 0) > 0 ? 'text-positive' : 'text-negative'}`}>
                          {fmtPct(s.oos_net_return_pct)}
                        </td>
                        <td className="right mono">{fmtPct(s.oos_max_drawdown_pct)}</td>
                        <td className="right mono">{s.oos_win_rate_pct !== null && s.oos_win_rate_pct !== undefined ? `${Number(s.oos_win_rate_pct).toFixed(1)}%` : '—'}</td>
                        <td className="right mono">{s.oos_trade_count ?? 0}</td>
                        <td>
                          <StatusBadge
                            label={s.acceptance_status}
                            tone={acceptanceTone(s.acceptance_status)}
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {selected && (
              <div className="agent-detail-box">
                <div className="kv-row">
                  <strong>{selected.strategy_name} ({selected.timeframe}) — Detailed Audit</strong>
                  <div className="toolbar">
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => {
                        const blob = new Blob([JSON.stringify({ exported_at: new Date().toISOString(), disclaimer: 'Historical backtest only — not guaranteed returns.', strategy: selected }, null, 2)], { type: 'application/json' });
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url;
                        a.download = `quant-ai-${selected.strategy_family}-${selected.timeframe}.json`;
                        a.click();
                        URL.revokeObjectURL(url);
                      }}
                    >
                      <Download size={13} />
                      Download JSON
                    </button>
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => setSelected(null)}>
                      Close
                    </button>
                  </div>
                </div>
                <div><strong>Hypothesis:</strong> {selected.hypothesis}</div>
                <div><strong>Entry:</strong> {selected.entry_rules} | <strong>Exit:</strong> {selected.exit_rules}</div>
                <div><strong>Recommendation:</strong> {selected.recommendation}</div>
                {Array.isArray(selected.rejection_reasons) && selected.rejection_reasons.length > 0 && (
                  <div className="text-negative">
                    <strong>Rejection reasons:</strong> {selected.rejection_reasons.join(' · ')}
                  </div>
                )}
                <div className="card-meta mono">
                  Params: {JSON.stringify(selected.params)}
                </div>
                {Array.isArray(selected.walk_forward?.windows) && selected.walk_forward.windows.length > 0 && (
                  <div>
                    <strong className="card-meta">Walk-Forward Windows:</strong>
                    <div className="agent-wf-row" style={{ marginTop: 6 }}>
                      {selected.walk_forward.windows.map((w) => (
                        <div key={w.window} className="agent-wf-card">
                          <div className="mono"><strong>Window {w.window}</strong></div>
                          <div className="mono">PF: {fmtPf(w.profit_factor)} · Trades: {w.trade_count}</div>
                          <div className="card-meta">WR: {w.win_rate_pct}% · Net: {w.net_profit}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
