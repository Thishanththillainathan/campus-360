import { useState } from "react";
import { ChevronDown, LogOut, User as UserIcon } from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../../lib/auth";
import { useLocale } from "../../lib/locale";
import type { LocaleCode } from "../../i18n/translations";
import { BrandMark } from "./BrandMark";

export function Navbar() {
  const { user, logout } = useAuth();
  const { prefs, t, setLocalPrefs } = useLocale();
  const navigate = useNavigate();
  const [moreOpen, setMoreOpen] = useState(false);

  const primaryNavItems = [
    { to: "/dashboard", label: t.nav.dashboard },
    { to: "/career-intelligence", label: "Career Intel" },
    { to: "/passport", label: t.nav.passport },
    { to: "/assess", label: t.nav.assess },
    { to: "/gaps", label: t.nav.gaps },
    { to: "/roadmap", label: t.nav.roadmap },
    { to: "/opportunities", label: t.nav.opportunities },
    { to: "/projects", label: t.nav.projects },
    { to: "/achievements", label: t.nav.achievements },
    { to: "/placement", label: t.nav.placement },
    { to: "/planner", label: t.nav.planner },
    { to: "/teams", label: t.nav.teams },
    { to: "/mentorship", label: t.nav.mentorship },
  ];

  const isStaffUser = Boolean(
    user?.role &&
      [
        "admin",
        "super_admin",
        "institution_admin",
        "campus_admin",
        "dept_admin",
        "faculty",
        "reviewer",
      ].includes(user.role)
  );

  const secondaryNavItems = [
    { to: "/learning-center", label: "Learning Library" },
    { to: "/growth-analytics", label: "Growth Analytics" },
    { to: "/campus-connect", label: "Campus Connect" },
    { to: "/verify", label: "Verify Credential" },
    { to: "/careers", label: t.nav.careers },
    { to: "/taxonomy", label: t.nav.taxonomy },
    { to: "/ecosystem", label: t.nav.ecosystem },
    { to: "/governance", label: t.nav.governance },
    ...(isStaffUser ? [{ to: "/admin", label: "Admin Console" }] : []),
  ];

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-bg/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <BrandMark to={user ? "/dashboard" : "/"} />

        <nav aria-label="Primary navigation" className="hidden flex-wrap items-center gap-0.5 lg:flex">
          {primaryNavItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `rounded-lg px-2 py-1.5 text-xs font-medium transition-colors ${
                  isActive
                    ? "bg-primary-soft text-primary"
                    : "text-muted hover:bg-surface hover:text-ink"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}

          <div className="relative">
            <button
              type="button"
              onClick={() => setMoreOpen((v) => !v)}
              aria-expanded={moreOpen}
              className="inline-flex items-center gap-1 rounded-lg px-2 py-1.5 text-xs font-medium text-muted hover:bg-surface hover:text-ink"
            >
              <span>Explore</span>
              <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
            {moreOpen ? (
              <div
                onMouseLeave={() => setMoreOpen(false)}
                className="absolute right-0 mt-1 w-44 rounded-xl border border-border bg-bg p-1.5 shadow-lg z-40"
              >
                {secondaryNavItems.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMoreOpen(false)}
                    className={({ isActive }) =>
                      `block rounded-lg px-3 py-2 text-xs font-medium transition-colors ${
                        isActive
                          ? "bg-primary-soft text-primary"
                          : "text-muted hover:bg-surface hover:text-ink"
                      }`
                    }
                  >
                    {item.label}
                  </NavLink>
                ))}
              </div>
            ) : null}
          </div>
        </nav>

        <div className="flex items-center gap-2 shrink-0">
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
              `inline-flex items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors ${
                isActive
                  ? "border-primary/30 bg-primary-soft text-primary"
                  : "border-border bg-bg text-ink hover:bg-surface"
              }`
            }
          >
            <UserIcon className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
            <span className="max-w-[90px] truncate">{user?.full_name || "Profile"}</span>
          </NavLink>
          <button
            type="button"
            onClick={() => void handleLogout()}
            aria-label="Sign out"
            className="inline-flex items-center gap-1 rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs font-medium text-muted transition-colors hover:bg-surface hover:text-ink"
          >
            <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="hidden xl:inline">{t.nav.logout}</span>
          </button>
        </div>
      </div>
    </header>
  );
}
