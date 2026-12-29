import { apiClient } from './client';
import { buildSymbolPath } from './symbolUtils';

// --- Health & Updater (GET) ---

export async function getGatewayHealth({ signal } = {}) {
  const { data } = await apiClient.get('/api/v1/health', { signal });
  return data;
}

export async function getUpdaterStatus({ timeframe = '15m', signal } = {}) {
  const { data } = await apiClient.get('/api/v1/updater/status', {
    params: { timeframe },
    signal,
  });
  return data;
}

// --- Dashboard Orchestration (GET) ---

export async function getDashboardSummary({
  timeframe = '15m',
  priceSource = 'latest_candle',
  signal,
} = {}) {
  const { data } = await apiClient.get('/api/v1/dashboard/summary', {
    params: { timeframe, price_source: priceSource },
    signal,
  });
  return data;
}

// --- Markets, Candles, Indicators & Signals (GET) ---

export async function getMarkets({ signal } = {}) {
  const { data } = await apiClient.get('/api/v1/markets', { signal });
  return data;
}

export async function getMarketTicker(symbol, { signal } = {}) {
  const { data } = await apiClient.get(buildSymbolPath('/api/v1/market', symbol), { signal });
  return data;
}

export async function getHistoricalData(
  symbol,
  { timeframe = '15m', limit = 150, signal } = {}
) {
  const { data } = await apiClient.get(buildSymbolPath('/api/v1/historical', symbol), {
    params: { timeframe, limit },
    signal,
  });
  return data;
}

export async function getIndicators(symbol, { timeframe = '15m', signal } = {}) {
  const { data } = await apiClient.get(buildSymbolPath('/api/v1/indicators', symbol), {
    params: { timeframe },
    signal,
  });
  return data;
}

export async function getSignal(symbol, { timeframe = '15m', signal } = {}) {
  const { data } = await apiClient.get(buildSymbolPath('/api/v1/signals', symbol), {
    params: { timeframe },
    signal,
  });
  return data;
}

export async function scanSignals({ timeframe = '15m', signal } = {}) {
  const { data } = await apiClient.get('/api/v1/signals/scan', {
    params: { timeframe },
    signal,
  });
  return data;
}

// --- Paper Trading (GET) ---

export async function getPaperPortfolio({ priceSource = 'latest_candle', signal } = {}) {
  const { data } = await apiClient.get('/api/v1/paper/portfolio', {
    params: { price_source: priceSource },
    signal,
  });
  return data;
}

export async function getPaperPositions({ priceSource = 'latest_candle', signal } = {}) {
  const { data } = await apiClient.get('/api/v1/paper/positions', {
    params: { price_source: priceSource },
    signal,
  });
  return data;
}

export async function getPaperOrders({ limit = 50, status, symbol, signal } = {}) {
  const params = { limit };
  if (status && status !== 'ALL') params.status = status;
  if (symbol && symbol !== 'ALL') params.symbol = symbol;
  const { data } = await apiClient.get('/api/v1/paper/orders', { params, signal });
  return data;
}

export async function getPaperTrades({ limit = 50, symbol, signal } = {}) {
  const params = { limit };
  if (symbol && symbol !== 'ALL') params.symbol = symbol;
  const { data } = await apiClient.get('/api/v1/paper/trades', { params, signal });
  return data;
}

export async function getPaperEquityCurve({ limit = 200, signal } = {}) {
  const { data } = await apiClient.get('/api/v1/paper/equity-curve', {
    params: { limit },
    signal,
  });
  return data;
}

export async function getPaperRiskStatus({ priceSource = 'latest_candle', signal } = {}) {
  const { data } = await apiClient.get('/api/v1/paper/risk/status', {
    params: { price_source: priceSource },
    signal,
  });
  return data;
}

// --- Paper Trading (POST — ALWAYS manual user-confirmed, ZERO retries) ---

export async function submitPaperOrder(payload) {
  const { data } = await apiClient.post('/api/v1/paper/orders', payload);
  return data;
}

