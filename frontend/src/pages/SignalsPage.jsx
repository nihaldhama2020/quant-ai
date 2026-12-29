import { useMemo, useState } from 'react';
import { CheckCircle2, Search, XCircle } from 'lucide-react';
import { extractApiError } from '../api/client';
import { scanSignals, submitPaperOrderFromSignal } from '../api/quantApi';
import ConfirmDialog from '../components/ConfirmDialog';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import LoadingSpinner from '../components/LoadingSpinner';
import PageHeader from '../components/PageHeader';
import SignalCard from '../components/SignalCard';
import { useApp } from '../context/AppContext';
import { usePollingQuery } from '../hooks/usePollingQuery';
import { SIGNAL_FILTER_OPTIONS, SUPPORTED_TIMEFRAMES } from '../utils/constants';
import { formatCurrency } from '../utils/formatters';

export default function SignalsPage() {
  const { settings, refreshTick, triggerGlobalRefresh } = useApp();
  const [timeframe, setTimeframe] = useState(settings.timeframe);
  const [signalFilter, setSignalFilter] = useState('ALL');
  const [search, setSearch] = useState('');
  const [pendingSignal, setPendingSignal] = useState(null);
  const [notionalUsdt, setNotionalUsdt] = useState('50');
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const signalsQuery = usePollingQuery(
    ({ signal }) => scanSignals({ timeframe, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [timeframe, refreshTick] }
  );

  const filtered = useMemo(() => {
    const items = signalsQuery.data?.results || [];
    const q = search.trim().toUpperCase();
    return items.filter((item) => {
      if (signalFilter !== 'ALL' && item.signal !== signalFilter) return false;
      if (q && !item.symbol.toUpperCase().includes(q)) return false;
      return true;
    });
  }, [signalsQuery.data, signalFilter, search]);

  async function handleConfirmSignalOrder() {
    if (!pendingSignal) return;
    const amount = Number(notionalUsdt);
    if (!Number.isFinite(amount) || amount <= 0) {
      setFeedback({ type: 'error', message: 'Enter a valid positive USDT notional amount.' });
      setPendingSignal(null);
      return;
    }
    setSubmitting(true);
    setFeedback(null);
    try {
      const res = await submitPaperOrderFromSignal(pendingSignal.symbol, {
        timeframe,
        notional_usdt: amount,
        price_source: settings.priceSource,
        close_on_non_long: false,
      });
      setFeedback({
        type: res.executed ? 'success' : 'info',
        message: `${res.symbol}: ${res.action} — ${res.reason}`,
      });
      triggerGlobalRefresh();
    } catch (err) {
      const parsed = extractApiError(err);
      setFeedback({
        type: 'error',
        message: `${parsed.code}: ${parsed.message}${parsed.orderId ? ` (order #${parsed.orderId})` : ''}`,
      });
    } finally {
      setSubmitting(false);
      setPendingSignal(null);
    }
  }

  return (
    <>
      <PageHeader
        title="Trading Signals"
        subtitle="Rule-based scanner from completed SQLite candles — execution is strictly manual-trigger only"
        actions={
          <div className="toolbar">
            <div className="filter-input-wrap">
              <Search size={13} />
              <input
                className="input input-sm"
                placeholder="Search symbol…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                aria-label="Search signals"
              />
            </div>
            <select
              className="select select-sm"
              aria-label="Filter by signal status"
              value={signalFilter}
              onChange={(e) => setSignalFilter(e.target.value)}
            >
              {SIGNAL_FILTER_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>{opt}</option>
              ))}
            </select>
            <select
              className="select select-sm mono"
              aria-label="Signal timeframe"
              value={timeframe}
              onChange={(e) => setTimeframe(e.target.value)}
            >
              {SUPPORTED_TIMEFRAMES.map((tf) => (
                <option key={tf} value={tf}>{tf}</option>
              ))}
            </select>
          </div>
        }
      />

      {feedback && (
        <div className={`alert ${feedback.type === 'success' ? 'alert-success' : feedback.type === 'error' ? 'alert-error' : 'alert-info'}`}>
          {feedback.type === 'success' ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
          <span>{feedback.message}</span>
        </div>
      )}

      {signalsQuery.loading && !signalsQuery.data ? (
        <div className="card"><LoadingSpinner label="Scanning signals across tracked pairs…" /></div>
      ) : signalsQuery.error ? (
        <div className="card">
          <ErrorState
            message={signalsQuery.error.message}
            code={signalsQuery.error.code}
            onRetry={signalsQuery.refetch}
          />
        </div>
      ) : filtered.length === 0 ? (
        <div className="card">
          <EmptyState
            title="No matching signals"
            description="Adjust your symbol search or signal filter."
          />
        </div>
      ) : (
        <div className="signal-grid">
          {filtered.map((sig) => (
            <SignalCard
              key={sig.symbol}
              signal={sig}
              timeframe={timeframe}
              onExecuteManual={setPendingSignal}
            />
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(pendingSignal)}
        title="Confirm Manual Signal Paper BUY"
        description={
          <div>
            <p style={{ margin: '0 0 10px' }}>
              Trigger a simulated BUY order from the current <strong>LONG</strong> signal for{' '}
              <span className="mono">{pendingSignal?.symbol}</span>.
            </p>
            <label className="form-label" htmlFor="signal-notional-input">
              Order Notional (USDT)
            </label>
            <input
              id="signal-notional-input"
              className="input mono"
              style={{ width: '100%', marginTop: 4 }}
              type="number"
              min="1"
              step="1"
              value={notionalUsdt}
              onChange={(e) => setNotionalUsdt(e.target.value)}
            />
          </div>
        }
        details={
          pendingSignal
            ? [
                { label: 'Symbol', value: pendingSignal.symbol },
                { label: 'Signal', value: pendingSignal.signal },
                { label: 'Timeframe', value: timeframe },
                { label: 'Notional', value: formatCurrency(Number(notionalUsdt || 0)) },
                { label: 'Price Source', value: settings.priceSource },
              ]
            : []
        }
        confirmLabel="Execute Simulated BUY"
        variant="buy"
        busy={submitting}
        onConfirm={handleConfirmSignalOrder}
        onCancel={() => setPendingSignal(null)}
      />
    </>
  );
}
