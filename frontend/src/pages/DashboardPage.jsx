import { useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BookOpen,
  DollarSign,
  ShieldAlert,
  Sparkles,
  TrendingUp,
  Wallet,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  getAgentAnalysis,
  getAgentStatus,
  getDashboardSummary,
  getHistoricalData,
  getPaperEquityCurve,
  getPaperOrders,
  getPaperTrades,
} from '../api/quantApi';
import AllocationChart from '../components/AllocationChart';
import CandlestickChart from '../components/CandlestickChart';
import EmptyState from '../components/EmptyState';
import EquityChart from '../components/EquityChart';
import ErrorState from '../components/ErrorState';
import InfoTooltip from '../components/InfoTooltip';
import LoadingSpinner from '../components/LoadingSpinner';
import MarketOverview from '../components/MarketOverview';
import OrderTable from '../components/OrderTable';
import PageHeader from '../components/PageHeader';
import SimpleDetailsToggle from '../components/SimpleDetailsToggle';
import StatCard from '../components/StatCard';
import StatusBadge from '../components/StatusBadge';
import TradeTable from '../components/TradeTable';
import TrendBadge from '../components/TrendBadge';
import { useApp } from '../context/AppContext';
import { usePollingQuery } from '../hooks/usePollingQuery';
import { ALLOWED_SYMBOLS } from '../utils/constants';
import {
  formatCurrency,
  formatPercent,
  formatPrice,
  formatSignedCurrency,
  formatTimestamp,
  pnlClass,
  signalTone,
} from '../utils/formatters';
import {
  buildPlainMarketSummary,
  classifySimpleTrend,
  getCoinInfo,
  summarizeMarketDirection,
  TERM_GLOSSARY,
  translateVolatility,
} from '../utils/plainLanguage';

