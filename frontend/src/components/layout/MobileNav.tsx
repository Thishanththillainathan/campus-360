import { BarChart3, CheckSquare, Compass, LayoutDashboard, ListChecks } from "lucide-react";
import { NavLink } from "react-router-dom";

const MOBILE_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/assess", label: "Assess", icon: CheckSquare },
  { to: "/gaps", label: "Gaps", icon: BarChart3 },
  { to: "/roadmap", label: "Roadmap", icon: Compass },
  { to: "/planner", label: "Planner", icon: ListChecks },
];

export function MobileNav() {
  return (
    <nav
      aria-label="Mobile navigation"
      className="fixed inset-x-0 bottom-0 z-30 border-t border-border bg-bg/95 backdrop-blur-sm lg:hidden"
    >
      <div className="grid grid-cols-5">
        {MOBILE_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center gap-1 py-2.5 text-[11px] font-medium transition-colors ${
                  isActive ? "text-primary" : "text-muted hover:text-ink"
                }`
              }
            >
              <Icon className="h-4 w-4" aria-hidden="true" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </div>
    </nav>
  );
}
