import { useMemo, useState } from 'react';
import { getPaperOrders } from '../api/quantApi';
import ErrorState from '../components/ErrorState';
import LoadingSpinner from '../components/LoadingSpinner';
import OrderTable from '../components/OrderTable';
import PageHeader from '../components/PageHeader';
import { useApp } from '../context/AppContext';
import { usePollingQuery } from '../hooks/usePollingQuery';
import { ALLOWED_SYMBOLS, ORDER_STATUS_OPTIONS } from '../utils/constants';

export default function OrdersPage() {
  const { settings, refreshTick } = useApp();
  const [symbolFilter, setSymbolFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [dateFilter, setDateFilter] = useState('');

  const ordersQuery = usePollingQuery(
    ({ signal }) =>
      getPaperOrders({
        limit: 200,
        status: statusFilter,
        symbol: symbolFilter,
        signal,
      }),
    { intervalMs: settings.refreshIntervalMs, deps: [symbolFilter, statusFilter, refreshTick] }
  );

  const filteredOrders = useMemo(() => {
    const items = ordersQuery.data || [];
    if (!dateFilter) return items;
    return items.filter((o) => String(o.created_at || '').startsWith(dateFilter));
  }, [ordersQuery.data, dateFilter]);

  return (
    <>
      <PageHeader
        title="Orders"
        subtitle="Complete audit trail of filled and risk-rejected simulated paper orders"
        actions={
          <div className="toolbar">
            <select
              className="select select-sm mono"
              aria-label="Filter orders by symbol"
              value={symbolFilter}
              onChange={(e) => setSymbolFilter(e.target.value)}
            >
              <option value="ALL">All Symbols</option>
              {ALLOWED_SYMBOLS.map((sym) => (
                <option key={sym} value={sym}>{sym}</option>
              ))}
            </select>
            <select
              className="select select-sm"
              aria-label="Filter orders by status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              {ORDER_STATUS_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>{opt}</option>
              ))}
            </select>
            <input
              type="date"
              className="input input-sm mono"
              aria-label="Filter orders by UTC date"
              value={dateFilter}
              onChange={(e) => setDateFilter(e.target.value)}
            />
            {dateFilter && (
              <button type="button" className="btn btn-sm" onClick={() => setDateFilter('')}>
                Clear Date
              </button>
            )}
          </div>
        }
      />

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Order History</h2>
          <span className="card-meta">{filteredOrders.length} orders</span>
        </div>
        <div className="card-body card-body-flush">
          {ordersQuery.loading && !ordersQuery.data ? (
            <LoadingSpinner label="Loading paper order history…" />
          ) : ordersQuery.error ? (
            <ErrorState
              message={ordersQuery.error.message}
              code={ordersQuery.error.code}
              onRetry={ordersQuery.refetch}
            />
          ) : (
            <OrderTable orders={filteredOrders} />
          )}
        </div>
      </div>
    </>
  );
}
