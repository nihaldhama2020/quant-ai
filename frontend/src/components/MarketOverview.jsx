import { useMemo } from 'react';
import { formatCompactVolume, formatPercent, formatPrice, pnlClass } from '../utils/formatters';
import DataTable from './DataTable';

export default function MarketOverview({ markets, onSelectSymbol, selectedSymbol }) {
  const rows = useMemo(() => {
    if (!markets || typeof markets !== 'object') return [];
    return Object.entries(markets).map(([symbol, entry]) => ({
      symbol,
      last_price: entry?.last_price ?? null,
      change_percent: entry?.change_percent ?? null,
      high_24h: entry?.high_24h ?? null,
      low_24h: entry?.low_24h ?? null,
      volume_24h: entry?.volume_24h ?? null,
    }));
  }, [markets]);

  const columns = useMemo(
    () => [
      {
        key: 'symbol',
        label: 'Symbol',
        sortable: true,
        render: (r) => <span className="mono" style={{ fontWeight: 600 }}>{r.symbol}</span>,
      },
      {
        key: 'last_price',
        label: 'Last Price',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono">{formatPrice(r.last_price)}</span>,
      },
      {
        key: 'change_percent',
        label: '24h Change',
        align: 'right',
        sortable: true,
        render: (r) => (
          <span className={`mono ${pnlClass(r.change_percent)}`}>
            {formatPercent(r.change_percent, 2, true)}
          </span>
        ),
      },
      {
        key: 'volume_24h',
        label: '24h Vol',
        align: 'right',
        sortable: true,
        render: (r) => <span className="mono text-secondary">{formatCompactVolume(r.volume_24h)}</span>,
      },
    ],
    []
  );

  return (
    <DataTable
      columns={columns}
      rows={rows}
      rowKey={(r) => r.symbol}
      defaultSort={{ key: 'symbol', dir: 'asc' }}
      onRowClick={onSelectSymbol ? (r) => onSelectSymbol(r.symbol) : undefined}
      selectedRowKey={selectedSymbol}
      emptyTitle="No market tickers available"
      emptyDescription="Market ticker data could not be loaded from the gateway."
    />
  );
}
