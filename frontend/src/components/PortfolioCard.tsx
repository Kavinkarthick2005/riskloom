import React from "react";
import { Portfolio } from "@/lib/hooks/usePortfolios";
import { TrendingUp, TrendingDown, Shield, BarChart3, ArrowRight } from "lucide-react";
import Link from "next/link";
import { clsx } from "clsx";

interface PortfolioCardProps {
  portfolio: Portfolio;
}

const riskColors = {
  LOW: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
  MODERATE: "text-yellow-400 bg-yellow-400/10 border-yellow-400/20",
  HIGH: "text-orange-400 bg-orange-400/10 border-orange-400/20",
  CRITICAL: "text-red-400 bg-red-400/10 border-red-400/20",
};

export const PortfolioCard: React.FC<PortfolioCardProps> = ({ portfolio }) => {
  const isPositive = portfolio.total_pnl >= 0;

  return (
    <div className="bg-[#1E293B] border border-[#334155] rounded-xl p-5 hover:border-[#3B82F6]/50 transition-all group">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="text-lg font-semibold text-[#F1F5F9] group-hover:text-[#3B82F6] transition-colors">
            {portfolio.name}
          </h3>
          <p className="text-xs text-[#94A3B8] mt-1 line-clamp-1">{portfolio.description || "No description"}</p>
        </div>
        <div className={clsx("px-2 py-0.5 rounded text-[10px] font-bold border", riskColors[portfolio.risk_level])}>
          {portfolio.risk_level}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-6">
        <div>
          <p className="text-[10px] uppercase tracking-wider text-[#475569] font-bold mb-1">Total Value</p>
          <p className="text-xl font-bold text-[#F1F5F9]">
            {new Intl.NumberFormat("en-US", { style: "currency", currency: portfolio.base_currency }).format(portfolio.total_value)}
          </p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-[#475569] font-bold mb-1">P&L</p>
          <div className={clsx("flex items-center gap-1 font-bold", isPositive ? "text-[#10B981]" : "text-[#EF4444]")}>
            {isPositive ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
            <span>{portfolio.pnl_percentage.toFixed(2)}%</span>
          </div>
        </div>
      </div>

      <div className="flex items-center gap-4 text-xs text-[#94A3B8] mb-6">
        <div className="flex items-center gap-1.5">
          <Shield size={14} className="text-[#475569]" />
          <span>{portfolio.holdings_count} Assets</span>
        </div>
        <div className="flex items-center gap-1.5">
          <BarChart3 size={14} className="text-[#475569]" />
          <span>{portfolio.base_currency}</span>
        </div>
      </div>

      <div className="flex gap-2">
        <Link 
          href={`/dashboard/portfolios/${portfolio.id}`}
          className="flex-1 bg-[#3B82F6] hover:bg-[#2563EB] text-white text-center py-2 rounded-lg text-sm font-semibold transition-colors flex items-center justify-center gap-2"
        >
          View <ArrowRight size={14} />
        </Link>
        <Link
          href={`/dashboard/analysis?id=${portfolio.id}`}
          className="flex-1 bg-transparent border border-[#334155] hover:bg-[#334155] text-[#F1F5F9] text-center py-2 rounded-lg text-sm font-semibold transition-all"
        >
          Analyse
        </Link>
      </div>
    </div>
  );
};
