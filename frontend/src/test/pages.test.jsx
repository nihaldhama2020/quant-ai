import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AppLayout } from '../App';
import * as quantApi from '../api/quantApi';
import { AppProvider } from '../context/AppContext';

vi.mock('../api/quantApi', () => ({
  getGatewayHealth: vi.fn(),
  getUpdaterStatus: vi.fn(),
  getDashboardSummary: vi.fn(),
  getMarkets: vi.fn(),
  getMarketTicker: vi.fn(),
  getHistoricalData: vi.fn(),
  getIndicators: vi.fn(),
  getSignal: vi.fn(),
  scanSignals: vi.fn(),
  getPaperPortfolio: vi.fn(),
  getPaperPositions: vi.fn(),
  getPaperOrders: vi.fn(),
  getPaperTrades: vi.fn(),
  getPaperEquityCurve: vi.fn(),
  getPaperRiskStatus: vi.fn(),
  submitPaperOrder: vi.fn(),
  submitPaperOrderFromSignal: vi.fn(),
  closePaperPosition: vi.fn(),
  resetPaperPortfolio: vi.fn(),
  resetPaperHalt: vi.fn(),
  getAgentStatus: vi.fn(),
  getAgentAnalysis: vi.fn(),
  getAgentStrategies: vi.fn(),
  getAgentHistory: vi.fn(),
  getAgentMonitoring: vi.fn(),
  getAgentChatHistory: vi.fn(),
}));

const LIMITS = {
  min_order_usdt: 10.0,
  max_position_usdt: 1000.0,
  max_position_pct: 20.0,
  max_open_positions: 5,
  max_total_exposure_pct: 60.0,
  max_daily_loss_pct: 3.0,
  max_drawdown_pct: 10.0,
  max_slippage_bps: 100.0,
};

const PORTFOLIO = {
  id: 1,
  name: 'default',
  mode: 'paper-trading',
  base_currency: 'USDT',
  initial_capital: 500.0,
  cash_balance: 450.0,
  positions_value: 50.0,
  total_equity: 500.0,
  peak_equity: 500.0,
  realized_pnl: 0.0,
  gross_unrealized_pnl: 0.0,
  unrealized_pnl: -0.05,
  open_entry_fees: 0.05,
  total_fees_paid: 0.05,
  open_positions_count: 1,
  exposure_percent: 10.0,
  drawdown_percent: 0.0,
  daily_loss_date: '2026-12-28',
  daily_start_equity: 500.0,
  daily_loss_percent: 0.0,
  daily_loss_halted: false,
  trading_halted: false,
  halt_reason: null,
  limits: LIMITS,
  updated_at: '2026-12-28T18:00:00',
};

const POSITION = {
  id: 1,
  symbol: 'BTC/USDT',
  side: 'LONG',
  quantity: 0.001,
  avg_entry_price: 50000.0,
  cost_basis: 50.0,
  entry_fee_paid: 0.05,
  mark_price: 50000.0,
  market_value: 50.0,
  gross_unrealized_pnl: 0.0,
  unrealized_pnl: -0.05,
  unrealized_pnl_percent: -0.1,
  stop_loss_price: null,
  take_profit_price: null,
  opened_at: '2026-12-28T18:00:00',
  updated_at: '2026-12-28T18:00:00',
};

const RISK = {
  portfolio_name: 'default',
  trading_halted: false,
  daily_loss_halted: false,
  halt_reason: null,
  open_positions_count: 1,
  exposure_percent: 10.0,
  daily_loss_percent: 0.0,
  drawdown_percent: 0.0,
  limits: LIMITS,
};

const MARKETS = {
  'BTC/USDT': { last_price: 50000.0, change_percent: 1.5, high_24h: 51000.0, low_24h: 49000.0, volume_24h: 1e8 },
  'ETH/USDT': { last_price: 1600.0, change_percent: -2.1, high_24h: 1650.0, low_24h: 1580.0, volume_24h: 5e7 },
};

const SIGNALS = {
  timeframe: '15m',
  total_coins: 2,
  results: [
    {
      symbol: 'BTC/USDT',
      signal: 'LONG',
      reason: 'Bullish trend with strong RSI momentum',
      price: 50000.0,
      rsi: 67.2,
      ema_20: 49800.0,
      ema_50: 49400.0,
      macd: 45.1,
      macd_signal: 30.2,
      atr: 180.0,
      candle_timestamp: '2026-12-28T15:15:00',
    },
    {
      symbol: 'ETH/USDT',
      signal: 'INSUFFICIENT_DATA',
      reason: 'Not enough saved candles',
    },
  ],
};

const UPDATER = {
  enabled: false,
  running: false,
  timeframe: '15m',
  interval_seconds: 60,
  max_backfill_days: 7,
  started_at: null,
  last_cycle_at: null,
  symbols: [
    { symbol: 'BTC/USDT', latest_candle_ts: '2026-12-28T15:15:00', lag_candles: 11, empty_db: false },
  ],
};

