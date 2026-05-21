"""
Texas Instruments TCA3 / TCA9 Unified I²C Interface Substitution Engine.

Covers TI's modern I²C / SMBus interface family:
  TCA9xxx  Standard-voltage (VCC: 1.65 V – 5.5 V, Fast Mode 400 kHz)
  TCA3xxx  Low-voltage      (VCC: 1.08 V – 3.6 V, Fast Mode Plus 1 MHz)

Both sub-series replace the legacy NXP/Philips PCA/PCF family.

─────────────────────────────────────────────────────────────────────────────
Part number anatomy  (example: TCA9548APWR)
─────────────────────────────────────────────────────────────────────────────
  T C A  [sub]  [device]  [variant]  [package]  [packing]
  ─────   ─      3–4 dig    opt        1–3 ltr    R/T/""
           dig               A/B

  sub     : "9" = Standard  |  "3" = Low-Voltage
  device  : 3–4 digit identifier — encodes function family + I/O count:
              95xx  = Legacy-compatible I/O Expander (PCA drop-in)
              64xx  = Modern / High-Speed I/O Expander
              954x  = I²C Bus Multiplexer / Switch
              951x  = I²C Buffer / Repeater / Hub
              43xx  = I²C Level Translator / Hot-Swap Controller
  variant : optional "A" or "B" — different factory I²C slave address
  package : 1–3 uppercase letters; see PACKAGE_MAP
  packing : "R" large reel (3 000 pcs)  |  "T" small reel/tape (250 pcs)  |  "" tube

─────────────────────────────────────────────────────────────────────────────
Decision tree (function groups)
─────────────────────────────────────────────────────────────────────────────
  EXPANDER  — device family "95" / "64"
              Rules: packing, address swap, voltage grade, package swap,
                     PCA legacy cross-ref, bit-count over-spec (8→16),
                     family cross-upgrade (95xx ↔ 64xx)

  MUX       — device family "954"
              Rules: packing, address swap, voltage grade, package swap,
                     PCA legacy cross-ref, channel down-spec (8-ch → 4-ch)

  BUFFER    — device family "951" / "43"
              Rules: packing, address swap, voltage grade, package swap,
                     A-version upgrade (improved noise immunity),
                     hot-swap upgrade (9517 → 4311)

Universal rules (all groups):
  A. PCA/PCF legacy → TCA: direct drop-in with improved ESD + lower Istand
  B. Address 'A' variant: pin-compatible; I²C slave address differs (SW change)
  C. Package symmetry: same 3-letter code = same footprint
"""

from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Function group constants
# ---------------------------------------------------------------------------

FUNC_GROUP_EXPANDER = "EXPANDER"
FUNC_GROUP_MUX      = "MUX"
FUNC_GROUP_BUFFER   = "BUFFER"

# ---------------------------------------------------------------------------
# Sub-series metadata
# ---------------------------------------------------------------------------

SUB_SERIES: Dict[str, Dict] = {
    "9": {
        "name": "Standard I²C/SMBus Interface",
        "vcc":  "1.65 V – 5.5 V",
        "freq": "400 kHz (Fast Mode)",
    },
    "3": {
        "name": "Low-Voltage I²C/SMBus Interface",
        "vcc":  "1.08 V – 3.6 V",
        "freq": "1 MHz (Fast Mode Plus)",
    },
}

# Standard → Low-Voltage upgrade path
VOLTAGE_GRADE_UPGRADE: Dict[str, str] = {"9": "3"}

# ---------------------------------------------------------------------------
# Device catalogue
# ---------------------------------------------------------------------------
# Keys are the 3- or 4-digit device strings that follow the sub-series digit.
#
# Fields:
#   desc        – human-readable description
#   group       – FUNC_GROUP_* constant (drives the substitution decision tree)
#   func_family – 2-char prefix used for cross-family matching ("95", "64", etc.)
#   io_bits     – I/O pin count for expanders (0 = N/A for mux / buffer)
#   channels    – channel count for multiplexers (0 = N/A for others)
#   has_reset   – True if device exposes a RESET pin
#   has_int     – True if device exposes an INT (interrupt) pin

