"""
Texas Instruments LM-series substitution generator.

Covers the legacy National Semiconductor / TI LM analog family:
  - Grade-embedded families  (LM158/258/358, LM124/224/324, LM139/239/339, …)
  - Independent-number parts (LM317, LM741, LM386, …)
  - Spec-bump variants        (LM358B, LM358A, …)
  - Global suffix modifiers   (G4, E4, -Q1, -EP)
  - LMV family guard          (blocked – different voltage rail)

Substitution ladder (priority order):
  1. Exact match (original)
  2. Spec-bump upgrade  (B / A)
  3. Grade upgrade       (for grade-embedded families only)
  4. Package substitute  (same footprint group = drop-in; cross-group = warning)
  5. Packing change      (reel size / tube – fully interchangeable)
"""

import re
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Configuration tables
# ---------------------------------------------------------------------------

# Grade-embedded families: key = two-digit function suffix (without grade prefix)
# Hundreds digit encodes temperature grade: 1=Military, 2=Industrial, 3=Commercial
GRADE_EMBEDDED_FUNCTIONS: Dict[str, str] = {
	"11": "Single Comparator (Voltage)",
	"24": "Quad Op-Amp",
	"39": "Quad Comparator (Open Collector)",
	"48": "Quad Op-Amp (Precision)",
	"58": "Dual Op-Amp",
	"79": "Dual Comparator (Open Collector)",
	"93": "Dual Comparator",
}

# Fixed-number functions (no grade encoding in the number itself)
FIXED_NUMBER_FUNCTIONS: Dict[str, str] = {
	"317":  "Positive Adjustable Voltage Regulator",
	"337":  "Negative Adjustable Voltage Regulator",
	"338":  "Positive Fixed/Adjustable Regulator (3 A)",
	"386":  "Audio Power Amplifier",
	"741":  "Single Op-Amp (Legacy)",
	"833":  "Precision Instrumentation Amplifier",
	"2902": "Quad Op-Amp (Extended)",
	"2903": "Dual Comparator (Extended)",
	"2904": "Dual Op-Amp (Extended)",
}

# Temperature grade: digit → metadata
GRADE_HIERARCHY: Dict[str, Dict] = {
	"1": {"name": "Military",   "range": "-55°C to 125°C", "rank": 2},
	"2": {"name": "Industrial", "range": "-25°C to 85°C",  "rank": 1},
	"3": {"name": "Commercial", "range": "0°C to 70°C",    "rank": 0},
}

# For each grade digit, list of grade digits that are "better" (higher rank)
GRADE_UPGRADES: Dict[str, List[str]] = {
	"3": ["2", "1"],
	"2": ["1"],
	"1": [],
}

# ---------------------------------------------------------------------------
# Pin-count-aware package maps
#
# The same suffix letter can mean different things depending on the device's
# pin count.  A flat global map would conflate SOIC-8 and SOIC-14 under "D".
# Instead, we keep three maps – one per pin class – and select the right one
# at parse time based on FUNCTION_PIN_COUNT.
# ---------------------------------------------------------------------------

# Function number (or two-digit key) → pin count of that device
# Grade-embedded keys use the two-digit key (e.g. "58" for LM358/258/158).
# Fixed-number keys use the full number string (e.g. "317").
FUNCTION_PIN_COUNT: Dict[str, int] = {
	# Grade-embedded (two-digit key)
	"11":   8,   # Single Comparator
	"24":  14,   # Quad Op-Amp
	"39":  14,   # Quad Comparator (Open Collector)
	"48":  14,   # Quad Op-Amp (Precision)
	"58":   8,   # Dual Op-Amp
	"79":   8,   # Dual Comparator (Open Collector)
	"93":   8,   # Dual Comparator
	# Fixed-number
	"317":  3,
	"337":  3,
	"338":  3,
	"386":  8,
	"741":  8,
	"833":  8,
	"2902": 14,
	"2903":  8,
	"2904":  8,
	# Fixed-voltage LDO regulators (3-terminal)
	"2940":  3,
	"2941":  3,
}

