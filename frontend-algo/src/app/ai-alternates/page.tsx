"use client";

import { useState } from "react";
import Link from "next/link";
import AIInfoModal from "@/components/ai_info";
import VersionInfo from "@/components/version";

interface FormData {
  mpn: string;
  brand: string;
  description: string;
  quantity: string;
}

export default function AIAlternates() {
  const [formData, setFormData] = useState<FormData>({
    mpn: "",
    brand: "",
    description: "",
    quantity: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>("");
  const [results, setResults] = useState<any>(null);
  const [isInfoModalOpen, setIsInfoModalOpen] = useState(false);

  const handleInputChange = (
    e: React.ChangeEvent<
      HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement
    >,
  ) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Validation
    if (!formData.mpn.trim()) {
      setError("MPN is required");
      return;
    }
    if (!formData.brand.trim()) {
      setError("Brand is required");
      return;
    }
    if (
      formData.quantity.trim() &&
      (isNaN(Number(formData.quantity)) || Number(formData.quantity) <= 0)
    ) {
      setError("Please enter a valid quantity");
      return;
    }

    setLoading(true);
    setError("");
    setResults(null);

    try {
      const requestBody = {
        mpn: formData.mpn.trim(),
        brand: formData.brand.trim(),
        description: formData.description.trim() || undefined,
        quantity: formData.quantity.trim()
          ? Number(formData.quantity)
          : undefined,
      };

      const response = await fetch(
        `${process.env.NEXT_PUBLIC_BACKEND_URL}/api/ai-alternates/`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(requestBody),
        },
      );

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(
          errorData.detail || "Failed to fetch alternates from server",
        );
      }

      const data = await response.json();
      console.log("API Response:", data);
      setResults(data);

      if (!data.success) {
        setError(data.message || "No alternates found");
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "An error occurred. Please try again.",
      );
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFormData({
      mpn: "",
      brand: "",
      description: "",
      quantity: "",
    });
    setError("");
    setResults(null);
  };

  return (
    <div className="min-h-screen bg-zinc-50 font-sans dark:bg-zinc-900 py-12 px-4">
      <main className="max-w-7xl mx-auto">
        {/* Back Button */}
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-blue-600 dark:text-blue-400 hover:text-blue-700 dark:hover:text-blue-300 mb-6 transition-colors"
        >
          <svg
            className="w-5 h-5"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M10 19l-7-7m0 0l7-7m-7 7h18"
            />
          </svg>
          Back to Home
        </Link>

        <div className="bg-white dark:bg-zinc-800 rounded-lg shadow-lg p-8">
          {/* Header */}
          <div className="mb-8">
            <div className="flex items-center gap-3 mb-2">
              <div className="p-2 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg">
                <svg
                  className="w-6 h-6 text-white"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                  />
                </svg>
              </div>
              <h1 className="text-3xl font-bold text-zinc-900 dark:text-zinc-50">
                AI Alternate Parts Finder
              </h1>
              <button
                onClick={() => setIsInfoModalOpen(true)}
                className="p-2 hover:bg-zinc-100 dark:hover:bg-zinc-700 rounded-lg transition-colors group"
                title="View supported components"
              >
                <svg
                  className="w-6 h-6 text-blue-600 dark:text-blue-400 group-hover:text-blue-700 dark:group-hover:text-blue-300"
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
              </button>
            </div>
            <p className="text-zinc-600 dark:text-zinc-400">
              Use AI to discover intelligent alternatives for your electronic
              components
            </p>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Row 1: MPN and Brand */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* MPN Input */}
              <div>
                <label
                  htmlFor="mpn"
                  className="block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-2"
                >
                  Manufacturer Part Number (MPN){" "}
                  <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  id="mpn"
                  name="mpn"
                  value={formData.mpn}
                  onChange={handleInputChange}
                  placeholder="e.g., RC0603FR-0710KL"
                  className="w-full px-4 py-3 border border-zinc-300 dark:border-zinc-600 rounded-lg bg-white dark:bg-zinc-700 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono"
                  required
                />
              </div>

              {/* Brand Input */}
              <div>
                <label
                  htmlFor="brand"
                  className="block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-2"
                >
                  Brand <span className="text-red-500">*</span>
                </label>
                <input
                  type="text"
                  id="brand"
                  name="brand"
                  value={formData.brand}
                  onChange={handleInputChange}
                  placeholder="e.g., Yageo, Vishay, Murata"
                  className="w-full px-4 py-3 border border-zinc-300 dark:border-zinc-600 rounded-lg bg-white dark:bg-zinc-700 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  required
                />
              </div>
            </div>

            {/* Row 2: Description and Quantity */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Description Input */}
              <div>
                <label
                  htmlFor="description"
                  className="block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-2"
                >
                  Description (Optional)
                </label>
                <textarea
                  id="description"
                  name="description"
                  value={formData.description}
                  onChange={handleInputChange}
                  placeholder="Add any additional context or specific requirements..."
                  rows={1}
                  className="w-full px-4 py-3 border border-zinc-300 dark:border-zinc-600 rounded-lg bg-white dark:bg-zinc-700 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
                />
              </div>

              {/* Quantity Input */}
              <div>
                <label
                  htmlFor="quantity"
                  className="block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-2"
                >
                  Quantity (Optional)
                </label>
                <input
                  type="number"
                  id="quantity"
                  name="quantity"
                  value={formData.quantity}
                  onChange={handleInputChange}
                  placeholder="e.g., 1000"
                  min="1"
                  className="w-full px-4 py-3 border border-zinc-300 dark:border-zinc-600 rounded-lg bg-white dark:bg-zinc-700 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
            </div>

            {/* Error Message */}
            {error && (
              <div className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                <div className="flex items-start gap-3">
                  <svg
                    className="w-5 h-5 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                    />
                  </svg>
                  <p className="text-sm text-red-600 dark:text-red-400">
                    {error}
                  </p>
                </div>
              </div>
            )}

            {/* Action Buttons */}
            <div className="flex gap-3 pt-2">
              <button
                type="submit"
                disabled={loading}
                className="flex-1 px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-lg hover:from-blue-700 hover:to-purple-700 disabled:from-zinc-400 disabled:to-zinc-400 transition-all font-medium shadow-md hover:shadow-lg flex items-center justify-center gap-2"
              >
                {loading ? (
                  <>
                    <svg
                      className="animate-spin h-5 w-5 text-white"
                      fill="none"
                      viewBox="0 0 24 24"
                    >
                      <circle
                        className="opacity-25"
                        cx="12"
                        cy="12"
                        r="10"
                        stroke="currentColor"
                        strokeWidth="4"
                      />
                      <path
                        className="opacity-75"
                        fill="currentColor"
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                      />
                    </svg>
                    Finding Alternatives...
                  </>
                ) : (
                  <>
                    <svg
                      className="w-5 h-5"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                      />
                    </svg>
                    Find AI Alternatives
                  </>
                )}
              </button>
              <button
                type="button"
                onClick={handleReset}
                disabled={loading}
                className="px-6 py-3 bg-zinc-200 dark:bg-zinc-700 text-zinc-700 dark:text-zinc-300 rounded-lg hover:bg-zinc-300 dark:hover:bg-zinc-600 disabled:bg-zinc-100 disabled:text-zinc-400 transition-colors font-medium"
              >
                Reset
              </button>
            </div>
          </form>

          {/* Results Section - With Alternates */}
          {results &&
            results.success &&
            results.alternates &&
            results.alternates.length > 0 && (
              <div className="mt-8">
                <div className="mb-4 p-4 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg">
                  <h3 className="text-lg font-semibold text-green-900 dark:text-green-100 mb-2 flex items-center gap-2">
                    <svg
                      className="w-5 h-5"
                      fill="currentColor"
                      viewBox="0 0 20 20"
                    >
                      <path
                        fillRule="evenodd"
                        d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                        clipRule="evenodd"
                      />
                    </svg>
                    {results.alternates.length} Alternate
                    {results.alternates.length > 1 ? "s" : ""} Found
                  </h3>
                  <p className="text-sm text-green-800 dark:text-green-200">
                    Category: {results.category?.category || results.category} •
                    Confidence:{" "}
                    {results.category?.confidence || results.confidence}% •
                    Processing: {results.processing_time_ms}ms
                  </p>
                </div>

                <div className="overflow-x-auto rounded-lg border border-zinc-200 dark:border-zinc-700 shadow-sm">
                  <table className="w-full">
                    <thead className="bg-zinc-100 dark:bg-zinc-800 border-b border-zinc-200 dark:border-zinc-700">
                      <tr>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-zinc-900 dark:text-zinc-50">
                          Original Brand
                        </th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-zinc-900 dark:text-zinc-50">
                          Original MPN
                        </th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-zinc-900 dark:text-zinc-50">
                          Original Description
                        </th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-zinc-900 dark:text-zinc-50">
                          Alternate Brand
                        </th>
                        <th className="px-4 py-3 text-left text-sm font-semibold text-zinc-900 dark:text-zinc-50">
                          Alternate MPN
                        </th>
                        <th className="px-4 py-3 text-center text-sm font-semibold text-zinc-900 dark:text-zinc-50">
                          EMS Safe
                        </th>
                        <th className="px-4 py-3 text-center text-sm font-semibold text-zinc-900 dark:text-zinc-50">
                          FindChips
                        </th>
                      </tr>
                    </thead>
                    <tbody className="bg-white dark:bg-zinc-900 divide-y divide-zinc-200 dark:divide-zinc-700">
                      {results.alternates.map((alt: any, idx: number) => (
                        <tr
                          key={idx}
                          className="hover:bg-zinc-50 dark:hover:bg-zinc-800 transition-colors"
                        >
                          <td className="px-4 py-3 text-sm font-medium text-zinc-900 dark:text-zinc-50">
                            {results.original_part?.original_brand ||
                              results.original_part?.normalized_brand ||
                              "N/A"}
                          </td>
                          <td className="px-4 py-3 text-sm font-mono text-zinc-700 dark:text-zinc-300">
                            {results.original_part?.original_mpn ||
                              results.original_part?.normalized_mpn ||
                              "N/A"}
                          </td>
                          <td className="px-4 py-3 text-sm text-zinc-600 dark:text-zinc-400 max-w-xs">
                            <div className="flex items-center gap-2">
                              <span>
                                {results.original_part?.description || "N/A"}
                              </span>
                              {results.description_ai_generated && (
                                <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-purple-100 dark:bg-purple-900/50 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800">
                                  AI Generated
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="px-4 py-3 text-sm font-medium text-zinc-900 dark:text-zinc-50">
                            {alt.brand}
                          </td>
                          <td className="px-4 py-3 text-sm font-mono text-zinc-700 dark:text-zinc-300">
                            {alt.mpn}
                          </td>
                          <td className="px-4 py-3 text-center">
                            {alt.ems_safe ? (
                              <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-green-100 dark:bg-green-900/50 text-green-700 dark:text-green-300 font-semibold">
                                Y
                              </span>
                            ) : (
                              <span className="inline-flex items-center justify-center w-8 h-8 rounded-full bg-red-100 dark:bg-red-900/50 text-red-700 dark:text-red-300 font-semibold">
                                N
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-3 text-center">
                            {alt.findchips?.valid ? (
                              <a
                                href={alt.findchips.buy_link}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex items-center gap-1 px-3 py-1.5 bg-green-100 dark:bg-green-900/50 text-green-700 dark:text-green-300 rounded-md hover:bg-green-200 dark:hover:bg-green-800/50 transition-colors font-medium text-sm"
                                title={`Available at ${alt.findchips.supplier_name} (Stock: ${alt.findchips.stock})`}
                              >
                                <svg
                                  className="w-4 h-4"
                                  fill="none"
                                  stroke="currentColor"
                                  viewBox="0 0 24 24"
                                >
                                  <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                                  />
                                </svg>
                                Available
                              </a>
                            ) : (
                              <span
                                className="inline-flex items-center gap-1 px-3 py-1.5 bg-red-100 dark:bg-red-900/50 text-red-700 dark:text-red-300 rounded-md font-medium text-sm"
                                title={alt.findchips?.error || "Not found"}
                              >
                                <svg
                                  className="w-4 h-4"
                                  fill="none"
                                  stroke="currentColor"
                                  viewBox="0 0 24 24"
                                >
                                  <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"
                                  />
                                </svg>
                                Not Found
                              </span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

          {/* Results Section - No Alternates Found */}
          {results &&
            results.success &&
            (!results.alternates || results.alternates.length === 0) && (
              <div className="mt-8 p-6 bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg">
                <div className="flex gap-3">
                  <svg
                    className="w-6 h-6 text-yellow-600 dark:text-yellow-400 flex-shrink-0"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                    />
                  </svg>
                  <div className="flex-1">
                    <h3 className="text-lg font-semibold text-yellow-900 dark:text-yellow-100 mb-2">
                      No Alternates Found
                    </h3>
                    <p className="text-sm text-yellow-800 dark:text-yellow-200 mb-3">
                      {results.message}
                    </p>
                    <div className="space-y-2 text-sm">
                      {results.original_part?.description && (
                        <div className="flex items-start gap-2">
                          <span className="font-medium text-yellow-900 dark:text-yellow-100 flex-shrink-0">
                            Original Description:
                          </span>
                          <div className="flex flex-col gap-1">
                            <span className="text-yellow-800 dark:text-yellow-200">
                              {results.original_part.description}
                            </span>
                            {results.description_ai_generated && (
                              <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-purple-100 dark:bg-purple-900/50 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800 w-fit">
                                AI Generated
                              </span>
                            )}
                          </div>
                        </div>
                      )}
                      <div className="flex items-start gap-2">
                        <span className="font-medium text-yellow-900 dark:text-yellow-100">
                          Category:
                        </span>
                        <span className="text-yellow-800 dark:text-yellow-200">
                          {results.category?.category || results.category}
                          {results.category?.subcategory &&
                            ` (${results.category.subcategory})`}
                        </span>
                      </div>
                      <div className="flex items-start gap-2">
                        <span className="font-medium text-yellow-900 dark:text-yellow-100">
                          Confidence:
                        </span>
                        <span className="text-yellow-800 dark:text-yellow-200">
                          {results.category?.confidence || results.confidence}%
                        </span>
                      </div>
                      {results.category?.reasoning && (
                        <div className="flex items-start gap-2">
                          <span className="font-medium text-yellow-900 dark:text-yellow-100">
                            Reasoning:
                          </span>
                          <span className="text-yellow-800 dark:text-yellow-200">
                            {results.category.reasoning}
                          </span>
                        </div>
                      )}
                      <div className="flex items-start gap-2">
                        <span className="font-medium text-yellow-900 dark:text-yellow-100">
                          Processing Time:
                        </span>
                        <span className="text-yellow-800 dark:text-yellow-200">
                          {results.processing_time_ms}ms
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}

          {/* Info Card */}
          <div className="mt-8 p-4 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 rounded-lg">
            <div className="flex gap-3">
              <svg
                className="w-5 h-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5"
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
              <div>
                <h3 className="text-sm font-semibold text-blue-900 dark:text-blue-100 mb-1">
                  How it works
                </h3>
                <p className="text-sm text-blue-800 dark:text-blue-200">
                  Our AI analyzes your component specifications and suggests
                  optimal alternatives based on electrical characteristics,
                  availability, and cost-effectiveness.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Info Modal */}
        <AIInfoModal
          isOpen={isInfoModalOpen}
          onClose={() => setIsInfoModalOpen(false)}
        />

        {/* Version Info */}
        <VersionInfo />
      </main>
    </div>
  );
}
