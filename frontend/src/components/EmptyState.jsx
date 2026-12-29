import { Inbox } from 'lucide-react';

export default function EmptyState({ title = 'No data available', description, action }) {
  return (
    <div className="state-box">
      <Inbox size={22} className="text-muted" />
      <div className="state-title">{title}</div>
      {description && <div className="state-desc">{description}</div>}
      {action}
    </div>
  );
}