DEVICE_INFO: Dict[str, Dict] = {

    # ── Legacy-compatible I/O Expanders (TCA95xx / TCA955x) ──────────────────
    # These are pin-for-pin replacements for the NXP PCA9534 / PCA9555 family.
    "534":  {"desc": "8-bit I²C I/O Expander with Reset",             "group": FUNC_GROUP_EXPANDER, "func_family": "95", "io_bits": 8,  "channels": 0, "has_reset": True,  "has_int": False},
    "535":  {"desc": "8-bit I²C I/O Expander with Interrupt",         "group": FUNC_GROUP_EXPANDER, "func_family": "95", "io_bits": 8,  "channels": 0, "has_reset": False, "has_int": True},
    "536":  {"desc": "4-bit I²C I/O Expander",                        "group": FUNC_GROUP_EXPANDER, "func_family": "95", "io_bits": 4,  "channels": 0, "has_reset": False, "has_int": False},
    "537":  {"desc": "4-bit I²C I/O Expander with Reset",             "group": FUNC_GROUP_EXPANDER, "func_family": "95", "io_bits": 4,  "channels": 0, "has_reset": True,  "has_int": False},
    "538":  {"desc": "8-bit I²C I/O Expander (open-drain)",           "group": FUNC_GROUP_EXPANDER, "func_family": "95", "io_bits": 8,  "channels": 0, "has_reset": False, "has_int": False},
    "539":  {"desc": "16-bit I²C I/O Expander",                       "group": FUNC_GROUP_EXPANDER, "func_family": "95", "io_bits": 16, "channels": 0, "has_reset": False, "has_int": False},
    "555":  {"desc": "16-bit I²C I/O Expander with Reset + INT",      "group": FUNC_GROUP_EXPANDER, "func_family": "95", "io_bits": 16, "channels": 0, "has_reset": True,  "has_int": True},

    # ── Modern / High-Speed I/O Expanders (TCA64xx) ───────────────────────────
    # 64-series: faster (1 MHz), configurable pull-ups, more flexible I/O states.
        # NOTE: TCA6408 / TCA6416 do NOT carry the sub-series digit in their MPN.
        # Correct format: TCA6408APWR (not TCA96408APWR).  The "no_sub" flag tells
        # the MPN builder to omit the sub digit for these cross-family upgrades.
        "6408": {"desc": "8-bit I²C I/O Expander, Fast-Mode Plus",        "group": FUNC_GROUP_EXPANDER, "func_family": "64", "io_bits": 8,  "channels": 0, "has_reset": True,  "has_int": True,  "no_sub": True},
        "6416": {"desc": "16-bit I²C I/O Expander, Fast-Mode Plus",       "group": FUNC_GROUP_EXPANDER, "func_family": "64", "io_bits": 16, "channels": 0, "has_reset": True,  "has_int": True,  "no_sub": True},

    # ── I²C Bus Multiplexers / Switches (TCA954x) ────────────────────────────
    "543":  {"desc": "2-Channel I²C Bus Switch",                       "group": FUNC_GROUP_MUX,      "func_family": "954", "io_bits": 0, "channels": 2,  "has_reset": False, "has_int": False},
    "544":  {"desc": "4-Channel I²C Bus Multiplexer with INT",         "group": FUNC_GROUP_MUX,      "func_family": "954", "io_bits": 0, "channels": 4,  "has_reset": False, "has_int": True},
    "545":  {"desc": "4-Channel I²C Bus Switch with INT",              "group": FUNC_GROUP_MUX,      "func_family": "954", "io_bits": 0, "channels": 4,  "has_reset": False, "has_int": True},
    "546":  {"desc": "4-Channel I²C Bus Switch",                       "group": FUNC_GROUP_MUX,      "func_family": "954", "io_bits": 0, "channels": 4,  "has_reset": False, "has_int": False},
    "548":  {"desc": "8-Channel I²C Bus Switch",                       "group": FUNC_GROUP_MUX,      "func_family": "954", "io_bits": 0, "channels": 8,  "has_reset": True,  "has_int": True},

    # ── I²C Buffers, Repeaters, Hubs (TCA951x) ───────────────────────────────
    "9516": {"desc": "I²C Bus Repeater / Hub (2-channel)",             "group": FUNC_GROUP_BUFFER,   "func_family": "951", "io_bits": 0, "channels": 2,  "has_reset": False, "has_int": False},
    "9517": {"desc": "I²C Level-Shifting Bus Repeater / Buffer",       "group": FUNC_GROUP_BUFFER,   "func_family": "951", "io_bits": 0, "channels": 0,  "has_reset": False, "has_int": False},

    # ── I²C Level Translators / Hot-Swap Controllers (TCA43xx) ───────────────
    "4307": {"desc": "I²C Bus Buffer / Level Translator",              "group": FUNC_GROUP_BUFFER,   "func_family": "43",  "io_bits": 0, "channels": 0,  "has_reset": False, "has_int": False},
    "4311": {"desc": "I²C Hot-Swap Controller / Bus Buffer",           "group": FUNC_GROUP_BUFFER,   "func_family": "43",  "io_bits": 0, "channels": 0,  "has_reset": False, "has_int": False},
}

