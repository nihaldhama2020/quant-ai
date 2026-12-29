import { Check, CreditCard } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getBillingPlans, startSandboxCheckout } from '../api/saasApi';
import ErrorState from '../components/ErrorState';
import LoadingSpinner from '../components/LoadingSpinner';
import PageHeader from '../components/PageHeader';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';

export default function PricingPage() {
  const { isAuthenticated, token } = useAuth();
  const [plans, setPlans] = useState([]);
  const [currency, setCurrency] = useState('INR');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [checkoutInfo, setCheckoutInfo] = useState(null);

  useEffect(() => {
    getBillingPlans()
      .then((res) => setPlans(res?.plans || []))
      .catch((err) => setError(err?.message || 'Unable to load plans'))
      .finally(() => setLoading(false));
  }, []);

  async function handleSelect(plan) {
    if (!isAuthenticated || plan.code === 'FREE' || plan.customPricing) return;
    setCheckoutInfo(null);
    try {
      const res = await startSandboxCheckout(token, { planCode: plan.code, provider: 'razorpay' });
      setCheckoutInfo(res);
    } catch (err) {
      setCheckoutInfo({ message: err?.response?.data?.detail || err?.message || 'Checkout unavailable' });
    }
  }

  return (
    <>
      <PageHeader
        title="Pricing"
        subtitle="Configurable pricing hypotheses for India and international markets (not live billing)"
        actions={
          <div className="toolbar">
            <div className="mode-switch" role="group" aria-label="Pricing region currency">
              <button type="button" className={currency === 'INR' ? 'active' : ''} onClick={() => setCurrency('INR')}>
                India (₹)
              </button>
              <button type="button" className={currency === 'USD' ? 'active' : ''} onClick={() => setCurrency('USD')}>
                Global ($)
              </button>
            </div>
            <StatusBadge label="Sandbox Mode · Live Payments Off" tone="warning" />
          </div>
        }
      />

      <div className="alert alert-info">
        <CreditCard size={16} />
        <span>
          <strong>Proposed pricing only (not live billing):</strong> No real charges occur. Payment credentials
          are not configured in this local environment.
        </span>
      </div>

      {checkoutInfo && (
        <div className="alert alert-warning">
          <span>
            <strong>Sandbox Checkout Response ({checkoutInfo.mode || 'info'}):</strong> {checkoutInfo.message}
          </span>
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Loading plans…" />
      ) : error ? (
        <ErrorState message={error} />
      ) : (
        <div className="learn-grid">
          {plans.map((plan) => (
            <div key={plan.code} className="simple-card" style={{ justifyContent: 'space-between' }}>
              <div>
                <div className="simple-card-label">
                  <span>{plan.displayName}</span>
                  <StatusBadge label={plan.code} tone={plan.code === 'PRO' ? 'accent' : 'neutral'} />
                </div>
                <div className="simple-card-value" style={{ margin: '6px 0 12px' }}>
                  {plan.customPricing
                    ? 'Custom'
                    : currency === 'USD'
                      ? `$${plan.monthlyPriceUsd ?? 0}/mo`
                      : `₹${plan.monthlyPriceInr}/mo`}
                </div>
                <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: 7 }}>
                  {(plan.highlights || []).map((h) => (
                    <li key={h} style={{ display: 'flex', alignItems: 'center', gap: 7, fontSize: 13, color: 'var(--text-secondary)' }}>
                      <Check size={14} className="text-positive" />
                      <span>{h}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div style={{ marginTop: 16 }}>
                {plan.code === 'FREE' ? (
                  <Link to="/" className="btn btn-sm" style={{ width: '100%' }}>Current Free Tier</Link>
                ) : plan.customPricing ? (
                  <Link to="/support" className="btn btn-sm" style={{ width: '100%' }}>Contact Sales</Link>
                ) : isAuthenticated ? (
                  <button
                    type="button"
                    className={`btn btn-sm ${plan.code === 'PRO' ? 'btn-primary' : ''}`}
                    style={{ width: '100%' }}
                    onClick={() => handleSelect(plan)}
                  >
                    Preview Sandbox Checkout
                  </button>
                ) : (
                  <Link to="/login" className="btn btn-primary btn-sm" style={{ width: '100%' }}>
                    Sign in to select
                  </Link>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
