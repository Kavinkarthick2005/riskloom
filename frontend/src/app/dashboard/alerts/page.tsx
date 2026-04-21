"use client";

import React, { useState } from "react";
import { 
  Bell, 
  History, 
  Settings, 
  CheckCircle, 
  Search, 
  Filter,
  ArrowRight,
  TrendingUp,
  Activity,
  ArrowDownCircle,
  PieChart,
  Zap,
  Info
} from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import { format } from "date-fns";
import AlertConfigPanel from "@/components/AlertConfigPanel";
import { clsx } from "clsx";
import toast from "react-hot-toast";

type TabType = "active" | "history" | "config";

const ALERT_META: Record<string, { label: string, color: string, bg: string, icon: any }> = {
  VOLATILITY_SPIKE: { label: "Volatility", color: "text-orange-500", bg: "bg-orange-500", icon: TrendingUp },
  VAR_BREACH: { label: "Value at Risk", color: "text-blue-500", bg: "bg-blue-500", icon: Activity },
  DRAWDOWN_LIMIT: { label: "Drawdown", color: "text-red-500", bg: "bg-red-500", icon: ArrowDownCircle },
  CONCENTRATION_RISK: { label: "Concentration", color: "text-yellow-500", bg: "bg-yellow-500", icon: PieChart },
  RSI_LEVEL: { label: "Technical RSI", color: "text-purple-500", bg: "bg-purple-500", icon: Zap },
};