function renderRoute(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppProvider>
        <AppLayout />
      </AppProvider>
    </MemoryRouter>
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.clear();
  window.localStorage.setItem(
    'quant_ai_settings_v1',
    JSON.stringify({ experienceMode: 'advanced', onboardingCompleted: true, theme: 'obsidian', timeframe: '15m', refreshIntervalMs: 60000, priceSource: 'latest_candle' })
  );
  quantApi.getAgentStatus.mockResolvedValue({
    mode: 'ANALYSIS',
    running: false,
    llm: { chat_mode: 'deterministic' },
    memory_summary: { total_experiments_stored: 0, validated_count: 0, candidate_count: 0, rejected_count: 0, insufficient_count: 0 },
    latest_run: null,
  });
  quantApi.getAgentAnalysis.mockResolvedValue({
    symbols: {
      'BTC/USDT': {
        regime: { primary_regime: 'BEARISH_TREND', volatility_regime: 'NORMAL_VOLATILITY', explanation: 'Bearish slope' },
        indicators: { rsi_14: 43.2, atr_pct: 0.85 },
      },
    },
  });
  quantApi.getAgentStrategies.mockResolvedValue({ total: 0, strategies: [] });
  quantApi.getAgentHistory.mockResolvedValue({ runs: [] });
  quantApi.getAgentMonitoring.mockResolvedValue({
    paper_equity: 500, paper_realized_pnl: 0, paper_unrealized_pnl: 0, paper_drawdown_pct: 0, paper_daily_loss_pct: 0,
    paper_trade_count: 0, paper_profit_factor: null, alerts: [], recommendation: 'No completed trades yet.', note: 'Separate.',
  });
  quantApi.getAgentChatHistory.mockResolvedValue({ messages: [] });
  quantApi.getGatewayHealth.mockResolvedValue({
    status: 'healthy',
    gateway_version: '0.1.0',
    ai_engine_status: 'healthy',
    mode: 'paper-trading',
  });
  quantApi.getUpdaterStatus.mockResolvedValue(UPDATER);
  quantApi.getDashboardSummary.mockResolvedValue({
    status: 'ok',
    mode: 'paper-trading',
    timeframe: '15m',
    price_source: 'latest_candle',
    available_sections: 6,
    failed_sections: 0,
    sections: {
      portfolio: { status: 'ok', data: PORTFOLIO },
      positions: { status: 'ok', data: [POSITION] },
      risk_status: { status: 'ok', data: RISK },
      markets: { status: 'ok', data: MARKETS },
      signals: { status: 'ok', data: SIGNALS },
      updater_status: { status: 'ok', data: UPDATER },
    },
  });
  quantApi.getMarkets.mockResolvedValue(MARKETS);
  quantApi.getHistoricalData.mockResolvedValue({
    symbol: 'BTC/USDT',
    timeframe: '15m',
    total: 2,
    candles: [
      { timestamp: '2026-12-28T15:00:00', open: 49900, high: 50100, low: 49800, close: 50000, volume: 10 },
      { timestamp: '2026-12-28T15:15:00', open: 50000, high: 50200, low: 49950, close: 50100, volume: 12 },
    ],
  });
  quantApi.getIndicators.mockResolvedValue({
    symbol: 'BTC/USDT',
    timeframe: '15m',
    candle_timestamp: '2026-12-28T15:15:00',
    price: 50100,
    ema_20: 49900,
    ema_50: 49700,
    rsi_14: 67.2,
    macd: 45.1,
    macd_signal: 30.2,
    atr_14: 180.0,
  });
  quantApi.scanSignals.mockResolvedValue(SIGNALS);
  quantApi.getPaperPortfolio.mockResolvedValue(PORTFOLIO);
  quantApi.getPaperPositions.mockResolvedValue([POSITION]);
  quantApi.getPaperOrders.mockResolvedValue([]);
  quantApi.getPaperTrades.mockResolvedValue([]);
  quantApi.getPaperEquityCurve.mockResolvedValue([]);
  quantApi.getPaperRiskStatus.mockResolvedValue(RISK);
});

