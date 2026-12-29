import { useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { requestPasswordReset } from '../api/saasApi';
import PageHeader from '../components/PageHeader';
import { useAuth } from '../context/AuthContext';

export default function AuthPage({ defaultMode = 'login' }) {
  const [mode, setMode] = useState(defaultMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const { login, register } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      if (mode === 'forgot') {
        const res = await requestPasswordReset(email);
        setSuccess(res?.message || 'If an account exists for that email, reset instructions have been prepared.');
      } else if (mode === 'login') {
        await login(email, password);
        setSuccess('Signed in successfully.');
        navigate('/account');
      } else {
        await register(email, password, displayName);
        setSuccess('Account created! Your private paper-trading workspace is ready.');
        navigate('/account');
      }
    } catch (err) {
      setError(err?.response?.data?.detail || err?.response?.data?.message || err?.message || 'Authentication failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        title={mode === 'login' ? 'Sign In' : 'Create Account'}
        subtitle="Optional private SaaS account for personal watchlists, billing, and isolated paper portfolios"
      />
      <div className="card" style={{ maxWidth: 460 }}>
        <div className="card-header">
          <div className="segmented" style={{ width: '100%' }}>
            <button type="button" className={mode === 'login' ? 'active' : ''} onClick={() => setMode('login')}>
              Sign In
            </button>
            <button type="button" className={mode === 'register' ? 'active' : ''} onClick={() => setMode('register')}>
              Create Account
            </button>
          </div>
        </div>
        <form className="card-body form-grid" onSubmit={handleSubmit}>
          {mode === 'register' && (
            <label className="form-field">
              <span className="form-label">Display Name</span>
              <input
                className="input"
                type="text"
                required
                minLength={2}
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Your name"
              />
            </label>
          )}
          <label className="form-field">
            <span className="form-label">Email Address</span>
            <input
              className="input"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          </label>
          {mode !== 'forgot' && (
            <label className="form-field">
              <span className="form-label">Password (min. 8 characters)</span>
              <input
                className="input"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </label>
          )}
          {error && <div className="alert alert-error" style={{ marginBottom: 0 }}>{error}</div>}
          {success && <div className="alert alert-success" style={{ marginBottom: 0 }}>{success}</div>}
          <button type="submit" className="btn btn-primary" disabled={busy}>
            {busy
              ? 'Please wait…'
              : mode === 'forgot'
                ? 'Request Password Reset'
                : mode === 'login'
                  ? 'Sign In'
                  : 'Create Private Account'}
          </button>
          {mode === 'login' && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                setError(null);
                setSuccess(null);
                setMode('forgot');
              }}
            >
              Forgot password?
            </button>
          )}
          <div className="card-meta" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <ShieldCheck size={14} className="text-positive" />
            <span>Passwords are salted and PBKDF2-hashed. Paper trading only — no bank or card details required.</span>
          </div>
        </form>
      </div>
    </>
  );
}
