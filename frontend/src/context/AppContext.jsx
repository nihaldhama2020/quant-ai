import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { getGatewayHealth, getUpdaterStatus } from '../api/quantApi';
import { usePollingQuery } from '../hooks/usePollingQuery';
import { useRealtimeMarket } from '../hooks/useRealtimeMarket';
import { DEFAULT_API_BASE_URL } from '../utils/constants';
import { classifyDataFreshness } from '../utils/formatters';

const STORAGE_KEY = 'quant_ai_settings_v1';

const DEFAULT_SETTINGS = {
  timeframe: '15m',
  refreshIntervalMs: 60000,
  priceSource: 'latest_candle',
  theme: 'obsidian',
  experienceMode: 'simple',
  onboardingCompleted: false,
};

function loadSettings() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_SETTINGS;
    const parsed = JSON.parse(raw);
    return {
      timeframe: ['15m', '1h', '4h', '1d'].includes(parsed.timeframe) ? parsed.timeframe : '15m',
      refreshIntervalMs: Number.isFinite(parsed.refreshIntervalMs) ? parsed.refreshIntervalMs : 60000,
      priceSource: parsed.priceSource === 'ticker' ? 'ticker' : 'latest_candle',
      theme: ['obsidian', 'slate', 'light'].includes(parsed.theme) ? parsed.theme : 'obsidian',
      experienceMode: parsed.experienceMode === 'advanced' ? 'advanced' : 'simple',
      onboardingCompleted: Boolean(parsed.onboardingCompleted),
    };
  } catch {
    return DEFAULT_SETTINGS;
  }
}

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [settings, setSettings] = useState(loadSettings);
  const [refreshTick, setRefreshTick] = useState(0);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [onboardingOpen, setOnboardingOpen] = useState(() => !loadSettings().onboardingCompleted);
  const [lastUpdatedAt, setLastUpdatedAt] = useState(null);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    } catch {
      // Ignore storage quota errors in private browsing.
    }
    document.documentElement.dataset.theme = settings.theme;
  }, [settings]);

  const updateSetting = useCallback((key, value) => {
    setSettings((prev) => ({ ...prev, [key]: value }));
  }, []);

  const triggerGlobalRefresh = useCallback(() => {
    setRefreshTick((t) => t + 1);
  }, []);

  const openOnboarding = useCallback(() => {
    setOnboardingOpen(true);
  }, []);

  const completeOnboarding = useCallback(() => {
    setOnboardingOpen(false);
    setSettings((prev) => ({ ...prev, onboardingCompleted: true }));
  }, []);

  const healthQuery = usePollingQuery(
    ({ signal }) => getGatewayHealth({ signal }),
    { intervalMs: settings.refreshIntervalMs || 60000, deps: [refreshTick] }
  );

  const updaterQuery = usePollingQuery(
    ({ signal }) => getUpdaterStatus({ timeframe: settings.timeframe, signal }),
    { intervalMs: settings.refreshIntervalMs || 60000, deps: [settings.timeframe, refreshTick] }
  );

  const realtime = useRealtimeMarket({ enabled: settings.refreshIntervalMs > 0 });

  useEffect(() => {
    if (healthQuery.data && !healthQuery.error) {
      setLastUpdatedAt(new Date().toISOString());
    }
  }, [healthQuery.data, healthQuery.error]);

  const freshness = useMemo(
    () => classifyDataFreshness(updaterQuery.data),
    [updaterQuery.data]
  );

  const connectionState = useMemo(() => {
    if (healthQuery.error) {
      return { label: 'Disconnected', tone: 'negative', detail: healthQuery.error.message };
    }
    if (healthQuery.refreshing || updaterQuery.refreshing) {
      return { label: 'Updating', tone: 'accent', detail: 'Checking latest gateway status…' };
    }
    if (!healthQuery.data) {
      return { label: 'Updating', tone: 'neutral', detail: 'Connecting to Java gateway…' };
    }
    if (healthQuery.data.status === 'healthy') {
      if (freshness.label === 'Current') {
        return { label: 'Live', tone: 'positive', detail: 'Gateway healthy & candles current' };
      }
      if (freshness.label === 'Delayed') {
        return { label: 'Delayed', tone: 'warning', detail: freshness.detail };
      }
      if (freshness.label === 'Stale') {
        return { label: 'Stale', tone: 'warning', detail: freshness.detail };
      }
      return { label: 'Connected', tone: 'positive', detail: 'Gateway & AI engine healthy' };
    }
    return {
      label: 'Degraded',
      tone: 'warning',
      detail: healthQuery.data.message || 'AI engine degraded',
    };
  }, [healthQuery.data, healthQuery.error, healthQuery.refreshing, updaterQuery.refreshing, freshness]);

  const isSimpleMode = settings.experienceMode === 'simple';
  const isAdvancedMode = settings.experienceMode === 'advanced';

  const value = useMemo(
    () => ({
      apiBaseUrl: DEFAULT_API_BASE_URL,
      settings,
      updateSetting,
      isSimpleMode,
      isAdvancedMode,
      refreshTick,
      triggerGlobalRefresh,
      mobileMenuOpen,
      setMobileMenuOpen,
      onboardingOpen,
      openOnboarding,
      completeOnboarding,
      lastUpdatedAt,
      health: healthQuery.data,
      healthError: healthQuery.error,
      updaterStatus: updaterQuery.data,
      freshness,
      realtime,
      connectionState,
      globalRefreshing: healthQuery.refreshing || updaterQuery.refreshing,
    }),
    [
      settings,
      updateSetting,
      isSimpleMode,
      isAdvancedMode,
      refreshTick,
      triggerGlobalRefresh,
      mobileMenuOpen,
      onboardingOpen,
      openOnboarding,
      completeOnboarding,
      lastUpdatedAt,
      healthQuery.data,
      healthQuery.error,
      healthQuery.refreshing,
      updaterQuery.data,
      updaterQuery.refreshing,
      freshness,
      realtime,
      connectionState,
    ]
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
