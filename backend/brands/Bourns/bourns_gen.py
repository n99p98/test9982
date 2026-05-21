"""
Bourns substitution engine.

Currently supports the Bourns 3296 trimpot family using mechanical-fit rules.
"""

import re
from typing import Dict, List, Optional

from brands.common.utils import preprocess_placeholders, build_normalization_note


SERIES_3296 = "3296"

STYLE_RULES = {
	"W": {
		"adjustment": "Top adjust",
		"pins": "In-line pins",
		"swap_warning": "Cannot swap with X or P without footprint/lead-form changes.",
	},
	"X": {
		"adjustment": "Top adjust",
		"pins": "Staggered pins",
		"swap_warning": "Footprint differs from W/P and cannot be drop-in replaced.",
	},
	"P": {
		"adjustment": "Side adjust",
		"pins": "In-line pins",
		"swap_warning": "Changes user access direction (side access instead of top access).",
	},
	"Y": {
		"adjustment": "Side adjust",
		"pins": "Staggered pins",
		"swap_warning": "Pin geometry does not match W/X/P/Z layouts.",
	},
	"Z": {
		"adjustment": "Side adjust",
		"pins": "Triangular pins",
		"swap_warning": "Triangular/mirrored pin geometry is not drop-in with other styles.",
	},
}

PRODUCT_INDICATORS = {
	"1": "Standard configuration",
	"OT": "Transparent housing",
	"RT": "Ruggedized / mil-spec style",
}


def _decode_resistance_3_digit(code: str) -> Optional[int]:
	"""
	Decode a 3-digit resistor code into ohms.
	Example: 104 => 100000 ohms.
	"""
	if not re.fullmatch(r"\d{3}", code):
		return None

	sig = int(code[:2])
	multiplier = int(code[2])
	return sig * (10 ** multiplier)


def _format_ohms(value_ohms: int) -> str:
	if value_ohms >= 1_000_000:
		if value_ohms % 1_000_000 == 0:
			return f"{value_ohms // 1_000_000} MOhm"
		return f"{value_ohms / 1_000_000:.3f} MOhm"
	if value_ohms >= 1_000:
		if value_ohms % 1_000 == 0:
			return f"{value_ohms // 1_000} kOhm"
		return f"{value_ohms / 1_000:.3f} kOhm"
	return f"{value_ohms} Ohm"


def _normalize_3296_part_number(part_number: str) -> Dict:
	"""
	Normalize spacing and parse 3296 format:
	3296[W|X|P|Y|Z]-[1|OT|RT]-[3-digit resistance][LF optional]
	"""
	compact = part_number.replace(" ", "")

	pattern = re.compile(
		r"^(3296)([WXPYZ])(?:-?(1|OT|RT))?-?(\d{3})(LF)?$"
	)
	match = pattern.fullmatch(compact)
	if not match:
		return {
			"valid": False,
			"normalized": compact,
			"status": "UNPARSEABLE",
			"error": (
				"Invalid 3296 format. Expected: 3296[W|X|P|Y|Z]-[1|OT|RT]-[3-digit resistance][LF]"
			),
		}

	model, style, product_indicator, resistance_code, lf = match.groups()
	effective_indicator = product_indicator or "1"
	is_lf = lf == "LF"
	resistance_ohms = _decode_resistance_3_digit(resistance_code)

	if resistance_ohms is None:
		return {
			"valid": False,
			"normalized": compact,
			"status": "UNPARSEABLE",
			"error": "Invalid resistance code. Use standard 3-digit code, e.g. 102, 103, 104.",
		}

	normalized = f"{model}{style}-{effective_indicator}-{resistance_code}{'LF' if is_lf else ''}"

	status = "NORMALIZED" if normalized != part_number else "UNCHANGED"
	notes: List[str] = []
	if product_indicator is None:
		notes.append("Missing product indicator assumed as -1 (standard configuration).")
	if normalized != compact:
		notes.append("Normalized format to canonical 3296 style.")

	return {
		"valid": True,
		"normalized": normalized,
		"status": status,
		"note": " | ".join(notes) if notes else None,
		"parsed": {
			"model": model,
			"style": style,
			"product_indicator": effective_indicator,
			"resistance_code": resistance_code,
			"resistance_ohms": resistance_ohms,
			"is_lf": is_lf,
		},
	}


