export function formatCurrency(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—';
  }
  const num = Number(value);
  return `${num.toLocaleString('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })} USDT`;
}

export function formatPrice(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—';
  }
  const num = Number(value);
  const abs = Math.abs(num);
  let digits = 2;
  if (abs < 1) digits = 4;
  else if (abs < 10) digits = 4;
  else if (abs < 100) digits = 3;
  return num.toLocaleString('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function formatSignedCurrency(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—';
  }
  const num = Number(value);
  const prefix = num > 0 ? '+' : '';
  return `${prefix}${formatCurrency(num, digits)}`;
}

export function formatPercent(value, digits = 2, signed = false) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—';
  }
  const num = Number(value);
  const prefix = signed && num > 0 ? '+' : '';
  return `${prefix}${num.toFixed(digits)}%`;
}

export function formatQuantity(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—';
  }
  const num = Number(value);
  if (num === 0) return '0';
  if (Math.abs(num) < 0.01) return num.toFixed(6);
  if (Math.abs(num) < 1) return num.toFixed(5);
  return num.toFixed(4);
}

export function formatCompactVolume(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—';
  }
  const num = Number(value);
  if (num >= 1e9) return `${(num / 1e9).toFixed(2)}B`;
  if (num >= 1e6) return `${(num / 1e6).toFixed(2)}M`;
  if (num >= 1e3) return `${(num / 1e3).toFixed(2)}K`;
  return num.toFixed(2);
}

export function formatTimestamp(value) {
  if (!value) return '—';
  const normalized = typeof value === 'string' && !/[zZ]|[+-]\d{2}:\d{2}$/.test(value)
    ? `${value}Z`
    : value;
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
}

export function formatShortTime(value) {
  if (!value) return '—';
  const normalized = typeof value === 'string' && !/[zZ]|[+-]\d{2}:\d{2}$/.test(value)
    ? `${value}Z`
    : value;
  const date = new Date(normalized);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toISOString().slice(5, 16).replace('T', ' ');
}

export function pnlClass(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return 'text-secondary';
  }
  const num = Number(value);
  if (num > 0) return 'text-positive';
  if (num < 0) return 'text-negative';
  return 'text-secondary';
}

export function classifyRsi(rsi) {
  if (rsi === null || rsi === undefined || Number.isNaN(Number(rsi))) {
    return { label: 'Unavailable', tone: 'neutral' };
  }
  const num = Number(rsi);
  if (num >= 70) return { label: 'Overbought', tone: 'warning' };
  if (num <= 30) return { label: 'Oversold', tone: 'accent' };
  return { label: 'Neutral Range', tone: 'neutral' };
}

/**
 * Derive honest market-data freshness strictly from actual updater_status payload.
 * Never labels stale historical candles as live.
 */
export function classifyDataFreshness(updaterStatus) {
  if (!updaterStatus) {
    return { label: 'Unavailable', tone: 'negative', detail: 'Updater status unavailable' };
  }
  const symbols = Array.isArray(updaterStatus.symbols) ? updaterStatus.symbols : [];
  if (symbols.length === 0) {
    return { label: 'Unavailable', tone: 'negative', detail: 'No symbol freshness data' };
  }
  const anyEmpty = symbols.every((s) => s.empty_db);
  if (anyEmpty) {
    return { label: 'Unavailable', tone: 'negative', detail: 'No candles saved in SQLite' };
  }
  const lags = symbols
    .map((s) => s.lag_candles)
    .filter((v) => typeof v === 'number' && !Number.isNaN(v));
  const maxLag = lags.length > 0 ? Math.max(...lags) : null;
  const anyError = symbols.some((s) => Boolean(s.last_error));

  if (maxLag === null) {
    return { label: 'Unavailable', tone: 'negative', detail: 'Candle lag unknown' };
  }
  if (updaterStatus.enabled && updaterStatus.running && maxLag <= 1 && !anyError) {
    return { label: 'Current', tone: 'positive', detail: `Updater running (lag: ${maxLag})` };
  }
  if (maxLag <= 1 && !anyError) {
    return { label: 'Delayed', tone: 'warning', detail: `Updater off (lag: ${maxLag})` };
  }
  if (maxLag <= 4) {
    return { label: 'Delayed', tone: 'warning', detail: `${maxLag} candles behind` };
  }
  return {
    label: 'Stale',
    tone: 'warning',
    detail: `${maxLag} candles behind${updaterStatus.enabled ? '' : ' (updater disabled)'}`,
  };
}

export function signalTone(signal) {
  if (signal === 'LONG') return 'positive';
  if (signal === 'SHORT') return 'negative';
  if (signal === 'INSUFFICIENT_DATA') return 'warning';
  return 'neutral';
}

export function orderStatusTone(status) {
  if (status === 'FILLED') return 'positive';
  if (status === 'REJECTED') return 'negative';
  return 'neutral';
}
