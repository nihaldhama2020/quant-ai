import { useMemo, useState } from 'react';
import { getPaperTrades } from '../api/quantApi';
import ErrorState from '../components/ErrorState';
import LoadingSpinner from '../components/LoadingSpinner';
import PageHeader from '../components/PageHeader';
import StatCard from '../components/StatCard';
import TradeTable from '../components/TradeTable';
import { useApp } from '../context/AppContext';
import { usePollingQuery } from '../hooks/usePollingQuery';
import { ALLOWED_SYMBOLS } from '../utils/constants';
import {
  formatCurrency,
  formatPercent,
  formatSignedCurrency,
  pnlClass,
} from '../utils/formatters';

export default function TradesPage() {
  const { settings, refreshTick } = useApp();
  const [symbolFilter, setSymbolFilter] = useState('ALL');

  const tradesQuery = usePollingQuery(
    ({ signal }) => getPaperTrades({ limit: 200, symbol: symbolFilter, signal }),
    { intervalMs: settings.refreshIntervalMs, deps: [symbolFilter, refreshTick] }
  );

  const stats = useMemo(() => {
    const rows = tradesQuery.data || [];
    if (rows.length === 0) return null;
    const totalNet = rows.reduce((acc, r) => acc + Number(r.net_pnl || 0), 0);
    const totalFees = rows.reduce((acc, r) => acc + Number(r.entry_fee || 0) + Number(r.exit_fee || 0), 0);
    const wins = rows.filter((r) => Number(r.net_pnl) > 0).length;
    return {
      count: rows.length,
      totalNet,
      totalFees,
      winRate: (wins / rows.length) * 100,
    };
  }, [tradesQuery.data]);

  return (
    <>
      <PageHeader
        title="Trade History"
        subtitle="Closed simulated round-trip and partial-close trades"
        actions={
          <select
            className="select select-sm mono"
            aria-label="Filter trades by symbol"
            value={symbolFilter}
            onChange={(e) => setSymbolFilter(e.target.value)}
          >
            <option value="ALL">All Symbols</option>
            {ALLOWED_SYMBOLS.map((sym) => (
              <option key={sym} value={sym}>{sym}</option>
            ))}
          </select>
        }
      />

      {stats && (
        <div className="grid-kpi">
          <StatCard label="Closed Trades" value={String(stats.count)} />
          <StatCard
            label="Realized Net P&L"
            value={formatSignedCurrency(stats.totalNet)}
            valueClass={pnlClass(stats.totalNet)}
          />
          <StatCard label="Total Fees" value={formatCurrency(stats.totalFees, 4)} />
          <StatCard label="Win Rate" value={formatPercent(stats.winRate, 1)} />
        </div>
      )}

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Completed Paper Trades</h2>
          <span className="card-meta">{(tradesQuery.data || []).length} trades</span>
        </div>
        <div className="card-body card-body-flush">
          {tradesQuery.loading && !tradesQuery.data ? (
            <LoadingSpinner label="Loading trade history…" />
          ) : tradesQuery.error ? (
            <ErrorState
              message={tradesQuery.error.message}
              code={tradesQuery.error.code}
              onRetry={tradesQuery.refetch}
            />
          ) : (
            <TradeTable trades={tradesQuery.data || []} />
          )}
        </div>
      </div>
    </>
  );
}
