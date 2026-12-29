import { useMemo } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { formatCurrency, formatShortTime } from '../utils/formatters';
import EmptyState from './EmptyState';

export default function EquityChart({ snapshots = [], height = 260 }) {
  const chartData = useMemo(() => {
    if (!Array.isArray(snapshots)) return [];
    return snapshots.map((s) => ({
      time: formatShortTime(s.timestamp),
      equity: Number(s.total_equity),
      cash: Number(s.cash_balance),
      drawdown: Number(s.drawdown_percent),
    }));
  }, [snapshots]);

  if (chartData.length === 0) {
    return (
      <EmptyState
        title="No equity snapshots yet"
        description="Equity curve points are recorded automatically when simulated paper orders fill."
      />
    );
  }

  return (
    <div style={{ width: '100%', height }} data-testid="equity-chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
          <defs>
            <linearGradient id="equityFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.28} />
              <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="time"
            tick={{ fill: '#64748b', fontSize: 11 }}
            axisLine={{ stroke: '#1e293b' }}
            tickLine={false}
          />
          <YAxis
            domain={['auto', 'auto']}
            tick={{ fill: '#64748b', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            width={62}
            tickFormatter={(v) => v.toFixed(0)}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#111827',
              border: '1px solid #26344d',
              borderRadius: '8px',
              fontSize: '12px',
              color: '#f1f5f9',
            }}
            formatter={(value, name) => [
              name === 'equity' ? formatCurrency(value) : formatCurrency(value),
              name === 'equity' ? 'Total Equity' : 'Cash Balance',
            ]}
          />
          <Area
            type="monotone"
            dataKey="equity"
            stroke="#22d3ee"
            strokeWidth={2}
            fill="url(#equityFill)"
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
