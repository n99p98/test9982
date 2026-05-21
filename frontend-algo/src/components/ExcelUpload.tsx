"use client";

/**
 * ExcelUpload.tsx
 *
 * A drag-and-drop / click-to-browse file input that accepts Excel and CSV
 * files, parses them via excelParser, and returns TwoColumnRow[] to the parent.
 *
 * Responsibilities:
 *  - Validate file type before parsing
 *  - Show parsing progress
 *  - Report per-file warnings (skipped rows) alongside success
 *  - Delegate all sheet/column logic to excelParser.ts
 */

import { useRef, useState, useCallback } from "react";
import {
  parseExcelFile,
  isAcceptedFile,
  ACCEPTED_EXTENSIONS,
} from "@/lib/excelParser";
import type { TwoColumnRow } from "@/lib/substitutionInput";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface ExcelUploadProps {
  onRows: (rows: TwoColumnRow[], fileName: string) => void;
  onError: (error: string) => void;
  disabled?: boolean;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function ExcelUpload({
  onRows,
  onError,
  disabled = false,
}: ExcelUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isParsing, setIsParsing] = useState(false);

  // -------------------------------------------------------------------------

  const processFile = useCallback(
    async (file: File) => {
      if (!isAcceptedFile(file)) {
        onError(
          `Unsupported file type "${file.name}". ` +
            `Please upload ${ACCEPTED_EXTENSIONS.join(", ")}.`,
        );
        return;
      }

      setIsParsing(true);
      const result = await parseExcelFile(file);
      setIsParsing(false);

      if (result.error) {
        onError(result.error);
        return;
      }

      // Surface a non-blocking warning for partially-empty rows, but still
      // pass the valid rows back so the user can proceed.
      if (result.skippedCount > 0) {
        onError(
          `Loaded ${result.rowCount} row${result.rowCount !== 1 ? "s" : ""}. ` +
            `${result.skippedCount} row${result.skippedCount !== 1 ? "s were" : " was"} ` +
            `skipped because one of the two columns was empty.`,
        );
      }

      onRows(result.rows, file.name);
    },
    [onRows, onError],
  );

  // -------------------------------------------------------------------------
  // Event handlers
  // -------------------------------------------------------------------------

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) processFile(file);
    // Reset value so the same file can be re-uploaded after clearing.
    e.target.value = "";
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) processFile(file);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    // Only clear dragging state when leaving the component boundary itself,
    // not when moving between child elements.
    if (!e.currentTarget.contains(e.relatedTarget as Node)) {
      setIsDragging(false);
    }
  };

  const handleClick = () => {
    if (!disabled && !isParsing) {
      inputRef.current?.click();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      handleClick();
    }
  };

  // -------------------------------------------------------------------------
  // Derived styles
  // -------------------------------------------------------------------------

  const isInteractive = !disabled && !isParsing;

  const borderClass = isDragging
    ? "border-blue-400 bg-blue-50 dark:bg-blue-900/20"
    : "border-zinc-300 dark:border-zinc-600 hover:border-blue-400 hover:bg-zinc-50 dark:hover:bg-zinc-700/30";

  // -------------------------------------------------------------------------
  // Render
  // -------------------------------------------------------------------------

  return (
    <div
      role="button"
      tabIndex={isInteractive ? 0 : -1}
      aria-label="Upload Excel or CSV file"
      aria-disabled={!isInteractive}
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      className={[
        "flex items-center justify-center rounded-lg border-2 border-dashed px-5 py-4",
        "transition-colors select-none",
        isInteractive ? "cursor-pointer" : "cursor-default opacity-50",
        borderClass,
      ].join(" ")}
    >
      {/* Hidden native file input */}
      <input
        ref={inputRef}
        type="file"
        accept=".xlsx,.xls,.csv"
        className="hidden"
        onChange={handleInputChange}
        disabled={!isInteractive}
        tabIndex={-1}
        aria-hidden="true"
      />

      <div className="flex items-center gap-3 text-sm text-zinc-600 dark:text-zinc-400 pointer-events-none">
        {isParsing ? <ParsingIndicator /> : <UploadPrompt />}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Sub-components
// ---------------------------------------------------------------------------

function ParsingIndicator() {
  return (
    <>
      <svg
        className="w-5 h-5 animate-spin text-blue-500 flex-shrink-0"
        fill="none"
        viewBox="0 0 24 24"
        aria-hidden="true"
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
          d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
        />
      </svg>
      <span className="text-blue-600 dark:text-blue-400">Parsing file…</span>
    </>
  );
}

function UploadPrompt() {
  return (
    <>
      {/* Spreadsheet icon */}
      <svg
        className="w-6 h-6 text-green-600 dark:text-green-400 flex-shrink-0"
        fill="none"
        stroke="currentColor"
        viewBox="0 0 24 24"
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={1.75}
          d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
        />
      </svg>

      <div className="flex flex-col leading-tight">
        <span className="font-medium text-zinc-700 dark:text-zinc-200">
          Upload Excel or CSV
        </span>
        <span className="text-xs text-zinc-400 mt-0.5">
          Drag &amp; drop or click &nbsp;·&nbsp; Needs{" "}
          <code className="font-mono">MPN</code> &amp;{" "}
          <code className="font-mono">Brand</code> columns &nbsp;·&nbsp; .xlsx ·
          .xls · .csv
        </span>
      </div>
    </>
  );
}
