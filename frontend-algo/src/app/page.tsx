"use client";

import { useState, useMemo, useRef, useEffect } from "react";
import Link from "next/link";
import InfoModal from "@/components/info";
import VersionInfo from "@/components/version";
import TiSeriesInfo from "@/components/ti_series_info";
import SamsungSeriesInfo from "@/components/SamsungSeriesInfo";
import { parseTwoColumnInput } from "@/lib/substitutionInput";
import type { TwoColumnRow } from "@/lib/substitutionInput";
import { diffMpn } from "@/lib/mpnDiff";
import ExcelUpload from "@/components/ExcelUpload";
import {
  fetchFindchipsAlternates,
  toFindchipsAlternatesTableRows,
  type FindchipsAlternatesInputItem,
  type FindchipsAlternatesTableRow,
} from "@/lib/findchipsAlternates";
import { AgGridReact } from "ag-grid-react";
import {
  ModuleRegistry,
  AllCommunityModule,
  themeQuartz,
  ICellRendererParams,
  ValueGetterParams,
  ValueFormatterParams,
} from "ag-grid-community";

ModuleRegistry.registerModules([AllCommunityModule]);

interface Substitution {
  part_number: string;
  type: string;
  details: string;
  findchips?: {
    valid: boolean;
    buy_link?: string;
    supplier_name?: string;
    stock?: string;
    total_ats?: number;
    supplier_stocks?: { supplier: string; stock: number }[];
    error?: string;
  };
}

type FindchipsData = NonNullable<Substitution["findchips"]>;

interface SingleMpnResult {
  mpn: string;
  series: string;
  substitutions: Substitution[];
  brand?: string;
  supported?: boolean;
}

type InputMode = "single" | "two-column" | "excel" | "findchips-only";
type ColumnOrder = "mpn-brand" | "brand-mpn";

interface LinedTextareaProps {
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  rows?: number;
  onPaste?: (e: React.ClipboardEvent<HTMLTextAreaElement>) => void;
}

function LinedTextarea({
  value,
  onChange,
  placeholder,
  rows = 6,
  onPaste,
}: LinedTextareaProps) {
  const lineCount = Math.max(rows, (value.match(/\n/g)?.length ?? 0) + 1);
  const lineNumbers = useMemo(
    () =>
      Array.from({ length: lineCount }, (_, idx) => `${idx + 1}`).join("\n"),
    [lineCount],
  );
  const [scrollTop, setScrollTop] = useState(0);

  return (
    <div className="flex rounded-lg border border-zinc-300 dark:border-zinc-600 bg-white dark:bg-zinc-700 focus-within:ring-2 focus-within:ring-blue-500 focus-within:border-transparent overflow-hidden">
      <div className="relative w-12 shrink-0 border-r border-zinc-200 dark:border-zinc-600 bg-zinc-50 dark:bg-zinc-800 text-right text-xs text-zinc-400 dark:text-zinc-500 select-none overflow-hidden">
        <pre
          className="absolute inset-x-0 top-0 px-2 py-2 font-mono leading-7"
          style={{ transform: `translateY(-${scrollTop}px)` }}
          aria-hidden="true"
        >
          {lineNumbers}
        </pre>
      </div>
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        rows={rows}
        spellCheck={false}
        onPaste={onPaste}
        onScroll={(e) => setScrollTop(e.currentTarget.scrollTop)}
        className="w-full px-4 py-2 bg-transparent text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 font-mono text-sm focus:outline-none resize-none overflow-y-auto"
        style={{
          lineHeight: "1.75rem",
          backgroundImage:
            "repeating-linear-gradient(to bottom, rgba(148,163,184,0.35) 0, rgba(148,163,184,0.35) 1px, transparent 1px, transparent 1.75rem)",
        }}
      />
    </div>
  );
}

