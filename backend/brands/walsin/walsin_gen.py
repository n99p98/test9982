import re
from typing import Dict, List
from brands.common import preprocess_placeholders, detect_series_from_rules, build_normalization_note


# ============================================================
# HELPER: STRIP NON-STRUCTURAL DASHES (WALSIN)
# ============================================================

def strip_non_structural_dashes(part_number: str, series: str) -> str:
    """
    Walsin MPNs are generally continuous without structural dashes.
    Remove any dashes that appear (likely RFQ separators).
    """
    if series in ("WR", "WA"):
        return part_number.replace("-", "")
    return part_number


# ============================================================
# WALSIN SERIES RULE DATABASE
# ============================================================

SERIES_RULES = {

    # ---------------- RESISTORS (Thick-Film Chip) ----------------
    "WR": {
        "family": "resistor",
        "description": "Thick-Film Chip Resistor",
        "size_codes": {
            "02": "0201 (0.6×0.3mm)",
            "03": "01005 (0.4×0.2mm)",
            "04": "0402 (1.0×0.5mm)",
            "05": "0402 (1.0×0.5mm)",
            "06": "0603 (1.6×0.8mm)",
            "08": "0805 (2.0×1.25mm)",
            "10": "0805 (2.0×1.25mm)",
            "12": "1206 (3.2×1.6mm)",
            "21": "2010 (5.0×2.5mm)",
            "25": "2512 (6.4×3.2mm)"
        },
        "tolerance_codes": {
            "F": "±1%",
            "G": "±2%",
            "J": "±5%",
            "K": "±10%",
            "D": "±0.5%",
            "B": "±0.1%"
        },
        "packaging_codes": {
            "T": "Tape & Reel (7\" reel)",
            "L": "Tape & Reel (13\" reel)",
            "F": "Paper Tape",
            "S": "Special packaging"
        },
        "power_rating": {
            "02": "1/20W",
            "03": "1/32W",
            "04": "1/16W",
            "05": "1/16W",
            "06": "1/10W",
            "08": "1/8W",
            "10": "1/8W",
            "12": "1/4W",
            "21": "3/4W",
            "25": "1W"
        },
        "cross_series": {
            "WA": "Automotive grade equivalent",
            "WP": "High-power equivalent"
        }
    },

    # ---------------- RESISTORS (Automotive Grade) ----------------
    "WA": {
        "family": "resistor",
        "description": "Automotive Grade Thick-Film Chip Resistor (AEC-Q200)",
        "size_codes": {
            "02": "0201 (0.6×0.3mm)",
            "03": "01005 (0.4×0.2mm)",
            "04": "0402 (1.0×0.5mm)",
            "05": "0402 (1.0×0.5mm)",
            "06": "0603 (1.6×0.8mm)",
            "08": "0805 (2.0×1.25mm)",
            "10": "0805 (2.0×1.25mm)",
            "12": "1206 (3.2×1.6mm)",
            "21": "2010 (5.0×2.5mm)",
            "25": "2512 (6.4×3.2mm)"
        },
        "tolerance_codes": {
            "F": "±1%",
            "G": "±2%",
            "J": "±5%",
            "K": "±10%",
            "D": "±0.5%",
            "B": "±0.1%"
        },
        "packaging_codes": {
            "T": "Tape & Reel (7\" reel)",
            "L": "Tape & Reel (13\" reel)",
            "F": "Paper Tape",
            "S": "Special packaging"
        },
        "power_rating": {
            "02": "1/20W",
            "03": "1/32W",
            "04": "1/16W",
            "05": "1/16W",
            "06": "1/10W",
            "08": "1/8W",
            "10": "1/8W",
            "12": "1/4W",
            "21": "3/4W",
            "25": "1W"
        },
        "cross_series": {
            "WR": "Standard grade equivalent",
            "WP": "High-power automotive equivalent"
        }
    }
}


# ============================================================
# SERIES DETECTION
# ============================================================

