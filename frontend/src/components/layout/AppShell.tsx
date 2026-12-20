import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Award,
  Bell,
  Briefcase,
  Building2,
  ClipboardList,
  IndianRupee,
  LayoutDashboard,
  LogOut,
  Mail,
  Menu,
  Moon,
  PlusCircle,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Sun,
  UserCheck,
  Wallet,
  X,
} from "lucide-react";
import { apiRequest } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { cn } from "@/lib/utils";
import { Badge, Button } from "@/components/ui/primitives";
import { NotificationBell } from "@/components/layout/NotificationBell";

const NAV_ITEMS = {
  student: [
    { to: "/student/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/student/passport", label: "Skill Passport", icon: UserCheck },
    { to: "/student/gigs", label: "Find Gigs", icon: Search },
    { to: "/student/skill-proofs", label: "Proof-of-Skill", icon: Award },
    { to: "/student/applications", label: "Applications", icon: ClipboardList },
    { to: "/student/earnings", label: "Earnings & Escrow", icon: IndianRupee },
    { to: "/notifications", label: "Notifications", icon: Bell },
  ],
  employer: [
    { to: "/employer/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/employer/profile", label: "Org Profile", icon: Building2 },
    { to: "/employer/gigs/new", label: "Create Gig", icon: PlusCircle },
    { to: "/employer/gigs", label: "Manage Gigs", icon: Briefcase },
    { to: "/employer/work-payments", label: "Escrow & Payments", icon: Wallet },
    { to: "/employer/messages", label: "Admin Inbox", icon: Mail },
    { to: "/notifications", label: "Notifications", icon: Bell },
  ],
  admin: [
    { to: "/admin/mediator", label: "Mediator Console", icon: ShieldCheck },
    { to: "/admin/reviews", label: "Listing Review", icon: ShieldAlert },
    { to: "/admin/trust", label: "Trust, Users & Audit", icon: ClipboardList },
    { to: "/notifications", label: "Notifications", icon: Bell },
  ],
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const { session, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const { data: badges } = useQuery({
    queryKey: ["nav-badges"],
    queryFn: () => apiRequest<Record<string, number>>("/nav/badges"),
    enabled: Boolean(session),
    refetchInterval: 15000,
    refetchIntervalInBackground: false,
  });

  if (!session) return <>{children}</>;

  // Strictly role-scoped navigation — students/employers NEVER see admin routes.
  const links = NAV_ITEMS[session.role];

  const badgeCountFor = (to: string): number => {
    if (!badges) return 0;
    if (to === "/notifications") return badges.unread_notifications || 0;
    if (to === "/admin/mediator") return badges.mediator_total || 0;
    if (to === "/admin/reviews") return badges.open_reports || 0;
    if (to === "/employer/gigs") return badges.awaiting_applicants || 0;
    if (to === "/employer/work-payments") return badges.awaiting_deliverables || 0;
    return 0;
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      {/* Energetic Red-Accented Top Bar */}
      <header className="sticky top-0 z-30 h-16 border-b border-border bg-card px-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            aria-label="Toggle navigation menu"
            className="lg:hidden rounded-lg p-2 hover:bg-muted"
            onClick={() => setMobileOpen((v) => !v)}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
          <button
            onClick={() => navigate("/")}
            className="flex items-center gap-2 font-extrabold text-foreground text-lg tracking-tight"
          >
            <span className="h-8 w-8 rounded-xl bg-red-600 text-white flex items-center justify-center shadow-sm">
              <Sparkles className="h-4 w-4" />
            </span>
            <span>
              st.<span className="text-red-600">GigHouse</span>
            </span>
          </button>
          <Badge variant="default" className="hidden sm:inline-flex capitalize">
            {session.role}
          </Badge>
        </div>

        <Badge variant="warning" className="hidden md:inline-flex">
          Simulated Escrow & Payments • JWT Protected
        </Badge>

        <div className="flex items-center gap-2">
          <NotificationBell />
          <Button
            variant="ghost"
            size="icon"
            aria-label="Toggle Light/Dark theme"
            onClick={toggleTheme}
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
          <div className="hidden sm:flex flex-col items-end mr-1 leading-tight">
            <span className="text-xs font-semibold text-foreground">{session.displayName}</span>
            <span className="text-[11px] text-muted-foreground">{session.email}</span>
          </div>
          <Button variant="outline" size="sm" onClick={handleLogout}>
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </Button>
        </div>
      </header>

      <div className="flex flex-1">
        {/* Desktop Sidebar */}
        <aside className="hidden lg:flex lg:w-64 lg:flex-col border-r border-border bg-card p-4 justify-between">
          <nav className="space-y-1">
            {links.map(({ to, label, icon: Icon }) => {
              const count = badgeCountFor(to);
              return (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center justify-between gap-2 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition-all",
                      isActive
                        ? "bg-red-600 text-white shadow-sm"
                        : "text-muted-foreground hover:bg-surface hover:text-foreground"
                    )
                  }
                >
                  <span className="flex items-center gap-3 min-w-0">
                    <Icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{label}</span>
                  </span>
                  {count > 0 && (
                    <span className="min-w-[20px] h-5 px-1.5 rounded-full bg-red-600 text-white text-[11px] font-bold flex items-center justify-center tabular-nums shrink-0 border border-white/20">
                      {count > 99 ? "99+" : count}
                    </span>
                  )}
                </NavLink>
              );
            })}
          </nav>

          <div className="rounded-xl border border-border bg-surface p-3.5 text-xs space-y-1">
            <p className="font-bold text-foreground truncate">{session.displayName}</p>
            <p className="capitalize text-muted-foreground">{session.role} Account</p>
            {!session.emailVerified && (
              <NavLink to="/verify-email" className="text-red-600 font-semibold hover:underline block pt-1">
                Verify Email →
              </NavLink>
            )}
          </div>
        </aside>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <div className="fixed inset-0 z-40 lg:hidden flex">
            <div className="fixed inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
            <aside className="relative z-50 w-64 bg-card p-4 shadow-xl flex flex-col gap-1 border-r border-border">
              <div className="mb-4 flex items-center justify-between">
                <span className="font-extrabold text-foreground">
                  st.<span className="text-red-600">GigHouse</span>
                </span>
                <button onClick={() => setMobileOpen(false)}>
                  <X className="h-5 w-5" />
                </button>
              </div>
              {links.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold",
                      isActive ? "bg-red-600 text-white" : "text-muted-foreground hover:bg-surface"
                    )
                  }
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </NavLink>
              ))}
            </aside>
          </div>
        )}

        <main className="flex-1 min-w-0 p-4 sm:p-6 max-w-7xl mx-auto w-full">{children}</main>
      </div>
    </div>
  );
}
