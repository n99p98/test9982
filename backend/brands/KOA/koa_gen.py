import re
from typing import Dict, List
from brands.common import preprocess_placeholders, detect_series_from_rules, build_normalization_note


# ============================================================
# HELPER: STRIP NON-STRUCTURAL DASHES (KOA)
# ============================================================

def strip_non_structural_dashes(part_number: str, series: str) -> str:
    """
    KOA MPNs are continuous without structural dashes.
    Remove any dashes that appear (likely RFQ separators).
    """
    if series in ("RK73", "RN73"):
        return part_number.replace("-", "")
    return part_number


# ============================================================
# KOA SERIES RULE DATABASE
# ============================================================

SERIES_RULES = {

    # ---------------- RESISTORS (Thick-Film Chip) ----------------
    "RK73": {
        "family": "resistor",
        "description": "Thick-Film Chip Resistor",
        "size_codes": {
            "B": "0402 (1.0×0.5mm)",
            "G": "0603 (1.6×0.8mm)",
            "H": "1206 (3.2×1.6mm)",
            "J": "0805 (2.0×1.25mm)",
            "Z": "01005 (0.4×0.2mm)",
            "W": "0201 (0.6×0.3mm)",
            "E": "1210 (3.2×2.5mm)",
            "V": "2010 (5.0×2.5mm)",
            "Y": "2512 (6.4×3.2mm)"
        },
        "tolerance_power_codes": {
            "1A": "±5%, 1/16W",
            "1J": "±5%, 1/10W",
            "2A": "±5%, 1/8W",
            "2B": "±0.1%, 1/8W",
            "2E": "±0.5%, 1/8W",
            "2F": "±1%, 1/8W",
            "2J": "±5%, 1/4W",
            "3A": "±5%, 1/4W",
            "3E": "±0.5%, 1/4W",
            "3F": "±1%, 1/4W",
            "3J": "±5%, 1/2W",
            "4A": "±5%, 1/2W",
            "4F": "±1%, 1/2W",
            "4J": "±5%, 3/4W",
            "5A": "±5%, 3/4W",
            "5F": "±1%, 3/4W",
            "6A": "±5%, 1W",
            "6F": "±1%, 1W"
        },
        "tcr_codes": {
            "TTD": "±100ppm/°C",
            "TTE": "±200ppm/°C",
            "JTD": "±200ppm/°C (Anti-Sulfur)",
            "ATD": "±100ppm/°C (Anti-Sulfur)",
            "ATE": "±200ppm/°C (Anti-Sulfur)",
            "CTD": "±100ppm/°C (Moisture Resistant)",
            "CTE": "±200ppm/°C (Moisture Resistant)"
        },
        "packaging_codes": {
            "F": "Tape & Reel (7\" reel)",
            "D": "Tape & Reel (13\" reel)",
            "G": "Tape & Reel (special)",
            "Z": "Bulk packaging"
        },
        "cross_series": {
            "RN73": "Thin-film precision equivalent",
            "RK73B": "Automotive grade equivalent"
        }
    },

    # ---------------- RESISTORS (Thin-Film Precision) ----------------
    "RN73": {
        "family": "resistor",
        "description": "Thin-Film Precision Chip Resistor",
        "size_codes": {
            "B": "0402 (1.0×0.5mm)",
            "G": "0603 (1.6×0.8mm)",
            "H": "1206 (3.2×1.6mm)",
            "J": "0805 (2.0×1.25mm)",
            "W": "0201 (0.6×0.3mm)",
            "E": "1210 (3.2×2.5mm)",
            "V": "2010 (5.0×2.5mm)",
            "Y": "2512 (6.4×3.2mm)"
        },
        "tolerance_power_codes": {
            "1B": "±0.1%, 1/16W",
            "1D": "±0.5%, 1/16W",
            "1F": "±1%, 1/16W",
            "1J": "±5%, 1/10W",
            "2B": "±0.1%, 1/8W",
            "2D": "±0.5%, 1/8W",
            "2E": "±0.5%, 1/8W",
            "2F": "±1%, 1/8W",
            "2J": "±5%, 1/4W",
            "3B": "±0.1%, 1/4W",
            "3D": "±0.5%, 1/4W",
            "3F": "±1%, 1/4W",
            "3J": "±5%, 1/2W",
            "4F": "±1%, 1/2W",
            "4J": "±5%, 3/4W",
            "5F": "±1%, 3/4W",
            "6F": "±1%, 1W"
        },
        "tcr_codes": {
            "BTD": "±25ppm/°C",
            "CTD": "±50ppm/°C",
            "DTD": "±100ppm/°C",
            "FTD": "±100ppm/°C (Moisture Resistant)",
            "GTD": "±50ppm/°C (Anti-Sulfur)"
        },
        "packaging_codes": {
            "F": "Tape & Reel (7\" reel)",
            "D": "Tape & Reel (13\" reel)",
            "G": "Tape & Reel (special)",
            "Z": "Bulk packaging"
        },
        "cross_series": {
            "RK73": "Thick-film equivalent",
            "RN73B": "Automotive grade equivalent"
        }
    }
}


# ============================================================
# SERIES DETECTION
# ============================================================