describe('Frontend routes and safety contracts', () => {
  it.each([
    ['/', 'Dashboard'],
    ['/markets', 'Markets'],
    ['/signals', 'Trading Signals'],
    ['/portfolio', 'Paper Trading'],
    ['/positions', 'Positions'],
    ['/orders', 'Orders'],
    ['/trades', 'Trade History'],
    ['/risk', 'Risk Management'],
    ['/settings', 'Settings'],
  ])('renders %s without firing any POST request on load', async (route, heading) => {
    renderRoute(route);
    expect(await screen.findByRole('heading', { name: heading })).toBeInTheDocument();
    expect(quantApi.submitPaperOrder).not.toHaveBeenCalled();
    expect(quantApi.submitPaperOrderFromSignal).not.toHaveBeenCalled();
    expect(quantApi.closePaperPosition).not.toHaveBeenCalled();
    expect(quantApi.resetPaperPortfolio).not.toHaveBeenCalled();
    expect(quantApi.resetPaperHalt).not.toHaveBeenCalled();
  });

  it('shows unavailable banner instead of fabricated zeros when portfolio section fails', async () => {
    quantApi.getDashboardSummary.mockResolvedValueOnce({
      status: 'degraded',
      available_sections: 5,
      failed_sections: 1,
      sections: {
        portfolio: { status: 'error', error_code: 'AI_ENGINE_ERROR', error_detail: 'Unavailable' },
        positions: { status: 'ok', data: [] },
        risk_status: { status: 'ok', data: RISK },
        markets: { status: 'ok', data: MARKETS },
        signals: { status: 'ok', data: SIGNALS },
        updater_status: { status: 'ok', data: UPDATER },
      },
    });
    renderRoute('/');
    expect(await screen.findByText(/Portfolio section unavailable/i)).toBeInTheDocument();
    expect(screen.getAllByText(/AI_ENGINE_ERROR/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByText('500.00 USDT')).not.toBeInTheDocument();
    expect(screen.queryByText('0.00 USDT')).not.toBeInTheDocument();
  });

  it('requires confirmation dialog before submitting a manual paper order', async () => {
    quantApi.submitPaperOrder.mockResolvedValueOnce({
      order: { id: 10, side: 'BUY', symbol: 'BTC/USDT', execution_price: 50025, fee_amount: 0.05 },
    });
    renderRoute('/portfolio');
    const reviewBtn = await screen.findByRole('button', { name: /Review Simulated BUY Order/i });
    fireEvent.click(reviewBtn);

    expect(quantApi.submitPaperOrder).not.toHaveBeenCalled();
    expect(screen.getByRole('dialog')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Submit BUY Order/i }));
    await waitFor(() => expect(quantApi.submitPaperOrder).toHaveBeenCalledTimes(1));
    expect(await screen.findByText(/Order #10 FILLED/i)).toBeInTheDocument();
  });

  it('requires confirmation dialog before closing a position', async () => {
    quantApi.closePaperPosition.mockResolvedValueOnce({ trade: { net_pnl: 2.5 } });
    renderRoute('/positions');
    const closeBtn = await screen.findByRole('button', { name: /^Close$/i });
    fireEvent.click(closeBtn);

    expect(quantApi.closePaperPosition).not.toHaveBeenCalled();
    expect(screen.getByRole('dialog')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Close Position/i }));
    await waitFor(() => expect(quantApi.closePaperPosition).toHaveBeenCalledTimes(1));
  });

  it('displays Not available from API for missing fee/slippage defaults on Risk page', async () => {
    renderRoute('/risk');
    expect(await screen.findByText(/Default Trading Fee Rate/i)).toBeInTheDocument();
    expect(screen.getAllByText('Not available from API').length).toBeGreaterThanOrEqual(2);
  });

  it('defaults new users to Simple Mode with Onboarding modal and switches cleanly to Advanced Mode', async () => {
    window.localStorage.clear();
    renderRoute('/');
    // Onboarding modal appears on first visit
    expect(await screen.findByText('Welcome to QUANT AI')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Skip onboarding/i }));

    // Simple Mode Home answers beginner questions without technical clutter
    expect(await screen.findByRole('heading', { name: 'Home' })).toBeInTheDocument();
    expect(screen.getByText('AI Market Summary')).toBeInTheDocument();
    expect(screen.getByText('Market Watchlist')).toBeInTheDocument();
    expect(screen.getByText('My Paper Portfolio')).toBeInTheDocument();

    // Switch to Advanced Mode via topbar button
    fireEvent.click(screen.getByRole('button', { name: 'Advanced' }));
    expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument();

    // Switch to Light theme via topbar button
    fireEvent.click(screen.getByRole('button', { name: /Switch to light theme/i }));
    expect(document.documentElement.dataset.theme).toBe('light');
  });

  it('renders /learn interactive academy and /ai-insights in Simple Mode', async () => {
    window.localStorage.setItem(
      'quant_ai_settings_v1',
      JSON.stringify({ experienceMode: 'simple', onboardingCompleted: true, theme: 'obsidian', timeframe: '15m', refreshIntervalMs: 60000, priceSource: 'latest_candle' })
    );
    renderRoute('/learn');
    expect(await screen.findByRole('heading', { name: 'Learn' })).toBeInTheDocument();
    expect(screen.getByText('Interactive RSI Explainer')).toBeInTheDocument();
    expect(screen.getByText('Plain-Language Glossary')).toBeInTheDocument();
  });
});
