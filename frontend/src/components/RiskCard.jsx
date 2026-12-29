export default function RiskCard({ label, currentLabel, limitLabel, percentUsed = 0, breached = false }) {
  const clamped = Math.max(0, Math.min(100, Number(percentUsed) || 0));
  const color = breached
    ? 'var(--negative)'
    : clamped >= 75
      ? 'var(--warning)'
      : 'var(--accent)';

  return (
    <div className="stat-card" style={{ gap: 10 }}>
      <div className="stat-card-top">
        <span>{label}</span>
        <span className="mono" style={{ fontSize: 11.5, color: breached ? 'var(--negative)' : 'var(--text-muted)' }}>
          {clamped.toFixed(1)}% used
        </span>
      </div>
      <div className="stat-value" style={{ fontSize: 18 }}>
        {currentLabel}
      </div>
      <div className="progress-track">
        <div className="progress-fill" style={{ width: `${clamped}%`, background: color }} />
      </div>
      <div className="stat-sub">
        Limit: <span className="mono">{limitLabel}</span>
      </div>
    </div>
  );
}
