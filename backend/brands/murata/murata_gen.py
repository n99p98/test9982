import re
from typing import Dict, List
from brands.common import detect_series_from_rules, preprocess_placeholders, build_normalization_note

# ============================================================
# HELPER: STRIP NON-STRUCTURAL DASHES (MURATA)
# ============================================================

def strip_non_structural_dashes(part_number: str, series: str) -> str:
    """
    For Murata RFQs, trailing or repeated dashes are placeholders and should be ignored.
    Structural dashes inside the core MPN are preserved.
    """
    if series in ("GRM", "GCM", "GCD", "GRT", "BLM"):
        # Remove trailing dashes
        part_number = re.sub(r"-+$", "", part_number)
        # Remove repeated dash blocks (ERP placeholders)
        part_number = re.sub(r"-{2,}", "", part_number)
        return part_number
    return part_number


# ============================================================
# MURATA SERIES RULE DATABASE
# ============================================================

SERIES_RULES = {
    
    # ---------------- CERAMIC CAPACITORS ----------------
    "GRM": {
        "family": "capacitor",
        "description": "General Purpose Multilayer Ceramic Capacitor",
        "size_codes": {
            "03": "01005 (0.4×0.2mm)",
            "15": "0402 (1.0×0.5mm)",
            "18": "0603 (1.6×0.8mm)",
            "21": "0805 (2.0×1.25mm)",
            "31": "1206 (3.2×1.6mm)",
            "32": "1210 (3.2×2.5mm)",
            "42": "1808 (4.5×2.0mm)",
            "43": "1812 (4.5×3.2mm)",
            "55": "2220 (5.7×5.0mm)"
        },
        "voltage_codes": {
            "R6": "4V",
            "R7": "6.3V",
            "5R": "6.3V",
            "R5": "6.3V",
            "3A": "10V",
            "3D": "16V",
            "5C": "16V",
            "8R": "25V",
            "9R": "35V",
            "1H": "50V",
            "1C": "16V",
            "1E": "25V",
            "0G": "4V",
            "1A": "10V"
        },
        "dielectric_codes": {
            "5": "C0G/NP0 (±30ppm/°C)",
            "6": "X7R (±15%)",
            "7": "X5R (±15%)",
            "8": "X7S (±22%)",
            "9": "Y5V (+22%/-82%)",
            "A": "X7T (±15%)",
            "C": "X7R (±15%)",
            "U": "X6S (±22%)",
            "V": "X7U (±15%)"
        },
        "tolerance_codes": {
            "B": "±0.1pF",
            "C": "±0.25pF",
            "D": "±0.5pF",
            "F": "±1%",
            "G": "±2%",
            "J": "±5%",
            "K": "±10%",
            "M": "±20%",
            "Z": "+80%/-20%"
        },
        "packaging_codes": {
            "D": "Paper tape, 7\" reel",
            "L": "Plastic embossed tape, 7\" reel",
            "J": "Paper tape, 13\" reel",
            "E": "Plastic embossed tape, 13\" reel"
        },
        "cross_series": {
            "GCM": "Automotive grade equivalent",
            "GCD": "Soft termination equivalent"
        }
    },

    "GCM": {
        "family": "capacitor",
        "description": "Automotive Grade Multilayer Ceramic Capacitor (AEC-Q200)",
        "size_codes": {
            "15": "0402 (1.0×0.5mm)",
            "18": "0603 (1.6×0.8mm)",
            "21": "0805 (2.0×1.25mm)",
            "31": "1206 (3.2×1.6mm)",
            "32": "1210 (3.2×2.5mm)"
        },
        "voltage_codes": {
            "R7": "6.3V",
            "1H": "50V",
            "1E": "25V",
            "1C": "16V"
        },
        "dielectric_codes": {
            "5": "C0G/NP0",
            "6": "X7R",
            "7": "X5R",
            "8": "X7S"
        },
        "tolerance_codes": {
            "D": "±0.5pF",
            "J": "±5%",
            "K": "±10%"
        },
        "packaging_codes": {
            "D": "Paper tape, 7\" reel",
            "L": "Plastic embossed tape, 7\" reel",
            "J": "Paper tape, 13\" reel"
        },
        "cross_series": {
            "GRM": "General purpose equivalent"
        }
    },

    "GCD": {
        "family": "capacitor",
        "description": "Soft Termination Multilayer Ceramic Capacitor",
        "size_codes": {
            "21": "0805 (2.0×1.25mm)",
            "31": "1206 (3.2×1.6mm)",
            "32": "1210 (3.2×2.5mm)"
        },
        "voltage_codes": {
            "1H": "50V",
            "1E": "25V"
        },
        "dielectric_codes": {
            "6": "X7R",
            "7": "X5R"
        },
        "tolerance_codes": {
            "J": "±5%",
            "K": "±10%"
        },
        "packaging_codes": {
            "D": "Paper tape, 7\" reel",
            "L": "Plastic embossed tape, 7\" reel"
        },
        "cross_series": {
            "GRM": "Standard termination equivalent"
        }
    },

    "GRT": {
        "family": "capacitor",
        "description": "Automotive Infotainment and Comfort/Convenience MLCC (AEC-Q200)",
        "size_codes": {
            "15": "0402 (1.0×0.5mm)",
            "18": "0603 (1.6×0.8mm)",
            "21": "0805 (2.0×1.25mm)",
            "31": "1206 (3.2×1.6mm)",
            "32": "1210 (3.2×2.5mm)"
        },
        "height_codes": {
            "8": "0.8mm (standard)",
            "A": "1.0mm",
            "B": "1.25mm"
        },
        "dielectric_codes": {
            "R6": "X5R (85°C)",
            "C8": "X6S (105°C)",
            "R7": "X7R (125°C)"
        },
        "voltage_codes": {
            "1A": "10V",
            "1C": "16V",
            "1E": "25V",
            "1H": "50V",
            "2A": "100V"
        },
        "tolerance_codes": {
            "K": "±10%",
            "M": "±20%"
        },
        "packaging_codes": {
            "D": "Paper tape, 7\" reel",
            "L": "Plastic embossed tape, 7\" reel",
            "J": "Paper tape, 13\" reel"
        },
        "cross_series": {
            "GCM": "Safety-grade automotive equivalent/upgrade (AEC-Q200)",
            "GCD": "Mechanical upgrade: soft-termination for vibration/board-bend robustness (AEC-Q200)",
            "GRM": "General-purpose series (non-automotive downgrade risk)",
            "ZRB": "Flexi/low-acoustic-noise option for infotainment audio-sensitive designs"
        }
    },

    # ---------------- CHIP FERRITE BEADS ----------------
    "BLM": {
        "family": "ferrite_bead",
        "description": "Chip Ferrite Bead for EMI suppression",
        "size_codes": {
            "15": "0402 (1.0×0.5mm)",
            "18": "0603 (1.6×0.8mm)",
            "21": "0805 (2.0×1.25mm)",
            "31": "1206 (3.2×1.6mm)",
            "32": "1210 (3.2×2.5mm)"
        },
        "characteristic_codes": {
            "AG": "General-purpose EMI suppression",
            "PG": "Power-line optimized (low Rdc)",
            "SG": "Power-line optimized (very low Rdc)",
            "BD": "High-speed signal line optimized",
            "BB": "High-speed signal line optimized"
        },
        "electrode_codes": {
            "S": "Standard",
            "P": "Standard",
            "H": "Automotive",
            "B": "Automotive"
        },
        "category_codes": {
            "N": "Standard grade",
            "Z": "Automotive grade (AEC-Q200)"
        },
        "packaging_codes": {
            "D": "Paper tape, 7\" reel",
            "L": "Plastic embossed tape, 7\" reel",
            "J": "Paper tape, 13\" reel"
        }
    }
}


