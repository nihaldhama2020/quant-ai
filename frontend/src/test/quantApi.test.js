import { describe, expect, it } from 'vitest';
import { apiClient, extractApiError } from '../api/client';

describe('API client configuration', () => {
  it('points exclusively to Java gateway (port 8080), never FastAPI (port 8000)', () => {
    expect(apiClient.defaults.baseURL).toBe('http://127.0.0.1:8080');
    expect(apiClient.defaults.baseURL).not.toContain('8000');
  });

  it('extracts structured upstream rejection errors cleanly', () => {
    const parsed = extractApiError({
      response: {
        status: 409,
        data: {
          code: 'DRAWDOWN_HALT',
          detail: 'Maximum drawdown limit breached',
          order_id: 7,
          status: 'REJECTED',
        },
      },
    });
    expect(parsed.status).toBe(409);
    expect(parsed.code).toBe('DRAWDOWN_HALT');
    expect(parsed.orderId).toBe(7);
    expect(parsed.orderStatus).toBe('REJECTED');
  });

  it('handles unreachable gateway gracefully', () => {
    const parsed = extractApiError(new Error('Network Error'));
    expect(parsed.status).toBe(503);
    expect(parsed.code).toBe('GATEWAY_UNREACHABLE');
  });
});