# ---------------------------------------------------------------------------
# Function-group detection heuristics
# (used when a device number is not in DEVICE_INFO)
# ---------------------------------------------------------------------------
# Maps a 2- or 3-char device prefix → function group
_FAMILY_PREFIX_to_GROUP: Dict[str, str] = {
    "95": FUNC_GROUP_EXPANDER,
    "64": FUNC_GROUP_EXPANDER,
    "954": FUNC_GROUP_MUX,
    "951": FUNC_GROUP_BUFFER,
    "43":  FUNC_GROUP_BUFFER,
}

def _infer_func_group(device: str) -> str:
    """Return the function group for *device*, falling back to heuristic prefix match."""
    info = DEVICE_INFO.get(device)
    if info:
        return info["group"]
    # Try longest-prefix match (3-char before 2-char)
    for prefix_len in (3, 2):
        prefix = device[:prefix_len]
        if prefix in _FAMILY_PREFIX_to_GROUP:
            return _FAMILY_PREFIX_to_GROUP[prefix]
    return FUNC_GROUP_EXPANDER  # safe default

def _infer_func_family(device: str) -> str:
    info = DEVICE_INFO.get(device)
    if info:
        return info["func_family"]
    for prefix_len in (3, 2):
        prefix = device[:prefix_len]
        if prefix in _FAMILY_PREFIX_to_GROUP:
            return prefix
    return device[:2]

# ---------------------------------------------------------------------------
# Expander-group cross-family table
# ---------------------------------------------------------------------------
# TCA95xx ↔ TCA64xx: the 64-series is a feature/speed upgrade over the 95-series.
# Keyed by (func_family, io_bits) → upgraded device number.

EXPANDER_CROSS_UPGRADE: Dict[Tuple[str, int], str] = {
    # 95-series → 64-series (Modern HS upgrade)
    ("95", 8):  "6408",
    ("95", 16): "6416",
}

# ---------------------------------------------------------------------------
# Bit-count over-spec table (Expander group)
# ---------------------------------------------------------------------------
# An 8-bit expander can be replaced by a 16-bit one (unused pins float/GND).
# Note: requires PCB change — larger pin count → larger package body.

BIT_UPGRADE: Dict[str, str] = {
    "534":  "555",
    "535":  "555",
    "536":  "539",
    "537":  "539",
    "538":  "555",
    "6408": "6416",
}

# ---------------------------------------------------------------------------
# Mux channel down-spec table (Mux group)
# ---------------------------------------------------------------------------
# An 8-channel switch can be replaced by a 4-channel one ONLY if channels 5-8
# are confirmed unused on the PCB.

MUX_CHANNEL_DOWNSPEC: Dict[str, str] = {
    "548": "544",  # 8-ch → 4-ch (INT version)
    "548": "546",  # 8-ch → 4-ch (no INT)
}

# For the mux down-spec we keep a list to emit multiple options
MUX_CHANNEL_DOWNSPEC_OPTIONS: Dict[str, List[str]] = {
    "548": ["544", "546"],
    "545": ["543"],
    "544": ["543"],
}

# ---------------------------------------------------------------------------
# Buffer / Hub upgrade tables (Buffer group)
# ---------------------------------------------------------------------------

# A-version upgrade: same device with suffix "A" → improved noise immunity
# (already handled generically by address-variant loop; listed here for comment)

# Hot-swap upgrade: TCA9517 → TCA4311 allows live-insertion on the I²C bus
BUFFER_HOTSWAP_UPGRADE: Dict[str, str] = {
    "9517": "4311",
}

# ---------------------------------------------------------------------------
# Legacy prefix (NXP/Philips)
# ---------------------------------------------------------------------------
# The PCA series uses the same sub-series digit and device number as TCA.
# TCA9534 → PCA9534 (direct drop-in; TCA adds improved ESD + lower standby).

LEGACY_PREFIX = "PCA"

# ---------------------------------------------------------------------------
# Address variants
# ---------------------------------------------------------------------------

ADDRESS_VARIANTS: List[str] = ["", "A", "B"]

# ---------------------------------------------------------------------------
# Package map
# ---------------------------------------------------------------------------

