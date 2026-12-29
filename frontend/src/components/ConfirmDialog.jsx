import { AlertTriangle, ShieldCheck } from 'lucide-react';

export default function ConfirmDialog({
  open,
  title,
  description,
  details = [],
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  variant = 'primary',
  busy = false,
  onConfirm,
  onCancel,
}) {
  if (!open) return null;

  const btnClass =
    variant === 'buy'
      ? 'btn btn-buy'
      : variant === 'danger' || variant === 'sell'
        ? 'btn btn-danger'
        : 'btn btn-primary';

  return (
    <div className="modal-overlay" role="dialog" aria-modal="true" aria-labelledby="confirm-dialog-title">
      <div className="modal-card">
        <h2 id="confirm-dialog-title" className="modal-title">
          {variant === 'danger' || variant === 'sell' ? (
            <AlertTriangle size={18} className="text-warning" />
          ) : (
            <ShieldCheck size={18} className="text-accent" />
          )}
          {title}
        </h2>

        <div className="modal-body">
          {description && <div>{description}</div>}
          {details.length > 0 && (
            <div className="modal-kv">
              {details.map((row) => (
                <div className="modal-kv-row" key={row.label}>
                  <span className="text-secondary">{row.label}</span>
                  <span className="mono">{row.value}</span>
                </div>
              ))}
            </div>
          )}
          <div className="alert alert-warning" style={{ marginBottom: 0 }}>
            <ShieldCheck size={14} style={{ flexShrink: 0, marginTop: 2 }} />
            <span>Simulated paper-trading action only. No real funds or exchange orders are involved.</span>
          </div>
        </div>

        <div className="modal-actions">
          <button type="button" className="btn" onClick={onCancel} disabled={busy}>
            {cancelLabel}
          </button>
          <button type="button" className={btnClass} onClick={onConfirm} disabled={busy}>
            {busy ? 'Submitting…' : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
