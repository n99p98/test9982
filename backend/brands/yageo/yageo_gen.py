# ============================================================
# HELPER: STRIP NON-STRUCTURAL DASHES FOR AF / AT / 9C
# ============================================================
from typing import List, Dict
import re
from brands.common import preprocess_placeholders, detect_series_from_rules, build_normalization_note

# ============================================================
# HELPER: PARSE YC324 CONVEX RESISTOR ARRAY
# ============================================================

def parse_yc324_part_number(part_number: str) -> Dict:
    """
    Parse Yageo YC324 Convex Resistor Array part number.

    Format: YC324-JK-0710KL
    - Series: YC324
    - Tolerance: J (±5%) or F (±1%)
    - Packaging: K (plastic) or R (paper)
    - Dash: -
    - Reel: 07 or 13
    - Value: e.g., 10K (value code)
    - Suffix: L (Lead-free/RoHS) or empty

    Returns dict with parsed components or None if invalid.
    """
    pattern = r"^(YC324)-([JF])([KR])-(\d{2})([0-9]+[RKM][0-9]*)([A-Z]?)$"
    match = re.match(pattern, part_number)
    if not match:
        return None

    series, tolerance, packaging, reel, value, suffix = match.groups()
    rules = SERIES_RULES[series]

    return {
        "series": series,
        "tolerance": tolerance,
        "tolerance_desc": rules["tolerance_codes"].get(tolerance, f"Tolerance {tolerance}"),
        "packaging": packaging,
        "packaging_desc": rules["packaging_letters"].get(packaging, f"Packaging {packaging}"),
        "reel": reel,
        "reel_desc": rules["reel_codes"].get(reel, f"Reel {reel}"),
        "value": value,
        "suffix": suffix,
        "is_lead_free": suffix == "L",
    }

# ============================================================
# HELPER: STRIP NON-STRUCTURAL DASHES FOR AF / AT / 9C
# ============================================================

def strip_non_structural_dashes(part_number: str, series: str) -> str:
    if series in ("AF", "AT", "9C"):
        # These series can use either:
        # 1. RC-style format: AF0805FR-07240RL (structural dash before reel code)
        # 2. Simple format: AF0603F1001T or AF0603F1001T-TR (no structural dash, optional -TR)
        
        # Preserve -TR suffix
        has_tr = part_number.endswith("-TR")
        base = part_number[:-3] if has_tr else part_number
        
        # Remove all dashes first
        cleaned = base.replace('-', '')
        
        # Check if the cleaned version would be RC-style (has valid reel code in right position)
        # Pattern: SERIES + SIZE + TOL + PACK + REEL + VALUE
        # Example: AF0805FR07240RL should become AF0805FR-07240RL
        rc_style_match = re.match(r'([A-Z0-9]{2}\d{4}[A-Z]{1,2}[RKS])(07|10|13)(.+)', cleaned)
        if rc_style_match:
            before_reel, reel, after_reel = rc_style_match.groups()
            return before_reel + '-' + reel + after_reel + ('-TR' if has_tr else '')
        
        # Simple format: just return cleaned version
        return cleaned + ('-TR' if has_tr else '')
    
    return part_number

# ============================================================
# HELPER: DECODE RESISTANCE VALUE FROM YAGEO PART NUMBER
# ============================================================

def decode_resistance_value(part_number: str) -> float:
    """
    Extract resistance value in ohms from Yageo resistor part number.
    
    Format: RC0603JR-07270KL
                      ^^^^^ = value code
    
    Value encoding:
    - 270K = 27 × 10^3 = 27,000Ω
    - 10R = 10Ω
    - 4R7 = 4.7Ω (R as decimal point)
    - 1K0 = 1 × 10^3 = 1,000Ω
    - 1M0 = 1 × 10^6 = 1,000,000Ω
    
    Returns:
        Resistance in ohms, or -1 if parsing fails
    """
    try:
        # Extract value portion after reel code (07/10/13) and before final suffix (L/P)
        # Pattern: RC0603JR-07270KL → extract "270K"
        match = re.search(r'-(07|10|13)([0-9]+[RKM][0-9]*)([A-Z]+)$', part_number)
        if not match:
            # Try without dash (for normalized parts)
            match = re.search(r'(07|10|13)([0-9]+[RKM][0-9]*)([A-Z]+)$', part_number)
            if not match:
                return -1
        
        value_code = match.group(2)
        
        # Handle different multiplier formats
        if 'M' in value_code:
            # Megaohms: 1M0 = 1,000,000Ω
            parts = value_code.split('M')
            base = float(parts[0]) if parts[0] else 1.0
            decimal = float('0.' + parts[1]) if len(parts) > 1 and parts[1] else 0.0
            return (base + decimal) * 1_000_000
        
        elif 'K' in value_code:
            # Kiloohms: 270K = 27,000Ω, 1K0 = 1,000Ω
            parts = value_code.split('K')
            base = float(parts[0]) if parts[0] else 1.0
            decimal = float('0.' + parts[1]) if len(parts) > 1 and parts[1] else 0.0
            return (base + decimal) * 1_000
        
        elif 'R' in value_code:
            # Ohms: 10R = 10Ω, 4R7 = 4.7Ω (R as decimal point)
            parts = value_code.split('R')
            if parts[0] and parts[1]:
                # 4R7 format
                return float(parts[0] + '.' + parts[1])
            elif parts[0]:
                # 10R format
                return float(parts[0])
            else:
                # R47 format (0.47Ω)
                return float('0.' + parts[1]) if parts[1] else -1
        
        else:
            # No multiplier found
            return -1
    
    except (ValueError, IndexError, AttributeError):
        return -1

# ============================================================
# RT SERIES RULE HELPERS
# ============================================================

RT_TOLERANCE_HIERARCHY = ["L", "W", "B", "C", "D", "F"]  # best → worst
RT_TCR_HIERARCHY = ["B", "C", "D", "E"]  # best → worst

RT_TOLERANCE_DESC = {
    "L": "±0.01%",
    "W": "±0.05%",
    "B": "±0.1%",
    "C": "±0.25%",
    "D": "±0.5%",
    "F": "±1%"
}

RT_TCR_DESC = {
    "B": "10 ppm",
    "C": "15 ppm",
    "D": "25 ppm",
    "E": "50 ppm"
}

