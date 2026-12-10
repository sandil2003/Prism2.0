"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useSWRConfig } from "swr";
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
  const { mutate: globalMutate } = useSWRConfig();
  const [user, setUser] = useState<UserOut | null>(null);
  const [profile, setProfile] = useState<BackgroundProfile | null>(null);
  const [hasToken, setHasToken] = useState<boolean>(false);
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
        if (active) {
          setHasToken(false);
          setIsAuthLoading(false);
        }
        return;
      }

      if (active) {
        setHasToken(true);
        if (storedUser) setUser(storedUser);
      }

      try {
        // Single round-trip: /auth/me returns user + embedded background profile
        const me = await authApi.me();
        if (!active) return;

        const { profile: embeddedProfile, ...userFields } = me;
        const resolvedProfile =
          embeddedProfile ?? (await profileApi.getBackground().catch(() => null));
        if (!active) return;

        const merged = {
          ...(storedUser || {}),
          ...userFields,
          onboarding_completed:
            resolvedProfile?.onboarding_completed ?? userFields.onboarding_completed,
        } as UserOut;

        apiClient.setSession(apiClient.getToken() || token, merged);
        setUser(merged);
        if (resolvedProfile) {
          setProfile(resolvedProfile);
        }
      } catch {
        apiClient.clearSession();
        if (active) {
          setHasToken(false);
          setUser(null);
          setProfile(null);
        }
      } finally {
        if (active) setIsAuthLoading(false);
      }
    }
    void restoreSession();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(
    async (data: UserLoginData) => {
      const res = await authApi.login(data);
      setHasToken(true);
      setUser(res.user);
      await refreshProfile();
      return res;
    },
    [refreshProfile]
  );

  const signup = useCallback(
    async (data: UserRegistrationData) => {
      const res = await authApi.signup(data);
      setHasToken(true);
      setUser(res.user);
      await refreshProfile();
      return res;
    },
    [refreshProfile]
  );

  const logout = useCallback(async () => {
    await authApi.logout();
    setHasToken(false);
    setUser(null);
    setProfile(null);
    // Clear cached user-scoped SWR entries on logout
    await globalMutate(() => true, undefined, { revalidate: false });
  }, [globalMutate]);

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

  const value = useMemo<AuthContextType>(
    () => ({
      user,
      profile,
      isAuthenticated: Boolean(user && hasToken),
      isAuthLoading,
      login,
      signup,
      logout,
      refreshProfile,
      completeOnboarding,
      updateBackground,
    }),
    [
      user,
      profile,
      hasToken,
      isAuthLoading,
      login,
      signup,
      logout,
      refreshProfile,
      completeOnboarding,
      updateBackground,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}