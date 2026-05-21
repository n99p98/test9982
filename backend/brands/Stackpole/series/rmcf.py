"""
Stackpole thick-film chip resistor generator.

Supported series:
- RMCF: standard thick-film
- RMCP: high-power film (same footprint as RMCF)
- RNCP: anti-sulfur general-purpose
"""

from typing import Dict, List, Optional, Tuple
import re

from brands.common import preprocess_placeholders, build_normalization_note


SUPPORTED_SERIES = {"RMCF", "RMCP", "RNCP"}
PACKAGING_CODES = {
	"T": "7\" reel (SMT default)",
	"A": "Bulk packaging",
	"S": "Special packaging",
}

TOLERANCE_DESC = {
	"B": "±0.1%",
	"D": "±0.5%",
	"F": "±1%",
	"J": "±5%",
}

# Best -> worst
TOLERANCE_HIERARCHY = ["B", "D", "F", "J"]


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


def _normalize_part_number(part_number: str) -> Dict:
	cleaned = part_number.replace("-", "")
	if cleaned == part_number:
		return {"normalized": cleaned, "status": "UNCHANGED", "note": None}

	return {
		"normalized": cleaned,
		"status": "NORMALIZED",
		"note": f"Non-structural dashes removed: {part_number} -> {cleaned}",
	}


def _decode_alpha_numeric_value(value_code: str) -> Tuple[Optional[float], bool]:
	"""
	Decode Stackpole alpha-numeric resistor value code into ohms.

	Returns:
		(ohms, is_zero_ohm)
	"""
	code = value_code.strip().upper()

	if code in {"0000", "0R0"}:
		return 0.0, True

	# Character-as-decimal format, e.g. 49R9 / 4K70 / 1M00.
	m = re.fullmatch(r"([0-9]*)([RKM])([0-9]*)", code)
	if m:
		left, marker, right = m.groups()
		if not left and not right:
			return None, False

		whole = float(left) if left else 0.0
		frac = float(f"0.{right}") if right else 0.0
		base = whole + frac

		if marker == "R":
			return base, False
		if marker == "K":
			return base * 1_000.0, False
		return base * 1_000_000.0, False

	# Numeric fallback (3/4-digit EIA style), kept for robust RFQ handling.
	if re.fullmatch(r"\d{3}", code):
		ohms = float(int(code[:2]) * (10 ** int(code[2])))
		return ohms, ohms == 0.0

	if re.fullmatch(r"\d{4}", code):
		ohms = float(int(code[:3]) * (10 ** int(code[3])))
		return ohms, ohms == 0.0

	return None, False


def _parse_stackpole_chip_resistor(part_number: str) -> Optional[Dict]:
	"""
	Parse: [Series][Size][Tolerance][Packaging][Value]
	Example: RMCF0603FT4K70
	"""
	match = re.fullmatch(r"(RMCF|RMCP|RNCP)(\d{4})([BDFJ])([TAS])([A-Z0-9]{3,5})", part_number)
	if not match:
		return None

	series, size, tolerance, packaging, value = match.groups()

	# Prefer Stackpole character-as-decimal patterns, but allow numeric fallback.
	if not re.fullmatch(r"(?:0000|0R0|[0-9]*[RKM][0-9]*|\d{3,4})", value):
		return None

	resistance_ohms, is_zero_ohm = _decode_alpha_numeric_value(value)
	if resistance_ohms is None:
		return None

	return {
		"series": series,
		"size": size,
		"tolerance": tolerance,
		"packaging": packaging,
		"value": value,
		"resistance_ohms": resistance_ohms,
		"is_zero_ohm": is_zero_ohm,
	}


def _build_mpn(series: str, size: str, tolerance: str, packaging: str, value: str) -> str:
	return f"{series}{size}{tolerance}{packaging}{value}"


