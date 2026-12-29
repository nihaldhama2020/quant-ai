import axios from 'axios';
import { DEFAULT_API_BASE_URL } from '../utils/constants';

/**
 * Centralized Axios client pointing ONLY to the Java 21 Spring Boot API Gateway.
 * Never connects directly to Python FastAPI (port 8000) or Binance.
 * Zero automatic retries (critical for paper-order POST safety).
 */
export const apiClient = axios.create({
  baseURL: DEFAULT_API_BASE_URL,
  timeout: 12000,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
});

// Automatically attach Bearer access token when user is signed in.
// Never sends client-selected tenant headers (Java derives tenant strictly from JWT).
apiClient.interceptors.request.use((config) => {
  try {
    if (typeof window !== 'undefined' && !config.headers?.Authorization) {
      const raw = window.localStorage.getItem('quant_ai_auth_v1');
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed?.access_token) {
          config.headers = config.headers || {};
          config.headers.Authorization = `Bearer ${parsed.access_token}`;
        }
      }
    }
  } catch {
    // Ignore storage read errors cleanly.
  }
  return config;
});

export function extractApiError(error) {
  if (axios.isCancel(error) || error?.code === 'ERR_CANCELED') {
    return { cancelled: true, message: 'Request cancelled', code: 'CANCELLED', status: null };
  }
  if (error?.response) {
    const { status, data } = error.response;
    const message =
      (typeof data === 'object' && data !== null && (data.detail || data.message)) ||
      `Gateway returned HTTP ${status}`;
    return {
      cancelled: false,
      status,
      code: data?.code || `HTTP_${status}`,
      message,
      orderId: data?.order_id ?? null,
      orderStatus: data?.status ?? null,
      raw: data,
    };
  }
  if (error?.code === 'ECONNABORTED') {
    return {
      cancelled: false,
      status: 504,
      code: 'CLIENT_TIMEOUT',
      message: 'Request to Java gateway timed out.',
    };
  }
  return {
    cancelled: false,
    status: 503,
    code: 'GATEWAY_UNREACHABLE',
    message: `Unable to reach Java gateway at ${DEFAULT_API_BASE_URL}. Verify the Spring Boot server is running.`,
  };
}
