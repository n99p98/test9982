"""
Samsung S3X substitution engine.

Supported series:
- S3F: 8-bit SAM8RC flash MCUs
- S3P: OTP/EEPROM derivatives of S3F
- S3C: 32-bit ARM-based controllers/SOCs

The rules in this module are intentionally conservative: substitutions are
generated only when mechanical/package and architecture constraints are met.
"""

import re
from typing import Dict, List, Optional

from brands.common import preprocess_placeholders, build_normalization_note


# S3F memory ladder from Samsung coding tables:
# 4=4KB, 8=8KB, 5=16KB, 9=32KB
S3F_MEMORY_CODE_TO_KB = {
	"4": 4,
	"8": 8,
	"5": 16,
	"9": 32,
}


def detect_series(part_number: str) -> str:
	if part_number.startswith("S3F"):
		return "S3F"
	if part_number.startswith("S3P"):
		return "S3P"
	if part_number.startswith("S3C"):
		return "S3C"
	return "UNKNOWN"


def normalize_part_number(part_number: str) -> Dict:
	"""Normalize Samsung S3X MPN formatting to uppercase canonical form."""
	pn = part_number.strip().upper().replace(" ", "")
	pn = pn.replace("/", "-")
	pn = re.sub(r"-{2,}", "-", pn)

	if pn == part_number.strip().upper():
		return {"normalized": pn, "status": "UNCHANGED", "note": None}

	return {
		"normalized": pn,
		"status": "NORMALIZED",
		"note": "Samsung S3X MPN normalized to canonical uppercase/dash format.",
	}


def _build_sub(part_number: str, sub_type: str, details: str, note: Optional[str] = None) -> Dict:
	final_details = details if not note else f"{details} | NOTE: {note}"
	return {
		"part_number": part_number,
		"type": sub_type,
		"details": final_details,
	}


def _dedupe_substitutions(subs: List[Dict]) -> List[Dict]:
	seen = set()
	output: List[Dict] = []
	for sub in subs:
		key = (sub.get("part_number"), sub.get("type"), sub.get("details"))
		if key in seen:
			continue
		seen.add(key)
		output.append(sub)
	return output


def _parse_s3f_or_s3p(pn: str) -> Optional[Dict[str, Optional[str]]]:
	"""
	Parse S3F/S3P style MCU strings.

	Expected structural form:
	- Core: S3F|S3P + family(2) + subtype(1) + memory(1) + process(3)
	- Suffix: - + package(2) + packing(optional R) + pin_code(1-2)

	The subtype can be alphanumeric to support observed legacy variants.
	"""
	match = re.match(
		r"^(S3[FP])(?P<family>\d{2})(?P<subtype>[A-Z0-9])(?P<memory>[4589])(?P<process>[A-Z0-9]{3})(?:-(?P<package>[A-Z]{2})(?P<packing>R)?(?P<pin_code>\d{1,2}))?$",
		pn,
	)
	if not match:
		return None

	groups = match.groupdict()
	return {
		"series": match.group(1),
		"family": groups["family"],
		"subtype": groups["subtype"],
		"memory": groups["memory"],
		"process": groups["process"],
		"package": groups.get("package"),
		"packing": groups.get("packing"),
		"pin_code": groups.get("pin_code"),
	}


def _build_s3f_or_s3p_pn(
	series: str,
	family: str,
	subtype: str,
	memory: str,
	process: str,
	package: Optional[str],
	packing: Optional[str],
	pin_code: Optional[str],
) -> str:
	base = f"{series}{family}{subtype}{memory}{process}"
	if package and pin_code:
		return f"{base}-{package}{packing or ''}{pin_code}"
	return base


def _s3f_memory_upgrades(parsed: Dict[str, Optional[str]], normalization_note: Optional[str]) -> List[Dict]:
	current_code = parsed["memory"]
	current_size = S3F_MEMORY_CODE_TO_KB.get(current_code)
	if current_size is None:
		return []

	output: List[Dict] = []
	for code, size_kb in sorted(S3F_MEMORY_CODE_TO_KB.items(), key=lambda item: item[1]):
		if size_kb <= current_size:
			continue
		candidate = _build_s3f_or_s3p_pn(
			parsed["series"],
			parsed["family"],
			parsed["subtype"],
			code,
			parsed["process"],
			parsed.get("package"),
			parsed.get("packing"),
			parsed.get("pin_code"),
		)
		output.append(
			_build_sub(
				candidate,
				"Memory Upgrade",
				f"Memory Upgrade. {size_kb}KB Flash is a safe superset for {current_size}KB Flash; code runs in the lower memory bank.",
				normalization_note,
			)
		)

	return output