def _generate_tolerance_substitutions(parsed: Dict, allow_precision_downgrade: bool) -> List[Dict]:
	current = parsed["tolerance"]
	if current not in TOLERANCE_HIERARCHY:
		return []

	idx = TOLERANCE_HIERARCHY.index(current)
	tighter = TOLERANCE_HIERARCHY[:idx]
	looser = TOLERANCE_HIERARCHY[idx + 1 :]

	substitutions: List[Dict] = []

	for tol in tighter:
		substitutions.append(
			{
				"part_number": _build_mpn(parsed["series"], parsed["size"], tol, parsed["packaging"], parsed["value"]),
				"type": "Precision Upgrade",
				"details": (
					f"Tolerance tightened from {TOLERANCE_DESC[current]} to {TOLERANCE_DESC[tol]} "
					"(default direction: looser -> tighter)."
				),
			}
		)

	if allow_precision_downgrade:
		for tol in looser:
			substitutions.append(
				{
					"part_number": _build_mpn(parsed["series"], parsed["size"], tol, parsed["packaging"], parsed["value"]),
					"type": "Precision Downgrade",
					"details": (
						f"Tolerance relaxed from {TOLERANCE_DESC[current]} to {TOLERANCE_DESC[tol]} "
						"(enabled explicitly)."
					),
				}
			)

	return substitutions


def generate_substitutions(
	part_number: str,
	allow_precision_downgrade: bool = False,
	application: Optional[str] = None,
) -> Dict:
	"""
	Generate Stackpole substitutions for RMCF/RMCP/RNCP families.

	Rules implemented:
	- Fixed positional parse
	- Alpha-numeric value decode (R/K/M)
	- Zero-ohm jumper detection
	- RMCF -> RMCP (power ladder)
	- RMCF -> RNCP (anti-sulfur)
	- Precision hierarchy (default tighter-only)
	- Packaging preference to T for SMT
	"""
	pre = preprocess_placeholders(part_number)
	cleaned = pre["cleaned"]

	norm = _normalize_part_number(cleaned)
	normalized = norm["normalized"]
	normalization_note = build_normalization_note(pre, norm)

	parsed = _parse_stackpole_chip_resistor(normalized)
	if not parsed:
		return _build_input_issue(
			normalized,
			"Unsupported Stackpole format. Expected [Series][Size][Tolerance][Packaging][Value], e.g. RMCF0603FT4K70.",
		)

	substitutions: List[Dict] = []
	seen = set()

	def add_sub(part_number_value: str, sub_type: str, details: str) -> None:
		if part_number_value in seen:
			return
		seen.add(part_number_value)
		if normalization_note:
			details = f"{details} | NOTE: {normalization_note}"
		substitutions.append(
			{
				"part_number": part_number_value,
				"type": sub_type,
				"details": details,
			}
		)

	base_details = (
		f"Stackpole {parsed['series']} {parsed['size']}, {TOLERANCE_DESC.get(parsed['tolerance'], parsed['tolerance'])}, "
		f"{PACKAGING_CODES.get(parsed['packaging'], parsed['packaging'])}."
	)
	if parsed["is_zero_ohm"]:
		base_details += " Zero-ohm jumper detected; tolerance-based substitutions are informational only."

	add_sub(normalized, "Original", base_details)

	# Packaging standardization to T (SMT assembly default).
	if parsed["packaging"] != "T":
		add_sub(
			_build_mpn(parsed["series"], parsed["size"], parsed["tolerance"], "T", parsed["value"]),
			"Packaging Substitute",
			"Switched packaging to T (7\" reel), the SMT automation default.",
		)

	# Precision ladder: default to tighter-only substitutions.
	if not parsed["is_zero_ohm"]:
		for sub in _generate_tolerance_substitutions(parsed, allow_precision_downgrade):
			add_sub(sub["part_number"], sub["type"], sub["details"])

	# Power + environment swaps are anchored on baseline RMCF.
	if parsed["series"] == "RMCF":
		rmcp = _build_mpn("RMCP", parsed["size"], parsed["tolerance"], parsed["packaging"], parsed["value"])
		rncp = _build_mpn("RNCP", parsed["size"], parsed["tolerance"], parsed["packaging"], parsed["value"])

		anti_sulfur_detail = (
			"Reliability Upgrade: RNCP series is specialized for sulfur-rich environments "
			"to prevent silver-sulfide open-circuit failures."
		)

		if application and application.strip().lower() in {"industrial", "automotive"}:
			anti_sulfur_detail += " Prioritized for declared industrial/automotive use."

		add_sub(rncp, "Reliability Upgrade", anti_sulfur_detail)
		add_sub(
			rmcp,
			"Power Upgrade",
			"Power Upgrade: High-power film technology allows for 2x wattage handling in an identical footprint.",
		)

	return {
		"series": parsed["series"],
		"substitutions": substitutions,
	}