export async function submitPaperOrderFromSignal(symbol, payload = {}) {
  const { data } = await apiClient.post(
    buildSymbolPath('/api/v1/paper/orders/from-signal', symbol),
    payload
  );
  return data;
}

export async function closePaperPosition(symbol, payload = {}) {
  const { data } = await apiClient.post(
    buildSymbolPath('/api/v1/paper/positions', symbol, '/close'),
    payload
  );
  return data;
}

export async function resetPaperPortfolio(payload) {
  const { data } = await apiClient.post('/api/v1/paper/portfolio/reset', payload);
  return data;
}

export async function resetPaperHalt(payload, { priceSource = 'latest_candle' } = {}) {
  const { data } = await apiClient.post('/api/v1/paper/risk/reset-halt', payload, {
    params: { price_source: priceSource },
  });
  return data;
}

// --- Phase 5 AI Research Agent (GET + manual-only POST, ZERO retries) ---

export async function getAgentStatus({ signal } = {}) {
  const { data } = await apiClient.get('/api/v1/agent/status', { signal });
  return data;
}

export async function getAgentAnalysis({ symbol, timeframe = '1h', signal } = {}) {
  const params = { timeframe };
  if (symbol) params.symbol = symbol;
  const { data } = await apiClient.get('/api/v1/agent/analysis', { params, signal });
  return data;
}

export async function startAgentResearch(payload) {
  const { data } = await apiClient.post('/api/v1/agent/research/start', payload);
  return data;
}

export async function pauseAgentResearch() {
  const { data } = await apiClient.post('/api/v1/agent/research/pause');
  return data;
}

export async function resumeAgentResearch() {
  const { data } = await apiClient.post('/api/v1/agent/research/resume');
  return data;
}

export async function cancelAgentResearch() {
  const { data } = await apiClient.post('/api/v1/agent/research/cancel');
  return data;
}

export async function getAgentHistory({ limit = 20, signal } = {}) {
  const { data } = await apiClient.get('/api/v1/agent/history', {
    params: { limit },
    signal,
  });
  return data;
}

export async function getAgentStrategies({
  runId,
  acceptanceStatus,
  timeframe,
  strategyFamily,
  limit = 100,
  signal,
} = {}) {
  const params = { limit };
  if (runId) params.run_id = runId;
  if (acceptanceStatus && acceptanceStatus !== 'ALL') params.acceptance_status = acceptanceStatus;
  if (timeframe && timeframe !== 'ALL') params.timeframe = timeframe;
  if (strategyFamily && strategyFamily !== 'ALL') params.strategy_family = strategyFamily;
  const { data } = await apiClient.get('/api/v1/agent/strategies', { params, signal });
  return data;
}

export async function compareAgentStrategies({ timeframe, limit = 50, signal } = {}) {
  const params = { limit };
  if (timeframe && timeframe !== 'ALL') params.timeframe = timeframe;
  const { data } = await apiClient.get('/api/v1/agent/strategies/compare', { params, signal });
  return data;
}

export async function getAgentStrategyDetail(strategyId, { signal } = {}) {
  const { data } = await apiClient.get(`/api/v1/agent/strategies/${strategyId}`, { signal });
  return data;
}

export async function getAgentMonitoring({ persist = false, signal } = {}) {
  const { data } = await apiClient.get('/api/v1/agent/monitoring', {
    params: { persist },
    signal,
  });
  return data;
}

export async function getAgentReport({ signal } = {}) {
  const { data } = await apiClient.get('/api/v1/agent/report', { signal });
  return data;
}

export async function sendAgentChat(payload) {
  const { data } = await apiClient.post('/api/v1/agent/chat', payload);
  return data;
}

export async function getAgentChatHistory({ sessionId = 'default', limit = 50, signal } = {}) {
  const { data } = await apiClient.get('/api/v1/agent/chat/history', {
    params: { session_id: sessionId, limit },
    signal,
  });
  return data;
}
