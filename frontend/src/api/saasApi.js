import { apiClient } from './client';

function authHeader(token) {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

// --- Auth ---
export async function registerUser(payload) {
  const { data } = await apiClient.post('/api/v1/auth/register', payload);
  return data;
}

export async function loginUser(payload) {
  const { data } = await apiClient.post('/api/v1/auth/login', payload);
  return data;
}

export async function verifyUserEmail(payload) {
  const { data } = await apiClient.post('/api/v1/auth/verify-email', payload);
  return data;
}

export async function logoutUser(token) {
  const { data } = await apiClient.post('/api/v1/auth/logout', {}, { headers: authHeader(token) });
  return data;
}

export async function requestPasswordReset(email) {
  const { data } = await apiClient.post('/api/v1/auth/forgot-password', { email });
  return data;
}

export async function confirmPasswordReset(payload) {
  const { data } = await apiClient.post('/api/v1/auth/reset-password', payload);
  return data;
}

// --- Organisations & Alerts ---
export async function listOrgs(token) {
  const { data } = await apiClient.get('/api/v1/orgs', { headers: authHeader(token) });
  return data;
}

export async function createOrg(token, payload) {
  const { data } = await apiClient.post('/api/v1/orgs', payload, { headers: authHeader(token) });
  return data;
}

export async function listAlerts(token) {
  const { data } = await apiClient.get('/api/v1/alerts', { headers: authHeader(token) });
  return data;
}

export async function createAlert(token, payload) {
  const { data } = await apiClient.post('/api/v1/alerts', payload, { headers: authHeader(token) });
  return data;
}

export async function deleteAlert(token, id) {
  const { data } = await apiClient.delete(`/api/v1/alerts/${id}`, { headers: authHeader(token) });
  return data;
}

// --- Profile & Account ---
export async function getUserProfile(token) {
  const { data } = await apiClient.get('/api/v1/profile', { headers: authHeader(token) });
  return data;
}

export async function updateUserProfile(token, payload) {
  const { data } = await apiClient.put('/api/v1/profile', payload, { headers: authHeader(token) });
  return data;
}

export async function deleteUserAccount(token) {
  const { data } = await apiClient.delete('/api/v1/account', { headers: authHeader(token) });
  return data;
}

// --- Watchlists & Notifications ---
export async function getWatchlist(token) {
  const { data } = await apiClient.get('/api/v1/watchlists', { headers: authHeader(token) });
  return data;
}

export async function addWatchlistCoin(token, payload) {
  const { data } = await apiClient.post('/api/v1/watchlists', payload, { headers: authHeader(token) });
  return data;
}

export async function removeWatchlistCoin(token, id) {
  const { data } = await apiClient.delete(`/api/v1/watchlists/${id}`, { headers: authHeader(token) });
  return data;
}

export async function getNotifications(token) {
  const { data } = await apiClient.get('/api/v1/notifications', { headers: authHeader(token) });
  return data;
}

// --- Billing & Plans ---
export async function getBillingPlans() {
  const { data } = await apiClient.get('/api/v1/billing/plans');
  return data;
}

export async function getMySubscription(token) {
  const { data } = await apiClient.get('/api/v1/billing/subscription', { headers: authHeader(token) });
  return data;
}

export async function startSandboxCheckout(token, payload) {
  const { data } = await apiClient.post('/api/v1/billing/checkout', payload, { headers: authHeader(token) });
  return data;
}

export async function cancelMySubscription(token) {
  const { data } = await apiClient.post('/api/v1/billing/cancel', {}, { headers: authHeader(token) });
  return data;
}

export async function getPaymentHistory(token) {
  const { data } = await apiClient.get('/api/v1/billing/history', { headers: authHeader(token) });
  return data;
}

// --- Admin Analytics (ADMIN role only) ---
export async function getAdminAnalytics(token) {
  const { data } = await apiClient.get('/api/v1/admin/analytics', { headers: authHeader(token) });
  return data;
}

// --- Real-time status ---
export async function getRealtimeStatus() {
  const { data } = await apiClient.get('/api/v1/realtime/status');
  return data;
}
