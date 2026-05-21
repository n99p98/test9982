"""
Panasonic resistor rule engine for ERJ/ERA ecosystems.

Supported families:
- ERJ, ERJ-P, ERJ-A (thick film)
- ERA, ERA-V, ERA-K (thin film)
"""

import re
from typing import Dict, List, Optional, Tuple

from brands.common.utils import preprocess_placeholders, build_normalization_note


ERJ_SIZE_CODES = {
	"2": "0402",
	"3": "0603",
	"6": "0805",
	"8": "1206",
	"14": "1210",
}

ERA_SIZE_CODES = {
	"2": "0402",
	"3": "0603",
	"6": "0805",
	"8": "1206",
}

ERJ_TOLERANCE_CODES = {
	"D": "±0.5%",
	"F": "±1%",
	"J": "±5%",
}

ERA_TOLERANCE_CODES = {
	"W": "±0.05%",
	"B": "±0.1%",
	"D": "±0.5%",
}

ERA_TCR_CODES = {
	"A": "100 ppm/°C",
	"E": "25 ppm/°C",
	"V": "5 ppm/°C",
}

ERA_TCR_HIERARCHY = ["A", "E", "V"]  # worst -> best


def _decode_resistance_value(code: str) -> Optional[float]:
	"""
	Decode Panasonic resistor value code into ohms.
	Supports:
	- 4-digit (ERJ): 1200 => 120 ohm
	- 3-digit (ERA): 103 => 10k ohm
	- R-decimal: 75R0 => 75.0 ohm
	"""
	if re.fullmatch(r"\d{4}", code):
		return float(int(code[:3]) * (10 ** int(code[3])))

	if re.fullmatch(r"\d{3}", code):
		return float(int(code[:2]) * (10 ** int(code[2])))

	if re.fullmatch(r"\d{1,3}R\d{1,2}", code):
		left, right = code.split("R", 1)
		return float(f"{left}.{right}")

	return None


def _ohms_to_era_3digit(ohms: float) -> Optional[str]:
	"""
	Convert ohms to ERA 3-digit code when exactly representable.
	Example: 10000 -> 103, 120 -> 121, 75 -> 750.
	"""
	if ohms <= 0:
		return None

	for multiplier in range(0, 10):
		scale = 10 ** multiplier
		sig = ohms / scale
		if abs(sig - round(sig)) < 1e-12:
			sig_i = int(round(sig))
			if 10 <= sig_i <= 99:
				return f"{sig_i:02d}{multiplier}"
	return None


def _parse_erj(normalized: str) -> Optional[Dict]:
	compact = normalized.replace("-", "")
	# ERJ + optional family(P/A) + size + feature + characteristics + tolerance + value + packaging
	pattern = re.compile(
		r"^ERJ([PA]?)(14|[2368])([RE])([A-Z])([DFJ])((?:\d{4})|(?:\d{1,3}R\d{1,2}))([A-Z])$"
	)
	match = pattern.fullmatch(compact)
	if not match:
		return None

	family_code, size, feature, characteristics, tolerance, value_code, packaging = match.groups()
	ohms = _decode_resistance_value(value_code)
	if ohms is None:
		return None

	series = "ERJ" if not family_code else f"ERJ-{family_code}"
	return {
		"family": "ERJ",
		"series": series,
		"family_code": family_code,
		"size": size,
		"feature": feature,
		"characteristics": characteristics,
		"tolerance": tolerance,
		"value_code": value_code,
		"packaging": packaging,
		"ohms": ohms,
	}


def _parse_era(normalized: str) -> Optional[Dict]:
	compact = normalized.replace("-", "")
	# ERA + optional variant(V/K) + size + TCR + power + tolerance + value + packaging
	pattern = re.compile(
		r"^ERA([VK]?)([2368])([AEV])([A-Z])([BDW])((?:\d{3})|(?:\d{1,3}R\d{1,2}))([A-Z])$"
	)
	match = pattern.fullmatch(compact)
	if not match:
		return None

	variant, size, tcr, power, tolerance, value_code, packaging = match.groups()
	ohms = _decode_resistance_value(value_code)
	if ohms is None:
		return None

	series = "ERA" if not variant else f"ERA-{variant}"
	return {
		"family": "ERA",
		"series": series,
		"variant": variant,
		"size": size,
		"tcr": tcr,
		"power": power,
		"tolerance": tolerance,
		"value_code": value_code,
		"packaging": packaging,
		"ohms": ohms,
	}


