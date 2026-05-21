/**
 * excelParser.ts
 *
 * Parses Excel (.xlsx / .xls) and CSV files into TwoColumnRow[].
 * Column detection is header-name based and case-insensitive.
 * Required headers: "MPN" (or aliases) and "Brand" (or aliases).
 */

import * as XLSX from "xlsx";
import type { TwoColumnRow } from "./substitutionInput";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface ExcelParseResult {
  rows: TwoColumnRow[];
  /** Number of valid rows parsed. */
  rowCount: number;
  /** Rows skipped because one of the two required columns was empty. */
  skippedCount: number;
  /** Present when parsing failed entirely. */
  error?: string;
}

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------

export const ACCEPTED_EXTENSIONS = [".xlsx", ".xls", ".csv"] as const;

/** MIME types browsers typically report for supported file formats. */
const ACCEPTED_MIME_TYPES = new Set([
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "application/vnd.ms-excel",
  "text/csv",
  "text/plain", // some systems report .csv as text/plain
]);

/** Aliases for the MPN column header (lower-cased). */
const MPN_ALIASES = ["mpn", "part number", "part_number", "partnumber", "pn"];

/** Aliases for the Brand column header (lower-cased). */
const BRAND_ALIASES = ["brand", "manufacturer", "make", "mfr", "mfg"];

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/**
 * Returns true if the browser accepts this file as a supported type.
 * Checks both MIME type and file extension because browsers don't always
 * report the correct MIME type for .xls files.
 */
export const isAcceptedFile = (file: File): boolean => {
  const ext = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
  return (
    ACCEPTED_MIME_TYPES.has(file.type) ||
    (ACCEPTED_EXTENSIONS as readonly string[]).includes(ext)
  );
};

/**
 * Finds the first index in `headers` that matches any of the provided aliases.
 * Returns -1 if not found.
 */
const findColumnIndex = (headers: string[], aliases: string[]): number => {
  const aliasSet = new Set(aliases);
  return headers.findIndex((h) => aliasSet.has(h.trim().toLowerCase()));
};

// ---------------------------------------------------------------------------
// Core parser
// ---------------------------------------------------------------------------

/**
 * Parses an Excel or CSV File object into a list of TwoColumnRow.
 *
 * - Reads the first sheet only.
 * - Detects MPN and Brand columns by header name (first row).
 * - Skips entirely empty rows silently.
 * - Counts rows where only one of the two columns is filled (skippedCount).
 */
export const parseExcelFile = (file: File): Promise<ExcelParseResult> => {
  return new Promise((resolve) => {
    const reader = new FileReader();

    reader.onerror = () => {
      resolve({
        rows: [],
        rowCount: 0,
        skippedCount: 0,
        error: "Could not read the file. Please try again.",
      });
    };

    reader.onload = (event) => {
      try {
        const data = event.target?.result;

        if (!data) {
          resolve({
            rows: [],
            rowCount: 0,
            skippedCount: 0,
            error: "The file appears to be empty.",
          });
          return;
        }

        const workbook = XLSX.read(data, { type: "binary" });

        if (!workbook.SheetNames.length) {
          resolve({
            rows: [],
            rowCount: 0,
            skippedCount: 0,
            error: "No sheets found in the file.",
          });
          return;
        }

        const sheet = workbook.Sheets[workbook.SheetNames[0]];

        // Use header:1 to get a raw array-of-arrays (no automatic key mapping).
        // defval:"" ensures missing cells come back as empty strings.
        const rawRows = XLSX.utils.sheet_to_json<string[]>(sheet, {
          header: 1,
          defval: "",
        });

        if (rawRows.length < 2) {
          resolve({
            rows: [],
            rowCount: 0,
            skippedCount: 0,
            error: "The file has no data rows (only a header was found).",
          });
          return;
        }

        const headerRow = rawRows[0].map((cell) => String(cell));
        const mpnIdx = findColumnIndex(headerRow, MPN_ALIASES);
        const brandIdx = findColumnIndex(headerRow, BRAND_ALIASES);

        if (mpnIdx === -1) {
          resolve({
            rows: [],
            rowCount: 0,
            skippedCount: 0,
            error:
              'Could not find an "MPN" column. ' +
              `Accepted header names: ${MPN_ALIASES.join(", ")}.`,
          });
          return;
        }

        if (brandIdx === -1) {
          resolve({
            rows: [],
            rowCount: 0,
            skippedCount: 0,
            error:
              'Could not find a "Brand" column. ' +
              `Accepted header names: ${BRAND_ALIASES.join(", ")}.`,
          });
          return;
        }

        const rows: TwoColumnRow[] = [];
        let skippedCount = 0;

        for (const row of rawRows.slice(1)) {
          const mpn = String(row[mpnIdx] ?? "").trim();
          const brand = String(row[brandIdx] ?? "").trim();

          if (!mpn && !brand) continue; // fully empty row — skip silently
          if (!mpn || !brand) {
            skippedCount++;
            continue; // partial row — count but skip
          }

          rows.push({ mpn, brand });
        }

        if (rows.length === 0) {
          resolve({
            rows: [],
            rowCount: 0,
            skippedCount,
            error:
              "No valid rows found after parsing. " +
              "Ensure the MPN and Brand columns both have data.",
          });
          return;
        }

        resolve({ rows, rowCount: rows.length, skippedCount });
      } catch (err) {
        resolve({
          rows: [],
          rowCount: 0,
          skippedCount: 0,
          error: `Failed to parse file: ${err instanceof Error ? err.message : "Unknown error"}.`,
        });
      }
    };

    reader.readAsBinaryString(file);
  });
};
