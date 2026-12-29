import { useMemo, useState } from 'react';
import { ArrowDown, ArrowUp } from 'lucide-react';
import EmptyState from './EmptyState';

export default function DataTable({
  columns,
  rows,
  rowKey = (row, idx) => row.id ?? idx,
  defaultSort = null,
  onRowClick,
  selectedRowKey,
  emptyTitle = 'No records found',
  emptyDescription,
}) {
  const [sort, setSort] = useState(defaultSort);

  const sortedRows = useMemo(() => {
    if (!Array.isArray(rows)) return [];
    if (!sort?.key) return rows;
    const col = columns.find((c) => c.key === sort.key);
    const getVal = col?.sortValue || ((r) => r[sort.key]);
    return [...rows].sort((a, b) => {
      const av = getVal(a);
      const bv = getVal(b);
      if (av === bv) return 0;
      if (av === null || av === undefined) return 1;
      if (bv === null || bv === undefined) return -1;
      const cmp = typeof av === 'number' && typeof bv === 'number'
        ? av - bv
        : String(av).localeCompare(String(bv));
      return sort.dir === 'asc' ? cmp : -cmp;
    });
  }, [rows, sort, columns]);

  function handleSort(key) {
    setSort((prev) => {
      if (prev?.key === key) {
        return { key, dir: prev.dir === 'asc' ? 'desc' : 'asc' };
      }
      return { key, dir: 'desc' };
    });
  }

  if (!rows || rows.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />;
  }

  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                className={`${col.align === 'right' ? 'right' : ''} ${col.sortable ? 'sortable' : ''}`}
                onClick={col.sortable ? () => handleSort(col.key) : undefined}
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                  {col.label}
                  {col.sortable && sort?.key === col.key && (
                    sort.dir === 'asc' ? <ArrowUp size={11} /> : <ArrowDown size={11} />
                  )}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sortedRows.map((row, idx) => {
            const key = rowKey(row, idx);
            const isSelected = selectedRowKey !== undefined && selectedRowKey === key;
            return (
              <tr
                key={key}
                className={`${onRowClick ? 'clickable' : ''} ${isSelected ? 'selected' : ''}`}
                onClick={onRowClick ? () => onRowClick(row) : undefined}
              >
                {columns.map((col) => (
                  <td key={col.key} className={col.align === 'right' ? 'right' : ''}>
                    {col.render ? col.render(row) : row[col.key] ?? '—'}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
