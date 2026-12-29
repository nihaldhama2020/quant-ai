import { AlertTriangle, RefreshCw } from 'lucide-react';

export default function ErrorState({ title = 'Data unavailable', message, code, onRetry }) {
  return (
    <div className="state-box" role="alert">
      <AlertTriangle size={22} className="text-negative" />
      <div className="state-title">{title}</div>
      {message && <div className="state-desc">{message}</div>}
      {code && <span className="badge badge-negative mono">{code}</span>}
      {onRetry && (
        <button type="button" className="btn btn-sm" onClick={onRetry}>
          <RefreshCw size={12} />
          Retry
        </button>
      )}
    </div>
  );
}
