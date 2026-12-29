import { ArrowDownRight, ArrowRight, ArrowUpRight, HelpCircle, AlertTriangle } from 'lucide-react';

export default function TrendBadge({ direction = 'unknown', label }) {
  const cls = ['up', 'down', 'sideways', 'neutral', 'warning', 'unknown'].includes(direction)
    ? direction
    : 'unknown';

  const Icon =
    cls === 'up'
      ? ArrowUpRight
      : cls === 'down'
        ? ArrowDownRight
        : cls === 'sideways' || cls === 'neutral'
          ? ArrowRight
          : cls === 'warning'
            ? AlertTriangle
            : HelpCircle;

  return (
    <span className={`trend-pill ${cls}`}>
      <Icon size={13} strokeWidth={2.4} aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
