import { useMemo } from 'react';
import {
  formatCurrency,
  formatPercent,
  formatPrice,
  formatQuantity,
  formatSignedCurrency,
  pnlClass,
} from '../utils/formatters';
import DataTable from './DataTable';
import StatusBadge from './StatusBadge';

export default function PositionTable({ positions = [], onClosePosition }) {
  const columns = useMemo(() => {
    const base = [
      {
        key: 'symbol',
        label: 'Symbol',
        sortable: true,
        render: (r) => <span className="mono" style={{ fontWeight: 600 }}>{r.symbol}</span>,
      },
      {
        key: 'side',
        label: 'Side',
        render: (r) => <StatusBadge label={r.side} tone="positive" />,
      },
      {
        key: 'quantity',
        label: 'Quantity',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatQuantity(r.quantity)}</span>,
      },
      {
        key: 'avg_entry_price',
        label: 'Avg Entry',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatPrice(r.avg_entry_price)}</span>,
      },
      {
        key: 'mark_price',
        label: 'Mark Price',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatPrice(r.mark_price)}</span>,
      },
      {
        key: 'market_value',
        label: 'Market Value',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatCurrency(r.market_value)}</span>,
      },
      {
        key: 'unrealized_pnl',
        label: 'Unrealized P&L',
        align: 'right',
        sortable: true,
        render: (r) => (
          <span className={`mono ${pnlClass(r.unrealized_pnl)}`}>
            {formatSignedCurrency(r.unrealized_pnl)}
          </span>
        ),
      },
      {
        key: 'unrealized_pnl_percent',
        label: 'P&L %',
        align: 'right',
        sortable: true,
        render: (r) => (
          <span className={`mono ${pnlClass(r.unrealized_pnl_percent)}`}>
            {formatPercent(r.unrealized_pnl_percent, 2, true)}
          </span>
        ),
      },
    ];
    if (onClosePosition) {
      base.push({
        key: 'actions',
        label: 'Action',
        align: 'right',
        render: (r) => (
          <button
            type="button"
            className="btn btn-sell btn-sm"
            onClick={(e) => {
              e.stopPropagation();
              onClosePosition(r);
            }}
          >
            Close
          </button>
        ),
      });
    }
    return base;
  }, [onClosePosition]);

  return (
    <DataTable
      columns={columns}
      rows={positions}
      rowKey={(r) => r.id ?? r.symbol}
      emptyTitle="No open positions"
      emptyDescription="You currently hold zero open paper-trading positions."
    />
  );
}
