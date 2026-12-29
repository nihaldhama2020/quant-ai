import { createContext, useCallback, useContext, useMemo, useState } from 'react';
import { loginUser, logoutUser, registerUser } from '../api/saasApi';

const AUTH_STORAGE_KEY = 'quant_ai_auth_v1';

function loadAuth() {
  try {
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed?.access_token) return null;
    return parsed;
  } catch {
    return null;
  }
}

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [session, setSession] = useState(loadAuth);

  const persist = useCallback((next) => {
    setSession(next);
    try {
      if (next) window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(next));
      else window.localStorage.removeItem(AUTH_STORAGE_KEY);
    } catch {
      // Ignore private browsing quota errors.
    }
  }, []);

  const login = useCallback(
    async (email, password) => {
      const data = await loginUser({ email, password });
      persist(data);
      return data;
    },
    [persist]
  );

  const register = useCallback(
    async (email, password, displayName) => {
      const data = await registerUser({ email, password, displayName });
      persist(data);
      return data;
    },
    [persist]
  );

  const logout = useCallback(async () => {
    if (session?.access_token) {
      try {
        await logoutUser(session.access_token);
      } catch {
        // Always clear local session even if server already expired.
      }
    }
    persist(null);
  }, [session, persist]);

  const value = useMemo(
    () => ({
      session,
      token: session?.access_token || null,
      user: session?.user || null,
      isAuthenticated: Boolean(session?.access_token),
      isAdmin: session?.user?.role === 'ADMIN',
      login,
      register,
      logout,
    }),
    [session, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
