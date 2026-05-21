import re
from typing import Dict, List
from brands.common import detect_series_from_rules

# ============================================================
# HELPER: STRIP NON-STRUCTURAL DASHES (VISHAY)
# ============================================================

def strip_non_structural_dashes(part_number: str, series: str) -> str:
    # Vishay MPNs are generally structurally strict
    return part_number


# ============================================================
# PLACEHOLDER / RFQ PRE-NORMALIZATION CLEANER
# ============================================================

def preprocess_placeholders(part_number: str) -> Dict:
    raw = part_number.strip().upper()

    # Normalize unicode dashes
    raw = raw.replace("–", "-").replace("—", "-")

    # Wildcard characters treated as placeholders
    if "*" in raw or "?" in raw:
        return {
            "cleaned": re.sub(r"[\*\?]", "", raw),
            "status": "PLACEHOLDER",
            "note": "Wildcard '*' or '?' detected in RFQ. Treated as unspecified fields."
        }

    # Multiple underscores used as placeholders
    if re.search(r"_+", raw):
        cleaned = re.sub(r"_+", "", raw)
        return {
            "cleaned": cleaned,
            "status": "PLACEHOLDER",
            "note": "Underscore placeholder(s) detected. Treated as unspecified fields."
        }

    # Repeated dash placeholders (ERP / fixed-width)
    if re.search(r"-{2,}", raw):
        cleaned = re.sub(r"-{2,}", "-", raw)
        return {
            "cleaned": cleaned,
            "status": "PLACEHOLDER",
            "note": "Repeated dash placeholders detected. Treated as unspecified fields."
        }

    # Trailing dash placeholder
    if raw.endswith("-"):
        return {
            "cleaned": raw[:-1],
            "status": "PLACEHOLDER",
            "note": "Trailing dash detected. Incomplete PN."
        }

    # Leading dash placeholder
    if raw.startswith("-"):
        return {
            "cleaned": raw.lstrip("-"),
            "status": "PLACEHOLDER",
            "note": "Leading dash detected. Context-based PN."
        }

    return {
        "cleaned": raw,
        "status": "UNCHANGED",
        "note": None
    }


# ============================================================
# VISHAY SERIES RULE DATABASE
# ============================================================

