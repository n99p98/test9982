export interface TwoColumnRow {
  mpn: string;
  brand: string;
}

export interface TwoColumnParseResult {
  rows: TwoColumnRow[];
  invalidLines: number[];
}

const splitByBestDelimiter = (line: string): string[] => {
  if (line.includes("\t")) {
    return line.split("\t");
  }

  if (line.includes(",")) {
    return line.split(/,\s*/);
  }

  return line.split(/\s{2,}/);
};

export const parseTwoColumnInput = (raw: string): TwoColumnParseResult => {
  const rows: TwoColumnRow[] = [];
  const invalidLines: number[] = [];

  const lines = raw
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0);

  lines.forEach((line, index) => {
    const parts = splitByBestDelimiter(line).map((part) => part.trim());

    if (parts.length < 2 || !parts[0] || !parts[1]) {
      invalidLines.push(index + 1);
      return;
    }

    rows.push({
      mpn: parts[0],
      brand: parts[1],
    });
  });

  return { rows, invalidLines };
};