def _canonical_from_erj(parsed: Dict) -> str:
	family_prefix = f"-{parsed['family_code']}" if parsed["family_code"] else "-"
	return (
		f"ERJ{family_prefix}"
		f"{parsed['size']}{parsed['feature']}{parsed['characteristics']}"
		f"{parsed['tolerance']}{parsed['value_code']}{parsed['packaging']}"
	)


def _canonical_from_era(parsed: Dict) -> str:
	variant_prefix = f"-{parsed['variant']}" if parsed["variant"] else "-"
	return (
		f"ERA{variant_prefix}"
		f"{parsed['size']}{parsed['tcr']}{parsed['power']}"
		f"{parsed['tolerance']}{parsed['value_code']}{parsed['packaging']}"
	)


def _build_erj_substitutions(parsed: Dict) -> List[Dict]:
	substitutions: List[Dict] = []
	canonical = _canonical_from_erj(parsed)
	size_desc = ERJ_SIZE_CODES.get(parsed["size"], parsed["size"])
	tol_desc = ERJ_TOLERANCE_CODES.get(parsed["tolerance"], parsed["tolerance"])

	substitutions.append(
		{
			"part_number": canonical,
			"type": "Original",
			"details": (
				f"ERJ thick film ({parsed['series']}) | Size: {size_desc} | "
				f"Tolerance: {tol_desc} | Value: {parsed['value_code']} ({parsed['ohms']} Ohm)"
			),
		}
	)

	if parsed["tolerance"] == "J":
		upgraded = dict(parsed)
		upgraded["tolerance"] = "F"
		substitutions.append(
			{
				"part_number": _canonical_from_erj(upgraded),
				"type": "Tolerance Upgrade",
				"details": "Allowed tolerance improvement: J (±5%) -> F (±1%).",
			}
		)

	# Sister ERJ variants with same footprint logic.
	for sister in ("", "P", "A"):
		if sister == parsed["family_code"]:
			continue
		sister_candidate = dict(parsed)
		sister_candidate["family_code"] = sister
		series_name = "ERJ" if not sister else f"ERJ-{sister}"
		substitutions.append(
			{
				"part_number": _canonical_from_erj(sister_candidate),
				"type": "Sister Series",
				"details": f"Related Panasonic family option: {series_name} (verify application-specific requirements).",
			}
		)

	# Thin-film master upgrade candidate: ERJ -> ERA.
	era_value = _ohms_to_era_3digit(parsed["ohms"])
	if era_value is not None and parsed["size"] in ERA_SIZE_CODES:
		era_tol = "D" if parsed["tolerance"] in ("J", "F", "D") else "D"
		era_candidate = {
			"variant": "",
			"size": parsed["size"],
			"tcr": "E",  # 25 ppm default upgrade target
			"power": "E",
			"tolerance": era_tol,
			"value_code": era_value,
			"packaging": "V",
		}
		substitutions.append(
			{
				"part_number": _canonical_from_era(era_candidate),
				"type": "Master Upgrade",
				"details": "ERA thin-film is an allowed cross-series stability upgrade from ERJ thick-film.",
			}
		)
	else:
		substitutions.append(
			{
				"part_number": canonical,
				"type": "Cross-Series Rule",
				"details": "ERA thin-film upgrade allowed in principle, but no exact ERA 3-digit value mapping for this ERJ value code.",
			}
		)

	substitutions.append(
		{
			"part_number": canonical,
			"type": "Size Rule",
			"details": "Mechanical rule: do not change size code unless PCB footprint explicitly supports universal pads.",
		}
	)
	return substitutions


