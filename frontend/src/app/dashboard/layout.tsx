"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { 
  LayoutDashboard, 
  Briefcase, 
  BarChart2, 
  Bell, 
  FileText, 
  LogOut, 
  Menu, 
  X,
  User as UserIcon,
  ChevronRight
} from "lucide-react";
import { clsx } from "clsx";

const navItems = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Portfolios", href: "/dashboard/portfolios", icon: Briefcase },
  { label: "Analysis", href: "/dashboard/analysis", icon: BarChart2 },
  { label: "Alerts", href: "/dashboard/alerts", icon: Bell },
  { label: "Reports", href: "/dashboard/reports", icon: FileText },
];

import NotificationBell from "@/components/NotificationBell";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const pathname = usePathname();
  const { user, userProfile, logout } = useAuth();

  const toggleSidebar = () => setSidebarOpen(!sidebarOpen);

  return (
    <div className="flex min-h-screen bg-[#0F172A] text-[#F1F5F9]">
      {/* Mobile Header */}
      <div className="lg:hidden fixed top-0 left-0 right-0 h-16 bg-[#1E293B] border-b border-[#334155] flex items-center justify-between px-4 z-40">
        <h1 className="text-xl font-bold text-[#3B82F6]">RiskLoom</h1>
        <div className="flex items-center gap-2">
          <NotificationBell />
          <button onClick={toggleSidebar} className="p-2 text-[#F1F5F9]">
            {sidebarOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>
      </div>

      {/* Sidebar Overlay */}
      {sidebarOpen && (
        <div 
          className="fixed inset-0 bg-black/60 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside className={clsx(
        "fixed lg:static inset-y-0 left-0 w-[240px] bg-[#1E293B] border-r border-[#334155] flex flex-col z-50 transition-transform duration-300 lg:translate-x-0",
        sidebarOpen ? "translate-x-0" : "-translate-x-full"
      )}>
        <div className="p-6">
          <h1 className="text-2xl font-bold text-[#3B82F6] tracking-tight">RiskLoom</h1>
          <p className="text-[10px] text-[#475569] uppercase font-bold tracking-widest mt-1">Institutional Grade</p>
        </div>

        <nav className="flex-1 px-4 py-4 space-y-1">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setSidebarOpen(false)}
                className={clsx(
                  "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all group",
                  isActive 
                    ? "bg-[#3B82F6] text-white shadow-lg shadow-[#3B82F6]/20" 
                    : "text-[#94A3B8] hover:bg-[#334155] hover:text-[#F1F5F9]"
                )}
              >
                <item.icon size={18} className={clsx(isActive ? "text-white" : "text-[#475569] group-hover:text-[#3B82F6]")} />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-[#334155] bg-[#0F172A]/30">
          <div className="flex items-center gap-3 mb-4 px-2">
            <div className="w-10 h-10 rounded-full bg-[#334155] flex items-center justify-center text-[#3B82F6] border border-[#475569]">
              {user?.photoURL ? (
                <img src={user.photoURL} alt="" className="w-full h-full rounded-full" />
              ) : (
                <UserIcon size={20} />
              )}
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-semibold truncate text-[#F1F5F9]">{user?.displayName || "User"}</p>
              <p className="text-[10px] text-[#475569] truncate capitalize">{userProfile?.role || "Portfolio Manager"}</p>
            </div>
          </div>
          
          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium text-red-400 hover:bg-red-400/10 transition-colors"
          >
            <LogOut size={18} />
            Logout
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 lg:pl-0 pt-16 lg:pt-0 min-h-screen flex flex-col">
        {/* Desktop Header */}
        <header className="hidden lg:flex h-16 bg-[#1A2234] border-b border-[#334155] items-center justify-between px-8 shrink-0">
          <div>
            <h2 className="text-lg font-semibold text-[#F1F5F9]">
              {navItems.find(item => item.href === pathname)?.label || "Dashboard"}
            </h2>
          </div>
          <div className="flex items-center gap-4">
            <NotificationBell />
            <div className="h-6 w-px bg-[#334155]" />
            <div className="flex items-center gap-3">
              <div className="text-right">
                <p className="text-xs font-semibold text-[#F1F5F9]">{user?.displayName || "User"}</p>
                <p className="text-[10px] text-[#3B82F6] font-medium uppercase tracking-wider">{userProfile?.role || "Investor"}</p>
              </div>
              <div className="w-8 h-8 rounded-full bg-[#3B82F6]/20 border border-[#3B82F6]/50 flex items-center justify-center text-[#3B82F6]">
                {user?.photoURL ? (
                  <img src={user.photoURL} alt="" className="w-full h-full rounded-full" />
                ) : (
                  <UserIcon size={14} />
                )}
              </div>
            </div>
          </div>
        </header>

        <div className="flex-1 p-4 lg:p-8 overflow-auto">
          {children}
        </div>
      </main>
    </div>
  );
}
