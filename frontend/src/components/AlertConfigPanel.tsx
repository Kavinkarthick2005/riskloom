"use client";

import React, { useState, useEffect } from "react";
import { 
  Zap, 
  TrendingUp, 
  ArrowDownCircle, 
  PieChart, 
  Activity, 
  Save, 
  Info,
  Loader2
} from "lucide-react";
import api from "@/lib/api";
import toast from "react-hot-toast";

interface AlertConfig {
  alert_type: string;
  threshold_value: number;
  is_active: boolean;
}

interface AlertConfigPanelProps {
  portfolioId: string;
}

const ALERT_TYPES = [
  {
    id: "VOLATILITY_SPIKE",
    label: "Volatility Spike",
    description: "Triggers when portfolio volatility exceeds this percentage.",
    icon: TrendingUp,
    unit: "%",
    default: 25,
    color: "text-orange-500",
    bgColor: "bg-orange-500/10",
  },
  {
    id: "VAR_BREACH",
    label: "VaR Breach",
    description: "Triggers if 95% Value at Risk exceeds this % of portfolio.",
    icon: Activity,
    unit: "%",
    default: 5,
    color: "text-blue-500",
    bgColor: "bg-blue-500/10",
  },
  {
    id: "DRAWDOWN_LIMIT",
    label: "Drawdown Limit",
    description: "Triggers if portfolio drops more than this from its peak.",
    icon: ArrowDownCircle,
    unit: "%",
    default: 15,
    color: "text-red-500",
    bgColor: "bg-red-500/10",
  },
  {
    id: "CONCENTRATION_RISK",
    label: "Concentration Risk",
    description: "Triggers if any single holding exceeds this percentage.",
    icon: PieChart,
    unit: "%",
    default: 40,
    color: "text-yellow-500",
    bgColor: "bg-yellow-500/10",
  },
  {
    id: "RSI_LEVEL",
    label: "RSI Overbought",
    description: "Triggers when a holding's RSI exceeds this level (0-100).",
    icon: Zap,
    unit: "",
    default: 70,
    color: "text-purple-500",
    bgColor: "bg-purple-500/10",
  },
];

export default function AlertConfigPanel({ portfolioId }: AlertConfigPanelProps) {
  const [configs, setConfigs] = useState<AlertConfig[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (portfolioId) {
      fetchConfigs();
    }
  }, [portfolioId]);

  const fetchConfigs = async () => {
    setLoading(true);
    try {
      const res = await api.get(`/api/alerts/config/${portfolioId}`);
      setConfigs(res.data);
    } catch (error) {
      console.error("Failed to fetch alert configs", error);
    } finally {
      setLoading(false);
    }
  };

  const handleToggle = (type: string) => {
    setConfigs(prev => {
      const existing = prev.find(c => c.alert_type === type);
      if (existing) {
        return prev.map(c => c.alert_type === type ? { ...c, is_active: !c.is_active } : c);
      } else {
        const typeInfo = ALERT_TYPES.find(t => t.id === type);
        return [...prev, { alert_type: type, threshold_value: typeInfo?.default || 0, is_active: true }];
      }
    });
  };

  const handleThresholdChange = (type: string, value: string) => {
    const numValue = parseFloat(value) || 0;
    setConfigs(prev => {
      const existing = prev.find(c => c.alert_type === type);
      if (existing) {
        return prev.map(c => c.alert_type === type ? { ...c, threshold_value: numValue } : c);
      } else {
        return [...prev, { alert_type: type, threshold_value: numValue, is_active: true }];
      }
    });
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.put(`/api/alerts/config/${portfolioId}`, configs);
      toast.success("Alert settings saved successfully");
    } catch (error) {
      toast.error("Failed to save alert settings");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-12 bg-[#1E293B] rounded-xl border border-[#334155]">
        <Loader2 className="w-8 h-8 text-[#3B82F6] animate-spin mb-4" />
        <p className="text-[#94A3B8]">Loading thresholds...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4">
        {ALERT_TYPES.map((type) => {
          const config = configs.find(c => c.alert_type === type.id) || {
            alert_type: type.id,
            threshold_value: type.default,
            is_active: false
          };

          return (
            <div 
              key={type.id}
              className={`p-6 rounded-xl border transition-all ${
                config.is_active 
                  ? "bg-[#1E293B] border-[#3B82F6]/30 shadow-lg shadow-[#3B82F6]/5" 
                  : "bg-[#0F172A]/50 border-[#334155] opacity-80"
              }`}
            >
              <div className="flex flex-col md:flex-row md:items-center gap-6">
                {/* Icon & Label */}
                <div className="flex items-start gap-4 md:w-1/3">
                  <div className={`p-3 rounded-lg ${type.bgColor} ${type.color}`}>
                    <type.icon size={24} />
                  </div>
                  <div>
                    <h4 className="font-semibold text-[#F1F5F9]">{type.label}</h4>
                    <p className="text-xs text-[#94A3B8] mt-1">{type.description}</p>
                  </div>
                </div>

                {/* Configuration Controls */}
                <div className="flex-1 flex items-center justify-end gap-6">
                  {/* Threshold Input */}
                  <div className="flex items-center gap-2">
                    <label className="text-xs font-medium text-[#475569] uppercase">Threshold</label>
                    <div className="relative">
                      <input
                        type="number"
                        value={config.threshold_value}
                        onChange={(e) => handleThresholdChange(type.id, e.target.value)}
                        disabled={!config.is_active}
                        className="w-24 bg-[#0F172A] border border-[#334155] rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-[#3B82F6] disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                      />
                      {type.unit && (
                        <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[#475569]">
                          {type.unit}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Toggle Switch */}
                  <div className="flex items-center gap-3">
                    <span className={`text-xs font-bold uppercase ${config.is_active ? "text-[#3B82F6]" : "text-[#475569]"}`}>
                      {config.is_active ? "Enabled" : "Disabled"}
                    </span>
                    <button
                      onClick={() => handleToggle(type.id)}
                      className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors focus:outline-none ${
                        config.is_active ? "bg-[#3B82F6]" : "bg-[#334155]"
                      }`}
                    >
                      <span
                        className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
                          config.is_active ? "translate-x-6" : "translate-x-1"
                        }`}
                      />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="flex items-center justify-between p-6 bg-[#1A2234] rounded-xl border border-[#334155]/50">
        <div className="flex items-center gap-3 text-[#94A3B8]">
          <Info size={18} />
          <p className="text-xs">Alerts are evaluated automatically after each portfolio risk analysis.</p>
        </div>
        <button
          onClick={handleSave}
          disabled={saving}
          className="flex items-center gap-2 px-6 py-2.5 bg-[#3B82F6] hover:bg-[#2563EB] disabled:bg-[#334155] text-white rounded-lg font-semibold transition-all shadow-lg shadow-[#3B82F6]/20"
        >
          {saving ? <Loader2 size={18} className="animate-spin" /> : <Save size={18} />}
          Save Alert Settings
        </button>
      </div>
    </div>
  );
}