PACKAGE_MAP: Dict[str, Dict] = {
    # ── Leaded SMD ────────────────────────────────────────────────────────────
    "D":    {"name": "SOIC",    "smd": True,  "group": "soic",   "pitch_mm": 1.27},
    "DW":   {"name": "SOIC-W",  "smd": True,  "group": "soic_w", "pitch_mm": 1.27},
    "PWR":  {"name": "TSSOP",   "smd": True,  "group": "tssop",  "pitch_mm": 0.65},
    "PW":   {"name": "TSSOP",   "smd": True,  "group": "tssop",  "pitch_mm": 0.65},
    "DB":   {"name": "SSOP",    "smd": True,  "group": "ssop",   "pitch_mm": 0.65},
    "DGS":  {"name": "VSSOP",   "smd": True,  "group": "vssop",  "pitch_mm": 0.50},
    "DCU":  {"name": "VSSOP",   "smd": True,  "group": "vssop",  "pitch_mm": 0.50},
    # ── Leadless SMD ──────────────────────────────────────────────────────────
    "RGY":  {"name": "VQFN",    "smd": True,  "group": "vqfn",   "pitch_mm": 0.50},
    "RVB":  {"name": "WQFN",    "smd": True,  "group": "wqfn",   "pitch_mm": 0.50},
    "RGE":  {"name": "VQFN",    "smd": True,  "group": "vqfn",   "pitch_mm": 0.50},
    "YZP":  {"name": "DSBGA",   "smd": True,  "group": "dsbga",  "pitch_mm": 0.40},
    # ── Through-hole ──────────────────────────────────────────────────────────
    "N":    {"name": "PDIP",    "smd": False, "group": "dip",    "pitch_mm": 2.54},
}

# Packages requiring PCB redesign when substituting (different footprint group)
FUNCTIONAL_ALT_GROUPS: Dict[str, List[str]] = {
    "tssop":  ["soic", "vqfn"],
    "soic":   ["tssop", "vqfn"],
    "soic_w": ["tssop", "soic"],
    "vqfn":   ["tssop", "soic"],
    "wqfn":   ["tssop", "soic"],
    "vssop":  ["tssop"],
    "ssop":   ["tssop", "soic"],
    "dip":    ["soic"],
}

# ---------------------------------------------------------------------------
# Packing codes
# ---------------------------------------------------------------------------

PACKING_CODES: Dict[str, str] = {
    "R": "Large tape & reel (3 000 pcs)",
    "T": "Small tape & reel / tape (250 pcs)",
    "":  "Tube / tray",
}

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _build_input_issue(mpn: str, reason: str) -> Dict:
    return {
        "series": "UNKNOWN",
        "substitutions": [{"part_number": mpn, "type": "Input Issue", "details": reason}],
    }


def _build_mpn(sub: str, device: str, variant: str, package: str, packing: str) -> str:
    return f"TCA{sub}{device}{variant}{package}{packing}"


def _find_package(suffix: str) -> Optional[str]:
    """Greedy longest-match package code at the start of *suffix*."""
    for length in (3, 2, 1):
        candidate = suffix[:length]
        if candidate and candidate in PACKAGE_MAP:
            return candidate
    return None


def _packages_in_group(pkg_code: str) -> List[str]:
    target_group = PACKAGE_MAP.get(pkg_code, {}).get("group")
    if not target_group:
        return [pkg_code]
    return [c for c, info in PACKAGE_MAP.items() if info.get("group") == target_group]


def _packages_in_functional_groups(pkg_code: str) -> List[str]:
    target_group = PACKAGE_MAP.get(pkg_code, {}).get("group")
    if not target_group:
        return []
    alt_groups = FUNCTIONAL_ALT_GROUPS.get(target_group, [])
    return [c for c, info in PACKAGE_MAP.items()
            if c != pkg_code and info.get("group") in alt_groups]


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def _parse_tca_series(mpn: str) -> Dict:
    """Decompose a TCA3/TCA9 MPN into its segments.

    Returns dict with: valid, sub, device, variant, package, packing, mpn
    or valid=False + reason on failure.
    """
    cleaned = mpn.strip().upper()

    if not cleaned.startswith("TCA"):
        return {"valid": False, "reason": "MPN does not start with the TCA prefix.", "mpn": cleaned}

    tail = cleaned[3:]

    # Sub-series digit
    if not tail or tail[0] not in SUB_SERIES:
        known = " / ".join(SUB_SERIES.keys())
        return {
            "valid": False,
            "reason": (
                f"Expected sub-series digit ({known}) at position 4 of '{cleaned}'. "
                f"Got '{tail[0] if tail else '<empty>'}'."
            ),
            "mpn": cleaned,
        }

    sub  = tail[0]
    tail = tail[1:]

    # Device number: 3–4 consecutive digits
    device = ""
    for ch in tail:
        if ch.isdigit():
            device += ch
        else:
            break

    if len(device) < 3:
        return {
            "valid": False,
            "reason": (
                f"Expected a 3- or 4-digit device number after TCA{sub} in '{cleaned}'. "
                f"Got '{device or '<none>'}'."
            ),
            "mpn": cleaned,
        }

    tail = tail[len(device):]

    # Optional address variant
    variant = ""
    if tail and tail[0] in ("A", "B"):
        variant = tail[0]
        tail    = tail[1:]

    # Package code (longest match)
    pkg_code = _find_package(tail)
    if pkg_code is None:
        return {
            "valid": False,
            "reason": (
                f"Cannot identify a package code in '{tail}' for "
                f"TCA{sub}{device}{variant}. Check the package suffix."
            ),
            "mpn": cleaned,
        }

    after_pkg = tail[len(pkg_code):]

    # Packing code
    packing = ""
    if after_pkg[:1] in ("R", "T"):
        packing = after_pkg[:1]
        after_pkg = after_pkg[1:]

    # Optional automotive grade suffix, e.g. Q1
    if after_pkg == "Q1":
        after_pkg = ""

    if after_pkg:
        return {
            "valid": False,
            "reason": (
                f"Unexpected trailing characters '{after_pkg}' after package "
                f"'{pkg_code}' in '{cleaned}'. Verify the part number."
            ),
            "mpn": cleaned,
        }

    return {
        "valid":   True,
        "sub":     sub,
        "device":  device,
        "variant": variant,
        "package": pkg_code,
        "packing": packing,
        "mpn":     cleaned,
    }


