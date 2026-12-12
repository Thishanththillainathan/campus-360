import { LogOut, User as UserIcon } from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../../lib/auth";
import { useLocale } from "../../lib/locale";
import type { LocaleCode } from "../../i18n/translations";
import { BrandMark } from "./BrandMark";

export function Navbar() {
  const { user, logout } = useAuth();
  const { prefs, t, setLocalPrefs } = useLocale();
  const navigate = useNavigate();

  const navItems = [
    { to: "/dashboard", label: t.nav.dashboard },
    { to: "/assess", label: t.nav.assess },
    { to: "/gaps", label: t.nav.gaps },
    { to: "/roadmap", label: t.nav.roadmap },
    { to: "/planner", label: t.nav.planner },
    { to: "/careers", label: t.nav.careers },
    { to: "/taxonomy", label: t.nav.taxonomy },
    { to: "/projects", label: t.nav.projects },
    { to: "/placement", label: t.nav.placement },
    { to: "/ecosystem", label: t.nav.ecosystem },
    { to: "/governance", label: t.nav.governance },
  ];

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-bg/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <BrandMark to={user ? "/dashboard" : "/"} />

        <nav aria-label="Primary navigation" className="hidden flex-wrap items-center gap-1 lg:flex">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                  isActive
                    ? "bg-primary-soft text-primary"
                    : "text-muted hover:bg-surface hover:text-ink"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <select
            aria-label={t.a11y.languageLabel}
            value={prefs.locale}
            onChange={(e) => setLocalPrefs({ locale: e.target.value as LocaleCode })}
            className="rounded-lg border border-border bg-bg px-2 py-1.5 text-xs font-medium text-ink"
          >
            <option value="en">EN</option>
            <option value="ta">தமிழ்</option>
            <option value="hi">हिन्दी</option>
          </select>
          <NavLink
            to="/profile"
            className={({ isActive }) =>
              `inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors ${
                isActive
                  ? "border-primary/30 bg-primary-soft text-primary"
                  : "border-border bg-bg text-ink hover:bg-surface"
              }`
            }
          >
            <UserIcon className="h-4 w-4 text-primary" aria-hidden="true" />
            <span className="max-w-[110px] truncate">{user?.full_name || "Profile"}</span>
          </NavLink>
          <button
            type="button"
            onClick={() => void handleLogout()}
            aria-label="Sign out"
            className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-bg px-3 py-1.5 text-sm font-medium text-muted transition-colors hover:bg-surface hover:text-ink"
          >
            <LogOut className="h-4 w-4" aria-hidden="true" />
            <span className="hidden sm:inline">{t.nav.logout}</span>
          </button>
        </div>
      </div>
    </header>
  );
}