SERIES_RULES = {

    # ---------------- RESISTORS ----------------
    "CRCW": {
        "family": "resistor",
        "packaging_codes": {
            "EA": "Lead-free (Pb-free), Paper tape 7\"",
            "EB": "Lead-free (Pb-free), Paper tape 13\"",
            "ED": "Lead-free (Pb-free), Embossed tape 7\"",
            "EE": "Lead-free (Pb-free), Embossed tape 13\"",
            "TA": "SnPb termination, Paper tape 7\" (Legacy)",
            "TB": "SnPb termination, Paper tape 13\" (Legacy)",
            "TC": "SnPb termination, Embossed tape 7\" (Legacy)"
        },
        "tolerance_codes": {
            "D": "±0.5%",
            "F": "±1%",
            "J": "±5%"
        },
        "tolerance_hierarchy": ["D", "F", "J"],  # best to worst
        "tcr_codes": {
            "K": "±100 ppm/°C",
            "N": "±200 ppm/°C"
        },
        "tcr_hierarchy": ["K", "N"],  # best to worst
        "cross_series": {
            "CRCW-HP": "High power variant (increased pulse load capability)"
        }
    },

    "MMA": {
        "family": "melf",
        "product_line": "MMA",
        "description": "Mini MELF resistor (0204 size only)",
        "size_constraint": "0204",  # MMA is exclusively for 0204
        "packaging_codes": {
            "B": "Blister tape (standard for pick-and-place)",
            "A": "Ammo pack (fan-fold)",
            "T": "Tape & reel"
        },
        "reel_codes": {
            "300": "3k reel (standard)",
            "000": "Bulk/Special order",
            "500": "5k reel"
        },
        "tolerance_codes": {
            "B": "±0.1%",
            "D": "±0.5%",
            "F": "±1%",
            "G": "±2%",
            "J": "±5%"
        },
        "tolerance_hierarchy": ["B", "D", "F", "G", "J"],  # best to worst
        "tcr_codes": {
            "A": "±15 ppm/°C (Best)",
            "B": "±25 ppm/°C",
            "C": "±50 ppm/°C (Standard)"
        },
        "tcr_hierarchy": ["A", "B", "C"],  # best to worst
        "characteristic_codes": {
            "C": "Professional grade",
            "E": "Precision/High-stability variant"
        },
        "cross_series": {
            "SMM": "High pulse/surge capability variant"
        }
    },

    "MMB": {
        "family": "melf",
        "product_line": "MMB",
        "description": "Standard MELF resistor (0207 size only)",
        "size_constraint": "0207",  # MMB is exclusively for 0207
        "packaging_codes": {
            "B": "Blister tape (standard for pick-and-place)",
            "A": "Ammo pack (fan-fold)",
            "T": "Tape & reel"
        },
        "reel_codes": {
            "300": "3k reel (standard)",
            "000": "Bulk/Special order",
            "200": "2k reel",
            "500": "5k reel"
        },
        "tolerance_codes": {
            "B": "±0.1%",
            "D": "±0.5%",
            "F": "±1%",
            "G": "±2%",
            "J": "±5%"
        },
        "tolerance_hierarchy": ["B", "D", "F", "G", "J"],
        "tcr_codes": {
            "A": "±15 ppm/°C (Best)",
            "B": "±25 ppm/°C",
            "C": "±50 ppm/°C (Standard)"
        },
        "tcr_hierarchy": ["A", "B", "C"],
        "characteristic_codes": {
            "C": "Professional grade",
            "E": "Precision/High-stability variant"
        },
        "cross_series": {
            "SMM": "High pulse/surge capability variant"
        }
    },

    "MMU": {
        "family": "melf",
        "product_line": "MMU",
        "description": "Micro MELF resistor (0102 size only)",
        "size_constraint": "0102",  # MMU is exclusively for 0102
        "packaging_codes": {
            "B": "Blister tape (standard for pick-and-place)",
            "A": "Ammo pack (fan-fold)",
            "T": "Tape & reel"
        },
        "reel_codes": {
            "300": "3k reel (standard)",
            "000": "Bulk/Special order",
            "500": "5k reel"
        },
        "tolerance_codes": {
            "B": "±0.1%",
            "D": "±0.5%",
            "F": "±1%",
            "G": "±2%",
            "J": "±5%"
        },
        "tolerance_hierarchy": ["B", "D", "F", "G", "J"],
        "tcr_codes": {
            "A": "±15 ppm/°C (Best)",
            "B": "±25 ppm/°C",
            "C": "±50 ppm/°C (Standard)"
        },
        "tcr_hierarchy": ["A", "B", "C"],
        "characteristic_codes": {
            "C": "Professional grade",
            "E": "Precision/High-stability variant"
        },
        "cross_series": {
            "SMM": "High pulse/surge capability variant"
        }
    },

    "SMM": {
        "family": "melf",
        "product_line": "SMM",
        "description": "High pulse/surge MELF resistor (supports 0102/0204/0207)",
        "size_constraint": None,  # SMM supports multiple sizes
        "packaging_codes": {
            "B": "Blister tape (standard for pick-and-place)",
            "A": "Ammo pack (fan-fold)",
            "T": "Tape & reel"
        },
        "reel_codes": {
            "300": "3k reel (standard)",
            "000": "Bulk/Special order",
            "500": "5k reel"
        },
        "tolerance_codes": {
            "B": "±0.1%",
            "D": "±0.5%",
            "F": "±1%",
            "G": "±2%",
            "J": "±5%"
        },
        "tolerance_hierarchy": ["B", "D", "F", "G", "J"],
        "tcr_codes": {
            "A": "±15 ppm/°C (Best)",
            "B": "±25 ppm/°C",
            "C": "±50 ppm/°C (Standard)"
        },
        "tcr_hierarchy": ["A", "B", "C"],
        "characteristic_codes": {
            "C": "Professional grade",
            "E": "Precision/High-stability variant"
        },
        "cross_series": {
            "MMA": "Mini MELF (0204 only, standard pulse capability)",
            "MMB": "Standard MELF (0207 only, standard pulse capability)",
            "MMU": "Micro MELF (0102 only, standard pulse capability)"
        }
    },

    # ---------------- CAPACITORS ----------------
    "VJ": {
        "family": "capacitor",
        "packaging_codes": {
            "T": "Tape & reel",
            "E3": "Tape & reel (RoHS)"
        },
        "cross_series": {}
    },

    # ---------------- INDUCTORS ----------------
    "IHLP": {
        "family": "inductor",
        "packaging_codes": {
            "ER": "Lead-free tape & reel (standard)",
            "EK": "Lead-free tape & reel (high quantity)",
            "EE": "Lead-free tape & reel (alternate)"
        },
        "tolerance_codes": {
            "K": "±10%",
            "L": "±15%",
            "M": "±20%"
        },
        "tolerance_hierarchy": ["K", "L", "M"],  # best to worst
        "series_codes": {
            # Commercial grades
            "01": "Commercial, 125°C",
            "11": "Commercial, 125°C",
            "51": "Commercial, 155°C (High Temp)",
            "81": "Commercial, 180°C (Ultra High Temp)",
            # Automotive grades (AEC-Q200)
            "A1": "Automotive, 125°C (AEC-Q200)",
            "1A": "Automotive, 125°C (AEC-Q200)",
            "5A": "Automotive, 155°C (AEC-Q200)",
            "8A": "Automotive, 180°C (AEC-Q200)"
        },
        "series_upgrades": {
            # Commercial thermal upgrades
            "01": ["11", "51", "81"],
            "11": ["51", "81"],
            "51": ["81"],
            # Automotive thermal upgrades
            "A1": ["5A", "8A"],
            "1A": ["5A", "8A"],
            "5A": ["8A"],
            # Commercial to Automotive
            "01": ["A1"],
            "11": ["1A"],
            "51": ["5A"],
            "81": ["8A"]
        },
        "profile_codes": {
            "AB": "1.2mm height",
            "BZ": "2.0mm height",
            "CZ": "3.0mm height",
            "DZ": "4.0mm height",
            "EZ": "5.0mm height"
        },
        "cross_series": {}
    },

    # ---------------- VARISTORS ----------------
    "VDR": {
        "family": "mov",
        "packaging_codes": {
            "TR": "Tape & reel"
        },
        "cross_series": {}
    }
}


