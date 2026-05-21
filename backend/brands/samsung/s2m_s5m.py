"""
Samsung S2M/S5M PMIC and MUIC substitution generator.

This module intentionally applies conservative substitution logic because
Samsung power ICs often include OTP-programmed defaults and platform coupling.
"""

import re
from typing import Dict, List, Optional

from brands.common import preprocess_placeholders, build_normalization_note


# Packaging/grade suffixes seen in Samsung PMIC/MUIC logistics strings.
# We only emit variants for known stable codes to avoid unsafe guessing.
COMMON_PACKAGE_CODES = ("6030",)


def detect_series(part_number: str) -> str:
	"""Detect Samsung series family from prefix."""
	if part_number.startswith("S2M"):
		return "S2M"
	if part_number.startswith("S5M"):
		return "S5M"
	return "UNKNOWN"


def normalize_part_number(part_number: str) -> Dict:
	"""
	Normalize Samsung part number formatting.

	- Keep a single structural dash between base and package code.
	- Strip spaces and repeated separators introduced by RFQ text.
	"""
	pn = part_number.strip().upper().replace(" ", "")
	pn = re.sub(r"-{2,}", "-", pn)

	# Normalize trailing package separator forms: S2MPU06X01/6030 -> S2MPU06X01-6030
	pn = pn.replace("/", "-")

	if pn == part_number.strip().upper():
		return {
			"normalized": pn,
			"status": "UNCHANGED",
			"note": None,
		}

	return {
		"normalized": pn,
		"status": "NORMALIZED",
		"note": "Samsung MPN normalized to canonical uppercase/dash format.",
	}


def _parse_samsung_pmic(pn: str) -> Optional[Dict[str, Optional[str]]]:
	"""
	Parse Samsung PMIC/MUIC coding patterns into structural tokens.

	Returns None when the string is not parseable enough for rule-based output.
	"""
	if "-" in pn:
		base, package_code = pn.split("-", 1)
		package_code = package_code or None
	else:
		base, package_code = pn, None

	patterns = [
		# Modern: S2M + subfamily + id + mask (e.g. S2MPU06X01)
		(r"^(S[25]M)([A-Z]{2,3})(\d{2})([A-Z]\d{2})$", "mask"),
		# Platform revision letter (e.g. S2MPS11B)
		(r"^(S[25]M)([A-Z]{2,3})(\d{2})([A-Z])$", "platform"),
		# Legacy numeric core + mask (e.g. S5M8767A01)
		(r"^(S5M)(\d{4})([A-Z]\d{2})$", "legacy-mask"),
		# No revision/mask provided (e.g. S2MPS15)
		(r"^(S[25]M)([A-Z]{2,3})(\d{2})$", "base"),
	]

	for pattern, parsed_type in patterns:
		match = re.match(pattern, base)
		if not match:
			continue

		groups = list(match.groups())
		version_or_revision = groups[-1] if parsed_type != "base" else None
		id_code = groups[-2] if parsed_type in ("mask", "platform") else None

		return {
			"base": base,
			"package": package_code,
			"parsed_type": parsed_type,
			"prefix": groups[0],
			"subfamily": groups[1] if len(groups) >= 3 else None,
			"id_code": id_code,
			"version": version_or_revision,
		}

	return None


def _build_sub(part_number: str, sub_type: str, details: str, note: Optional[str] = None) -> Dict:
	final_details = details if not note else f"{details} | NOTE: {note}"
	return {
		"part_number": part_number,
		"type": sub_type,
		"details": final_details,
	}


def _generate_packaging_variants(parsed: Dict[str, Optional[str]], note: Optional[str]) -> List[Dict]:
	"""Generate package/grade substitutions only when geometry code is known."""
	base = parsed["base"]
	package = parsed.get("package")
	output: List[Dict] = []

	if package:
		output.append(
			_build_sub(
				f"{base}-{package}",
				"Original",
				"Original package/grade variant.",
				note,
			)
		)

		output.append(
			_build_sub(
				base,
				"Packing Change",
				"Bulk/base ordering code; electrical core unchanged. Verify WCSP ball pitch and footprint before use.",
				note,
			)
		)
		return output

	output.append(
		_build_sub(
			base,
			"Original",
			"Original Samsung base code.",
			note,
		)
	)
	for pkg in COMMON_PACKAGE_CODES:
		output.append(
			_build_sub(
				f"{base}-{pkg}",
				"Packing Change",
				"Logistics/package variant candidate. Electrically expected equivalent, but verify WCSP geometry and operating grade.",
				note,
			)
		)
	return output