RT_SMALL_SIZES = {"0075", "0100", "0201", "0402", "0603"}

AT_TCR_HIERARCHY = ["C", "D", "E"]  # best → worst (C=±15ppm, D=±25ppm, E=±50ppm)

AT_TCR_DESC = {
    "C": "±15 ppm/°C",
    "D": "±25 ppm/°C",
    "E": "±50 ppm/°C"
}

# ============================================================
# 9C SERIES VALUE HELPERS
# ============================================================

def decode_9c_value_to_ohms(value_code: str) -> float:
    """
    Decode a 9C EIA resistor value code to ohms.

    3-digit (5% J): XYZ  → significant digits XY, multiplier 10^Z
                    e.g. 473 → 47 × 10^3 = 47,000Ω (47kΩ)
    4-digit (1% F): XYZM → significant digits XYZ, multiplier 10^M
                    e.g. 4702 → 470 × 10^2 = 47,000Ω (47kΩ)
                    e.g. 1503 → 150 × 10^3 = 150,000Ω (150kΩ)

    Returns resistance in ohms, or -1 on failure.
    """
    try:
        code = value_code.strip()
        if len(code) == 4:
            sig = int(code[:3])
            mult = int(code[3])
        elif len(code) == 3:
            sig = int(code[:2])
            mult = int(code[2])
        else:
            return -1.0
        return float(sig) * (10 ** mult)
    except (ValueError, IndexError):
        return -1.0


def ohms_to_rc_value_code(ohms: float, tolerance: str = "J") -> str:
    """
    Convert a resistance in ohms to the RC letter-multiplier notation.

    Letter rules:
      - R for <1kΩ   (e.g. 470Ω → 470R,  4.7Ω → 4R7)
      - K for ≥1kΩ   (e.g. 47kΩ → 47K,   57.6kΩ → 57K6)
      - M for ≥1MΩ   (e.g. 1MΩ  → 1M)
    For 1% (F tolerance) pad whole-number codes <3 sig digits to 4-char
    width with a trailing '0' after the multiplier (e.g. 47K → 47K0).
    """
    if ohms <= 0:
        return ""

    is_1pct = tolerance.upper() in ("F", "B", "C", "D", "W", "L")

    if ohms >= 1_000_000:
        val = ohms / 1_000_000
        letter = "M"
    elif ohms >= 1_000:
        val = ohms / 1_000
        letter = "K"
    else:
        val = ohms
        letter = "R"

    int_part = int(val)
    frac = round(val - int_part, 6)

    if frac == 0:
        if is_1pct:
            # Pad to exactly 3 total significant digits (digits before + digits after letter)
            # e.g. "1K"  (1 digit) → "1K00"  (1+2 = 3 sig digits)
            #      "47K" (2 digits) → "47K0"  (2+1 = 3 sig digits)
            #      "150K"(3 digits) → "150K"  (3+0 = 3 sig digits, no padding needed)
            trailing = max(0, 3 - len(str(int_part)))
            return f"{int_part}{letter}{'0' * trailing}"
        return f"{int_part}{letter}"
    else:
        frac_str = f"{frac:.4f}"[2:].rstrip("0")  # e.g. 0.6000 → "6"
        return f"{int_part}{letter}{frac_str}"       # e.g. "57K6"


def get_rt_upgrades(code: str, hierarchy: List[str]) -> List[str]:
    if code not in hierarchy:
        return []
    idx = hierarchy.index(code)
    return hierarchy[:idx]

# ============================================================
# YAGEO SERIES RULE DATABASE
# ============================================================

SERIES_RULES = {

    # ---------------- RESISTORS ----------------
    "RC": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic (embossed) tape",
            "S": "ESD-safe tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "10": '10" reel',
            "13": '13" reel',
            "7W": '7" reel (Double Power)',
            "3W": '13" reel (Double Power)',
            "7D": '7" reel (Double Quantity)'
        },
        "cross_series": {
            "RT": "Thin-film equivalent",
            "RL": "Current-sense equivalent"
        }
    },

    "9C": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic (embossed) tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "13": '13" reel'
        },
        "packaging_suffix": {
            "": "Bulk / Ammo pack",
            "TR": "Tape & reel"
        },
        "cross_series": {}
    },

    "AT": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic (embossed) tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "10": '10" reel',
            "13": '13" reel',
            "7W": '7" reel (Double Power)',
            "3W": '13" reel (Double Power)',
            "7D": '7" reel (Double Quantity)'
        },
        "packaging_suffix": {
            "": "Bulk / Ammo pack",
            "TR": "Tape & reel"
        },
        "cross_series": {}
    },

    "AF": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic (embossed) tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "10": '10" reel',
            "13": '13" reel',
            "7W": '7" reel (Double Power)',
            "3W": '13" reel (Double Power)',
            "7D": '7" reel (Double Quantity)'
        },
        "packaging_suffix": {
            "": "Bulk / Ammo pack",
            "TR": "Tape & reel"
        },
        "cross_series": {}
    },

    "RT": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic (embossed) tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "10": '10" reel',
            "13": '13" reel',
            "7W": '7" reel (Double Power)',
            "3W": '13" reel (Double Power)',
            "7D": '7" reel (Double Quantity)'
        },
        "cross_series": {
            "RC": "Thick-film equivalent"
        }
    },

    "RL": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic (embossed) tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "10": '10" reel',
            "13": '13" reel',
            "7W": '7" reel (Double Power)',
            "3W": '13" reel (Double Power)',
            "7D": '7" reel (Double Quantity)'
        },
        "cross_series": {
            "RC": "Thick-film equivalent"
        }
    },

    "AC": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "10": '10" reel',
            "13": '13" reel',
            "7W": '7" reel (Double Power)',
            "3W": '13" reel (Double Power)',
            "7D": '7" reel (Double Quantity)'
        },
        "cross_series": {}
    },

    "NR": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "13": '13" reel'
        },
        "cross_series": {
            "LR": "Metal strip equivalent"
        }
    },

    "LR": {
        "family": "resistor",
        "packaging_letters": {
            "R": "Paper tape",
            "K": "Plastic tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "13": '13" reel'
        },
        "cross_series": {
            "NR": "Metal strip equivalent"
        }
    },

    # ---------------- CAPACITORS ----------------
    "CC": {
        "family": "capacitor",
        "packaging_styles": {
            "R": "Paper tape – 7\"",
            "P": "Paper tape – 13\"",
            "K": "Plastic tape – 7\"",
            "F": "Plastic tape – 13\"",
            "C": "Bulk"
        },
        "cross_series": {
            "CQ": "Automotive grade equivalent"
        }
    },

    "CQ": {
        "family": "capacitor",
        "packaging_styles": {
            "R": "Paper tape – 7\"",
            "P": "Paper tape – 13\"",
            "K": "Plastic tape – 7\"",
            "F": "Plastic tape – 13\""
        },
        "cross_series": {
            "CC": "Commercial grade equivalent"
        }
    },

    # ---------------- INDUCTORS ----------------
    "CL": {
        "family": "inductor",
        "packaging_styles": {
            "T": "Tape & reel",
            "B": "Bulk"
        },
        "cross_series": {}
    },

    # ----------- RESISTOR ARRAYS -----------
    "YC324": {
        "family": "resistor_array",
        "description": "4-Element Convex Resistor Array, 1206 package, 8-terminal",
        "tolerance_codes": {
            "J": "±5%",
            "F": "±1%"
        },
        "packaging_letters": {
            "K": "Embossed Plastic Tape",
            "R": "Paper Tape"
        },
        "reel_codes": {
            "07": '7" reel',
            "13": '13" reel'
        },
        "note": "Convex type (terminals protrude outward). Do NOT substitute with TC324 (Concave type)."
    }
}