# ============================================================
# SERIES DETECTION
# ============================================================

def detect_series(part_number: str) -> str:
    return detect_series_from_rules(part_number, SERIES_RULES)


# ============================================================
# NORMALIZER
# ============================================================

def normalize_part_number(part_number: str) -> Dict:
    pn = part_number.strip().upper()

    # CRCW series: Full format is CRCW + SIZE(4) + VALUE(4) + TOL(1) + TCR(1) + PKG(2) [+ HP]
    # Check if packaging code is missing (should be 16 chars minimum without HP)
    if pn.startswith("CRCW") and not pn.endswith("HP"):
        # Remove HP suffix temporarily if present for length check
        base_pn = pn.replace("-HP", "")
        if len(base_pn) == 14:  # Missing 2-char packaging code
            return {
                "normalized": f"{base_pn}EA",
                "status": "NORMALIZED",
                "note": "Packaging code missing. Defaulted to EA (Lead-free, Paper tape 7\")."
            }

    return {
        "normalized": pn,
        "status": "UNCHANGED",
        "note": None
    }


# ============================================================
# MAIN CONTROLLER
# ============================================================

def generate_substitutions(part_number: str) -> Dict:
    ph = preprocess_placeholders(part_number)
    part_number = ph["cleaned"]

    if ph["status"] == "PLACEHOLDER":
        return {
            "series": detect_series(part_number),
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": f"Incomplete MPN: {ph.get('note', 'Placeholder detected.')}"
                }
            ],
            "normalization": {
                "normalized": part_number,
                "status": "INCOMPLETE",
                "note": ph.get("note")
            }
        }

    norm = normalize_part_number(part_number)
    part_number = norm["normalized"]

    series = detect_series(part_number)

    if series == "UNKNOWN":
        return {
            "series": "UNKNOWN",
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": "Unsupported or unknown Vishay series."
                }
            ],
            "normalization": norm
        }

    family = SERIES_RULES[series]["family"]

    if family == "resistor":
        subs = resistor_substitutions(part_number, series)
    elif family == "melf":
        subs = resistor_substitutions(part_number, series)  # MELF is handled in resistor_substitutions
    elif family == "capacitor":
        subs = capacitor_substitutions(part_number, series)
    elif family == "inductor":
        subs = inductor_substitutions(part_number, series)
    elif family == "mov":
        subs = mov_substitutions(part_number, series)
    else:
        subs = []

    if not subs:
        return {
            "series": series,
            "substitutions": [
                {
                    "part_number": "",
                    "type": "Invalid MPN",
                    "details": "Incomplete or wrong MPN: Unable to parse Vishay format."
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

def resistor_substitutions(part_number: str, series: str) -> List[Dict]:
    rules = SERIES_RULES[series]
    output = []

    # Special handling for CRCW series with detailed substitution rules
    if series == "CRCW":
        return crcw_resistor_substitutions(part_number, rules)

    # Special handling for MELF family (MMA, MMB, MMU, SMM)
    if rules.get("family") == "melf":
        return melf_resistor_substitutions(part_number, series, rules)

    # Generic resistor substitution for other series
    base = re.sub(r"(T|E3)$", "", part_number)

    for code, desc in rules["packaging_codes"].items():
        new_pn = f"{base}{code}"
        sub_type = "Original" if new_pn == part_number else "Packaging Substitute"

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": desc
        })

    return output


def melf_resistor_substitutions(part_number: str, series: str, rules: Dict) -> List[Dict]:
    """
    Generate MELF substitutions based on Vishay MELF part number structure:
    PRODUCT(3) + SIZE(4) + TCR(1) + CHAR(1) + VALUE(4) + TOL(1) + PKG(1) + REEL(3)
    Example: MMA02040C1001FB300 or SMM02040C1001FB300
    Position 8 (TCR tens digit): Combined with position 9 for TCR value
    Position 9: Can be TCR code (A/B/C) or Characteristic (C/E for stability)
    """
    output = []
    seen = set()

    # Parse MELF part number: PRODUCT(3) + SIZE(4) + TCR(1) + CHAR(1) + VALUE(4) + TOL(1) + PKG(1) + REEL(3)
    match = re.match(r"([A-Z]{3})(\d{4})([0-9])([A-Z])([0-9]{4})([A-Z])([A-Z])(\d{3})$", part_number)
    if not match:
        # Fallback: Invalid format
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": "Invalid MELF part number format. Expected: PRODUCT(3) + SIZE(4) + TCR(1) + CHAR(1) + VALUE(4) + TOL(1) + PKG(1) + REEL(3)"
        }]

    product_line, size, tcr_tens, orig_char, value, orig_tol, orig_pkg, orig_reel = match.groups()

    # Validate size constraint for product line
    size_constraint = rules.get("size_constraint")
    if size_constraint and size != size_constraint:
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": f"Invalid size '{size}' for {product_line} series. {product_line} is exclusively for {size_constraint} size."
        }]

    # Validate codes
    if orig_tol not in rules["tolerance_codes"]:
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": f"Unknown tolerance '{orig_tol}' code"
        }]
    
    # Position 9 can be TCR code (A, B, C) or characteristic (C, E)
    is_tcr_code = orig_char in rules.get("tcr_codes", {})
    is_characteristic = orig_char in rules.get("characteristic_codes", {})
    
    if not is_tcr_code and not is_characteristic:
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": f"Unknown position 9 code '{orig_char}' (expected TCR or characteristic code)"
        }]

    # === METHOD A: PACKAGING SUBSTITUTIONS (same electrical specs) ===
    for pkg_code, pkg_desc in rules["packaging_codes"].items():
        for reel_code, reel_desc in rules["reel_codes"].items():
            new_pn = f"{product_line}{size}{tcr_tens}{orig_char}{value}{orig_tol}{pkg_code}{reel_code}"
            
            if new_pn in seen:
                continue
            seen.add(new_pn)

            sub_type = "Original" if new_pn == part_number else "Packaging Substitute"
            details = f"{pkg_desc}, {reel_desc}"

            output.append({
                "part_number": new_pn,
                "type": sub_type,
                "details": details
            })

    # === METHOD B: TOLERANCE UPGRADES (tighter tolerance) ===
    tol_hierarchy = rules["tolerance_hierarchy"]
    orig_tol_index = tol_hierarchy.index(orig_tol)

    for tighter_tol in tol_hierarchy[:orig_tol_index]:  # Only tighter tolerances
        new_pn = f"{product_line}{size}{tcr_tens}{orig_char}{value}{tighter_tol}{orig_pkg}{orig_reel}"
        
        if new_pn in seen:
            continue
        seen.add(new_pn)

        tol_desc = rules["tolerance_codes"][tighter_tol]
        output.append({
            "part_number": new_pn,
            "type": "Electrical Upgrade",
            "details": f"Tolerance upgrade: {rules['tolerance_codes'][orig_tol]} → {tol_desc}"
        })

    # === METHOD C: TCR UPGRADES (Position 9 - TCR code) ===
    if is_tcr_code:
        tcr_hierarchy = rules["tcr_hierarchy"]
        orig_tcr_index = tcr_hierarchy.index(orig_char)
        
        # TCR upgrades: C (50ppm) → B (25ppm) → A (15ppm)
        for better_tcr in tcr_hierarchy[:orig_tcr_index]:
            new_pn = f"{product_line}{size}{tcr_tens}{better_tcr}{value}{orig_tol}{orig_pkg}{orig_reel}"
            
            if new_pn in seen:
                continue
            seen.add(new_pn)

            tcr_desc = rules["tcr_codes"][better_tcr]
            output.append({
                "part_number": new_pn,
                "type": "Electrical Upgrade",
                "details": f"TCR upgrade: {rules['tcr_codes'][orig_char]} → {tcr_desc}"
            })

    # === METHOD D: CHARACTERISTIC UPGRADES (Position 9 - Stability) ===
    # If current is C (Professional), can upgrade to E (Precision/High-stability)
    if is_characteristic and orig_char == "C" and "E" in rules.get("characteristic_codes", {}):
        new_pn = f"{product_line}{size}{tcr_tens}E{value}{orig_tol}{orig_pkg}{orig_reel}"
        
        if new_pn not in seen:
            seen.add(new_pn)
            output.append({
                "part_number": new_pn,
                "type": "Electrical Upgrade",
                "details": f"Stability upgrade: {rules['characteristic_codes']['C']} → {rules['characteristic_codes']['E']}"
            })

    # === METHOD E: COMBINED TOLERANCE + TCR UPGRADES ===
    if is_tcr_code:
        tcr_hierarchy = rules["tcr_hierarchy"]
        orig_tcr_index = tcr_hierarchy.index(orig_char)
        
        for tighter_tol in tol_hierarchy[:orig_tol_index]:
            for better_tcr in tcr_hierarchy[:orig_tcr_index]:
                new_pn = f"{product_line}{size}{tcr_tens}{better_tcr}{value}{tighter_tol}{orig_pkg}{orig_reel}"
                
                if new_pn in seen:
                    continue
                seen.add(new_pn)

                output.append({
                    "part_number": new_pn,
                    "type": "Electrical Upgrade",
                    "details": f"Tolerance: {rules['tolerance_codes'][tighter_tol]}, TCR: {rules['tcr_codes'][better_tcr]}"
                })

    # === METHOD F: SMM CROSS-SERIES (Pulse/Surge Upgrade) ===
    if product_line != "SMM" and "SMM" in SERIES_RULES:
        smm_pn = f"SMM{size}{tcr_tens}{orig_char}{value}{orig_tol}{orig_pkg}{orig_reel}"
        output.append({
            "part_number": smm_pn,
            "type": "Series Upgrade",
            "details": "SMM series: High pulse/surge capability variant (same footprint)"
        })

    # === METHOD G: SIZE CROSS-REFERENCE (with strict product line constraints) ===
    # Size changes must respect product line constraints:
    # 0102 (MMU) ↔ 0204 (MMA) ↔ 0207 (MMB), or any size with SMM
    size_transitions = {
        "0102": [("0204", "MMA", "larger")],
        "0204": [("0102", "MMU", "smaller"), ("0207", "MMB", "larger")],
        "0207": [("0204", "MMA", "smaller")]
    }
    
    if size in size_transitions:
        for new_size, target_product, direction in size_transitions[size]:
            # Only substitute if target product line exists
            if target_product in SERIES_RULES:
                new_pn = f"{target_product}{new_size}{tcr_tens}{orig_char}{value}{orig_tol}{orig_pkg}{orig_reel}"
                
                if new_pn not in seen:
                    seen.add(new_pn)
                    
                    warning = f"{target_product} series, size {direction}: {size} → {new_size}"
                    if direction == "smaller":
                        warning += " | WARNING: Smaller footprint requires PCB redesign. Verify power rating compatibility."
                    else:
                        warning += " | WARNING: Larger footprint requires PCB redesign."
                    
                    output.append({
                        "part_number": new_pn,
                        "type": "Size Substitute",
                        "details": warning
                    })

    # === METHOD H: PRODUCT LINE CROSS-REFERENCE (only for SMM with same size) ===
    # Note: MMA/MMB/MMU cannot cross-substitute to each other (different sizes)
    # Only SMM can be a direct substitute for same-size parts
    for cross_product, cross_desc in rules["cross_series"].items():
        if cross_product in SERIES_RULES and cross_product != product_line:
            # Check if the cross product supports this size
            cross_rules = SERIES_RULES[cross_product]
            cross_size_constraint = cross_rules.get("size_constraint")
            
            # Only allow cross-series if size matches constraint (or no constraint for SMM)
            if cross_size_constraint is None or cross_size_constraint == size:
                cross_pn = f"{cross_product}{size}{tcr_tens}{orig_char}{value}{orig_tol}{orig_pkg}{orig_reel}"
                
                if cross_pn not in seen:
                    seen.add(new_pn)
                    
                    output.append({
                        "part_number": cross_pn,
                        "type": "Series Substitute",
                        "details": cross_desc
                    })

    return output