def _s3f_process_rule(parsed: Dict[str, Optional[str]], normalization_note: Optional[str]) -> List[Dict]:
	process = parsed["process"]
	if process == "XZZ":
		return []

	# Factory-programmed variants (e.g., X22/X44) should point to base XZZ.
	candidate = _build_s3f_or_s3p_pn(
		parsed["series"],
		parsed["family"],
		parsed["subtype"],
		parsed["memory"],
		"XZZ",
		parsed.get("package"),
		parsed.get("packing"),
		parsed.get("pin_code"),
	)
	return [
		_build_sub(
			candidate,
			"Blank/Base Process",
			"Process Normalization: XZZ (blank/base silicon) is preferred for generic substitution unless a pre-programmed factory image is explicitly required.",
			normalization_note,
		)
	]


def _s3f_package_guard(parsed: Dict[str, Optional[str]], normalization_note: Optional[str]) -> Dict:
	package = parsed.get("package")
	original_pn = _build_s3f_or_s3p_pn(
		parsed["series"],
		parsed["family"],
		parsed["subtype"],
		parsed["memory"],
		parsed["process"],
		parsed.get("package"),
		parsed.get("packing"),
		parsed.get("pin_code"),
	)
	if not package:
		return _build_sub(
			original_pn,
			"Validation Required",
			"Package code missing. SOP (SK), DIP (DK), and TQFP (QZ) are not mutually interchangeable; exact package code match is required.",
			normalization_note,
		)

	return _build_sub(
		original_pn,
		"Constraint Guard",
		"Package Symmetry Rule: keep 2-letter package code identical (e.g., SK != DK). No package cross-swap is generated.",
		normalization_note,
	)


def _generate_s3f_or_s3p(parsed: Dict[str, Optional[str]], normalization_note: Optional[str]) -> List[Dict]:
	series = parsed["series"]
	original = _build_s3f_or_s3p_pn(
		series,
		parsed["family"],
		parsed["subtype"],
		parsed["memory"],
		parsed["process"],
		parsed.get("package"),
		parsed.get("packing"),
		parsed.get("pin_code"),
	)

	output: List[Dict] = [
		_build_sub(
			original,
			"Original",
			"Original Samsung MCU variant.",
			normalization_note,
		)
	]

	# OTP -> Flash is allowed/recommended for serviceability.
	if series == "S3P":
		flash_candidate = _build_s3f_or_s3p_pn(
			"S3F",
			parsed["family"],
			parsed["subtype"],
			parsed["memory"],
			parsed["process"],
			parsed.get("package"),
			parsed.get("packing"),
			parsed.get("pin_code"),
		)
		output.append(
			_build_sub(
				flash_candidate,
				"Technology Swap",
				"Development Upgrade: S3P (OTP) to S3F (Flash) is allowed. Pin-out is identical and enables field firmware updates.",
				normalization_note,
			)
		)

	if series == "S3F":
		otp_candidate = _build_s3f_or_s3p_pn(
			"S3P",
			parsed["family"],
			parsed["subtype"],
			parsed["memory"],
			parsed["process"],
			parsed.get("package"),
			parsed.get("packing"),
			parsed.get("pin_code"),
		)
		output.append(
			_build_sub(
				otp_candidate,
				"Technology Downgrade (Not Recommended)",
				"S3F (Flash) to S3P (OTP) is generally not recommended because firmware cannot be updated after programming.",
				normalization_note,
			)
		)

	output.extend(_s3f_memory_upgrades(parsed, normalization_note))
	output.extend(_s3f_process_rule(parsed, normalization_note))
	output.append(_s3f_package_guard(parsed, normalization_note))
	return output


