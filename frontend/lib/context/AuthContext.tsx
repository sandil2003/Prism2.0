"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  apiClient,
  authApi,
  profileApi,
  type AuthResponse,
  type BackgroundProfile,
  type OnboardingPayload,
  type UserLoginData,
  type UserOut,
  type UserRegistrationData,
} from "@/lib/api";

interface AuthContextType {
  user: UserOut | null;
  profile: BackgroundProfile | null;
  isAuthenticated: boolean;
  isAuthLoading: boolean;
  login: (data: UserLoginData) => Promise<AuthResponse>;
  signup: (data: UserRegistrationData) => Promise<AuthResponse>;
  logout: () => Promise<void>;
  refreshProfile: () => Promise<BackgroundProfile | null>;
  completeOnboarding: (payload: OnboardingPayload) => Promise<BackgroundProfile>;
  updateBackground: (payload: Partial<OnboardingPayload>) => Promise<BackgroundProfile>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserOut | null>(null);
  const [profile, setProfile] = useState<BackgroundProfile | null>(null);
  const [isAuthLoading, setIsAuthLoading] = useState(true);

  const refreshProfile = useCallback(async (): Promise<BackgroundProfile | null> => {
    try {
      const prof = await profileApi.getBackground();
      setProfile(prof);
      return prof;
    } catch {
      return null;
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function restoreSession() {
      const token = apiClient.getToken();
      const storedUser = apiClient.getStoredUser<UserOut>();
      if (!token) {
        if (active) setIsAuthLoading(false);
        return;
      }
      if (storedUser && active) {
        setUser(storedUser);
      }
      try {
        const me = await authApi.me();
        if (!active) return;
        const merged = { ...(storedUser || {}), ...me } as UserOut;
        setUser(merged);
        const prof = await profileApi.getBackground().catch(() => null);
        if (active && prof) {
          setProfile(prof);
          setUser((prev) =>
            prev ? { ...prev, onboarding_completed: prof.onboarding_completed } : prev
          );
        }
      } catch {
        apiClient.clearSession();
        if (active) {
          setUser(null);
          setProfile(null);
        }
      } finally {
        if (active) setIsAuthLoading(false);
      }
    }
    restoreSession();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(
    async (data: UserLoginData) => {
      const res = await authApi.login(data);
      setUser(res.user);
      await refreshProfile();
      return res;
    },
    [refreshProfile]
  );

  const signup = useCallback(
    async (data: UserRegistrationData) => {
      const res = await authApi.signup(data);
      setUser(res.user);
      await refreshProfile();
      return res;
    },
    [refreshProfile]
  );

  const logout = useCallback(async () => {
    await authApi.logout();
    setUser(null);
    setProfile(null);
  }, []);

  const completeOnboarding = useCallback(async (payload: OnboardingPayload) => {
    const prof = await profileApi.submitOnboarding(payload);
    setProfile(prof);
    setUser((prev) => (prev ? { ...prev, onboarding_completed: true } : prev));
    return prof;
  }, []);

  const updateBackground = useCallback(async (payload: Partial<OnboardingPayload>) => {
    const prof = await profileApi.updateBackground(payload);
    setProfile(prof);
    return prof;
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        isAuthenticated: Boolean(user && apiClient.getToken()),
        isAuthLoading,
        login,
        signup,
        logout,
        refreshProfile,
        completeOnboarding,
        updateBackground,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