export default function Home() {
  const [brand, setBrand] = useState("yageo");
  const [mpnInput, setMpnInput] = useState("");
  const [mpnColumnInput, setMpnColumnInput] = useState("");
  const [brandColumnInput, setBrandColumnInput] = useState("");
  const [inputMode, setInputMode] = useState<InputMode>("single");
  const [columnOrder, setColumnOrder] = useState<ColumnOrder>("mpn-brand");
  const [showColumnEditors, setShowColumnEditors] = useState(false);
  const columnEditorRows = showColumnEditors ? 20 : 5;
  const [batchResults, setBatchResults] = useState<SingleMpnResult[]>([]);
  const [findchipsMap, setFindchipsMap] = useState<
    Record<string, FindchipsData>
  >({});
  const [findchipsStreaming, setFindchipsStreaming] = useState(false);
  const [findchipsAlternatesRows, setFindchipsAlternatesRows] = useState<
    FindchipsAlternatesTableRow[]
  >([]);
  const [findchipsAlternatesLoading, setFindchipsAlternatesLoading] =
    useState(false);
  const [findchipsAlternatesProgress, setFindchipsAlternatesProgress] =
    useState(0);
  const [showFindchipsAlternatesTable, setShowFindchipsAlternatesTable] =
    useState(false);
  const [findchipsAlternatesError, setFindchipsAlternatesError] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingAction, setLoadingAction] = useState<
    "generate" | "export" | ""
  >("");
  const [loadingProgress, setLoadingProgress] = useState(0);
  const [error, setError] = useState<string>("");
  const [isInfoModalOpen, setIsInfoModalOpen] = useState(false);
  // Excel upload state
  const [excelRows, setExcelRows] = useState<TwoColumnRow[] | null>(null);
  const [excelFileName, setExcelFileName] = useState<string>("");
  const gridRef = useRef<AgGridReact>(null);
  const alternatesGridRef = useRef<AgGridReact>(null);
  const alternatesSectionRef = useRef<HTMLDivElement>(null);
  const alternatesRequestIdRef = useRef(0);
  const wasLoadingRef = useRef(false);

  useEffect(() => {
    if (!loading) {
      if (!wasLoadingRef.current) return;
      wasLoadingRef.current = false;
      setLoadingProgress(100);
      const timeout = window.setTimeout(() => {
        setLoadingProgress(0);
      }, 400);
      return () => window.clearTimeout(timeout);
    }

    wasLoadingRef.current = true;
    setLoadingProgress(12);
    const interval = window.setInterval(() => {
      setLoadingProgress((prev) => {
        if (prev >= 90) return prev;
        const next = prev + 6;
        return next > 90 ? 90 : next;
      });
    }, 500);

    return () => window.clearInterval(interval);
  }, [loading]);

  // ---------------------------------------------------------------------------
  // Excel upload handlers
  // ---------------------------------------------------------------------------

  const handleExcelRows = (rows: TwoColumnRow[], fileName: string) => {
    setExcelRows(rows);
    setExcelFileName(fileName);
    setError("");
    // Clear text-column inputs so there's no ambiguity about which source wins.
    setMpnColumnInput("");
    setBrandColumnInput("");
  };

  /**
   * Called on parse errors OR non-fatal warnings (e.g. skipped rows).
   * Does not clear excelRows so that partial results uploaded just before
   * this fires are still usable.
   */
  const handleExcelError = (message: string) => {
    setError(message);
  };

  const clearExcelUpload = () => {
    setExcelRows(null);
    setExcelFileName("");
    setError("");
  };

  // ---------------------------------------------------------------------------

  const consumeSubstitutionStream = async (
    url: string,
    body: object,
    onSubstitutions: (event: {
      results: SingleMpnResult[];
      brand?: string;
    }) => void,
  ) => {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!response.ok || !response.body) {
      const text = await response.text().catch(() => "");
      throw new Error(
        `Server error (${response.status})${text ? ": " + text : ""}`,
      );
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop() ?? "";
      for (const part of parts) {
        const line = part.trim();
        if (!line.startsWith("data: ")) continue;
        let event: {
          type: string;
          results?: SingleMpnResult[];
          brand?: string;
          mpn?: string;
          result?: FindchipsData;
          message?: string;
        };
        try {
          event = JSON.parse(line.slice(6));
        } catch {
          continue;
        }
        if (event.type === "substitutions") {
          onSubstitutions(
            event as { results: SingleMpnResult[]; brand?: string },
          );
        } else if (event.type === "findchips" && event.mpn && event.result) {
          setFindchipsMap((prev) => ({ ...prev, [event.mpn!]: event.result! }));
        } else if (event.type === "done") {
          setFindchipsStreaming(false);
        } else if (event.type === "error") {
          throw new Error(event.message ?? "Stream error");
        }
      }
    }
  };

  const loadFindchipsAlternates = async (
    inputItems: FindchipsAlternatesInputItem[],
  ) => {
    const backendBaseUrl = process.env.NEXT_PUBLIC_BACKEND_URL;
    if (!backendBaseUrl) {
      setFindchipsAlternatesRows([]);
      setFindchipsAlternatesError("Backend URL is not configured.");
      setShowFindchipsAlternatesTable(false);
      setFindchipsAlternatesProgress(0);
      return;
    }

    const requestId = alternatesRequestIdRef.current + 1;
    alternatesRequestIdRef.current = requestId;

    setFindchipsAlternatesLoading(true);
    setFindchipsAlternatesError("");
    setFindchipsAlternatesRows([]);
    setShowFindchipsAlternatesTable(false);
    setFindchipsAlternatesProgress(10);

    const progressTimer = window.setInterval(() => {
      setFindchipsAlternatesProgress((prev) => {
        if (prev >= 92) return prev;
        const next = prev + 5;
        return next > 92 ? 92 : next;
      });
    }, 450);

    try {
      const payload = await fetchFindchipsAlternates(
        backendBaseUrl,
        inputItems,
      );
      if (alternatesRequestIdRef.current !== requestId) {
        return;
      }
      setFindchipsAlternatesRows(toFindchipsAlternatesTableRows(payload));
    } catch (err) {
      if (alternatesRequestIdRef.current !== requestId) {
        return;
      }
      console.error("Error fetching Findchips alternates:", err);
      setFindchipsAlternatesRows([]);
      setFindchipsAlternatesError(
        "Failed to fetch Findchips alternates for the input MPNs.",
      );
    } finally {
      window.clearInterval(progressTimer);
      if (alternatesRequestIdRef.current === requestId) {
        setFindchipsAlternatesProgress(100);
        window.setTimeout(() => {
          if (alternatesRequestIdRef.current !== requestId) {
            return;
          }
          setFindchipsAlternatesLoading(false);
          setShowFindchipsAlternatesTable(true);
          setFindchipsAlternatesProgress(0);
        }, 350);
      }
    }
  };

  const handleSearch = async () => {
    const trimmedInput = mpnInput.trim();
    if (inputMode === "single" && !trimmedInput) return;

    if (inputMode === "findchips-only") {
      const hasColumnInputs = [mpnColumnInput, brandColumnInput]
        .map((value) => value.trim())
        .some(Boolean);

      let items: FindchipsAlternatesInputItem[] = [];

      if (hasColumnInputs) {
        const leftLines = (
          columnOrder === "mpn-brand" ? mpnColumnInput : brandColumnInput
        )
          .split(/\r?\n/)
          .map((line) => line.trim());
        const rightLines = (
          columnOrder === "mpn-brand" ? brandColumnInput : mpnColumnInput
        )
          .split(/\r?\n/)
          .map((line) => line.trim());

        const maxLines = Math.max(leftLines.length, rightLines.length);
        for (let index = 0; index < maxLines; index += 1) {
          const left = leftLines[index] || "";
          const right = rightLines[index] || "";
          if (!left && !right) continue;

          const mpnValue = columnOrder === "mpn-brand" ? left : right;
          const brandValue = columnOrder === "mpn-brand" ? right : left;

          if (!mpnValue) {
            continue;
          }

          items.push({
            mpn: mpnValue,
            brand: brandValue || "",
          });
        }
      } else {
        const mpns = trimmedInput
          .split("\n")
          .map((line) => line.trim())
          .filter((line) => line.length > 0);

        items = mpns.map((mpn) => ({ mpn, brand: "" }));
      }

      if (!items.length) {
        setError(
          "Please enter at least one MPN. Brand is optional in Findchips mode.",
        );
        return;
      }

      setError("");
      setBatchResults([]);
      setFindchipsMap({});
      setFindchipsStreaming(false);
      setFindchipsAlternatesRows([]);
      setFindchipsAlternatesError("");
      setShowFindchipsAlternatesTable(false);
      setFindchipsAlternatesProgress(0);

      try {
        await loadFindchipsAlternates(items);
      } catch (err) {
        console.error("Error fetching Findchips-only alternates:", err);
        setError(
          "Failed to connect to the Findchips API. Make sure the backend is running.",
        );
      }
      return;
    }

    if (inputMode === "excel") {
      if (!excelRows || excelRows.length === 0) {
        setError("Please upload a file first.");
        return;
      }

      setLoadingAction("generate");
      setLoading(true);
      setError("");
      setBatchResults([]);
      setFindchipsMap({});
      setFindchipsStreaming(false);
      setFindchipsAlternatesRows([]);
      setFindchipsAlternatesError("");
      setShowFindchipsAlternatesTable(false);
      setFindchipsAlternatesProgress(0);

      const inputMpns = excelRows.map((row) => row.mpn);
      const alternatesInputItems = inputMpns.map((mpn) => ({
        mpn,
        brand: "",
      }));

      try {
        await Promise.all([
          consumeSubstitutionStream(
            `${process.env.NEXT_PUBLIC_BACKEND_URL}/api/generate/multi-batch/stream`,
            { items: excelRows },
            (event) => {
              if (event.results && event.results.length > 0) {
                setBatchResults(event.results);
                setFindchipsStreaming(true);
              } else {
                setError("No results found. Please check the MPNs and brands.");
              }
              setLoading(false);
              setLoadingAction("");
            },
          ),
          loadFindchipsAlternates(alternatesInputItems),
        ]);
      } catch (err) {
        console.error("Error fetching data:", err);
        setError(
          "Failed to connect to the API. Make sure the backend is running.",
        );
      } finally {
        setLoading(false);
        setLoadingAction("");
        setFindchipsStreaming(false);
      }
      return;
    }

    if (inputMode === "two-column") {
      const hasColumnInputs = [mpnColumnInput, brandColumnInput]
        .map((value) => value.trim())
        .some(Boolean);

      let rows: { mpn: string; brand: string }[] = [];
      let invalidLines: number[] = [];

      if (hasColumnInputs) {
        const leftLines = (
          columnOrder === "mpn-brand" ? mpnColumnInput : brandColumnInput
        )
          .split(/\r?\n/)
          .map((line) => line.trim());
        const rightLines = (
          columnOrder === "mpn-brand" ? brandColumnInput : mpnColumnInput
        )
          .split(/\r?\n/)
          .map((line) => line.trim());

        const maxLines = Math.max(leftLines.length, rightLines.length);
        for (let index = 0; index < maxLines; index += 1) {
          const left = leftLines[index] || "";
          const right = rightLines[index] || "";
          if (!left && !right) continue;
          if (!left || !right) {
            invalidLines.push(index + 1);
            continue;
          }
          rows.push(
            columnOrder === "mpn-brand"
              ? { mpn: left, brand: right }
              : { mpn: right, brand: left },
          );
        }
      } else {
        const parsed = parseTwoColumnInput(trimmedInput);
        rows = parsed.rows;
        invalidLines = parsed.invalidLines;
      }

      if (invalidLines.length > 0) {
        setError(
          `Invalid row format on line(s): ${invalidLines.join(", ")}. Use two columns: MPN<TAB>Brand.`,
        );
        return;
      }

      if (rows.length === 0) return;

      setLoadingAction("generate");
      setLoading(true);
      setError("");
      setBatchResults([]);
      setFindchipsMap({});
      setFindchipsStreaming(false);
      setFindchipsAlternatesRows([]);
      setFindchipsAlternatesError("");
      setShowFindchipsAlternatesTable(false);
      setFindchipsAlternatesProgress(0);

      const alternatesInputItems = rows.map((row) => ({
        mpn: row.mpn,
        brand: row.brand,
      }));

      try {
        await Promise.all([
          consumeSubstitutionStream(
            `${process.env.NEXT_PUBLIC_BACKEND_URL}/api/generate/multi-batch/stream`,
            { items: rows },
            (event) => {
              if (event.results && event.results.length > 0) {
                setBatchResults(event.results);
                setFindchipsStreaming(true);
              } else {
                setError("No results found. Please check the MPNs and brands.");
              }
              setLoading(false);
              setLoadingAction("");
            },
          ),
          loadFindchipsAlternates(alternatesInputItems),
        ]);
      } catch (error) {
        console.error("Error fetching data:", error);
        setError(
          "Failed to connect to the API. Make sure the backend is running.",
        );
      } finally {
        setLoading(false);
        setLoadingAction("");
        setFindchipsStreaming(false);
      }

      return;
    }

    // Split by newlines and clean up
    const mpns = trimmedInput
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => line.length > 0);

    if (mpns.length === 0) return;
    const alternatesInputItems = mpns.map((mpn) => ({
      mpn,
      brand: "",
    }));

    setLoadingAction("generate");
    setLoading(true);
    setError("");
    setBatchResults([]);
    setFindchipsMap({});
    setFindchipsStreaming(false);
    setFindchipsAlternatesRows([]);
    setFindchipsAlternatesError("");
    setShowFindchipsAlternatesTable(false);
    setFindchipsAlternatesProgress(0);

    try {
      await Promise.all([
        consumeSubstitutionStream(
          `${process.env.NEXT_PUBLIC_BACKEND_URL}/api/generate/batch/stream`,
          { brand, mpns },
          (event) => {
            if (event.results && event.results.length > 0) {
              setBatchResults(event.results);
              setFindchipsStreaming(true);
            } else {
              setError("No results found. Please check the MPNs.");
            }
            setLoading(false);
            setLoadingAction("");
          },
        ),
        loadFindchipsAlternates(alternatesInputItems),
      ]);
    } catch (error) {
      console.error("Error fetching data:", error);
      setError(
        "Failed to connect to the API. Make sure the backend is running.",
      );
    } finally {
      setLoading(false);
      setLoadingAction("");
      setFindchipsStreaming(false);
    }
  };

  const handleExportGridToCsv = () => {
    gridRef.current?.api?.exportDataAsCsv({
      fileName: `${brand}_substitutions_${new Date().getTime()}.csv`,
    });
  };

  const handleExportAlternatesToCsv = () => {
    alternatesGridRef.current?.api?.exportDataAsCsv({
      fileName: `findchips_alternates_${new Date().getTime()}.csv`,
    });
  };

  const handleScrollToAlternates = () => {
    alternatesSectionRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  };

  const handleCopyTableToClipboard = async () => {
    if (tableData.length === 0) return;

    try {
      // Create header row
      const headers = [
        "Brand",
        "Original MPN",
        "Series",
        "Substitute MPN",
        "Type",
        "Remarks",
        "FindChips Status",
        "Total ATS",
        "Supplier Stock",
        "Supplier",
        "Stock",
      ];
      const headerRow = headers.join("\t");

      // Create data rows
      const dataRows = tableData.map((row) =>
        [
          row.brand,
          row.originalMPN,
          row.series,
          row.substituteMPN,
          row.type,
          row.remarks,
          row.findchips?.valid ? "Available" : "Not Found",
          row.findchips?.total_ats?.toString() || "0",
          row.findchips?.supplier_stocks
            ?.map((item) => `${item.supplier}: ${item.stock}`)
            .join(" | ") || "",
          row.findchips?.supplier_name || "",
          row.findchips?.stock || "",
        ].join("\t"),
      );

      // Combine header and data
      const tsvContent = [headerRow, ...dataRows].join("\n");

      // Copy to clipboard
      await navigator.clipboard.writeText(tsvContent);

      alert("Table copied to clipboard! You can now paste it into Excel.");
    } catch (error) {
      console.error("Failed to copy to clipboard:", error);
      alert("Failed to copy to clipboard. Please try again.");
    }
  };

  const handleExportToExcel = async () => {
    if (inputMode === "two-column" || inputMode === "excel") {
      setError("Export is only available for single-brand input mode.");
      return;
    }

    const trimmedInput = mpnInput.trim();
    if (!trimmedInput) {
      setError("Please enter at least one MPN to export.");
      return;
    }

    // Split by newlines and clean up
    const mpns = trimmedInput
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => line.length > 0);

    if (mpns.length === 0) {
      setError("Please enter at least one MPN to export.");
      return;
    }

    setLoadingAction("export");
    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_BACKEND_URL}/api/generate/batch/export`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            brand: brand,
            mpns: mpns,
          }),
        },
      );

      if (!response.ok) {
        throw new Error("Failed to generate Excel file");
      }

      // Get the blob and download it
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${brand}_substitutions_${new Date().getTime()}.xlsx`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error("Error exporting to Excel:", error);
      setError("Failed to export to Excel. Make sure the backend is running.");
    } finally {
      setLoading(false);
      setLoadingAction("");
    }
  };

  // FindChips cell renderer component
  const FindChipsCellRenderer = (props: ICellRendererParams) => {
    const findchips = props.data?.findchips;
    const isLoading: boolean = props.data?.findchipsLoading ?? false;

    if (!findchips) {
      return isLoading ? (
        <span style={{ color: "#9ca3af", fontStyle: "italic" }}>Checking…</span>
      ) : (
        <span style={{ color: "#d1d5db" }}>—</span>
      );
    }

    if (findchips.valid && findchips.buy_link) {
      return (
        <a
          href={findchips.buy_link}
          target="_blank"
          rel="noopener noreferrer"
          title={`Available at ${findchips.supplier_name || "supplier"} (Total ATS: ${findchips.total_ats ?? findchips.stock ?? "N/A"})`}
          style={{
            display: "inline-flex",
            flexDirection: "column",
            alignItems: "flex-start",
            gap: "2px",
            padding: "6px 12px",
            backgroundColor: "#dcfce7",
            color: "#16a34a",
            borderRadius: "8px",
            textDecoration: "none",
            fontWeight: "600",
            fontSize: "13px",
            lineHeight: 1.1,
          }}
          onMouseOver={(e) =>
            (e.currentTarget.style.backgroundColor = "#bbf7d0")
          }
          onMouseOut={(e) =>
            (e.currentTarget.style.backgroundColor = "#dcfce7")
          }
        >
          {/* <svg
            style={{ width: "16px", height: "16px" }}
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
          </svg> */}
          <span
            style={{ display: "inline-flex", alignItems: "center", gap: "4px" }}
          >
            Available
            <svg
              style={{ width: "14px", height: "14px" }}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
              />
            </svg>
          </span>
          {findchips.total_ats === 0 || findchips.stock === "0" ? (
            <span
              style={{
                fontSize: "12px",
                fontWeight: "600",
                color: "#b91c1c",
              }}
            >
              No stock*
            </span>
          ) : null}
        </a>
      );
    } else {
      const errorMsg = findchips.error || "Not found";
      return (
        <span
          title={errorMsg}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "4px",
            padding: "4px 12px",
            backgroundColor: "#fee2e2",
            color: "#dc2626",
            borderRadius: "6px",
            fontWeight: "500",
            fontSize: "13px",
          }}
        >
          {/* <svg
            style={{ width: "16px", height: "16px" }}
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
          </svg> */}
          <span>Not Found</span>
        </span>
      );
    }
  };

  const SubstituteMpnCellRenderer = (props: ICellRendererParams) => {
    const substituteMPN = props.data?.substituteMPN as string | undefined;
    const originalMPN = props.data?.originalMPN as string | undefined;

    if (!substituteMPN || substituteMPN === "—") {
      return <span style={{ color: "#9ca3af" }}>—</span>;
    }

    // No original to diff against, or they're identical — plain display
    if (
      !originalMPN ||
      originalMPN.toUpperCase() === substituteMPN.toUpperCase()
    ) {
      return <span style={{ fontFamily: "monospace" }}>{substituteMPN}</span>;
    }

    const chunks = diffMpn(originalMPN, substituteMPN);
    return (
      <span style={{ fontFamily: "monospace" }}>
        {chunks.map((chunk, idx) =>
          chunk.changed ? (
            <mark
              key={idx}
              style={{
                backgroundColor: "#fef08a",
                borderRadius: "2px",
                padding: "0 2px",
                color: "inherit",
              }}
            >
              {chunk.text}
            </mark>
          ) : (
            <span key={idx}>{chunk.text}</span>
          ),
        )}
      </span>
    );
  };

  const SupplierStockCellRenderer = (props: ICellRendererParams) => {
    const supplierStocks = props.data?.supplierStocks as
      | { supplier: string; stock: number }[]
      | undefined;

    if (!supplierStocks || supplierStocks.length === 0) {
      return <span style={{ color: "#9ca3af" }}>—</span>;
    }

    return (
      <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
        {supplierStocks.map((item) => (
          <span
            key={`${item.supplier}-${item.stock}`}
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: "6px",
              padding: "3px 8px",
              backgroundColor: "#eef2ff",
              color: "#4338ca",
              borderRadius: "999px",
              fontSize: "12px",
              fontWeight: 600,
              whiteSpace: "nowrap",
            }}
            title={`${item.supplier}: ${item.stock}`}
          >
            {item.supplier}
            <span style={{ color: "#6366f1", fontWeight: 700 }}>
              {item.stock}
            </span>
          </span>
        ))}
      </div>
    );
  };

  const OriginalProductLinkCellRenderer = (props: ICellRendererParams) => {
    const link = props.value as string | undefined;
    if (!link) {
      return <span style={{ color: "#9ca3af" }}>-</span>;
    }

    return (
      <a
        href={link}
        target="_blank"
        rel="noopener noreferrer"
        style={{
          color: "#2563eb",
          fontWeight: 600,
          textDecoration: "none",
        }}
        onMouseOver={(e) =>
          (e.currentTarget.style.textDecoration = "underline")
        }
        onMouseOut={(e) => (e.currentTarget.style.textDecoration = "none")}
      >
        Open Link
      </a>
    );
  };

  const CompareLinkCellRenderer = (props: ICellRendererParams) => {
    const link = props.value as string | undefined;
    if (!link) {
      return <span style={{ color: "#9ca3af" }}>-</span>;
    }

    return (
      <a
        href={link}
        target="_blank"
        rel="noopener noreferrer"
        style={{
          color: "#0f766e",
          fontWeight: 600,
          textDecoration: "none",
        }}
        onMouseOver={(e) =>
          (e.currentTarget.style.textDecoration = "underline")
        }
        onMouseOut={(e) => (e.currentTarget.style.textDecoration = "none")}
      >
        Compare
      </a>
    );
  };

  // Flatten batch results into single table data
  // findchipsMap is merged in so cells update live as the stream arrives
  const tableData = useMemo(() => {
    return batchResults.flatMap((result) =>
      result.substitutions.map((sub) => {
        const fc =
          sub.part_number in findchipsMap
            ? findchipsMap[sub.part_number]
            : sub.findchips;
        return {
          brand: result.brand ?? brand,
          originalMPN: result.mpn,
          series: result.series,
          substituteMPN: sub.part_number,
          type: sub.type,
          remarks: sub.details,
          findchips: fc,
          // true while streaming AND this MPN hasn't arrived yet AND the part is real
          findchipsLoading:
            findchipsStreaming &&
            !(sub.part_number in findchipsMap) &&
            !sub.findchips &&
            sub.part_number !== "—",
          totalATS: fc?.total_ats ?? 0,
          supplierStocks: fc?.supplier_stocks || [],
        };
      }),
    );
  }, [batchResults, findchipsMap, findchipsStreaming, brand]);

  // AG Grid column definitions
  const columnDefs = useMemo(
    () => [
      {
        field: "brand",
        headerName: "Brand",
        filter: true,
        sortable: true,
        width: 140,
      },
      {
        field: "originalMPN",
        headerName: "Original MPN",
        filter: true,
        sortable: true,
        width: 200,
        cellStyle: { fontFamily: "monospace", fontWeight: "500" } as Record<
          string,
          string
        >,
      },
      {
        field: "series",
        headerName: "Series",
        filter: true,
        sortable: true,
        width: 150,
      },
      {
        field: "substituteMPN",
        headerName: "Substitute MPN",
        filter: true,
        sortable: true,
        width: 200,
        cellRenderer: SubstituteMpnCellRenderer,
      },
      {
        field: "type",
        headerName: "Type",
        filter: true,
        sortable: true,
        width: 180,
        cellStyle: (params: { value: string }) =>
          params.value === "Input Issue"
            ? { color: "#ef4444", fontWeight: "600" }
            : null,
      },
      {
        field: "remarks",
        headerName: "Remarks",
        filter: true,
        sortable: true,
        flex: 1,
        minWidth: 250,
        wrapText: true,
        autoHeight: true,
      },
      {
        field: "findchips",
        headerName: "FindChips",
        width: 140,
        sortable: true,
        filter: true,
        cellRenderer: FindChipsCellRenderer,
        valueGetter: (params: ValueGetterParams) => {
          const findchips = params.data?.findchips;
          if (!findchips) return "Loading...";
          if (findchips.valid && findchips.buy_link) {
            return findchips.buy_link;
          } else if (findchips.valid) {
            return "Available";
          } else {
            return "Not Found";
          }
        },
      },
      {
        field: "totalATS",
        headerName: "Total ATS",
        filter: true,
        sortable: true,
        width: 130,
        valueFormatter: (params: ValueFormatterParams) =>
          params.value ? params.value.toLocaleString() : "0",
      },
      {
        field: "supplierStocks",
        headerName: "Supplier Stock",
        flex: 1,
        minWidth: 300,
        wrapText: true,
        autoHeight: true,
        cellRenderer: SupplierStockCellRenderer,
        valueGetter: (params: ValueGetterParams) => {
          const supplierStocks = params.data?.supplierStocks || [];
          if (!supplierStocks.length) return "";
          return supplierStocks
            .map(
              (item: { supplier: string; stock: number }) =>
                `${item.supplier}: ${item.stock}`,
            )
            .join(" | ");
        },
      },
    ],
    [],
  );

  const alternatesColumnDefs = useMemo(
    () => [
      {
        field: "inputMPN",
        headerName: "Input MPN",
        filter: true,
        sortable: true,
        width: 220,
        cellStyle: { fontFamily: "monospace", fontWeight: "500" } as Record<
          string,
          string
        >,
      },
      {
        field: "alternateMPN",
        headerName: "Alternate MPN",
        filter: true,
        sortable: true,
        width: 220,
        cellStyle: { fontFamily: "monospace" } as Record<string, string>,
      },
      {
        field: "alternateManufacturer",
        headerName: "Alternate Manufacturer",
        filter: true,
        sortable: true,
        width: 260,
      },
      {
        field: "originalManufacturer",
        headerName: "Original Manufacturer",
        filter: true,
        sortable: true,
        width: 260,
      },
      {
        field: "alternateDescription",
        headerName: "Alternate Description",
        filter: true,
        sortable: true,
        flex: 1,
        minWidth: 320,
        wrapText: true,
        autoHeight: true,
      },
      {
        field: "originalDescription",
        headerName: "Original Description",
        filter: true,
        sortable: true,
        flex: 1,
        minWidth: 320,
        wrapText: true,
        autoHeight: true,
      },
      {
        field: "productLink",
        headerName: "Product Link",
        filter: true,
        sortable: true,
        width: 220,
        cellRenderer: OriginalProductLinkCellRenderer,
      },
      {
        field: "compareLink",
        headerName: "Compare",
        filter: true,
        sortable: true,
        width: 160,
        cellRenderer: CompareLinkCellRenderer,
      },
    ],
    [],
  );

  return (
    <div className="min-h-screen bg-zinc-50 font-sans dark:bg-zinc-900 py-12 px-8">
      <main className="w-full max-w-none mx-auto">
        <div className="bg-white dark:bg-zinc-800 rounded-lg shadow-lg p-8 w-full">
          <div className="mb-8">
            <div className="flex items-center gap-3 mb-2">
              <h1 className="text-3xl font-bold text-zinc-900 dark:text-zinc-50">
                Partwise
              </h1>
              <button
                onClick={() => setIsInfoModalOpen(true)}
                className="p-2 bg-blue-100 dark:bg-blue-900/30 hover:bg-blue-200 dark:hover:bg-blue-900/50 rounded-lg transition-colors"
                aria-label="Information about supported brands"
              >
                <svg
                  className="w-5 h-5 text-blue-600 dark:text-blue-400"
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
              Smart component substitutions, instantly
            </p>
          </div>

          {/* AI Alternates Button */}
          <div className="mb-6">
            <Link
              href="/ai-alternates"
              className="inline-flex items-center gap-2 px-5 py-3 bg-linear-to-r from-blue-600 to-purple-600 text-white rounded-lg hover:from-blue-700 hover:to-purple-700 transition-all font-medium shadow-md hover:shadow-lg"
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
                  d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                />
              </svg>
              Use AI to find alternate parts
            </Link>
          </div>

          <div className="space-y-6">
            {/* Input Mode Toggle */}
            <div>
              <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-2">
                Input Type
              </label>
              <div className="inline-flex rounded-lg border border-zinc-300 dark:border-zinc-600 overflow-hidden">
                <button
                  onClick={() => setInputMode("single")}
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    inputMode === "single"
                      ? "bg-blue-600 text-white"
                      : "bg-white dark:bg-zinc-700 text-zinc-700 dark:text-zinc-200"
                  }`}
                >
                  Single Brand (MPN per line)
                </button>
                <button
                  onClick={() => setInputMode("two-column")}
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    inputMode === "two-column"
                      ? "bg-blue-600 text-white"
                      : "bg-white dark:bg-zinc-700 text-zinc-700 dark:text-zinc-200"
                  }`}
                >
                  Two Columns (MPN + Brand)
                </button>
                <button
                  onClick={() => setInputMode("excel")}
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    inputMode === "excel"
                      ? "bg-blue-600 text-white"
                      : "bg-white dark:bg-zinc-700 text-zinc-700 dark:text-zinc-200"
                  }`}
                >
                  Excel / CSV Upload
                </button>
                <button
                  onClick={() => setInputMode("findchips-only")}
                  className={`px-4 py-2 text-sm font-medium transition-colors ${
                    inputMode === "findchips-only"
                      ? "bg-blue-600 text-white"
                      : "bg-white dark:bg-zinc-700 text-zinc-700 dark:text-zinc-200"
                  }`}
                >
                  FindChips
                </button>
              </div>
            </div>

            {/* Brand Selector */}
            {inputMode === "single" && (
              <div>
                <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-2">
                  Brand
                </label>
                <select
                  value={brand}
                  onChange={(e) => setBrand(e.target.value)}
                  className="w-full px-4 py-2 border border-zinc-300 dark:border-zinc-600 rounded-lg bg-white dark:bg-zinc-700 text-zinc-900 dark:text-zinc-100 focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="ti">TI</option>
                  <option value="yageo">Yageo</option>
                  <option value="vishay">Vishay</option>
                  <option value="murata">Murata</option>
                  <option value="tdk">TDK</option>
                  <option value="walsin">Walsin</option>
                  <option value="koa">KOA</option>
                  <option value="panasonic">Panasonic</option>
                  <option value="bourns">Bourns</option>
                  <option value="stackpole">Stackpole</option>
                  <option value="uniohm">UniOhm</option>
                  <option value="kemet">Kemet</option>
                  <option value="onsemi">Onsemi</option>
                  <option value="samsung">Samsung</option>
                </select>

                {/* Brand-specific supported series notes */}
                {brand === "ti" && <TiSeriesInfo />}
                {brand === "samsung" && <SamsungSeriesInfo />}
              </div>
            )}

            {/* MPN Input */}
            <div>
              <label className="block text-sm font-medium text-zinc-700 dark:text-zinc-300 mb-2">
                {inputMode === "single"
                  ? "Enter MPN(s) - One per line"
                  : inputMode === "two-column"
                    ? "Paste two columns (MPN<TAB>Brand)"
                    : inputMode === "findchips-only"
                      ? "Findchips input (MPN required, Brand optional)"
                      : "Upload a spreadsheet with MPN and Brand columns"}
              </label>
              <div className="space-y-2">
                {inputMode === "single" ? (
                  <textarea
                    value={mpnInput}
                    onChange={(e) => setMpnInput(e.target.value)}
                    placeholder={
                      "e.g., RC0603FR-0710KL\nCC0603KRX5R7BB475\nRT0603DRD07127RL"
                    }
                    rows={5}
                    className="w-full px-4 py-2 border border-zinc-300 dark:border-zinc-600 rounded-lg bg-white dark:bg-zinc-700 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:ring-2 focus:ring-blue-500 focus:border-transparent font-mono text-sm"
                  />
                ) : inputMode === "two-column" ||
                  inputMode === "findchips-only" ? (
                  <div className="max-w-4xl mx-auto space-y-2">
                    <div className="flex items-center justify-between gap-3 pb-1">
                      <button
                        onClick={handleSearch}
                        disabled={loading || findchipsAlternatesLoading}
                        className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-zinc-400 transition-colors font-medium text-sm"
                      >
                        {loading || findchipsAlternatesLoading
                          ? "Processing..."
                          : inputMode === "findchips-only"
                            ? "Fetch Findchips Alternates"
                            : "Generate Substitutions"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setShowColumnEditors((prev) => !prev)}
                        className="inline-flex items-center gap-2 px-3 py-2 rounded-lg border border-zinc-300 dark:border-zinc-600 hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors text-sm font-medium text-zinc-700 dark:text-zinc-200"
                        aria-label={
                          showColumnEditors
                            ? "Collapse columns"
                            : "Expand columns"
                        }
                      >
                        <span>{showColumnEditors ? "Collapse" : "Expand"}</span>
                        <svg
                          className={`w-4 h-4 transition-transform ${showColumnEditors ? "rotate-180" : ""}`}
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
                    </div>
                    <>
                      <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3">
                        <div className="text-sm font-semibold text-zinc-700 dark:text-zinc-200 text-center">
                          {columnOrder === "mpn-brand" ? "MPN" : "Brand"}
                        </div>
                        <button
                          type="button"
                          onClick={() =>
                            setColumnOrder((prev) =>
                              prev === "mpn-brand" ? "brand-mpn" : "mpn-brand",
                            )
                          }
                          className="p-2 rounded-full border border-zinc-300 dark:border-zinc-600 hover:bg-zinc-100 dark:hover:bg-zinc-700 transition-colors"
                          aria-label="Swap columns"
                          title="Swap columns"
                        >
                          <svg
                            className="w-5 h-5 text-zinc-600 dark:text-zinc-300"
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24"
                          >
                            <path
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              strokeWidth={2}
                              d="M7 7h10m0 0l-3-3m3 3l-3 3M17 17H7m0 0l3 3m-3-3l3-3"
                            />
                          </svg>
                        </button>
                        <div className="text-sm font-semibold text-zinc-700 dark:text-zinc-200 text-center">
                          {columnOrder === "mpn-brand"
                            ? inputMode === "findchips-only"
                              ? "Brand (Optional)"
                              : "Brand"
                            : "MPN"}
                        </div>
                      </div>
                      <div className="grid grid-cols-[1fr_auto_1fr] gap-3">
                        {columnOrder === "mpn-brand" ? (
                          <>
                            <LinedTextarea
                              value={mpnColumnInput}
                              onChange={setMpnColumnInput}
                              placeholder="MPN column"
                              rows={columnEditorRows}
                              onPaste={(e) => {
                                const text = e.clipboardData.getData("text");
                                if (!text.includes("\t")) return;
                                e.preventDefault();
                                const lines = text
                                  .split(/\r?\n/)
                                  .filter(Boolean);
                                const mpns: string[] = [];
                                const brands: string[] = [];
                                lines.forEach((line) => {
                                  const [mpn, brandValue] = line.split("\t");
                                  mpns.push((mpn || "").trim());
                                  brands.push((brandValue || "").trim());
                                });
                                setMpnColumnInput(mpns.join("\n"));
                                setBrandColumnInput(brands.join("\n"));
                              }}
                            />
                            <div className="w-10" aria-hidden="true" />
                            <LinedTextarea
                              value={brandColumnInput}
                              onChange={setBrandColumnInput}
                              placeholder="Brand column"
                              rows={columnEditorRows}
                              onPaste={(e) => {
                                const text = e.clipboardData.getData("text");
                                if (!text.includes("\t")) return;
                                e.preventDefault();
                                const lines = text
                                  .split(/\r?\n/)
                                  .filter(Boolean);
                                const mpns: string[] = [];
                                const brands: string[] = [];
                                lines.forEach((line) => {
                                  const [mpn, brandValue] = line.split("\t");
                                  mpns.push((mpn || "").trim());
                                  brands.push((brandValue || "").trim());
                                });
                                setMpnColumnInput(mpns.join("\n"));
                                setBrandColumnInput(brands.join("\n"));
                              }}
                            />
                          </>
                        ) : (
                          <>
                            <LinedTextarea
                              value={brandColumnInput}
                              onChange={setBrandColumnInput}
                              placeholder="Brand column"
                              rows={columnEditorRows}
                              onPaste={(e) => {
                                const text = e.clipboardData.getData("text");
                                if (!text.includes("\t")) return;
                                e.preventDefault();
                                const lines = text
                                  .split(/\r?\n/)
                                  .filter(Boolean);
                                const mpns: string[] = [];
                                const brands: string[] = [];
                                lines.forEach((line) => {
                                  const [mpn, brandValue] = line.split("\t");
                                  brands.push((mpn || "").trim());
                                  mpns.push((brandValue || "").trim());
                                });
                                setMpnColumnInput(mpns.join("\n"));
                                setBrandColumnInput(brands.join("\n"));
                              }}
                            />
                            <div className="w-10" aria-hidden="true" />
                            <LinedTextarea
                              value={mpnColumnInput}
                              onChange={setMpnColumnInput}
                              placeholder="MPN column"
                              rows={columnEditorRows}
                              onPaste={(e) => {
                                const text = e.clipboardData.getData("text");
                                if (!text.includes("\t")) return;
                                e.preventDefault();
                                const lines = text
                                  .split(/\r?\n/)
                                  .filter(Boolean);
                                const mpns: string[] = [];
                                const brands: string[] = [];
                                lines.forEach((line) => {
                                  const [mpn, brandValue] = line.split("\t");
                                  brands.push((mpn || "").trim());
                                  mpns.push((brandValue || "").trim());
                                });
                                setMpnColumnInput(mpns.join("\n"));
                                setBrandColumnInput(brands.join("\n"));
                              }}
                            />
                          </>
                        )}
                      </div>
                    </>
                  </div>
                ) : (
                  /* Excel Upload mode */
                  <div className="space-y-3">
                    {excelRows !== null ? (
                      <div className="flex items-center gap-3 px-4 py-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg text-sm">
                        <svg
                          className="w-5 h-5 text-green-600 dark:text-green-400 shrink-0"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                          aria-hidden="true"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                          />
                        </svg>
                        <span className="font-medium text-green-700 dark:text-green-400 truncate min-w-0">
                          {excelFileName}
                        </span>
                        <span className="text-green-600 dark:text-green-500 whitespace-nowrap">
                          &mdash;&nbsp;{excelRows.length} row
                          {excelRows.length !== 1 ? "s" : ""} ready
                        </span>
                        <button
                          type="button"
                          onClick={clearExcelUpload}
                          className="ml-auto shrink-0 p-1 text-zinc-400 hover:text-red-500 transition-colors rounded"
                          aria-label="Clear uploaded file"
                        >
                          <svg
                            className="w-4 h-4"
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24"
                            aria-hidden="true"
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
                    ) : (
                      <ExcelUpload
                        onRows={handleExcelRows}
                        onError={handleExcelError}
                        disabled={loading}
                      />
                    )}
                  </div>
                )}
                <div className="flex gap-2">
                  {inputMode !== "two-column" &&
                    inputMode !== "findchips-only" && (
                      <button
                        onClick={handleSearch}
                        disabled={loading || findchipsAlternatesLoading}
                        className="flex-1 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-zinc-400 transition-colors font-medium"
                      >
                        {loading || findchipsAlternatesLoading
                          ? "Processing..."
                          : "Generate Substitutions"}
                      </button>
                    )}
                  {inputMode === "single" && (
                    <button
                      onClick={handleExportToExcel}
                      disabled={loading}
                      className="flex-1 px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-zinc-400 transition-colors font-medium flex items-center justify-center gap-2"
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
                          d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                        />
                      </svg>
                      {loading ? "Exporting..." : "Export to Excel"}
                    </button>
                  )}
                </div>
                {(loading || loadingProgress > 0) && (
                  <div className="mt-3">
                    <div
                      className="h-2 w-full overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-700"
                      role="progressbar"
                      aria-valuenow={loadingProgress}
                      aria-valuemin={0}
                      aria-valuemax={100}
                    >
                      <div
                        className="h-full rounded-full bg-linear-to-r from-blue-600 via-sky-500 to-purple-600 transition-[width] duration-500 ease-out"
                        style={{ width: `${loadingProgress}%` }}
                      />
                    </div>
                    <div className="mt-2 flex items-center justify-between text-xs text-zinc-500 dark:text-zinc-400">
                      <span>
                        {loadingAction === "export"
                          ? "Preparing export..."
                          : "Generating substitutions..."}
                      </span>
                      <span>{loadingProgress}%</span>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Error Message */}
            {error && (
              <div className="mt-4 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg">
                <p className="text-sm text-red-600 dark:text-red-400">
                  {error}
                </p>
              </div>
            )}

            {/* Results */}
            {(batchResults.length > 0 ||
              (inputMode === "findchips-only" &&
                (findchipsAlternatesLoading ||
                  showFindchipsAlternatesTable ||
                  Boolean(findchipsAlternatesError)))) && (
              <div className="mt-8">
                <div className="mb-4 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <h2 className="text-xl font-semibold text-zinc-900 dark:text-zinc-50">
                      {inputMode === "findchips-only"
                        ? "Findchips Alternates"
                        : `Results (${tableData.length} substitution${tableData.length > 1 ? "s" : ""} from ${batchResults.length} MPN${batchResults.length > 1 ? "s" : ""})`}
                    </h2>
                    {inputMode !== "findchips-only" ? (
                      <button
                        onClick={handleScrollToAlternates}
                        className="px-3 py-1.5 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-colors font-medium text-sm inline-flex items-center gap-1.5"
                      >
                        <svg
                          className="w-4 h-4"
                          fill="none"
                          stroke="currentColor"
                          viewBox="0 0 24 24"
                          aria-hidden="true"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M13.828 10.172a4 4 0 010 5.656l-3 3a4 4 0 01-5.656-5.656l1.5-1.5M10.172 13.828a4 4 0 010-5.656l3-3a4 4 0 115.656 5.656l-1.5 1.5"
                          />
                        </svg>
                        FC Alternates
                      </button>
                    ) : null}
                  </div>
                  {inputMode !== "findchips-only" ? (
                    <div className="flex gap-2">
                      <button
                        onClick={handleCopyTableToClipboard}
                        className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium flex items-center gap-2"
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
                            d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                          />
                        </svg>
                        Copy Table
                      </button>
                      <button
                        onClick={handleExportGridToCsv}
                        className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors font-medium flex items-center gap-2"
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
                            d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                          />
                        </svg>
                        Export to CSV
                      </button>
                    </div>
                  ) : null}
                </div>
                {inputMode !== "findchips-only" ? (
                  <div style={{ height: 650, width: "100%" }}>
                    <AgGridReact
                      ref={gridRef}
                      theme={themeQuartz}
                      rowData={tableData}
                      columnDefs={columnDefs}
                      pagination={true}
                      paginationPageSize={20}
                      paginationPageSizeSelector={[10, 20, 50, 100]}
                      defaultColDef={{
                        resizable: true,
                        sortable: true,
                        filter: true,
                      }}
                      animateRows={true}
                      rowSelection="multiple"
                      enableCellTextSelection={true}
                      domLayout="normal"
                    />
                  </div>
                ) : null}

                <div ref={alternatesSectionRef} className="mt-10">
                  <div className="mb-4 flex items-center justify-between">
                    <h3 className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">
                      Findchips Alternates ({findchipsAlternatesRows.length} row
                      {findchipsAlternatesRows.length !== 1 ? "s" : ""})
                    </h3>
                    <button
                      onClick={handleExportAlternatesToCsv}
                      disabled={
                        !showFindchipsAlternatesTable ||
                        !findchipsAlternatesRows.length
                      }
                      className="px-4 py-2 bg-emerald-600 text-white rounded-lg hover:bg-emerald-700 disabled:bg-zinc-400 transition-colors font-medium flex items-center gap-2"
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
                          d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                        />
                      </svg>
                      Export Alternates CSV
                    </button>
                  </div>

                  {findchipsAlternatesError && (
                    <div className="mb-4 p-3 bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg text-sm text-amber-700 dark:text-amber-300">
                      {findchipsAlternatesError}
                    </div>
                  )}

                  {findchipsAlternatesLoading ? (
                    <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
                      <div className="mb-2 flex items-center justify-between font-medium">
                        <span>
                          Fetching Findchips alternates for input MPNs...
                        </span>
                        <span>{findchipsAlternatesProgress}%</span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-emerald-100">
                        <div
                          className="h-2 rounded-full bg-emerald-600 transition-all duration-300"
                          style={{ width: `${findchipsAlternatesProgress}%` }}
                        />
                      </div>
                    </div>
                  ) : null}

                  {!findchipsAlternatesLoading &&
                  showFindchipsAlternatesTable &&
                  !findchipsAlternatesError &&
                  findchipsAlternatesRows.length === 0 ? (
                    <div className="mb-4 p-3 bg-zinc-100 dark:bg-zinc-700 rounded-lg text-sm text-zinc-600 dark:text-zinc-300">
                      No Findchips alternates returned for the input MPNs.
                    </div>
                  ) : null}

                  {showFindchipsAlternatesTable ? (
                    <div style={{ height: 420, width: "100%" }}>
                      <AgGridReact
                        ref={alternatesGridRef}
                        theme={themeQuartz}
                        rowData={findchipsAlternatesRows}
                        columnDefs={alternatesColumnDefs}
                        pagination={true}
                        paginationPageSize={20}
                        paginationPageSizeSelector={[10, 20, 50, 100]}
                        defaultColDef={{
                          resizable: true,
                          sortable: true,
                          filter: true,
                        }}
                        animateRows={true}
                        enableCellTextSelection={true}
                        domLayout="normal"
                      />
                    </div>
                  ) : null}
                </div>
              </div>
            )}
          </div>
        </div>
      </main>

      {/* Info Modal */}
      <InfoModal
        isOpen={isInfoModalOpen}
        onClose={() => setIsInfoModalOpen(false)}
      />

      {/* Version Info */}
      <VersionInfo />
    </div>
  );
}
