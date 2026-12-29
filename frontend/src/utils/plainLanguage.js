/**
 * Plain-language translation helpers & educational glossary for QUANT AI.
 * Strictly derives interpretations from real API values — never fabricates
 * prices, signals, or certainty claims.
 */

export const COIN_METADATA = {
  'BTC/USDT': { name: 'Bitcoin', ticker: 'BTC', description: 'The largest and most widely traded cryptocurrency.' },
  'ETH/USDT': { name: 'Ethereum', ticker: 'ETH', description: 'Leading smart-contract blockchain platform.' },
  'BNB/USDT': { name: 'BNB', ticker: 'BNB', description: 'Native token of the BNB Chain ecosystem.' },
  'SOL/USDT': { name: 'Solana', ticker: 'SOL', description: 'High-throughput blockchain for apps and payments.' },
  'XRP/USDT': { name: 'XRP', ticker: 'XRP', description: 'Digital asset designed for fast cross-border transfers.' },
};

export function getCoinInfo(symbol) {
  const key = String(symbol || '').toUpperCase();
  return (
    COIN_METADATA[key] || {
      name: key.split('/')[0] || key,
      ticker: key.split('/')[0] || key,
      description: 'Supported cryptocurrency market pair.',
    }
  );
}

/**
 * Translate a 24h percentage change into an accessible trend state.
 * Always includes text + direction label (never relies on color alone).
 */
export function classifySimpleTrend(changePct) {
  if (changePct === null || changePct === undefined || Number.isNaN(Number(changePct))) {
    return { key: 'unknown', label: 'Unavailable', plain: 'Recent price movement is not available.' };
  }
  const n = Number(changePct);
  if (n >= 1.0) {
    return { key: 'up', label: 'Moving Up', plain: `Up ${n.toFixed(2)}% over the last 24 hours.` };
  }
  if (n <= -1.0) {
    return { key: 'down', label: 'Moving Down', plain: `Down ${Math.abs(n).toFixed(2)}% over the last 24 hours.` };
  }
  return { key: 'sideways', label: 'Sideways', plain: `Relatively flat (${n > 0 ? '+' : ''}${n.toFixed(2)}%) over 24 hours.` };
}

export function translateRsi(rsi) {
  if (rsi === null || rsi === undefined || Number.isNaN(Number(rsi))) {
    return { label: 'Not available', explanation: 'Not enough data to judge momentum heat.' };
  }
  const n = Number(rsi);
  if (n >= 70) {
    return { label: 'Price may be overheated', explanation: `RSI is ${n.toFixed(1)} (high zone). Rapid rises can sometimes pull back.` };
  }
  if (n <= 30) {
    return { label: 'Price may be unusually low', explanation: `RSI is ${n.toFixed(1)} (low zone). Drops can sometimes stabilize, though prices can fall further.` };
  }
  if (n >= 55) {
    return { label: 'Positive momentum', explanation: `RSI is ${n.toFixed(1)} — buyers have slightly stronger control.` };
  }
  if (n <= 45) {
    return { label: 'Soft or cautious momentum', explanation: `RSI is ${n.toFixed(1)} — sellers have slightly stronger control.` };
  }
  return { label: 'Balanced momentum', explanation: `RSI is ${n.toFixed(1)} — neither buyers nor sellers are dominant.` };
}

export function translateEmaRelation(ema20, ema50) {
  if (ema20 === null || ema20 === undefined || ema50 === null || ema50 === undefined) {
    return { label: 'Not available', explanation: 'Moving average trend data is unavailable.' };
  }
  const a = Number(ema20);
  const b = Number(ema50);
  if (a > b) {
    return { label: 'Short-term trend is improving', explanation: 'Recent average prices are above longer-term average prices.' };
  }
  if (a < b) {
    return { label: 'Short-term trend is weakening', explanation: 'Recent average prices are below longer-term average prices.' };
  }
  return { label: 'Trend is mostly flat', explanation: 'Recent and longer-term average prices are nearly equal.' };
}

