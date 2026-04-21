"use client";

import React, { useState, useEffect } from "react";
import { useParams } from "next/navigation";
import { 
  useRunAnalysis, 
  useTaskStatus, 
  useRiskResults, 
  useTechnicals 
} from "@/lib/hooks/useRiskAnalysis";
import { 
  ShieldAlert, 
  RefreshCw, 
  TrendingUp, 
  TrendingDown, 
  FileText, 
  Info,
  CheckCircle2,
  AlertCircle,
  Clock
} from "lucide-react";
import { 
  Chart as ChartJS, 
  ArcElement, 
  Tooltip, 
  Legend 
} from "chart.js";
import { Doughnut } from "react-chartjs-2";
import { clsx } from "clsx";

ChartJS.register(ArcElement, Tooltip, Legend);

const MetricCard = ({ title, value, unit = "", description }: { title: string, value: any, unit?: string, description: string }) => (
  <div className="bg-slate-900/50 border border-slate-800 p-5 rounded-2xl group hover:border-indigo-500/50 transition-all">
    <div className="flex justify-between items-start mb-2">
      <h4 className="text-slate-400 text-sm font-medium">{title}</h4>
      <div className="group/tooltip relative">
        <Info className="w-4 h-4 text-slate-500 cursor-help" />
        <div className="absolute bottom-full right-0 mb-2 w-48 p-2 bg-slate-800 text-xs text-slate-200 rounded-lg opacity-0 invisible group-hover/tooltip:opacity-100 group-hover/tooltip:visible transition-all z-10">
          {description}
        </div>
      </div>
    </div>
    <div className="text-2xl font-bold text-white">
      {value !== null && value !== undefined ? `${value}${unit}` : "—"}
    </div>
  </div>
);

const SignalBadge = ({ signal }: { signal: string }) => {
  const isBullish = ["BULLISH", "BULLISH_CROSSOVER", "OVERSOLD", "ABOVE_UPPER"].includes(signal);
  const isBearish = ["BEARISH", "BEARISH_CROSSOVER", "OVERBOUGHT", "BELOW_LOWER"].includes(signal);
  
  return (
    <span className={clsx(
      "px-2 py-1 rounded-md text-[10px] font-bold uppercase",
      isBullish ? "bg-green-500/10 text-green-400 border border-green-500/20" :
      isBearish ? "bg-red-500/10 text-red-400 border border-red-500/20" :
      "bg-slate-500/10 text-slate-400 border border-slate-500/20"
    )}>
      {signal.replace(/_/g, ' ')}
    </span>
  );
};

