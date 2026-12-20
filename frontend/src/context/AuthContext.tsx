import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, getStoredToken, TOKEN_STORAGE_KEY } from "@/api/client";
import type { Role } from "@/api/types";

export interface AuthUser {
  user_id: number;
  profile_id: number | null;
  full_name: string;
  email: string;
  role: Role;
  is_active: boolean;
  email_verified: boolean;
  is_demo: boolean;
}

export interface ActiveSession {
  role: Role;
  userId: number;
  profileId: number | null;
  displayName: string;
  email: string;
  emailVerified: boolean;
}

interface AuthContextValue {
  session: ActiveSession | null;
  isLoading: boolean;
  setAuthToken: (token: string, user: AuthUser) => void;
  refreshUser: () => Promise<void>;
  logout: () => Promise<void>;
  /** Back-compat alias kept for existing page hooks (Authorization header sent automatically). */
  actorHeaders: { role: Role; userId: number } | null;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function toSession(u: AuthUser): ActiveSession {
  return {
    role: u.role,
    userId: u.user_id,
    profileId: u.profile_id,
    displayName: u.full_name,
    email: u.email,
    emailVerified: u.email_verified,
  };
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<ActiveSession | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(Boolean(getStoredToken()));

  const clearAuth = useCallback(() => {
    try {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    } catch {
      // ignore storage errors
    }
    setSession(null);
  }, []);

  const refreshUser = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setSession(null);
      setIsLoading(false);
      return;
    }
    try {
      const me = await apiRequest<AuthUser>("/auth/me");
      setSession(toSession(me));
    } catch {
      clearAuth();
    } finally {
      setIsLoading(false);
    }
  }, [clearAuth]);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const setAuthToken = (token: string, user: AuthUser) => {
    try {
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } catch {
      // ignore storage errors
    }
    setSession(toSession(user));
  };

  const logout = async () => {
    try {
      if (getStoredToken()) {
        await apiRequest("/auth/logout", { method: "POST" });
      }
    } catch {
      // best-effort logout
    } finally {
      clearAuth();
    }
  };

  const actorHeaders = session ? { role: session.role, userId: session.userId } : null;

  return (
    <AuthContext.Provider
      value={{ session, isLoading, setAuthToken, refreshUser, logout, actorHeaders }}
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
