"""
Texas Instruments TPS5 / TPS6 / TPS7 substitution generator.

Covers TI's modern power portfolio:
  TPS5xx  Buck (Step-down) switching regulators
  TPS6xx  Boost (Step-up) switching regulators
  TPS7xx  LDO linear regulators

Part number anatomy:
  T P S  [sub]  [A]  [func]  [voltage]  [package]  [packing]  [grade]
  ─────   ─     opt   2-4      0/2 dig    1-3 ltr    R/T/""    Q1/EP/""
          dig   acc   dig

  sub      : "5" (Buck) | "6" (Boost) | "7" (LDO)
  A        : High-accuracy / low-noise flag (TPS7 family only).
             Do NOT substitute across the A / non-A boundary.
  func     : 2-4 digit function identifier (architecture-specific)
  voltage  : 2-char fixed code ("33" = 3.3V, "18" = 1.8V …) or
             adjustable code ("01" | "00" | "AD" | "ADJ")
             — absent for most TPS5 / TPS6 parts
  package  : 1-3 uppercase letter code; see PACKAGE_MAP
  packing  : "R" = large reel (3 000 pcs) | "T" = small reel/tube (250 pcs)
  grade    : "Q1" = Automotive (AEC-Q100) | "EP" = Enhanced Product | "" = Commercial

Substitution ladder (priority order):
  1. Exact match (original)
  2. Packing change      — always a drop-in; same footprint, different quantity
  3. Grade upgrade       — Q1 / EP is a higher-reliability drop-in
  4. Revision upgrade    — TPS5/TPS6 rev-letter bump (A → B → C)
  5. Drop-in package     — same footprint group; no PCB change required
  6. Adjustable variant  — TPS7 fixed → ADJ/01 with external feedback resistors
  7. Functional package  — different footprint group; PCB redesign required

Switching-regulator (TPS5/TPS6) safety rules enforced by this engine:
  - No voltage substitution: output voltage is set by the IC, not external
    resistors, so a different voltage code is a different device.
  - Frequency incompatibility warning added to all cross-package suggestions:
    inductor designed for 2 MHz will saturate at 500 kHz.
  - Current rule reminder: I_out(sub) ≥ I_out(original) required.
"""

from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Sub-series metadata
# ---------------------------------------------------------------------------

SUB_SERIES: Dict[str, str] = {
	"5": "Buck (Step-down) Switching Regulator",
	"6": "Boost (Step-up) Switching Regulator",
	"7": "LDO Linear Regulator",
}

# ---------------------------------------------------------------------------
# Voltage encoding
# ---------------------------------------------------------------------------

# 2-char codes that indicate an adjustable-output device
ADJUSTABLE_CODES = frozenset({"01", "00", "AD"})
# 3-char variant (e.g. TPS709ADJ)
ADJUSTABLE_LONG_CODES = frozenset({"ADJ"})

# Human-readable map for common fixed output voltages (2-digit code → voltage string)
FIXED_VOLTAGE_MAP: Dict[str, str] = {
	"08": "0.8 V",
	"09": "0.9 V",
	"10": "1.0 V",
	"11": "1.1 V",
	"12": "1.2 V",
	"15": "1.5 V",
	"18": "1.8 V",
	"25": "2.5 V",
	"28": "2.8 V",
	"30": "3.0 V",
	"33": "3.3 V",
	"50": "5.0 V",
}

# ---------------------------------------------------------------------------
# Grade suffixes
# ---------------------------------------------------------------------------

# Ordered longest-first for greedy suffix stripping
GLOBAL_SUFFIXES: List[str] = ["/NOPB", "-Q1", "Q1", "-EP", "EP", "G4", "E4"]

GRADE_DESCRIPTIONS: Dict[str, str] = {
	"Q1": "Automotive-grade AEC-Q100 (-40°C to 125°C / 150°C)",
	"EP": "Enhanced Product — extended reliability and longevity",
	"":  "Commercial-grade",
}

# Upgrade ladder: what grade(s) can replace a given grade (higher rank only)
GRADE_UPGRADES: Dict[str, List[str]] = {
	"":   ["Q1"],
	"EP": ["Q1"],
	"Q1": [],
}

# ---------------------------------------------------------------------------
# Packing codes
# ---------------------------------------------------------------------------

PACKING_CODES: Dict[str, str] = {
	"R": "Large tape & reel (3 000 pcs)",
	"T": "Small tape & reel / tube (250 pcs)",
	"": "Tube / tray",
}

