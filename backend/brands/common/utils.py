"""
Common utility functions shared across all component brands
"""
import re
from typing import Dict


# ============================================================
# PLACEHOLDER / RFQ PRE-NORMALIZATION CLEANER
# ============================================================

def preprocess_placeholders(part_number: str) -> Dict:
    """
    Preprocesses part numbers to detect and clean RFQ placeholders,
    wildcards, and incomplete fields.
    
    Common across all brands.
    """
    raw = part_number.strip().upper()

    # Normalize unicode dashes to ASCII dash
    raw = raw.replace("–", "-").replace("—", "-")

    # Detect wildcard usage
    if "*" in raw:
        return {
            "cleaned": raw.replace("*", ""),
            "status": "PLACEHOLDER",
            "note": "Wildcard '*' detected in RFQ. Treated as flexible / unspecified fields."
        }

    # Detect repeated dash placeholders (ERP fixed-width or RFQ placeholders)
    if re.search(r"-{2,}", raw):
        cleaned = re.sub(r"-{2,}", "-", raw)
        return {
            "cleaned": cleaned,
            "status": "PLACEHOLDER",
            "note": "Repeated dash placeholders detected. Treated as unspecified fields."
        }

    # Detect trailing dash (incomplete PN)
    if raw.endswith("-"):
        return {
            "cleaned": raw[:-1],
            "status": "PLACEHOLDER",
            "note": "Trailing dash detected. Incomplete logistics fields assumed."
        }

    # Detect leading dash (value-only or context-based reference)
    if raw.startswith("-"):
        return {
            "cleaned": raw.lstrip("-"),
            "status": "PLACEHOLDER",
            "note": "Leading dash detected. Context-based or partial PN reference."
        }

    return {
        "cleaned": raw,
        "status": "UNCHANGED",
        "note": None
    }


# ============================================================
# SERIES DETECTION BASE HELPER
# ============================================================

def detect_series_from_rules(part_number: str, series_rules: Dict) -> str:
    """
    Detects component series by matching against series rules.
    
    Args:
        part_number: The cleaned part number
        series_rules: Brand-specific SERIES_RULES dictionary
        
    Returns:
        Series name or "UNKNOWN"
    """
    for series in series_rules:
        if part_number.startswith(series):
            return series
    
    return "UNKNOWN"


# ============================================================
# PACKAGING SUBSTITUTION GENERATOR
# ============================================================

def generate_packaging_substitutions(
    part_number: str,
    packaging_codes: Dict[str, str],
    extract_base_fn,
    extract_original_code_fn,
    normalization_note: str = None
) -> list:
    """
    Generic packaging substitution generator.
    
    Args:
        part_number: Full part number
        packaging_codes: Dict of packaging codes and descriptions
        extract_base_fn: Function to extract base PN (without packaging)
        extract_original_code_fn: Function to extract original packaging code
        normalization_note: Optional note to append to details
        
    Returns:
        List of substitution dictionaries
    """
    output = []
    base = extract_base_fn(part_number)
    original_code = extract_original_code_fn(part_number)
    
    for code, description in packaging_codes.items():
        new_pn = f"{base}{code}"
        sub_type = "Original" if code == original_code else "Packaging Substitute"
        
        details = description
        if normalization_note:
            details += f" | NOTE: {normalization_note}"
        
        output.append({
            "part_number": new_pn,
            "type": sub_type,
            "details": details
        })
    
    return output


# ============================================================
# NORMALIZATION NOTE BUILDER
# ============================================================

def build_normalization_note(preprocessing_result: Dict, normalization_result: Dict) -> str:
    """
    Builds a combined normalization note from preprocessing and normalization steps.
    
    Returns:
        Combined note string or None if no notes
    """
    notes = []
    
    if preprocessing_result["status"] == "PLACEHOLDER":
        notes.append(preprocessing_result["note"])
    
    if normalization_result["status"] not in ("UNCHANGED", "LEGACY"):
        notes.append(normalization_result["note"])
    
    return " | ".join(notes) if notes else None
