import { useMemo, useState } from 'react';
import { CheckCircle2, RotateCcw, ShieldAlert, XCircle } from 'lucide-react';
import { extractApiError } from '../api/client';
import {
  getMarkets,
  getPaperEquityCurve,
  getPaperPortfolio,
  getPaperPositions,
  resetPaperPortfolio,
  submitPaperOrder,
} from '../api/quantApi';
import AllocationChart from '../components/AllocationChart';
import ConfirmDialog from '../components/ConfirmDialog';
import EquityChart from '../components/EquityChart';
import ErrorState from '../components/ErrorState';
import InfoTooltip from '../components/InfoTooltip';
import LoadingSpinner from '../components/LoadingSpinner';
import PageHeader from '../components/PageHeader';
import StatCard from '../components/StatCard';
import { getCoinInfo } from '../utils/plainLanguage';
import { useApp } from '../context/AppContext';
import { usePollingQuery } from '../hooks/usePollingQuery';
import { ALLOWED_SYMBOLS, PRICE_SOURCE_OPTIONS } from '../utils/constants';
import {
  formatCurrency,
  formatPercent,
  formatPrice,
  formatSignedCurrency,
  pnlClass,
} from '../utils/formatters';

export default function PortfolioPage() {
  const { settings, refreshTick, triggerGlobalRefresh, isSimpleMode } = useApp();
  const ps = settings.priceSource;

  const portfolioQuery = usePollingQuery(
    ({ signal }) => getPaperPortfolio({ priceSource: ps, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [ps, refreshTick] }
  );
  const positionsQuery = usePollingQuery(
    ({ signal }) => getPaperPositions({ priceSource: ps, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [ps, refreshTick] }
  );
  const equityQuery = usePollingQuery(
    ({ signal }) => getPaperEquityCurve({ limit: 200, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [refreshTick] }
  );
  const marketsQuery = usePollingQuery(
    ({ signal }) => getMarkets({ signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [refreshTick] }
  );

  // Manual order ticket state
  const [symbol, setSymbol] = useState('BTC/USDT');
  const [side, setSide] = useState('BUY');
  const [sizeMode, setSizeMode] = useState('notional');
  const [sizeValue, setSizeValue] = useState('50');
  const [slippageBps, setSlippageBps] = useState('');
  const [stopLoss, setStopLoss] = useState('');
  const [takeProfit, setTakeProfit] = useState('');
  const [priceSource, setPriceSource] = useState(ps);
  const [formError, setFormError] = useState(null);
  const [feedback, setFeedback] = useState(null);
  const [confirmPayload, setConfirmPayload] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  // Reset portfolio confirmation
  const [resetOpen, setResetOpen] = useState(false);
  const [resetCapital, setResetCapital] = useState('500');

  const estimatedPrice = useMemo(() => {
    const tickerPrice = marketsQuery.data?.[symbol]?.last_price;
    if (tickerPrice) return Number(tickerPrice);
    const posPrice = positionsQuery.data?.find((p) => p.symbol === symbol)?.mark_price;
    return posPrice ? Number(posPrice) : null;
  }, [marketsQuery.data, positionsQuery.data, symbol]);

  const estimatedNotional = useMemo(() => {
    const num = Number(sizeValue);
    if (!Number.isFinite(num) || num <= 0) return null;
    if (sizeMode === 'notional') return num;
    return estimatedPrice ? num * estimatedPrice : null;
  }, [sizeMode, sizeValue, estimatedPrice]);

  function handlePrepareOrder(e) {
    e.preventDefault();
    setFormError(null);
    setFeedback(null);

    const amount = Number(sizeValue);
    if (!Number.isFinite(amount) || amount <= 0) {
      setFormError('Enter a valid positive order size.');
      return;
    }

    const payload = {
      symbol,
      side,
      price_source: priceSource,
      source: 'MANUAL',
    };
    if (sizeMode === 'notional') payload.notional_usdt = amount;
    else payload.quantity = amount;

    if (slippageBps.trim() !== '') {
      const slip = Number(slippageBps);
      if (!Number.isFinite(slip) || slip < 0) {
        setFormError('Slippage bps must be a non-negative number.');
        return;
      }
      payload.slippage_bps = slip;
    }
    if (stopLoss.trim() !== '') {
      const sl = Number(stopLoss);
      if (!Number.isFinite(sl) || sl <= 0) {
        setFormError('Stop-loss price must be positive.');
        return;
      }
      payload.stop_loss_price = sl;
    }
    if (takeProfit.trim() !== '') {
      const tp = Number(takeProfit);
      if (!Number.isFinite(tp) || tp <= 0) {
        setFormError('Take-profit price must be positive.');
        return;
      }
      payload.take_profit_price = tp;
    }
    setConfirmPayload(payload);
  }

  async function handleSubmitConfirmedOrder() {
    if (!confirmPayload) return;
    setSubmitting(true);
    setFeedback(null);
    try {
      const res = await submitPaperOrder(confirmPayload);
      setFeedback({
        type: 'success',
        message: `Order #${res.order.id} FILLED — ${res.order.side} ${res.order.symbol} @ ${formatPrice(res.order.execution_price)} (fee: ${formatCurrency(res.order.fee_amount, 4)})`,
      });
      triggerGlobalRefresh();
    } catch (err) {
      const parsed = extractApiError(err);
      setFeedback({
        type: 'error',
        message: `Order rejected [${parsed.code}]: ${parsed.message}${parsed.orderId ? ` (audit order #${parsed.orderId})` : ''}`,
      });
      triggerGlobalRefresh();
    } finally {
      setSubmitting(false);
      setConfirmPayload(null);
    }
  }

  async function handleConfirmReset() {
    const cap = Number(resetCapital);
    if (!Number.isFinite(cap) || cap <= 0) {
      setFeedback({ type: 'error', message: 'Initial capital must be a positive number.' });
      setResetOpen(false);
      return;
    }
    setSubmitting(true);
    setFeedback(null);
    try {
      const res = await resetPaperPortfolio({ confirm: true, initial_capital: cap });
      setFeedback({
        type: 'success',
        message: `Paper portfolio reset to ${formatCurrency(res.initial_capital)}. Historical market candles were preserved.`,
      });
      triggerGlobalRefresh();
    } catch (err) {
      const parsed = extractApiError(err);
      setFeedback({ type: 'error', message: `${parsed.code}: ${parsed.message}` });
    } finally {
      setSubmitting(false);
      setResetOpen(false);
    }
  }

  const p = portfolioQuery.data;
  const perfPct = p && p.initial_capital > 0
    ? ((p.total_equity - p.initial_capital) / p.initial_capital) * 100
    : null;

  return (
    <>
      <PageHeader
        title="Paper Trading"
        subtitle={
          isSimpleMode
            ? 'Your simulated portfolio with virtual money — practice safely with zero real risk'
            : 'Simulated spot LONG portfolio accounting and manual order ticket (no real funds)'
        }
        actions={
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => setResetOpen(true)}
            disabled={!p}
          >
            <RotateCcw size={13} />
            Reset Paper Portfolio
          </button>
        }
      />

      {feedback && (
        <div className={`alert ${feedback.type === 'success' ? 'alert-success' : 'alert-error'}`}>
          {feedback.type === 'success' ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
          <span>{feedback.message}</span>
        </div>
      )}

      {p?.trading_halted && (
        <div className="alert alert-error">
          <ShieldAlert size={16} />
          <span>
            <strong>Drawdown Halt Active:</strong> {p.halt_reason || 'New BUY orders are blocked.'} You may still submit SELL orders to close open risk.
          </span>
        </div>
      )}

      {portfolioQuery.loading && !p ? (
        <div className="card"><LoadingSpinner label="Loading paper portfolio…" /></div>
      ) : portfolioQuery.error && !p ? (
        <div className="card">
          <ErrorState
            message={portfolioQuery.error.message}
            code={portfolioQuery.error.code}
            onRetry={portfolioQuery.refetch}
          />
        </div>
      ) : p ? (
        <>
          <div className="grid-kpi">
            <StatCard
              label="Total Equity"
              value={formatCurrency(p.total_equity)}
              sub={<span className={`mono ${pnlClass(perfPct)}`}>{formatPercent(perfPct, 2, true)} vs initial</span>}
            />
            <StatCard
              label="Cash Balance"
              value={formatCurrency(p.cash_balance)}
              sub={<span>Initial: <span className="mono">{formatCurrency(p.initial_capital)}</span></span>}
            />
            <StatCard
              label="Invested Capital"
              value={formatCurrency(p.positions_value)}
              sub={<span>Exposure: <span className="mono">{formatPercent(p.exposure_percent)}</span></span>}
            />
            <StatCard
              label="Realized / Unrealized P&L"
              value={formatSignedCurrency(p.realized_pnl)}
              valueClass={pnlClass(p.realized_pnl)}
              sub={
                <span>
                  Unrealized:{' '}
                  <span className={`mono ${pnlClass(p.unrealized_pnl)}`}>
                    {formatSignedCurrency(p.unrealized_pnl)}
                  </span>
                </span>
              }
            />
          </div>

          <div className="grid-paper">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div className="card">
                <div className="card-header">
                  <h2 className="card-title">Equity Curve</h2>
                  <span className="card-meta">Fees paid: <span className="mono">{formatCurrency(p.total_fees_paid, 4)}</span></span>
                </div>
                <div className="card-body">
                  <EquityChart snapshots={equityQuery.data || []} height={260} />
                </div>
              </div>

              <div className="card">
                <div className="card-header">
                  <h2 className="card-title">Allocation</h2>
                </div>
                <div className="card-body">
                  <AllocationChart portfolio={p} positions={positionsQuery.data || []} height={210} />
                </div>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h2 className="card-title">Manual Paper Order Ticket</h2>
                <span className="badge badge-warning">Simulated</span>
              </div>
              <form className="card-body form-grid" onSubmit={handlePrepareOrder}>
                <div className="segmented" role="group" aria-label="Order side">
                  <button
                    type="button"
                    className={side === 'BUY' ? 'active-buy' : ''}
                    onClick={() => setSide('BUY')}
                  >
                    BUY (Open / Add)
                  </button>
                  <button
                    type="button"
                    className={side === 'SELL' ? 'active-sell' : ''}
                    onClick={() => setSide('SELL')}
                  >
                    SELL (Close / Trim)
                  </button>
                </div>

                <div className="form-field">
                  <label className="form-label" htmlFor="order-symbol">Symbol</label>
                  <select
                    id="order-symbol"
                    className="select mono"
                    value={symbol}
                    onChange={(e) => setSymbol(e.target.value)}
                  >
                    {ALLOWED_SYMBOLS.map((sym) => (
                      <option key={sym} value={sym}>{sym}</option>
                    ))}
                  </select>
                </div>

                <div className="form-row">
                  <div className="form-field">
                    <label className="form-label" htmlFor="order-size-mode">Size Mode</label>
                    <select
                      id="order-size-mode"
                      className="select"
                      value={sizeMode}
                      onChange={(e) => setSizeMode(e.target.value)}
                    >
                      <option value="notional">Notional (USDT)</option>
                      <option value="quantity">Quantity (Base)</option>
                    </select>
                  </div>
                  <div className="form-field">
                    <label className="form-label" htmlFor="order-size-val">
                      {sizeMode === 'notional' ? 'Amount (USDT)' : 'Quantity'}
                    </label>
                    <input
                      id="order-size-val"
                      className="input mono"
                      type="number"
                      step="any"
                      min="0"
                      value={sizeValue}
                      onChange={(e) => setSizeValue(e.target.value)}
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-field">
                    <label className="form-label" htmlFor="order-price-source">Price Source</label>
                    <select
                      id="order-price-source"
                      className="select"
                      value={priceSource}
                      onChange={(e) => setPriceSource(e.target.value)}
                    >
                      {PRICE_SOURCE_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                  </div>
                  <div className="form-field">
                    <label className="form-label" htmlFor="order-slippage">Slippage (bps, opt.)</label>
                    <input
                      id="order-slippage"
                      className="input mono"
                      type="number"
                      step="0.5"
                      min="0"
                      placeholder="Backend default"
                      value={slippageBps}
                      onChange={(e) => setSlippageBps(e.target.value)}
                    />
                  </div>
                </div>

                {side === 'BUY' && (
                  <div className="form-row">
                    <div className="form-field">
                      <label className="form-label" htmlFor="order-sl">Stop Loss (opt.)</label>
                      <input
                        id="order-sl"
                        className="input mono"
                        type="number"
                        step="any"
                        min="0"
                        placeholder="Price"
                        value={stopLoss}
                        onChange={(e) => setStopLoss(e.target.value)}
                      />
                    </div>
                    <div className="form-field">
                      <label className="form-label" htmlFor="order-tp">Take Profit (opt.)</label>
                      <input
                        id="order-tp"
                        className="input mono"
                        type="number"
                        step="any"
                        min="0"
                        placeholder="Price"
                        value={takeProfit}
                        onChange={(e) => setTakeProfit(e.target.value)}
                      />
                    </div>
                  </div>
                )}

                <div className="modal-kv">
                  <div className="modal-kv-row">
                    <span className="text-secondary">Ref. Market Price</span>
                    <span className="mono">{estimatedPrice ? formatPrice(estimatedPrice) : '—'}</span>
                  </div>
                  <div className="modal-kv-row">
                    <span className="text-secondary">Est. Notional</span>
                    <span className="mono">{estimatedNotional ? formatCurrency(estimatedNotional) : '—'}</span>
                  </div>
                  <div className="modal-kv-row">
                    <span className="text-secondary" style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                      Est. Fee (~0.1%) <InfoTooltip title="Simulated Trading Fee" text="A small simulated fee (0.1% per side) is subtracted to keep practice realistic." />
                    </span>
                    <span className="mono">{estimatedNotional ? formatCurrency(estimatedNotional * 0.001, 4) : '—'}</span>
                  </div>
                  <div className="modal-kv-row">
                    <span className="text-secondary">Min Order Limit</span>
                    <span className="mono">{formatCurrency(p.limits.min_order_usdt)}</span>
                  </div>
                </div>
                {isSimpleMode && (
                  <div className="card-meta">
                    {side === 'BUY'
                      ? `Buying uses virtual USDT to simulate owning ${getCoinInfo(symbol).name}. No real money is used.`
                      : `Selling closes part or all of your simulated ${getCoinInfo(symbol).name} position back into virtual USDT.`}
                  </div>
                )}

                {formError && <div className="alert alert-error" style={{ marginBottom: 0 }}>{formError}</div>}

                <button
                  type="submit"
                  className={side === 'BUY' ? 'btn btn-buy' : 'btn btn-sell'}
                  disabled={submitting}
                >
                  Review Simulated {side} Order
                </button>
                <div className="text-muted" style={{ fontSize: 11 }}>
                  Orders never auto-retry and always require confirmation before calling the Java gateway.
                </div>
              </form>
            </div>
          </div>
        </>
      ) : null}

      <ConfirmDialog
        open={Boolean(confirmPayload)}
        title={`Confirm Simulated ${confirmPayload?.side ?? ''} Order`}
        description={
          confirmPayload
            ? `You're about to simulate ${confirmPayload.side === 'BUY' ? 'buying' : 'selling'} ${getCoinInfo(confirmPayload.symbol).ticker} worth ${
                confirmPayload.notional_usdt !== undefined
                  ? `${confirmPayload.notional_usdt} USDT`
                  : estimatedNotional
                    ? formatCurrency(estimatedNotional)
                    : `${confirmPayload.quantity} units`
              }. This is a paper trade. No real money will be used.`
            : 'Review the simulated order parameters before sending to the Java API gateway.'
        }
        details={
          confirmPayload
            ? [
                { label: 'Symbol', value: confirmPayload.symbol },
                { label: 'Side', value: confirmPayload.side },
                {
                  label: confirmPayload.notional_usdt !== undefined ? 'Notional' : 'Quantity',
                  value:
                    confirmPayload.notional_usdt !== undefined
                      ? formatCurrency(confirmPayload.notional_usdt)
                      : String(confirmPayload.quantity),
                },
                { label: 'Est. Notional', value: estimatedNotional ? formatCurrency(estimatedNotional) : '—' },
                { label: 'Price Source', value: confirmPayload.price_source },
                ...(confirmPayload.slippage_bps !== undefined
                  ? [{ label: 'Slippage', value: `${confirmPayload.slippage_bps} bps` }]
                  : []),
              ]
            : []
        }
        confirmLabel={`Submit ${confirmPayload?.side ?? ''} Order`}
        variant={confirmPayload?.side === 'BUY' ? 'buy' : 'sell'}
        busy={submitting}
        onConfirm={handleSubmitConfirmedOrder}
        onCancel={() => setConfirmPayload(null)}
      />

      <ConfirmDialog
        open={resetOpen}
        title="Reset Paper Portfolio"
        description={
          <div>
            <p style={{ margin: '0 0 10px' }}>
              This deletes all simulated paper orders, trades, positions, and equity snapshots. Historical{' '}
              <span className="mono">market_candles</span> and CSV baselines are preserved untouched.
            </p>
            <label className="form-label" htmlFor="reset-capital">New Initial Capital (USDT)</label>
            <input
              id="reset-capital"
              className="input mono"
              style={{ width: '100%', marginTop: 4 }}
              type="number"
              min="1"
              step="1"
              value={resetCapital}
              onChange={(e) => setResetCapital(e.target.value)}
            />
          </div>
        }
        details={[{ label: 'New Initial Capital', value: formatCurrency(Number(resetCapital || 0)) }]}
        confirmLabel="Confirm Reset"
        variant="danger"
        busy={submitting}
        onConfirm={handleConfirmReset}
        onCancel={() => setResetOpen(false)}
      />
    </>
  );
}
