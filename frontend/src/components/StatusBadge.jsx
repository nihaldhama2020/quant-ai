const TONE_MAP = {
  positive: 'badge-positive',
  negative: 'badge-negative',
  warning: 'badge-warning',
  accent: 'badge-accent',
  neutral: 'badge-neutral',
};

export default function StatusBadge({ label, tone = 'neutral', dot = false }) {
  const cls = TONE_MAP[tone] || 'badge-neutral';
  return (
    <span className={`badge ${cls}`}>
      {dot && <span className="badge-dot" aria-hidden="true" />}
      <span>{label}</span>
    </span>
  );
}