# ── 8-pin package map ────────────────────────────────────────────────────────
PACKAGE_MAP_8: Dict[str, Dict] = {
	# SMD
	"D":   {"name": "SOIC-8",    "smd": True,  "group": "soic8"},
	"M":   {"name": "SOIC-8",    "smd": True,  "group": "soic8"},   # NS legacy code
	"DGK": {"name": "VSSOP-8",  "smd": True,  "group": "vssop8"},
	"DBV": {"name": "SOT-23-5", "smd": True,  "group": "sot23"},
	"DCY": {"name": "SOT-223-4","smd": True,  "group": "sot223_8"},
	"MDC": {"name": "SOT-223-4","smd": True,  "group": "sot223_8"},
	"PW":  {"name": "TSSOP-8",  "smd": True,  "group": "tssop8"},
	# Through-hole
	"P":   {"name": "PDIP-8",   "smd": False, "group": "dip8"},
	"N":   {"name": "PDIP-8",   "smd": False, "group": "dip8"},
}

# ── 14-pin package map ───────────────────────────────────────────────────────
PACKAGE_MAP_14: Dict[str, Dict] = {
	# SMD
	"D":   {"name": "SOIC-14",   "smd": True,  "group": "soic14"},
	"M":   {"name": "SOIC-14",   "smd": True,  "group": "soic14"},   # NS legacy code
	"DW":  {"name": "SOIC-14W",  "smd": True,  "group": "soic14w"},  # 7.5 mm wide body
	"PW":  {"name": "TSSOP-14",  "smd": True,  "group": "tssop14"},
	"DB":  {"name": "SSOP-14",   "smd": True,  "group": "ssop14"},
	"RGY": {"name": "VQFN-14",  "smd": True,  "group": "vqfn14"},
	# Through-hole
	"P":   {"name": "PDIP-14",  "smd": False, "group": "dip14"},
	"N":   {"name": "PDIP-14",  "smd": False, "group": "dip14"},
	"AN":  {"name": "PDIP-14",  "smd": False, "group": "dip14"},
}

# ── 3-pin package map (voltage regulators) ───────────────────────────────────
PACKAGE_MAP_3: Dict[str, Dict] = {
	# Through-hole
	"T":   {"name": "TO-220-3",                  "smd": False, "group": "to220"},
	"KC":  {"name": "TO-220-3 (plastic isotab)", "smd": False, "group": "to220"},
	"KCT": {"name": "TO-220-3 (insulated tab)",  "smd": False, "group": "to220"},
	"K":   {"name": "TO-3 (metal can)",          "smd": False, "group": "to3"},
	# SMD
	"DCY": {"name": "SOT-223-4", "smd": True,  "group": "sot223_3"},
	"MDC": {"name": "SOT-223-4", "smd": True,  "group": "sot223_3"},
}

# Fallback for unknown pin counts – a conservative superset; used only for
# package lookup when a function is not in FUNCTION_PIN_COUNT.
_PACKAGE_MAP_FALLBACK: Dict[str, Dict] = {
	**PACKAGE_MAP_8,
	**PACKAGE_MAP_14,
	**PACKAGE_MAP_3,
}


def _package_map_for(pin_count: int) -> Dict[str, Dict]:
	"""Return the package map appropriate for the given pin count."""
	if pin_count == 14:
		return PACKAGE_MAP_14
	if pin_count == 3:
		return PACKAGE_MAP_3
	if pin_count == 8:
		return PACKAGE_MAP_8
	return _PACKAGE_MAP_FALLBACK

# Packing code (trailing character after package) → description
# X / Y / YX are the NS (National Semiconductor) legacy packing codes.
PACKING_CODES: Dict[str, str] = {
	"R":  "Large tape & reel (3 000 pcs)",
	"T":  "Small tape & reel / tube (250 pcs)",
	"X":  "Large tape & reel – NS legacy (2 500 pcs)",
	"Y":  "Small tape & reel – NS legacy (250 pcs)",
	"YX": "Cut tape – NS legacy",
	"":   "Tube / tray",
}

# Spec-bump modifiers that appear immediately after the numeric digits
SPEC_MODS = {"B", "A"}

# TI global suffix modifiers stripped before parsing (lead-free, automotive, etc.)
GLOBAL_SUFFIXES = ["/NOPB", "-Q1", "-EP", "G4", "E4"]

