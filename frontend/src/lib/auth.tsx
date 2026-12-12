import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  apiRequest,
  clearStoredToken,
  getStoredToken,
  setStoredToken,
  setUnauthorizedHandler,
} from "./api";
import type { ProfileUpdatePayload, StudentProfile, TokenResponse, User } from "./types";

interface AuthContextValue {
  user: User | null;
  profile: StudentProfile | null;
  loading: boolean;
  sessionExpiredNotice: string | null;
  clearSessionNotice: () => void;
  login: (email: string, password: string) => Promise<User>;
  register: (fullName: string, email: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<void>;
  saveProfile: (payload: ProfileUpdatePayload) => Promise<StudentProfile>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [sessionExpiredNotice, setSessionExpiredNotice] = useState<string | null>(null);

  const clearSessionState = useCallback((notice?: string) => {
    clearStoredToken();
    setUser(null);
    setProfile(null);
    if (notice) {
      setSessionExpiredNotice(notice);
    }
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearSessionState("Your session expired or was signed out. Please log in again.");
    });
    return () => setUnauthorizedHandler(null);
  }, [clearSessionState]);

  const refreshSession = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setProfile(null);
      setLoading(false);
      return;
    }

    try {
      const me = await apiRequest<User>("/api/v1/auth/me");
      const prof = await apiRequest<StudentProfile>("/api/v1/profile");
      setUser(me);
      setProfile(prof);
    } catch {
      clearSessionState();
    } finally {
      setLoading(false);
    }
  }, [clearSessionState]);

  useEffect(() => {
    void refreshSession();
  }, [refreshSession]);

  const login = useCallback(async (email: string, password: string): Promise<User> => {
    setSessionExpiredNotice(null);
    const data = await apiRequest<TokenResponse>(
      "/api/v1/auth/login",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      },
      { skipAuth: true }
    );
    setStoredToken(data.access_token);
    setUser(data.user);
    const prof = await apiRequest<StudentProfile>("/api/v1/profile");
    setProfile(prof);
    return data.user;
  }, []);

  const register = useCallback(
    async (fullName: string, email: string, password: string): Promise<User> => {
      setSessionExpiredNotice(null);
      const data = await apiRequest<TokenResponse>(
        "/api/v1/auth/register",
        {
          method: "POST",
          body: JSON.stringify({ full_name: fullName, email, password }),
        },
        { skipAuth: true }
      );
      setStoredToken(data.access_token);
      setUser(data.user);
      const prof = await apiRequest<StudentProfile>("/api/v1/profile");
      setProfile(prof);
      return data.user;
    },
    []
  );

  const logout = useCallback(async () => {
    const token = getStoredToken();
    if (token) {
      try {
        await apiRequest<{ message: string }>("/api/v1/auth/logout", { method: "POST" });
      } catch {
        // Token may already be expired; proceed with local cleanup
      }
    }
    clearSessionState();
  }, [clearSessionState]);

  const saveProfile = useCallback(
    async (payload: ProfileUpdatePayload): Promise<StudentProfile> => {
      const updated = await apiRequest<StudentProfile>("/api/v1/profile", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      setProfile(updated);
      setUser((prev) =>
        prev
          ? {
              ...prev,
              full_name: updated.full_name,
              onboarding_completed: updated.onboarding_completed,
            }
          : prev
      );
      return updated;
    },
    []
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      profile,
      loading,
      sessionExpiredNotice,
      clearSessionNotice: () => setSessionExpiredNotice(null),
      login,
      register,
      logout,
      refreshSession,
      saveProfile,
    }),
    [user, profile, loading, sessionExpiredNotice, login, register, logout, refreshSession, saveProfile]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