# ---------------------------------------------------------------------------
# Master Package Map
# ---------------------------------------------------------------------------
#
# Code → {name, pins, smd, group}
# group = compatibility footprint group.
#   Same group → drop-in replacement (pad layout identical).
#   Different group → PCB redesign required.
#
# ⚠  Pin-count note for the SOT-23 family (DBV / DDC / DSG):
#    TI reuses the same 3-letter code for 5-pin and 6-pin SOT-23 variants.
#    The 6th pin (PGOOD / EN) must be verified before swapping within the same
#    sot23 group.  A warning is emitted whenever the pin count strings differ.
#
PACKAGE_MAP: Dict[str, Dict] = {
	# ── SOT-23 family (physically interchangeable pad layout) ─────────────────
	"DBV": {"name": "SOT-23",      "pins": "5/6", "smd": True,  "group": "sot23"},
	"DDC": {"name": "TSOT-23",     "pins": "6",   "smd": True,  "group": "sot23"},   # same pad as DBV
	"DSG": {"name": "TSOT-23-5",   "pins": "5",   "smd": True,  "group": "sot23"},   # same pad as DBV

	# ── SC-70 — physically smaller than SOT-23; NOT footprint-compatible ──────
	"DCK": {"name": "SC-70",       "pins": "5/6", "smd": True,  "group": "sc70"},
	"DYK": {"name": "SC-70-5",     "pins": "5",   "smd": True,  "group": "sc70"},

	# ── SOT-563 — ultra-small; standalone group ───────────────────────────────
	"DRL": {"name": "SOT-563",     "pins": "6",   "smd": True,  "group": "sot563"},

	# ── MSOP / VSSOP ──────────────────────────────────────────────────────────
	"DGN": {"name": "MSOP-8 PowerPAD",  "pins": "8",  "smd": True, "group": "msop8_pp"},
	"DGK": {"name": "VSSOP-8",          "pins": "8",  "smd": True, "group": "vssop8"},
	"DGS": {"name": "MSOP-8",           "pins": "8",  "smd": True, "group": "msop8"},

	# ── SOIC / TSSOP ──────────────────────────────────────────────────────────
	"D":   {"name": "SOIC-8",                "pins": "8",    "smd": True, "group": "soic8"},
	"PW":  {"name": "TSSOP-8",               "pins": "8",    "smd": True, "group": "tssop8"},
	"DDA": {"name": "SOIC-14 PowerPAD",      "pins": "14",   "smd": True, "group": "soic14pp"},
	"PWP": {"name": "TSSOP PowerPAD",        "pins": "8/14", "smd": True, "group": "tssop_pp"},

	# ── Leadless (SON / VSON / QFN) ───────────────────────────────────────────
	"DRB": {"name": "VSON-8",    "pins": "8",   "smd": True, "group": "vson8"},
	"DRC": {"name": "SON-6",     "pins": "6",   "smd": True, "group": "son6"},
	"DRP": {"name": "WSON-6",    "pins": "6",   "smd": True, "group": "son6"},
	"RGE": {"name": "VQFN-16",   "pins": "16",  "smd": True, "group": "vqfn16"},
	"RGT": {"name": "VQFN-16",   "pins": "16",  "smd": True, "group": "vqfn16"},
	"RGW": {"name": "VQFN-20",   "pins": "20",  "smd": True, "group": "vqfn20"},
	"RGY": {"name": "VQFN-14",   "pins": "14",  "smd": True, "group": "vqfn14"},
	"RUQ": {"name": "VQFN-40",   "pins": "40",  "smd": True, "group": "vqfn40"},

	# ── SOT-223 (higher power) ─────────────────────────────────────────────────
	"DCY": {"name": "SOT-223-4", "pins": "4",   "smd": True, "group": "sot223"},
	# WSON – compact leadless (not footprint-compatible with larger SON codes) ─
	"RLT": {"name": "WSON-6 (1.5×1.5 mm)",  "pins": "6",  "smd": True, "group": "wson6_1p5"},
	"RTW": {"name": "WSON-8 (2×2 mm)",      "pins": "8",  "smd": True, "group": "wson8_2x2"},

	# DSBGA / wafer-scale ─────────────────────────────────────────────────────
	"YFF": {"name": "DSBGA-6",   "pins": "6",  "smd": True, "group": "dsbga6"},
	"YFQ": {"name": "DSBGA-9",   "pins": "9",  "smd": True, "group": "dsbga9"},
	"RTY": {"name": "DSBGA-4",   "pins": "4",  "smd": True, "group": "dsbga4"},
	# ── Through-hole ──────────────────────────────────────────────────────────
	"KTT": {"name": "TO-220-3",  "pins": "3",   "smd": False, "group": "to220"},
}