# For these part numbers the trailing "T" character is part of the package code
# (TO-220-3), NOT a packing designator.
THROUGH_HOLE_PACKAGE_T_NUMBERS = {"317", "337", "338"}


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


def _strip_global_suffixes(mpn: str) -> Tuple[str, List[str]]:
	"""Remove all known TI global suffix modifiers from the tail of the MPN.

	Returns (stripped_mpn, list_of_found_modifiers).
	Modifiers are checked longest-first and stripped repeatedly until none remain.
	"""
	found: List[str] = []
	changed = True
	while changed:
		changed = False
		for suffix in sorted(GLOBAL_SUFFIXES, key=len, reverse=True):
			if mpn.endswith(suffix):
				mpn = mpn[: -len(suffix)]
				found.append(suffix)
				changed = True
				break
	return mpn, found


def _find_package(suffix: str, pkg_map: Dict[str, Dict]) -> Optional[str]:
	"""Greedy longest-match for a package code at the start of *suffix*.

	Searches within *pkg_map* only, so the result is pin-count correct.
	Returns the matching package code string, or None if no match.
	"""
	for length in (3, 2, 1):
		candidate = suffix[:length]
		if candidate and candidate in pkg_map:
			return candidate
	return None


def _packages_in_group(pkg_code: str, pkg_map: Dict[str, Dict]) -> List[str]:
	"""Return all codes in *pkg_map* that share the same footprint group as *pkg_code*."""
	target_group = pkg_map.get(pkg_code, {}).get("group")
	if not target_group:
		return [pkg_code]
	return [
		code for code, info in pkg_map.items()
		if info.get("group") == target_group
	]


def _build_lm_mpn(
	prefix: str,
	number: str,
	spec_mod: str,
	package: str,
	packing: Optional[str],
) -> str:
	base = f"{prefix}{number}{spec_mod}{package}"
	return f"{base}{packing}" if packing else base


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def _parse_lm_series(mpn: str) -> Dict:
	"""Decompose an LM-series MPN into its constituent segments.

	Returns a dict containing:
	  valid, prefix, number, is_grade_embedded, grade, func_key,
	  func_desc, spec_mod, package, packing, global_mods, mpn
	"""
	cleaned = mpn.strip().upper()

	# ── LMV family guard ────────────────────────────────────────────────────
	if cleaned.startswith("LMV"):
		return {
			"valid": False,
			"reason": (
				"LMV-prefix detected.  LMV parts operate at low voltage (≤5 V) and "
				"are electrically incompatible with the standard LM family (up to 32 V). "
				"Do not substitute across these families."
			),
			"mpn": cleaned,
		}

	if not cleaned.startswith("LM"):
		return {
			"valid": False,
			"reason": "MPN does not start with the LM prefix.",
			"mpn": cleaned,
		}

	# ── Strip global suffix modifiers ────────────────────────────────────────
	working, global_mods = _strip_global_suffixes(cleaned)

	# ── Strip fixed-voltage spec suffix (e.g. -5.0, -3.3, -12) ────────────────
	# These appear in fixed-output regulator MPNs between the packing code and
	# any /NOPB suffix (which has already been removed above).
	voltage_spec = ""
	_vm = re.search(r'-\d+(?:\.\d+)?$', working)
	if _vm:
		voltage_spec = _vm.group(0)
		working = working[:_vm.start()]

	tail = working[2:]  # everything after "LM"

	# ── Extract leading digits (the function number) ────────────────────────
	num_str = ""
	for ch in tail:
		if ch.isdigit():
			num_str += ch
		else:
			break

	if not num_str:
		return {
			"valid": False,
			"reason": "No numeric identifier found after LM prefix.",
			"mpn": cleaned,
		}

	number = num_str
	remainder = tail[len(number):]

	# ── Identify spec modifier (B / A) immediately after number ─────────────
	spec_mod = ""
	if remainder and remainder[0] in SPEC_MODS:
		spec_mod = remainder[0]
		remainder = remainder[1:]

	# ── Determine if this is a grade-embedded number ─────────────────────────
	# Pattern: 3-digit number where hundreds-digit ∈ {1,2,3} and
	# the two-digit tail matches a known function key.
	is_grade_embedded = False
	grade = ""
	func_key = ""
	func_desc = ""

	if (
		len(number) == 3
		and number[0] in GRADE_HIERARCHY
		and number[1:] in GRADE_EMBEDDED_FUNCTIONS
	):
		is_grade_embedded = True
		grade = number[0]
		func_key = number[1:]
		func_desc = GRADE_EMBEDDED_FUNCTIONS[func_key]
	elif number in FIXED_NUMBER_FUNCTIONS:
		func_desc = FIXED_NUMBER_FUNCTIONS[number]
	else:
		func_desc = "Unknown LM function"

	# ── Resolve pin count and select the correct package map ─────────────────
	map_key = func_key if is_grade_embedded else number
	pin_count = FUNCTION_PIN_COUNT.get(map_key, 8)  # default to 8 if unknown
	pkg_map = _package_map_for(pin_count)

	# ── Parse package code (longest match first, within pin-count map) ───────
	pkg_code = _find_package(remainder, pkg_map)
	if pkg_code is None:
		return {
			"valid": False,
			"reason": (
				f"Cannot identify a package code in '{remainder}' "
				f"for LM{number}{spec_mod}.  Check the suffix."
			),
			"mpn": cleaned,
		}

	after_pkg = remainder[len(pkg_code):]

	# ── Resolve packing suffix ───────────────────────────────────────────────
	# A trailing "R" or "T" after the package code is a packing designator,
	# UNLESS the part number is a through-hole regulator and "T" already means
	# the TO-220-3 package (in which case it was already consumed by _find_package).
	packing: Optional[str] = None
	if after_pkg in ("R", "T", "X", "Y", "YX"):
		packing = after_pkg
		after_pkg = ""

	if after_pkg:
		# Unexpected trailing characters – still warn but continue
		return {
			"valid": False,
			"reason": (
				f"Unexpected trailing characters '{after_pkg}' after package code "
				f"'{pkg_code}' in MPN '{cleaned}'.  Verify the part number."
			),
			"mpn": cleaned,
		}

	return {
		"valid": True,
		"prefix": "LM",
		"number": number,
		"is_grade_embedded": is_grade_embedded,
		"grade": grade,
		"func_key": func_key,
		"func_desc": func_desc,
		"spec_mod": spec_mod,
		"package": pkg_code,
		"packing": packing,
		"voltage_spec": voltage_spec,
		"global_mods": global_mods,
		"pin_count": pin_count,
		"pkg_map": pkg_map,
		"mpn": cleaned,
	}


