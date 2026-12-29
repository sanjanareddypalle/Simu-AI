import React, { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  BookOpen,
  Bot,
  ChevronLeft,
  ChevronRight,
  Cpu,
  GraduationCap,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Settings,
  Shield,
  Sparkles,
  Sun,
  User as UserIcon,
  X,
} from "lucide-react";
import { useAuth } from "@/store/AuthContext";
import { useTheme } from "@/store/ThemeContext";
import { ModeBadge } from "@/components/ui";
import { cn, initials } from "@/utils/cn";

export function AppLayout() {
  const { user, logout, hasRole, llmMode, llmModel } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/marketplace", label: "Marketplace", icon: BookOpen },
    { to: "/scenarios/new", label: "Scenario Builder", icon: Sparkles },
    { to: "/analytics", label: "Analytics", icon: BarChart3 },
    { to: "/history", label: "History", icon: History },
    { to: "/agents", label: "Agent Monitor", icon: Bot },
  ];

  if (hasRole("trainer") || hasRole("admin")) {
    navItems.push({ to: "/trainer", label: "Trainer Portal", icon: GraduationCap });
  }
  if (hasRole("admin")) {
    navItems.push({ to: "/admin", label: "Admin Portal", icon: Shield });
  }

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const SidebarContent = () => (
    <div className="flex flex-col h-full">
      <div className="h-16 px-4 flex items-center justify-between border-b border-slate-200 dark:border-navy-800">
        <Link to="/dashboard" className="flex items-center gap-2.5 overflow-hidden">
          <div className="h-9 w-9 rounded-xl bg-electric-600 text-white flex items-center justify-center shrink-0">
            <Cpu className="h-5 w-5" />
          </div>
          {!collapsed && (
            <div className="leading-tight truncate">
              <div className="font-bold text-sm text-slate-900 dark:text-white tracking-tight">SimuVerse AI</div>
              <div className="text-[11px] text-slate-500 dark:text-slate-400">Adaptive Simulation</div>
            </div>
          )}
        </Link>
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="hidden lg:inline-flex p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800 text-slate-500"
          aria-label="Toggle sidebar"
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800 text-slate-500"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {navItems.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors",
                isActive
                  ? "bg-electric-600 text-white shadow-sm"
                  : "text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800"
              )
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            {!collapsed && <span className="truncate">{label}</span>}
          </NavLink>
        ))}

        <div className="pt-4 mt-4 border-t border-slate-200 dark:border-navy-800 space-y-1">
          <NavLink
            to="/profile"
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors",
                isActive
                  ? "bg-electric-600 text-white"
                  : "text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800"
              )
            }
          >
            <UserIcon className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Profile</span>}
          </NavLink>
          <NavLink
            to="/settings"
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors",
                isActive
                  ? "bg-electric-600 text-white"
                  : "text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800"
              )
            }
          >
            <Settings className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Settings</span>}
          </NavLink>
        </div>
      </nav>

      <div className="p-3 border-t border-slate-200 dark:border-navy-800">
        {user && (
          <div className={cn("flex items-center gap-3 px-2 py-2 rounded-xl", collapsed && "justify-center")}>
            <div className="h-8 w-8 rounded-full bg-violetaccent-600 text-white text-xs font-bold flex items-center justify-center shrink-0">
              {initials(user.full_name)}
            </div>
            {!collapsed && (
              <div className="flex-1 min-w-0">
                <div className="text-xs font-semibold text-slate-900 dark:text-white truncate">{user.full_name}</div>
                <div className="text-[11px] text-slate-500 dark:text-slate-400 truncate capitalize">{user.roles.join(", ")}</div>
              </div>
            )}
          </div>
        )}
        <button
          onClick={handleLogout}
          className="mt-1 w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-medium text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-500/10 transition-colors"
        >
          <LogOut className="h-4 w-4" />
          {!collapsed && <span>Sign Out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-navy-950 text-slate-900 dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden lg:flex flex-col border-r bg-white dark:bg-navy-900 transition-all duration-200 shrink-0 sticky top-0 h-screen",
          collapsed ? "w-20" : "w-64"
        )}
      >
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-64 bg-white dark:bg-navy-900 h-full border-r shadow-2xl">
            <SidebarContent />
          </div>
          <div className="flex-1 bg-black/50" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b bg-white/80 dark:bg-navy-900/80 backdrop-blur sticky top-0 z-30 px-4 lg:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <Activity className="h-3.5 w-3.5 text-emerald-500" />
              <span>Engine:</span>
              <span className="font-mono text-slate-700 dark:text-slate-200">{llmModel}</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <ModeBadge mode={llmMode} />
            <button
              onClick={toggleTheme}
              className="p-2 rounded-xl border hover:bg-slate-100 dark:hover:bg-navy-800 text-slate-600 dark:text-slate-300 transition-colors"
              aria-label="Switch color theme"
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}