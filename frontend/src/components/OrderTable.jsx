import { useMemo } from 'react';
import {
  formatCurrency,
  formatPrice,
  formatQuantity,
  formatTimestamp,
  orderStatusTone,
} from '../utils/formatters';
import DataTable from './DataTable';
import StatusBadge from './StatusBadge';

export default function OrderTable({ orders = [], compact = false }) {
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
        key: 'side',
        label: 'Side',
        sortable: true,
        render: (r) => (
          <StatusBadge label={r.side} tone={r.side === 'BUY' ? 'positive' : 'negative'} />
        ),
      },
      {
        key: 'filled_quantity',
        label: 'Qty',
        align: 'right',
        sortable: true,
        render: (r) => (
          <span className="mono">
            {r.filled_quantity > 0 ? formatQuantity(r.filled_quantity) : formatQuantity(r.requested_quantity)}
          </span>
        ),
      },
      {
        key: 'execution_price',
        label: 'Price',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatPrice(r.execution_price ?? r.reference_price)}</span>,
      },
      {
        key: 'status',
        label: 'Status',
        sortable: true,
        render: (r) => (
          <StatusBadge label={r.status} tone={orderStatusTone(r.status)} />
        ),
      },
    ];
    if (!compact) {
      cols.push(
        {
          key: 'fee_amount',
          label: 'Fees',
          align: 'right',
          sortable: true,
          render: (r) => <span className="mono text-secondary">{formatCurrency(r.fee_amount, 4)}</span>,
        },
        {
          key: 'source',
          label: 'Source',
          render: (r) => <span className="text-secondary">{r.source || '—'}</span>,
        },
        {
          key: 'rejection_reason',
          label: 'Reason',
          render: (r) => (
            <span className={r.rejection_reason ? 'text-negative' : 'text-muted'} style={{ fontSize: 12 }}>
              {r.rejection_reason || '—'}
            </span>
          ),
        }
      );
    }
    cols.push({
      key: 'created_at',
      label: 'Timestamp',
      sortable: true,
      render: (r) => <span className="mono text-secondary" style={{ fontSize: 11.5 }}>{formatTimestamp(r.created_at)}</span>,
    });
    return cols;
  }, [compact]);

  return (
    <DataTable
      columns={columns}
      rows={orders}
      rowKey={(r) => r.id}
      defaultSort={{ key: 'id', dir: 'desc' }}
      emptyTitle="No paper orders yet"
      emptyDescription="Filled and rejected simulated orders will appear here."
    />
  );
}