export function translateMacd(macd, macdSignal) {
  if (macd === null || macd === undefined || macdSignal === null || macdSignal === undefined) {
    return { label: 'Not available', explanation: 'Momentum data is unavailable.' };
  }
  const m = Number(macd);
  const s = Number(macdSignal);
  if (m > s) {
    return { label: 'Upward momentum detected', explanation: 'Short-term momentum is currently stronger than its recent baseline.' };
  }
  if (m < s) {
    return { label: 'Downward momentum detected', explanation: 'Short-term momentum is currently weaker than its recent baseline.' };
  }
  return { label: 'Momentum is neutral', explanation: 'No clear upward or downward shift right now.' };
}

export function translateVolatility(atrPct) {
  if (atrPct === null || atrPct === undefined || Number.isNaN(Number(atrPct))) {
    return { label: 'Unavailable', explanation: 'Volatility data is not available yet.' };
  }
  const v = Number(atrPct);
  if (v >= 1.8) {
    return { label: 'Elevated', explanation: 'Prices are moving significantly per period — expect sharper swings.' };
  }
  if (v >= 0.6) {
    return { label: 'Moderate', explanation: 'Typical cryptocurrency price movement.' };
  }
  return { label: 'Low', explanation: 'Price swings have been relatively calm recently.' };
}

export function translateRegime(regime) {
  if (regime === 'BULLISH_TREND') return { key: 'up', label: 'Trending Up', explanation: 'Prices have generally moved higher with steady direction.' };
  if (regime === 'BEARISH_TREND') return { key: 'down', label: 'Trending Down', explanation: 'Prices have generally moved lower with steady selling pressure.' };
  if (regime === 'SIDEWAYS') return { key: 'sideways', label: 'Moving Sideways', explanation: 'Prices are bouncing within a range without a clear direction.' };
  if (regime === 'HIGH_VOLATILITY') return { key: 'warning', label: 'Big Price Swings', explanation: 'Larger-than-usual moves are happening.' };
  if (regime === 'LOW_VOLATILITY') return { key: 'neutral', label: 'Calm Market', explanation: 'Price moves are smaller than usual.' };
  return { key: 'unknown', label: 'Not Enough Data', explanation: 'Insufficient completed history to classify conditions.' };
}

export function summarizeMarketDirection(markets) {
  if (!markets || typeof markets !== 'object') {
    return { key: 'unknown', label: 'Unavailable', avgChange: null, upCount: 0, downCount: 0, total: 0 };
  }
  const entries = Object.values(markets).filter((m) => m && typeof m.change_percent === 'number');
  if (entries.length === 0) {
    return { key: 'unknown', label: 'Unavailable', avgChange: null, upCount: 0, downCount: 0, total: 0 };
  }
  const upCount = entries.filter((m) => m.change_percent > 0.3).length;
  const downCount = entries.filter((m) => m.change_percent < -0.3).length;
  const avgChange = entries.reduce((sum, m) => sum + m.change_percent, 0) / entries.length;

  let key = 'sideways';
  let label = 'Mixed / Sideways';
  if (avgChange >= 1.0 && upCount >= downCount) {
    key = 'up';
    label = 'Mostly Moving Up';
  } else if (avgChange <= -1.0 && downCount >= upCount) {
    key = 'down';
    label = 'Mostly Moving Down';
  }
  return { key, label, avgChange, upCount, downCount, total: entries.length };
}

/**
 * Generate a plain-language summary strictly grounded in live API payloads.
 * Returns null if no real market data is available (never fabricates).
 */
