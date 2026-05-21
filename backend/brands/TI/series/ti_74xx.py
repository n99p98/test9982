"""
Texas Instruments 74-series substitution generator.
"""
from typing import Dict, List, Optional, Tuple


TECH_COMPATIBILITY = {
	"TTL": ["TTL", "L", "S", "LS", "AS", "ALS", "HCT", "HC", "AHC", "AC", "ACT", "AHCT", "LVC", "ALVC", "AVC", "AUP", "AUC"],
	"L": ["L", "TTL", "LS", "ALS", "HCT", "HC", "AHC", "AC", "ACT", "AHCT", "LVC", "ALVC", "AVC", "AUP", "AUC"],
	"S": ["S", "TTL", "LS", "AS", "HCT", "HC", "AHC", "AC", "ACT", "AHCT", "LVC", "ALVC", "AVC", "AUP", "AUC"],
	"LS": ["LS", "TTL", "L", "S", "AS", "ALS", "HCT", "HC", "AHC", "AC", "ACT", "AHCT", "LVC", "ALVC", "AVC", "AUP", "AUC"],
	"AS": ["AS", "S", "LS", "ALS", "HCT", "HC", "AHC", "AC", "ACT", "AHCT", "LVC", "ALVC", "AVC", "AUP", "AUC"],
	"ALS": ["ALS", "LS", "AS", "HCT", "HC", "AHC", "AC", "ACT", "AHCT", "LVC", "ALVC", "AVC", "AUP", "AUC"],
	"HC": ["HC", "HCT", "AHC", "LS", "AC", "ACT"],
	"HCT": ["HCT", "HC", "AHC", "LS", "AHCT", "ACT"],
	"AHC": ["AHC", "HC", "HCT", "AC", "ACT"],
	"AC": ["AC", "ACT", "AHC", "HC"],
	"ACT": ["ACT", "AC", "AHCT", "HCT"],
	"AHCT": ["AHCT", "HCT", "ACT"],
	"LVC": ["LVC"],
	"ALVC": ["ALVC"],
	"AVC": ["AVC"],
	"AUP": ["AUP"],
	"AUC": ["AUC"],
}


PACKAGE_CODES = {
	"N": "PDIP (Through-Hole)",
	"D": "SOIC (Surface Mount)",
	"PW": "TSSOP (Surface Mount)",
	"DB": "SSOP (Surface Mount)",
	"DCU": "VSSOP (Surface Mount)",
	"DRV": "WSON (Surface Mount)",
	"J": "Ceramic DIP (Through-Hole)",
	"W": "Ceramic Flatpack",
	"FK": "Ceramic LCCC",
	"NS": "Small Outline (Surface Mount)",
	"DGV": "TVSOP (Surface Mount)",
	"RGY": "VQFN (Surface Mount)",
	"ZQW": "Micro QFN (Surface Mount)",
	"DBV": "SOT-23 (Surface Mount)",
	"DCK": "SC70 (Surface Mount)",
	"DRL": "SOT-553 (Surface Mount)",
	"YZP": "DSBGA (Surface Mount)",
}


LEGACY_TTL_TECHS = {"TTL", "L", "S", "LS"}
LOW_VOLTAGE_TECHS = {"LVC", "ALVC", "AVC", "AUP", "AUC"}
INPUT_MISMATCH_SOURCE = {"TTL", "LS", "S", "ALS"}
INPUT_MISMATCH_TARGET = {"HC", "AHC", "AC"}
LITTLE_LOGIC_PREFIXES = ("1G", "2G", "3G")
STANDARD_LOGIC_FUNCTIONS = {"00", "04", "14", "74"}
LITTLE_LOGIC_PACKAGES = {"DBV", "DCK", "DRL", "YZP"}
LEGACY_TTL_PACKAGE_EXCLUDE = {"DCU", "DRV", "RGY", "DGV", "ZQW"}
MILITARY_PACKAGES = {"J", "W", "FK"}
COMMERCIAL_PACKAGES = {"N", "D", "PW", "DB", "NS", "DGV"}
GHOST_EXCLUDE_ALS_AS = {"PW", "DB"}
GHOST_EXCLUDE_AC_ACT = {"DGV"}
N_PACKAGE_SUNSET_TECHS = {"LVC", "ALVC", "AVC"}


def _strip_packing_suffix(mpn: str) -> Tuple[str, Optional[str]]:
	if mpn.endswith("R") or mpn.endswith("T"):
		return mpn[:-1], mpn[-1]
	return mpn, None


def _parse_74_series(mpn: str) -> Dict:
	cleaned = mpn.strip().upper()
	base, packing = _strip_packing_suffix(cleaned)

	# Expected patterns (examples): SN74HC00N, 74HCT14D, SN54LS00N
	# Prefix optional: SN
	# Grade: 54 or 74
	# Family: (empty -> TTL), L, S, LS, AS, ALS, HC, HCT, AHC, AC, ACT, AHCT, LVC, ALVC, AVC, AUP, AUC
	# Function: 2-3 digits
	# Package: N, D, PW, DB, DCU, DRV
	import re

	match = re.match(
		r"^(SN)?(?P<grade>54|74)(?P<family>ALVC|AVC|AUP|AUC|AHCT|ACT|AC|ALS|AS|LS|LVC|AHC|HCT|HC|S|L)?(?P<func>(?:[123]G)?\d{2,3})(?P<pkg>N|D|PW|DB|DCU|DRV|J|W|FK|NS|DGV|RGY|ZQW|DBV|DCK|DRL|YZP)$",
		base,
	)

	if not match:
		return {
			"valid": False,
			"reason": "MPN does not match expected 74-series format",
			"mpn": cleaned,
		}

	groups = match.groupdict()
	family = groups["family"] or "TTL"
	return {
		"valid": True,
		"prefix": "SN" if base.startswith("SN") else "",
		"grade": groups["grade"],
		"family": family,
		"function": groups["func"],
		"package": groups["pkg"],
		"packing": packing,
		"base": base,
		"mpn": cleaned,
	}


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


