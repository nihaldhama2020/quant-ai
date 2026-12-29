import { useEffect, useState } from 'react';
import { getAdminAnalytics } from '../api/saasApi';
import ErrorState from '../components/ErrorState';
import LoadingSpinner from '../components/LoadingSpinner';
import PageHeader from '../components/PageHeader';
import StatCard from '../components/StatCard';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';

export default function AdminPage() {
  const { token, isAdmin } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token || !isAdmin) {
      setLoading(false);
      setError('Admin role authentication required to view internal analytics.');
      return;
    }
    getAdminAnalytics(token)
      .then(setData)
      .catch((err) => setError(err?.response?.data?.detail || err?.message || 'Access denied'))
      .finally(() => setLoading(false));
  }, [token, isAdmin]);

  return (
    <>
      <PageHeader
        title="Admin Analytics"
        subtitle="Internal SaaS metrics calculated strictly from real application records (zero fake users or revenue)"
        actions={<StatusBadge label="ADMIN ONLY" tone="warning" />}
      />
      {loading ? (
        <LoadingSpinner label="Loading analytics…" />
      ) : error ? (
        <div className="card"><ErrorState title="Access Restricted" message={error} /></div>
      ) : (
        <>
          <div className="grid-kpi">
            <StatCard label="Registered Users" value={String(data.total_registered_users)} />
            <StatCard label="Paying Users" value={String(data.paying_users)} />
            <StatCard label="MRR (INR)" value={`₹${data.mrr_inr}`} />
            <StatCard label="API / AI Requests" value={`${data.total_api_requests} / ${data.total_ai_queries}`} />
          </div>
          <div className="card">
            <div className="card-header"><h2 className="card-title">Recent Audit Logs</h2></div>
            <div className="card-body kv-list">
              {(data.recent_audit_logs || []).map((log) => (
                <div key={log.id} className="kv-row">
                  <span className="mono">{log.action} · {log.outcome}</span>
                  <span className="card-meta">{log.detail}</span>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </>
  );
}
