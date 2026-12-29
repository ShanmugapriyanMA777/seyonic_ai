import React, { createContext, useContext, useEffect, useState } from 'react';
import { seyonicApi } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem('seyonic_user');
    return raw ? JSON.parse(raw) : null;
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem('seyonic_token');
    if (token && !user) {
      seyonicApi
        .getMe()
        .then((u) => {
          setUser(u);
          localStorage.setItem('seyonic_user', JSON.stringify(u));
        })
        .catch(() => {
          localStorage.removeItem('seyonic_token');
          localStorage.removeItem('seyonic_user');
        });
    }
  }, []);

  const login = async (username, password) => {
    setLoading(true);
    try {
      const data = await seyonicApi.login(username, password);
      localStorage.setItem('seyonic_token', data.access_token);
      localStorage.setItem('seyonic_user', JSON.stringify(data.user));
      setUser(data.user);
      return data.user;
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem('seyonic_token');
    localStorage.removeItem('seyonic_user');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