# ============================================================
# SERIES DETECTION
# ============================================================

def detect_series(part_number: str) -> str:
    """
    Detect the Murata series from the part number.
    
    Uses common helper for standard series detection.
    """
    return detect_series_from_rules(part_number, SERIES_RULES)


# ============================================================
# NORMALIZER FUNCTION
# ============================================================

def normalize_part_number(part_number: str) -> Dict:
    """
    Normalize incomplete or non-standard Murata part numbers.
    
    Examples:
    - GRM155R71C104KA88 -> GRM155R71C104KA88D (add default packaging)
    - GRM21BR71C106KE15 -> GRM21BR71C106KE15L (add default packaging)
    """
    pn = part_number.strip().upper()

    # Case 1: GRM/GCM/GCD series missing packaging code
    # Pattern: GRM[size][terminal][voltage][dielectric][capacitance][tolerance][thickness]
    # Example: GRM155R71C104KA88 (missing packaging)
    match_missing_pack = re.match(r"^(GRM|GCM|GCD)(\d{2})([A-Z0-9])([A-Z0-9]{2})([A-Z0-9]{2})(\d{3})([A-Z])([A-Z0-9]{3})$", pn)
    if match_missing_pack:
        series = match_missing_pack.group(1)
        # Default to 'D' (Paper tape, 7" reel) if packaging is missing
        normalized = f"{pn}D"
        return {
            "normalized": normalized,
            "status": "NORMALIZED",
            "note": "Packaging code missing in RFQ. Assumed D (Paper tape, 7\" reel) for normalization only."
        }

    # Case 2: GRT series missing packaging code
    # Pattern: GRT[size][height][dielectric][voltage][capacitance][tolerance][individual]
    # Example: GRT188R61H105KE13 (missing packaging)
    match_grt_missing_pack = re.match(r"^(GRT)(\d{2})([A-Z0-9])([A-Z0-9]{2})([A-Z0-9]{2})(\d{3})([A-Z])([A-Z0-9]{3})$", pn)
    if match_grt_missing_pack:
        normalized = f"{pn}D"
        return {
            "normalized": normalized,
            "status": "NORMALIZED",
            "note": "Packaging code missing in RFQ. Assumed D (Paper tape, 7\" reel) for normalization only."
        }

    # Case 3: BLM ferrite bead missing packaging code
    # Pattern: BLM[size][characteristic][impedance][electrode][category][number]
    # Example: BLM18AG601SN1 (missing packaging)
    match_blm_missing_pack = re.match(r"^(BLM)(\d{2})([A-Z]{2})(\d{3})([A-Z])([A-Z])([A-Z0-9])$", pn)
    if match_blm_missing_pack:
        normalized = f"{pn}D"
        return {
            "normalized": normalized,
            "status": "NORMALIZED",
            "note": "Packaging code missing in RFQ. Assumed D (Paper tape, 7\" reel) for normalization only."
        }

    # Case 2: Missing trailing version/spec code (rare, but possible)
    # Some older Murata parts may be missing trailing spec letters
    # We'll keep this as UNCHANGED unless we detect a specific pattern

    return {
        "normalized": pn,
        "status": "UNCHANGED",
        "note": "Part number already complete or unsupported for normalization."
    }


