import {
  Activity,
  BarChart3,
  BookOpen,
  Bot,
  CandlestickChart as ChartIcon,
  ChevronDown,
  ChevronUp,
  ClipboardList,
  CreditCard,
  HelpCircle,
  History,
  Home,
  Layers,
  Settings,
  ShieldAlert,
  Sparkles,
  User,
  Wallet,
} from 'lucide-react';
import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { useApp } from '../context/AppContext';

const PRIMARY_ITEMS = [
  { to: '/', label: 'Home', icon: Home, end: true },
  { to: '/markets', label: 'Markets', icon: ChartIcon },
  { to: '/ai-insights', label: 'AI Insights', icon: Sparkles },
  { to: '/portfolio', label: 'My Portfolio', icon: Wallet },
  { to: '/learn', label: 'Learn', icon: BookOpen },
];

const ADVANCED_ITEMS = [
  { to: '/signals', label: 'Trading Signals', icon: Activity },
  { to: '/ai-agent', label: 'AI Research Lab', icon: Bot },
  { to: '/positions', label: 'Positions', icon: Layers },
  { to: '/orders', label: 'Orders', icon: ClipboardList },
  { to: '/trades', label: 'Trade History', icon: History },
  { to: '/risk', label: 'Risk Management', icon: ShieldAlert },
];

export default function Sidebar() {
  const { mobileMenuOpen, setMobileMenuOpen, isAdvancedMode } = useApp();
  const [advancedOpen, setAdvancedOpen] = useState(false);

  const showAdvanced = isAdvancedMode || advancedOpen;

  return (
    <>
      <div
        className={`sidebar-backdrop ${mobileMenuOpen ? 'open' : ''}`}
        onClick={() => setMobileMenuOpen(false)}
        aria-hidden="true"
      />
      <aside className={`sidebar ${mobileMenuOpen ? 'open' : ''}`} aria-label="Primary navigation">
        <div className="sidebar-brand">
          <div className="brand-icon" aria-hidden="true">
            <BarChart3 size={18} strokeWidth={2.2} />
          </div>
          <div className="brand-text">
            <span className="brand-title">QUANT AI</span>
            <span className="brand-sub">{isAdvancedMode ? 'Quant Terminal' : 'Crypto Guide'}</span>
          </div>
        </div>

        <nav className="sidebar-nav">
          <div className="nav-section-label">Explore</div>
          {PRIMARY_ITEMS.map((item) => {
            const NavIcon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileMenuOpen(false)}
                className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
              >
                <NavIcon size={17} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}

          <div style={{ marginTop: 8 }}>
            <button
              type="button"
              className="nav-group-toggle"
              aria-expanded={showAdvanced}
              onClick={() => setAdvancedOpen((prev) => !prev)}
              disabled={isAdvancedMode}
            >
              <span>Advanced Workspace</span>
              {!isAdvancedMode && (showAdvanced ? <ChevronUp size={13} /> : <ChevronDown size={13} />)}
            </button>
            {showAdvanced &&
              ADVANCED_ITEMS.map((item) => {
                const NavIcon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMobileMenuOpen(false)}
                    className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
                  >
                    <NavIcon size={16} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
          </div>

          <div style={{ marginTop: 8 }}>
            <div className="nav-section-label">Account &amp; Plans</div>
            <NavLink to="/pricing" onClick={() => setMobileMenuOpen(false)} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
              <CreditCard size={16} />
              <span>Pricing</span>
            </NavLink>
            <NavLink to="/account" onClick={() => setMobileMenuOpen(false)} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
              <User size={16} />
              <span>Account</span>
            </NavLink>
            <NavLink to="/support" onClick={() => setMobileMenuOpen(false)} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
              <HelpCircle size={16} />
              <span>Help &amp; Legal</span>
            </NavLink>
            <NavLink
              to="/settings"
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            >
              <Settings size={16} />
              <span>Settings</span>
            </NavLink>
          </div>
        </nav>

        <div className="sidebar-footer">
          <div className="paper-banner-mini">
            <ShieldAlert size={13} />
            <span>Paper Trading Only</span>
          </div>
          <div>Simulated funds · Zero real money</div>
        </div>
      </aside>
    </>
  );
}