def _parse_s3c(pn: str) -> Optional[Dict[str, str]]:
	"""Parse S3C ARM controller form: S3C2440AL-40, S3C2410A-20."""
	match = re.match(r"^(S3C)(?P<core_id>\d{4})(?P<revision>[A-Z]{1,2})-(?P<speed>\d{2})$", pn)
	if not match:
		return None

	groups = match.groupdict()
	return {
		"series": "S3C",
		"core_id": groups["core_id"],
		"revision": groups["revision"],
		"speed": groups["speed"],
	}


def _build_s3c_pn(core_id: str, revision: str, speed: str) -> str:
	return f"S3C{core_id}{revision}-{speed}"


def _s3c_frequency_upgrades(parsed: Dict[str, str], normalization_note: Optional[str]) -> List[Dict]:
	speed_bins = ["20", "26", "30", "40"]
	original_speed = parsed["speed"]

	output: List[Dict] = []
	for speed in speed_bins:
		if int(speed) <= int(original_speed):
			continue

		output.append(
			_build_sub(
				_build_s3c_pn(parsed["core_id"], parsed["revision"], speed),
				"Speed Upgrade",
				f"Frequency Headroom: -{speed} variant is a safe superset for -{original_speed} when core/revision are unchanged (Sub_Freq >= Orig_Freq).",
				normalization_note,
			)
		)

	return output


def _s3c_revision_guard(parsed: Dict[str, str], normalization_note: Optional[str]) -> Dict:
	revision = parsed["revision"]
	original_pn = _build_s3c_pn(parsed["core_id"], parsed["revision"], parsed["speed"])
	if revision in ("AL", "XL"):
		return _build_sub(
			original_pn,
			"Revision Guard",
			"Revision Rule: avoid AL <-> XL swaps unless board power rails and voltage domain constraints are explicitly validated.",
			normalization_note,
		)

	return _build_sub(
		original_pn,
		"Revision Guard",
		"Keep silicon revision code unchanged for drop-in substitution safety.",
		normalization_note,
	)


def _generate_s3c(parsed: Dict[str, str], normalization_note: Optional[str]) -> List[Dict]:
	original = _build_s3c_pn(parsed["core_id"], parsed["revision"], parsed["speed"])
	output: List[Dict] = [
		_build_sub(
			original,
			"Original",
			"Original Samsung ARM controller variant.",
			normalization_note,
		)
	]

	output.extend(_s3c_frequency_upgrades(parsed, normalization_note))
	output.append(_s3c_revision_guard(parsed, normalization_note))
	return output


def generate_substitutions(part_number: str) -> Dict:
	"""Main entry point for Samsung S3C/S3F/S3P substitutions."""
	preprocess_result = preprocess_placeholders(part_number)
	cleaned = preprocess_result["cleaned"]

	norm = normalize_part_number(cleaned)
	normalized = norm["normalized"]
	normalization_note = build_normalization_note(preprocess_result, norm)

	series = detect_series(normalized)
	if series == "UNKNOWN":
		return {
			"series": "UNKNOWN",
			"substitutions": [
				_build_sub(
					normalized,
					"Input Issue",
					"Unsupported Samsung MCU/SOC series. This generator supports S3C, S3F, and S3P families.",
					normalization_note,
				)
			],
			"normalization": norm,
		}

	if series in ("S3F", "S3P"):
		parsed = _parse_s3f_or_s3p(normalized)
		if not parsed:
			return {
				"series": series,
				"substitutions": [
					_build_sub(
						normalized,
						"Original",
						"Unparsed S3F/S3P code. No automatic cross-family substitution generated.",
						normalization_note,
					)
				],
				"normalization": norm,
			}

		return {
			"series": series,
			"substitutions": _dedupe_substitutions(_generate_s3f_or_s3p(parsed, normalization_note)),
			"normalization": norm,
		}

	parsed_s3c = _parse_s3c(normalized)
	if not parsed_s3c:
		return {
			"series": "S3C",
			"substitutions": [
				_build_sub(
					normalized,
					"Original",
					"Unparsed S3C controller code. No automatic cross-core substitution generated.",
					normalization_note,
				)
			],
			"normalization": norm,
		}

	return {
		"series": "S3C",
		"substitutions": _dedupe_substitutions(_generate_s3c(parsed_s3c, normalization_note)),
		"normalization": norm,
	}
