import { useMemo } from 'react';
import {
  formatCurrency,
  formatPercent,
  formatPrice,
  formatQuantity,
  formatSignedCurrency,
  formatTimestamp,
  pnlClass,
} from '../utils/formatters';
import DataTable from './DataTable';

export default function TradeTable({ trades = [], compact = false }) {
  const columns = useMemo(() => {
    const cols = [
      {
        key: 'id',
        label: 'ID',
        sortable: true,
        render: (r) => <span className="mono text-secondary">#{r.id}</span>,
      },
      {
        key: 'symbol',
        label: 'Symbol',
        sortable: true,
        render: (r) => <span className="mono" style={{ fontWeight: 600 }}>{r.symbol}</span>,
      },
      {
        key: 'entry_price',
        label: 'Entry',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatPrice(r.entry_price)}</span>,
      },
      {
        key: 'exit_price',
        label: 'Exit',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatPrice(r.exit_price)}</span>,
      },
      {
        key: 'quantity',
        label: 'Qty',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatQuantity(r.quantity)}</span>,
      },
      {
        key: 'net_pnl',
        label: 'Realized P&L',
        align: 'right',
        sortable: true,
        render: (r) => (
          <span className={`mono ${pnlClass(r.net_pnl)}`}>
            {formatSignedCurrency(r.net_pnl)}
          </span>
        ),
      },
    ];
    if (!compact) {
      cols.push(
        {
          key: 'return_percent',
          label: 'Return %',
          align: 'right',
          sortable: true,
          render: (r) => (
            <span className={`mono ${pnlClass(r.return_percent)}`}>
              {formatPercent(r.return_percent, 2, true)}
            </span>
          ),
        },
        {
          key: 'fees',
          label: 'Fees',
          align: 'right',
          sortValue: (r) => Number(r.entry_fee || 0) + Number(r.exit_fee || 0),
          sortable: true,
          render: (r) => (
            <span className="mono text-secondary">
              {formatCurrency(Number(r.entry_fee || 0) + Number(r.exit_fee || 0), 4)}
            </span>
          ),
        },
        {
          key: 'exit_reason',
          label: 'Exit Reason',
          render: (r) => <span className="text-secondary">{r.exit_reason || '—'}</span>,
        }
      );
    }
    cols.push({
      key: 'exit_time',
      label: 'Closed At',
      sortable: true,
      render: (r) => <span className="mono text-secondary" style={{ fontSize: 11.5 }}>{formatTimestamp(r.exit_time)}</span>,
    });
    return cols;
  }, [compact]);

  return (
    <DataTable
      columns={columns}
      rows={trades}
      rowKey={(r) => r.id}
      defaultSort={{ key: 'id', dir: 'desc' }}
      emptyTitle="No closed trades yet"
      emptyDescription="Completed paper trades appear here after closing a position."
    />
  );
}