def _build_part_number(
	style: str,
	product_indicator: str,
	resistance_code: str,
	is_lf: bool,
) -> str:
	return f"{SERIES_3296}{style}-{product_indicator}-{resistance_code}{'LF' if is_lf else ''}"


def _build_style_mismatch_details(source_style: str, candidate_style: str) -> str:
	source = STYLE_RULES[source_style]
	candidate = STYLE_RULES[candidate_style]

	return (
		"Mechanical Mismatch: "
		f"source={source_style} ({source['adjustment']}, {source['pins']}), "
		f"candidate={candidate_style} ({candidate['adjustment']}, {candidate['pins']}). "
		f"{candidate['swap_warning']}"
	)


def generate_substitutions(part_number: str) -> Dict:
	"""
	Generate Bourns substitutions for the 3296 trimpot family.

	Rules are mechanical-first:
	- Terminal style changes are flagged as mechanical mismatch.
	- Resistance value changes are flagged as value mismatch risk.
	- LF variants are preferred for modern RoHS compliance.
	"""
	preprocess_result = preprocess_placeholders(part_number)
	cleaned = preprocess_result["cleaned"]

	if not cleaned.startswith(SERIES_3296):
		return {
			"series": "UNKNOWN",
			"substitutions": [
				{
					"part_number": cleaned,
					"type": "Input Issue",
					"details": "Unsupported Bourns series. This generator currently supports only 3296.",
				}
			],
		}

	normalize_result = _normalize_3296_part_number(cleaned)
	if not normalize_result["valid"]:
		return {
			"series": SERIES_3296,
			"substitutions": [
				{
					"part_number": cleaned,
					"type": "Input Issue",
					"details": normalize_result["error"],
				}
			],
		}

	normalized = normalize_result["normalized"]
	parsed = normalize_result["parsed"]

	style = parsed["style"]
	indicator = parsed["product_indicator"]
	resistance_code = parsed["resistance_code"]
	resistance_ohms = parsed["resistance_ohms"]
	is_lf = parsed["is_lf"]

	substitutions: List[Dict] = []

	substitutions.append(
		{
			"part_number": normalized,
			"type": "Original",
			"details": (
				f"{STYLE_RULES[style]['adjustment']} / {STYLE_RULES[style]['pins']} | "
				f"Resistance: {resistance_code} ({_format_ohms(resistance_ohms)}) | "
				f"Indicator: {indicator} ({PRODUCT_INDICATORS[indicator]})"
			),
		}
	)

	if not is_lf:
		lf_pn = _build_part_number(style, indicator, resistance_code, True)
		substitutions.append(
			{
				"part_number": lf_pn,
				"type": "RoHS Equivalent",
				"details": "LF suffix added for modern lead-free equivalent.",
			}
		)

	if indicator == "OT":
		standard_pn = _build_part_number(style, "1", resistance_code, is_lf)
		substitutions.append(
			{
				"part_number": standard_pn,
				"type": "Configuration Equivalent",
				"details": (
					"-1 standard configuration is electrically/mechanically compatible with -OT, "
					"but removes transparent housing used for visual inspection/QC."
				),
			}
		)

	for candidate_style in STYLE_RULES:
		if candidate_style == style:
			continue

		mismatch_pn = _build_part_number(candidate_style, indicator, resistance_code, is_lf)
		substitutions.append(
			{
				"part_number": mismatch_pn,
				"type": "Mechanical Mismatch",
				"details": _build_style_mismatch_details(style, candidate_style),
			}
		)

	substitutions.append(
		{
			"part_number": normalized,
			"type": "Value Rule",
			"details": (
				"Value Mismatch: Changing total resistance alters tuning sensitivity and "
				"current draw of the bias circuit."
			),
		}
	)

	final_note = build_normalization_note(preprocess_result, normalize_result)

	result = {
		"series": SERIES_3296,
		"substitutions": substitutions,
	}
	if final_note:
		result["note"] = final_note
	return result
