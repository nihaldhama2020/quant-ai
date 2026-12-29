import { RotateCcw, ShieldCheck } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import StatusBadge from '../components/StatusBadge';
import { useApp } from '../context/AppContext';
import {
  PRICE_SOURCE_OPTIONS,
  REFRESH_INTERVALS,
  SUPPORTED_TIMEFRAMES,
} from '../utils/constants';
import { formatTimestamp } from '../utils/formatters';

export default function SettingsPage() {
  const {
    apiBaseUrl,
    settings,
    updateSetting,
    openOnboarding,
    lastUpdatedAt,
    connectionState,
    health,
    updaterStatus,
    freshness,
  } = useApp();

  return (
    <>
      <PageHeader
        title="Settings"
        subtitle="Experience mode, theme preferences, onboarding tour, and gateway connection status"
      />

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Experience &amp; Preferences</h2>
            <span className="card-meta">Saved in browser localStorage</span>
          </div>
          <div className="card-body form-grid">
            <div className="form-field">
              <label className="form-label" htmlFor="setting-experience">Experience Mode</label>
              <select
                id="setting-experience"
                className="select"
                value={settings.experienceMode}
                onChange={(e) => updateSetting('experienceMode', e.target.value)}
              >
                <option value="simple">Simple Mode (Default — Beginner Friendly)</option>
                <option value="advanced">Advanced Mode (Full Quant Terminal)</option>
              </select>
            </div>

            <div className="form-field">
              <label className="form-label" htmlFor="setting-theme">Appearance Theme</label>
              <select
                id="setting-theme"
                className="select"
                value={settings.theme}
                onChange={(e) => updateSetting('theme', e.target.value)}
              >
                <option value="obsidian">Obsidian Dark (Default)</option>
                <option value="light">Clean Light</option>
                <option value="slate">Slate Dark</option>
              </select>
            </div>

            <div className="form-field">
              <label className="form-label" htmlFor="setting-timeframe">Default Timeframe</label>
              <select
                id="setting-timeframe"
                className="select mono"
                value={settings.timeframe}
                onChange={(e) => updateSetting('timeframe', e.target.value)}
              >
                {SUPPORTED_TIMEFRAMES.map((tf) => (
                  <option key={tf} value={tf}>{tf}</option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label className="form-label" htmlFor="setting-refresh">Auto-Refresh Interval</label>
              <select
                id="setting-refresh"
                className="select"
                value={settings.refreshIntervalMs}
                onChange={(e) => updateSetting('refreshIntervalMs', Number(e.target.value))}
              >
                {REFRESH_INTERVALS.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label className="form-label" htmlFor="setting-price-source">Default Valuation Price Source</label>
              <select
                id="setting-price-source"
                className="select"
                value={settings.priceSource}
                onChange={(e) => updateSetting('priceSource', e.target.value)}
              >
                {PRICE_SOURCE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            <div style={{ paddingTop: 4 }}>
              <button type="button" className="btn btn-sm" onClick={openOnboarding}>
                <RotateCcw size={13} />
                Replay Welcome Tour
              </button>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Gateway Connection &amp; Safety</h2>
            <StatusBadge label={connectionState.label} tone={connectionState.tone} dot />
          </div>
          <div className="card-body">
            <div className="alert alert-warning">
              <ShieldCheck size={16} style={{ flexShrink: 0, marginTop: 1 }} />
              <span>
                <strong>Paper Trading Mode Only:</strong> This UI communicates solely with the local Java Spring Boot gateway. No API keys, exchange secrets, or live order execution exist.
              </span>
            </div>

            <div className="kv-list">
              <div className="kv-row">
                <span className="text-secondary">API Gateway URL</span>
                <span className="mono">{apiBaseUrl}</span>
              </div>
              <div className="kv-row">
                <span className="text-secondary">Data Delivery</span>
                <span>HTTP Polling (no WebSocket stream)</span>
              </div>
              <div className="kv-row">
                <span className="text-secondary">Last Successful Check</span>
                <span className="mono">{lastUpdatedAt ? formatTimestamp(lastUpdatedAt) : '—'}</span>
              </div>
              <div className="kv-row">
                <span className="text-secondary">Gateway Version</span>
                <span className="mono">{health?.gateway_version || '—'}</span>
              </div>
              <div className="kv-row">
                <span className="text-secondary">AI Engine Status</span>
                <span className="mono">{health?.ai_engine_status || '—'}</span>
              </div>
              <div className="kv-row">
                <span className="text-secondary">Data Freshness</span>
                <StatusBadge label={freshness.label} tone={freshness.tone} dot />
              </div>
              <div className="kv-row">
                <span className="text-secondary">Market Updater Enabled</span>
                <span className="mono">
                  {updaterStatus ? String(updaterStatus.enabled) : '—'}
                </span>
              </div>
              <div className="kv-row">
                <span className="text-secondary">Updater Running</span>
                <span className="mono">
                  {updaterStatus ? String(updaterStatus.running) : '—'}
                </span>
              </div>
              <div className="kv-row">
                <span className="text-secondary">Last Updater Cycle</span>
                <span className="mono">{formatTimestamp(updaterStatus?.last_cycle_at)}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