# ============================================================
# PARSE GRM/GCM/GCD PART NUMBER
# ============================================================

def parse_mlcc_part_number(part_number: str, series: str) -> Dict:
    """
    Parse a Murata MLCC part number into its components.
    
    Format: GRM[size][terminal][voltage][dielectric][capacitance][tolerance][thickness][packaging]
    Example: GRM155R71C104KA88D = GRM + 15 + 5 + R7 + 1C + 104 + K + A88 + D
    
    Returns dict with parsed fields or None if parsing fails.
    """
    if series in ("GRM", "GCM", "GCD"):
        # Pattern for GRM/GCM/GCD series
        # Series (3) + Size (2) + Terminal (1) + Voltage (2) + Dielectric (2) + Capacitance (3) + Tolerance (1) + Thickness (3) + Packaging (1)
        pattern = r"^(GRM|GCM|GCD)(\d{2})([A-Z0-9])([A-Z0-9]{2})([A-Z0-9]{2})(\d{3})([A-Z])([A-Z0-9]{3})([A-Z])$"

        match = re.match(pattern, part_number)
        if not match:
            return None

        series_code, size, terminal, voltage, dielectric, capacitance, tolerance, thickness, packaging = match.groups()

        # Dielectric lookup uses the second character for these series coding tables.
        dielectric_code = dielectric[1]
        rules = SERIES_RULES[series_code]

        return {
            "series": series_code,
            "size": size,
            "size_desc": rules["size_codes"].get(size, f"Size code {size}"),
            "terminal": terminal,
            "voltage": voltage,
            "voltage_desc": rules["voltage_codes"].get(voltage, f"Voltage code {voltage}"),
            "dielectric": dielectric,
            "dielectric_desc": rules["dielectric_codes"].get(dielectric_code, f"Dielectric {dielectric}"),
            "capacitance": capacitance,
            "tolerance": tolerance,
            "tolerance_desc": rules["tolerance_codes"].get(tolerance, f"Tolerance {tolerance}"),
            "thickness": thickness,
            "packaging": packaging,
            "packaging_desc": rules["packaging_codes"].get(packaging, f"Packaging {packaging}")
        }

    if series == "GRT":
        # GRT format:
        # Series (3) + Size (2) + Height (1) + Dielectric (2) + Voltage (2) + Capacitance (3) + Tolerance (1) + Individual (3) + Packaging (1)
        pattern = r"^(GRT)(\d{2})([A-Z0-9])([A-Z0-9]{2})([A-Z0-9]{2})(\d{3})([A-Z])([A-Z0-9]{3})([A-Z])$"
        match = re.match(pattern, part_number)
        if not match:
            return None

        series_code, size, height, dielectric, voltage, capacitance, tolerance, individual, packaging = match.groups()
        rules = SERIES_RULES[series_code]

        return {
            "series": series_code,
            "size": size,
            "size_desc": rules["size_codes"].get(size, f"Size code {size}"),
            "height": height,
            "height_desc": rules["height_codes"].get(height, f"Height code {height}"),
            "dielectric": dielectric,
            "dielectric_desc": rules["dielectric_codes"].get(dielectric, f"Dielectric code {dielectric}"),
            "voltage": voltage,
            "voltage_desc": rules["voltage_codes"].get(voltage, f"Voltage code {voltage}"),
            "capacitance": capacitance,
            "tolerance": tolerance,
            "tolerance_desc": rules["tolerance_codes"].get(tolerance, f"Tolerance {tolerance}"),
            "individual": individual,
            "packaging": packaging,
            "packaging_desc": rules["packaging_codes"].get(packaging, f"Packaging {packaging}")
        }

    return None


