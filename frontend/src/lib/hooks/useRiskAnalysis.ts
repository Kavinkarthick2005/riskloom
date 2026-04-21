import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";

export interface RiskReport {
  report_id: string;
  portfolio_id: string;
  generated_at: string;
  volatility: number;
  sharpe_ratio: number;
  beta: number;
  var_95: number;
  var_99: number;
  max_drawdown: number;
  diversification_index: number;
  risk_score: number;
  risk_level: "LOW" | "MODERATE" | "HIGH" | "CRITICAL";
}

export interface TechResult {
  symbol: string;
  rsi: number;
  rsi_signal: string;
  ema20: number;
  ema50: number;
  ema_signal: string;
  atr: number;
  macd_line: number;
  signal_line: number;
  macd_histogram: number;
  macd_signal: string;
  bb_upper: number;
  bb_middle: number;
  bb_lower: number;
  bb_signal: string;
}

export const useRunAnalysis = (portfolioId: string) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      const { data } = await apiClient.post(`/risk/analyse/${portfolioId}`);
      return data;
    },
    onSuccess: () => {
      // Invalidate existing results to prepare for the new one
      queryClient.invalidateQueries({ queryKey: ["risk-results", portfolioId] });
    },
  });
};

export const useTaskStatus = (taskId: string | null) => {
  return useQuery({
    queryKey: ["task-status", taskId],
    queryFn: async () => {
      if (!taskId) return null;
      const { data } = await apiClient.get(`/risk/status/${taskId}`);
      return data;
    },
    enabled: !!taskId,
    refetchInterval: (query) => {
      // Stop polling if task is finished (SUCCESS or FAILURE)
      const data = query.state.data as any;
      if (data?.status === "SUCCESS" || data?.status === "FAILURE") {
        return false;
      }
      return 2000;
    },
  });
};

export const useRiskResults = (portfolioId: string) => {
  return useQuery<RiskReport>({
    queryKey: ["risk-results", portfolioId],
    queryFn: async () => {
      const { data } = await apiClient.get(`/risk/results/${portfolioId}`);
      return data;
    },
    enabled: !!portfolioId,
    retry: false, // Don't retry 404s
  });
};

export const useTechnicals = (portfolioId: string) => {
  return useQuery<TechResult[]>({
    queryKey: ["technicals", portfolioId],
    queryFn: async () => {
      const { data } = await apiClient.get(`/risk/technicals/${portfolioId}`);
      return data;
    },
    enabled: !!portfolioId,
  });
};
