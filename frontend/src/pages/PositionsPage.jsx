import { useState } from 'react';
import { CheckCircle2, XCircle } from 'lucide-react';
import { extractApiError } from '../api/client';
import { closePaperPosition, getPaperPositions } from '../api/quantApi';
import ConfirmDialog from '../components/ConfirmDialog';
import ErrorState from '../components/ErrorState';
import LoadingSpinner from '../components/LoadingSpinner';
import PageHeader from '../components/PageHeader';
import PositionTable from '../components/PositionTable';
import { useApp } from '../context/AppContext';
import { usePollingQuery } from '../hooks/usePollingQuery';
import {
  formatCurrency,
  formatPrice,
  formatQuantity,
  formatSignedCurrency,
} from '../utils/formatters';

export default function PositionsPage() {
  const { settings, refreshTick, triggerGlobalRefresh } = useApp();
  const [closingTarget, setClosingTarget] = useState(null);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const positionsQuery = usePollingQuery(
    ({ signal }) => getPaperPositions({ priceSource: settings.priceSource, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [settings.priceSource, refreshTick] }
  );

  async function handleConfirmClose() {
    if (!closingTarget) return;
    setBusy(true);
    setFeedback(null);
    try {
      const res = await closePaperPosition(closingTarget.symbol, {
        price_source: settings.priceSource,
        exit_reason: 'MANUAL',
      });
      setFeedback({
        type: 'success',
        message: `Closed ${closingTarget.symbol} — net realized P&L: ${formatSignedCurrency(res.trade?.net_pnl)}`,
      });
      triggerGlobalRefresh();
    } catch (err) {
      const parsed = extractApiError(err);
      setFeedback({
        type: 'error',
        message: `Close failed [${parsed.code}]: ${parsed.message}`,
      });
    } finally {
      setBusy(false);
      setClosingTarget(null);
    }
  }

  return (
    <>
      <PageHeader
        title="Positions"
        subtitle="Open simulated LONG positions with mark-to-market P&L and manual close action"
      />

      {feedback && (
        <div className={`alert ${feedback.type === 'success' ? 'alert-success' : 'alert-error'}`}>
          {feedback.type === 'success' ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
          <span>{feedback.message}</span>
        </div>
      )}

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Open Positions</h2>
          <span className="card-meta">
            Price source: <span className="mono">{settings.priceSource}</span>
          </span>
        </div>
        <div className="card-body card-body-flush">
          {positionsQuery.loading && !positionsQuery.data ? (
            <LoadingSpinner label="Loading open positions…" />
          ) : positionsQuery.error ? (
            <ErrorState
              message={positionsQuery.error.message}
              code={positionsQuery.error.code}
              onRetry={positionsQuery.refetch}
            />
          ) : (
            <PositionTable
              positions={positionsQuery.data || []}
              onClosePosition={setClosingTarget}
            />
          )}
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(closingTarget)}
        title="Confirm Simulated Position Close"
        description="Close 100% of this open paper-trading position via the Java gateway. Closing remains allowed even if trading is halted."
        details={
          closingTarget
            ? [
                { label: 'Symbol', value: closingTarget.symbol },
                { label: 'Quantity', value: formatQuantity(closingTarget.quantity) },
                { label: 'Mark Price', value: formatPrice(closingTarget.mark_price) },
                { label: 'Market Value', value: formatCurrency(closingTarget.market_value) },
                { label: 'Est. Unrealized P&L', value: formatSignedCurrency(closingTarget.unrealized_pnl) },
              ]
            : []
        }
        confirmLabel="Close Position"
        variant="sell"
        busy={busy}
        onConfirm={handleConfirmClose}
        onCancel={() => setClosingTarget(null)}
      />
    </>
  );
}