# ---------------------------------------------------------------------------
# Group-specific substitution blocks
# ---------------------------------------------------------------------------

def _expander_subs(
    sub: str, device: str, variant: str, package: str, packing: str,
    dev_info: Dict, pkg_name: str,
) -> List[Dict]:
    """Return substitutions specific to the IO Expander function group."""
    results: List[Dict] = []
    io_bits    = dev_info.get("io_bits", 0)
    func_fam   = dev_info.get("func_family", "95")

    # ── Cross-family upgrade: 95-series → 64-series ──────────────────────────
    # The 64-series is faster (Fast-Mode Plus, 1 MHz) and has configurable
    # pull-ups and a better-defined power-on reset state.
    if func_fam == "95":
        upgraded_dev = EXPANDER_CROSS_UPGRADE.get((func_fam, io_bits))
        if upgraded_dev:
            up_info = DEVICE_INFO.get(upgraded_dev, {})
            if up_info.get("no_sub"):
              cross_mpn = f"TCA{upgraded_dev}{variant}{package}{packing}"
            else:
              cross_mpn = _build_mpn(sub, upgraded_dev, variant, package, packing)
              results.append({
                    "part_number": cross_mpn,
                "type": "Family Upgrade",
                "details": (
                    f"Upgrade to 64-series: {up_info.get('desc', upgraded_dev)}. "
                    "Faster (Fast-Mode Plus 1 MHz), configurable pull-ups, improved "
                    "power-on reset state. Pin-compatible; verify I²C register map."
                ),
            })
    elif func_fam == "64":
        # Reverse: suggest the legacy-compatible 95-series if availability is needed
        legacy_dev_map = {8: "534", 16: "555"}
        legacy_dev = legacy_dev_map.get(io_bits)
        if legacy_dev:
            leg_info = DEVICE_INFO.get(legacy_dev, {})
            results.append({
                "part_number": _build_mpn(sub, legacy_dev, variant, package, packing),
                "type": "Legacy Equivalent",
                "details": (
                    f"Legacy-compatible 95-series: {leg_info.get('desc', legacy_dev)}. "
                    "Wider supply availability; PCA-series direct replacement. "
                    "I²C Fast Mode only (400 kHz)."
                ),
            })

    # ── Bit-count over-spec upgrade (8-bit → 16-bit) ─────────────────────────
    upgraded_bits_dev = BIT_UPGRADE.get(device)
    if upgraded_bits_dev:
        up_info = DEVICE_INFO.get(upgraded_bits_dev, {})
        results.append({
            "part_number": _build_mpn(sub, upgraded_bits_dev, variant, package, packing),
            "type": "Functional Upgrade",
            "details": (
                f"Bit-count over-spec → {up_info.get('desc', upgraded_bits_dev)}. "
                "Unused I/O pins can be tied to VCC or GND. "
                "Requires PCB layout change — body and pin count will increase "
                "(e.g., 16-pin TSSOP → 24-pin TSSOP)."
            ),
        })

    return results
    def _expander_subs(
        sub: str, device: str, variant: str, package: str, packing: str,
        dev_info: Dict, pkg_name: str,
    ) -> List[Dict]:
        """Return substitutions specific to the IO Expander function group."""
        results: List[Dict] = []
        io_bits  = dev_info.get("io_bits", 0)
        func_fam = dev_info.get("func_family", "95")

        # ── Cross-family upgrade: 95-series → 64-series ──────────────────────────
        # TCA6408 / TCA6416 do NOT carry the sub-series digit in their MPN.
        # They are output as TCA6408APWR, NOT TCA96408APWR.
        if func_fam == "95":
            upgraded_dev = EXPANDER_CROSS_UPGRADE.get((func_fam, io_bits))
            if upgraded_dev:
                up_info = DEVICE_INFO.get(upgraded_dev, {})
                if up_info.get("no_sub"):
                    cross_mpn = f"TCA{upgraded_dev}{variant}{package}{packing}"
                else:
                    cross_mpn = _build_mpn(sub, upgraded_dev, variant, package, packing)
                results.append({
                    "part_number": cross_mpn,
                    "type": "Family Upgrade",
                    "details": (
                        f"Upgrade to 64-series: {up_info.get('desc', upgraded_dev)}. "
                        "Faster (Fast-Mode Plus 1 MHz), configurable pull-ups, improved "
                        "power-on reset state. Pin-compatible; verify I²C register map."
                    ),
                })
        elif func_fam == "64":
            # Reverse: suggest the legacy-compatible 95-series if availability is needed
            legacy_dev_map = {8: "534", 16: "555"}
            legacy_dev = legacy_dev_map.get(io_bits)
            if legacy_dev:
                leg_info = DEVICE_INFO.get(legacy_dev, {})
                results.append({
                    "part_number": _build_mpn(sub, legacy_dev, variant, package, packing),
                    "type": "Legacy Equivalent",
                    "details": (
                        f"Legacy-compatible 95-series: {leg_info.get('desc', legacy_dev)}. "
                        "Wider supply availability; PCA-series direct replacement. "
                        "I²C Fast Mode only (400 kHz)."
                    ),
                })

        # ── Bit-count over-spec upgrade (8-bit → 16-bit) ─────────────────────────
        upgraded_bits_dev = BIT_UPGRADE.get(device)
        if upgraded_bits_dev:
            up_info = DEVICE_INFO.get(upgraded_bits_dev, {})
            results.append({
                "part_number": _build_mpn(sub, upgraded_bits_dev, variant, package, packing),
                "type": "Functional Upgrade",
                "details": (
                    f"Bit-count over-spec → {up_info.get('desc', upgraded_bits_dev)}. "
                    "Unused I/O pins can be tied to VCC or GND. "
                    "Requires PCB layout change — body and pin count will increase "
                    "(e.g., 16-pin TSSOP → 24-pin TSSOP)."
                ),
            })

        return results
    def _expander_subs(
        sub: str, device: str, variant: str, package: str, packing: str,
        dev_info: Dict, pkg_name: str,
    ) -> List[Dict]:
        """Return substitutions specific to the IO Expander function group."""
        results: List[Dict] = []
        io_bits  = dev_info.get("io_bits", 0)
        func_fam = dev_info.get("func_family", "95")

        # ── Cross-family upgrade: 95-series → 64-series ──────────────────────────
        # TCA6408 / TCA6416 do NOT carry a sub-series digit in their MPN:
        #   TCA6408APWR  (correct)   vs   TCA96408APWR  (wrong)
        # The "no_sub" flag in DEVICE_INFO signals this difference.
        if func_fam == "95":
            upgraded_dev = EXPANDER_CROSS_UPGRADE.get((func_fam, io_bits))
            if upgraded_dev:
                up_info = DEVICE_INFO.get(upgraded_dev, {})
                if up_info.get("no_sub"):
                    cross_mpn = f"TCA{upgraded_dev}{variant}{package}{packing}"
                else:
                    cross_mpn = _build_mpn(sub, upgraded_dev, variant, package, packing)
                results.append({
                    "part_number": cross_mpn,
                    "type": "Family Upgrade",
                    "details": (
                        f"Upgrade to 64-series: {up_info.get('desc', upgraded_dev)}. "
                        "Faster (Fast-Mode Plus 1 MHz), configurable pull-ups, improved "
                        "power-on reset state. Pin-compatible; verify I²C register map."
                    ),
                })
        elif func_fam == "64":
            # Reverse: suggest the legacy-compatible 95-series for broader availability
            legacy_dev_map = {8: "534", 16: "555"}
            legacy_dev = legacy_dev_map.get(io_bits)
            if legacy_dev:
                leg_info = DEVICE_INFO.get(legacy_dev, {})
                results.append({
                    "part_number": _build_mpn(sub, legacy_dev, variant, package, packing),
                    "type": "Legacy Equivalent",
                    "details": (
                        f"Legacy-compatible 95-series: {leg_info.get('desc', legacy_dev)}. "
                        "Wider supply availability; PCA-series direct replacement. "
                        "I²C Fast Mode only (400 kHz)."
                    ),
                })

        # ── Bit-count over-spec upgrade (8-bit → 16-bit) ─────────────────────────
        upgraded_bits_dev = BIT_UPGRADE.get(device)
        if upgraded_bits_dev:
            up_info = DEVICE_INFO.get(upgraded_bits_dev, {})
            results.append({
                "part_number": _build_mpn(sub, upgraded_bits_dev, variant, package, packing),
                "type": "Functional Upgrade",
                "details": (
                    f"Bit-count over-spec → {up_info.get('desc', upgraded_bits_dev)}. "
                    "Unused I/O pins can be tied to VCC or GND. "
                    "Requires PCB layout change — body and pin count will increase "
                    "(e.g., 16-pin TSSOP → 24-pin TSSOP)."
                ),
            })

        return results