def parse_blm_part_number(part_number: str) -> Dict:
    """
    Parse Murata BLM ferrite bead part numbers.

    Format: BLM[size][characteristic][impedance][electrode][category][number][packaging]
    Example: BLM18AG601SN1D
    """
    pattern = r"^(BLM)(\d{2})([A-Z]{2})(\d{3})([A-Z])([A-Z])([A-Z0-9])([A-Z])$"
    match = re.match(pattern, part_number)
    if not match:
        return None

    series, size, characteristic, impedance, electrode, category, number, packaging = match.groups()
    rules = SERIES_RULES[series]

    return {
        "series": series,
        "size": size,
        "size_desc": rules["size_codes"].get(size, f"Size code {size}"),
        "characteristic": characteristic,
        "characteristic_desc": rules["characteristic_codes"].get(characteristic, f"Characteristic {characteristic}"),
        "impedance": impedance,
        "electrode": electrode,
        "electrode_desc": rules["electrode_codes"].get(electrode, f"Electrode {electrode}"),
        "category": category,
        "category_desc": rules["category_codes"].get(category, f"Category {category}"),
        "number": number,
        "packaging": packaging,
        "packaging_desc": rules["packaging_codes"].get(packaging, f"Packaging {packaging}")
    }


def _decode_impedance_code(code: str) -> int:
    """Decode 3-digit impedance code XYM as XY * 10^M (ohms at 100MHz)."""
    if not re.match(r"^\d{3}$", code):
        return None
    sig = int(code[:2])
    mul = int(code[2])
    return sig * (10 ** mul)


def _encode_impedance_ohms(ohms: int) -> str:
    """Encode ohms into Murata-like 3-digit impedance code when representable."""
    if ohms <= 0:
        return None
    for mul in range(0, 10):
        divisor = 10 ** mul
        if ohms % divisor == 0:
            sig = ohms // divisor
            if 10 <= sig <= 99:
                return f"{sig:02d}{mul}"
    return None