export function buildPlainMarketSummary({ markets, btcAnalysis }) {
  const dir = summarizeMarketDirection(markets);
  const btcTicker = markets?.['BTC/USDT'];
  const btcReg = btcAnalysis?.regime;
  const btcInd = btcAnalysis?.indicators;

  if (!btcTicker && !btcReg) {
    return null;
  }

  const parts = [];
  if (dir.total > 0) {
    const avgStr = `${dir.avgChange > 0 ? '+' : ''}${dir.avgChange.toFixed(2)}%`;
    parts.push(
      `Across the ${dir.total} tracked cryptocurrencies, the average 24-hour move is ${avgStr} (${dir.upCount} moving higher, ${dir.downCount} moving lower).`
    );
  }

  if (btcReg?.primary_regime && btcReg.primary_regime !== 'INSUFFICIENT_DATA') {
    const regInfo = translateRegime(btcReg.primary_regime);
    parts.push(`Based on completed historical candles, Bitcoin is currently ${regInfo.label.toLowerCase()}.`);
  } else if (btcTicker && typeof btcTicker.change_percent === 'number') {
    const trend = classifySimpleTrend(btcTicker.change_percent);
    parts.push(`Bitcoin is ${trend.label.toLowerCase()} (${trend.plain})`);
  }

  if (btcInd?.atr_pct !== undefined && btcInd?.atr_pct !== null) {
    const vol = translateVolatility(btcInd.atr_pct);
    parts.push(`Price movement (volatility) is ${vol.label.toLowerCase()} — ${vol.explanation.toLowerCase()}`);
  }

  if (btcInd?.rsi_14 !== undefined && btcInd?.rsi_14 !== null) {
    const rsiInfo = translateRsi(btcInd.rsi_14);
    parts.push(`Momentum reading: ${rsiInfo.label.toLowerCase()}.`);
  }

  return parts.join(' ');
}

export const TERM_GLOSSARY = {
  rsi: {
    term: 'RSI (Relative Strength Index)',
    short: 'Checks if recent moves may be overheated or unusually low.',
    detail: 'Scored from 0 to 100. Above 70 often means prices rose quickly ("overheated"); below 30 often means prices dropped quickly. It is not a guarantee of a reversal.',
  },
  ema: {
    term: 'EMA (Moving Average)',
    short: 'Smooths out daily noise to show the underlying trend.',
    detail: 'Comparing a shorter average (EMA 20) with a longer one (EMA 50) helps tell whether the short-term trend is improving or weakening.',
  },
  macd: {
    term: 'MACD',
    short: 'Tracks whether upward or downward momentum is speeding up.',
    detail: 'When MACD rises above its signal line, upward momentum is detected. When it falls below, downward momentum is detected.',
  },
  atr: {
    term: 'Volatility (ATR)',
    short: 'How much the price typically moves in one period.',
    detail: 'Higher volatility means bigger price swings and potentially higher risk. Lower volatility means calmer price action.',
  },
  drawdown: {
    term: 'Drawdown',
    short: 'How much your portfolio has fallen from its previous peak.',
    detail: 'For example, falling from 500 USDT to 475 USDT is a 5% drawdown. QUANT AI halts new simulated buys if drawdown hits 10%.',
  },
  profitFactor: {
    term: 'Profit Factor',
    short: 'How much money was gained compared with money lost.',
    detail: 'Above 1.00 means gains exceeded losses after fees. Below 1.00 means losses exceeded gains. Always check trade count alongside Profit Factor.',
  },
  winRate: {
    term: 'Win Rate',
    short: 'Percentage of completed trades that ended with a profit.',
    detail: 'A high win rate does not always mean profitability if losing trades are much larger than winning trades.',
  },
  candle: {
    term: 'Price Candle (OHLCV)',
    short: 'A visual summary of how price moved during one time window.',
    detail: 'Each candle shows the opening price, highest price, lowest price, closing price, and trading volume for that period (such as 15 minutes or 1 hour).',
  },
  paperTrading: {
    term: 'Paper Trading',
    short: 'Simulated buying and selling using virtual money.',
    detail: 'QUANT AI is 100% paper trading only. You practice with virtual USDT (default 500 USDT) with realistic fee and slippage estimates — zero real money is ever at risk.',
  },
  stopLoss: {
    term: 'Stop Loss',
    short: 'A preset price meant to limit losses on a trade.',
    detail: 'If a coin drops below a stop-loss level, a trader plans to exit to prevent a larger decline. In live markets, sudden gaps can execute below the target price.',
  },
};

export const SIMPLE_AI_PROMPTS = [
  'Analyse the current BTC market',
  'What is happening in the market regimes?',
  'Why did the baseline strategy lose money?',
  'Which strategy performed best out of sample?',
  'Explain my paper portfolio and drawdown',
  'Show rejected strategies and reasons',
  'What should we research next?',
];