# ============================================================
# SERIES DETECTION
# ============================================================

def detect_series(part_number: str) -> str:
    # Use common helper for standard series detection
    series = detect_series_from_rules(part_number, SERIES_RULES)
    
    # Custom MOV pattern for Yageo (e.g., 271KD07-TR)
    if series == "UNKNOWN" and re.match(r"\d{3}KD\d{2}", part_number):
        return "MOV"
    
    # Custom YC324 pattern (e.g., YC324-JK-0710KL)
    if series == "UNKNOWN" and re.match(r"YC324-", part_number):
        return "YC324"
    
    return series


# ============================================================
# NORMALIZER FUNCTION
# ============================================================

def normalize_part_number(part_number: str) -> Dict:
    pn = part_number.strip().upper()

    # Check if RT is already complete first
    # Format: RT0603BRD-07150KL (series + size + tol + pack + tcr + dash + reel code + value + suffix)
    # Valid Yageo reel codes: 07, 10, 13
    match_complete_rt = re.match(r"(RT)(\d{4})([A-Z])([RKS])([A-Z])-(07|10|13)(\d+[A-Z]+)", pn)
    if match_complete_rt:
        return {
            "normalized": pn,
            "status": "UNCHANGED",
            "note": "Part number already complete."
        }

    # Check if RC/RL is already complete first
    # Format: RC0603JR-07270KL (series + size + tol(1-2 letters) + pack + dash + reel code + value + suffix)
    match_complete = re.match(r"(RC|RL)(\d{4})([A-Z]{1,2})([A-Z])-(07|10|13)(\d+[A-Z]+)", pn)
    if match_complete:
        return {
            "normalized": pn,
            "status": "UNCHANGED",
            "note": "Part number already complete."
        }

    # Case 1: RC / RT / RL missing packaging letter and reel code
    # Example: RC0402F-475RL → RC0402FR-07475RL
    # Don't match if tolerance ends with R/K/S (those are packaging letters)
    match_short_rc = re.match(r"(RC|RT|RL)(\d{4})([A-Z](?<![RKS]))-(\d+)([A-Z]+)", pn)
    if match_short_rc:
        series, size, tol, value, suffix = match_short_rc.groups()
        normalized = f"{series}{size}{tol}R-07{value}{suffix}"
        return {
            "normalized": normalized,
            "status": "NORMALIZED",
            "note": "Packaging letter and reel code were missing. Defaulted to R, 07."
        }

    # Case 2 (RT): missing reel code only
    # Example: RT0603BRD-150KL → RT0603BRD-07150KL
    match_missing_reel_rt = re.match(r"(RT)(\d{4})([A-Z])([RKS])([A-Z])-(?!07|10|13)(\d+[A-Z]+)", pn)
    if match_missing_reel_rt:
        series, size, tol, pack, tcr, value = match_missing_reel_rt.groups()
        normalized = f"{series}{size}{tol}{pack}{tcr}-07{value}"
        return {
            "normalized": normalized,
            "status": "NORMALIZED",
            "note": "Reel code missing. Defaulted to 07."
        }

    # Case 2: RC / RL missing reel code only
    # Example: RC0603FR-1K0L → RC0603FR-071K0L
    # Must have valid packaging letter (R, K, S) before the dash
    match_missing_reel = re.match(r"(RC|RL)(\d{4})([A-Z]{1,2})([RKS])-(\d+)([A-Z]+)", pn)
    if match_missing_reel:
        series, size, tol, pack, value, suffix = match_missing_reel.groups()
        normalized = f"{series}{size}{tol}{pack}-07{value}{suffix}"
        return {
            "normalized": normalized,
            "status": "NORMALIZED",
            "note": "Reel code missing. Defaulted to 07."
        }

    # Case 3a: RC / RT / RL missing dash but has valid reel code embedded
    # Example: RT0603DRD07127RL → RT0603DRD-07127RL
    # Note: For RT series, packaging letter (R/K) may be in the middle (e.g., BRD = B + R + D)
    # Strategy: Find reel code, then search backwards for packaging letter R/K/S
    match_with_reel = re.match(r"(RC|RT|RL)(\d{4})(.+?)(07|10|13)(.+)", pn)
    if match_with_reel:
        series, size, middle, reel_code, rest = match_with_reel.groups()
        
        # Search for packaging letter (R, K, or S) in the middle part
        # The packaging letter should be one of the last characters before reel code
        # Try to find R, K, or S working backwards
        pack_letter = None
        tol_pack = middle
        
        # For RT series with tempco: format is typically tolerance + packaging + tempco
        # E.g., BRD = B (tol) + R (pack) + D (tempco)
        # Search for R or K in the middle part
        for i in range(len(middle) - 1, -1, -1):
            if middle[i] in ['R', 'K', 'S']:
                # Found packaging letter - everything before it is tolerance, 
                # everything after (including pack letter) stays together
                pack_letter = middle[i]
                tol_pack = middle  # Keep the whole tolerance+pack+tempco block together
                break
        
        if pack_letter:
            normalized = f"{series}{size}{tol_pack}-{reel_code}{rest}"
            return {
                "normalized": normalized,
                "status": "NORMALIZED",
                "note": "Dash missing. Added dash before reel code."
            }

    # Case 3b: RC / RT / RL missing dash entirely (no reel code)
    # Example: RC0603FR1K0L → RC0603FR-071K0L
    # Tolerance can be 1-5 letters, look for packaging letter at end of tolerance
    match_no_dash = re.match(r"(RC|RT|RL)(\d{4})([A-Z]+)([RKS])(.+)", pn)
    if match_no_dash:
        series, size, tol, pack, rest = match_no_dash.groups()
        normalized = f"{series}{size}{tol}{pack}-07{rest}"
        return {
            "normalized": normalized,
            "status": "NORMALIZED",
            "note": "Dash and reel code missing. Defaulted to 07."
        }

    # Case 5: YC324 missing reel code
    # Pattern: YC324-JK0710KL (missing dash before reel) or YC324-JK-10K (missing reel code entirely)
    match_yc324_missing = re.match(r"^(YC324)-([JF])([KR])-?(\d{0,2})?([0-9]+[RKM][0-9]*)([A-Z]?)$", pn)
    if match_yc324_missing:
        series, tol, pack, reel, value_rest, suffix = match_yc324_missing.groups()
        if not reel:
            reel = "07"
            normalized = f"{series}-{tol}{pack}-{reel}{value_rest}{suffix}"
            return {
                "normalized": normalized,
                "status": "NORMALIZED",
                "note": "Reel code missing. Defaulted to 07 (7\" reel)."
            }

    # Check if CC/CQ is already complete first
    # Format: CC0603KRX5R7BB475 (series + size + pack + dielectric + voltage + value)
    match_cc_complete = re.match(r"(CC|CQ)(\d{4})([RPKFC])([A-Z0-9]{8,})", pn)
    if match_cc_complete:
        return {
            "normalized": pn,
            "status": "UNCHANGED",
            "note": "Part number already complete."
        }

    # Case 4: CC / CQ missing packaging style
    # Example: CC0603X7R7BB475 → CC0603RX7R7BB475
    match_cc_missing_pack = re.match(r"(CC|CQ)(\d{4})([A-Z0-9]{8,})", pn)
    if match_cc_missing_pack:
        series, size, rest = match_cc_missing_pack.groups()
        normalized = f"{series}{size}R{rest}"
        return {
            "normalized": normalized,
            "status": "NORMALIZED",
            "note": "Packaging style missing. Defaulted to R."
        }

    return {
        "normalized": pn,
        "status": "UNCHANGED",
        "note": "Part number already complete or unsupported for normalization."
    }


