import { useMemo } from 'react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { formatCurrency } from '../utils/formatters';
import EmptyState from './EmptyState';

const COLORS = ['#0ea5e9', '#10b981', '#22d3ee', '#f59e0b', '#a855f7', '#475569'];

export default function AllocationChart({ portfolio, positions = [], height = 220 }) {
  const data = useMemo(() => {
    if (!portfolio) return [];
    const items = [];
    if (Array.isArray(positions)) {
      positions.forEach((p) => {
        if (Number(p.market_value) > 0) {
          items.push({ name: p.symbol, value: Number(p.market_value) });
        }
      });
    }
    if (Number(portfolio.cash_balance) > 0) {
      items.push({ name: 'Cash (USDT)', value: Number(portfolio.cash_balance) });
    }
    return items;
  }, [portfolio, positions]);

  if (data.length === 0) {
    return (
      <EmptyState
        title="Allocation unavailable"
        description="Portfolio balance data is required to display asset allocation."
      />
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div style={{ width: '100%', height }} data-testid="allocation-chart">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={56}
              outerRadius={82}
              paddingAngle={2}
              isAnimationActive={false}
            >
              {data.map((entry, idx) => (
                <Cell key={entry.name} fill={COLORS[idx % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                backgroundColor: '#111827',
                border: '1px solid #26344d',
                borderRadius: '8px',
                fontSize: '12px',
                color: '#f1f5f9',
              }}
              formatter={(value) => formatCurrency(value)}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div className="kv-list">
        {data.map((entry, idx) => (
          <div className="kv-row" key={entry.name}>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
              <span
                style={{
                  width: 9,
                  height: 9,
                  borderRadius: 2,
                  background: COLORS[idx % COLORS.length],
                  display: 'inline-block',
                }}
              />
              {entry.name}
            </span>
            <span className="mono">{formatCurrency(entry.value)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
