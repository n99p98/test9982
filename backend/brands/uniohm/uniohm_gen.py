"""
UniOhm (Uni-Royal) thick-film chip resistor generator.

Supported compact format:
  [SIZE][POWER][TOL][VALUE][PACK][SUFFIX]
Examples:
  0603WAF1002T5E
  0805W8J103TCE
  0402HPF4R70T5E
"""

from typing import Dict, List, Optional
import re

from brands.common import preprocess_placeholders, build_normalization_note


TOLERANCE_DESC = {
	"B": "±0.1%",
	"F": "±1%",
	"G": "±2%",
	"J": "±5%",
}

# Best -> worst
TOLERANCE_HIERARCHY = ["B", "F", "G", "J"]

PACKAGING_SUFFIX_DESC = {
	"5E": "Lead-free standard reel",
	"CE": "Lead-free standard reel (alternate quantity)",
}

PANASONIC_SIZE_MAP = {
	"0201": "1",
	"0402": "2",
	"0603": "3",
	"0805": "6",
	"1206": "8",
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


def _normalize_part_number(part_number: str) -> Dict:
	cleaned = part_number.replace(" ", "").replace("-", "")
	if cleaned == part_number:
		return {"normalized": cleaned, "status": "UNCHANGED", "note": None}

	return {
		"normalized": cleaned,
		"status": "NORMALIZED",
		"note": f"Non-structural separators removed: {part_number} -> {cleaned}",
	}


def _decode_resistance_ohms(value_code: str, tolerance: str) -> Optional[float]:
	code = value_code.strip().upper()

	if "R" in code:
		try:
			return float(code.replace("R", "."))
		except ValueError:
			return None

	if not code.isdigit():
		return None

	# 5% often appears as 3-digit, but some ERP exports pad to 4 with a leading 0.
	if tolerance == "J" and len(code) == 4 and code.startswith("0"):
		code = code[1:]

	if len(code) == 3:
		return float(int(code[:2]) * (10 ** int(code[2])))

	if len(code) == 4:
		return float(int(code[:3]) * (10 ** int(code[3])))

	return None


def _encode_resistance_code(ohms: float, tolerance: str) -> Optional[str]:
	if ohms <= 0:
		return None

	# Keep decimal/R-style for low-ohmic non-integer values.
	if ohms < 100 and abs(ohms - int(ohms)) > 1e-9:
		whole = int(ohms)
		frac = int(round((ohms - whole) * 100))
		return f"{whole}R{frac:02d}"

	int_ohms = int(round(ohms))
	if abs(ohms - int_ohms) > 1e-9:
		return None

	if tolerance == "J":
		for mult in range(0, 10):
			base = int_ohms / (10 ** mult)
			if base.is_integer() and 10 <= int(base) <= 99:
				return f"{int(base):02d}{mult}"
		return None

	for mult in range(0, 10):
		base = int_ohms / (10 ** mult)
		if base.is_integer() and 100 <= int(base) <= 999:
			return f"{int(base):03d}{mult}"
	return None


def _parse_uniohm_thickfilm(part_number: str) -> Optional[Dict]:
	# POWER segment is 2 chars; tolerance follows immediately.
	m = re.fullmatch(
		r"(?P<size>\d{4})(?P<power>WA|WG|W8|W4|AS|HP)(?P<tol>[BFGJ])(?P<value>[A-Z0-9]{3,4})(?P<pack>T)(?P<suffix>5E|CE)",
		part_number,
	)
	if not m:
		return None

	parsed = m.groupdict()
	resistance_ohms = _decode_resistance_ohms(parsed["value"], parsed["tol"])
	if resistance_ohms is None:
		return None

	# Fixed-position tolerance/value sanity checks.
	if parsed["tol"] in {"B", "F", "G"} and len(parsed["value"]) != 4:
		return None
	if parsed["tol"] == "J" and len(parsed["value"]) not in {3, 4}:
		return None

	parsed["resistance_ohms"] = resistance_ohms
	return parsed


def _build_mpn(size: str, power: str, tol: str, value: str, pack: str, suffix: str) -> str:
	return f"{size}{power}{tol}{value}{pack}{suffix}"


def generate_substitutions(part_number: str) -> Dict:
	pre = preprocess_placeholders(part_number)
	cleaned = pre["cleaned"]

	norm = _normalize_part_number(cleaned)
	normalized = norm["normalized"]
	normalization_note = build_normalization_note(pre, norm)

	parsed = _parse_uniohm_thickfilm(normalized)
	if not parsed:
		return _build_input_issue(
			normalized,
			"Unsupported UniOhm format. Expected [SIZE][POWER][TOL][VALUE][T][5E|CE], e.g. 0603WAF1002T5E.",
		)

	substitutions: List[Dict] = []
	seen = set()

	def add_sub(mpn_value: str, sub_type: str, details: str) -> None:
		if mpn_value in seen:
			return
		seen.add(mpn_value)
		if normalization_note:
			details = f"{details} | NOTE: {normalization_note}"
		substitutions.append(
			{
				"part_number": mpn_value,
				"type": sub_type,
				"details": details,
			}
		)

	base_details = (
		f"UniOhm thick-film {parsed['size']}, power code {parsed['power']}, "
		f"{TOLERANCE_DESC.get(parsed['tol'], parsed['tol'])}, "
		f"packaging {parsed['pack']}{parsed['suffix']} ({PACKAGING_SUFFIX_DESC.get(parsed['suffix'], 'lead-free')})."
	)
	add_sub(normalized, "Original", base_details)

	# Packaging suffix swap (5E <-> CE), electrically equivalent.
	alt_suffix = "CE" if parsed["suffix"] == "5E" else "5E"
	add_sub(
		_build_mpn(parsed["size"], parsed["power"], parsed["tol"], parsed["value"], parsed["pack"], alt_suffix),
		"Packing Change",
		f"Small reel change (T{parsed['suffix']} -> T{alt_suffix}). Electrically identical.",
	)

	# HP upgrade for non-HP variants.
	if parsed["power"] != "HP":
		hp_part = _build_mpn(parsed["size"], "HP", parsed["tol"], parsed["value"], parsed["pack"], parsed["suffix"])
		hp_details = "Power Upgrade: UniOhm HP series uses a specialized resistive element for higher wattage in the same footprint."
		if parsed["size"] == "0805":
			hp_details = (
				"Power Upgrade: UniOhm HP series utilizes a specialized resistive element to provide nearly triple the wattage "
				"in the same 0805 footprint."
			)
		add_sub(hp_part, "Power Upgrade", hp_details)

	# Precision upgrades: worse -> better only.
	if parsed["tol"] in TOLERANCE_HIERARCHY:
		idx = TOLERANCE_HIERARCHY.index(parsed["tol"])
		tighter = TOLERANCE_HIERARCHY[:idx]
		for tol in tighter:
			encoded = _encode_resistance_code(parsed["resistance_ohms"], tol)
			if not encoded:
				continue
			add_sub(
				_build_mpn(parsed["size"], parsed["power"], tol, encoded, parsed["pack"], parsed["suffix"]),
				"Precision Upgrade",
				f"Tolerance tightened from {TOLERANCE_DESC[parsed['tol']]} to {TOLERANCE_DESC[tol]}.",
			)

	# Panasonic cross-brand mapping (best effort, 1% only).
	if parsed["tol"] == "F":
		pan_size = PANASONIC_SIZE_MAP.get(parsed["size"])
		if pan_size:
			pan_value = _encode_resistance_code(parsed["resistance_ohms"], "F")
			if pan_value and len(pan_value) == 4:
				add_sub(
					f"ERJ-{pan_size}EKF{pan_value}V",
					"Cross-Brand",
					f"Direct Panasonic equivalent. {parsed['size']} size, matching resistance, 1%.",
				)

	return {
		"series": "UNI_THICK_FILM",
		"substitutions": substitutions,
	}