# ============================================================
# MAIN CONTROLLER
# ============================================================

def generate_substitutions(part_number: str) -> Dict:
    ph = preprocess_placeholders(part_number)
    part_number = ph["cleaned"]

    # Value wildcard / truncated value guard (unsafe to substitute)
    if "*" in part_number or (ph["status"] == "PLACEHOLDER" and "incomplete" in ph.get("note", "").lower()):
        return {
            "series": detect_series(part_number),
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": "Incomplete MPN: Value or electrical parameters are incomplete or wildcarded."
                }
            ],
            "normalization": {
                "normalized": part_number,
                "status": "INCOMPLETE",
                "note": "Electrical value incomplete or wildcarded."
            }
        }

    # Detect series before normalization to handle dash stripping for 9C/AT/AF
    series = detect_series(part_number)
    
    # Remove non-structural dashes for AF / AT / 9C BEFORE normalization
    part_number = strip_non_structural_dashes(part_number, series)

    norm = normalize_part_number(part_number)
    part_number = norm["normalized"]

    # Use common helper to build normalization note
    normalization_note = build_normalization_note(ph, norm)

    # Re-detect series after normalization in case it changed
    series = detect_series(part_number)

    # Legacy Philips / Yageo numeric part numbers (e.g. 232270672613L)
    if re.match(r"^23\d+[A-Z]?$", part_number):
        return {
            "series": "LEGACY_PHILIPS_YAGEO",
            "substitutions": [
                {
                    "part_number": part_number,
                    "type": "Legacy Part",
                    "details": "Legacy Philips/Yageo numeric part number. Packaging and electrical substitutions cannot be generated by pattern. Cross-reference to a modern CC/CQ/CL series part number is required before substitution."
                }
            ],
            "normalization": {
                "normalized": part_number,
                "status": "LEGACY",
                "note": "Legacy numeric Yageo/Philips part number detected. Cross-reference required."
            }
        }

    if series == "UNKNOWN":
        return {
            "series": "UNKNOWN",
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": "Unsupported or unknown Yageo series."
                }
            ],
            "normalization": norm
        }

    family = SERIES_RULES[series]["family"]

    if family == "resistor":
        subs = resistor_substitutions(part_number, series, normalization_note)
    elif family == "capacitor":
        subs = capacitor_substitutions(part_number, series, normalization_note)
    elif family == "inductor":
        subs = inductor_substitutions(part_number, normalization_note)
    elif series == "MOV":
        subs = mov_substitutions(part_number, normalization_note)
    elif family == "resistor_array":
        parsed = parse_yc324_part_number(part_number)
        if not parsed:
            return {
                "series": series,
                "substitutions": [
                    {
                        "part_number": "",
                        "type": "Invalid MPN",
                        "details": "Incomplete or wrong MPN: Unable to parse Yageo YC324 resistor array format."
                    }
                ],
                "normalization": norm
            }
        subs = yc324_substitutions(part_number, normalization_note)
    else:
        subs = []

    if not subs:
        return {
            "series": series,
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": "Incomplete or wrong MPN: Unable to parse Yageo format."
                }
            ],
            "normalization": norm
        }

    return {
        "series": series,
        "substitutions": subs,
        "normalization": norm
    }


