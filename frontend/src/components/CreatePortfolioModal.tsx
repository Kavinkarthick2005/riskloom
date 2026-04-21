import React, { useState } from "react";
import { useCreatePortfolio } from "@/lib/hooks/usePortfolios";
import { X, Loader2, PlusCircle } from "lucide-react";

interface CreatePortfolioModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const CreatePortfolioModal: React.FC<CreatePortfolioModalProps> = ({ isOpen, onClose }) => {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [baseCurrency, setBaseCurrency] = useState("USD");
  const createMutation = useCreatePortfolio();

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await createMutation.mutateAsync({
      name,
      description,
      base_currency: baseCurrency,
    });
    onClose();
    setName("");
    setDescription("");
    setBaseCurrency("USD");
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
      <div className="bg-[#1E293B] border border-[#334155] rounded-2xl w-full max-w-md shadow-2xl animate-in fade-in zoom-in duration-200">
        <div className="flex items-center justify-between p-6 border-b border-[#334155]">
          <h2 className="text-xl font-bold text-[#F1F5F9] flex items-center gap-2">
            <PlusCircle className="text-[#3B82F6]" size={20} />
            Create Portfolio
          </h2>
          <button onClick={onClose} className="text-[#94A3B8] hover:text-[#F1F5F9] transition-colors">
            <X size={24} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="block text-sm font-medium text-[#94A3B8] mb-1.5">Portfolio Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full bg-[#0F172A] border border-[#334155] rounded-lg py-2 px-4 focus:outline-none focus:ring-2 focus:ring-[#3B82F6] text-[#F1F5F9] transition-all"
              placeholder="e.g. Tech Growth"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#94A3B8] mb-1.5">Description (Optional)</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              className="w-full bg-[#0F172A] border border-[#334155] rounded-lg py-2 px-4 focus:outline-none focus:ring-2 focus:ring-[#3B82F6] text-[#F1F5F9] transition-all resize-none"
              placeholder="Primary strategy and objectives..."
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-[#94A3B8] mb-1.5">Base Currency</label>
            <select
              value={baseCurrency}
              onChange={(e) => setBaseCurrency(e.target.value)}
              className="w-full bg-[#0F172A] border border-[#334155] rounded-lg py-2 px-4 focus:outline-none focus:ring-2 focus:ring-[#3B82F6] text-[#F1F5F9] transition-all"
            >
              <option value="USD">USD - United States Dollar</option>
              <option value="INR">INR - Indian Rupee</option>
            </select>
          </div>

          <div className="pt-4 flex gap-3">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 bg-[#0F172A] border border-[#334155] text-[#94A3B8] font-semibold py-2.5 rounded-lg hover:bg-[#1E293B] transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="flex-1 bg-[#3B82F6] hover:bg-[#2563EB] text-white font-semibold py-2.5 rounded-lg transition-colors flex items-center justify-center gap-2"
            >
              {createMutation.isPending ? <Loader2 size={20} className="animate-spin" /> : "Create Portfolio"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
