"""
Samsung S5K CMOS Image Sensor substitution generator.

S5K substitutions are conservative by design because sensors are optical systems
with tight coupling to lens stack, MIPI interface, and ISP driver binaries.
"""

import re
from typing import Dict, List, Optional

from brands.common import preprocess_placeholders, build_normalization_note


COMMON_PACKAGE_CODES = ("FG85",)
DRIVER_RISK_NOTE = (
	"High-Risk Driver Dependency: Image sensors require matched ISP tuning and "
	"binary driver blobs. Validate kernel/device-tree integration before replacement."
)


def detect_series(part_number: str) -> str:
	if part_number.startswith("S5K"):
		return "S5K"
	return "UNKNOWN"


def normalize_part_number(part_number: str) -> Dict:
	"""Normalize Samsung S5K part string to uppercase and canonical separators."""
	pn = part_number.strip().upper().replace(" ", "")
	pn = pn.replace("/", "-")
	pn = re.sub(r"-{2,}", "-", pn)

	if pn == part_number.strip().upper():
		return {"normalized": pn, "status": "UNCHANGED", "note": None}

	return {
		"normalized": pn,
		"status": "NORMALIZED",
		"note": "Samsung S5K MPN normalized to canonical uppercase/dash format.",
	}


def _append_note(details: str, note: Optional[str]) -> str:
	merged = f"{details} | {DRIVER_RISK_NOTE}"
	if note:
		merged += f" | NOTE: {note}"
	return merged


def _build_sub(part_number: str, sub_type: str, details: str, note: Optional[str]) -> Dict:
	return {
		"part_number": part_number,
		"type": sub_type,
		"details": _append_note(details, note),
	}


def _parse_s5k(pn: str) -> Optional[Dict[str, Optional[str]]]:
	if "-" in pn:
		base, package = pn.split("-", 1)
		package = package or None
	else:
		base, package = pn, None

	# S5K + category digit + resolution code + generation digit + variant/revision tail
	match = re.match(r"^(S5K)(\d)([A-Z])(\d)([A-Z0-9]*)$", base)
	if not match:
		return None

	prefix, category, resolution, generation, tail = match.groups()
	variant = tail
	revision = None

	# Traceability revision is modeled as the final two digits (e.g. 01, 03, 05).
	if len(tail) >= 2 and tail[-2:].isdigit():
		revision = tail[-2:]
		variant = tail[:-2]

	family_key = f"{prefix}{category}{resolution}{generation}"
	return {
		"base": base,
		"package": package,
		"prefix": prefix,
		"category": category,
		"resolution": resolution,
		"generation": generation,
		"family_key": family_key,
		"variant": variant or None,
		"revision": revision,
	}


def _packaging_variants(parsed: Dict[str, Optional[str]], note: Optional[str]) -> List[Dict]:
	base = parsed["base"]
	package = parsed.get("package")
	output: List[Dict] = []

	if package:
		output.append(
			_build_sub(
				f"{base}-{package}",
				"Original",
				"Original optical module package/grade variant.",
				note,
			)
		)
		output.append(
			_build_sub(
				base,
				"Packing Change",
				"Packaging-only logistics variant candidate. Validate package height, optical stack alignment, and connector geometry.",
				note,
			)
		)
		return output

	output.append(
		_build_sub(
			base,
			"Original",
			"Original Samsung S5K base code.",
			note,
		)
	)
	for package_code in COMMON_PACKAGE_CODES:
		output.append(
			_build_sub(
				f"{base}-{package_code}",
				"Packing Change",
				"Packaging candidate for logistics traceability. Confirm module package compatibility.",
				note,
			)
		)
	return output


def _revision_variants(parsed: Dict[str, Optional[str]], note: Optional[str]) -> List[Dict]:
	base = parsed["base"]
	revision = parsed.get("revision")
	output: List[Dict] = []

	if revision is None:
		# Explicit traceability variants requested by requirement.
		output.append(
			_build_sub(
				f"{base}01",
				"Firmware/Revision Variant (High Risk)",
				"Traceability revision candidate for bring-up comparison (01 baseline). Verify sensor register map and tuning blobs.",
				note,
			)
		)
		output.append(
			_build_sub(
				f"{base}03",
				"Firmware/Revision Variant (High Risk)",
				"Traceability revision candidate (03 stepping). Validate ISP tuning and OTP calibration data.",
				note,
			)
		)
		return output

	current = int(revision)
	stem = base[:-2]
	for next_rev in (current + 1, current + 2):
		if next_rev > 99:
			continue
		output.append(
			_build_sub(
				f"{stem}{next_rev:02d}",
				"Silicon Step (High Risk)",
				"Revision upgrade candidate. Direct drop-in is possible only after confirming register map stability and calibration tables.",
				note,
			)
		)
	return output


def _filter_mod_variants(parsed: Dict[str, Optional[str]], note: Optional[str]) -> List[Dict]:
	variant = parsed.get("variant")
	if not variant:
		return []

	output: List[Dict] = []
	# Example requested: XX -> YX style microlens/filter variant.
	if "X" in variant:
		alt_variant = variant.replace("X", "Y", 1)
		if alt_variant != variant:
			output.append(
				_build_sub(
					parsed["base"].replace(variant, alt_variant, 1),
					"Filter Mod (Verify)",
					"Minor microlens/filter variation candidate. Usually pin-compatible but requires color tuning and CFA validation.",
					note,
				)
			)

	return output


def _constraint_guard_sub(parsed: Dict[str, Optional[str]], note: Optional[str]) -> Dict:
	family = parsed["family_key"]
	return _build_sub(
		family,
		"Constraint Guard",
		"Hard constraints enforced: keep Resolution + Optical Format + Generation family constant. Cross-family swaps (e.g., S5K3Lx -> S5K2Px) are rejected due to optical, MIPI, and CFA mismatch risk.",
		note,
	)


def _dedupe_substitutions(subs: List[Dict]) -> List[Dict]:
	seen = set()
	out: List[Dict] = []
	for sub in subs:
		key = (sub.get("part_number"), sub.get("type"), sub.get("details"))
		if key in seen:
			continue
		seen.add(key)
		out.append(sub)
	return out


def generate_substitutions(part_number: str) -> Dict:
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
					"Unsupported Samsung series. This generator handles only S5K image sensors.",
					normalization_note,
				)
			],
			"normalization": norm,
		}

	parsed = _parse_s5k(normalized)
	if not parsed:
		return {
			"series": "S5K",
			"substitutions": [
				_build_sub(
					normalized,
					"Original",
					"Unparsed S5K sensor code. No automatic cross-substitution generated.",
					normalization_note,
				)
			],
			"normalization": norm,
		}

	substitutions: List[Dict] = []
	substitutions.extend(_packaging_variants(parsed, normalization_note))
	substitutions.extend(_filter_mod_variants(parsed, normalization_note))
	substitutions.extend(_revision_variants(parsed, normalization_note))
	substitutions.append(_constraint_guard_sub(parsed, normalization_note))

	return {
		"series": "S5K",
		"substitutions": _dedupe_substitutions(substitutions),
		"normalization": norm,
	}