# ============================================================
# RESISTOR SUBSTITUTIONS
# ============================================================

def resistor_substitutions(part_number: str, series: str, normalization_note: str = None) -> List[Dict]:
    rules = SERIES_RULES[series]
    output = []

    # Special handling for Yageo RT thin-film resistors
    # Format: RT0603BRD-07150KL => RT + size + tol + pack + tcr + reel + value + suffix
    if series == "RT":
        match = re.match(r"(RT)(\d{4})([A-Z])([RKS])([A-Z])-(07|10|13)([0-9]+[RKM][0-9]*)([A-Z]+)$", part_number)
        if not match:
            return []

        prefix, size, tol, pack, tcr, orig_reel, value, suffix = match.groups()

        pack_warning = ""
        if size in RT_SMALL_SIZES and pack != "R":
            pack_warning = " | WARNING: Packaging letter should be R for 0603 and smaller."

        seen = set()

        # Method A: Packaging substitutes (reel size only)
        for r_code, r_desc in rules["reel_codes"].items():
            new_pn = f"{prefix}{size}{tol}{pack}{tcr}{r_code}{value}{suffix}"
            if new_pn in seen:
                continue
            seen.add(new_pn)
            sub_type = "Original" if r_code == orig_reel else "Packaging Substitute"
            details = f"{rules['packaging_letters'].get(pack, 'Packaging')}, {r_desc}" + pack_warning
            if normalization_note:
                details += f" | NOTE: {normalization_note}"
            output.append({
                "part_number": new_pn,
                "type": sub_type,
                "details": details
            })

        # Method B: Electrical upgrades (tolerance and TCR)
        for tol_up in get_rt_upgrades(tol, RT_TOLERANCE_HIERARCHY):
            new_pn = f"{prefix}{size}{tol_up}{pack}{tcr}{orig_reel}{value}{suffix}"
            if new_pn in seen:
                continue
            seen.add(new_pn)
            details = f"Tolerance upgrade to {RT_TOLERANCE_DESC.get(tol_up, tol_up)}" + pack_warning
            if normalization_note:
                details += f" | NOTE: {normalization_note}"
            output.append({
                "part_number": new_pn,
                "type": "Electrical Upgrade",
                "details": details
            })

        for tcr_up in get_rt_upgrades(tcr, RT_TCR_HIERARCHY):
            new_pn = f"{prefix}{size}{tol}{pack}{tcr_up}{orig_reel}{value}{suffix}"
            if new_pn in seen:
                continue
            seen.add(new_pn)
            details = f"TCR upgrade to {RT_TCR_DESC.get(tcr_up, tcr_up)}" + pack_warning
            if normalization_note:
                details += f" | NOTE: {normalization_note}"
            output.append({
                "part_number": new_pn,
                "type": "Electrical Upgrade",
                "details": details
            })

        # Method C: Series cross-reference (AT automotive, RP high power)
        for target_series, desc in [("AT", "Automotive series upgrade"), ("RP", "High power series upgrade")]:
            new_pn = f"{target_series}{size}{tol}{pack}{tcr}{orig_reel}{value}{suffix}"
            if new_pn in seen:
                continue
            seen.add(new_pn)
            details = desc + pack_warning
            if normalization_note:
                details += f" | NOTE: {normalization_note}"
            output.append({
                "part_number": new_pn,
                "type": "Series Upgrade",
                "details": details
            })

        return output

    # Special handling for Yageo 9C series (legacy Phycomp / Philips thick-film)
    # Positional format (15-17 chars):
    #   9C + size(4) + power(2) + value(3-4) + tol(1) + pack(1) + tcr(1) + suffix(2-3)
    # Example: 9C08052A1503JLHFT
    #   9C0805 = 0805 footprint
    #   2A     = 1/8 W power rating
    #   1503   = 150 × 10^3 = 150 kΩ
    #   J      = ±5% tolerance
    #   L      = Bulk packaging
    #   H      = ±100 ppm/°C TCR
    #   FT     = Lead-Free / RoHS suffix
    #
    # Substitution strategy:
    #   1. Within-9C packaging variants   (K / T / L)
    #   2. Modern RC series equivalent    (general purpose drop-in)
    #   3. Modern AC series equivalent    (AEC-Q200 automotive upgrade)
    if series == "9C":
        match_9c = re.match(
            r"(9C)(\d{4})(\d[A-Z])(\d{3,4})([FJ])([KTL])([HG])([A-Z]{2,3})$",
            part_number
        )
        if match_9c:
            prefix, size, power, value_code, tol, orig_pack, tcr, suffix = match_9c.groups()

            # --- 1. Within-9C packaging variants ---
            PACK_9C_DESC = {
                "K": '7" reel',
                "T": '13" reel',
                "L": "Bulk",
            }
            for p_code, p_desc in PACK_9C_DESC.items():
                new_pn = f"{prefix}{size}{power}{value_code}{tol}{p_code}{tcr}{suffix}"
                sub_type = "Original" if p_code == orig_pack else "Packaging Substitute"
                details = f"9C legacy Phycomp thick-film — {p_desc}"
                if normalization_note:
                    details += f" | NOTE: {normalization_note}"
                output.append({"part_number": new_pn, "type": sub_type, "details": details})

            # --- 2 & 3. Modern cross-series substitution (RC and AC) ---
            ohms = decode_9c_value_to_ohms(value_code)
            rc_value = ohms_to_rc_value_code(ohms, tolerance=tol) if ohms > 0 else ""

            if rc_value:
                # Preserve reel size from original packaging where possible
                rc_reel = "13" if orig_pack == "T" else "07"

                for target, desc in [
                    (
                        "RC",
                        "Modern RC Series (General Purpose Thick Film, RoHS)",
                    ),
                    (
                        "AC",
                        "Modern AC Series (AEC-Q200 Automotive Thick Film, RoHS) — "
                        "preferred for automotive / high-vibration environments",
                    ),
                ]:
                    modern_pn = f"{target}{size}{tol}R-{rc_reel}{rc_value}L"
                    details = (
                        f"{desc} | size preserved ({size}), "
                        f"value={rc_value}, tol={tol}, lead-free"
                    )
                    if normalization_note:
                        details += f" | NOTE: {normalization_note}"
                    output.append({
                        "part_number": modern_pn,
                        "type": "Modern Equivalent",
                        "details": details,
                    })

            return output

        # Fallback: unrecognised 9C format — return as-is with guidance
        return [{
            "part_number": part_number,
            "type": "Original",
            "details": (
                "9C legacy Phycomp part — could not parse positional format. "
                "Manual cross-reference to RC or AC series required."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            ),
        }]

    # Special handling for Yageo AT series
    # Primary format: 17-digit positional — AT + size(4) + tol(1) + pack(1) + tcr(1) + reel(2) + value + suffix
    # Example: AT0603FRD0710KL
    # Fallback: legacy RC-style with dash — AT0805FR-07240RL (no TCR code)
    AT_VALID_SIZES = {"0402", "0603", "0805", "1206", "1210", "2010", "2512"}
    if series == "AT":
        match_at = re.match(
            r"(AT)(\d{4})([LWBCDF])([RK])([CDE])(07|10|13)([0-9]+[RKM][0-9]*)([A-Z]*[LP])$",
            part_number
        )
        if match_at:
            prefix, size, tol, orig_pack, tcr, orig_reel, value, suffix = match_at.groups()

            # Reject unknown case sizes
            if size not in AT_VALID_SIZES:
                return []

            seen = set()

            # Packaging substitutes: all combinations of packing letter × reel size
            for p_code, p_desc in rules["packaging_letters"].items():
                for r_code, r_desc in [("07", '7" reel'), ("10", '10" reel'), ("13", '13" reel')]:
                    new_pn = f"{prefix}{size}{tol}{p_code}{tcr}{r_code}{value}{suffix}"
                    if new_pn in seen:
                        continue
                    seen.add(new_pn)
                    sub_type = "Original" if (p_code == orig_pack and r_code == orig_reel) else "Packaging Substitute"
                    details = f"AT automotive thin-film - {p_desc}, {r_desc}"
                    if normalization_note:
                        details += f" | NOTE: {normalization_note}"
                    output.append({"part_number": new_pn, "type": sub_type, "details": details})

            # Tolerance upgrades (Position 7): tighter tolerance is always a valid drop-in
            for tol_up in get_rt_upgrades(tol, RT_TOLERANCE_HIERARCHY):
                new_pn = f"{prefix}{size}{tol_up}{orig_pack}{tcr}{orig_reel}{value}{suffix}"
                if new_pn in seen:
                    continue
                seen.add(new_pn)
                details = (
                    f"Tolerance upgrade: {RT_TOLERANCE_DESC.get(tol, tol)} → "
                    f"{RT_TOLERANCE_DESC.get(tol_up, tol_up)}"
                )
                if normalization_note:
                    details += f" | NOTE: {normalization_note}"
                output.append({"part_number": new_pn, "type": "Electrical Upgrade", "details": details})

            # TCR upgrades (Position 9): lower ppm/°C is always a valid drop-in
            for tcr_up in get_rt_upgrades(tcr, AT_TCR_HIERARCHY):
                new_pn = f"{prefix}{size}{tol}{orig_pack}{tcr_up}{orig_reel}{value}{suffix}"
                if new_pn in seen:
                    continue
                seen.add(new_pn)
                details = (
                    f"TCR upgrade: {AT_TCR_DESC.get(tcr, tcr)} → "
                    f"{AT_TCR_DESC.get(tcr_up, tcr_up)}"
                )
                if normalization_note:
                    details += f" | NOTE: {normalization_note}"
                output.append({"part_number": new_pn, "type": "Electrical Upgrade", "details": details})

            return output

        # Legacy RC-style dash format: AT0805FR-07240RL (no TCR code, packaging-only)
        # Strict validation: size (4 digits), tolerance (L/W/B/C/D/F), pack (R/K),
        # reel (07/10/13), value (EIA letter-multiplier code), suffix (ends with L or P)
        match_legacy = re.match(
            r"(AT)(\d{4})([LWBCDF]{1,2})([RK])-(07|10|13)([0-9]+[RKM][0-9]*)([A-Z]*[LP])$",
            part_number
        )
        if match_legacy:
            prefix, size, tol, orig_pack, orig_reel, value, suffix = match_legacy.groups()
            if size not in AT_VALID_SIZES:
                return []
            for p_code, p_desc in rules["packaging_letters"].items():
                for r_code, r_desc in rules["reel_codes"].items():
                    new_pn = f"{prefix}{size}{tol}{p_code}-{r_code}{value}{suffix}"
                    sub_type = "Original" if (p_code == orig_pack and r_code == orig_reel) else "Packaging Substitute"
                    output.append({
                        "part_number": new_pn,
                        "type": sub_type,
                        "details": f"AT thin-film (legacy dash format) - {p_desc}, {r_desc}"
                                   + (f" | NOTE: {normalization_note}" if normalization_note else "")
                    })
            return output

        # No recognised AT format matched — treat as invalid MPN
        return []

    # Special handling for Yageo AF anti-sulfur resistors
    # Supports two formats:
    # 1. RC-style: AF0805FR-07240RL (with packaging letter and reel code)
    # 2. Simple: AF0603F1001T or AF0603F1001T-TR (bulk or tape & reel)
    if series == "AF":
        # Check if it's RC-style format (has dash with reel code)
        if re.match(r".+-\d{2}", part_number):
            # RC-style format - use standard resistor substitution logic
            match = re.match(r"([A-Z0-9]{2})(\d{4})([A-Z]{1,2})([A-Z])-(\d{2})(.*)", part_number)
            if not match:
                return []
            
            prefix, size, tol, orig_pack, orig_reel, rest = match.groups()
            
            for p_code, p_desc in rules["packaging_letters"].items():
                for r_code, r_desc in rules["reel_codes"].items():
                    new_pn = f"{prefix}{size}{tol}{p_code}{r_code}{rest}"
                    sub_type = "Original" if (p_code == orig_pack and r_code == orig_reel) else "Packaging Substitute"
                    output.append({
                        "part_number": new_pn,
                        "type": sub_type,
                        "details": f"AF anti-sulfur - {p_desc}, {r_desc}" + (f" | NOTE: {normalization_note}" if normalization_note else "")
                    })
        else:
            # Simple format - use -TR suffix variants
            base_pn = part_number.replace("-TR", "")
            has_tr = part_number.endswith("-TR")
            
            for suffix, desc in rules["packaging_suffix"].items():
                if suffix:
                    new_pn = f"{base_pn}{suffix}"
                else:
                    new_pn = base_pn
                    
                sub_type = "Original" if (suffix == "TR" and has_tr) or (suffix == "" and not has_tr) else "Packaging Substitute"
                
                output.append({
                    "part_number": new_pn,
                    "type": sub_type,
                    "details": f"AF anti-sulfur resistor - {desc}" + (f" | NOTE: {normalization_note}" if normalization_note else "")
                })
        
        return output

    # Special handling for Yageo AC series (allows alphanumeric reel codes like 7W)
    if series == "AC":
        match = re.match(r"(AC)(\d{4})([A-Z]+)-([A-Z0-9]{2})(.*)", part_number)
        if not match:
            return []

        prefix, size, tol_block, orig_reel, rest = match.groups()
        if orig_reel not in rules["reel_codes"]:
            return []

        # Determine packaging letter from tolerance block
        if len(tol_block) >= 2 and tol_block[-1] in ['R', 'K', 'S']:
            tol = tol_block[:-1]
            orig_pack = tol_block[-1]
            tempco = ""
        else:
            tol = tol_block
            orig_pack = "R"
            tempco = ""

        for p_code, p_desc in rules["packaging_letters"].items():
            for r_code, r_desc in rules["reel_codes"].items():
                new_pn = f"{prefix}{size}{tol}{p_code}{tempco}{r_code}{rest}"
                sub_type = "Original" if (p_code == orig_pack and r_code == orig_reel) else "Packaging Substitute"
                output.append({
                    "part_number": new_pn,
                    "type": sub_type,
                    "details": f"{p_desc}, {r_desc}" + (f" | NOTE: {normalization_note}" if normalization_note else "")
                })

        return output

    # Match resistor pattern - tolerance can be 1-5 letters (e.g., F, DR, BRD, DRD)
    # For RT series with 3-char tolerance (e.g., BRD = B + R + D or DRD = D + R + D):
    #   middle char is packaging, first is tolerance, last is tempco/additional spec
    match = re.match(r"([A-Z0-9]{2})(\d{4})([A-Z]+)-(\d{2})(.*)", part_number)
    if not match:
        return []

    prefix, size, tol_block, orig_reel, rest = match.groups()
    
    # Determine how to split the tolerance block
    # For RT series: if 3 characters and middle is R/K/S, split as tol+pack+tempco
    # Otherwise treat the whole thing as tolerance with separate packaging
    if len(tol_block) == 3 and tol_block[1] in ['R', 'K', 'S']:
        # RT thin-film format: e.g., BRD = B (tol) + R (pack) + D (tempco)
        tol = tol_block[0]
        orig_pack = tol_block[1]
        tempco = tol_block[2]
    elif len(tol_block) >= 2 and tol_block[-1] in ['R', 'K', 'S']:
        # Standard format: tolerance + packaging at end
        tol = tol_block[:-1]
        orig_pack = tol_block[-1]
        tempco = ""
    else:
        # Tolerance block doesn't contain packaging - treat as all tolerance
        tol = tol_block
        orig_pack = "R"  # default
        tempco = ""

    # Packaging-only
    for p_code, p_desc in rules["packaging_letters"].items():
        for r_code, r_desc in rules["reel_codes"].items():
            # Reconstruct with new packaging, preserving tempco
            new_pn = f"{prefix}{size}{tol}{p_code}{tempco}{r_code}{rest}"

            sub_type = "Original" if (p_code == orig_pack and r_code == orig_reel) \
                       else "Packaging Substitute"

            output.append({
                "part_number": new_pn,
                "type": sub_type,
                "details": f"{p_desc}, {r_desc}" + (f" | NOTE: {normalization_note}" if normalization_note else "")
            })

    # Cross-series electrical equivalents
    for cross, desc in rules["cross_series"].items():
        # RL series validation: only suggest for low-value resistors (≤100Ω)
        # RL parts are current-sense resistors designed for low resistances and high currents
        if cross == "RL":
            resistance = decode_resistance_value(part_number)
            if resistance < 0:
                # Could not decode resistance - skip RL to be safe
                continue
            if resistance > 100:
                # High value resistor - RL series not appropriate
                continue
        
        cross_pn = part_number.replace(prefix, cross, 1).replace("-", "")
        output.append({
            "part_number": cross_pn,
            "type": "Electrical Equivalent",
            "details": desc + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })

    return output