export default function DashboardPage() {
  const { settings, refreshTick, isSimpleMode, lastUpdatedAt, connectionState } = useApp();
  const [chartSymbol, setChartSymbol] = useState('BTC/USDT');

  const interval = settings.refreshIntervalMs;
  const tf = settings.timeframe;
  const ps = settings.priceSource;

  const summaryQuery = usePollingQuery(
    ({ signal }) => getDashboardSummary({ timeframe: tf, priceSource: ps, signal }),
    { intervalMs: interval, deps: [tf, ps, refreshTick] }
  );

  const btcAnalysisQuery = usePollingQuery(
    ({ signal }) => getAgentAnalysis({ symbol: 'BTC/USDT', timeframe: '1h', signal }),
    { intervalMs: interval, deps: [refreshTick] }
  );

  const agentStatusQuery = usePollingQuery(
    ({ signal }) => getAgentStatus({ signal }),
    { intervalMs: interval, deps: [refreshTick] }
  );

  // Advanced-only queries stay lazy so Simple Mode remains fast and lightweight.
  const equityQuery = usePollingQuery(
    ({ signal }) => getPaperEquityCurve({ limit: 120, signal }),
    { intervalMs: interval, enabled: !isSimpleMode, deps: [refreshTick, isSimpleMode] }
  );

  const ordersQuery = usePollingQuery(
    ({ signal }) => getPaperOrders({ limit: 5, signal }),
    { intervalMs: interval, enabled: !isSimpleMode, deps: [refreshTick, isSimpleMode] }
  );

  const tradesQuery = usePollingQuery(
    ({ signal }) => getPaperTrades({ limit: 5, signal }),
    { intervalMs: interval, enabled: !isSimpleMode, deps: [refreshTick, isSimpleMode] }
  );

  const candleQuery = usePollingQuery(
    ({ signal }) => getHistoricalData(chartSymbol, { timeframe: tf, limit: 80, signal }),
    { intervalMs: interval, enabled: !isSimpleMode, deps: [chartSymbol, tf, refreshTick, isSimpleMode] }
  );

  const sections = summaryQuery.data?.sections || {};
  const portfolioSec = sections.portfolio;
  const positionsSec = sections.positions;
  const riskSec = sections.risk_status;
  const marketsSec = sections.markets;
  const signalsSec = sections.signals;

  const portfolio = portfolioSec?.status === 'ok' ? portfolioSec.data : null;
  const positions = positionsSec?.status === 'ok' ? positionsSec.data : null;
  const risk = riskSec?.status === 'ok' ? riskSec.data : null;
  const markets = marketsSec?.status === 'ok' ? marketsSec.data : null;
  const signals = signalsSec?.status === 'ok' ? signalsSec.data : null;

  const perfPct =
    portfolio && portfolio.initial_capital > 0
      ? ((portfolio.total_equity - portfolio.initial_capital) / portfolio.initial_capital) * 100
      : null;

  if (summaryQuery.loading && !summaryQuery.data) {
    return (
      <>
        <PageHeader title="Home" subtitle="Loading market overview and your simulated portfolio" />
        <div className="card"><LoadingSpinner label="Connecting to your local QUANT AI gateway…" /></div>
      </>
    );
  }

  if (summaryQuery.error && !summaryQuery.data) {
    return (
      <>
        <PageHeader title="Home" subtitle="Cryptocurrency overview and simulated paper portfolio" />
        <div className="card">
          <ErrorState
            title="Unable to load market data right now"
            message={summaryQuery.error.message}
            code={summaryQuery.error.code}
            onRetry={summaryQuery.refetch}
          />
        </div>
      </>
    );
  }

  /* =====================================================================
     SIMPLE MODE (DEFAULT) — Answers the 5 core beginner questions clearly
     ===================================================================== */
  if (isSimpleMode) {
    const dir = summarizeMarketDirection(markets);
    const btcTicker = markets?.['BTC/USDT'];
    const ethTicker = markets?.['ETH/USDT'];
    const btcAnalysis = btcAnalysisQuery.data?.symbols?.['BTC/USDT'];
    const volInfo = translateVolatility(btcAnalysis?.indicators?.atr_pct);
    const aiSummaryText = buildPlainMarketSummary({ markets, btcAnalysis });
    const latestRun = agentStatusQuery.data?.latest_run;
    const bestStrat = agentStatusQuery.data?.memory_summary?.best_strategy;

    return (
      <>
        <section className="home-hero">
          <div>
            <h1 className="home-hero-title">Home</h1>
            <p className="home-hero-sub">
              A simple snapshot of what the cryptocurrency market is doing right now,
              what the AI sees in the data, and how your simulated portfolio is performing.
            </p>
            <div className="quick-actions-row">
              <Link to="/markets" className="btn btn-primary">
                Explore Markets <ArrowRight size={15} />
              </Link>
              <Link to="/ai-insights" className="btn">
                <Sparkles size={15} /> Ask AI Insights
              </Link>
              <Link to="/learn" className="btn">
                <BookOpen size={15} /> Learn Basics
              </Link>
            </div>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 6 }}>
            <StatusBadge label={`Data: ${connectionState.label}`} tone={connectionState.tone} dot />
            <span className="card-meta">
              Last updated: {lastUpdatedAt ? formatTimestamp(lastUpdatedAt) : 'Checking…'}
            </span>
          </div>
        </section>

        {/* SECTION 1: MARKET OVERVIEW */}
        <section className="home-overview-grid" aria-label="Market overview">
          <div className="simple-card">
            <div className="simple-card-label">
              <span>Market Direction</span>
              <InfoTooltip
                title="Market Direction"
                text="Summarizes whether the 5 tracked coins are generally moving up, down, or sideways over the last 24 hours."
              />
            </div>
            <div style={{ marginTop: 2 }}>
              <TrendBadge direction={dir.key} label={dir.label} />
            </div>
            <div className="simple-card-note">
              {dir.total > 0
                ? `${dir.upCount} up · ${dir.downCount} down (24h average ${dir.avgChange > 0 ? '+' : ''}${dir.avgChange.toFixed(2)}%)`
                : 'Live 24h data unavailable'}
            </div>
          </div>

          <div className="simple-card">
            <div className="simple-card-label">
              <span>Market Volatility</span>
              <InfoTooltip title={TERM_GLOSSARY.atr.term} text={TERM_GLOSSARY.atr.short} />
            </div>
            <div className="simple-card-value">{volInfo.label}</div>
            <div className="simple-card-note">{volInfo.explanation}</div>
          </div>

          <div className="simple-card">
            <div className="simple-card-label">
              <span>Bitcoin (BTC)</span>
              {btcTicker && (
                <TrendBadge
                  direction={classifySimpleTrend(btcTicker.change_percent).key}
                  label={formatPercent(btcTicker.change_percent, 2, true)}
                />
              )}
            </div>
            <div className="simple-card-value mono">
              {btcTicker ? `$${formatPrice(btcTicker.last_price)}` : 'Unavailable'}
            </div>
            <div className="simple-card-note">
              {btcTicker ? classifySimpleTrend(btcTicker.change_percent).plain : 'Ticker unavailable'}
            </div>
          </div>

          <div className="simple-card">
            <div className="simple-card-label">
              <span>Ethereum (ETH)</span>
              {ethTicker && (
                <TrendBadge
                  direction={classifySimpleTrend(ethTicker.change_percent).key}
                  label={formatPercent(ethTicker.change_percent, 2, true)}
                />
              )}
            </div>
            <div className="simple-card-value mono">
              {ethTicker ? `$${formatPrice(ethTicker.last_price)}` : 'Unavailable'}
            </div>
            <div className="simple-card-note">
              {ethTicker ? classifySimpleTrend(ethTicker.change_percent).plain : 'Ticker unavailable'}
            </div>
          </div>
        </section>

        {/* SECTION 2: AI MARKET SUMMARY */}
        <section className="ai-summary-card" aria-label="AI market summary">
          <div className="ai-summary-header">
            <h2 className="card-title" style={{ fontSize: 16 }}>
              <Sparkles size={17} className="text-accent" />
              AI Market Summary
            </h2>
            <StatusBadge label="Deterministic · Real Data" tone="accent" />
          </div>
          {aiSummaryText ? (
            <p className="ai-summary-text">{aiSummaryText}</p>
          ) : (
            <p className="ai-summary-text text-secondary">
              Market summary is temporarily unavailable because live price and analysis data could not be loaded.
              No values have been fabricated.
            </p>
          )}
          <div className="card-meta" style={{ marginTop: 10 }}>
            This summary describes current observed data only. It is not a price prediction or financial advice.{' '}
            <Link to="/ai-insights" className="text-accent" style={{ textDecoration: 'underline' }}>
              Ask follow-up questions →
            </Link>
          </div>
        </section>

        {/* SECTIONS 3 & 4: WATCHLIST + PAPER PORTFOLIO */}
        <div className="grid-asymmetric">
          <div className="card">
            <div className="card-header">
              <h2 className="card-title">Market Watchlist</h2>
              <Link to="/markets" className="card-meta text-accent">View charts →</Link>
            </div>
            <div className="card-body card-body-flush">
              {!markets ? (
                <ErrorState
                  title="Watchlist unavailable"
                  message={marketsSec?.error_detail || 'Market tickers could not be loaded.'}
                  code={marketsSec?.error_code}
                />
              ) : (
                <div className="watchlist-simple">
                  {ALLOWED_SYMBOLS.map((sym) => {
                    const m = markets[sym];
                    const info = getCoinInfo(sym);
                    const trend = classifySimpleTrend(m?.change_percent);
                    return (
                      <Link key={sym} to={`/markets?symbol=${encodeURIComponent(sym)}`} className="watchlist-row">
                        <div>
                          <span className="coin-name">{info.name}</span>
                          <span className="coin-ticker">{info.ticker}</span>
                        </div>
                        <div className="mono" style={{ fontWeight: 600 }}>
                          {m ? `$${formatPrice(m.last_price)}` : 'Unavailable'}
                        </div>
                        <div className={`mono watchlist-hide-sm ${pnlClass(m?.change_percent)}`}>
                          {m ? formatPercent(m.change_percent, 2, true) : '—'}
                        </div>
                        <TrendBadge direction={trend.key} label={trend.label} />
                      </Link>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h2 className="card-title">My Paper Portfolio</h2>
              <StatusBadge label="Virtual Money" tone="warning" />
            </div>
            <div className="card-body">
              {!portfolio ? (
                <div className="alert alert-warning" style={{ marginBottom: 0 }}>
                  <AlertTriangle size={16} />
                  <span>
                    Portfolio section unavailable ({portfolioSec?.error_code || 'UNKNOWN'}):{' '}
                    {portfolioSec?.error_detail || 'Values are not fabricated as zero.'}
                  </span>
                </div>
              ) : (
                <div className="kv-list">
                  <div className="kv-row">
                    <span className="text-secondary">Current Value</span>
                    <strong className="mono" style={{ fontSize: 17 }}>
                      {formatCurrency(portfolio.total_equity)}
                    </strong>
                  </div>
                  <div className="kv-row">
                    <span className="text-secondary">Available Simulated Balance</span>
                    <span className="mono">{formatCurrency(portfolio.cash_balance)}</span>
                  </div>
                  <div className="kv-row">
                    <span className="text-secondary">Total Profit / Loss</span>
                    <span className={`mono ${pnlClass(perfPct)}`}>
                      {formatSignedCurrency(portfolio.total_equity - portfolio.initial_capital)}{' '}
                      ({formatPercent(perfPct, 2, true)})
                    </span>
                  </div>
                  <div className="kv-row">
                    <span className="text-secondary">Open Positions</span>
                    <span className="mono">{portfolio.open_positions_count}</span>
                  </div>
                </div>
              )}
              <div className="quick-actions-row">
                <Link to="/portfolio" className="btn btn-primary btn-sm">
                  Open My Portfolio <ArrowRight size={14} />
                </Link>
                <Link to="/learn" className="btn btn-sm">
                  What is Paper Trading?
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* SECTION 5: RECENT INSIGHTS */}
        <div className="grid-2">
          <div className="card">
            <div className="card-header">
              <h2 className="card-title"><Sparkles size={15} className="text-accent" /> Latest Research Insight</h2>
              <Link to="/ai-insights" className="card-meta text-accent">Open AI Insights →</Link>
            </div>
            <div className="card-body">
              {latestRun ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                  <div style={{ fontWeight: 600 }}>
                    {latestRun.total_experiments} historical strategy tests completed
                  </div>
                  <p className="text-secondary" style={{ margin: 0, fontSize: 13.5 }}>
                    {latestRun.validated_count > 0
                      ? `${latestRun.validated_count} strategy passed all safety checks for paper-trading monitoring.`
                      : 'No strategy has passed all strict out-of-sample safety checks yet. Backtest candidates are still being researched.'}
                  </p>
                  {bestStrat && (
                    <div className="card-meta">
                      Top researched candidate (historical test): <strong>{bestStrat.strategy_name}</strong> ({bestStrat.timeframe}) — {bestStrat.acceptance_status}.
                    </div>
                  )}
                </div>
              ) : (
                <EmptyState
                  title="No research runs yet"
                  description="Visit AI Insights to ask questions or explore strategy research."
                />
              )}
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h2 className="card-title"><Activity size={15} className="text-accent" /> Recent Market Signals</h2>
              <Link to="/markets" className="card-meta text-accent">Open Markets →</Link>
            </div>
            <div className="card-body">
              {!signals ? (
                <ErrorState title="Signals unavailable" message={signalsSec?.error_detail || 'Signal feed unavailable'} />
              ) : (
                <div className="kv-list">
                  {(signals.results || []).slice(0, 5).map((s) => {
                    const info = getCoinInfo(s.symbol);
                    const label =
                      s.signal === 'LONG'
                        ? 'Positive Setup'
                        : s.signal === 'SHORT'
                          ? 'Cautious / Weak'
                          : s.signal === 'NEUTRAL'
                            ? 'No Strong Signal'
                            : 'Not Enough Data';
                    return (
                      <div className="kv-row" key={s.symbol}>
                        <span><strong>{info.name}</strong> <span className="card-meta">{info.ticker}</span></span>
                        <StatusBadge label={label} tone={signalTone(s.signal)} />
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>

        <SimpleDetailsToggle label="Technical details (for curious learners & pros)">
          <div className="card-meta">
            Data mode: HTTP polling (not WebSocket streaming). Pricing source:{' '}
            <code>{ps === 'ticker' ? 'Live public ticker' : 'Latest completed SQLite candle'}</code>.
            Default paper capital: 500 USDT. Switch to <strong>Advanced Mode</strong> in the top bar
            for raw RSI/MACD/EMA tables, Walk-Forward audits, and strategy optimization controls.
          </div>
        </SimpleDetailsToggle>
      </>
    );
  }

  /* =====================================================================
     ADVANCED MODE — Full quantitative terminal preserved identically
     ===================================================================== */
  return (
    <>
      <PageHeader
        title="Dashboard"
        subtitle={`Orchestrated overview · ${tf} · Pricing: ${ps === 'ticker' ? 'Live public ticker' : 'Latest completed candle'}`}
        actions={
          <StatusBadge
            label={summaryQuery.data?.status === 'ok' ? 'All Sections OK' : `Degraded (${summaryQuery.data?.failed_sections ?? '?'} failed)`}
            tone={summaryQuery.data?.status === 'ok' ? 'positive' : 'warning'}
            dot
          />
        }
      />

      {risk && (risk.trading_halted || risk.daily_loss_halted) && (
        <div className="alert alert-error">
          <ShieldAlert size={16} style={{ flexShrink: 0, marginTop: 1 }} />
          <div>
            <strong>Trading Halted:</strong>{' '}
            {risk.trading_halted
              ? risk.halt_reason || 'Maximum drawdown halt active. New BUY orders are blocked.'
              : 'Daily loss limit reached for current UTC date. New BUY orders are blocked.'}{' '}
            <Link to="/risk" className="text-accent" style={{ textDecoration: 'underline' }}>
              Review Risk Management
            </Link>
          </div>
        </div>
      )}

      {/* Portfolio KPI Row */}
      {portfolio ? (
        <div className="grid-kpi">
          <StatCard
            label="Total Equity"
            value={formatCurrency(portfolio.total_equity)}
            sub={
              <span>
                Initial: <span className="mono">{formatCurrency(portfolio.initial_capital)}</span>
                {' · '}
                <span className={`mono ${pnlClass(perfPct)}`}>{formatPercent(perfPct, 2, true)}</span>
              </span>
            }
            icon={Wallet}
          />
          <StatCard
            label="Available Cash"
            value={formatCurrency(portfolio.cash_balance)}
            sub={
              <span>
                Invested: <span className="mono">{formatCurrency(portfolio.positions_value)}</span>
              </span>
            }
            icon={DollarSign}
          />
          <StatCard
            label="Unrealized / Realized P&L"
            value={formatSignedCurrency(portfolio.unrealized_pnl)}
            valueClass={pnlClass(portfolio.unrealized_pnl)}
            sub={
              <span>
                Realized:{' '}
                <span className={`mono ${pnlClass(portfolio.realized_pnl)}`}>
                  {formatSignedCurrency(portfolio.realized_pnl)}
                </span>
              </span>
            }
            icon={TrendingUp}
          />
          <StatCard
            label="Fees Paid & Drawdown"
            value={formatCurrency(portfolio.total_fees_paid, 4)}
            sub={
              <span>
                DD: <span className="mono">{formatPercent(portfolio.drawdown_percent, 2)}</span>
                {' · '}Daily: <span className="mono">{formatPercent(portfolio.daily_loss_percent, 2)}</span>
              </span>
            }
            icon={ShieldAlert}
          />
        </div>
      ) : (
        <div className="alert alert-warning">
          <AlertTriangle size={16} />
          <span>
            Portfolio section unavailable ({portfolioSec?.error_code || 'UNKNOWN'}):{' '}
            {portfolioSec?.error_detail || 'No portfolio data returned. Values are not fabricated as zero.'}
          </span>
        </div>
      )}

      {/* Equity Curve + Allocation */}
      <div className="grid-asymmetric">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Portfolio Equity Curve</h2>
            <span className="card-meta">Simulated USDT equity snapshots</span>
          </div>
          <div className="card-body">
            {equityQuery.loading && !equityQuery.data ? (
              <LoadingSpinner label="Loading equity curve…" />
            ) : equityQuery.error ? (
              <ErrorState message={equityQuery.error.message} code={equityQuery.error.code} onRetry={equityQuery.refetch} />
            ) : (
              <EquityChart snapshots={equityQuery.data || []} height={260} />
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Asset Allocation</h2>
            <span className="card-meta">
              {portfolio ? `${portfolio.open_positions_count} open` : 'Unavailable'}
            </span>
          </div>
          <div className="card-body">
            {portfolio ? (
              <AllocationChart portfolio={portfolio} positions={positions || []} height={190} />
            ) : (
              <ErrorState
                title="Allocation unavailable"
                message={portfolioSec?.error_detail || 'Portfolio data unavailable'}
                code={portfolioSec?.error_code}
              />
            )}
          </div>
        </div>
      </div>

      {/* Market Price Chart + Market Overview */}
      <div className="grid-asymmetric">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Market Price Chart — {chartSymbol}</h2>
            <select
              className="select select-sm mono"
              aria-label="Dashboard chart symbol"
              value={chartSymbol}
              onChange={(e) => setChartSymbol(e.target.value)}
            >
              {ALLOWED_SYMBOLS.map((sym) => (
                <option key={sym} value={sym}>{sym}</option>
              ))}
            </select>
          </div>
          <div className="card-body">
            {candleQuery.loading && !candleQuery.data ? (
              <LoadingSpinner label="Loading OHLCV candles…" />
            ) : candleQuery.error ? (
              <ErrorState message={candleQuery.error.message} code={candleQuery.error.code} onRetry={candleQuery.refetch} />
            ) : (
              <CandlestickChart candles={candleQuery.data?.candles || []} height={280} />
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Market Overview</h2>
            <Link to="/markets" className="card-meta text-accent">View all →</Link>
          </div>
          <div className="card-body card-body-flush">
            {markets ? (
              <MarketOverview markets={markets} selectedSymbol={chartSymbol} onSelectSymbol={setChartSymbol} />
            ) : (
              <ErrorState title="Markets unavailable" message={marketsSec?.error_detail || 'Ticker feed unavailable'} code={marketsSec?.error_code} />
            )}
          </div>
        </div>
      </div>

      {/* Signals + Risk Snapshot */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title"><Activity size={15} /> Current Signals ({tf})</h2>
            <Link to="/signals" className="card-meta text-accent">Scanner →</Link>
          </div>
          <div className="card-body">
            {!signals ? (
              <ErrorState title="Signals unavailable" message={signalsSec?.error_detail || 'Signal scanner unavailable'} code={signalsSec?.error_code} />
            ) : (signals.results || []).length === 0 ? (
              <EmptyState title="No signals returned" />
            ) : (
              <div className="kv-list">
                {signals.results.map((s) => (
                  <div className="kv-row" key={s.symbol}>
                    <span className="mono" style={{ fontWeight: 600 }}>{s.symbol}</span>
                    <span className="mono text-secondary">{formatPrice(s.price)}</span>
                    <span className="mono text-muted">
                      RSI {s.rsi !== null && s.rsi !== undefined ? Number(s.rsi).toFixed(1) : '—'}
                    </span>
                    <StatusBadge label={s.signal} tone={signalTone(s.signal)} />
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title"><ShieldAlert size={15} /> Risk Snapshot</h2>
            <Link to="/risk" className="card-meta text-accent">Controls →</Link>
          </div>
          <div className="card-body">
            {!risk ? (
              <ErrorState title="Risk status unavailable" message={riskSec?.error_detail || 'Risk status unavailable'} code={riskSec?.error_code} />
            ) : (
              <div className="kv-list">
                <div className="kv-row">
                  <span className="text-secondary">Trading Status</span>
                  <StatusBadge
                    label={risk.trading_halted ? 'HALTED (DD)' : risk.daily_loss_halted ? 'HALTED (Daily)' : 'ACTIVE'}
                    tone={risk.trading_halted || risk.daily_loss_halted ? 'negative' : 'positive'}
                    dot
                  />
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Open Positions</span>
                  <span className="mono">{risk.open_positions_count} / {risk.limits.max_open_positions}</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Total Exposure</span>
                  <span className="mono">
                    {formatPercent(risk.exposure_percent)} / {formatPercent(risk.limits.max_total_exposure_pct, 0)}
                  </span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Daily Loss</span>
                  <span className="mono">
                    {formatPercent(risk.daily_loss_percent)} / {formatPercent(risk.limits.max_daily_loss_pct, 0)}
                  </span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary">Max Drawdown</span>
                  <span className="mono">
                    {formatPercent(risk.drawdown_percent)} / {formatPercent(risk.limits.max_drawdown_pct, 0)}
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Orders + Recent Trades */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Recent Orders</h2>
            <Link to="/orders" className="card-meta text-accent">All orders →</Link>
          </div>
          <div className="card-body card-body-flush">
            {ordersQuery.error ? (
              <ErrorState message={ordersQuery.error.message} code={ordersQuery.error.code} />
            ) : (
              <OrderTable orders={ordersQuery.data || []} compact />
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Recent Trades</h2>
            <Link to="/trades" className="card-meta text-accent">All trades →</Link>
          </div>
          <div className="card-body card-body-flush">
            {tradesQuery.error ? (
              <ErrorState message={tradesQuery.error.message} code={tradesQuery.error.code} />
            ) : (
              <TradeTable trades={tradesQuery.data || []} compact />
            )}
          </div>
        </div>
      </div>
    </>
  );
}
