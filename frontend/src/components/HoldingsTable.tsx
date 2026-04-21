"use client";

import React, { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import api from "@/lib/api";
import { Pencil, Trash2, Loader2, TrendingUp, TrendingDown } from "lucide-react";
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

interface Holding {
  holding_id: string;
  stock_symbol: string;
  quantity: number;
  avg_buy_price: number;
  purchase_date: string;
}

interface HoldingsTableProps {
  holdings: Holding[];
  onEdit: (holding: Holding) => void;
  onDelete: (holdingId: string) => void;
}

const PriceCell = ({ symbol }: { symbol: string }) => {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["quote", symbol],
    queryFn: async () => {
      const res = await api.get(`/api/market/quote/${symbol}`);
      return res.data;
    },
    refetchInterval: 30000, // Refetch every 30s
  });

  if (isLoading) return <div className="h-4 w-16 bg-slate-700 animate-pulse rounded" />;
  if (isError) return <span className="text-red-400 text-xs">Error</span>;

  return <span>${data.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}</span>;
};

const PLCell = ({ holding, symbol }: { holding: Holding; symbol: string }) => {
  const { data } = useQuery({
    queryKey: ["quote", symbol],
    queryFn: async () => {
      const res = await api.get(`/api/market/quote/${symbol}`);
      return res.data;
    },
    enabled: !!symbol,
  });

  if (!data) return <span className="text-slate-500">--</span>;

  const currentPrice = data.price;
  const plPercent = ((currentPrice - holding.avg_buy_price) / holding.avg_buy_price) * 100;
  const isPositive = plPercent >= 0;

  return (
    <div className={cn("flex items-center gap-1", isPositive ? "text-emerald-400" : "text-rose-400")}>
      {isPositive ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
      <span>{plPercent.toFixed(2)}%</span>
    </div>
  );
};

export function HoldingsTable({ holdings, onEdit, onDelete }: HoldingsTableProps) {
  const [sortConfig, setSortConfig] = useState<{ key: keyof Holding | "value"; direction: "asc" | "desc" } | null>(null);

  const sortedHoldings = useMemo(() => {
    let sortableItems = [...holdings];
    if (sortConfig !== null) {
      sortableItems.sort((a, b) => {
        let aValue = a[sortConfig.key as keyof Holding];
        let bValue = b[sortConfig.key as keyof Holding];

        if (aValue < bValue) {
          return sortConfig.direction === "asc" ? -1 : 1;
        }
        if (aValue > bValue) {
          return sortConfig.direction === "asc" ? 1 : -1;
        }
        return 0;
      });
    }
    return sortableItems;
  }, [holdings, sortConfig]);

  const requestSort = (key: keyof Holding | "value") => {
    let direction: "asc" | "desc" = "asc";
    if (sortConfig && sortConfig.key === key && sortConfig.direction === "asc") {
      direction = "desc";
    }
    setSortConfig({ key, direction });
  };

  const totalValue = 0; // Calculated dynamically in parent often, but we show per row here.

  return (
    <div className="overflow-x-auto ring-1 ring-slate-800 rounded-xl bg-slate-900/50 backdrop-blur-sm">
      <table className="w-full text-sm text-left">
        <thead className="text-xs text-slate-400 uppercase bg-slate-800/50 border-b border-slate-800">
          <tr>
            <th className="px-6 py-4 cursor-pointer hover:text-white" onClick={() => requestSort("stock_symbol")}>Symbol</th>
            <th className="px-6 py-4 cursor-pointer hover:text-white" onClick={() => requestSort("quantity")}>Qty</th>
            <th className="px-6 py-4 cursor-pointer hover:text-white" onClick={() => requestSort("avg_buy_price")}>Avg Buy</th>
            <th className="px-6 py-4">Current Price</th>
            <th className="px-6 py-4">Current Value</th>
            <th className="px-6 py-4">P&L%</th>
            <th className="px-6 py-4 hidden md:table-cell">Weight%</th>
            <th className="px-6 py-4 text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800">
          {sortedHoldings.map((holding) => (
            <tr key={holding.holding_id} className="hover:bg-slate-800/30 transition-colors">
              <td className="px-6 py-4 font-bold text-blue-400 uppercase">{holding.stock_symbol}</td>
              <td className="px-6 py-4 text-slate-300">{holding.quantity.toLocaleString()}</td>
              <td className="px-6 py-4 text-slate-300">${holding.avg_buy_price.toFixed(2)}</td>
              <td className="px-6 py-4 text-slate-300">
                <PriceCell symbol={holding.stock_symbol} />
              </td>
              <td className="px-6 py-4 text-slate-100 font-medium">
                {/* Simplified value calc, ideally use query data from PriceCell if cached */}
                <ValueDisplay holding={holding} />
              </td>
              <td className="px-6 py-4">
                <PLCell holding={holding} symbol={holding.stock_symbol} />
              </td>
              <td className="px-6 py-4 hidden md:table-cell text-slate-400">
                 {/* Weight calculation would require total value from parent */}
                 <WeightDisplay holding={holding} holdings={holdings} />
              </td>
              <td className="px-6 py-4 text-right">
                <div className="flex justify-end gap-2">
                  <button onClick={() => onEdit(holding)} className="p-1.5 hover:bg-slate-700 rounded-lg text-slate-400 hover:text-white transition-colors">
                    <Pencil className="w-4 h-4" />
                  </button>
                  <button onClick={() => onDelete(holding.holding_id)} className="p-1.5 hover:bg-rose-900/30 rounded-lg text-slate-400 hover:text-rose-400 transition-colors">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// Helper for dynamic value display
const ValueDisplay = ({ holding }: { holding: Holding }) => {
    const { data } = useQuery({ queryKey: ["quote", holding.stock_symbol], enabled: false });
    if (!data) return <span className="text-slate-500">--</span>;
    return <span>${(data.price * holding.quantity).toLocaleString(undefined, { maximumFractionDigits: 2 })}</span>;
}

// Helper for weight display
const WeightDisplay = ({ holding, holdings }: { holding: Holding, holdings: Holding[] }) => {
    // In a real app, we'd calculate this based on the latest prices of ALL holdings.
    // To keep it simple and responsive, we'll use a placeholder or best-effort calc.
    return <span>--</span>; 
}
