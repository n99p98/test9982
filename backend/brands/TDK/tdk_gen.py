import re
from typing import Dict, List
from brands.common import preprocess_placeholders, detect_series_from_rules, build_normalization_note


# ============================================================
# TDK SERIES RULE DATABASE
# ============================================================

SERIES_RULES = {

    # ---------------- CAPACITORS (MLCCs) ----------------
    "C": {
        "family": "capacitor",
        "packaging_codes": {
            "K": "Tape & reel (7\" reel, 178mm)",
            "T": "Tape & reel (7\" reel, 178mm, 3000pcs)",
            "R": "Tape & reel (13\" reel, 330mm)",
            "E": "Embossed tape (paper carrier)",
            "B": "Bulk packaging"
        },
        "cross_series": {}
    },

    # ---------------- CAPACITORS (Automotive Grade MLCCs) ----------------
    "CGA": {
        "family": "capacitor",
        "packaging_codes": {
            "K": "Tape & reel (7\" reel, 178mm)",
            "T": "Tape & reel (7\" reel, 178mm, 3000pcs)",
            "R": "Tape & reel (13\" reel, 330mm)",
            "E": "Embossed tape (paper carrier)",
            "B": "Bulk packaging"
        },
        "cross_series": {}
    },

    # ---------------- INDUCTORS ----------------
    "MLG": {
        "family": "inductor",
        "packaging_codes": {
            "T": "Tape & reel (7\" reel)",
            "R": "Tape & reel (13\" reel)",
            "B": "Bulk packaging"
        },
        "cross_series": {}
    },

    "VLF": {
        "family": "inductor",
        "packaging_codes": {
            "T": "Tape & reel",
            "B": "Bulk packaging",
            "TR": "Tape & reel (alternate)"
        },
        "cross_series": {}
    },

    # ---------------- FERRITE BEADS ----------------
    "MMZ": {
        "family": "ferrite_bead",
        "packaging_codes": {
            "T": "Tape & reel (7\" reel)",
            "R": "Tape & reel (13\" reel)",
            "B": "Bulk packaging"
        },
        "cross_series": {}
    },

    "MPZ": {
        "family": "ferrite_bead",
        "packaging_codes": {
            "T": "Tape & reel (7\" reel)",
            "R": "Tape & reel (13\" reel)",
            "B": "Bulk packaging"
        },
        "cross_series": {}
    }
}


# ============================================================
# SERIES DETECTION
# ============================================================

def detect_series(part_number: str) -> str:
    """
    Detect TDK series from part number.
    TDK uses multi-character series codes.
    """
    # 3-character series codes
    if part_number.startswith("MLG"):
        return "MLG"
    if part_number.startswith("MMZ"):
        return "MMZ"
    if part_number.startswith("MPZ"):
        return "MPZ"
    if part_number.startswith("VLF"):
        return "VLF"
    if part_number.startswith("CGA"):
        return "CGA"
    
    # C series - single character 'C' followed by size code (4 digits)
    # e.g., C1608, C2012, C3216
    if re.match(r"^C\d{4}", part_number):
        return "C"
    
    return "UNKNOWN"


# ============================================================
# NORMALIZER
# ============================================================

