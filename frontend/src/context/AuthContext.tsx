import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getStoredToken, setStoredToken } from '../lib/api';
import type { StudentProfile, StudentProfileUpdate, User } from '../types';

interface AuthContextValue {
  user: User | null;
  profile: StudentProfile | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (email: string, fullName: string, password: string) => Promise<User>;
  logout: () => void;
  refreshUserAndProfile: () => Promise<void>;
  saveProfile: (payload: StudentProfileUpdate) => Promise<StudentProfile>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const refreshUserAndProfile = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setProfile(null);
      setLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
      const prof = await api.getProfile();
      setProfile(prof);
    } catch {
      setStoredToken(null);
      setUser(null);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUserAndProfile();
  }, [refreshUserAndProfile]);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await api.login({ email, password });
    setStoredToken(res.access_token);
    setUser(res.user);
    const prof = await api.getProfile();
    setProfile(prof);
    return res.user;
  };

  const register = async (email: string, fullName: string, password: string): Promise<User> => {
    const res = await api.register({ email, full_name: fullName, password });
    setStoredToken(res.access_token);
    setUser(res.user);
    const prof = await api.getProfile();
    setProfile(prof);
    return res.user;
  };

  const logout = () => {
    setStoredToken(null);
    setUser(null);
    setProfile(null);
  };

  const saveProfile = async (payload: StudentProfileUpdate): Promise<StudentProfile> => {
    const updated = await api.updateProfile(payload);
    setProfile(updated);
    if (payload.complete_onboarding && user) {
      setUser({ ...user, onboarding_completed: true });
    }
    return updated;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        loading,
        login,
        register,
        logout,
        refreshUserAndProfile,
        saveProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return ctx;
}
