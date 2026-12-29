import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { deleteUserAccount, getUserProfile, updateUserProfile } from '../api/saasApi';
import ConfirmDialog from '../components/ConfirmDialog';
import EmptyState from '../components/EmptyState';
import PageHeader from '../components/PageHeader';
import StatusBadge from '../components/StatusBadge';
import { useAuth } from '../context/AuthContext';

export default function AccountPage() {
  const { isAuthenticated, token, logout } = useAuth();
  const navigate = useNavigate();
  const [profileData, setProfileData] = useState(null);
  const [displayName, setDisplayName] = useState('');
  const [currency, setCurrency] = useState('USDT');
  const [timezone, setTimezone] = useState('UTC');
  const [emailAlerts, setEmailAlerts] = useState(false);
  const [notice, setNotice] = useState(null);
  const [deleteOpen, setDeleteOpen] = useState(false);

  useEffect(() => {
    if (!token) return;
    getUserProfile(token).then((res) => {
      setProfileData(res);
      setDisplayName(res.display_name || '');
      setCurrency(res.profile?.preferredCurrency || 'USDT');
      setTimezone(res.profile?.timezone || 'UTC');
      setEmailAlerts(Boolean(res.profile?.emailNotifications));
    }).catch(() => {});
  }, [token]);

  if (!isAuthenticated) {
    return (
      <>
        <PageHeader title="Account" subtitle="Manage your personal SaaS profile, preferences, and data privacy" />
        <div className="card">
          <div className="card-body">
            <EmptyState
              title="Not signed in"
              description="Local single-user paper trading works without an account. Sign in to manage personal watchlists, notifications, and billing."
            />
            <div style={{ textAlign: 'center' }}>
              <Link to="/login" className="btn btn-primary btn-sm">Sign In / Create Account</Link>
            </div>
          </div>
        </div>
      </>
    );
  }

  async function handleSave(e) {
    e.preventDefault();
    await updateUserProfile(token, {
      displayName,
      preferredCurrency: currency,
      timezone,
      emailNotifications: emailAlerts,
    });
    setNotice('Profile preferences saved.');
  }

  async function handleDelete() {
    await deleteUserAccount(token);
    await logout();
    navigate('/');
  }

  return (
    <>
      <PageHeader
        title="Account & Profile"
        subtitle="Private SaaS settings and account controls"
        actions={
          <button type="button" className="btn btn-sm" onClick={logout}>
            Sign Out
          </button>
        }
      />
      {notice && <div className="alert alert-success">{notice}</div>}
      <div className="grid-2">
        <form className="card" onSubmit={handleSave}>
          <div className="card-header">
            <h2 className="card-title">Profile Settings</h2>
            <StatusBadge label={profileData?.role || 'USER'} tone="accent" />
          </div>
          <div className="card-body form-grid">
            <label className="form-field">
              <span className="form-label">Email</span>
              <input className="input" value={profileData?.email || ''} disabled />
            </label>
            <label className="form-field">
              <span className="form-label">Display Name</span>
              <input className="input" value={displayName} onChange={(e) => setDisplayName(e.target.value)} />
            </label>
            <div className="form-row">
              <label className="form-field">
                <span className="form-label">Preferred Currency</span>
                <select className="select" value={currency} onChange={(e) => setCurrency(e.target.value)}>
                  <option value="USDT">USDT</option>
                  <option value="INR">INR</option>
                  <option value="USD">USD</option>
                </select>
              </label>
              <label className="form-field">
                <span className="form-label">Timezone</span>
                <input className="input" value={timezone} onChange={(e) => setTimezone(e.target.value)} />
              </label>
            </div>
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 13 }}>
              <input type="checkbox" checked={emailAlerts} onChange={(e) => setEmailAlerts(e.target.checked)} />
              <span>Opt in to email notifications (disabled until email provider is configured)</span>
            </label>
            <button type="submit" className="btn btn-primary btn-sm">Save Preferences</button>
          </div>
        </form>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title text-negative">Account Deletion</h2>
          </div>
          <div className="card-body">
            <p className="text-secondary" style={{ marginTop: 0 }}>
              Deleting your SaaS account removes your profile, sessions, watchlists, notifications, and subscription record.
            </p>
            <button type="button" className="btn btn-danger btn-sm" onClick={() => setDeleteOpen(true)}>
              Delete My Account
            </button>
          </div>
        </div>
      </div>

      <ConfirmDialog
        open={deleteOpen}
        title="Delete SaaS Account?"
        description="This permanently deletes your personal SaaS profile, watchlists, sessions, and notifications."
        confirmLabel="Confirm Delete"
        variant="danger"
        onConfirm={handleDelete}
        onCancel={() => setDeleteOpen(false)}
      />
    </>
  );
}
