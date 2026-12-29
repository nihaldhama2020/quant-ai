import { useEffect, useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { getHistoricalData, getIndicators, getMarkets } from '../api/quantApi';
import CandlestickChart from '../components/CandlestickChart';
import DataTable from '../components/DataTable';
import ErrorState from '../components/ErrorState';
import IndicatorPanel from '../components/IndicatorPanel';
import InfoTooltip from '../components/InfoTooltip';
import LoadingSpinner from '../components/LoadingSpinner';
import MarketOverview from '../components/MarketOverview';
import PageHeader from '../components/PageHeader';
import SimpleDetailsToggle from '../components/SimpleDetailsToggle';
import StatusBadge from '../components/StatusBadge';
import TrendBadge from '../components/TrendBadge';
import { useApp } from '../context/AppContext';
import { usePollingQuery } from '../hooks/usePollingQuery';
import { ALLOWED_SYMBOLS, SUPPORTED_TIMEFRAMES } from '../utils/constants';
import {
  formatCompactVolume,
  formatPercent,
  formatPrice,
  formatTimestamp,
  pnlClass,
} from '../utils/formatters';
import {
  classifySimpleTrend,
  getCoinInfo,
  TERM_GLOSSARY,
  translateEmaRelation,
  translateMacd,
  translateRsi,
  translateVolatility,
} from '../utils/plainLanguage';

export default function MarketsPage() {
  const { settings, refreshTick, freshness, isSimpleMode } = useApp();
  const [searchParams] = useSearchParams();
  const initialSymbol = searchParams.get('symbol');
  const [selectedSymbol, setSelectedSymbol] = useState(
    ALLOWED_SYMBOLS.includes(initialSymbol) ? initialSymbol : 'BTC/USDT'
  );
  const [timeframe, setTimeframe] = useState(settings.timeframe);
  const [search, setSearch] = useState('');

  useEffect(() => {
    const param = searchParams.get('symbol');
    if (param && ALLOWED_SYMBOLS.includes(param)) {
      setSelectedSymbol(param);
    }
  }, [searchParams]);

  const marketsQuery = usePollingQuery(
    ({ signal }) => getMarkets({ signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [refreshTick] }
  );

  const candlesQuery = usePollingQuery(
    ({ signal }) => getHistoricalData(selectedSymbol, { timeframe, limit: 180, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [selectedSymbol, timeframe, refreshTick] }
  );

  const indicatorsQuery = usePollingQuery(
    ({ signal }) => getIndicators(selectedSymbol, { timeframe, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [selectedSymbol, timeframe, refreshTick] }
  );

  const filteredMarkets = useMemo(() => {
    if (!marketsQuery.data) return {};
    const q = search.trim().toUpperCase();
    if (!q) return marketsQuery.data;
    return Object.fromEntries(
      Object.entries(marketsQuery.data).filter(([sym]) => {
        const info = getCoinInfo(sym);
        return sym.toUpperCase().includes(q) || info.name.toUpperCase().includes(q);
      })
    );
  }, [marketsQuery.data, search]);

  const selectedTicker = marketsQuery.data?.[selectedSymbol] || null;
  const coinInfo = getCoinInfo(selectedSymbol);
  const candles = candlesQuery.data?.candles || [];
  const ind = indicatorsQuery.data;

  const trendInfo = classifySimpleTrend(selectedTicker?.change_percent);
  const rsiInfo = translateRsi(ind?.rsi_14);
  const emaInfo = translateEmaRelation(ind?.ema_20, ind?.ema_50);
  const macdInfo = translateMacd(ind?.macd, ind?.macd_signal);
  const atrPct = ind?.atr_14 && ind?.price ? (ind.atr_14 / ind.price) * 100 : null;
  const volInfo = translateVolatility(atrPct);

  const ohlcvColumns = useMemo(
    () => [
      { key: 'timestamp', label: 'Timestamp', render: (r) => <span className="mono text-secondary">{formatTimestamp(r.timestamp)}</span> },
      { key: 'open', label: 'Open', align: 'right', render: (r) => <span className="mono">{formatPrice(r.open)}</span> },
      { key: 'high', label: 'High', align: 'right', render: (r) => <span className="mono text-positive">{formatPrice(r.high)}</span> },
      { key: 'low', label: 'Low', align: 'right', render: (r) => <span className="mono text-negative">{formatPrice(r.low)}</span> },
      { key: 'close', label: 'Close', align: 'right', render: (r) => <span className="mono" style={{ fontWeight: 600 }}>{formatPrice(r.close)}</span> },
      { key: 'volume', label: 'Volume', align: 'right', render: (r) => <span className="mono text-secondary">{formatCompactVolume(r.volume)}</span> },
    ],
    []
  );

  return (
    <>
      <PageHeader
        title="Markets"
        subtitle={
          isSimpleMode
            ? 'Explore live public cryptocurrency prices, simple trend directions, and clear charts'
            : 'Public Binance market tickers, historical OHLCV candles, and technical indicators'
        }
        actions={
          <div className="toolbar">
            <StatusBadge label={`Candles: ${freshness.label}`} tone={freshness.tone} dot />
            <select
              className="select select-sm mono"
              aria-label="Chart timeframe"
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

      <div className="grid-markets">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">{isSimpleMode ? 'Cryptocurrencies' : 'Available Symbols'}</h2>
            <div className="filter-input-wrap">
              <Search size={13} />
              <input
                className="input input-sm"
                placeholder="Search coin…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                aria-label="Search market symbols"
              />
            </div>
          </div>
          <div className="card-body card-body-flush">
            {marketsQuery.loading && !marketsQuery.data ? (
              <LoadingSpinner label="Loading tickers…" />
            ) : marketsQuery.error ? (
              <ErrorState
                message={marketsQuery.error.message}
                code={marketsQuery.error.code}
                onRetry={marketsQuery.refetch}
              />
            ) : isSimpleMode ? (
              <div className="watchlist-simple">
                {Object.entries(filteredMarkets).map(([sym, m]) => {
                  const info = getCoinInfo(sym);
                  const trend = classifySimpleTrend(m?.change_percent);
                  const isSelected = sym === selectedSymbol;
                  return (
                    <div
                      key={sym}
                      role="button"
                      tabIndex={0}
                      onClick={() => setSelectedSymbol(sym)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          setSelectedSymbol(sym);
                        }
                      }}
                      className="watchlist-row"
                      style={{
                        cursor: 'pointer',
                        background: isSelected ? 'var(--accent-soft)' : undefined,
                        gridTemplateColumns: 'minmax(0,1.2fr) minmax(0,0.9fr) auto',
                      }}
                    >
                      <div>
                        <span className="coin-name">{info.name}</span>
                        <span className="coin-ticker">{info.ticker}</span>
                        <div className={`mono ${pnlClass(m?.change_percent)}`} style={{ fontSize: 12 }}>
                          {formatPercent(m?.change_percent, 2, true)} (24h)
                        </div>
                      </div>
                      <div className="mono" style={{ fontWeight: 600 }}>
                        ${formatPrice(m?.last_price)}
                      </div>
                      <TrendBadge direction={trend.key} label={trend.label} />
                    </div>
                  );
                })}
              </div>
            ) : (
              <MarketOverview
                markets={filteredMarkets}
                selectedSymbol={selectedSymbol}
                onSelectSymbol={setSelectedSymbol}
              />
            )}
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">
                  {coinInfo.name} <span className="mono text-muted" style={{ fontWeight: 500 }}>({selectedSymbol} · {timeframe})</span>
                </h2>
                {selectedTicker && (
                  <div className="card-meta mono" style={{ marginTop: 3 }}>
                    Price: <strong style={{ color: 'var(--text-primary)' }}>${formatPrice(selectedTicker.last_price)}</strong>
                    {' · '}
                    <span className={pnlClass(selectedTicker.change_percent)}>
                      {formatPercent(selectedTicker.change_percent, 2, true)}
                    </span>
                    {' · '}H: {formatPrice(selectedTicker.high_24h)}
                    {' · '}L: {formatPrice(selectedTicker.low_24h)}
                    {' · '}Vol: {formatCompactVolume(selectedTicker.volume_24h)}
                  </div>
                )}
              </div>
              <TrendBadge direction={trendInfo.key} label={trendInfo.label} />
            </div>
            <div className="card-body">
              {candlesQuery.loading && !candlesQuery.data ? (
                <LoadingSpinner label="Loading historical OHLCV…" />
              ) : candlesQuery.error ? (
                <ErrorState
                  message={candlesQuery.error.message}
                  code={candlesQuery.error.code}
                  onRetry={candlesQuery.refetch}
                />
              ) : (
                <CandlestickChart candles={candles} height={340} />
              )}
            </div>
          </div>

          {/* Plain-language interpretation card */}
          <div className="card">
            <div className="card-header">
              <h2 className="card-title">How {coinInfo.name} is Moving (Plain Language)</h2>
              <span className="card-meta">Observed data · not a prediction</span>
            </div>
            <div className="card-body">
              <div className="kv-list">
                <div className="kv-row">
                  <span className="text-secondary" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                    Recent Trend <InfoTooltip title={TERM_GLOSSARY.ema.term} text={TERM_GLOSSARY.ema.short} />
                  </span>
                  <span style={{ fontWeight: 600 }}>{emaInfo.label}</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                    Momentum Heat <InfoTooltip title={TERM_GLOSSARY.rsi.term} text={TERM_GLOSSARY.rsi.short} />
                  </span>
                  <span style={{ fontWeight: 600 }}>{rsiInfo.label}</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                    Momentum Direction <InfoTooltip title={TERM_GLOSSARY.macd.term} text={TERM_GLOSSARY.macd.short} />
                  </span>
                  <span style={{ fontWeight: 600 }}>{macdInfo.label}</span>
                </div>
                <div className="kv-row">
                  <span className="text-secondary" style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                    Price Movement <InfoTooltip title={TERM_GLOSSARY.atr.term} text={TERM_GLOSSARY.atr.short} />
                  </span>
                  <span style={{ fontWeight: 600 }}>{volInfo.label}</span>
                </div>
              </div>
            </div>
          </div>

          {!isSimpleMode && (
            <div className="card">
              <div className="card-header">
                <h2 className="card-title">Technical Indicators ({selectedSymbol} · {timeframe})</h2>
              </div>
              <div className="card-body">
                {indicatorsQuery.loading && !indicatorsQuery.data ? (
                  <LoadingSpinner label="Computing indicators…" />
                ) : indicatorsQuery.error ? (
                  <ErrorState
                    title="Indicators unavailable"
                    message={indicatorsQuery.error.message}
                    code={indicatorsQuery.error.code}
                    onRetry={indicatorsQuery.refetch}
                  />
                ) : (
                  <IndicatorPanel indicators={indicatorsQuery.data} />
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {isSimpleMode ? (
        <SimpleDetailsToggle label={`Technical details (Indicators & OHLCV table for ${selectedSymbol})`}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            {ind ? <IndicatorPanel indicators={ind} /> : <span className="card-meta">Indicators unavailable.</span>}
            <div className="table-wrap">
              <DataTable
                columns={ohlcvColumns}
                rows={[...candles].reverse().slice(0, 20)}
                rowKey={(r) => r.timestamp}
                emptyTitle="No historical candles"
                emptyDescription="Run backfill or enable the updater locally to populate candles."
              />
            </div>
          </div>
        </SimpleDetailsToggle>
      ) : (
        <div className="card" style={{ marginTop: 14 }}>
          <div className="card-header">
            <h2 className="card-title">Recent OHLCV Data — {selectedSymbol}</h2>
            <span className="card-meta">{candles.length} candles loaded</span>
          </div>
          <div className="card-body card-body-flush">
            <DataTable
              columns={ohlcvColumns}
              rows={[...candles].reverse().slice(0, 20)}
              rowKey={(r) => r.timestamp}
              emptyTitle="No historical candles"
              emptyDescription="Run backfill or enable the updater locally to populate candles."
            />
          </div>
        </div>
      )}
    </>
  );
}
