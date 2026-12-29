import PageHeader from '../components/PageHeader';

const FAQS = [
  {
    q: 'Does QUANT AI trade with real money?',
    a: 'No. QUANT AI is strictly a research and simulated paper-trading platform. No real exchange orders or private trading keys exist.',
  },
  {
    q: 'Are AI market summaries financial advice?',
    a: 'No. AI summaries are deterministic interpretations of real observed data and historical backtests. They cannot predict future prices with certainty.',
  },
  {
    q: 'What is the difference between live market data, backtests, and paper trading?',
    a: 'Market observations reflect current/recent public Binance prices. Backtests test rules on historical candles. Paper trading simulates forward decisions using virtual money.',
  },
  {
    q: 'Can I turn on live payments right now?',
    a: 'No. Proposed pricing plans run in sandbox-unconfigured mode only until verified payment provider credentials and legal compliance review are completed.',
  },
];

export default function SupportPage() {
  return (
    <>
      <PageHeader
        title="Help, Legal & Risk Disclosures"
        subtitle="FAQs, privacy notes, terms of service, and clear financial risk disclosures"
      />
      <div className="learn-grid">
        {FAQS.map((f) => (
          <div key={f.q} className="learn-card">
            <h3>{f.q}</h3>
            <p>{f.a}</p>
          </div>
        ))}
      </div>
      <div className="grid-2">
        <div className="card">
          <div className="card-header"><h2 className="card-title">Risk Disclosure</h2></div>
          <div className="card-body text-secondary" style={{ fontSize: 13.5 }}>
            Cryptocurrency markets are highly volatile. Simulated paper-trading results and historical backtests
            do not guarantee future returns. Past performance is not indicative of future results. QUANT AI provides
            educational and quantitative research tools only.
          </div>
        </div>
        <div className="card">
          <div className="card-header"><h2 className="card-title">Privacy &amp; Terms Summary</h2></div>
          <div className="card-body text-secondary" style={{ fontSize: 13.5 }}>
            Passwords are salted and hashed using PBKDF2-HMAC-SHA256. No card numbers or exchange private keys are
            stored. Users can delete their personal SaaS account anytime from Account Settings. For Business/API inquiries,
            configure your production support email in deployment docs.
          </div>
        </div>
      </div>
    </>
  );
}
