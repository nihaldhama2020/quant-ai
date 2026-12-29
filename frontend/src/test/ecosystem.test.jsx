import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AppLayout } from '../App';
import * as saasApi from '../api/saasApi';
import { AppProvider } from '../context/AppContext';
import { AuthProvider } from '../context/AuthContext';

vi.mock('../api/saasApi', () => ({
  getBillingPlans: vi.fn(),
  registerUser: vi.fn(),
  loginUser: vi.fn(),
  logoutUser: vi.fn(),
  requestPasswordReset: vi.fn(),
  startSandboxCheckout: vi.fn(),
}));

vi.mock('../api/quantApi', () => ({
  getGatewayHealth: vi.fn().mockResolvedValue({ status: 'healthy' }),
  getUpdaterStatus: vi.fn().mockResolvedValue({ enabled: false, running: false, symbols: [] }),
}));

function renderEcosystem(path) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider>
        <AppProvider>
          <AppLayout />
        </AppProvider>
      </AuthProvider>
    </MemoryRouter>
  );
}

describe('Global SaaS ecosystem flows', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.localStorage.setItem(
      'quant_ai_settings_v1',
      JSON.stringify({ experienceMode: 'simple', onboardingCompleted: true, theme: 'obsidian', timeframe: '15m', refreshIntervalMs: 60000, priceSource: 'latest_candle' })
    );
    saasApi.getBillingPlans.mockResolvedValue({
      pricing_status: 'configurable_hypotheses_not_live',
      plans: [
        { code: 'FREE', displayName: 'Free', monthlyPriceInr: 0, monthlyPriceUsd: 0, customPricing: false, highlights: ['3 watchlists'] },
        { code: 'PRO', displayName: 'Pro', monthlyPriceInr: 499, monthlyPriceUsd: 12, customPricing: false, highlights: ['Strategy comparison'] },
      ],
    });
    saasApi.requestPasswordReset.mockResolvedValue({
      accepted: true,
      message: 'If an account exists for that email, password reset instructions have been prepared.',
    });
  });

  it('toggles India (INR) and Global (USD) pricing hypotheses cleanly', async () => {
    renderEcosystem('/pricing');
    expect(await screen.findByText('₹499/mo')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Global ($)' }));
    expect(await screen.findByText('$12/mo')).toBeInTheDocument();
  });

  it('persists Academy lesson progress locally', async () => {
    window.localStorage.removeItem('quant_ai_academy_progress_v1');
    renderEcosystem('/learn');
    expect(await screen.findByText('QUANT AI Academy Progress')).toBeInTheDocument();
    const markBtns = screen.getAllByRole('button', { name: /Mark Complete/i });
    fireEvent.click(markBtns[0]);
    await waitFor(() => {
      expect(screen.getByText(/1 \/ 12 lessons/i)).toBeInTheDocument();
    });
  });

  it('shows anti-enumeration message on forgot-password request', async () => {
    renderEcosystem('/login');
    fireEvent.click(await screen.findByRole('button', { name: /Forgot password\?/i }));
    fireEvent.change(screen.getByPlaceholderText('you@example.com'), { target: { value: 'test@example.com' } });
    fireEvent.click(screen.getByRole('button', { name: /Request Password Reset/i }));
    expect(await screen.findByText(/If an account exists for that email/i)).toBeInTheDocument();
  });
});