def detect_series(part_number: str) -> str:
    """
    Detect Walsin series from part number.
    Walsin uses 2-character series codes (WR, WA, WP, etc.)
    """
    # 2-character series codes
    if part_number.startswith("WR"):
        return "WR"
    if part_number.startswith("WA"):
        return "WA"
    if part_number.startswith("WP"):
        return "WP"
    if part_number.startswith("CS"):
        return "CS"
    
    return "UNKNOWN"


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_part_number(part_number: str, series: str) -> Dict:
    """
    Normalize Walsin part number by stripping non-structural dashes.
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
    Generate packaging-only substitutions for Walsin parts.
    """
    substitutions = []
    series_info = SERIES_RULES.get(series, {})
    packaging_codes = series_info.get("packaging_codes", {})
    
    if not packaging_codes:
        return []
    
    # WR Series format: WR[size][tolerance][value][packaging]
    # Example: WR06X1000FTL -> WR06X1000F + T + L
    # The packaging code is typically the last 1-2 characters
    
    # Try to detect current packaging code
    current_packaging = None
    base_pn = part_number
    
    # Check for packaging codes at the end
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
    Generate cross-series substitutions (e.g., WR ↔ WA).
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
# MPN VALIDATION
# ============================================================

def validate_mpn(part_number: str, series: str) -> Dict:
    """
    Validate if a Walsin MPN is complete and correctly formatted.
    Returns dict with 'valid' (bool) and 'error' (str) if invalid.
    """
    # WR/WA series format: WR[size:2][X][value:3-4][tolerance:1][packaging:1-2]
    # Example: WA04X103JTL
    if series in ("WR", "WA"):
        # Minimum length: series(2) + size(2) + X(1) + value(3) + tol(1) + pkg(1)
        if len(part_number) < 10:
            return {
                "valid": False,
                "error": "Incomplete MPN: Missing required components (expected format: WA[size][X][value][tolerance][packaging])"
            }

        # X separator must be at position 5 (index 4)
        if part_number[4] != "X":
            return {
                "valid": False,
                "error": "Wrong MPN format: Missing 'X' separator"
            }

        series_info = SERIES_RULES.get(series, {})
        size_code = part_number[2:4]
        if size_code not in series_info.get("size_codes", {}):
            return {
                "valid": False,
                "error": f"Wrong MPN: Invalid size code '{size_code}'"
            }

        # Require a valid resistance value after X (e.g., 103, 1000, 22R0)
        value_section = part_number[5:]
        value_match = re.match(r"^(\d{3,4}|\d{1,3}R\d{1,3})", value_section)
        if not value_match:
            return {
                "valid": False,
                "error": "Incomplete MPN: Missing or incomplete resistance value"
            }

    return {"valid": True}


# ============================================================
# MAIN GENERATION FUNCTION
# ============================================================

def generate_substitutions(part_number: str) -> Dict:
    """
    Generate all substitutions for a Walsin part number.
    """
    # Step 1: Preprocess placeholders
    preprocess_result = preprocess_placeholders(part_number)
    cleaned = preprocess_result["cleaned"]
    preprocess_note = preprocess_result.get("note")
    
    # Step 2: Detect series
    series = detect_series(cleaned)
    
    if series == "UNKNOWN":
        return {
            "series": "UNKNOWN",
            "substitutions": [],
            "note": "Unsupported Walsin series"
        }

    # Step 3: Validate MPN
    validation = validate_mpn(cleaned, series)
    if not validation["valid"]:
        return {
            "series": series,
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": validation["error"]
                }
            ],
            "note": validation["error"]
        }
    
    # Step 4: Normalize
    norm_result = normalize_part_number(cleaned, series)
    normalized = norm_result["normalized"]
    
    # Step 5: Generate substitutions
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
    Decode a Walsin part number into its components.
    Example: WR06X1000FTL
      - WR: Series (Thick-Film Resistor)
      - 06: Size code (0603)
      - X: Separator or internal code
      - 1000: Resistance value code (100 ohms)
      - F: Tolerance (±1%)
      - T: Packaging (Tape & Reel 7")
      - L: Additional packaging info
    """
    series = detect_series(part_number)
    
    if series == "UNKNOWN":
        return {"error": "Unknown series"}
    
    series_info = SERIES_RULES.get(series, {})
    decoded = {"series": series}
    
    # For WR and WA series (same structure)
    if series in ("WR", "WA") and len(part_number) >= 4:
        # Extract size code (positions 2-3)
        size_code = part_number[2:4]
        if size_code in series_info.get("size_codes", {}):
            decoded["size"] = series_info["size_codes"][size_code]
            decoded["power_rating"] = series_info.get("power_rating", {}).get(size_code)
        
        # Try to detect tolerance code
        for tol_code, tol_val in series_info.get("tolerance_codes", {}).items():
            if tol_code in part_number:
                decoded["tolerance"] = tol_val
                break
        
        # Try to detect packaging code
        for pkg_code, pkg_desc in series_info.get("packaging_codes", {}).items():
            if part_number.endswith(pkg_code):
                decoded["packaging"] = pkg_desc
                break
    
    return decoded