def crcw_resistor_substitutions(part_number: str, rules: Dict) -> List[Dict]:
    """
    Generate CRCW substitutions based on Vishay CRCW part number structure:
    CRCW + SIZE(4) + VALUE(4) + TOL(1) + TCR(1) + PKG(2) [+ -HP]
    Example: CRCW060310K0FKEA or CRCW060310K0FKEA-HP
    """
    output = []
    seen = set()

    # Check for HP suffix
    has_hp = part_number.endswith("-HP")
    base_pn = part_number.replace("-HP", "") if has_hp else part_number

    # Parse CRCW part number: CRCW(4) + SIZE(4) + VALUE(4) + TOL(1) + TCR(1) + PKG(2)
    match = re.match(r"(CRCW)(\d{4})([0-9RKM]+)([A-Z])([A-Z])([A-Z]{2})$", base_pn)
    if not match:
        # Fallback: Invalid format
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": "Invalid CRCW part number format. Expected: CRCW + SIZE(4) + VALUE(4) + TOL(1) + TCR(1) + PKG(2)"
        }]

    series_prefix, size, value, orig_tol, orig_tcr, orig_pkg = match.groups()

    if len(value) != 4:
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": "Invalid CRCW part number format. VALUE field must be 4 characters."
        }]

    # Validate tolerance and TCR codes
    if orig_tol not in rules["tolerance_codes"] or orig_tcr not in rules["tcr_codes"]:
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": f"Unknown tolerance '{orig_tol}' or TCR '{orig_tcr}' code"
        }]

    # === METHOD A: PACKAGING SUBSTITUTIONS (same electrical specs) ===
    for pkg_code, pkg_desc in rules["packaging_codes"].items():
        new_pn = f"{series_prefix}{size}{value}{orig_tol}{orig_tcr}{pkg_code}"
        if has_hp:
            new_pn += "-HP"
        
        if new_pn in seen:
            continue
        seen.add(new_pn)

        sub_type = "Original" if new_pn == part_number else "Packaging Substitute"
        details = pkg_desc

        # Warn about legacy SnPb termination
        if pkg_code in ["TA", "TB", "TC"] and pkg_code == orig_pkg:
            details += " | WARNING: Legacy SnPb termination (not RoHS compliant)"

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": details
        })

    # === METHOD B: TOLERANCE UPGRADES (tighter tolerance, same TCR & packaging) ===
    tol_hierarchy = rules["tolerance_hierarchy"]
    orig_tol_index = tol_hierarchy.index(orig_tol)

    for tighter_tol in tol_hierarchy[:orig_tol_index]:  # Only tighter tolerances
        new_pn = f"{series_prefix}{size}{value}{tighter_tol}{orig_tcr}{orig_pkg}"
        if has_hp:
            new_pn += "-HP"
        
        if new_pn in seen:
            continue
        seen.add(new_pn)

        tol_desc = rules["tolerance_codes"][tighter_tol]
        output.append({
            "part_number": new_pn,
            "type": "Electrical Upgrade",
            "details": f"Tolerance upgrade: {rules['tolerance_codes'][orig_tol]} → {tol_desc}"
        })

    # === METHOD C: TCR UPGRADES (better thermal stability, same tolerance & packaging) ===
    tcr_hierarchy = rules["tcr_hierarchy"]
    orig_tcr_index = tcr_hierarchy.index(orig_tcr)

    for better_tcr in tcr_hierarchy[:orig_tcr_index]:  # Only better TCR
        new_pn = f"{series_prefix}{size}{value}{orig_tol}{better_tcr}{orig_pkg}"
        if has_hp:
            new_pn += "-HP"
        
        if new_pn in seen:
            continue
        seen.add(new_pn)

        tcr_desc = rules["tcr_codes"][better_tcr]
        output.append({
            "part_number": new_pn,
            "type": "Electrical Upgrade",
            "details": f"TCR upgrade: {rules['tcr_codes'][orig_tcr]} → {tcr_desc}"
        })

    # === METHOD D: COMBINED TOLERANCE + TCR UPGRADES ===
    for tighter_tol in tol_hierarchy[:orig_tol_index]:
        for better_tcr in tcr_hierarchy[:orig_tcr_index]:
            new_pn = f"{series_prefix}{size}{value}{tighter_tol}{better_tcr}{orig_pkg}"
            if has_hp:
                new_pn += "-HP"
            
            if new_pn in seen:
                continue
            seen.add(new_pn)

            output.append({
                "part_number": new_pn,
                "type": "Electrical Upgrade",
                "details": f"Tolerance: {rules['tolerance_codes'][tighter_tol]}, TCR: {rules['tcr_codes'][better_tcr]}"
            })

    # === METHOD E: LEAD-FREE MODERNIZATION (TA/TB/TC → EA/EB/ED/EE) ===
    if orig_pkg in ["TA", "TB", "TC"]:
        # Map legacy to modern equivalents
        legacy_to_modern = {
            "TA": "EA",  # Paper 7"
            "TB": "EB",  # Paper 13"
            "TC": "ED"   # Embossed 7"
        }
        
        modern_pkg = legacy_to_modern.get(orig_pkg)
        if modern_pkg:
            new_pn = f"{series_prefix}{size}{value}{orig_tol}{orig_tcr}{modern_pkg}"
            if has_hp:
                new_pn += "-HP"
            
            if new_pn not in seen:
                seen.add(new_pn)
                output.append({
                    "part_number": new_pn,
                    "type": "RoHS Modernization",
                    "details": f"Lead-free equivalent: {orig_pkg} (SnPb) → {modern_pkg} (Pb-free)"
                })

    # === METHOD F: HP CROSS-SERIES POWER UPGRADE ===
    if not has_hp:
        hp_pn = f"{base_pn}-HP"
        output.append({
            "part_number": hp_pn,
            "type": "Series Upgrade",
            "details": "High power variant (CRCW-HP) | WARNING: Verify footprint compatibility and increased height/thickness before substitution"
        })

    return output


