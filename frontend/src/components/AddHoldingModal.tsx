"use client";

import React, { useState, useEffect } from "react";
import { X, CheckCircle2, AlertCircle, Loader2 } from "lucide-react";
import toast from "react-hot-toast";
import api from "@/lib/api";

interface AddHoldingModalProps {
  portfolioId: string;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export function AddHoldingModal({ portfolioId, isOpen, onClose, onSuccess }: AddHoldingModalProps) {
  const [symbol, setSymbol] = useState("");
  const [quantity, setQuantity] = useState("");
  const [avgBuyPrice, setAvgBuyPrice] = useState("");
  const [purchaseDate, setPurchaseDate] = useState(new Date().toISOString().split("T")[0]);
  
  const [validation, setValidation] = useState<{
    isLoading: boolean;
    isValid: boolean | null;
    currentPrice: number | null;
  }>({ isLoading: false, isValid: null, currentPrice: null });

  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!symbol) {
      setValidation({ isLoading: false, isValid: null, currentPrice: null });
      return;
    }

    const handler = setTimeout(async () => {
      setValidation(prev => ({ ...prev, isLoading: true }));
      try {
        const res = await api.get(`/api/market/quote/${symbol}`);
        setValidation({
          isLoading: false,
          isValid: true,
          currentPrice: res.data.price
        });
      } catch (err) {
        setValidation({
          isLoading: false,
          isValid: false,
          currentPrice: null
        });
      }
    }, 600);

    return () => clearTimeout(handler);
  }, [symbol]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validation.isValid) {
      toast.error("Please enter a valid stock symbol");
      return;
    }

    setIsSubmitting(true);
    try {
      await api.post(`/api/portfolios/${portfolioId}/holdings`, {
        stock_symbol: symbol.toUpperCase(),
        quantity: parseFloat(quantity),
        avg_buy_price: parseFloat(avgBuyPrice),
        purchase_date: purchaseDate
      });
      toast.success("Holding added successfully!");
      onSuccess();
      onClose();
      // Reset form
      setSymbol("");
      setQuantity("");
      setAvgBuyPrice("");
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "Failed to add holding");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-800 w-full max-w-md rounded-2xl shadow-2xl overflow-hidden animate-in fade-in zoom-in duration-200">
        <div className="flex items-center justify-between p-6 border-b border-slate-800">
          <h2 className="text-xl font-bold">Add New Holding</h2>
          <button onClick={onClose} className="p-2 hover:bg-slate-800 rounded-lg transition-colors">
            <X className="w-5 h-5 text-slate-400" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-400 mb-1.5">Symbol</label>
            <div className="relative">
              <input
                type="text"
                placeholder="e.g. AAPL"
                className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500/50 uppercase placeholder:normal-case"
                value={symbol}
                onChange={(e) => setSymbol(e.target.value)}
                required
              />
              <div className="absolute right-3 top-1/2 -translate-y-1/2">
                {validation.isLoading && <Loader2 className="w-5 h-5 text-blue-500 animate-spin" />}
                {!validation.isLoading && validation.isValid === true && <CheckCircle2 className="w-5 h-5 text-emerald-500" />}
                {!validation.isLoading && validation.isValid === false && <AlertCircle className="w-5 h-5 text-rose-500" />}
              </div>
            </div>
            {validation.isValid && validation.currentPrice && (
              <p className="mt-1.5 text-xs text-emerald-400 font-medium">
                Current Price: ${validation.currentPrice.toLocaleString()}
              </p>
            )}
            {validation.isValid === false && (
              <p className="mt-1.5 text-xs text-rose-400 font-medium">Symbol not found</p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-400 mb-1.5">Quantity</label>
              <input
                type="number"
                step="any"
                min="0.000001"
                className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-400 mb-1.5">Avg Buy Price</label>
              <input
                type="number"
                step="any"
                min="0.01"
                className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
                value={avgBuyPrice}
                onChange={(e) => setAvgBuyPrice(e.target.value)}
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-400 mb-1.5">Purchase Date</label>
            <input
              type="date"
              className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500/50 [color-scheme:dark]"
              value={purchaseDate}
              onChange={(e) => setPurchaseDate(e.target.value)}
              required
            />
          </div>

          <div className="pt-4 flex gap-3">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 bg-slate-800 hover:bg-slate-700 text-white font-semibold py-3 rounded-xl transition-all"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting || validation.isLoading || !validation.isValid}
              className="flex-1 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-xl transition-all shadow-lg shadow-blue-500/20"
            >
              {isSubmitting ? <Loader2 className="w-5 h-5 mx-auto animate-spin" /> : "Add Holding"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