def _mux_subs(
    sub: str, device: str, variant: str, package: str, packing: str,
    dev_info: Dict, pkg_name: str,
) -> List[Dict]:
    """Return substitutions specific to the Multiplexer function group."""
    results: List[Dict] = []
    channels = dev_info.get("channels", 0)

    # ── Channel down-spec ─────────────────────────────────────────────────────
    # A higher-channel-count switch can be replaced by a lower-channel device
    # ONLY if the upper channels are confirmed unused on the PCB.
    for alt_dev in MUX_CHANNEL_DOWNSPEC_OPTIONS.get(device, []):
        alt_info     = DEVICE_INFO.get(alt_dev, {})
        alt_channels = alt_info.get("channels", 0)
        results.append({
            "part_number": _build_mpn(sub, alt_dev, variant, package, packing),
            "type": "Channel Down-Spec",
            "details": (
                f"Reduces switch channels from {channels} to {alt_channels} "
                f"({alt_info.get('desc', alt_dev)}). "
                f"CAUTION: Down-spec — valid ONLY if channels {alt_channels + 1}–{channels} "
                "are confirmed unused on the PCB schematic."
            ),
        })

    return results


def _buffer_subs(
    sub: str, device: str, variant: str, package: str, packing: str,
    dev_info: Dict, pkg_name: str,
) -> List[Dict]:
    """Return substitutions specific to the Buffer / Hub function group."""
    results: List[Dict] = []

    # ── Hot-swap upgrade ──────────────────────────────────────────────────────
    # The TCA4311 adds hot-swap / live-insertion capability over the TCA9517 buffer.
    hotswap_dev = BUFFER_HOTSWAP_UPGRADE.get(device)
    if hotswap_dev:
        hs_info = DEVICE_INFO.get(hotswap_dev, {})
        results.append({
            "part_number": _build_mpn(sub, hotswap_dev, variant, package, packing),
            "type": "Hot-Swap Upgrade",
            "details": (
                f"Upgrade to {hs_info.get('desc', hotswap_dev)}. "
                "Adds hot-swap / live-insertion protection — required if the I²C bus "
                "must support card insertion while powered. Pin-compatible; verify "
                "enable/fault pin usage."
            ),
        })

    return results