# ============================================================
# CAPACITOR SUBSTITUTIONS
# ============================================================

def capacitor_substitutions(part_number: str, series: str, normalization_note: str = None) -> List[Dict]:
    rules = SERIES_RULES[series]
    output = []

    # Validate minimum length for capacitor part number (series + size + pack + specs)
    if len(part_number) < 10:
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": "Capacitor part number too short for valid format."
        }]

    base = part_number[:6]
    orig_pack = part_number[6] if len(part_number) > 6 else "R"
    rest = part_number[7:] if len(part_number) > 7 else ""

    for p_code, p_desc in rules["packaging_styles"].items():
        new_pn = f"{base}{p_code}{rest}"

        sub_type = "Original" if p_code == orig_pack \
                   else "Packaging Substitute"

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": f"{p_desc}" + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })

    for cross, desc in rules["cross_series"].items():
        cross_pn = part_number.replace(series, cross, 1).replace("-", "")
        output.append({
            "part_number": cross_pn,
            "type": "Electrical Equivalent",
            "details": desc + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })

    return output


# ============================================================
# INDUCTOR SUBSTITUTIONS
# ============================================================

def inductor_substitutions(part_number: str, normalization_note: str = None) -> List[Dict]:
    output = []

    match = re.match(r"(CL\d{6})([TB])(.*)", part_number)
    if not match:
        return []

    base, orig_pack, rest = match.groups()

    for p_code, p_desc in SERIES_RULES["CL"]["packaging_styles"].items():
        new_pn = f"{base}{p_code}{rest}"

        sub_type = "Original" if p_code == orig_pack \
                   else "Packaging Substitute"

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": f"{p_desc}" + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })

    return output


