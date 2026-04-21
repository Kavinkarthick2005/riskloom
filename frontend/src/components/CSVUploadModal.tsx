"use client";

import React, { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { X, Upload, FileText, CheckCircle, AlertCircle, Download, Loader2 } from "lucide-react";
import toast from "react-hot-toast";
import api from "@/lib/api";

interface CSVUploadModalProps {
  portfolioId: string;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

interface UploadResult {
  valid_count: number;
  invalid_count: number;
  invalid_rows: { row_num: number; data: any; error: string }[];
  message: string;
}

export function CSVUploadModal({ portfolioId, isOpen, onClose, onSuccess }: CSVUploadModalProps) {
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [result, setResult] = useState<UploadResult | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setFile(acceptedFiles[0]);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "text/csv": [".csv"] },
    multiple: false,
  });

  const downloadSampleCSV = () => {
    const csvContent = "symbol,quantity,avg_buy_price,purchase_date\nAAPL,10,175.50,2023-05-20\nTSLA,5,240.25,2024-01-15\nMSFT,15,350.00,2023-11-10";
    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "riskloom_sample_holdings.csv";
    a.click();
    window.URL.revokeObjectURL(url);
  };

  const handleUpload = async () => {
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await api.post(`/api/portfolios/${portfolioId}/upload-csv`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setResult(res.data);
      if (res.data.valid_count > 0) {
        toast.success(res.data.message);
        onSuccess();
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "Upload failed");
    } finally {
      setIsUploading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-slate-900 border border-slate-800 w-full max-w-2xl rounded-2xl shadow-2xl overflow-hidden animate-in fade-in zoom-in duration-200">
        <div className="flex items-center justify-between p-6 border-b border-slate-800">
          <h2 className="text-xl font-bold">Import Holdings via CSV</h2>
          <button onClick={onClose} className="p-2 hover:bg-slate-800 rounded-lg transition-colors">
            <X className="w-5 h-5 text-slate-400" />
          </button>
        </div>

        <div className="p-6">
          {!result ? (
            <div className="space-y-6">
              <div className="bg-blue-500/10 border border-blue-500/20 p-4 rounded-xl flex items-start gap-4">
                <FileText className="w-6 h-6 text-blue-400 shrink-0 mt-0.5" />
                <div className="text-sm">
                  <p className="font-semibold text-blue-300 mb-1">CSV Format Guide</p>
                  <p className="text-slate-400">Required columns: <code className="text-blue-400">symbol, quantity, avg_buy_price, purchase_date</code></p>
                  <button 
                    onClick={downloadSampleCSV}
                    className="mt-2 text-blue-400 hover:text-blue-300 font-medium flex items-center gap-1.5 transition-colors"
                  >
                    <Download className="w-4 h-4" /> Download Sample CSV
                  </button>
                </div>
              </div>

              <div 
                {...getRootProps()} 
                className={`border-2 border-dashed rounded-2xl p-10 flex flex-col items-center justify-center gap-4 transition-all cursor-pointer ${
                  isDragActive ? "border-blue-500 bg-blue-500/5" : "border-slate-700 hover:border-slate-500 bg-slate-800/20"
                }`}
              >
                <input {...getInputProps()} />
                <div className="p-4 bg-slate-800 rounded-full text-slate-400 group-hover:text-blue-400 transition-colors">
                  <Upload className="w-8 h-8" />
                </div>
                <div className="text-center">
                  <p className="text-lg font-medium">{file ? file.name : "Drag & drop CSV file here"}</p>
                  <p className="text-slate-500 text-sm">{file ? `${(file.size / 1024).toFixed(1)} KB` : "or click to browse from files"}</p>
                </div>
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  type="button"
                  onClick={onClose}
                  className="flex-1 bg-slate-800 hover:bg-slate-700 text-white font-semibold py-3 rounded-xl transition-all"
                >
                  Cancel
                </button>
                <button
                  onClick={handleUpload}
                  disabled={!file || isUploading}
                  className="flex-1 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-xl transition-all flex items-center justify-center gap-2"
                >
                  {isUploading ? <Loader2 className="w-5 h-5 animate-spin" /> : "Start Upload"}
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              <div className={`p-4 rounded-xl flex items-center gap-4 ${result.valid_count > 0 ? "bg-emerald-500/10 border border-emerald-500/20" : "bg-rose-500/10 border border-rose-500/20"}`}>
                {result.valid_count > 0 ? <CheckCircle className="w-8 h-8 text-emerald-400" /> : <AlertCircle className="w-8 h-8 text-rose-400" />}
                <div>
                  <p className="font-bold text-lg">{result.valid_count} holdings imported successfully</p>
                  <p className="text-slate-400 text-sm">{result.invalid_count} rows failed validation</p>
                </div>
              </div>

              {result.invalid_rows.length > 0 && (
                <div className="border border-slate-800 rounded-xl overflow-hidden">
                  <div className="bg-slate-800 px-4 py-2 text-xs font-bold uppercase text-slate-400 tracking-wider">
                    Error Log
                  </div>
                  <div className="max-h-60 overflow-y-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="bg-slate-800/50 border-b border-slate-700">
                        <tr>
                          <th className="px-4 py-2">Row</th>
                          <th className="px-4 py-2">Data</th>
                          <th className="px-4 py-2 text-rose-400">Error</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {result.invalid_rows.map((row, idx) => (
                          <tr key={idx} className="bg-slate-900/50">
                            <td className="px-4 py-2 text-slate-500">{row.row_num}</td>
                            <td className="px-4 py-2 font-mono text-xs text-slate-400">
                              {row.data.symbol || "?"} | {row.data.quantity || "?"}
                            </td>
                            <td className="px-4 py-2 text-rose-400 text-xs">{row.error}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <button
                onClick={onClose}
                className="w-full bg-slate-800 hover:bg-slate-700 text-white font-semibold py-4 rounded-xl transition-all"
              >
                Close Modal
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
