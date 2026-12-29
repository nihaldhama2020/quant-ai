import { describe, expect, it } from 'vitest';
import { buildSymbolPath, splitSymbol } from '../api/symbolUtils';
import {
  classifyDataFreshness,
  classifyRsi,
  formatCurrency,
  formatPercent,
  formatPrice,
  formatSignedCurrency,
} from '../utils/formatters';

describe('symbolUtils', () => {
  it('splits and builds literal BASE/QUOTE paths', () => {
    expect(splitSymbol(' btc/usdt ')).toEqual({ base: 'BTC', quote: 'USDT' });
    expect(buildSymbolPath('/api/v1/market', 'BTC/USDT')).toBe('/api/v1/market/BTC/USDT');
    expect(buildSymbolPath('/api/v1/paper/positions', 'ETH/USDT', '/close')).toBe(
      '/api/v1/paper/positions/ETH/USDT/close'
    );
  });

  it('rejects malformed symbols', () => {
    expect(() => splitSymbol('BTCUSDT')).toThrow();
    expect(() => splitSymbol('')).toThrow();
  });
});

describe('formatters', () => {
  it('formats currency, signed P&L, prices, and percentages safely', () => {
    expect(formatCurrency(500)).toBe('500.00 USDT');
    expect(formatCurrency(null)).toBe('—');
    expect(formatSignedCurrency(12.5)).toBe('+12.50 USDT');
    expect(formatSignedCurrency(-3.2)).toBe('-3.20 USDT');
    expect(formatPrice(0.81234)).toBe('0.8123');
    expect(formatPercent(2.5, 2, true)).toBe('+2.50%');
  });

  it('classifies RSI thresholds without promising signals', () => {
    expect(classifyRsi(75).label).toBe('Overbought');
    expect(classifyRsi(25).label).toBe('Oversold');
    expect(classifyRsi(50).label).toBe('Neutral Range');
    expect(classifyRsi(null).label).toBe('Unavailable');
  });

  it('classifies updater freshness honestly (never labels stale as live)', () => {
    expect(classifyDataFreshness(null).label).toBe('Unavailable');
    expect(
      classifyDataFreshness({ enabled: true, running: true, symbols: [{ lag_candles: 0, empty_db: false }] }).label
    ).toBe('Current');
    expect(
      classifyDataFreshness({ enabled: false, running: false, symbols: [{ lag_candles: 3, empty_db: false }] }).label
    ).toBe('Delayed');
    expect(
      classifyDataFreshness({ enabled: false, running: false, symbols: [{ lag_candles: 11, empty_db: false }] }).label
    ).toBe('Stale');
  });
});
