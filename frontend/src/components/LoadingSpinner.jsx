export default function LoadingSpinner({ label = 'Loading data…' }) {
  return (
    <div className="state-box" role="status" aria-live="polite">
      <div className="spinner" />
      <div className="state-desc">{label}</div>
    </div>
  );
}
