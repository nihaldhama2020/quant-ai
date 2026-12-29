import { Menu, Moon, RefreshCw, Settings, ShieldCheck, Sun } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useApp } from '../context/AppContext';
import { SUPPORTED_TIMEFRAMES } from '../utils/constants';
import StatusBadge from './StatusBadge';

export default function Topbar() {
  const {
    settings,
    updateSetting,
    isAdvancedMode,
    triggerGlobalRefresh,
    globalRefreshing,
    connectionState,
    setMobileMenuOpen,
  } = useApp();

  const isLight = settings.theme === 'light';

  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          type="button"
          className="menu-btn"
          aria-label="Toggle navigation menu"
          onClick={() => setMobileMenuOpen((prev) => !prev)}
        >
          <Menu size={18} />
        </button>
        <span className="topbar-brand-mobile">QUANT AI</span>

        <div className="mode-switch" role="group" aria-label="Experience mode">
          <button
            type="button"
            className={settings.experienceMode === 'simple' ? 'active' : ''}
            aria-pressed={settings.experienceMode === 'simple'}
            onClick={() => updateSetting('experienceMode', 'simple')}
          >
            Simple
          </button>
          <button
            type="button"
            className={settings.experienceMode === 'advanced' ? 'active' : ''}
            aria-pressed={settings.experienceMode === 'advanced'}
            onClick={() => updateSetting('experienceMode', 'advanced')}
          >
            Advanced
          </button>
        </div>

        <span className="badge badge-warning topbar-hide-sm" title="Simulated paper trading — no real orders">
          <ShieldCheck size={12} />
          <span>Paper Mode</span>
        </span>

        <div className="topbar-hide-sm" title={connectionState.detail}>
          <StatusBadge label={connectionState.label} tone={connectionState.tone} dot />
        </div>
      </div>

      <div className="topbar-right">
        {isAdvancedMode && (
          <select
            className="select select-sm mono"
            aria-label="Selected timeframe"
            value={settings.timeframe}
            onChange={(e) => updateSetting('timeframe', e.target.value)}
          >
            {SUPPORTED_TIMEFRAMES.map((tf) => (
              <option key={tf} value={tf}>
                {tf}
              </option>
            ))}
          </select>
        )}

        <button
          type="button"
          className="btn btn-sm"
          aria-label={isLight ? 'Switch to dark theme' : 'Switch to light theme'}
          title={isLight ? 'Switch to dark theme' : 'Switch to light theme'}
          onClick={() => updateSetting('theme', isLight ? 'obsidian' : 'light')}
        >
          {isLight ? <Moon size={14} /> : <Sun size={14} />}
        </button>

        <button
          type="button"
          className="btn btn-sm"
          onClick={triggerGlobalRefresh}
          title="Refresh data"
          aria-label="Refresh data"
        >
          <RefreshCw size={13} className={globalRefreshing ? 'spin-icon' : ''} />
          <span className="topbar-hide-sm">Refresh</span>
        </button>

        <Link
          to="/settings"
          className="btn btn-sm"
          title="Settings"
          aria-label="Open settings"
        >
          <Settings size={14} />
        </Link>
      </div>
    </header>
  );
}