export default function AlertsPage() {
  const [activeTab, setActiveTab] = useState<TabType>("active");
  const [selectedPortfolioId, setSelectedPortfolioId] = useState<string>("");
  const queryClient = useQueryClient();

  // Fetch portfolios for the dropdowns
  const { data: portfolios } = useQuery({
    queryKey: ["portfolios"],
    queryFn: async () => {
      const res = await api.get("/api/portfolio/");
      return res.data;
    }
  });

  // Default to first portfolio if none selected
  const currentPortfolioId = selectedPortfolioId || (portfolios?.[0]?.portfolio_id || "");

  // Fetch Alerts for the current portfolio
  const { data: alertsData, isLoading: alertsLoading } = useQuery({
    queryKey: ["alerts", currentPortfolioId],
    queryFn: async () => {
      if (!currentPortfolioId) return { items: [], total: 0 };
      const res = await api.get(`/api/alerts/${currentPortfolioId}?limit=100`);
      return res.data;
    },
    enabled: !!currentPortfolioId
  });

  const alerts = alertsData?.items || [];
  const activeAlerts = alerts.filter((a: any) => !a.is_read);

  const markReadMutation = useMutation({
    mutationFn: async (alertId: string) => {
      await api.put(`/api/alerts/${alertId}/read`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      toast.success("Alert marked as read");
    }
  });

  const markAllReadMutation = useMutation({
    mutationFn: async () => {
      if (!currentPortfolioId) return;
      await api.put(`/api/alerts/${currentPortfolioId}/read-all`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["notifications"] });
      toast.success("All alerts marked as read");
    }
  });

  return (
    <div className="space-y-8 animate-in fade-in duration-500">
      {/* Header & Portfolio Selector */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-[#F1F5F9]">Portfolio Risk Alerts</h1>
          <p className="text-[#94A3B8] mt-1 text-sm">Monitor and configure threshold breaches across your portfolios.</p>
        </div>
        <div className="flex items-center gap-3">
          <label className="text-xs font-bold text-[#475569] uppercase pr-1">Focus</label>
          <select 
            value={currentPortfolioId}
            onChange={(e) => setSelectedPortfolioId(e.target.value)}
            className="bg-[#1E293B] border border-[#334155] text-sm text-[#F1F5F9] rounded-lg px-4 py-2 focus:outline-none focus:border-[#3B82F6]"
          >
            {portfolios?.map((p: any) => (
              <option key={p.portfolio_id} value={p.portfolio_id}>{p.name}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Custom Tab Switcher */}
      <div className="p-1 bg-[#1A2234] rounded-xl inline-flex border border-[#334155]/30">
        {[
          { id: "active", label: "Active Alerts", icon: Bell, count: activeAlerts.length },
          { id: "history", label: "All History", icon: History },
          { id: "config", label: "Threshold Config", icon: Settings },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id as TabType)}
            className={clsx(
              "flex items-center gap-2 px-6 py-2.5 rounded-lg text-sm font-medium transition-all relative overflow-hidden",
              activeTab === tab.id 
                ? "bg-[#3B82F6] text-white shadow-lg" 
                : "text-[#94A3B8] hover:bg-[#334155] hover:text-[#F1F5F9]"
            )}
          >
            <tab.icon size={16} />
            {tab.label}
            {tab.count !== undefined && tab.count > 0 && (
              <span className={clsx(
                "ml-1 flex items-center justify-center w-5 h-5 rounded-full text-[10px] font-bold",
                activeTab === tab.id ? "bg-white text-[#3B82F6]" : "bg-red-500 text-white"
              )}>
                {tab.count}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="mt-6">
        {activeTab === "active" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-[#94A3B8] text-xs font-bold uppercase tracking-wider">
                Showing {activeAlerts.length} unread alerts
              </h3>
              {activeAlerts.length > 0 && (
                <button 
                  onClick={() => markAllReadMutation.mutate()}
                  className="text-xs text-[#3B82F6] hover:underline font-medium flex items-center gap-2"
                >
                  <CheckCircle size={14} />
                  Mark all as read
                </button>
              )}
            </div>

            {activeAlerts.length > 0 ? (
              <div className="grid grid-cols-1 gap-3">
                {activeAlerts.map((alert: any) => {
                  const meta = ALERT_META[alert.alert_type] || { label: alert.alert_type, color: "text-[#94A3B8]", bg: "bg-[#334155]" };
                  return (
                    <div key={alert.alert_id} className="bg-[#1E293B] border border-[#334155] rounded-xl overflow-hidden flex transition-all hover:bg-[#202D40] group shadow-sm">
                      <div className={clsx("w-1.5 shrink-0", meta.bg)} />
                      <div className="flex-1 p-5 flex items-center justify-between">
                        <div className="flex items-start gap-4">
                          <div className={clsx("p-2 rounded-lg bg-white/5", meta.color)}>
                            {meta.icon && <meta.icon size={20} />}
                          </div>
                          <div>
                            <div className="flex items-center gap-2 mb-1">
                              <span className={clsx("text-[10px] font-bold uppercase tracking-widest px-1.5 py-0.5 rounded", meta.bg, "text-white")}>
                                {meta.label}
                              </span>
                              <span className="text-[10px] text-[#475569]">&bull;</span>
                              <span className="text-[10px] font-bold text-[#F1F5F9] uppercase tracking-wide">
                                {portfolios?.find((p: any) => p.portfolio_id === alert.portfolio_id)?.name}
                              </span>
                            </div>
                            <p className="text-[#F1F5F9] font-medium">{alert.message}</p>
                            <div className="flex items-center gap-3 mt-2">
                              <div className="text-[11px] text-[#94A3B8] flex items-center gap-1">
                                <span className={clsx("font-bold", meta.color)}>{alert.current_value}</span> triggered 
                                (vs <span className="text-[#F1F5F9]">{alert.threshold_value}</span> threshold)
                              </div>
                              <span className="text-[11px] text-[#475569]">|</span>
                              <span className="text-[11px] text-[#475569]">
                                {format(new Date(alert.triggered_at), "MMM d, HH:mm")}
                              </span>
                            </div>
                          </div>
                        </div>
                        <button 
                          onClick={() => markReadMutation.mutate(alert.alert_id)}
                          className="opacity-0 group-hover:opacity-100 transition-opacity p-2 text-[#475569] hover:text-[#3B82F6] hover:bg-[#3B82F6]/10 rounded-lg"
                        >
                          <CheckCircle size={20} />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center py-20 bg-[#1E293B]/50 rounded-2xl border border-dashed border-[#334155]">
                <div className="w-16 h-16 bg-[#3B82F6]/10 rounded-full flex items-center justify-center text-[#3B82F6] mb-4">
                  <CheckCircle size={32} />
                </div>
                <h3 className="text-xl font-bold text-[#F1F5F9]">All Clear!</h3>
                <p className="text-[#94A3B8] mt-2">No unread alerts for this portfolio.</p>
              </div>
            )}
          </div>
        )}

        {activeTab === "history" && (
          <div className="bg-[#1E293B] border border-[#334155] rounded-xl overflow-hidden shadow-xl">
            <div className="p-4 border-b border-[#334155] bg-[#1A2234] flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="relative">
                  <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#475569]" />
                  <input 
                    placeholder="Search history..."
                    className="bg-[#0F172A] border border-[#334155] rounded-lg pl-9 pr-4 py-1.5 text-xs text-[#F1F5F9] focus:outline-none focus:border-[#3B82F6] w-64"
                  />
                </div>
                <button className="flex items-center gap-2 px-3 py-1.5 text-xs text-[#94A3B8] hover:bg-[#334155] rounded-lg border border-[#334155] transition-colors">
                  <Filter size={14} />
                  Filter
                </button>
              </div>
              <div className="text-xs text-[#475569]">
                Showing last {alerts.length} events
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="bg-[#0F172A]/50 text-[10px] text-[#475569] uppercase tracking-widest font-bold">
                    <th className="px-6 py-4">Type</th>
                    <th className="px-6 py-4">Message</th>
                    <th className="px-6 py-4">Current</th>
                    <th className="px-6 py-4">Threshold</th>
                    <th className="px-6 py-4">Triggered At</th>
                    <th className="px-6 py-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#334155]">
                  {alerts.map((alert: any) => {
                    const meta = ALERT_META[alert.alert_type] || { label: alert.alert_type, color: "text-[#94A3B8]", icon: Info };
                    return (
                      <tr key={alert.alert_id} className="hover:bg-[#334155]/20 text-sm transition-colors group">
                        <td className="px-6 py-4 shrink-0">
                          <div className={clsx("flex items-center gap-2 font-bold text-xs uppercase tracking-tight", meta.color)}>
                            <meta.icon size={14} />
                            {meta.label}
                          </div>
                        </td>
                        <td className="px-6 py-4 text-[#F1F5F9] font-medium max-w-xs">{alert.message}</td>
                        <td className="px-6 py-4 font-bold text-red-400">{alert.current_value}</td>
                        <td className="px-6 py-4 text-[#94A3B8]">{alert.threshold_value}</td>
                        <td className="px-6 py-4 text-[#475569] text-xs">
                          {format(new Date(alert.triggered_at), "yyyy-MM-dd HH:mm:ss")}
                        </td>
                        <td className="px-6 py-4">
                          {alert.is_read ? (
                            <div className="flex items-center gap-2 text-emerald-500 text-[10px] font-bold uppercase transition-all opacity-40">
                              <CheckCircle size={14} /> Read
                            </div>
                          ) : (
                            <div className="flex items-center gap-2 text-blue-500 text-[10px] font-bold uppercase animate-pulse">
                              <Bell size={14} /> Unread
                            </div>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {activeTab === "config" && (
          <div className="space-y-6">
            <div className="bg-[#3B82F6]/10 border border-[#3B82F6]/30 p-6 rounded-2xl flex items-start gap-4">
              <div className="p-3 bg-[#3B82F6] text-white rounded-xl shadow-lg shadow-[#3B82F6]/20">
                <Settings size={28} />
              </div>
              <div>
                <h2 className="text-xl font-bold text-[#F1F5F9]">Custom Notification Rules</h2>
                <p className="text-[#94A3B8] text-sm mt-1 max-w-2xl leading-relaxed">
                  Configure specific risk thresholds for <strong>{portfolios?.find((p: any) => p.portfolio_id === currentPortfolioId)?.name}</strong>. 
                  Alerts are triggered during analysis and can be received via email and the dashboard Notification Bell.
                </p>
              </div>
            </div>
            
            <AlertConfigPanel portfolioId={currentPortfolioId} />
          </div>
        )}
      </div>
    </div>
  );
}
