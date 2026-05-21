"""
Texas Instruments TXB/TXS-series substitution generator.

Covers TI's Auto-Direction Sensing 1.65 V–5.5 V logic level translators:
  TXB010x – Buffered push-pull output (SPI, UART, JTAG)
  TXS010x – Switch-type / open-drain-friendly (I²C, SMBus, 1-Wire)

Part-number anatomy (example: TXB0104RGYR):

  Chars  Segment    Example   Description
  ─────────────────────────────────────────────────────────────────────────
  1–3    Series     TXB       TXB = Push-Pull; TXS = Switch-type
  4–5    Family     01        Standard performance family
  6–7    Bit-count  04        1 / 2 / 4 / 8 channels
  8+     Suffix     RGYR      [E][Q]<pkg_code>[R|T][Q1]
                                E   – Enhanced variant (TXS only)
                                Q   – Automotive-qualified package marker
                                pkg – PW / RGY / DCK / DCU / DSG
                                R/T – Large reel / Small tape
                                Q1  – AEC-Q100 automotive grade suffix

Substitution ladder (priority order):
  1. Original
  2. Packing changes         (always electrically identical)
  3. Enhanced upgrade        (TXS → TXS…E, improved ESD / pull-up)
  4. Automotive upgrade      (standard → Q1 grade)
  5. Package substitutes     (same bit-count; WARNING: PCB change)
  6. Cross-series suggestion (TXB ↔ TXS; interface-type caveat required)

Key architectural rule (Golden Rule):
  TXS → TXB :  INVALID for I²C  (TXB lacks open-drain pull-ups)
  TXB → TXS :  PARTIAL  (works at lower speeds for SPI; recommended for I²C)
"""

from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# Configuration tables
# ---------------------------------------------------------------------------

# Valid bit-count codes and their English descriptions
BIT_COUNTS: Dict[str, str] = {
    "01": "1-bit (single channel)",
    "02": "2-bit (dual channel)",
    "04": "4-bit (quad channel)",
    "06": "6-bit (hex channel)",
    "08": "8-bit (octal channel)",
}

# Package code → metadata
# 'bits' lists the bit-count codes that legitimately use each package.
PACKAGE_INFO: Dict[str, Dict] = {
    "DCK": {"name": "SC70-6",   "group": "sc70",    "smd": True, "leadless": False, "bits": ["01"]},
    "DCU": {"name": "VSSOP-8",  "group": "vssop8",  "smd": True, "leadless": False, "bits": ["02"]},
    "DSG": {"name": "WSON-8",   "group": "wson8",   "smd": True, "leadless": True,  "bits": ["02"]},
    "RGY": {"name": "VQFN",     "group": "vqfn",    "smd": True, "leadless": True,  "bits": ["04", "06", "08"]},
    "PW":  {"name": "TSSOP",    "group": "tssop",   "smd": True, "leadless": False, "bits": ["04", "06", "08"]},
}

# Within each group, list all package codes that share the same bit-count
# envelope so we can propose legitimate package swaps.
_BITCOUNT_PACKAGE_PEERS: Dict[str, List[str]] = {
    "01": ["DCK"],
    "02": ["DCU", "DSG"],
    "04": ["PW", "RGY"],
    "06": ["PW", "RGY"],
    "08": ["PW", "RGY"],
}

# Packing indicator → human description
PACKING_CODES: Dict[str, str] = {
    "R": "Large tape & reel (2500 pcs)",
    "T": "Small tape & reel / cut tape",
    "":  "Tube / tray",
}