export default function AnalysisPage() {
  const { id } = useParams();
  const portfolioId = id as string;
  
  const [taskId, setTaskId] = useState<string | null>(null);
  const [loadingText, setLoadingText] = useState("Fetching market data...");
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [includeAI, setIncludeAI] = useState(true);

  const { data: results, isLoading: isLoadingResults, refetch: refetchResults } = useRiskResults(portfolioId);
  const { data: technicals, isLoading: isLoadingTech } = useTechnicals(portfolioId);
  const runAnalysis = useRunAnalysis(portfolioId);
  const taskStatus = useTaskStatus(taskId);

  // Cycling loading text
  useEffect(() => {
    if (taskId) {
      const texts = ["Fetching market data...", "Computing risk metrics...", "Analysing indicators...", "Evaluating alerts..."];
      let i = 0;
      const interval = setInterval(() => {
        i = (i + 1) % texts.length;
        setLoadingText(texts[i]);
      }, 2500);
      return () => clearInterval(interval);
    }
  }, [taskId]);

  // Handle analysis completion
  useEffect(() => {
    if (taskStatus.data?.status === "SUCCESS") {
      setTaskId(null);
      refetchResults();
    }
  }, [taskStatus.data?.status, refetchResults]);

  const handleRunAnalysis = async () => {
    try {
      const response = await runAnalysis.mutateAsync();
      setTaskId(response.task_id);
    } catch (err: any) {
      console.error(err);
    }
  };

  const getRiskColor = (score: number) => {
    if (score <= 30) return "#22c55e"; // green
    if (score <= 55) return "#eab308"; // yellow
    if (score <= 75) return "#f97316"; // orange
    return "#ef4444"; // red
  };

  // State 2: Loading / Polling
  if (taskId) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] py-12">
        <div className="relative w-24 h-24 mb-8">
          <div className="absolute inset-0 border-4 border-indigo-500/20 rounded-full"></div>
          <div className="absolute inset-0 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
          <RefreshCw className="absolute inset-0 m-auto w-8 h-8 text-indigo-400 animate-pulse" />
        </div>
        <h2 className="text-2xl font-bold text-white mb-2">{loadingText}</h2>
        <p className="text-slate-400">RiskLoom is processing your portfolio data...</p>
      </div>
    );
  }

  // State 1: No Analysis
  if (!isLoadingResults && !results) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] py-12 text-center">
        <div className="bg-slate-900 border border-slate-800 p-12 rounded-3xl max-w-lg shadow-2xl">
          <div className="w-16 h-16 bg-indigo-500/10 rounded-2xl flex items-center justify-center mx-auto mb-6">
            <ShieldAlert className="w-8 h-8 text-indigo-500" />
          </div>
          <h2 className="text-2xl font-bold text-white mb-4">No Analysis Run Yet</h2>
          <p className="text-slate-400 mb-8">
            Trigger our advanced risk engine to compute Value-at-Risk, volatility, 
            and technical indicators for this portfolio.
          </p>
          <button
            onClick={handleRunAnalysis}
            disabled={runAnalysis.isPending}
            className="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-bold py-4 rounded-xl transition-all shadow-lg shadow-indigo-600/20 flex items-center justify-center gap-2"
          >
            {runAnalysis.isPending ? <RefreshCw className="w-5 h-5 animate-spin" /> : <TrendingUp className="w-5 h-5" />}
            Run Risk Analysis
          </button>
        </div>
      </div>
    );
  }

  // State 3: Results
  const score = results?.risk_score || 0;
  const riskColor = getRiskColor(score);
  
  const chartData = {
    datasets: [{
      data: [score, 100 - score],
      backgroundColor: [riskColor, "#131722"],
      borderWidth: 0,
      circumference: 240,
      rotation: 240,
      cutout: "85%",
      borderRadius: 10,
    }]
  };

  return (
    <div className="space-y-10 pb-20">
      {/* Header with Run Again Button */}
      <div className="flex justify-between items-center bg-slate-900/30 border-b border-slate-800 pb-6">
        <div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">Risk Intelligence</h1>
          <p className="text-slate-400 mt-1">Last generated: {results?.generated_at ? new Date(results.generated_at).toLocaleString() : "Never"}</p>
        </div>
        <button
          onClick={handleRunAnalysis}
          className="bg-slate-800 hover:bg-slate-700 text-white px-6 py-2 rounded-xl border border-slate-700 transition-all flex items-center gap-2"
        >
          <RefreshCw className="w-4 h-4" />
          Re-analyse
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        {/* Section A: Gauge */}
        <div className="lg:col-span-4 bg-slate-900/50 border border-slate-800 p-8 rounded-3xl flex flex-col items-center justify-center relative overflow-hidden group">
          <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
            <ShieldAlert className="w-24 h-24 text-white" />
          </div>
          
          <div className="w-full max-w-[240px] relative">
            <Doughnut data={chartData} options={{ transitions: { active: { animation: { duration: 2000 } } } as any, plugins: { tooltip: { enabled: false }, legend: { display: false } } }} />
            <div className="absolute inset-0 flex flex-col items-center justify-center pt-8">
              <span className="text-5xl font-black text-white">{Math.round(score)}</span>
              <span className="text-slate-500 text-sm font-bold tracking-widest uppercase">Risk Score</span>
            </div>
          </div>
          
          <div className="mt-4 flex flex-col items-center">
            <span className={clsx(
              "px-6 py-2 rounded-full text-sm font-bold uppercase tracking-widest border",
              results?.risk_level === "LOW" ? "bg-green-500/10 text-green-400 border-green-500/20" :
              results?.risk_level === "MODERATE" ? "bg-yellow-500/10 text-yellow-400 border-yellow-500/20" :
              results?.risk_level === "HIGH" ? "bg-orange-500/10 text-orange-400 border-orange-500/20" :
              "bg-red-500/10 text-red-400 border-red-500/20"
            )}>
              {results?.risk_level} Risk
            </span>
          </div>
        </div>

        {/* Section B: Metrics Cards */}
        <div className="lg:col-span-8 grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          <MetricCard 
            title="Volatility" 
            value={results?.volatility ? (results.volatility * 100).toFixed(2) : null} 
            unit="%"
            description="Annualized standard deviation of daily returns. Higher values mean wider price swings."
          />
          <MetricCard 
            title="VaR (95%)" 
            value={results?.var_95 !== undefined ? results.var_95.toLocaleString() : null} 
            unit="$"
            description="Value at Risk (95% confidence). Represents the maximum expected loss over 1 day with 95% certainty."
          />
          <MetricCard 
            title="VaR (99%)" 
            value={results?.var_99 !== undefined ? results.var_99.toLocaleString() : null} 
            unit="$"
            description="Value at Risk (99% confidence). Stricter measure of extreme downside potential."
          />
          <MetricCard 
            title="Sharpe Ratio" 
            value={results?.sharpe_ratio?.toFixed(2)} 
            description="Measure of risk-adjusted return. Higher is better."
          />
          <MetricCard 
            title="Beta" 
            value={results?.beta?.toFixed(2)} 
            description="Sensitivity to benchmark (S&P 500). Beta > 1 is more aggressive than the market."
          />
          <MetricCard 
            title="Max Drawdown" 
            value={results?.max_drawdown ? (results.max_drawdown * 100).toFixed(2) : null} 
            unit="%"
            description="Maximum observed loss from peak to trough."
          />
          <MetricCard 
            title="Diversification" 
            value={results?.diversification_index?.toFixed(2)} 
            description="Measures how spread out the holdings are. Higher index = better risk spread."
          />
        </div>
      </div>

      {/* Section C: Technical Indicators */}
      <div className="bg-slate-900/50 border border-slate-800 rounded-3xl overflow-hidden shadow-xl">
        <div className="px-8 py-6 border-b border-slate-800 flex justify-between items-center">
          <h3 className="text-xl font-bold text-white flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-indigo-400" />
            Technical Indicators
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead className="bg-slate-950/50 text-slate-400 text-xs uppercase tracking-wider">
              <tr>
                <th className="px-8 py-4 font-bold">Symbol</th>
                <th className="px-8 py-4 font-bold">RSI (14)</th>
                <th className="px-8 py-4 font-bold">EMA Trend</th>
                <th className="px-8 py-4 font-bold">MACD Signal</th>
                <th className="px-8 py-4 font-bold">Bollinger Position</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {technicals?.map((tech, idx) => (
                <tr key={idx} className="hover:bg-slate-800/20 transition-colors">
                  <td className="px-8 py-5 text-white font-mono font-bold">{tech.symbol}</td>
                  <td className="px-8 py-5">
                    <div className="flex items-center gap-3">
                      <span className="text-white">{tech.rsi?.toFixed(1)}</span>
                      <SignalBadge signal={tech.rsi_signal} />
                    </div>
                  </td>
                  <td className="px-8 py-5">
                    <SignalBadge signal={tech.ema_signal} />
                  </td>
                  <td className="px-8 py-5">
                    <SignalBadge signal={tech.macd_signal} />
                  </td>
                  <td className="px-8 py-5">
                    <SignalBadge signal={tech.bb_signal} />
                  </td>
                </tr>
              ))}
              {(!technicals || technicals.length === 0) && (
                <tr>
                  <td colSpan={5} className="px-8 py-10 text-center text-slate-500">
                    No technical data available.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Section D: PDF Report */}
      <div className="flex justify-center pt-6">
        <button
          onClick={() => setIsModalOpen(true)}
          className="bg-indigo-600 hover:bg-indigo-500 text-white px-10 py-5 rounded-2xl font-black text-lg transition-all shadow-xl shadow-indigo-600/30 flex items-center gap-3"
        >
          <FileText className="w-6 h-6" />
          Generate Professional PDF Report
        </button>
      </div>

      {/* Report Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-[100] flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 p-8 rounded-3xl max-w-md w-full shadow-2xl">
            <h3 className="text-2xl font-bold text-white mb-2">Export Portfolio Report</h3>
            <p className="text-slate-400 mb-6">Create a high-fidelity PDF document containing all metrics and technical analysis.</p>
            
            <div className="space-y-4 mb-8">
              <label className="flex items-center gap-3 p-4 bg-slate-800/50 rounded-xl cursor-pointer hover:bg-slate-800 transition-colors">
                <input 
                  type="checkbox" 
                  checked={includeAI} 
                  onChange={(e) => setIncludeAI(e.target.checked)}
                  className="w-5 h-5 rounded accent-indigo-500"
                />
                <div className="flex flex-col">
                  <span className="text-white font-bold">Include AI Narrative</span>
                  <span className="text-xs text-slate-500">Generate executive summary using Llama3.</span>
                </div>
              </label>
            </div>

            <div className="flex gap-4">
              <button
                onClick={() => setIsModalOpen(false)}
                className="flex-1 px-4 py-3 rounded-xl border border-slate-700 text-slate-300 hover:bg-slate-800 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={() => {
                  alert("PDF Generation triggered (Sprint 4 PDF implementation next)");
                  setIsModalOpen(false);
                }}
                className="flex-2 bg-indigo-600 hover:bg-indigo-500 text-white px-8 py-3 rounded-xl font-bold transition-all"
              >
                Download PDF
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
