export interface FindchipsAlternateItem {
  alternate_mpn: string;
  alternate_manufacturer?: string;
  source_manufacturer?: string;
  description: string;
  source_description?: string;
  type: string;
  original_product_link: string;
  compare_url?: string;
}

export interface FindchipsAlternatesResultItem {
  mpn: string;
  alternates: FindchipsAlternateItem[];
  original_product_link?: string;
  error?: string | null;
}

export interface FindchipsAlternatesBatchResponse {
  total: number;
  results: Record<string, FindchipsAlternatesResultItem>;
}

export interface FindchipsAlternatesTableRow {
  inputMPN: string;
  alternateMPN: string;
  alternateManufacturer: string;
  originalManufacturer: string;
  alternateDescription: string;
  originalDescription: string;
  productLink: string;
  compareLink: string;
}

export interface FindchipsAlternatesInputItem {
  mpn: string;
  brand?: string;
}

const normalizeInputItems = (
  items: FindchipsAlternatesInputItem[],
): FindchipsAlternatesInputItem[] => {
  const seen = new Set<string>();
  const normalized: FindchipsAlternatesInputItem[] = [];

  items.forEach((item) => {
    const mpn = (item?.mpn || "").trim();
    const brand = (item?.brand || "").trim();
    const dedupeKey = mpn.toLowerCase();

    if (!mpn || seen.has(dedupeKey)) {
      return;
    }

    seen.add(dedupeKey);
    normalized.push({ mpn, brand });
  });

  return normalized;
};

export const fetchFindchipsAlternates = async (
  backendBaseUrl: string,
  items: FindchipsAlternatesInputItem[],
): Promise<FindchipsAlternatesBatchResponse> => {
  const uniqueItems = normalizeInputItems(items);
  if (!uniqueItems.length) {
    return { total: 0, results: {} };
  }

  const response = await fetch(
    `${backendBaseUrl}/api/findchips/alternates/batch`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items: uniqueItems }),
    },
  );

  if (!response.ok) {
    const text = await response.text().catch(() => "");
    throw new Error(
      `Findchips alternates error (${response.status})${text ? `: ${text}` : ""}`,
    );
  }

  return (await response.json()) as FindchipsAlternatesBatchResponse;
};

export const toFindchipsAlternatesTableRows = (
  payload: FindchipsAlternatesBatchResponse,
): FindchipsAlternatesTableRow[] => {
  const rows: FindchipsAlternatesTableRow[] = [];

  Object.values(payload.results || {}).forEach((entry) => {
    const inputMpn = entry?.mpn || "";
    const alternates = Array.isArray(entry?.alternates) ? entry.alternates : [];
    const fallbackOriginalProductLink = entry?.original_product_link || "";

    if (!alternates.length) {
      rows.push({
        inputMPN: inputMpn,
        alternateMPN: "-",
        alternateManufacturer: "-",
        originalManufacturer: "-",
        alternateDescription: entry?.error || "No alternates found",
        originalDescription: "-",
        productLink: fallbackOriginalProductLink,
        compareLink: "",
      });
      return;
    }

    alternates.forEach((alt) => {
      rows.push({
        inputMPN: inputMpn,
        alternateMPN: alt.alternate_mpn || "-",
        alternateManufacturer: alt.alternate_manufacturer || "-",
        originalManufacturer: alt.source_manufacturer || "-",
        alternateDescription: alt.description || "",
        originalDescription: alt.source_description || "",
        productLink: alt.original_product_link || "",
        compareLink: alt.compare_url || "",
      });
    });
  });

  return rows;
};