# ============================================================
# MOV (VARISTOR) SUBSTITUTIONS
# ============================================================

def mov_substitutions(part_number: str, normalization_note: str = None) -> List[Dict]:
    output = []

    if part_number.endswith("-TR"):
        output.append({
            "part_number": part_number.replace("-", ""),
            "type": "Original",
            "details": f"Tape & reel" + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })
        output.append({
            "part_number": part_number.replace("-TR", ""),
            "type": "Packaging Substitute",
            "details": f"Bulk / cut tape" + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })
    else:
        output.append({
            "part_number": part_number.replace("-", ""),
            "type": "Original",
            "details": f"Bulk / cut tape" + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })
        output.append({
            "part_number": f"{part_number}TR".replace("-", ""),
            "type": "Packaging Substitute",
            "details": f"Tape & reel" + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })

    return output




# ============================================================
# YC324 CONVEX RESISTOR ARRAY SUBSTITUTIONS
# ============================================================

def yc324_substitutions(part_number: str, normalization_note: str = None) -> List[Dict]:
    """
    Generate substitutions for Yageo YC324 Convex Resistor Array.

    Substitution logic:
    1. Tolerance: J (±5%) → F (±1%) allowed (upgrade only)
    2. Packaging: K (plastic) ↔ R (paper)
    3. Reel size: 07 ↔ 13
    4. Lead-free suffix: L optional
    5. DO NOT suggest TC324 (Concave) substitutions
    """
    parsed = parse_yc324_part_number(part_number)
    if not parsed:
        return []

    output = []
    rules = SERIES_RULES["YC324"]

    seen = set()

    # 1. Tolerance upgrade: J → F (±5% → ±1%)
    # Do NOT allow F → J downgrade
    if parsed["tolerance"] == "J":
        new_pn = f"YC324-F{parsed['packaging']}-{parsed['reel']}{parsed['value']}{parsed['suffix']}"
        if new_pn not in seen:
            seen.add(new_pn)
            output.append({
                "part_number": new_pn,
                "type": "Tolerance Upgrade",
                "details": (
                    "Precision upgrade from ±5% to ±1%. Valid drop-in replacement."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })

    # 2. Packaging substitutions (K ↔ R)
    for pack_code, pack_desc in rules["packaging_letters"].items():
        new_pn = f"YC324-{parsed['tolerance']}{pack_code}-{parsed['reel']}{parsed['value']}{parsed['suffix']}"
        if new_pn not in seen:
            seen.add(new_pn)
            sub_type = "Original" if pack_code == parsed["packaging"] else "Packaging Substitute"
            reel_desc = rules["reel_codes"].get(parsed["reel"], f"Reel {parsed['reel']}")
            output.append({
                "part_number": new_pn,
                "type": sub_type,
                "details": (
                    f"{pack_desc}, {reel_desc}."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })

    # 3. Reel size substitutions (07 ↔ 13)
    for reel_code, reel_desc in rules["reel_codes"].items():
        new_pn = f"YC324-{parsed['tolerance']}{parsed['packaging']}-{reel_code}{parsed['value']}{parsed['suffix']}"
        if new_pn not in seen:
            seen.add(new_pn)
            sub_type = "Original" if reel_code == parsed["reel"] else "Reel Size Substitute"
            pack_desc = rules["packaging_letters"].get(parsed["packaging"], f"Packaging {parsed['packaging']}")
            output.append({
                "part_number": new_pn,
                "type": sub_type,
                "details": (
                    f"{pack_desc} — {reel_desc}."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })

    # 4. Lead-free suffix toggle (with/without L)
    if parsed["suffix"] == "L":
        new_pn_legacy = f"YC324-{parsed['tolerance']}{parsed['packaging']}-{parsed['reel']}{parsed['value']}"
        if new_pn_legacy not in seen:
            seen.add(new_pn_legacy)
            output.append({
                "part_number": new_pn_legacy,
                "type": "Legacy / Non-RoHS",
                "details": (
                    "Without lead-free suffix. Avoid for modern lead-free assembly."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })
    else:
        new_pn_rohs = f"YC324-{parsed['tolerance']}{parsed['packaging']}-{parsed['reel']}{parsed['value']}L"
        if new_pn_rohs not in seen:
            seen.add(new_pn_rohs)
            output.append({
                "part_number": new_pn_rohs,
                "type": "Lead-Free / RoHS Upgrade",
                "details": (
                    "With lead-free suffix. Preferred for modern assembly."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })

    # 5. Zero-ohm jumper validation (if applicable)
    if "0R" in parsed["value"] or parsed["value"].startswith("0"):
        output.append({
            "part_number": "",
            "type": "Zero-Ohm Jumper Warning",
            "details": (
                "Zero-ohm (jumper) array detected. Ensure current rating (2A per element) matches circuit requirements."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

    # 6. EXPLICIT WARNING: Do NOT suggest TC324 (Concave) substitutions
    output.append({
        "part_number": "",
        "type": "Invalid Cross-Series",
        "details": (
            "⚠️ DO NOT substitute YC324 (Convex) with TC324 (Concave). "
            "Package mismatch: Convex terminals protrude outward; Concave are recessed. "
            "Footprints are incompatible."
            + (f" | NOTE: {normalization_note}" if normalization_note else "")
        )
    })

    return output


#  test_pn = [
#         "RC0805FR-07205KL",
#         "RC0603FR-0757K6L",
#         "RC1206FR-074R99L",
#         "RC0603FR-0722KL",
#         "RC1206FR-07332KL",
#         "CC0603KRX5R7BB475",
#         "RC0402FR-0710RL",
#         "RC0402FR-0715KL",
#         "RC0402FR-0747KL",
#         "AC0402FR-0751RL",
#         "CC0402KRX5R7BB105",
#         "RC0402FR-071K2P",
#         "CC0402KRX7R7BB224",
#         "RT0603DRD07127RL",
#         "RC0603FR-0710KL",
#         "AC0201FR-0710KL",
#         "CC0201JRNPO9BN120",
#         "RC0201FR-07100RL",
#         "RC0402FR-07330KL",
#         "CC0402KRX7R7BB224"


#     ]