"use client";

import React, { useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { usePortfolios } from "@/lib/hooks/usePortfolios";
import { PortfolioCard } from "@/components/PortfolioCard";
import { CreatePortfolioModal } from "@/components/CreatePortfolioModal";
import { 
  Plus, 
  Search, 
  TrendingUp, 
  TrendingDown, 
  Briefcase, 
  Bell, 
  Wallet,
  ArrowUpRight,
  PlusCircle
} from "lucide-react";
import { format } from "date-fns";
import { clsx } from "clsx";

export default function DashboardPage() {
  const { user } = useAuth();
  const { data: portfolios, isLoading } = usePortfolios();
  const [isModalOpen, setIsModalOpen] = useState(false);

  const totalValue = portfolios?.reduce((acc, p) => acc + p.total_value, 0) || 0;
  const totalPnL = portfolios?.reduce((acc, p) => acc + p.total_pnl, 0) || 0;
  const isPnLPositive = totalPnL >= 0;

  const metrics = [
    { label: "Total Portfolio Value", value: `$${totalValue.toLocaleString()}`, icon: Wallet, color: "text-[#3B82F6]" },
    { 
      label: "Total P&L", 
      value: `${isPnLPositive ? "+" : ""}$${totalPnL.toLocaleString()}`, 
      icon: isPnLPositive ? TrendingUp : TrendingDown, 
      color: isPnLPositive ? "text-[#10B981]" : "text-[#EF4444]" 
    },
    { label: "Active Portfolios", value: portfolios?.length || 0, icon: Briefcase, color: "text-purple-400" },
    { label: "Unread Alerts", value: "3", icon: Bell, color: "text-orange-400" },
  ];

  return (
    <div className="space-y-8 animate-in fade-in duration-500">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Good morning, {user?.displayName?.split(" ")[0] || "Trader"}</h1>
          <p className="text-[#94A3B8] text-sm mt-1">{format(new Date(), "EEEE, MMMM do, yyyy")}</p>
        </div>
        <button
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-2 bg-[#3B82F6] hover:bg-[#2563EB] text-white px-4 py-2.5 rounded-lg font-semibold transition-all shadow-lg shadow-[#3B82F6]/20"
        >
          <Plus size={20} />
          Create Portfolio
        </button>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {metrics.map((metric, i) => (
          <div key={i} className="bg-[#1E293B] border border-[#334155] p-5 rounded-xl shadow-sm">
            <div className="flex items-center justify-between mb-3">
              <div className={clsx("p-2 rounded-lg bg-[#0F172A]", metric.color)}>
                <metric.icon size={20} />
              </div>
              <ArrowUpRight size={16} className="text-[#475569]" />
            </div>
            <p className="text-xs font-bold text-[#475569] uppercase tracking-wider">{metric.label}</p>
            <p className="text-2xl font-bold mt-1">{metric.value}</p>
          </div>
        ))}
      </div>

      {/* Portfolios Section */}
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold">My Portfolios</h2>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-[#475569]" size={16} />
            <input
              type="text"
              placeholder="Search portfolios..."
              className="bg-[#1E293B] border border-[#334155] rounded-lg py-1.5 pl-10 pr-4 text-sm focus:outline-none focus:ring-1 focus:ring-[#3B82F6] transition-all w-64"
            />
          </div>
        </div>

        {isLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
            {[1, 2, 3].map((i) => (
              <div key={i} className="bg-[#1E293B] border border-[#334155] rounded-xl p-5 h-[230px] animate-pulse">
                <div className="flex justify-between mb-6">
                  <div className="w-1/2 h-6 bg-[#334155] rounded"></div>
                  <div className="w-1/4 h-6 bg-[#334155] rounded"></div>
                </div>
                <div className="space-y-4">
                  <div className="w-full h-10 bg-[#334155] rounded"></div>
                  <div className="w-2/3 h-4 bg-[#334155] rounded"></div>
                  <div className="w-full h-10 bg-[#334155] rounded"></div>
                </div>
              </div>
            ))}
          </div>
        ) : portfolios && portfolios.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
            {portfolios.map((portfolio) => (
              <PortfolioCard key={portfolio.id} portfolio={portfolio} />
            ))}
          </div>
        ) : (
          <div className="bg-[#1E293B]/50 border-2 border-dashed border-[#334155] rounded-2xl py-20 flex flex-col items-center justify-center text-center px-4">
            <div className="w-16 h-16 bg-[#0F172A] rounded-2xl flex items-center justify-center text-[#3B82F6] mb-4 border border-[#334155]">
              <Briefcase size={32} />
            </div>
            <h3 className="text-xl font-bold mb-2">No portfolios found</h3>
            <p className="text-[#94A3B8] max-w-sm mb-8">
              Start by creating your first portfolio to begin tracking assets and analysing institutional risk.
            </p>
            <button
              onClick={() => setIsModalOpen(true)}
              className="flex items-center gap-2 bg-[#F1F5F9] hover:bg-white text-[#0F172A] px-6 py-3 rounded-xl font-bold transition-all"
            >
              <PlusCircle size={20} />
              Create First Portfolio
            </button>
          </div>
        )}
      </div>

      <CreatePortfolioModal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} />
    </div>
  );
}