# Revision upgrade ladder for TPS5 / TPS6 switching regulators
REVISION_UPGRADES: Dict[str, str] = {
	"A": "B",
	"B": "C",
	"C": "D",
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


def _strip_global_suffixes(mpn: str) -> Tuple[str, List[str]]:
	"""Strip all known TI global suffixes from the tail; return (stripped, found_list)."""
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


def _find_package(tail: str) -> Optional[Tuple[str, str, str]]:
	"""Locate package code and packing character by scanning backwards from *tail*.

	Strategy
	--------
	1. If the last character is a valid packing designator (R or T), peel it off
	   and try to match a 3-, 2-, or 1-letter package code immediately before it.
	2. If step 1 fails (or the last char is not R/T), look for a 3-, 2-, or
	   1-letter package code sitting at the very end with no packing designator.

	Returns
	-------
	(func_voltage, package_code, packing_code)  or  None if no match found.
	"""
	for try_packing in (True, False):
		if try_packing:
			if not tail or tail[-1] not in ("R", "T"):
				continue
			packing = tail[-1]
			rest = tail[:-1]
		else:
			packing = ""
			rest = tail

		for pkg_len in (3, 2, 1):
			if len(rest) >= pkg_len:
				pkg = rest[-pkg_len:]
				if pkg in PACKAGE_MAP:
					fv = rest[:-pkg_len]
					return (fv, pkg, packing)

	return None


def _is_adjustable(voltage: str) -> bool:
	return voltage in ADJUSTABLE_CODES or voltage in ADJUSTABLE_LONG_CODES


def _voltage_description(voltage: str) -> str:
	if not voltage:
		return "N/A"
	if _is_adjustable(voltage):
		return "Adjustable output (feedback resistors set Vout)"
	return f"Fixed {FIXED_VOLTAGE_MAP.get(voltage, voltage)} output"


def _packages_in_group(pkg_code: str) -> List[str]:
	"""Return all package codes sharing the same footprint group as *pkg_code*."""
	target_group = PACKAGE_MAP.get(pkg_code, {}).get("group")
	if not target_group:
		return [pkg_code]
	return [code for code, info in PACKAGE_MAP.items() if info.get("group") == target_group]


def _build_tps_mpn(
	sub: str,
	accuracy_a: bool,
	func_with_rev: str,
	voltage: str,
	package: str,
	packing: str,
	grade: str,
) -> str:
	"""Reconstruct a TPS MPN from its parsed components.

	Note: grade is appended without a dash separator (canonical TI catalog form).
	"""
	a_str = "A" if accuracy_a else ""
	return f"TPS{sub}{a_str}{func_with_rev}{voltage}{package}{packing}{grade}"


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def _parse_tps(mpn: str) -> Dict:
	"""Decompose a TPS5/6/7 MPN into its constituent segments.

	Returns a dict with keys:
	  valid, sub, accuracy_a, func, voltage, revision, package, packing,
	  grade, global_mods, pkg_info, mpn

	On failure:
	  valid=False, reason, mpn
	"""
	cleaned = mpn.strip().upper()

	if not cleaned.startswith("TPS"):
		return {"valid": False, "reason": "MPN does not start with TPS prefix.", "mpn": cleaned}

	after_tps = cleaned[3:]

	if not after_tps or after_tps[0] not in SUB_SERIES:
		got = after_tps[:1] or "(nothing)"
		return {
			"valid": False,
			"reason": (
				f"Fourth character must be '5' (Buck), '6' (Boost), or '7' (LDO). "
				f"Got: '{got}'. This engine covers TPS5xx, TPS6xx, and TPS7xx only."
			),
			"mpn": cleaned,
		}

	sub = after_tps[0]
	working = after_tps[1:]  # everything after TPS + sub-series digit

	# ── Strip known global suffixes (Q1, EP, /NOPB, G4, E4) ─────────────────
	working, global_mods = _strip_global_suffixes(working)

	# ── Detect grade from stripped suffixes ──────────────────────────────────
	grade = ""
	for mod in global_mods:
		clean_mod = mod.lstrip("-/")
		if clean_mod in GRADE_DESCRIPTIONS and clean_mod:
			grade = clean_mod
			break

	# ── Find package code and packing designator (scan backwards) ────────────
	found = _find_package(working)
	if found is None:
		return {
			"valid": False,
			"reason": (
				f"Cannot identify a known TPS package code in the suffix '{working}'. "
				"Verify the MPN or add the package code to PACKAGE_MAP in TSPX.py."
			),
			"mpn": cleaned,
		}

	fv, package, packing = found

	# ── Parse func + voltage (TPS7) or func + revision (TPS5/6) ──────────────
	accuracy_a = False
	func = fv
	voltage = ""
	revision = ""

	if sub == "7":
		# TPS7 LDO: optional "A" accuracy prefix, then <func_digits><voltage_2char>
		if fv.startswith("A"):
			accuracy_a = True
			fv = fv[1:]

		# Peel last 2 chars as voltage when overall length allows a ≥2-char func
		if len(fv) >= 4 and fv[-2:].isdigit():
			voltage = fv[-2:]
			func = fv[:-2]
		elif len(fv) == 3 and fv[-2:].isdigit():
			voltage = fv[-2:]
			func = fv[:-2]
		elif fv.endswith("ADJ"):
			voltage = "ADJ"
			func = fv[:-3]
		elif len(fv) == 2 and fv.isdigit():
			# Edge case: very short part number where entire remainder is voltage
			voltage = fv
			func = ""
		else:
			# Cannot split cleanly; keep whole segment as func
			func = fv
			voltage = ""

	else:
		# TPS5/TPS6: <numeric func digits>[optional revision letter A/B/C/D]
		if fv and fv[-1].isalpha() and fv[:-1].isdigit():
			revision = fv[-1]
			func = fv[:-1]
		else:
			func = fv
			revision = ""

	pkg_info = PACKAGE_MAP.get(package, {})

	return {
		"valid":      True,
		"sub":        sub,
		"accuracy_a": accuracy_a,
		"func":       func,
		"voltage":    voltage,
		"revision":   revision,
		"package":    package,
		"packing":    packing,
		"grade":      grade,
		"global_mods": global_mods,
		"pkg_info":   pkg_info,
		"mpn":        cleaned,
	}


# ---------------------------------------------------------------------------
# Substitution generator
# ---------------------------------------------------------------------------

def generate_tps_substitutions(cleaned: str) -> Dict:
	"""Generate an ordered substitution list for a TI TPS5/6/7 part number.

	Ladder order:
	  1. Original
	  2. Packing changes      (R ↔ T ↔ tube) — always a drop-in
	  3. Grade upgrade         (→ Q1)          — higher reliability drop-in
	  4. Revision upgrade      (TPS5/6 only: A→B, B→C …)
	  5. Drop-in package subs  (same footprint group; no PCB change)
	  6. Adjustable variant    (TPS7 fixed → 01/ADJ; external resistors needed)
	  7. Functional pkg subs   (different footprint group; PCB redesign required)
	"""
	parsed = _parse_tps(cleaned)
	if not parsed.get("valid"):
		return _build_input_issue(
			cleaned,
			parsed.get("reason", "Unrecognized TI TPS5/6/7 MPN format"),
		)

	sub         = parsed["sub"]
	accuracy_a  = parsed["accuracy_a"]
	func        = parsed["func"]
	voltage     = parsed["voltage"]
	revision    = parsed["revision"]
	package     = parsed["package"]
	packing     = parsed["packing"]
	grade       = parsed["grade"]
	global_mods = parsed["global_mods"]
	pkg_info    = parsed["pkg_info"]

	pkg_name    = pkg_info.get("name", package)
	pkg_group   = pkg_info.get("group", "")
	pkg_pins    = pkg_info.get("pins", "?")
	pkg_smd     = pkg_info.get("smd", True)

	series_label  = f"TPS{sub}"
	sub_desc      = SUB_SERIES[sub]
	is_ldo        = (sub == "7")
	is_switching  = sub in ("5", "6")

	vol_desc  = _voltage_description(voltage)
	acc_note  = " | High-Accuracy / Low-Noise variant (A-family)" if accuracy_a else ""
	grade_note = GRADE_DESCRIPTIONS.get(grade, "Commercial-grade")
	global_note = (
		f" | Global modifier(s) stripped for parsing: {', '.join(global_mods)}"
		if global_mods else ""
	)

	substitutions: List[Dict] = []

	# Convenience closure — rebuilds the MPN varying only the specified fields
	def _mpn(v: str = voltage, pkg: str = package, pk: str = packing, g: str = grade) -> str:
		return _build_tps_mpn(sub, accuracy_a, func + revision, v, pkg, pk, g)

	# ── 1. Original ───────────────────────────────────────────────────────────
	substitutions.append({
		"part_number": parsed["mpn"],
		"type": "Original",
		"details": (
			f"{sub_desc} | Package: {pkg_name} ({pkg_pins}-pin) | "
			f"Voltage: {vol_desc} | Grade: {grade_note}"
			+ acc_note
			+ global_note
		),
	})

	# ── 2. Packing changes ────────────────────────────────────────────────────
	for pk_code, pk_desc in PACKING_CODES.items():
		if pk_code == packing:
			continue
		substitutions.append({
			"part_number": _mpn(pk=pk_code),
			"type": "Packing Change",
			"details": (
				f"Packing swap → {pk_desc}. "
				"Electrically identical; same footprint."
			),
		})

	# ── 3. Grade upgrade ──────────────────────────────────────────────────────
	for better_grade in GRADE_UPGRADES.get(grade, []):
		substitutions.append({
			"part_number": _mpn(g=better_grade),
			"type": "Grade Upgrade",
			"details": (
				f"Grade upgrade: {GRADE_DESCRIPTIONS.get(grade, 'Commercial')} → "
				f"{GRADE_DESCRIPTIONS[better_grade]}. "
				"Automotive-grade part is a higher-reliability drop-in; "
				"fully pin- and footprint-compatible."
			),
		})

	# ── 4. Revision upgrade (TPS5 / TPS6 only) ───────────────────────────────
	if is_switching and revision:
		next_rev = REVISION_UPGRADES.get(revision)
		if next_rev:
			substitutions.append({
				"part_number": _build_tps_mpn(
					sub, accuracy_a, func + next_rev, voltage, package, packing, grade
				),
				"type": "Revision Upgrade",
				"details": (
					f"Revision upgrade: rev-{revision} → rev-{next_rev}. "
					"Revised part typically incorporates errata fixes or minor "
					"performance improvements. Verify datasheet delta before use."
				),
			})

	# ── 5. Drop-in package substitutes (same footprint group) ────────────────
	group_peers = _packages_in_group(package)
	for alt_pkg in sorted(group_peers):
		if alt_pkg == package:
			continue
		alt_info  = PACKAGE_MAP[alt_pkg]
		alt_name  = alt_info["name"]
		alt_pins  = alt_info["pins"]

		# SOT-23 family pin-count warning (5-pin vs 6-pin PGOOD/EN variant)
		if pkg_group == "sot23" and alt_pins != pkg_pins:
			compat_note = (
				f" ⚠  Verify pin count compatibility: "
				f"original is {pkg_name} ({pkg_pins}-pin), substitute is "
				f"{alt_name} ({alt_pins}-pin). Confirm PGOOD / EN pin presence "
				"before substituting."
			)
		else:
			compat_note = " Footprint pad layout identical — no PCB change required."

		substitutions.append({
			"part_number": _mpn(pkg=alt_pkg),
			"type": "Package Substitute",
			"details": (
				f"Drop-in package swap: {pkg_name} ({pkg_pins}-pin) → "
				f"{alt_name} ({alt_pins}-pin)."
				+ compat_note
			),
		})

	# ── 6. Adjustable-voltage variant (TPS7 only, fixed-voltage input) ───────
	if is_ldo and voltage and not _is_adjustable(voltage):
		volt_str = FIXED_VOLTAGE_MAP.get(voltage, voltage)
		# Emit both common adjustable codes used in the TPS7 family
		for adj_code in ("01", "ADJ"):
			substitutions.append({
				"part_number": _mpn(v=adj_code),
				"type": "Functional Equivalent",
				"details": (
					f"Adjustable-output variant of the same IC family "
					f"(fixed {volt_str} → adjustable). "
					f"Voltage output code '{adj_code}'. "
					"Two external feedback resistors required to set Vout. "
					"Use if the fixed-voltage version is unavailable."
				),
			})

	# ── 7. Functional package substitutes (cross-group; PCB redesign needed) ─
	for alt_pkg, alt_info in sorted(PACKAGE_MAP.items()):
		if alt_pkg == package:
			continue
		if alt_info.get("group") == pkg_group:
			continue  # already emitted as drop-in above

		# Do not mix SMD and through-hole
		if alt_info.get("smd") != pkg_smd:
			continue

		alt_name     = alt_info["name"]
		alt_pins_str = alt_info["pins"]

		if is_switching:
			extra = (
				" | ⚠  Switching regulators require adequate thermal management. "
				"Verify package thermal resistance (θJA) and inductor compatibility "
				"(switching frequency / current rating) before substituting."
			)
		else:
			extra = ""

		substitutions.append({
			"part_number": _mpn(pkg=alt_pkg),
			"type": "Package Substitute",
			"details": (
				f"Package swap: {pkg_name} ({pkg_pins}-pin) → "
				f"{alt_name} ({alt_pins_str}-pin). "
				f"WARNING: Different footprint — PCB pad redesign required.{extra}"
			),
		})

	return {
		"series": series_label,
		"substitutions": substitutions,
	}