def detect_series(part_number: str) -> str:
    """
    Detect KOA series from part number.
    KOA uses 4-character series codes (RK73, RN73, SR73, etc.)
    """
    # 4-character series codes
    if part_number.startswith("RK73"):
        return "RK73"
    if part_number.startswith("RN73"):
        return "RN73"
    if part_number.startswith("SR73"):
        return "SR73"
    
    return "UNKNOWN"


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_part_number(part_number: str, series: str) -> Dict:
    """
    Normalize KOA part number by stripping non-structural dashes.
    """
    cleaned = strip_non_structural_dashes(part_number, series)
    
    if cleaned == part_number:
        return {
            "normalized": cleaned,
            "status": "UNCHANGED",
            "note": None
        }
    
    return {
        "normalized": cleaned,
        "status": "NORMALIZED",
        "note": f"Non-structural dashes removed: {part_number} → {cleaned}"
    }


# ============================================================
# PACKAGING SUBSTITUTIONS
# ============================================================

def generate_packaging_substitutions(part_number: str, series: str) -> List[Dict]:
    """
    Generate packaging-only substitutions for KOA parts.
    """
    substitutions = []
    series_info = SERIES_RULES.get(series, {})
    packaging_codes = series_info.get("packaging_codes", {})
    
    if not packaging_codes:
        return []
    
    # KOA format: RK73H2ATTD1000F
    # Packaging code is the last character
    
    # Try to detect current packaging code
    current_packaging = None
    base_pn = part_number
    
    # Check for packaging codes at the end (single character)
    for code in packaging_codes.keys():
        if part_number.endswith(code):
            current_packaging = code
            base_pn = part_number[:-len(code)]
            break
    
    if not current_packaging:
        return []
    
    # Generate alternatives
    for code, desc in packaging_codes.items():
        if code != current_packaging:
            alt_pn = base_pn + code
            substitutions.append({
                "part_number": alt_pn,
                "type": "packaging",
                "details": f"Alternative packaging: {desc}"
            })
    
    return substitutions


# ============================================================
# CROSS-SERIES SUBSTITUTIONS
# ============================================================

def generate_cross_series_substitutions(part_number: str, series: str) -> List[Dict]:
    """
    Generate cross-series substitutions (e.g., RK73 ↔ RN73).
    """
    substitutions = []
    series_info = SERIES_RULES.get(series, {})
    cross_series = series_info.get("cross_series", {})
    
    if not cross_series:
        return []
    
    for alt_series, desc in cross_series.items():
        # Simple series prefix replacement
        if part_number.startswith(series):
            alt_pn = alt_series + part_number[len(series):]
            substitutions.append({
                "part_number": alt_pn,
                "type": "cross_series",
                "details": f"{desc} (series: {alt_series})"
            })
    
    return substitutions


# ============================================================
# MAIN GENERATION FUNCTION
# ============================================================

def generate_substitutions(part_number: str) -> Dict:
    """
    Generate all substitutions for a KOA part number.
    """
    # Step 1: Preprocess placeholders
    preprocess_result = preprocess_placeholders(part_number)
    cleaned = preprocess_result["cleaned"]
    
    # Step 2: Detect series
    series = detect_series(cleaned)
    
    if series == "UNKNOWN":
        return {
            "series": "UNKNOWN",
            "substitutions": [],
            "note": "Unsupported KOA series"
        }
    
    # Step 3: Normalize
    norm_result = normalize_part_number(cleaned, series)
    normalized = norm_result["normalized"]
    
    # Step 4: Generate substitutions
    packaging_subs = generate_packaging_substitutions(normalized, series)
    cross_series_subs = generate_cross_series_substitutions(normalized, series)
    
    all_subs = packaging_subs + cross_series_subs
    
    # Build final note
    final_note = build_normalization_note(preprocess_result, norm_result)
    
    result = {
        "series": series,
        "substitutions": all_subs
    }
    
    if final_note:
        result["note"] = final_note
    
    return result


# ============================================================
# UTILITY: DECODE PART NUMBER
# ============================================================

def decode_part_number(part_number: str) -> Dict:
    """
    Decode a KOA part number into its components.
    Example: RK73H2ATTD1000F
      - RK73: Series (Thick-Film Resistor)
      - H: Size code (1206)
      - 2A: Tolerance/Power (±5%, 1/8W)
      - TTD: Temperature coefficient (±100ppm/°C)
      - 1000: Resistance value code (100 ohms)
      - F: Packaging (Tape & Reel 7")
    """
    series = detect_series(part_number)
    
    if series == "UNKNOWN":
        return {"error": "Unknown series"}
    
    series_info = SERIES_RULES.get(series, {})
    decoded = {"series": series}
    
    # For RK73 and RN73 series (same structure)
    if series in ("RK73", "RN73") and len(part_number) >= 5:
        # Extract size code (position 4, after series prefix)
        size_code = part_number[4:5]
        if size_code in series_info.get("size_codes", {}):
            decoded["size"] = series_info["size_codes"][size_code]
        
        # Extract tolerance/power code (positions 5-6)
        if len(part_number) >= 7:
            tol_power_code = part_number[5:7]
            if tol_power_code in series_info.get("tolerance_power_codes", {}):
                decoded["tolerance_power"] = series_info["tolerance_power_codes"][tol_power_code]
        
        # Try to detect TCR code (typically 3 characters after tolerance/power)
        if len(part_number) >= 10:
            tcr_code = part_number[7:10]
            if tcr_code in series_info.get("tcr_codes", {}):
                decoded["temperature_coefficient"] = series_info["tcr_codes"][tcr_code]
        
        # Try to detect packaging code (last character)
        for pkg_code, pkg_desc in series_info.get("packaging_codes", {}).items():
            if part_number.endswith(pkg_code):
                decoded["packaging"] = pkg_desc
                break
    
    return decoded