# ============================================================
# CAPACITOR SUBSTITUTIONS
# ============================================================

def capacitor_substitutions(part_number: str, series: str) -> List[Dict]:
    rules = SERIES_RULES[series]
    output = []

    base = re.sub(r"(T|E3)$", "", part_number)

    for code, desc in rules["packaging_codes"].items():
        new_pn = f"{base}{code}"
        sub_type = "Original" if new_pn == part_number else "Packaging Substitute"

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": desc
        })

    return output


# ============================================================
# INDUCTOR SUBSTITUTIONS
# ============================================================

def inductor_substitutions(part_number: str, series: str) -> List[Dict]:
    rules = SERIES_RULES[series]
    output = []

    # Special handling for IHLP series with detailed substitution rules
    if series == "IHLP":
        return ihlp_inductor_substitutions(part_number, rules)

    # Generic inductor substitution for other series
    base = re.sub(r"TR$", "", part_number)

    for code, desc in rules["packaging_codes"].items():
        new_pn = f"{base}{code}"
        sub_type = "Original" if new_pn == part_number else "Packaging Substitute"

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": desc
        })

    return output


def ihlp_inductor_substitutions(part_number: str, rules: Dict) -> List[Dict]:
    """
    Generate IHLP substitutions based on Vishay IHLP part number structure:
    IHLP + SIZE(4) + PROFILE(2) + PKG(2) + VALUE(3) + TOL(1) + SERIES(2)
    Example: IHLP2525CZER1R0M01
    """
    output = []
    seen = set()

    # Parse IHLP part number: IHLP(4) + SIZE(4) + PROFILE(2) + PKG(2) + VALUE(3) + TOL(1) + SERIES(2)
    match = re.match(r"(IHLP)(\d{4})([A-Z]{2})([A-Z]{2})([0-9RKM]+)([A-Z])([A-Z0-9]{2})$", part_number)
    if not match:
        # Fallback: Invalid format
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": "Invalid IHLP part number format. Expected: IHLP + SIZE(4) + PROFILE(2) + PKG(2) + VALUE(3) + TOL(1) + SERIES(2)"
        }]

    series_prefix, size, orig_profile, orig_pkg, value, orig_tol, orig_series = match.groups()

    # Validate codes
    if orig_tol not in rules["tolerance_codes"]:
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": f"Unknown tolerance '{orig_tol}' code"
        }]
    
    if orig_series not in rules["series_codes"]:
        return [{
            "part_number": "",
            "type": "Invalid MPN",
            "details": f"Unknown series/temperature '{orig_series}' code"
        }]

    # === METHOD A: PACKAGING SUBSTITUTIONS (same electrical specs) ===
    for pkg_code, pkg_desc in rules["packaging_codes"].items():
        new_pn = f"{series_prefix}{size}{orig_profile}{pkg_code}{value}{orig_tol}{orig_series}"
        
        if new_pn in seen:
            continue
        seen.add(new_pn)

        sub_type = "Original" if new_pn == part_number else "Packaging Substitute"
        details = pkg_desc

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": details
        })

    # === METHOD B: TOLERANCE UPGRADES (tighter tolerance) ===
    tol_hierarchy = rules["tolerance_hierarchy"]
    orig_tol_index = tol_hierarchy.index(orig_tol)

    for tighter_tol in tol_hierarchy[:orig_tol_index]:  # Only tighter tolerances
        new_pn = f"{series_prefix}{size}{orig_profile}{orig_pkg}{value}{tighter_tol}{orig_series}"
        
        if new_pn in seen:
            continue
        seen.add(new_pn)

        tol_desc = rules["tolerance_codes"][tighter_tol]
        output.append({
            "part_number": new_pn,
            "type": "Electrical Upgrade",
            "details": f"Tolerance upgrade: {rules['tolerance_codes'][orig_tol]} → {tol_desc}"
        })

    # === METHOD C: TEMPERATURE/SERIES UPGRADES ===
    # Build complete upgrade map (thermal + commercial-to-automotive)
    upgrade_map = {
        # Commercial thermal upgrades
        "01": ["11", "51", "81", "A1"],
        "11": ["51", "81", "1A"],
        "51": ["81", "5A"],
        "81": ["8A"],
        # Automotive thermal upgrades
        "A1": ["5A", "8A"],
        "1A": ["5A", "8A"],
        "5A": ["8A"]
    }

    if orig_series in upgrade_map:
        for upgraded_series in upgrade_map[orig_series]:
            new_pn = f"{series_prefix}{size}{orig_profile}{orig_pkg}{value}{orig_tol}{upgraded_series}"
            
            if new_pn in seen:
                continue
            seen.add(new_pn)

            upgrade_desc = rules["series_codes"][upgraded_series]
            orig_desc = rules["series_codes"][orig_series]
            
            # Determine upgrade type
            is_automotive_upgrade = upgraded_series in ["A1", "1A", "5A", "8A"] and orig_series in ["01", "11", "51", "81"]
            
            if is_automotive_upgrade:
                upgrade_type = "Automotive Upgrade"
                details = f"Commercial → Automotive: {orig_desc} → {upgrade_desc}"
            else:
                upgrade_type = "Thermal Upgrade"
                details = f"Temperature upgrade: {orig_desc} → {upgrade_desc}"

            output.append({
                "part_number": new_pn,
                "type": upgrade_type,
                "details": details
            })

    # === METHOD D: PROFILE HEIGHT SUBSTITUTIONS (with warning) ===
    # Only suggest lower profiles (with caution warning)
    profile_height_order = ["AB", "BZ", "CZ", "DZ", "EZ"]  # ascending height
    
    if orig_profile in profile_height_order:
        orig_profile_index = profile_height_order.index(orig_profile)
        
        # Lower profile substitutions (with warning)
        for lower_profile in profile_height_order[:orig_profile_index]:
            if lower_profile in rules["profile_codes"]:
                new_pn = f"{series_prefix}{size}{lower_profile}{orig_pkg}{value}{orig_tol}{orig_series}"
                
                if new_pn in seen:
                    continue
                seen.add(new_pn)

                profile_desc = rules["profile_codes"][lower_profile]
                output.append({
                    "part_number": new_pn,
                    "type": "Profile Substitute",
                    "details": f"{profile_desc} | WARNING: Lower profile may have reduced current rating and saturation current. Verify DCR and Isat specs before substitution."
                })

    return output


# ============================================================
# MOV (VARISTOR) SUBSTITUTIONS
# ============================================================

def mov_substitutions(part_number: str, series: str) -> List[Dict]:
    output = []

    if part_number.endswith("TR"):
        output.append({
            "part_number": part_number,
            "type": "Original",
            "details": "Tape & reel"
        })
        output.append({
            "part_number": part_number[:-2],
            "type": "Packaging Substitute",
            "details": "Bulk"
        })
    else:
        output.append({
            "part_number": part_number,
            "type": "Original",
            "details": "Bulk"
        })
        output.append({
            "part_number": f"{part_number}TR",
            "type": "Packaging Substitute",
            "details": "Tape & reel"
        })

    return output
