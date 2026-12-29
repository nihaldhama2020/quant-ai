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
  startAgentResearch: vi.fn(),
  pauseAgentResearch: vi.fn(),
  resumeAgentResearch: vi.fn(),
  cancelAgentResearch: vi.fn(),
  getAgentHistory: vi.fn(),
  getAgentStrategies: vi.fn(),
  compareAgentStrategies: vi.fn(),
  getAgentStrategyDetail: vi.fn(),
  getAgentMonitoring: vi.fn(),
  getAgentReport: vi.fn(),
  sendAgentChat: vi.fn(),
  getAgentChatHistory: vi.fn(),
}));

const MOCK_STATUS = {
  agent_name: 'QUANT AI Research Agent',
  mode: 'ANALYSIS',
  job_status: 'IDLE',
  running: false,
  paused: false,
  paper_trading_only: true,
  auto_execution_enabled: false,
  llm: { llm_configured: false, chat_mode: 'deterministic' },
  memory_summary: {
    total_experiments_stored: 1,
    validated_count: 0,
    candidate_count: 1,
    rejected_count: 0,
    insufficient_count: 0,
    best_strategy: {
      id: 1,
      strategy_name: 'MACD Histogram Zero-Cross',
      strategy_family: 'macd_confirmation',
      timeframe: '1h',
      oos_profit_factor: 1.2942,
      oos_trade_count: 55,
      acceptance_status: 'RESEARCH CANDIDATE',
    },
  },
};

const MOCK_STRATEGIES = {
  total: 1,
  strategies: [
    {
      id: 1,
      strategy_family: 'macd_confirmation',
      strategy_name: 'MACD Histogram Zero-Cross',
      hypothesis: 'MACD zero-cross in uptrend captures continuation.',
      entry_rules: 'MACD hist > 0',
      exit_rules: 'MACD hist < 0',
      timeframe: '1h',
      params: { trend_ema: 50 },
      is_profit_factor: 0.6577,
      val_profit_factor: 0.4056,
      oos_profit_factor: 1.2942,
      oos_net_return_pct: 0.4774,
      oos_max_drawdown_pct: 0.4549,
      oos_win_rate_pct: 30.91,
      oos_trade_count: 55,
      acceptance_status: 'RESEARCH CANDIDATE',
      recommendation: 'Remains RESEARCH CANDIDATE pending WF stability.',
      rejection_reasons: [],
      walk_forward: { windows: [{ window: 1, profit_factor: 1.24, trade_count: 42, win_rate_pct: 28.5, net_profit: 14.3 }] },
    },
  ],
};

describe('AI Research Agent page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem(
      'quant_ai_settings_v1',
      JSON.stringify({ experienceMode: 'advanced', onboardingCompleted: true, theme: 'obsidian', timeframe: '15m', refreshIntervalMs: 60000, priceSource: 'latest_candle' })
    );
    quantApi.getGatewayHealth.mockResolvedValue({ status: 'healthy' });
    quantApi.getUpdaterStatus.mockResolvedValue({ enabled: false, running: false, symbols: [] });
    quantApi.getAgentStatus.mockResolvedValue(MOCK_STATUS);
    quantApi.getAgentStrategies.mockResolvedValue(MOCK_STRATEGIES);
    quantApi.getAgentHistory.mockResolvedValue({
      runs: [
        {
          id: '1ba5c66bee484545',
          mode: 'RESEARCH',
          status: 'COMPLETED',
          total_experiments: 30,
          skipped_duplicates: 0,
          validated_count: 0,
          candidate_count: 2,
          created_at: '2026-12-28T19:00:00',
        },
      ],
    });
    quantApi.getAgentMonitoring.mockResolvedValue({
      paper_equity: 500.0,
      paper_realized_pnl: 0.0,
      paper_unrealized_pnl: 0.0,
      paper_drawdown_pct: 0.0,
      paper_daily_loss_pct: 0.0,
      paper_trade_count: 0,
      paper_profit_factor: null,
      expected_oos_pf: 1.2942,
      deterioration_detected: false,
      alerts: [],
      recommendation: 'No completed forward paper trades yet.',
      note: 'Forward paper-trading metrics are strictly separate.',
    });
    quantApi.getAgentChatHistory.mockResolvedValue({ messages: [] });
    quantApi.getAgentAnalysis.mockResolvedValue({
      symbols: {
        'BTC/USDT': {
          regime: { primary_regime: 'BULLISH_TREND', volatility_regime: 'NORMAL_VOLATILITY', explanation: 'EMA spread positive.' },
          indicators: { rsi_14: 61.2, atr_pct: 0.85 },
        },
      },
    });
    quantApi.sendAgentChat.mockResolvedValue({
      reply: 'Baseline PF was 0.356 due to fee drag on 15m.',
      mode: 'deterministic',
      tools_used: ['explain_baseline'],
      message: {
        id: 2,
        role: 'assistant',
        mode: 'deterministic',
        tools_used: ['explain_baseline'],
        content: 'Baseline PF was 0.356 due to fee drag on 15m.',
        created_at: '2026-12-28T19:05:00',
      },
    });
  });

  it('renders /ai-agent without auto-starting research or submitting paper orders', async () => {
    render(
      <MemoryRouter initialEntries={['/ai-agent']}>
        <AppProvider>
          <AppLayout />
        </AppProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AI Quant Research Agent')).toBeInTheDocument();
    });

    expect(screen.getByText('MACD Histogram Zero-Cross')).toBeInTheDocument();
    expect(screen.getAllByText('1.29').length).toBeGreaterThan(0);
    expect(screen.getByText('RESEARCH CANDIDATE')).toBeInTheDocument();
    expect(screen.getByText('Metric Separation Policy:')).toBeInTheDocument();
    expect(quantApi.startAgentResearch).not.toHaveBeenCalled();
    expect(quantApi.submitPaperOrder).not.toHaveBeenCalled();
  });

  it('requires confirmation modal before starting research job', async () => {
    quantApi.startAgentResearch.mockResolvedValue({ id: 'newrun' });
    render(
      <MemoryRouter initialEntries={['/ai-agent']}>
        <AppProvider>
          <AppLayout />
        </AppProvider>
      </MemoryRouter>
    );

    await waitFor(() => screen.getByRole('button', { name: /Start Research/i }));
    fireEvent.click(screen.getByRole('button', { name: /Start Research/i }));
    expect(quantApi.startAgentResearch).not.toHaveBeenCalled();
    expect(screen.getByText('Start Bounded Research Job?')).toBeInTheDocument();

    const confirmButtons = screen.getAllByRole('button', { name: /Start Research/i });
    fireEvent.click(confirmButtons[confirmButtons.length - 1]);
    await waitFor(() => {
      expect(quantApi.startAgentResearch).toHaveBeenCalledTimes(1);
    });
  });

  it('sends deterministic chat question and displays tool attribution', async () => {
    render(
      <MemoryRouter initialEntries={['/ai-agent']}>
        <AppProvider>
          <AppLayout />
        </AppProvider>
      </MemoryRouter>
    );

    await waitFor(() => screen.getByText('QUANT AI Research Assistant'));
    fireEvent.click(screen.getByRole('button', { name: /Why did the baseline strategy lose money\?/i }));

    await waitFor(() => {
      expect(quantApi.sendAgentChat).toHaveBeenCalledWith({
        question: 'Why did the baseline strategy lose money?',
        session_id: 'default',
      });
    });
    expect(await screen.findByText(/Baseline PF was 0.356/i)).toBeInTheDocument();
  });
});
