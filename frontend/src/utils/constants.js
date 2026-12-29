export const DEFAULT_API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim().replace(/\/+$/, '') || 'http://127.0.0.1:8080';

export const ALLOWED_SYMBOLS = [
  'BTC/USDT',
  'ETH/USDT',
  'BNB/USDT',
  'SOL/USDT',
  'XRP/USDT',
];

// Supported backend timeframes matching market_updater.TIMEFRAME_SECONDS.
export const SUPPORTED_TIMEFRAMES = ['15m', '1h', '4h', '1d'];

export const REFRESH_INTERVALS = [
  { label: 'Manual only', value: 0 },
  { label: '30 seconds', value: 30000 },
  { label: '60 seconds', value: 60000 },
  { label: '2 minutes', value: 120000 },
];

export const ORDER_STATUS_OPTIONS = ['ALL', 'FILLED', 'REJECTED'];
export const SIGNAL_FILTER_OPTIONS = ['ALL', 'LONG', 'SHORT', 'NEUTRAL', 'INSUFFICIENT_DATA'];
export const PRICE_SOURCE_OPTIONS = [
  { label: 'Latest completed candle', value: 'latest_candle' },
  { label: 'Live public ticker', value: 'ticker' },
];