# ---------------------------------------------------------------------------
# Substitution generator
# ---------------------------------------------------------------------------

def generate_lm_substitutions(cleaned: str) -> Dict:
	"""Generate an ordered substitution list for a TI LM-series part number.

	Ladder order:
	  1. Original (exact match)
	  2. Spec-bump upgrade (B / A)
	  3. Grade upgrades (grade-embedded families only)
	  4. Package substitutes (same footprint group = drop-in; cross-group = PCB change)
	  5. Packing changes (always interchangeable)
	"""
	parsed = _parse_lm_series(cleaned)
	if not parsed.get("valid"):
		return _build_input_issue(
			cleaned,
			parsed.get("reason", "Unrecognized TI LM-series MPN format"),
		)

	prefix      = parsed["prefix"]           # "LM"
	number      = parsed["number"]           # e.g. "358"
	spec_mod    = parsed["spec_mod"]         # "" | "B" | "A"
	package     = parsed["package"]          # e.g. "D"
	packing     = parsed["packing"]          # "R" | "T" | None
	is_grade_e  = parsed["is_grade_embedded"]
	grade       = parsed["grade"]           # "1"|"2"|"3" or "" for fixed-number parts
	func_key    = parsed["func_key"]         # "58" or "" for fixed-number parts
	func_desc   = parsed["func_desc"]
	global_mods = parsed["global_mods"]      # ["G4"] etc.

	pkg_map     = parsed["pkg_map"]
	pkg_info    = pkg_map.get(package, {})
	pkg_name    = pkg_info.get("name", package)
	pkg_smd     = pkg_info.get("smd", None)
	pkg_group   = pkg_info.get("group", "")
	pin_count   = parsed["pin_count"]
	grade_name  = GRADE_HIERARCHY.get(grade, {}).get("name", "N/A") if grade else "N/A"

	series_label = f"LM{func_key if is_grade_e else number}"
	substitutions: List[Dict] = []

	global_mod_note = (
		f" | Global modifier(s) stripped for parsing: {', '.join(global_mods)}"
		if global_mods
		else ""
	)

	# ── 1. Original ──────────────────────────────────────────────────────────
	substitutions.append({
		"part_number": parsed["mpn"],
		"type": "Original",
		"details": (
			f"{func_desc} | Package: {pkg_name} | Grade: {grade_name}"
			+ global_mod_note
		),
	})

	# ── 2. Spec-bump upgrade ─────────────────────────────────────────────────
	# If the input has NO spec modifier → suggest the B upgrade (lower Vos).
	# If the input already specifies B or A → do NOT suggest the non-spec version
	# (that would be a downgrade, not a substitute).
	if not spec_mod:
		substitutions.append({
			"part_number": _build_lm_mpn(prefix, number, "B", package, packing),
			"type": "Spec Upgrade",
			"details": (
				"'B' version: lower offset voltage (Vos). "
				"Pin-compatible drop-in upgrade; no footprint or supply change."
			),
		})

	# ── 3. Grade upgrades (grade-embedded families only) ─────────────────────
	if is_grade_e:
		for better_grade in GRADE_UPGRADES.get(grade, []):
			upgraded_number = f"{better_grade}{func_key}"
			substitutions.append({
				"part_number": _build_lm_mpn(prefix, upgraded_number, spec_mod, package, packing),
				"type": "Grade Upgrade",
				"details": (
					f"Temperature grade upgrade: "
					f"{GRADE_HIERARCHY[grade]['range']} ({GRADE_HIERARCHY[grade]['name']}) → "
					f"{GRADE_HIERARCHY[better_grade]['range']} ({GRADE_HIERARCHY[better_grade]['name']})"
				),
			})

	# ── 4a. Drop-in package substitutes (same footprint group) ───────────────
	# Only peers from the same pin-count map are considered.
	group_peers = _packages_in_group(package, pkg_map)
	for alt_pkg in group_peers:
		if alt_pkg == package:
			continue
		substitutions.append({
			"part_number": _build_lm_mpn(prefix, number, spec_mod, alt_pkg, packing),
			"type": "Package Substitute",
			"details": (
				f"Drop-in package swap: {package} ({pkg_name}) → "
				f"{alt_pkg} ({pkg_map.get(alt_pkg, {}).get('name', alt_pkg)}) "
				"| Same footprint – no PCB change needed."
			),
		})

	# ── 4b. Cross-footprint package substitutes (require PCB change) ─────────
	for alt_pkg, alt_info in pkg_map.items():
		if alt_pkg == package or alt_pkg in group_peers:
			continue

		# Never mix SMD and through-hole – always a PCB redesign
		if alt_info.get("smd") != pkg_smd:
			continue

		# Voltage-regulator edge case: block TO-3 (K) ↔ TO-220 (T/KC/KCT)
		# These have different terminal layouts and pinouts.
		if number in THROUGH_HOLE_PACKAGE_T_NUMBERS:
			if alt_info.get("group") != pkg_group:
				continue

		substitutions.append({
			"part_number": _build_lm_mpn(prefix, number, spec_mod, alt_pkg, packing),
			"type": "Package Substitute",
			"details": (
				f"Package swap: {package} ({pkg_name}) → "
				f"{alt_pkg} ({alt_info.get('name', alt_pkg)}) "
				"| WARNING: Different footprint – PCB layout change required."
			),
		})

	# ── 5. Packing changes ───────────────────────────────────────────────────
	current_packing = packing or ""
	for pack_code, pack_desc in PACKING_CODES.items():
		if pack_code == current_packing:
			continue
		substitutions.append({
			"part_number": _build_lm_mpn(prefix, number, spec_mod, package, pack_code or None),
			"type": "Packing Change",
			"details": f"Packing swap → {pack_desc} | Electrically identical.",
		})

	return {
		"series": series_label,
		"substitutions": substitutions,
	}
