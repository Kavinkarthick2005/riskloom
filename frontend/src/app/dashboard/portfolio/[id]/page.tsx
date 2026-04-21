"use client";

import React, { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import { 
  Plus, 
  Upload, 
  ShieldAlert, 
  ChevronLeft, 
  Loader2, 
  LayoutGrid,
  Briefcase
} from "lucide-react";
import { HoldingsTable } from "@/components/HoldingsTable";
import { PortfolioSummary } from "@/components/PortfolioSummary";
import { AddHoldingModal } from "@/components/AddHoldingModal";
import { CSVUploadModal } from "@/components/CSVUploadModal";
import toast from "react-hot-toast";

export default function PortfolioDetailPage() {
  const { id } = useParams();
  const router = useRouter();
  
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [isCSVModalOpen, setIsCSVModalOpen] = useState(false);

  const { data: portfolio, isLoading, error, refetch } = useQuery({
    queryKey: ["portfolio", id],
    queryFn: async () => {
      const res = await api.get(`/api/portfolios/${id}`);
      return res.data;
    },
    enabled: !!id,
  });

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-4">
        <Loader2 className="w-10 h-10 text-blue-500 animate-spin" />
        <p className="text-slate-400 animate-pulse">Loading portfolio intelligence...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] text-center p-8">
        <div className="bg-rose-500/10 p-4 rounded-full mb-4">
          <ShieldAlert className="w-10 h-10 text-rose-500" />
        </div>
        <h2 className="text-2xl font-bold mb-2">Oops! something went wrong</h2>
        <p className="text-slate-400 mb-6">We couldn't retrieve this portfolio data.</p>
        <button onClick={() => router.back()} className="px-6 py-2 bg-slate-800 hover:bg-slate-700 rounded-xl transition-colors">
          Go Back
        </button>
      </div>
    );
  }

  const hasHoldings = portfolio.holdings && portfolio.holdings.length > 0;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* breadcrumb */}
      <button 
        onClick={() => router.push("/dashboard")}
        className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors group"
      >
        <ChevronLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
        Back to Dashboard
      </button>

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="flex items-center gap-4">
          <div className="p-3 bg-blue-600/20 border border-blue-500/30 rounded-2xl">
            <Briefcase className="w-8 h-8 text-blue-400" />
          </div>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-3xl font-bold text-white tracking-tight">{portfolio.name}</h1>
              <span className="px-2.5 py-0.5 bg-slate-800 text-slate-400 text-xs font-bold rounded-full border border-slate-700">
                {portfolio.base_currency}
              </span>
            </div>
            <p className="text-slate-500 mt-1">{portfolio.description || "No description provided."}</p>
          </div>
        </div>

        <div className="flex flex-wrap gap-3">
          <button 
            onClick={() => setIsCSVModalOpen(true)}
            className="flex items-center gap-2 px-5 py-2.5 bg-slate-800 hover:bg-slate-700 text-white font-medium rounded-xl transition-all"
          >
            <Upload className="w-4 h-4" /> Import CSV
          </button>
          <button 
            onClick={() => setIsAddModalOpen(true)}
            className="flex items-center gap-2 px-5 py-2.5 bg-slate-800 hover:bg-slate-700 text-white font-medium rounded-xl transition-all"
          >
            <Plus className="w-4 h-4" /> Add Holding
          </button>
          <button className="flex items-center gap-2 px-6 py-2.5 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-xl transition-all shadow-lg shadow-blue-500/20 active:scale-95">
            <LayoutGrid className="w-4 h-4" /> Analyse Risk
          </button>
        </div>
      </div>

      {/* Summary */}
      <PortfolioSummary 
        totalValue={portfolio.total_cost_basis || 0} // Using cost basis for now, will dynamic update in future
        totalCost={portfolio.total_cost_basis || 0}
        currency={portfolio.base_currency}
      />

      {/* Holdings Section */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-bold">Holdings</h2>
          <span className="text-sm text-slate-500">{portfolio.holdings_count} assets listed</span>
        </div>

        {hasHoldings ? (
          <HoldingsTable 
            holdings={portfolio.holdings} 
            onEdit={(h) => toast.error("Edit holding NOT implemented yet")}
            onDelete={async (holdingId) => {
                if (confirm("Are you sure you want to delete this holding?")) {
                    try {
                        await api.delete(`/api/portfolios/${id}/holdings/${holdingId}`);
                        toast.success("Holding deleted");
                        refetch();
                    } catch (err) {
                        toast.error("Failed to delete holding");
                    }
                }
            }}
          />
        ) : (
          <div className="flex flex-col items-center justify-center py-20 border-2 border-dashed border-slate-800 rounded-3xl bg-slate-900/20 overflow-hidden">
            <div className="p-6 bg-slate-800/50 rounded-full mb-6">
              <Plus className="w-12 h-12 text-slate-500" />
            </div>
            <h3 className="text-xl font-bold mb-2">No holdings found</h3>
            <p className="text-slate-500 mb-8 max-w-sm text-center">
              Your portfolio is currently empty. Start by adding a single holding or importing a batch from a CSV file.
            </p>
            <div className="flex gap-4">
                <button 
                  onClick={() => setIsAddModalOpen(true)}
                  className="px-6 py-3 bg-blue-600 hover:bg-blue-500 text-white font-bold rounded-xl transition-all"
                >
                    Add First Holding
                </button>
                <button 
                   onClick={() => setIsCSVModalOpen(true)}
                   className="px-6 py-3 bg-slate-800 hover:bg-slate-700 text-white font-bold rounded-xl transition-all"
                >
                    Bulk Import CSV
                </button>
            </div>
          </div>
        )}
      </div>

      {/* Modals */}
      <AddHoldingModal 
        portfolioId={id as string} 
        isOpen={isAddModalOpen} 
        onClose={() => setIsAddModalOpen(false)}
        onSuccess={() => refetch()}
      />
      
      <CSVUploadModal 
        portfolioId={id as string}
        isOpen={isCSVModalOpen}
        onClose={() => setIsCSVModalOpen(false)}
        onSuccess={() => refetch()}
      />
    </div>
  );
}
