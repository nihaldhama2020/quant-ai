import { BookOpen, Compass, LineChart, ShieldCheck, Sparkles, X } from 'lucide-react';
import { useState } from 'react';

const STEPS = [
  {
    icon: Compass,
    title: 'Welcome to QUANT AI',
    body: 'QUANT AI helps you understand cryptocurrency markets in plain language, explore real price charts, ask AI questions, and practice with simulated money.',
    note: 'No trading experience is required. You are starting in Simple Mode, and you can switch to Advanced Mode anytime.',
  },
  {
    icon: LineChart,
    title: 'Real Market Data — Honestly Labeled',
    body: 'Prices and candles come from public Binance market data through the local backend. Whenever data is delayed, stale, or disconnected, the top bar tells you clearly.',
    note: 'We never display old historical prices as live streams or fabricate numbers.',
  },
  {
    icon: Sparkles,
    title: 'How AI Insights Work',
    body: 'The AI assistant answers questions using actual stored market data, regime checks, and completed research experiments. It explains what the numbers mean without claiming certainty.',
    note: 'Historical backtest results are always kept separate from current market conditions and forward paper trades.',
  },
  {
    icon: ShieldCheck,
    title: 'Safe Paper Trading Only',
    body: 'Your portfolio starts with virtual funds (default 500 USDT). Every buy or sell is a simulation with realistic fee estimates and requires your explicit confirmation.',
    note: 'No real money, bank accounts, or exchange trading keys are ever connected.',
  },
  {
    icon: BookOpen,
    title: 'Explore at Your Own Pace',
    body: 'Start on Home for the big picture, check Markets for coin trends, chat in AI Insights, practice in My Portfolio, and visit Learn anytime for plain-English guides.',
    note: 'You can replay this tour anytime from Settings.',
  },
];

export default function OnboardingModal({ open, onClose }) {
  const [stepIndex, setStepIndex] = useState(0);

  if (!open) return null;

  const current = STEPS[stepIndex];
  const Icon = current.icon;
  const isLast = stepIndex === STEPS.length - 1;

  const handleClose = () => {
    setStepIndex(0);
    onClose();
  };

  return (
    <div
      className="modal-overlay"
      role="dialog"
      aria-modal="true"
      aria-labelledby="onboarding-title"
    >
      <div className="onboarding-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span className="badge badge-accent">Step {stepIndex + 1} of {STEPS.length}</span>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={handleClose}
            aria-label="Skip onboarding"
          >
            <X size={16} />
            Skip
          </button>
        </div>

        <div className="onboarding-steps" aria-hidden="true">
          {STEPS.map((s, idx) => (
            <div key={s.title} className={`onboarding-dot ${idx <= stepIndex ? 'active' : ''}`} />
          ))}
        </div>

        <div className="onboarding-icon-box" aria-hidden="true">
          <Icon size={24} />
        </div>

        <div>
          <h2 id="onboarding-title" style={{ margin: '0 0 8px', fontSize: 21 }}>
            {current.title}
          </h2>
          <p style={{ margin: '0 0 10px', color: 'var(--text-secondary)', fontSize: 14.5, lineHeight: 1.6 }}>
            {current.body}
          </p>
          <div className="alert alert-info" style={{ marginBottom: 0 }}>
            <span>{current.note}</span>
          </div>
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, marginTop: 4 }}>
          <button
            type="button"
            className="btn"
            onClick={() => setStepIndex((i) => Math.max(0, i - 1))}
            disabled={stepIndex === 0}
          >
            Back
          </button>
          {isLast ? (
            <button type="button" className="btn btn-primary" onClick={handleClose}>
              Get Started
            </button>
          ) : (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => setStepIndex((i) => Math.min(STEPS.length - 1, i + 1))}
            >
              Next
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