def _preferred_impedance_neighbors(target_ohms: int) -> List[int]:
    """
    Return nearest lower/higher E24-ish impedance values around target within +/-25% window.
    """
    bases = [10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91]
    min_ohms = int(target_ohms * 0.75)
    max_ohms = int(target_ohms * 1.25)

    candidates = []
    for exp in range(0, 5):
        scale = 10 ** exp
        for b in bases:
            val = b * scale
            if min_ohms <= val <= max_ohms:
                candidates.append(val)

    if not candidates:
        return []

    lower = [v for v in candidates if v < target_ohms]
    upper = [v for v in candidates if v > target_ohms]
    result = []
    if lower:
        # Choose lower value near the lower edge of the acceptable window.
        result.append(min(lower, key=lambda v: abs(v - min_ohms)))
    if upper:
        # Choose upper value near the upper edge of the acceptable window.
        result.append(min(upper, key=lambda v: abs(v - max_ohms)))
    return result


# ============================================================
# MAIN CONTROLLER
# ============================================================

def generate_substitutions(part_number: str) -> Dict:
    """
    Generate packaging and electrical substitutions for Murata parts.
    
    Returns:
        Dict containing series, substitutions list, and normalization info
    """
    # Preprocess placeholders (wildcards, dashes, etc.)
    ph = preprocess_placeholders(part_number)
    part_number = ph["cleaned"]

    # Value wildcard / truncated value guard (unsafe to substitute)
    if re.match(r".*[A-Z]\d*$", part_number) and part_number.endswith(tuple(["-", "*"])):
        return {
            "series": detect_series(part_number),
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": "Incomplete MPN: Value or electrical parameters are wildcarded or truncated."
                }
            ],
            "normalization": {
                "normalized": part_number,
                "status": "INCOMPLETE",
                "note": "Electrical value incomplete or wildcarded."
            }
        }

    # Normalize part number
    norm = normalize_part_number(part_number)
    part_number = norm["normalized"]

    # Build combined normalization note
    normalization_note = build_normalization_note(ph, norm)

    # Detect series
    series = detect_series(part_number)

    # Remove non-structural dashes if needed
    part_number = strip_non_structural_dashes(part_number, series)

    if series == "UNKNOWN":
        return {
            "series": "UNKNOWN",
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": "Unsupported or unknown Murata series."
                }
            ],
            "normalization": norm
        }

    family = SERIES_RULES[series]["family"]

    if family == "capacitor":
        parsed = parse_mlcc_part_number(part_number, series)
        if not parsed:
            return {
                "series": series,
                "substitutions": [
                    {
                        "part_number": "",
                        "type": "Invalid MPN",
                        "details": "Incomplete or wrong MPN: Unable to parse Murata MLCC format."
                    }
                ],
                "normalization": norm
            }
        subs = capacitor_substitutions(part_number, series, normalization_note)
    elif family == "ferrite_bead":
        parsed = parse_blm_part_number(part_number)
        if not parsed:
            return {
                "series": series,
                "substitutions": [
                    {
                        "part_number": "",
                        "type": "Invalid MPN",
                        "details": "Incomplete or wrong MPN: Unable to parse Murata BLM ferrite-bead format."
                    }
                ],
                "normalization": norm
            }
        subs = ferrite_bead_substitutions(part_number, normalization_note)
    else:
        subs = []

    return {
        "series": series,
        "substitutions": subs,
        "normalization": norm
    }


# ============================================================
# CAPACITOR SUBSTITUTIONS (GRM/GCM/GCD)
# ============================================================

