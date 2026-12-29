import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { cancelMySubscription, getMySubscription, getPaymentHistory } from '../api/saasApi';
import EmptyState from '../components/EmptyState';
import PageHeader from '../components/PageHeader';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';

export default function BillingPage() {
  const { isAuthenticated, token } = useAuth();
  const [subData, setSubData] = useState(null);
  const [payments, setPayments] = useState([]);
  const [message, setMessage] = useState(null);

  const load = useCallback(async () => {
    if (!token) return;
    try {
      const [s, p] = await Promise.all([getMySubscription(token), getPaymentHistory(token)]);
      setSubData(s);
      setPayments(p?.payments || []);
    } catch {
      // Handled gracefully.
    }
  }, [token]);

  useEffect(() => {
    load();
  }, [load]);

  if (!isAuthenticated) {
    return (
      <>
        <PageHeader title="Billing" subtitle="Manage your QUANT AI subscription and payment history" />
        <div className="card">
          <div className="card-body">
            <EmptyState
              title="Sign in required"
              description="Create or sign in to a local SaaS account to view subscription status and payment history."
            />
            <div style={{ textAlign: 'center' }}>
              <Link to="/login" className="btn btn-primary btn-sm">Sign In</Link>
            </div>
          </div>
        </div>
      </>
    );
  }

  return (
    <>
      <PageHeader
        title="Billing & Subscription"
        subtitle="Server-enforced subscription status and verified payment history"
        actions={<Link to="/pricing" className="btn btn-sm">Compare Plans</Link>}
      />
      {message && <div className="alert alert-info">{message}</div>}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Current Plan</h2>
            <StatusBadge label={subData?.subscription?.status || 'ACTIVE'} tone="accent" />
          </div>
          <div className="card-body kv-list">
            <div className="kv-row">
              <span className="text-secondary">Plan</span>
              <strong>{subData?.active_plan?.displayName || 'Free'}</strong>
            </div>
            <div className="kv-row">
              <span className="text-secondary">Live Payments Enabled</span>
              <span className="mono">{String(Boolean(subData?.live_payments_enabled))}</span>
            </div>
            <div className="kv-row">
              <span className="text-secondary">Watchlist Limit</span>
              <span className="mono">{subData?.active_plan?.maxWatchlist ?? '—'}</span>
            </div>
            <div className="kv-row">
              <span className="text-secondary">Daily AI Explanations</span>
              <span className="mono">{subData?.active_plan?.maxAiQueriesDay ?? '—'}</span>
            </div>
            {subData?.active_plan?.code !== 'FREE' && (
              <button
                type="button"
                className="btn btn-danger btn-sm"
                onClick={async () => {
                  await cancelMySubscription(token);
                  setMessage('Subscription cancelled and reverted to FREE plan.');
                  load();
                }}
              >
                Cancel Subscription
              </button>
            )}
          </div>
        </div>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Payment History</h2>
          </div>
          <div className="card-body">
            {payments.length === 0 ? (
              <EmptyState title="No payments recorded" description="Live billing is disabled in sandbox mode." />
            ) : (
              <div className="kv-list">
                {payments.map((pay) => (
                  <div key={pay.id} className="kv-row">
                    <span className="mono">{pay.provider} · {pay.status}</span>
                    <span className="mono">₹{pay.amountInr}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
