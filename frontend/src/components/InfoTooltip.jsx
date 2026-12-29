import { HelpCircle } from 'lucide-react';
import { useState } from 'react';

export default function InfoTooltip({ title, text }) {
  const [open, setOpen] = useState(false);

  return (
    <span
      className="info-tip-wrap"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        className="info-tip-btn"
        aria-label={`Explain ${title}`}
        aria-expanded={open}
        onClick={(e) => {
          e.stopPropagation();
          setOpen((prev) => !prev);
        }}
        onBlur={() => setOpen(false)}
      >
        <HelpCircle size={14} />
      </button>
      {open && (
        <span className="info-tip-popover" role="tooltip">
          <strong>{title}</strong>
          <span>{text}</span>
        </span>
      )}
    </span>
  );
}
