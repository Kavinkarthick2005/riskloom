import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import api from "@/lib/api";
import toast from "react-hot-toast";

export interface Portfolio {
  id: string;
  name: string;
  description?: string;
  total_value: number;
  total_pnl: number;
  pnl_percentage: number;
  risk_level: "LOW" | "MODERATE" | "HIGH" | "CRITICAL";
  holdings_count: number;
  base_currency: string;
}

export const usePortfolios = () => {
  return useQuery<Portfolio[]>({
    queryKey: ["portfolios"],
    queryFn: async () => {
      const { data } = await api.get("/api/portfolios");
      return data;
    },
  });
};

export const usePortfolio = (id: string) => {
  return useQuery<Portfolio>({
    queryKey: ["portfolios", id],
    queryFn: async () => {
      const { data } = await api.get(`/api/portfolios/${id}`);
      return data;
    },
    enabled: !!id,
  });
};

export const useCreatePortfolio = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (newPortfolio: Partial<Portfolio>) => {
      const { data } = await api.post("/api/portfolios", newPortfolio);
      return data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["portfolios"] });
      toast.success("Portfolio created successfully");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to create portfolio");
    },
  });
};

export const useDeletePortfolio = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/api/portfolios/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["portfolios"] });
      toast.success("Portfolio deleted successfully");
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || "Failed to delete portfolio");
    },
  });
};
