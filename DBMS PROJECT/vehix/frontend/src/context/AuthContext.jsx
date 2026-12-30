import React, { createContext, useContext, useState, useEffect } from 'react';
import { api, getAuthToken, setAuthToken } from '../api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [authenticating, setAuthenticating] = useState(false);

  useEffect(() => {
    async function initAuth() {
      if (!getAuthToken()) {
        setLoading(false);
        return;
      }

      try {
        setUser(await api.getProfile());
      } catch {
        setAuthToken(null);
      } finally {
        setLoading(false);
      }
    }
    initAuth();
  }, []);

  const login = async (username, password, role) => {
    setAuthenticating(true);
    try {
      const res = await api.login(username, password, role);
      setAuthToken(res.access_token);
      setUser(res.user);
      return res.user;
    } finally {
      setAuthenticating(false);
    }
  };

  const register = async (data) => {
    setAuthenticating(true);
    try {
      const res = await api.register(data);
      setAuthToken(res.access_token);
      setUser(res.user);
      return res.user;
    } finally {
      setAuthenticating(false);
    }
  };

  const logout = () => {
    setAuthToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, authenticating, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