def normalize_part_number(part_number: str) -> Dict:
    """
    Normalize TDK part numbers by adding default packaging codes if missing.
    """
    pn = part_number.strip().upper()

    # C series MLCCs - check if packaging code is missing
    # Standard format: C[size][dielectric][voltage][value][tolerance][packaging]
    # Example: C2012X7R1H105K125AB (full) vs C2012X7R1H105K125A (missing packaging)
    if re.match(r"^C\d{4}[A-Z0-9]+[A-Z]\d{3}[A-Z]$", pn):
        # Likely missing packaging code - default to K (most common)
        return {
            "normalized": f"{pn}K",
            "status": "NORMALIZED",
            "note": "Packaging code missing. Defaulted to K (Tape & reel 7\")."
        }

    # CGA series automotive MLCCs - similar to C series
    # Standard format: CGA[size][spec][packaging]
    # Example: CGA4J3X7R1H105K125AB
    if re.match(r"^CGA[0-9][A-Z0-9]+[A-Z]\d{3}[A-Z]$", pn):
        return {
            "normalized": f"{pn}K",
            "status": "NORMALIZED",
            "note": "Packaging code missing. Defaulted to K (Tape & reel 7\")."
        }

    # MLG series inductors - check if packaging code is missing
    # Standard format: MLG[size][value][tolerance][packaging]
    # Example: MLG1005S2N2BT000 (full)
    if re.match(r"^MLG\d{4}[A-Z0-9]+\d{3}$", pn):
        return {
            "normalized": f"{pn}T",
            "status": "NORMALIZED",
            "note": "Packaging code missing. Defaulted to T (Tape & reel 7\")."
        }

    # VLF series power inductors - check if packaging code is missing
    # Standard format: VLF[size][spec?]-[value][packaging]
    # Size can be 4-6 digits (e.g. VLF10045, VLF252012)
    if re.match(r"^VLF\d{4,6}[A-Z]*-[A-Z0-9]+$", pn):
        return {
            "normalized": f"{pn}T",
            "status": "NORMALIZED",
            "note": "Packaging code missing. Defaulted to T (Tape & reel)."
        }

    # MMZ series ferrite beads - check if packaging code is missing
    # Standard format: MMZ[size][impedance][tolerance][packaging][suffix?]
    # Example: MMZ1608Y121CT or MMZ1608S301ATA00
    if re.match(r"^MMZ\d{4}[A-Z0-9]+[A-Z]$", pn) and not re.search(r"[TRB][A-Z0-9]*$", pn):
        return {
            "normalized": f"{pn}T",
            "status": "NORMALIZED",
            "note": "Packaging code missing. Defaulted to T (Tape & reel 7\")."
        }

    # MPZ series power ferrite beads - check if packaging code is missing
    # Standard format: MPZ[size][impedance][tolerance][packaging][suffix?]
    # Example: MPZ1608S221AT or MPZ1608S221ATA00
    if re.match(r"^MPZ\d{4}[A-Z0-9]+[A-Z]$", pn) and not re.search(r"[TRB][A-Z0-9]*$", pn):
        return {
            "normalized": f"{pn}T",
            "status": "NORMALIZED",
            "note": "Packaging code missing. Defaulted to T (Tape & reel 7\")."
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
    """
    Main entry point for TDK part number substitution generation.
    """
    # Preprocess placeholders
    ph = preprocess_placeholders(part_number)
    part_number = ph["cleaned"]

    # Normalize part number
    norm = normalize_part_number(part_number)
    part_number = norm["normalized"]

    # Build combined normalization note
    normalization_note = build_normalization_note(ph, norm)

    # Detect series
    series = detect_series(part_number)

    if series == "UNKNOWN":
        return {
            "series": "UNKNOWN",
            "substitutions": [],
            "normalization": norm
        }

    # Get family from series rules
    family = SERIES_RULES[series]["family"]

    # Route to appropriate substitution generator
    if family == "capacitor":
        subs = capacitor_substitutions(part_number, series, normalization_note)
    elif family == "inductor":
        subs = inductor_substitutions(part_number, series, normalization_note)
    elif family == "ferrite_bead":
        subs = ferrite_bead_substitutions(part_number, series, normalization_note)
    else:
        subs = []

    return {
        "series": series,
        "substitutions": subs,
        "normalization": norm
    }


# ============================================================
# CAPACITOR SUBSTITUTIONS (C and CGA series)
# ============================================================

def capacitor_substitutions(part_number: str, series: str, normalization_note: str = None) -> List[Dict]:
    """
    Generate packaging substitutions for TDK C and CGA series MLCCs.
    
    C series format: C[size][spec][packaging]
    Example: C2012X7R1H105K125AB
    
    CGA series format: CGA[size][spec][packaging]
    Example: CGA4J3X7R1H105K125AB
    """
    rules = SERIES_RULES[series]
    output = []

    # Extract base and packaging code
    # Both C and CGA series typically end with packaging identifier in last 1-2 chars
    if series == "C":
        match = re.match(r"^(C\d{4}[A-Z0-9]+)([A-Z])$", part_number)
    else:  # CGA
        match = re.match(r"^(CGA[0-9][A-Z0-9]+)([A-Z])$", part_number)
    
    if not match:
        # If pattern doesn't match, return original as-is
        return [{
            "part_number": part_number,
            "type": "Original",
            "details": "Unable to parse packaging code" + (f" | NOTE: {normalization_note}" if normalization_note else "")
        }]

    base, orig_pack = match.groups()

    # Generate packaging variants
    for p_code, p_desc in rules["packaging_codes"].items():
        new_pn = f"{base}{p_code}"
        sub_type = "Original" if p_code == orig_pack else "Packaging Substitute"

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": p_desc + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })

    return output


# ============================================================
# INDUCTOR SUBSTITUTIONS (MLG and VLF series)
# ============================================================

def inductor_substitutions(part_number: str, series: str, normalization_note: str = None) -> List[Dict]:
    """
    Generate packaging substitutions for TDK MLG and VLF series inductors.
    
    MLG format: MLG[size][value][tolerance][packaging][additional codes]
    Example: MLG1005S2N2BT000
    
    VLF format: VLF[size]-[value][packaging] or VLF[size][packaging]-[value]
    Example: VLF10045T-100M or VLF10045-100MT
    """
    rules = SERIES_RULES[series]
    output = []

    if series == "MLG":
        # MLG format: MLG[4 digits size][spec][packaging code][suffix]
        match = re.match(r"^(MLG\d{4}[A-Z0-9]+)([TRB])(\d*)$", part_number)
        
        if not match:
            return [{
                "part_number": part_number,
                "type": "Original",
                "details": "Unable to parse packaging code" + (f" | NOTE: {normalization_note}" if normalization_note else "")
            }]

        base, orig_pack, suffix = match.groups()

        for p_code, p_desc in rules["packaging_codes"].items():
            new_pn = f"{base}{p_code}{suffix}"
            sub_type = "Original" if p_code == orig_pack else "Packaging Substitute"

            output.append({
                "part_number": new_pn,
                "type": sub_type,
                "details": p_desc + (f" | NOTE: {normalization_note}" if normalization_note else "")
            })
    
    else:  # VLF
        # VLF format: VLF[4-6 digit size][optional spec letters][packaging?]-[value]
        # or           VLF[4-6 digit size][optional spec letters]-[value][packaging]
        # Example: VLF10045T-100M, VLF252012MT-6R8M, VLF10045-100MT
        match1 = re.match(r"^(VLF\d{4,6}[A-Z]*)([TRB])(-[A-Z0-9]+)$", part_number)
        match2 = re.match(r"^(VLF\d{4,6}[A-Z]*-[A-Z0-9]+)([TRB]?)$", part_number)
        
        if match1:
            base, orig_pack, value_suffix = match1.groups()
            orig_pack = orig_pack or "B"  # Default to bulk if not specified
            
            for p_code, p_desc in rules["packaging_codes"].items():
                if p_code == "TR":
                    continue  # Skip TR for first format
                new_pn = f"{base}{p_code}{value_suffix}" if p_code != "B" else f"{base}{value_suffix}"
                sub_type = "Original" if p_code == orig_pack else "Packaging Substitute"

                output.append({
                    "part_number": new_pn,
                    "type": sub_type,
                    "details": p_desc + (f" | NOTE: {normalization_note}" if normalization_note else "")
                })
        
        elif match2:
            base, orig_pack = match2.groups()
            orig_pack = orig_pack or "B"
            
            for p_code, p_desc in rules["packaging_codes"].items():
                if p_code == "T" and len(p_code) == 1:
                    continue  # Skip single T for this format
                new_pn = f"{base}{p_code}" if p_code != "B" else base
                sub_type = "Original" if p_code == orig_pack else "Packaging Substitute"

                output.append({
                    "part_number": new_pn,
                    "type": sub_type,
                    "details": p_desc + (f" | NOTE: {normalization_note}" if normalization_note else "")
                })
        
        else:
            return [{
                "part_number": part_number,
                "type": "Original",
                "details": "Unable to parse packaging code" + (f" | NOTE: {normalization_note}" if normalization_note else "")
            }]

    return output


# ============================================================
# FERRITE BEAD SUBSTITUTIONS (MMZ and MPZ series)
# ============================================================

def ferrite_bead_substitutions(part_number: str, series: str, normalization_note: str = None) -> List[Dict]:
    """
    Generate packaging substitutions for TDK MMZ and MPZ series ferrite beads.
    
    MMZ format: MMZ[size][impedance][tolerance][packaging]
    Example: MMZ1608Y121CT
    
    MPZ format: MPZ[size][impedance][tolerance][packaging]
    Example: MPZ1608S221AT
    """
    rules = SERIES_RULES[series]
    output = []

    # Extract base and packaging code
    # Both MMZ and MPZ format: [series][4 digits size][impedance code][tolerance][packaging]
    if series == "MMZ":
        match = re.match(r"^(MMZ\d{4}[A-Z0-9]+)([TRB])([A-Z0-9]*)$", part_number)
    else:  # MPZ
        match = re.match(r"^(MPZ\d{4}[A-Z0-9]+)([TRB])([A-Z0-9]*)$", part_number)
    
    if not match:
        # If pattern doesn't match, return original as-is
        return [{
            "part_number": part_number,
            "type": "Original",
            "details": "Unable to parse packaging code" + (f" | NOTE: {normalization_note}" if normalization_note else "")
        }]

    base, orig_pack, suffix = match.groups()

    # Generate packaging variants
    for p_code, p_desc in rules["packaging_codes"].items():
        new_pn = f"{base}{p_code}{suffix}"
        sub_type = "Original" if p_code == orig_pack else "Packaging Substitute"

        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": p_desc + (f" | NOTE: {normalization_note}" if normalization_note else "")
        })

    return output