# ---------------------------------------------------------------------------
# Main substitution generator
# ---------------------------------------------------------------------------

def generate_tca_substitutions(cleaned: str) -> Dict:
    """Generate an ordered substitution list for a TI TCA3/TCA9 part number.

    Universal substitution ladder (all function groups):
      1. Original
      2. Packing change       — fully interchangeable
      3. Address variant swap — pin-compatible; I²C address differs (SW change)
      4. Voltage grade swap   — TCA9 → TCA3 for VCC ≤ 3.6 V systems
      5. Drop-in package swap — same footprint group; no PCB change
      6. Function-group subs  — group-specific rules (see decision tree in docstring)
      7. Functional pkg swap  — different footprint; PCB redesign required
      8. Legacy PCA cross-ref — NXP/Philips PCA equivalent; improved ESD in TCA
    """
    parsed = _parse_tca_series(cleaned)
    if not parsed.get("valid"):
        return _build_input_issue(
            cleaned,
            parsed.get("reason", "Unrecognized TI TCA-series MPN format"),
        )

    sub     = parsed["sub"]
    device  = parsed["device"]
    variant = parsed["variant"]
    package = parsed["package"]
    packing = parsed["packing"]

    sub_info   = SUB_SERIES[sub]
    pkg_info   = PACKAGE_MAP.get(package, {})
    pkg_name   = pkg_info.get("name", package)
    dev_info   = DEVICE_INFO.get(device, {})
    dev_desc   = dev_info.get("desc", f"I²C Interface Device {device}")
    func_group = _infer_func_group(device)
    func_fam   = _infer_func_family(device)

    # PCA legacy cross-refs use the same sub-series digit + device number
    is_pca_compatible = func_fam in ("95", "64", "954")

    series_label  = f"TCA{sub}{device}"
    substitutions: List[Dict] = []

    # ── 1. Original ──────────────────────────────────────────────────────────
    substitutions.append({
        "part_number": parsed["mpn"],
        "type": "Original",
        "details": (
            f"{dev_desc} | Package: {pkg_name} "
            f"| VCC: {sub_info['vcc']} | Max I²C: {sub_info['freq']}"
        ),
    })

    # ── 2. Packing change ────────────────────────────────────────────────────
    for packing_code, packing_desc in PACKING_CODES.items():
        if packing_code == packing:
            continue
        substitutions.append({
            "part_number": _build_mpn(sub, device, variant, package, packing_code),
            "type": "Exact Match",
            "details": f"Packing change only ({packing_desc}). Fully interchangeable.",
        })

    # ── 3. Address variant swap ───────────────────────────────────────────────
    # "A" / "B" variants share identical silicon; only the factory-trimmed
    # I²C slave address differs.  Pin-compatible drop-in; firmware update required.
    for alt_variant in ADDRESS_VARIANTS:
        if alt_variant == variant:
            continue
        substitutions.append({
            "part_number": _build_mpn(sub, device, alt_variant, package, packing),
            "type": "Address Variant",
            "details": (
                f"Pin-compatible drop-in (TCA{sub}{device}{alt_variant}). "
                "CAUTION: I²C slave address is different. "
                "Software / firmware update required to change the address pointer."
            ),
        })

    # ── 4. Voltage grade upgrade (TCA9 → TCA3) ───────────────────────────────
    upgraded_sub = VOLTAGE_GRADE_UPGRADE.get(sub)
    if upgraded_sub:
        upgraded_info = SUB_SERIES[upgraded_sub]
        substitutions.append({
            "part_number": _build_mpn(upgraded_sub, device, variant, package, packing),
            "type": "Voltage Grade Upgrade",
            "details": (
                f"Low-voltage variant ({upgraded_info['vcc']}). "
                "Use only if VCC ≤ 3.6 V — ideal for 1.8 V / 1.2 V processor rails. "
                f"Supports up to {upgraded_info['freq']} (Fast Mode Plus). "
                "NOT compatible with 5 V bus; verify system VCC before substituting."
            ),
        })

    # ── 5. Drop-in package swap (same footprint group) ───────────────────────
    group_peers = _packages_in_group(package)
    for alt_pkg in sorted(group_peers):
        if alt_pkg == package:
            continue
        alt_pkg_name = PACKAGE_MAP[alt_pkg]["name"]
        substitutions.append({
            "part_number": _build_mpn(sub, device, variant, alt_pkg, packing),
            "type": "Package Substitute",
            "details": (
                f"Drop-in footprint substitute: {pkg_name} → {alt_pkg_name}. "
                "Same pin count and pad layout. No PCB redesign required."
            ),
        })

    # ── 6. Function-group specific substitutions ──────────────────────────────
    if func_group == FUNC_GROUP_EXPANDER:
        substitutions.extend(_expander_subs(sub, device, variant, package, packing, dev_info, pkg_name))
    elif func_group == FUNC_GROUP_MUX:
        substitutions.extend(_mux_subs(sub, device, variant, package, packing, dev_info, pkg_name))
    elif func_group == FUNC_GROUP_BUFFER:
        substitutions.extend(_buffer_subs(sub, device, variant, package, packing, dev_info, pkg_name))

    # ── 7. Functional package swap (different footprint group) ───────────────
    functional_alts = _packages_in_functional_groups(package)
    for alt_pkg in sorted(functional_alts):
        alt_pkg_name = PACKAGE_MAP[alt_pkg]["name"]
        substitutions.append({
            "part_number": _build_mpn(sub, device, variant, alt_pkg, packing),
            "type": "Package Substitute",
            "details": (
                f"Functional package change: {pkg_name} → {alt_pkg_name}. "
                "Electrically identical but requires PCB redesign (different footprint)."
            ),
        })

    # ── 8. Legacy PCA cross-reference ────────────────────────────────────────
    # TCA9534 ↔ PCA9534 etc.  Same sub-series digit + device number.
    # TCA adds improved ESD protection and lower standby current over PCA.
    if is_pca_compatible:
        pca_note = (
            "Direct drop-in equivalent from the NXP/Philips PCA legacy line. "
            "TCA version offers improved ESD protection and lower standby current."
        )
    else:
        pca_note = (
            "NXP/Philips PCA-series cross-reference. "
            "Verify full pin-to-pin and register-map compatibility before substituting."
        )
    substitutions.append({
        "part_number": f"{LEGACY_PREFIX}{sub}{device}{variant}{package}{packing}",
        "type": "Legacy Cross-Reference",
        "details": pca_note,
    })

    return {
        "series": series_label,
        "substitutions": substitutions,
    }
