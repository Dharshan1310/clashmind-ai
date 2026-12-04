import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { apiRequest, getStoredToken, setStoredToken } from '../api/client';
import type { User, War } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  wars: War[];
  activeWarId: number | null;
  setActiveWarId: (id: number | null) => void;
  refreshWars: () => Promise<War[]>;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string, role: 'leader' | 'co-leader' | 'member') => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [wars, setWars] = useState<War[]>([]);
  const [activeWarId, setActiveWarId] = useState<number | null>(null);

  const refreshWars = useCallback(async (): Promise<War[]> => {
    const list = await apiRequest<War[]>('/api/v1/wars');
    setWars(list);
    setActiveWarId((prev) => {
      if (prev && list.some((w) => w.id === prev)) return prev;
      return list.length > 0 ? list[0].id : null;
    });
    return list;
  }, []);

  useEffect(() => {
    const init = async () => {
      const token = getStoredToken();
      if (!token) {
        setLoading(false);
        return;
      }
      try {
        const me = await apiRequest<User>('/api/v1/auth/me');
        setUser(me);
        await refreshWars();
      } catch {
        setStoredToken(null);
        setUser(null);
      } finally {
        setLoading(false);
      }
    };
    init();
  }, [refreshWars]);

  const login = async (username: string, password: string) => {
    const res = await apiRequest<{ access_token: string; user: User }>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    setStoredToken(res.access_token);
    setUser(res.user);
    await refreshWars();
  };

  const register = async (
    username: string,
    email: string,
    password: string,
    role: 'leader' | 'co-leader' | 'member'
  ) => {
    const res = await apiRequest<{ access_token: string; user: User }>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, email, password, role }),
    });
    setStoredToken(res.access_token);
    setUser(res.user);
    await refreshWars();
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
    setWars([]);
    setActiveWarId(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        wars,
        activeWarId,
        setActiveWarId,
        refreshWars,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
