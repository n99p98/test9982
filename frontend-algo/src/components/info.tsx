"use client";

import { useState } from "react";

interface BrandInfo {
  name: string;
  series: string[];
}

const brandsData: BrandInfo[] = [
  {
    name: "Yageo",
    series: [
      "RC",
      "9C",
      "AT",
      "AF",
      "RT",
      "RL",
      "AC",
      "YC",
      // "NR",
      // "LR",
      "CC",
      "CQ",
      // "CL",
    ],
  },
  {
    name: "TI",
    series: ["74XX", "DRV", "LM", "TPS5/6/7", "TXB/S", "TCA"],
  },
  {
    name: "Vishay",
    series: ["CRCW", "MM", "SM", "CMA", "VJ", "IHLP", "VDR"],
  },
  {
    name: "Murata",
    series: ["GRM", "GCM", "GCD", "GRT", "BLM"],
  },
  {
    name: "TDK",
    series: ["C", "CGA", "MLG", "VLF", "MMZ", "MPZ"],
  },
  {
    name: "Walsin",
    series: ["WR", "WA"],
  },
  {
    name: "KOA",
    series: ["RK73", "RN73"],
  },
  {
    name: "Panasonic",
    series: ["ERJ", "ERJ-P", "ERJ-A", "ERA", "ERA-V", "ERA-K"],
  },
  {
    name: "Bourns",
    series: ["3296"],
  },
  {
    name: "Stackpole",
    series: ["RMCF"],
  },
  {
    name: "UniOhm",
    series: ["WA", "AS", "HP"],
  },
  {
    name: "Kemet",
    series: ["T491", "T495"],
  },
  {
    name: "Onsemi",
    series: ["MMBT", "MMBF"],
  },
  {
    name: "Samsung",
    series: ["S2M", "S5M", "S5K", "S3C", "S3F", "S3P"],
  },
];

interface InfoModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function InfoModal({ isOpen, onClose }: InfoModalProps) {
  const [expandedBrands, setExpandedBrands] = useState<Set<number>>(
    new Set([0]), // First brand expanded by default
  );

  if (!isOpen) return null;

  const toggleBrand = (index: number) => {
    setExpandedBrands((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(index)) {
        newSet.delete(index);
      } else {
        newSet.add(index);
      }
      return newSet;
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className="bg-white dark:bg-zinc-800 rounded-xl shadow-2xl max-w-2xl w-full max-h-[80vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="px-6 py-4 border-b border-zinc-200 dark:border-zinc-700 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-100 dark:bg-blue-900/30 rounded-lg">
              <svg
                className="w-6 h-6 text-blue-600 dark:text-blue-400"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </div>
            <div>
              <h2 className="text-xl font-bold text-zinc-900 dark:text-zinc-50">
                Supported Brands & Series
              </h2>
              <p className="text-sm text-zinc-500 dark:text-zinc-400">
                Component series available for substitution
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-zinc-100 dark:hover:bg-zinc-700 rounded-lg transition-colors"
          >
            <svg
              className="w-5 h-5 text-zinc-500 dark:text-zinc-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          <div className="space-y-3">
            {brandsData.map((brand, index) => (
              <div
                key={index}
                className="border border-zinc-300 dark:border-zinc-600 rounded-lg overflow-hidden"
              >
                {/* Brand Header */}
                <button
                  onClick={() => toggleBrand(index)}
                  className="w-full px-4 py-3 bg-zinc-50 dark:bg-zinc-700 hover:bg-zinc-100 dark:hover:bg-zinc-600 transition-colors flex items-center justify-between"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 bg-linear-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                      <span className="text-white font-bold text-sm">
                        {brand.name.charAt(0)}
                      </span>
                    </div>
                    <div className="text-left">
                      <h3 className="font-semibold text-zinc-900 dark:text-zinc-100">
                        {brand.name}
                      </h3>
                      <p className="text-xs text-zinc-500 dark:text-zinc-400">
                        {brand.series.length} series available
                      </p>
                    </div>
                  </div>
                  <svg
                    className={`w-5 h-5 text-zinc-500 dark:text-zinc-400 transition-transform ${
                      expandedBrands.has(index) ? "rotate-180" : ""
                    }`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M19 9l-7 7-7-7"
                    />
                  </svg>
                </button>

                {/* Series Grid */}
                {expandedBrands.has(index) && (
                  <div className="p-4 bg-white dark:bg-zinc-800">
                    <p className="text-xs font-medium text-zinc-500 dark:text-zinc-400 uppercase tracking-wider mb-3">
                      Available Series
                    </p>
                    <div className="grid grid-cols-4 sm:grid-cols-6 gap-2">
                      {brand.series.map((series, seriesIndex) => (
                        <div
                          key={seriesIndex}
                          className="px-3 py-2 bg-linear-to-br from-blue-50 to-purple-50 dark:from-blue-900/20 dark:to-purple-900/20 border border-blue-200 dark:border-blue-800 rounded-lg text-center"
                        >
                          <span className="font-mono font-semibold text-sm text-blue-700 dark:text-blue-300">
                            {series}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-zinc-200 dark:border-zinc-700 bg-zinc-50 dark:bg-zinc-900">
          <p className="text-xs text-zinc-500 dark:text-zinc-400 text-center">
            More brands and series will be added in future updates
          </p>
        </div>
      </div>
    </div>
  );
}
