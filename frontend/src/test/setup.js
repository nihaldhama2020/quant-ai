import '@testing-library/jest-dom';
import { vi } from 'vitest';

// Mock ResizeObserver for jsdom (used by Recharts & TradingView Lightweight Charts).
if (typeof globalThis.ResizeObserver === 'undefined') {
  globalThis.ResizeObserver = class ResizeObserver {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
}

// Mock lightweight-charts canvas rendering in jsdom while keeping component contracts intact.
vi.mock('lightweight-charts', () => ({
  ColorType: { Solid: 'solid' },
  CandlestickSeries: 'CandlestickSeries',
  createChart: () => ({
    addSeries: () => ({ setData: vi.fn() }),
    timeScale: () => ({ fitContent: vi.fn() }),
    applyOptions: vi.fn(),
    remove: vi.fn(),
  }),
}));
