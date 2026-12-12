import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { apiRequest, getStoredToken } from "./api";
import { TRANSLATIONS, type LocaleCode, type TranslationPack } from "../i18n/translations";

export type FontScale = 100 | 112 | 125;

export interface AccessibilityState {
  locale: LocaleCode;
  font_scale: FontScale;
  high_contrast: boolean;
  reduced_motion: boolean;
  screen_reader_hints: boolean;
}

const DEFAULT_PREFS: AccessibilityState = {
  locale: "en",
  font_scale: 100,
  high_contrast: false,
  reduced_motion: false,
  screen_reader_hints: true,
};

const STORAGE_KEY = "campus360_a11y_prefs";

interface LocaleContextValue {
  prefs: AccessibilityState;
  t: TranslationPack;
  setLocalPrefs: (next: Partial<AccessibilityState>) => void;
  savePrefsToServer: (next?: AccessibilityState) => Promise<void>;
  refreshPrefsFromServer: () => Promise<void>;
}

const LocaleContext = createContext<LocaleContextValue | undefined>(undefined);

function applyDomPreferences(prefs: AccessibilityState) {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  root.lang = prefs.locale;
  root.style.fontSize = `${(16 * prefs.font_scale) / 100}px`;
  root.classList.toggle("hc-mode", prefs.high_contrast);
  root.classList.toggle("reduced-motion-mode", prefs.reduced_motion);
}

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [prefs, setPrefs] = useState<AccessibilityState>(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as Partial<AccessibilityState>;
        return { ...DEFAULT_PREFS, ...parsed };
      }
    } catch {
      // Ignore storage access errors
    }
    return DEFAULT_PREFS;
  });

  useEffect(() => {
    applyDomPreferences(prefs);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
    } catch {
      // Ignore storage write errors
    }
  }, [prefs]);

  const refreshPrefsFromServer = useCallback(async () => {
    if (!getStoredToken()) return;
    try {
      const remote = await apiRequest<AccessibilityState>("/api/v1/preferences/accessibility");
      if (remote && remote.locale) {
        setPrefs(remote);
      }
    } catch {
      // Ignore network errors on optional accessibility sync
    }
  }, []);

  useEffect(() => {
    void refreshPrefsFromServer();
  }, [refreshPrefsFromServer]);

  const setLocalPrefs = useCallback((next: Partial<AccessibilityState>) => {
    setPrefs((prev) => ({ ...prev, ...next }));
  }, []);

  const savePrefsToServer = useCallback(
    async (next?: AccessibilityState) => {
      const target = next ?? prefs;
      setPrefs(target);
      if (!getStoredToken()) return;
      const saved = await apiRequest<AccessibilityState>("/api/v1/preferences/accessibility", {
        method: "PUT",
        body: JSON.stringify(target),
      });
      setPrefs(saved);
    },
    [prefs]
  );

  const value = useMemo<LocaleContextValue>(
    () => ({
      prefs,
      t: TRANSLATIONS[prefs.locale] ?? TRANSLATIONS.en,
      setLocalPrefs,
      savePrefsToServer,
      refreshPrefsFromServer,
    }),
    [prefs, setLocalPrefs, savePrefsToServer, refreshPrefsFromServer]
  );

  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocale(): LocaleContextValue {
  const ctx = useContext(LocaleContext);
  if (!ctx) {
    // Graceful fallback if rendered inside unit tests without LocaleProvider wrapper
    return {
      prefs: DEFAULT_PREFS,
      t: TRANSLATIONS.en,
      setLocalPrefs: () => undefined,
      savePrefsToServer: async () => undefined,
      refreshPrefsFromServer: async () => undefined,
    };
  }
  return ctx;
}
