import { BookOpen, CheckCircle2, Search, ShieldCheck, Sliders, Sparkles } from 'lucide-react';
import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import PageHeader from '../components/PageHeader';
import StatusBadge from '../components/StatusBadge';
import { TERM_GLOSSARY, translateRsi } from '../utils/plainLanguage';

const GUIDE_CARDS = [
  {
    title: 'Cryptocurrency Basics',
    body: 'Cryptocurrencies like Bitcoin (BTC) and Ethereum (ETH) are digital assets traded 24/7 on public markets. Prices change constantly based on supply, demand, and market sentiment.',
  },
  {
    title: 'What is a Candle?',
    body: 'A price candle summarizes one period (such as 15 minutes or 1 hour). It shows the opening price, closing price, highest price, and lowest price during that window.',
  },
  {
    title: 'What is a Trend?',
    body: 'A trend describes the general direction prices are moving. Uptrends make higher prices over time, downtrends make lower prices, and sideways markets move back and forth in a range.',
  },
  {
    title: 'What is RSI?',
    body: 'RSI (0–100) checks whether a coin has risen or fallen very quickly recently. Above 70 often suggests it may be overheated; below 30 suggests it may be unusually low — never a guarantee.',
  },
  {
    title: 'What is MACD?',
    body: 'MACD measures whether upward or downward momentum is getting stronger or weaker compared with its recent baseline.',
  },
  {
    title: 'What is Volatility (ATR)?',
    body: 'Volatility measures how big the price swings are. High volatility means prices are moving quickly and carries greater risk of sudden drops or jumps.',
  },
  {
    title: 'What is Paper Trading?',
    body: 'Paper trading lets you practice buying and selling with virtual money (default 500 USDT here). You experience realistic fees and price movement with zero real financial risk.',
  },
  {
    title: 'What is a Stop Loss?',
    body: 'A stop loss is a pre-planned exit price meant to limit how much you could lose if a trade moves against you. Sudden price gaps can still fill below a stop price.',
  },
  {
    title: 'How to Understand AI Insights',
    body: 'AI insights summarize real stored data and historical strategy tests. They never guarantee future prices. Always separate historical backtests from live market conditions.',
  },
  {
    title: 'Blockchain & Spot Markets',
    body: 'A blockchain is a shared public ledger recording transactions. In spot markets, assets are bought and sold directly at the current market price without leverage.',
  },
  {
    title: 'Quantitative Research & Backtesting',
    body: 'Quantitative research tests explicit rules on past completed candles using realistic fees and slippage. Splitting data into training, validation, and unseen out-of-sample periods reduces curve-fitting.',
  },
  {
    title: 'Strategy Validation Rules',
    body: 'A high historical return with only a few trades is unreliable. QUANT AI requires positive out-of-sample Profit Factor after costs, sufficient trade count, controlled drawdown, and walk-forward stability.',
  },
];

const PROGRESS_KEY = 'quant_ai_academy_progress_v1';