def _build_era_substitutions(parsed: Dict) -> List[Dict]:
	substitutions: List[Dict] = []
	canonical = _canonical_from_era(parsed)
	size_desc = ERA_SIZE_CODES.get(parsed["size"], parsed["size"])
	tol_desc = ERA_TOLERANCE_CODES.get(parsed["tolerance"], parsed["tolerance"])
	tcr_desc = ERA_TCR_CODES.get(parsed["tcr"], parsed["tcr"])

	substitutions.append(
		{
			"part_number": canonical,
			"type": "Original",
			"details": (
				f"ERA thin film ({parsed['series']}) | Size: {size_desc} | "
				f"Tolerance: {tol_desc} | TCR: {tcr_desc} | "
				f"Value: {parsed['value_code']} ({parsed['ohms']} Ohm)"
			),
		}
	)

	if parsed["tcr"] in ERA_TCR_HIERARCHY:
		idx = ERA_TCR_HIERARCHY.index(parsed["tcr"])
		for candidate_tcr in ERA_TCR_HIERARCHY[idx + 1 :]:
			upgraded = dict(parsed)
			upgraded["tcr"] = candidate_tcr
			substitutions.append(
				{
					"part_number": _canonical_from_era(upgraded),
					"type": "TCR Upgrade",
					"details": f"Stability upgrade: {parsed['tcr']} ({tcr_desc}) -> {candidate_tcr} ({ERA_TCR_CODES[candidate_tcr]}).",
				}
			)

	for variant in ("", "V", "K"):
		if variant == parsed["variant"]:
			continue
		sibling = dict(parsed)
		sibling["variant"] = variant
		sibling_series = "ERA" if not variant else f"ERA-{variant}"
		substitutions.append(
			{
				"part_number": _canonical_from_era(sibling),
				"type": "Sister Series",
				"details": f"Related thin-film family option: {sibling_series} (high-reliability variant alignment may be required).",
			}
		)

	substitutions.append(
		{
			"part_number": canonical,
			"type": "Cross-Series Rule",
			"details": "Do not substitute ERA thin-film with ERJ thick-film in precision use-cases; reverse cross-series downgrade is blocked.",
		}
	)

	substitutions.append(
		{
			"part_number": canonical,
			"type": "Size Rule",
			"details": "Mechanical rule: keep identical size code unless footprint compatibility is explicitly verified.",
		}
	)

	return substitutions


def _normalize_mpn(mpn: str) -> Tuple[str, Dict]:
	pre = preprocess_placeholders(mpn)
	cleaned = pre["cleaned"].replace(" ", "").replace("_", "")
	return cleaned, pre


def generate_substitutions(part_number: str) -> Dict:
	"""
	Generate Panasonic substitutions for ERJ/ERA resistor ecosystems.
	"""
	normalized, preprocess_result = _normalize_mpn(part_number)

	parsed_erj = _parse_erj(normalized)
	if parsed_erj is not None:
		norm_note = {
			"status": "NORMALIZED" if _canonical_from_erj(parsed_erj) != part_number else "UNCHANGED",
			"note": "Canonical Panasonic ERJ format applied.",
		}
		result = {
			"series": parsed_erj["series"],
			"substitutions": _build_erj_substitutions(parsed_erj),
		}
		final_note = build_normalization_note(preprocess_result, norm_note)
		if final_note:
			result["note"] = final_note
		return result

	parsed_era = _parse_era(normalized)
	if parsed_era is not None:
		norm_note = {
			"status": "NORMALIZED" if _canonical_from_era(parsed_era) != part_number else "UNCHANGED",
			"note": "Canonical Panasonic ERA format applied.",
		}
		result = {
			"series": parsed_era["series"],
			"substitutions": _build_era_substitutions(parsed_era),
		}
		final_note = build_normalization_note(preprocess_result, norm_note)
		if final_note:
			result["note"] = final_note
		return result

	return {
		"series": "UNKNOWN",
		"substitutions": [
			{
				"part_number": normalized,
				"type": "Input Issue",
				"details": "Unsupported Panasonic series or invalid ERJ/ERA format.",
			}
		],
	}