def _generate_mask_variants(parsed: Dict[str, Optional[str]], note: Optional[str]) -> List[Dict]:
	"""Generate strict-mask candidates with explicit high-risk warnings."""
	version = parsed.get("version") or ""
	base = parsed["base"]

	if not re.match(r"^[A-Z]\d{2}$", version):
		return []

	letter = version[0]
	num = int(version[1:])
	candidates: List[Dict] = []

	# Typical silicon-step forms seen in Samsung PMICs.
	stepped = []
	if num + 10 <= 99:
		stepped.append(f"{letter}{num + 10:02d}")
	if num + 1 <= 99:
		stepped.append(f"{letter}{num + 1:02d}")

	for new_version in stepped:
		alt_base = base[: -len(version)] + new_version
		candidates.append(
			_build_sub(
				alt_base,
				"Silicon Step (High Risk)",
				"High-Risk Substitution: Version code indicates internal OTP firmware/mask settings. Use only if rail defaults and register map are confirmed identical.",
				note,
			)
		)

	return candidates


def _generate_platform_variants(parsed: Dict[str, Optional[str]], note: Optional[str]) -> List[Dict]:
	"""Generate adjacent platform revision candidates (A/B/C style)."""
	revision = parsed.get("version") or ""
	base = parsed["base"]

	if not re.match(r"^[A-Z]$", revision):
		return []

	code = ord(revision)
	output: List[Dict] = []

	for candidate_ord in (code + 1, code - 1):
		if candidate_ord < ord("A") or candidate_ord > ord("Z"):
			continue
		alt = base[:-1] + chr(candidate_ord)
		output.append(
			_build_sub(
				alt,
				"Platform Revision (Verify)",
				"Platform-coupled PMIC. Candidate only for same base family bug-fix revisions; validate processor pairing and boot rail sequence.",
				note,
			)
		)

	return output


def _dedupe_substitutions(subs: List[Dict]) -> List[Dict]:
	seen = set()
	output = []
	for sub in subs:
		key = (sub.get("part_number"), sub.get("type"), sub.get("details"))
		if key in seen:
			continue
		seen.add(key)
		output.append(sub)
	return output


def generate_substitutions(part_number: str) -> Dict:
	"""
	Main entry point for Samsung S2M/S5M substitutions.
	"""
	preprocess_result = preprocess_placeholders(part_number)
	cleaned = preprocess_result["cleaned"]

	norm = normalize_part_number(cleaned)
	normalized = norm["normalized"]

	series = detect_series(normalized)
	normalization_note = build_normalization_note(preprocess_result, norm)

	if series == "UNKNOWN":
		return {
			"series": "UNKNOWN",
			"substitutions": [
				_build_sub(
					normalized,
					"Input Issue",
					"Unsupported Samsung series. This generator supports only S2M/S5M PMIC-MUIC families.",
					normalization_note,
				)
			],
			"normalization": norm,
		}

	parsed = _parse_samsung_pmic(normalized)
	if not parsed:
		return {
			"series": series,
			"substitutions": [
				_build_sub(
					normalized,
					"Original",
					"Unparsed Samsung PMIC code. No automatic architecture swap generated.",
					normalization_note,
				)
			],
			"normalization": norm,
		}

	substitutions: List[Dict] = []
	substitutions.extend(_generate_packaging_variants(parsed, normalization_note))

	parsed_type = parsed.get("parsed_type")
	if parsed_type in ("mask", "legacy-mask"):
		substitutions.extend(_generate_mask_variants(parsed, normalization_note))
	elif parsed_type == "platform":
		substitutions.extend(_generate_platform_variants(parsed, normalization_note))
	else:
		substitutions.append(
			_build_sub(
				parsed["base"],
				"Validation Required",
				"Insufficient revision/mask detail in source MPN. Do not cross-substitute across different Samsung PMIC families.",
				normalization_note,
			)
		)

	return {
		"series": series,
		"substitutions": _dedupe_substitutions(substitutions),
		"normalization": norm,
	}

