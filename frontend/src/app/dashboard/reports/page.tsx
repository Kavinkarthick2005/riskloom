"use client";

import React, { useState, useEffect } from "react";
import { 
  FileText, 
  Plus, 
  Download, 
  Loader2, 
  Calendar, 
  BrainCircuit, 
  ShieldAlert,
  Search,
  ExternalLink,
  ChevronRight,
  X
} from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import { format } from "date-fns";
import { clsx } from "clsx";
import toast from "react-hot-toast";

interface Report {
  report_id: string;
  generated_at: string;
  pdf_url: string;
  risk_score: number;
  risk_level: string;
}

export default function ReportsPage() {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedPortfolioId, setSelectedPortfolioId] = useState("");
  const [includeAI, setIncludeAI] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [taskId, setTaskId] = useState<string | null>(null);
  const queryClient = useQueryClient();

  const { data: portfolios } = useQuery({
    queryKey: ["portfolios"],
    queryFn: async () => {
      const res = await api.get("/api/portfolio/");
      return res.data;
    }
  });

  const { data: reportsData, isLoading: isLoadingReports } = useQuery({
    queryKey: ["reports", selectedPortfolioId],
    queryFn: async () => {
      const id = selectedPortfolioId || portfolios?.[0]?.portfolio_id;
      if (!id) return { items: [] };
      const res = await api.get(`/api/reports/${id}`);
      return res.data;
    },
    enabled: portfolios && portfolios.length > 0
  });

  // Polling for task status
  useEffect(() => {
    let interval: any;
    if (taskId) {
      interval = setInterval(async () => {
        try {
          const res = await api.get(`/api/risk/status/${taskId}`);
          if (res.data.status === "SUCCESS" || res.data.status === "complete") {
            setTaskId(null);
            setGenerating(false);
            setIsModalOpen(false);
            queryClient.invalidateQueries({ queryKey: ["reports"] });
            toast.success("Risk report generated successfully!");
          } else if (res.data.status === "FAILURE") {
            setTaskId(null);
            setGenerating(false);
            toast.error("Failed to generate report.");
          }
        } catch (error) {
          console.error("Polling error", error);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [taskId, queryClient]);

  const generateMutation = useMutation({
    mutationFn: async () => {
      const id = selectedPortfolioId || portfolios?.[0]?.portfolio_id;
      return api.post(`/api/reports/generate/${id}`, { include_ai_narrative: includeAI });
    },
    onSuccess: (res) => {
      setTaskId(res.data.task_id);
      setGenerating(true);
    },
    onError: () => toast.error("Generation request failed")
  });

  const handleDownload = async (reportId: string) => {
    try {
      const res = await api.get(`/api/reports/download/${reportId}`);
      window.open(`${process.env.NEXT_PUBLIC_API_BASE_URL}${res.data.download_url}`, "_blank");
    } catch (error) {
      toast.error("Download failed");
    }
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-500">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <h1 className="text-3xl font-bold text-[#F1F5F9]">Audit Reports</h1>
          <p className="text-[#94A3B8] mt-1 text-sm">Download professional PDF risk assessments and compliance audits.</p>
        </div>
        <button
          onClick={() => setIsModalOpen(true)}
          className="flex items-center gap-2 px-6 py-3 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-xl font-semibold transition-all shadow-lg shadow-[#3B82F6]/20 group"
        >
          <Plus size={20} className="group-hover:rotate-90 transition-transform duration-300" />
          Generate New Report
        </button>
      </div>

      {/* Hero Stats / Filters Area */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-[#1A2234] border border-[#334155] p-6 rounded-2xl">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-xs font-bold text-[#475569] uppercase tracking-widest">Total Reports</h3>
            <div className="p-2 bg-[#334155] rounded-lg text-[#F1F5F9]"><FileText size={16} /></div>
          </div>
          <p className="text-4xl font-bold text-[#F1F5F9]">{reportsData?.total || 0}</p>
          <p className="text-xs text-[#475569] mt-2">PDF documents archived locally</p>
        </div>

        <div className="md:col-span-2 bg-[#1E293B] border border-[#334155] p-6 rounded-2xl flex flex-col justify-center">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-[#3B82F6]/10 text-[#3B82F6] rounded-xl"><Calendar size={24} /></div>
            <div>
              <h4 className="font-semibold text-[#F1F5F9]">Archive Explorer</h4>
              <p className="text-xs text-[#94A3B8] mt-1">Select a portfolio to view all generated audit history.</p>
            </div>
            <div className="ml-auto">
              <select 
                value={selectedPortfolioId}
                onChange={(e) => setSelectedPortfolioId(e.target.value)}
                className="bg-[#0F172A] border border-[#334155] text-sm text-[#F1F5F9] rounded-lg px-4 py-2 focus:outline-none focus:border-[#3B82F6]"
              >
                {portfolios?.map((p: any) => (
                  <option key={p.portfolio_id} value={p.portfolio_id}>{p.name}</option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Main Table */}
      <div className="bg-[#1E293B] border border-[#334155] rounded-2xl overflow-hidden shadow-2xl">
        <div className="p-5 border-b border-[#334155] flex items-center justify-between bg-[#1A2234]/50">
          <div className="relative">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#475569]" />
            <input 
              placeholder="Search reports..."
              className="bg-[#0F172A] border border-[#334155] rounded-lg pl-9 pr-4 py-2 text-sm text-[#F1F5F9] focus:outline-none focus:border-[#3B82F6] w-64"
            />
          </div>
        </div>

        {isLoadingReports ? (
          <div className="p-20 flex flex-col items-center">
            <Loader2 className="animate-spin text-[#3B82F6] mb-4" size={40} />
            <p className="text-[#94A3B8]">Scanning audit archive...</p>
          </div>
        ) : (reportsData?.items || []).length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="text-[10px] text-[#475569] uppercase tracking-widest font-bold bg-[#0F172A]/30">
                  <th className="px-8 py-5">Generated Date</th>
                  <th className="px-8 py-5">Risk Context</th>
                  <th className="px-8 py-5">Risk Level</th>
                  <th className="px-8 py-5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#334155]">
                {reportsData.items.map((report: Report) => (
                  <tr key={report.report_id} className="hover:bg-[#334155]/20 transition-colors group">
                    <td className="px-8 py-5">
                      <div className="flex items-center gap-3">
                        <div className="p-2 bg-[#334155] text-[#94A3B8] rounded border border-[#475569]/30 group-hover:bg-[#3B82F6] group-hover:text-white transition-all">
                          <FileText size={18} />
                        </div>
                        <div>
                          <p className="text-sm font-bold text-[#F1F5F9]">{format(new Date(report.generated_at), "MMMM d, yyyy")}</p>
                          <p className="text-[10px] text-[#475569] mt-0.5">{format(new Date(report.generated_at), "HH:mm:ss 'UTC'")}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-8 py-5">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-[#F1F5F9]">{report.risk_score?.toFixed(1) || "N/A"}</span>
                        <div className="w-24 h-1.5 bg-[#334155] rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-[#3B82F6]" 
                            style={{ width: `${Math.min(report.risk_score || 0, 100)}%` }} 
                          />
                        </div>
                      </div>
                    </td>
                    <td className="px-8 py-5">
                      <span className={clsx(
                        "px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wide",
                        report.risk_level === "LOW" && "bg-emerald-500/10 text-emerald-500 border border-emerald-500/20",
                        report.risk_level === "MODERATE" && "bg-yellow-500/10 text-yellow-500 border border-yellow-500/20",
                        report.risk_level === "HIGH" && "bg-orange-500/10 text-orange-500 border border-orange-500/20",
                        report.risk_level === "CRITICAL" && "bg-red-500/10 text-red-500 border border-red-500/20",
                        !report.risk_level && "bg-slate-500/10 text-slate-500"
                      )}>
                        {report.risk_level || "UNKNOWN"}
                      </span>
                    </td>
                    <td className="px-8 py-5 text-right">
                      <button 
                        onClick={() => handleDownload(report.report_id)}
                        className="p-2 text-[#94A3B8] hover:text-[#3B82F6] hover:bg-[#3B82F6]/10 rounded-lg transition-all"
                      >
                        <Download size={20} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-24 text-center">
            <ShieldAlert size={48} className="mx-auto text-[#334155] mb-4" />
            <h3 className="text-xl font-bold text-[#F1F5F9]">No Reports Found</h3>
            <p className="text-[#94A3B8] max-w-sm mx-auto mt-2 text-sm leading-relaxed">
              No historical audits available for this portfolio. Generate one to view professional risk insights.
            </p>
          </div>
        )}
      </div>

      {/* Modal / Overlay */}
      {isModalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4">
          <div className="absolute inset-0 bg-black/80 backdrop-blur-md" onClick={() => !generating && setIsModalOpen(false)} />
          <div className="relative w-full max-w-md bg-[#1E293B] border border-[#334155] rounded-3xl shadow-2xl overflow-hidden animate-in zoom-in duration-300">
            <div className="p-6 border-b border-[#334155] flex items-center justify-between">
              <h3 className="text-xl font-bold text-[#F1F5F9]">Generate Audit Report</h3>
              {!generating && (
                <button onClick={() => setIsModalOpen(false)} className="p-1 hover:bg-[#334155] rounded-full text-[#94A3B8]">
                  <X size={20} />
                </button>
              )}
            </div>

            <div className="p-8 space-y-6">
              {generating ? (
                <div className="py-10 text-center animate-pulse">
                  <div className="relative w-20 h-20 mx-auto mb-6">
                    <Loader2 className="w-full h-full text-[#3B82F6] animate-spin" />
                    <BrainCircuit className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 text-[#3B82F6]" size={32} />
                  </div>
                  <h4 className="text-lg font-bold text-[#F1F5F9]">Compiling Strategy...</h4>
                  <p className="text-sm text-[#94A3B8] mt-4 leading-relaxed">
                    Analyzing market signals and drafting AI risk narratives. This may take up to 10 seconds.
                  </p>
                </div>
              ) : (
                <>
                  <div className="space-y-2">
                    <label className="text-xs font-bold text-[#475569] uppercase tracking-widest pl-1">Target Portfolio</label>
                    <select 
                      value={selectedPortfolioId}
                      onChange={(e) => setSelectedPortfolioId(e.target.value)}
                      className="w-full bg-[#0F172A] border border-[#334155] text-[#F1F5F9] rounded-xl px-4 py-3 focus:outline-none focus:border-[#3B82F6]"
                    >
                      {portfolios?.map((p: any) => (
                        <option key={p.portfolio_id} value={p.portfolio_id}>{p.name}</option>
                      ))}
                    </select>
                  </div>

                  <div className="bg-[#0F172A] p-5 rounded-2xl border border-[#334155]">
                    <label className="flex items-center justify-between cursor-pointer group">
                      <div className="flex items-center gap-3">
                        <div className="p-2 bg-[#3B82F6]/10 text-[#3B82F6] rounded-lg">
                          <BrainCircuit size={18} />
                        </div>
                        <div>
                          <p className="text-sm font-bold text-[#F1F5F9]">Groq AI Narrative</p>
                          <p className="text-[10px] text-[#475569]">Natural language risk explanation</p>
                        </div>
                      </div>
                      <div 
                        onClick={() => setIncludeAI(!includeAI)}
                        className={clsx(
                          "relative w-12 h-6 rounded-full transition-all duration-300 outline-none ring-offset-[#0F172A] focus:ring-2 ring-[#3B82F6]",
                          includeAI ? "bg-[#3B82F6]" : "bg-[#334155]"
                        )}
                      >
                        <div className={clsx(
                          "absolute top-1 left-1 w-4 h-4 rounded-full bg-white transition-transform duration-300",
                          includeAI ? "translate-x-6" : "translate-x-0"
                        )} />
                      </div>
                    </label>
                  </div>

                  <button
                    onClick={() => generateMutation.mutate()}
                    className="w-full py-4 bg-[#3B82F6] hover:bg-[#2563EB] text-white rounded-2xl font-bold flex items-center justify-center gap-3 transition-all shadow-xl shadow-[#3B82F6]/20"
                  >
                    Generate Professional PDF
                    <ChevronRight size={18} />
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
