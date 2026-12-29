import { useState } from 'react';
import { CheckCircle2, ShieldAlert, XCircle } from 'lucide-react';
import { extractApiError } from '../api/client';
import { getPaperRiskStatus, resetPaperHalt } from '../api/quantApi';
import ConfirmDialog from '../components/ConfirmDialog';
import ErrorState from '../components/ErrorState';
import LoadingSpinner from '../components/LoadingSpinner';
import PageHeader from '../components/PageHeader';
import RiskCard from '../components/RiskCard';
import StatusBadge from '../components/StatusBadge';
import { useApp } from '../context/AppContext';
import { usePollingQuery } from '../hooks/usePollingQuery';
import { formatCurrency, formatPercent } from '../utils/formatters';

export default function RiskPage() {
  const { settings, refreshTick, triggerGlobalRefresh } = useApp();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const riskQuery = usePollingQuery(
    ({ signal }) => getPaperRiskStatus({ priceSource: settings.priceSource, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [settings.priceSource, refreshTick] }
  );

  async function handleConfirmResetHalt() {
    setBusy(true);
    setFeedback(null);
    try {
      await resetPaperHalt({ confirm: true }, { priceSource: settings.priceSource });
      setFeedback({
        type: 'success',
        message: 'Trading halt cleared and peak/daily equity baselines reset to current equity.',
      });
      triggerGlobalRefresh();
    } catch (err) {
      const parsed = extractApiError(err);
      setFeedback({
        type: 'error',
        message: `Reset failed [${parsed.code}]: ${parsed.message}`,
      });
    } finally {
      setBusy(false);
      setConfirmOpen(false);
    }
  }

  const r = riskQuery.data;

  return (
    <>
      <PageHeader
        title="Risk Management"
        subtitle="Active backend-enforced guardrails, utilization metrics, and halt controls"
        actions={
          r && (
            <button
              type="button"
              className="btn btn-danger btn-sm"
              disabled={!r.trading_halted && !r.daily_loss_halted}
              onClick={() => setConfirmOpen(true)}
            >
              <ShieldAlert size={13} />
              Reset Trading Halt
            </button>
          )
        }
      />

      {feedback && (
        <div className={`alert ${feedback.type === 'success' ? 'alert-success' : 'alert-error'}`}>
          {feedback.type === 'success' ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
          <span>{feedback.message}</span>
        </div>
      )}

      {riskQuery.loading && !r ? (
        <div className="card"><LoadingSpinner label="Loading risk status…" /></div>
      ) : riskQuery.error ? (
        <div className="card">
          <ErrorState
            message={riskQuery.error.message}
            code={riskQuery.error.code}
            onRetry={riskQuery.refetch}
          />
        </div>
      ) : r ? (
        <>
          {(r.trading_halted || r.daily_loss_halted) && (
            <div className="alert alert-error">
              <ShieldAlert size={16} />
              <span>
                <strong>Trading Halted:</strong>{' '}
                {r.halt_reason || 'Daily loss or maximum drawdown halt is active. Closing positions remains allowed.'}
              </span>
            </div>
          )}

          <div className="risk-card-grid" style={{ marginBottom: 16 }}>
            <RiskCard
              label="Open Positions"
              currentLabel={`${r.open_positions_count}`}
              limitLabel={`${r.limits.max_open_positions} positions`}
              percentUsed={(r.open_positions_count / r.limits.max_open_positions) * 100}
              breached={r.open_positions_count >= r.limits.max_open_positions}
            />
            <RiskCard
              label="Total Portfolio Exposure"
              currentLabel={formatPercent(r.exposure_percent)}
              limitLabel={formatPercent(r.limits.max_total_exposure_pct, 0)}
              percentUsed={(r.exposure_percent / r.limits.max_total_exposure_pct) * 100}
              breached={r.exposure_percent >= r.limits.max_total_exposure_pct}
            />
            <RiskCard
              label="Daily Loss (UTC)"
              currentLabel={formatPercent(r.daily_loss_percent)}
              limitLabel={formatPercent(r.limits.max_daily_loss_pct, 0)}
              percentUsed={(r.daily_loss_percent / r.limits.max_daily_loss_pct) * 100}
              breached={r.daily_loss_halted}
            />
            <RiskCard
              label="Maximum Drawdown"
              currentLabel={formatPercent(r.drawdown_percent)}
              limitLabel={formatPercent(r.limits.max_drawdown_pct, 0)}
              percentUsed={(r.drawdown_percent / r.limits.max_drawdown_pct) * 100}
              breached={r.trading_halted}
            />
          </div>

          <div className="card">
            <div className="card-header">
              <h2 className="card-title">Configured Risk Limits (From Gateway API)</h2>
              <StatusBadge
                label={r.trading_halted ? 'HALTED (Drawdown)' : r.daily_loss_halted ? 'HALTED (Daily)' : 'ACTIVE'}
                tone={r.trading_halted || r.daily_loss_halted ? 'negative' : 'positive'}
                dot
              />
            </div>
            <div className="card-body">
              <div className="kv-list">
                <div className="kv-row">
                  <span className="text-secondary">Portfolio Name</span>
                  <span className="mono">{r.portfolio_name}</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Minimum Order Notional</span>
                  <span className="mono">{formatCurrency(r.limits.min_order_usdt)}</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Per-Symbol Cap (USDT)</span>
                  <span className="mono">{formatCurrency(r.limits.max_position_usdt)}</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Per-Symbol Cap (% of Equity)</span>
                  <span className="mono">{formatPercent(r.limits.max_position_pct, 1)}</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Maximum Slippage Allowed</span>
                  <span className="mono">{r.limits.max_slippage_bps} bps</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Default Trading Fee Rate</span>
                  <span className="text-muted">Not available from API</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Default Order Slippage</span>
                  <span className="text-muted">Not available from API</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Trading Halt Reason</span>
                  <span className="mono text-secondary">{r.halt_reason || 'None'}</span>
                </div>
              </div>
            </div>
          </div>
        </>
      ) : null}

      <ConfirmDialog
        open={confirmOpen}
        title="Confirm Trading Halt Reset"
        description="Resetting the trading halt re-enables simulated BUY orders immediately and re-baselines peak equity and daily start equity to the current total equity. Any fresh 3% daily loss or 10% drawdown will halt trading again."
        details={
          r
            ? [
                { label: 'Current Drawdown', value: formatPercent(r.drawdown_percent) },
                { label: 'Current Daily Loss', value: formatPercent(r.daily_loss_percent) },
                { label: 'Price Source', value: settings.priceSource },
              ]
            : []
        }
        confirmLabel="Clear Halt & Re-Baseline"
        variant="danger"
        busy={busy}
        onConfirm={handleConfirmResetHalt}
        onCancel={() => setConfirmOpen(false)}
      />
    </>
  );
}