def _family_segment(family: str) -> str:
	return "" if family == "TTL" else family


def _build_mpn(prefix: str, grade: str, family: str, function: str, package: str, pack: Optional[str]) -> str:
	base = f"{prefix}{grade}{_family_segment(family)}{function}{package}"
	return f"{base}{pack}" if pack else base


def generate_74_series_substitutions(cleaned: str) -> Dict:
	parsed = _parse_74_series(cleaned)
	if not parsed.get("valid"):
		return _build_input_issue(
			cleaned,
			parsed.get("reason", "Unrecognized TI 74-series MPN format"),
		)

	if cleaned.startswith("SNJ54") or cleaned.endswith("-SP") or cleaned.endswith("SP"):
		return _build_input_issue(
			cleaned,
			"Flight hardware detected (SNJ54 or -SP). Do not substitute with commercial parts.",
		)

	prefix = parsed["prefix"]
	grade = parsed["grade"]
	family = parsed["family"]
	function = parsed["function"]
	package = parsed["package"]
	packing = parsed["packing"]

	series = f"{grade}{family}"
	substitutions: List[Dict] = []

	if grade == "54" and package not in MILITARY_PACKAGES:
		return _build_input_issue(
			cleaned,
			"Military-grade 54-series parts must use ceramic packages (J/W/FK).",
		)

	if grade == "74" and package not in COMMERCIAL_PACKAGES:
		return _build_input_issue(
			cleaned,
			"Commercial 74-series parts must use plastic packages (N/D/PW/DB/NS/DGV).",
		)

	if function.startswith(LITTLE_LOGIC_PREFIXES) and package not in LITTLE_LOGIC_PACKAGES:
		return _build_input_issue(
			cleaned,
			"Little Logic (1G/2G/3G) parts must use small packages (DBV/DCK/DRL/YZP).",
		)

	substitutions.append(
		{
			"part_number": parsed["mpn"],
			"type": "Original",
			"details": "Original TI 74-series part",
		}
	)

	other_grade = "54" if grade == "74" else "74"
	substitutions.append(
		{
			"part_number": _build_mpn(prefix, other_grade, family, function, package, packing),
			"type": "Grade Substitute",
			"details": "Swap 74 <-> 54 (commercial vs. military/high-rel)",
		}
	)

	for tech in TECH_COMPATIBILITY.get(family, [family]):
		if tech == family:
			continue
		warnings: List[str] = []
		if tech in LOW_VOLTAGE_TECHS:
			warnings.append("System Voltage Mismatch: 3.3V/1.8V part replacing 5V part. Level shifter required.")
		if family in INPUT_MISMATCH_SOURCE and tech in INPUT_MISMATCH_TARGET:
			warnings.append("Input Mismatch: TTL signals may not trigger CMOS inputs reliably. Use HCT/ACT/AHCT.")
		substitutions.append(
			{
				"part_number": _build_mpn(prefix, grade, tech, function, package, packing),
				"type": "Technology Substitute",
				"details": f"Family swap {family} -> {tech} (check Vcc/logic levels)"
				+ (f" | WARNING: {' '.join(warnings)}" if warnings else ""),
			}
		)

	for pkg_code, pkg_desc in PACKAGE_CODES.items():
		if pkg_code == package:
			continue
		if grade == "54" and pkg_code not in MILITARY_PACKAGES:
			continue
		if grade == "74" and pkg_code not in COMMERCIAL_PACKAGES:
			continue
		if function.startswith(LITTLE_LOGIC_PREFIXES) and pkg_code not in LITTLE_LOGIC_PACKAGES:
			continue
		if function in STANDARD_LOGIC_FUNCTIONS and pkg_code in {"DBV", "DCK", "DRL"}:
			continue
		if family in LEGACY_TTL_TECHS and pkg_code in LEGACY_TTL_PACKAGE_EXCLUDE:
			continue
		if family in {"ALS", "AS"} and pkg_code in GHOST_EXCLUDE_ALS_AS:
			continue
		if family in {"AC", "ACT"} and pkg_code in GHOST_EXCLUDE_AC_ACT:
			continue
		if family in N_PACKAGE_SUNSET_TECHS and pkg_code == "N":
			continue
		substitutions.append(
			{
				"part_number": _build_mpn(prefix, grade, family, function, pkg_code, packing),
				"type": "Package Substitute",
				"details": f"Package swap {package} -> {pkg_code} ({pkg_desc})",
			}
		)

	if packing:
		substitutions.append(
			{
				"part_number": _build_mpn(prefix, grade, family, function, package, None),
				"type": "Packing Substitute",
				"details": "Strip packing suffix (tube/tray vs reel)",
			}
		)
	else:
		substitutions.append(
			{
				"part_number": _build_mpn(prefix, grade, family, function, package, "R"),
				"type": "Packing Substitute",
				"details": "Add packing suffix R (tape & reel)",
			}
		)

	return {
		"series": series,
		"substitutions": substitutions,
	}
