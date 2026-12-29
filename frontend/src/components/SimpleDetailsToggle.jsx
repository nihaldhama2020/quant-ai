import { ChevronDown, ChevronUp } from 'lucide-react';
import { useState } from 'react';

export default function SimpleDetailsToggle({
  label = 'Technical details',
  defaultOpen = false,
  children,
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="details-toggle">
      <button
        type="button"
        className="details-toggle-btn"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
      >
        <span>{label}</span>
        {open ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
      </button>
      {open && <div className="details-toggle-body">{children}</div>}
    </div>
  );
}