def capacitor_substitutions(part_number: str, series: str, normalization_note: str = None) -> List[Dict]:
    """
    Generate packaging and cross-series substitutions for Murata MLCCs.
    """
    output = []
    rules = SERIES_RULES[series]
    
    # Parse the part number
    parsed = parse_mlcc_part_number(part_number, series)
    if not parsed:
        # If parsing fails, return empty list
        return []
    
    # Get the base part (everything except packaging code)
    base = part_number[:-1]
    original_packaging = parsed["packaging"]
    
    # Generate packaging substitutions
    for pack_code, pack_desc in rules["packaging_codes"].items():
        new_pn = f"{base}{pack_code}"
        
        sub_type = "Original" if pack_code == original_packaging else "Packaging Substitute"
        
        details = pack_desc
        if normalization_note:
            details += f" | NOTE: {normalization_note}"
        
        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": details
        })

    # GRT-specific substitutions: dielectric stability, voltage headroom, tolerance options,
    # and controlled automotive cross-series suggestions.
    if series == "GRT":
        # Dielectric stability ladder: X5R -> X6S -> X7R.
        dielectric_upgrade_map = {
            "R6": ["C8", "R7"],
            "C8": ["R7"],
            "R7": []
        }
        current_dielectric = parsed["dielectric"]
        for new_dielectric in dielectric_upgrade_map.get(current_dielectric, []):
            new_pn = (
                part_number[:6]
                + new_dielectric
                + part_number[8:]
            )
            output.append({
                "part_number": new_pn,
                "type": "Stability Upgrade",
                "details": (
                    "Dielectric upgrade. Improved capacitance stability at higher operating temperatures."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })

        # Voltage upgrade ladder (subject to mechanical/height validation).
        voltage_rank = {"1A": 10, "1C": 16, "1E": 25, "1H": 50, "2A": 100}
        current_voltage = parsed["voltage"]
        current_v = voltage_rank.get(current_voltage)
        if current_v is not None:
            for v_code, v_value in voltage_rank.items():
                if v_value > current_v:
                    new_pn = part_number[:8] + v_code + part_number[10:]
                    output.append({
                        "part_number": new_pn,
                        "type": "Voltage Upgrade",
                        "details": (
                            "Higher voltage headroom substitute. Verify height/mechanical fit versus original profile."
                            + (f" | NOTE: {normalization_note}" if normalization_note else "")
                        )
                    })

        # Tolerance swap K <-> M for fit checks.
        tolerance_swap = {"K": "M", "M": "K"}
        current_tol = parsed["tolerance"]
        if current_tol in tolerance_swap:
            new_tol = tolerance_swap[current_tol]
            new_pn = part_number[:13] + new_tol + part_number[14:]
            output.append({
                "part_number": new_pn,
                "type": "Tolerance Swap",
                "details": (
                    f"Tolerance changed from {current_tol} to {new_tol}. Check circuit sensitivity."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })

        # Automotive-safe vertical suggestion: GRT -> GCM (preferred).
        output.append({
            "part_number": part_number.replace("GRT", "GCM", 1),
            "type": "Safety Upgrade",
            "details": (
                "Preferred automotive upgrade path to GCM (powertrain/safety grade, AEC-Q200)."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

        # Mechanical robustness suggestion: GRT -> GCD.
        output.append({
            "part_number": part_number.replace("GRT", "GCD", 1),
            "type": "Mechanical Upgrade",
            "details": (
                "Deflection/vibration upgrade: GCD soft termination reduces crack risk from PCB bending."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

        # Optional low-noise option for audio-sensitive infotainment.
        output.append({
            "part_number": part_number.replace("GRT", "ZRB", 1),
            "type": "Low-Noise Option",
            "details": (
                "Flexi-term/low-acoustic-noise option for audio paths. Validate exact catalog availability."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

        # Explicitly include GRM only as risky/non-automotive fallback.
        output.append({
            "part_number": part_number.replace("GRT", "GRM", 1),
            "type": "Non-automotive Downgrade",
            "details": (
                "General-purpose downgrade. Use only for non-automotive applications requiring no AEC-Q200 compliance."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

        return output
    
    # Generate cross-series electrical equivalents
    for cross_series, cross_desc in rules["cross_series"].items():
        # Automotive safety guard:
        # Do not silently downgrade automotive parts
        if series == "GCM" and cross_series == "GRM":
            output.append({
                "part_number": part_number.replace(series, cross_series, 1),
                "type": "Electrical Equivalent (Non-automotive)",
                "details": (
                    f"{cross_desc}. Automotive-to-commercial downgrade requires approval."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })
            continue

        # Standard cross-series equivalent
        cross_pn = part_number.replace(series, cross_series, 1)

        cross_rules = SERIES_RULES.get(cross_series)
        if cross_rules and original_packaging in cross_rules["packaging_codes"]:
            output.append({
                "part_number": cross_pn,
                "type": "Electrical Equivalent",
                "details": (
                    f"{cross_desc}"
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })
    
    return output


def ferrite_bead_substitutions(part_number: str, normalization_note: str = None) -> List[Dict]:
    """
    Generate substitutions for Murata BLM ferrite beads.

    Focuses on impedance window, current-safe/application-safe family substitutions,
    packaging options, and automotive grade upgrades.
    """
    parsed = parse_blm_part_number(part_number)
    if not parsed:
        return []

    output = []
    rules = SERIES_RULES["BLM"]

    # Base layout indexes for BLM: BLM + size(2) + char(2) + imp(3) + electrode(1) + category(1) + number(1) + pkg(1)
    # Slices on full part number:
    # char: [5:7], imp: [7:10], electrode:[10], category:[11], number:[12], pkg:[13]

    # Packaging substitutions
    base = part_number[:-1]
    original_packaging = parsed["packaging"]
    for pack_code, pack_desc in rules["packaging_codes"].items():
        new_pn = f"{base}{pack_code}"
        sub_type = "Original" if pack_code == original_packaging else "Packaging Substitute"
        details = pack_desc
        if normalization_note:
            details += f" | NOTE: {normalization_note}"
        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": details
        })

    # Impedance-window substitutes (+/-25%, nearest lower/higher preferred values)
    current_imp_code = parsed["impedance"]
    current_ohms = _decode_impedance_code(current_imp_code)
    if current_ohms:
        for imp_ohms in _preferred_impedance_neighbors(current_ohms):
            imp_code = _encode_impedance_ohms(imp_ohms)
            if not imp_code or imp_code == current_imp_code:
                continue
            new_pn = part_number[:7] + imp_code + part_number[10:]
            output.append({
                "part_number": new_pn,
                "type": "Impedance Shift",
                "details": (
                    "Impedance variance within acceptable EMI tolerance. Verify suppression performance at the target noise frequency."
                    + (f" | NOTE: {normalization_note}" if normalization_note else "")
                )
            })

    # Application/current-safe characteristic substitutions
    char_code = parsed["characteristic"]

    if char_code == "AG":
        # AG -> PG as power-line oriented upgrade
        new_pn = part_number[:5] + "PG" + part_number[7:]
        output.append({
            "part_number": new_pn,
            "type": "Application Upgrade",
            "details": (
                "AG to PG for power rails: lower-Rdc oriented material and typically safer current headroom."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

    if char_code in ("AG", "PG"):
        # SG family suggestion for stronger power-line behavior
        new_pn = part_number[:5] + "SG" + part_number[7:]
        output.append({
            "part_number": new_pn,
            "type": "Power Upgrade",
            "details": (
                "SG option for lower Rdc and stronger power-line margin."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

    if char_code == "PG":
        # PG -> AG should be treated as risk due to possible current/Rdc regression
        new_pn = part_number[:5] + "AG" + part_number[7:]
        output.append({
            "part_number": new_pn,
            "type": "Current Downgrade Risk",
            "details": (
                "Potential lower current margin and higher Rdc. Verify Isub >= Iorig and check voltage-drop risk."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

    if char_code == "BD":
        # Keep high-speed intent; never suggest AG for BD use-cases.
        new_pn = part_number[:5] + "BB" + part_number[7:]
        output.append({
            "part_number": new_pn,
            "type": "High-Speed Equivalent",
            "details": (
                "BD/BB family preserved for high-speed lines. Do not downgrade to AG on data interfaces."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

    # Automotive grade upgrades: N -> Z and optional automotive electrode S/P -> H
    if parsed["category"] == "N":
        new_pn = part_number[:11] + "Z" + part_number[12:]
        output.append({
            "part_number": new_pn,
            "type": "Grade Upgrade",
            "details": (
                "Category N to Z upgrade for automotive qualification (AEC-Q200)."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

    if parsed["electrode"] in ("S", "P"):
        new_pn = part_number[:10] + "H" + part_number[11:]
        output.append({
            "part_number": new_pn,
            "type": "Automotive Electrode Upgrade",
            "details": (
                "Standard electrode to automotive electrode upgrade. Validate exact catalog availability."
                + (f" | NOTE: {normalization_note}" if normalization_note else "")
            )
        })

    # Rdc risk warning trigger for known potentially worse power-line substitutions
    # when AG is suggested against PG/SG intent.
    if char_code in ("PG", "SG"):
        output.append({
            "part_number": "",
            "type": "Warning",
            "details": "Potential voltage drop on power rail if substitute Rdc increases by >20%. Verify load current requirements."
        })

    return output