function loadCompletedLessons() {
  try {
    const raw = window.localStorage.getItem(PROGRESS_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

const QUIZ_QUESTIONS = [
  {
    question: 'If a coin has an RSI of 76, what does that usually suggest in plain language?',
    options: [
      'It is guaranteed to keep rising forever',
      'Price may be overheated after a fast rise',
      'Paper trading fees have been disabled',
    ],
    answerIndex: 1,
    explanation: 'An RSI above 70 indicates rapid recent gains ("overheated"), though it never guarantees an immediate drop.',
  },
  {
    question: 'What is the main advantage of Paper Trading for beginners?',
    options: [
      'It uses virtual money so you can learn without risking real funds',
      'It removes all market risk in real-world trading',
      'It guarantees every strategy will make money',
    ],
    answerIndex: 0,
    explanation: 'Paper trading uses simulated funds (500 USDT virtual capital here) so you can learn safely.',
  },
  {
    question: 'What does a Profit Factor below 1.00 after trading costs mean?',
    options: [
      'The strategy earned more than it lost',
      'The strategy lost more money than it gained after fees',
      'The market data is broken',
    ],
    answerIndex: 1,
    explanation: 'Profit Factor compares total gains to total losses. Below 1.00 means losses exceeded gains.',
  },
];

export default function LearnPage() {
  const [rsiValue, setRsiValue] = useState(52);
  const [search, setSearch] = useState('');
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [completed, setCompleted] = useState(loadCompletedLessons);

  const toggleLesson = (title) => {
    setCompleted((prev) => {
      const next = prev.includes(title) ? prev.filter((t) => t !== title) : [...prev, title];
      try {
        window.localStorage.setItem(PROGRESS_KEY, JSON.stringify(next));
      } catch {
        // Ignore storage quota errors.
      }
      return next;
    });
  };
  const progressPct = Math.round((completed.length / GUIDE_CARDS.length) * 100);

  const rsiTranslation = translateRsi(rsiValue);

  const glossaryList = useMemo(() => {
    const entries = Object.values(TERM_GLOSSARY);
    const q = search.trim().toLowerCase();
    if (!q) return entries;
    return entries.filter(
      (item) =>
        item.term.toLowerCase().includes(q) ||
        item.short.toLowerCase().includes(q) ||
        item.detail.toLowerCase().includes(q)
    );
  }, [search]);

  return (
    <>
      <PageHeader
        title="Learn"
        subtitle="Simple, jargon-free guides to cryptocurrency markets, paper trading, and reading AI insights"
        actions={
          <Link to="/ai-insights" className="btn btn-primary btn-sm">
            <Sparkles size={14} />
            Ask AI Insights
          </Link>
        }
      />

      <div className="simple-card" style={{ marginBottom: 14 }}>
        <div className="simple-card-label">
          <span>QUANT AI Academy Progress</span>
          <span className="mono">{completed.length} / {GUIDE_CARDS.length} lessons ({progressPct}%)</span>
        </div>
        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${progressPct}%`, background: 'var(--positive)' }} />
        </div>
        <div className="card-meta">Educational content only — not personalised financial advice. Progress is saved locally.</div>
      </div>

      <div className="learn-grid">
        {GUIDE_CARDS.map((card) => {
          const isDone = completed.includes(card.title);
          return (
            <div className="learn-card" key={card.title} style={{ justifyContent: 'space-between' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                  <BookOpen size={16} className="text-accent" />
                  <h3>{card.title}</h3>
                </div>
                <p>{card.body}</p>
              </div>
              <button
                type="button"
                className={`btn btn-sm ${isDone ? 'btn-buy' : ''}`}
                style={{ alignSelf: 'flex-start', marginTop: 8 }}
                onClick={() => toggleLesson(card.title)}
              >
                <CheckCircle2 size={13} />
                {isDone ? 'Completed' : 'Mark Complete'}
              </button>
            </div>
          );
        })}
      </div>

      {/* Interactive RSI Explainer */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <Sliders size={15} className="text-accent" />
              Interactive RSI Explainer
            </h2>
            <StatusBadge label={`RSI ${rsiValue}`} tone={rsiValue >= 70 ? 'warning' : rsiValue <= 30 ? 'accent' : 'neutral'} />
          </div>
          <div className="card-body">
            <p className="text-secondary" style={{ marginTop: 0 }}>
              Slide the control to see how QUANT AI translates RSI numbers into ordinary language.
            </p>
            <input
              type="range"
              min={10}
              max={90}
              value={rsiValue}
              aria-label="Interactive RSI slider"
              onChange={(e) => setRsiValue(Number(e.target.value))}
              style={{ width: '100%', accentColor: 'var(--accent)', margin: '8px 0 14px' }}
            />
            <div className="simple-card" style={{ background: 'var(--bg-input)' }}>
              <div style={{ fontWeight: 700, fontSize: 16 }}>{rsiTranslation.label}</div>
              <div className="text-secondary" style={{ fontSize: 13 }}>{rsiTranslation.explanation}</div>
            </div>
          </div>
        </div>

        {/* Interactive Quick Check */}
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <CheckCircle2 size={15} className="text-positive" />
              Quick Knowledge Check
            </h2>
            <span className="card-meta">3 beginner questions</span>
          </div>
          <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            {QUIZ_QUESTIONS.map((q, qIdx) => {
              const chosen = selectedAnswers[qIdx];
              const answered = chosen !== undefined;
              return (
                <div key={q.question}>
                  <div style={{ fontWeight: 600, fontSize: 13.5, marginBottom: 6 }}>
                    {qIdx + 1}. {q.question}
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                    {q.options.map((opt, oIdx) => {
                      let cls = 'quiz-option';
                      if (answered) {
                        if (oIdx === q.answerIndex) cls += ' correct';
                        else if (oIdx === chosen) cls += ' wrong';
                      }
                      return (
                        <button
                          key={opt}
                          type="button"
                          className={cls}
                          onClick={() => setSelectedAnswers((prev) => ({ ...prev, [qIdx]: oIdx }))}
                        >
                          {opt}
                        </button>
                      );
                    })}
                  </div>
                  {answered && (
                    <div className="card-meta" style={{ marginTop: 6 }}>
                      {q.explanation}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Plain-Language Glossary */}
      <div className="card">
        <div className="card-header">
          <h2 className="card-title">
            <ShieldCheck size={15} className="text-accent" />
            Plain-Language Glossary
          </h2>
          <div className="filter-input-wrap">
            <Search size={13} />
            <input
              className="input input-sm"
              placeholder="Search term…"
              aria-label="Search glossary terms"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>
        <div className="card-body">
          <div className="learn-grid" style={{ marginBottom: 0 }}>
            {glossaryList.map((item) => (
              <div key={item.term} className="indicator-item" style={{ padding: 14 }}>
                <div style={{ fontWeight: 700, color: 'var(--text-primary)', fontSize: 13.5 }}>{item.term}</div>
                <div style={{ color: 'var(--accent-cyan)', fontSize: 12.5, fontWeight: 500 }}>{item.short}</div>
                <div style={{ color: 'var(--text-secondary)', fontSize: 12.5 }}>{item.detail}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </>
  );
}