# Grade suffix → description
GRADE_INFO: Dict[str, str] = {
    "Q1": "AEC-Q100 Grade 1 automotive (−40 °C to 125 °C)",
    "":   "Standard commercial / industrial",
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _build_input_issue(mpn: str, reason: str) -> Dict:
    return {
        "series": "UNKNOWN",
        "substitutions": [
            {
                "part_number": mpn,
                "type": "Input Issue",
                "details": reason,
            }
        ],
    }


def _build_mpn(
    series: str,
    bit_code: str,
    enhanced: bool,
    pkg_auto_q: bool,
    package: str,
    packing: str,
    grade: str,
) -> str:
    """Reconstruct an ordering MPN from its parsed components.

    Produces: {series}01{bit_code}[E][Q]{package}[R|T][Q1]
    """
    parts: List[str] = [series, "01", bit_code]
    if enhanced:
        parts.append("E")
    if pkg_auto_q:
        parts.append("Q")
    parts.append(package)
    if packing:
        parts.append(packing)
    if grade:
        parts.append(grade)
    return "".join(parts)


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def _parse_txbxs(mpn: str) -> Dict:
    """Decompose a TXB/TXS MPN into its constituent segments.

    Returns a dict with key 'valid'. On failure includes 'reason' and 'mpn'.
    On success includes: series, bit_code, bit_desc, package, pkg_name,
    pkg_group, packing, grade, enhanced, pkg_auto_q, mpn.
    """
    cleaned = mpn.strip().upper()

    # ── Series guard ─────────────────────────────────────────────────────────
    if not (cleaned.startswith("TXB") or cleaned.startswith("TXS")):
        return {
            "valid": False,
            "reason": "MPN does not start with TXB or TXS prefix.",
            "mpn": cleaned,
        }

    series = cleaned[:3]    # "TXB" or "TXS"
    rest   = cleaned[3:]    # everything after series prefix

    # ── Family qualifier must be "01" ────────────────────────────────────────
    if not rest.startswith("01"):
        return {
            "valid": False,
            "reason": (
                f"Expected family code '01' after '{series}'; "
                f"got '{rest[:2]}'. Only the standard 01-family is supported."
            ),
            "mpn": cleaned,
        }
    rest = rest[2:]  # strip "01"

    # ── Bit-count (2 digits) ─────────────────────────────────────────────────
    bit_code = rest[:2]
    if bit_code not in BIT_COUNTS:
        return {
            "valid": False,
            "reason": (
                f"Unknown bit-count code '{bit_code}'. "
                f"Valid codes: {', '.join(sorted(BIT_COUNTS))}."
            ),
            "mpn": cleaned,
        }
    rest = rest[2:]  # strip bit-count

    # ── Grade suffix (strip from tail first) ─────────────────────────────────
    grade = ""
    if rest.endswith("Q1"):
        grade = "Q1"
        rest  = rest[:-2]

    # ── Packing indicator ─────────────────────────────────────────────────────
    packing = ""
    if rest and rest[-1] in ("R", "T"):
        packing = rest[-1]
        rest    = rest[:-1]

    # ── Package code (longest match first) ───────────────────────────────────
    package       = None
    pkg_qualifier = ""
    for code in sorted(PACKAGE_INFO, key=len, reverse=True):
        if rest.endswith(code):
            package       = code
            pkg_qualifier = rest[: -len(code)]
            break

    if package is None:
        return {
            "valid": False,
            "reason": (
                f"Cannot identify a package code in suffix '{rest}' "
                f"of MPN '{cleaned}'. "
                f"Known package codes: {', '.join(sorted(PACKAGE_INFO))}."
            ),
            "mpn": cleaned,
        }

    # ── Validate bit-count / package compatibility ───────────────────────────
    allowed_bits = PACKAGE_INFO[package].get("bits", [])
    if allowed_bits and bit_code not in allowed_bits:
        valid_pkgs = [
            code for code, info in PACKAGE_INFO.items()
            if bit_code in info.get("bits", [])
        ]
        return {
            "valid": False,
            "reason": (
                f"Package '{package}' ({PACKAGE_INFO[package]['name']}) "
                f"is not used with the {bit_code}-bit variant. "
                f"Valid packages for {bit_code}-bit: {', '.join(sorted(valid_pkgs))}."
            ),
            "mpn": cleaned,
        }

    # ── Decode the qualifier segment between bit-count and package ────────────
    # Expected forms: "" | "E" (enhanced TXS) | "Q" (automotive pkg marker)
    # | "EQ" or "QE" (both – though rare in practice)
    enhanced   = False   # TXS "E" enhanced variant flag
    pkg_auto_q = False   # "Q" automotive package qualifier (appears as 'QPWR…Q1')

    q = pkg_qualifier
    if "E" in q:
        if series != "TXS":
            return {
                "valid": False,
                "reason": (
                    "The 'E' (Enhanced) suffix is only valid for TXS-series parts; "
                    f"'{series}' does not support it."
                ),
                "mpn": cleaned,
            }
        enhanced = True
        q = q.replace("E", "", 1)

    if q == "Q":
        pkg_auto_q = True
        q = ""

    if q:
        return {
            "valid": False,
            "reason": (
                f"Unexpected qualifier segment '{pkg_qualifier}' before package code "
                f"in MPN '{cleaned}'. Check the part number."
            ),
            "mpn": cleaned,
        }

    return {
        "valid":      True,
        "series":     series,                        # "TXB" | "TXS"
        "bit_code":   bit_code,                      # "01" / "02" / "04" / "08"
        "bit_desc":   BIT_COUNTS[bit_code],
        "package":    package,                       # "PW" / "RGY" / "DCK" / "DCU" / "DSG"
        "pkg_name":   PACKAGE_INFO[package]["name"],
        "pkg_group":  PACKAGE_INFO[package]["group"],
        "packing":    packing,                       # "R" | "T" | ""
        "grade":      grade,                         # "Q1" | ""
        "enhanced":   enhanced,                      # True = TXS "E" variant
        "pkg_auto_q": pkg_auto_q,                    # True = Q-qualified pkg marker
        "mpn":        cleaned,
    }


# ---------------------------------------------------------------------------
# Substitution generator
# ---------------------------------------------------------------------------

def generate_txbxs_substitutions(cleaned: str) -> Dict:
    """Generate an ordered substitution list for a TXB/TXS-series part number.

    Ladder order:
      1. Original
      2. Packing changes         (always electrically identical)
      3. Enhanced upgrade        (TXS → TXS…E; performance drop-in)
      4. Automotive upgrade      (standard → …Q1)
      5. Package substitutes     (same bit-count + series; PCB change required)
      6. Cross-series suggestion (TXB ↔ TXS; interface-type caveat)
    """
    parsed = _parse_txbxs(cleaned)
    if not parsed.get("valid"):
        return _build_input_issue(
            cleaned,
            parsed.get("reason", "Unrecognized TXB/TXS-series MPN format"),
        )

    series     = parsed["series"]        # "TXB" or "TXS"
    bit_code   = parsed["bit_code"]
    bit_desc   = parsed["bit_desc"]
    package    = parsed["package"]
    pkg_name   = parsed["pkg_name"]
    pkg_group  = parsed["pkg_group"]
    packing    = parsed["packing"]
    grade      = parsed["grade"]
    enhanced   = parsed["enhanced"]
    pkg_auto_q = parsed["pkg_auto_q"]

    alt_series    = "TXS" if series == "TXB" else "TXB"
    series_label  = f"{series}01{bit_code}"
    substitutions: List[Dict] = []

    arch_desc = (
        "Push-Pull / Buffered — SPI, UART, JTAG"
        if series == "TXB"
        else "Switch-type / Open-Drain — I²C, SMBus, 1-Wire"
    )

    # ── 1. Original ──────────────────────────────────────────────────────────
    details_parts = [
        f"{series} {bit_desc}",
        f"Architecture: {arch_desc}",
        f"Package: {pkg_name}",
    ]
    if grade:
        details_parts.append(GRADE_INFO.get(grade, grade))
    if enhanced:
        details_parts.append("Enhanced 'E' variant (improved ESD + internal pull-ups)")
    substitutions.append({
        "part_number": parsed["mpn"],
        "type": "Original",
        "details": " | ".join(details_parts),
    })

    # ── 2. Packing changes ───────────────────────────────────────────────────
    for pack_code, pack_desc in sorted(PACKING_CODES.items()):
        if pack_code == packing:
            continue
        substitutions.append({
            "part_number": _build_mpn(series, bit_code, enhanced, pkg_auto_q, package, pack_code, grade),
            "type": "Packing Change",
            "details": (
                f"Packing swap → {pack_desc if pack_desc else 'Tube / tray'} | "
                "Electrically identical – drop-in replacement."
            ),
        })

    # ── 3. Enhanced upgrade (TXS only) ───────────────────────────────────────
    # Suggest only when the input does NOT already carry the 'E' flag.
    if series == "TXS" and not enhanced:
        substitutions.append({
            "part_number": _build_mpn(series, bit_code, True, pkg_auto_q, package, packing, grade),
            "type": "Performance Upgrade",
            "details": (
                "TXS 'E' (Enhanced) variant: improved ESD protection and optimised "
                "internal pull-ups. Pin-compatible drop-in upgrade – no PCB change."
            ),
        })

    # ── 4. Automotive upgrade ────────────────────────────────────────────────
    if grade != "Q1":
        substitutions.append({
            "part_number": _build_mpn(series, bit_code, enhanced, True, package, packing, "Q1"),
            "type": "Automotive Upgrade",
            "details": (
                "AEC-Q100 Grade 1 upgrade. Rated −40 °C to 125 °C. "
                "Required for automotive / harsh-environment designs."
            ),
        })

    # ── 5. Package substitutes (same bit-count, same series) ─────────────────
    peer_packages = _BITCOUNT_PACKAGE_PEERS.get(bit_code, [])
    for alt_pkg in peer_packages:
        if alt_pkg == package:
            continue
        alt_info = PACKAGE_INFO.get(alt_pkg, {})
        alt_leadless  = alt_info.get("leadless", False)
        orig_leadless = PACKAGE_INFO[package].get("leadless", False)

        if alt_leadless and not orig_leadless:
            footprint_note = (
                f"WARNING: {alt_pkg} ({alt_info.get('name', alt_pkg)}) is leadless (no pads on sides). "
                "Superior thermal performance but requires a different PCB footprint."
            )
        elif not alt_leadless and orig_leadless:
            footprint_note = (
                f"WARNING: {alt_pkg} ({alt_info.get('name', alt_pkg)}) is leaded. "
                "Easier hand-soldering but different PCB footprint required."
            )
        else:
            footprint_note = (
                f"{alt_pkg} ({alt_info.get('name', alt_pkg)}) – different PCB footprint required."
            )

        substitutions.append({
            "part_number": _build_mpn(series, bit_code, enhanced, False, alt_pkg, packing, grade),
            "type": "Package Substitute",
            "details": (
                f"Package swap: {package} ({pkg_name}) → {footprint_note} "
                "Pinout is compatible within same bit-count."
            ),
        })

    # ── 6. Cross-series suggestion (TXB ↔ TXS) ──────────────────────────────
    if series == "TXB":
        # TXB → TXS: valid only for open-drain interfaces; suggest the E-enhanced variant
        cross_mpn = _build_mpn(alt_series, bit_code, True, False, package, packing, grade)
        substitutions.append({
            "part_number": cross_mpn,
            "type": "Cross-Series (Application Change)",
            "details": (
                "CAUTION: TXS switch-type architecture. "
                "VALID only if the interface is I²C, SMBus, or 1-Wire (open-drain). "
                "NOT suitable for SPI / UART (push-pull) without re-evaluation — "
                "signal speed may decrease. 'E' variant suggested (integrated pull-up optimisations). "
                f"Pin-to-pin compatible on {pkg_name} package."
            ),
        })
    else:
        # TXS → TXB: invalid for I²C; valid for push-pull
        cross_mpn = _build_mpn(alt_series, bit_code, False, False, package, packing, grade)
        substitutions.append({
            "part_number": cross_mpn,
            "type": "Cross-Series (Application Change)",
            "details": (
                "CAUTION: TXB push-pull / buffered architecture. "
                "INVALID for I²C / open-drain buses — TXB lacks integrated pull-up resistors. "
                "VALID substitute for SPI, UART, JTAG (push-pull) interfaces. "
                "Better high-capacitance drive capability (>70 pF traces). "
                f"Pin-to-pin compatible on {pkg_name} package."
            ),
        })

    return {
        "series": series_label,
        "substitutions": substitutions,
    }
