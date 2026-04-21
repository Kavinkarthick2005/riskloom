"use client";

import React from "react";
import { TrendingUp, TrendingDown, DollarSign, BarChart3, Scale } from "lucide-react";

interface PortfolioSummaryProps {
  totalValue: number;
  totalCost: number;
  currency: string;
}

export function PortfolioSummary({ totalValue, totalCost, currency }: PortfolioSummaryProps) {
  const pl = totalValue - totalCost;
  const plPercent = totalCost > 0 ? (pl / totalCost) * 100 : 0;
  const isPositive = pl >= 0;

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
      <SummaryItem 
        label="Total Value" 
        value={totalValue} 
        currency={currency} 
        icon={<DollarSign className="w-5 h-5 text-blue-400" />} 
      />
      <SummaryItem 
        label="Cost Basis" 
        value={totalCost} 
        currency={currency} 
        icon={<Scale className="w-5 h-5 text-slate-400" />} 
      />
      <SummaryItem 
        label="P&L Amount" 
        value={pl} 
        currency={currency} 
        icon={isPositive ? <TrendingUp className="w-5 h-5 text-emerald-400" /> : <TrendingDown className="w-5 h-5 text-rose-400" />}
        isPL
      />
      <SummaryItem 
        label="P&L %" 
        value={plPercent} 
        isPercent 
        icon={<BarChart3 className="w-5 h-5 text-blue-400" />}
        isPL
      />
    </div>
  );
}

function SummaryItem({ label, value, currency, icon, isPercent, isPL }: any) {
  const isPositive = value >= 0;
  
  return (
    <div className="bg-slate-900/50 border border-slate-800 p-6 rounded-2xl backdrop-blur-sm shadow-xl">
      <div className="flex items-center gap-3 mb-2">
        <div className="p-2 bg-slate-800 rounded-lg">{icon}</div>
        <span className="text-sm font-medium text-slate-400">{label}</span>
      </div>
      <div className="flex items-baseline gap-2">
        <span className={isPL ? (isPositive ? "text-emerald-400 font-bold text-2xl" : "text-rose-400 font-bold text-2xl") : "font-bold text-2xl"}>
          {isPercent ? "" : (value < 0 ? "-" : "") + (currency === "INR" ? "₹" : "$")}
          {Math.abs(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          {isPercent ? "%" : ""}
        </span>
      </div>
    </div>
  );
}
