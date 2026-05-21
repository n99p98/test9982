"""
ON Semiconductor (onsemi) MMB surface-mount transistor engine.

Supports:
- MMBT (BJT)
- MMBF (FET/JFET)

Examples:
- MMBT3904LT1G
- SZMMBT3904T1G
- MMBFJ111
- MMBF170T1G
"""

from typing import Dict, List, Optional
import re

from brands.common import preprocess_placeholders, build_normalization_note


PACKING_VARIANTS = ["T1G", "T3G", "LT1G"]

BJT_CORE_DB = {
	# core: polarity, Ic (mA), Vceo (V)
	"3904": {"polarity": "NPN", "ic_ma": 200, "vceo_v": 40},
	"2222A": {"polarity": "NPN", "ic_ma": 600, "vceo_v": 40},
	"4401": {"polarity": "NPN", "ic_ma": 600, "vceo_v": 40},
	"3906": {"polarity": "PNP", "ic_ma": 200, "vceo_v": 40},
	"2907A": {"polarity": "PNP", "ic_ma": 600, "vceo_v": 60},
	"4403": {"polarity": "PNP", "ic_ma": 600, "vceo_v": 40},
}

FET_CORE_DB = {
	# core: family, channel, notes
	"J111": {
		"family": "JFET",
		"channel": "N-Channel",
		"vgs_hint": "moderate VGS(off)",
	},
	"J112": {
		"family": "JFET",
		"channel": "N-Channel",
		"vgs_hint": "higher |VGS(off)| than J111",
	},
	"J113": {
		"family": "JFET",
		"channel": "N-Channel",
		"vgs_hint": "highest |VGS(off)| in J111/J112/J113 set",
	},
	"J174": {
		"family": "JFET",
		"channel": "P-Channel",
		"vgs_hint": "P-channel JFET family",
	},
	"J175": {
		"family": "JFET",
		"channel": "P-Channel",
		"vgs_hint": "P-channel JFET family",
	},
	"J176": {
		"family": "JFET",
		"channel": "P-Channel",
		"vgs_hint": "P-channel JFET family",
	},
	"170": {
		"family": "MOSFET",
		"channel": "N-Channel",
		"vgs_hint": "logic-compatible small-signal switch class",
	},
}

MMBT_CROSS_BRAND = {
	"3904": ["MMBT3904-7-F", "PMBT3904"],
	"3906": ["MMBT3906-7-F", "PMBT3906"],
	"2222A": ["MMBT2222A-7-F", "PMBT2222A"],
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


def _strip_known_suffix(rest: str) -> tuple[str, str]:
	for suffix in sorted(PACKING_VARIANTS + ["G"], key=len, reverse=True):
		if rest.endswith(suffix):
			return rest[: -len(suffix)], suffix
	return rest, ""


def _parse_mmb(part_number: str) -> Optional[Dict]:
	normalized = part_number.strip().upper()
	m = re.fullmatch(r"(?P<auto>SZ)?(?P<prefix>MMBT|MMBF)(?P<rest>[A-Z0-9]+)", normalized)
	if not m:
		return None

	auto = bool(m.group("auto"))
	prefix = m.group("prefix")
	rest = m.group("rest")

	core, packing = _strip_known_suffix(rest)

	# Defensive suffix recovery: some vendor strings can be tokenized as
	# core+"G" instead of full reel code. Normalize back to standard packing.
	if packing == "G":
		if core.endswith("LT1"):
			core = core[:-3]
			packing = "LT1G"
		elif core.endswith("T3"):
			core = core[:-2]
			packing = "T3G"
		elif core.endswith("T1"):
			core = core[:-2]
			packing = "T1G"

	if not core:
		return None

	tech = "BJT" if prefix == "MMBT" else "FET"
	subtype = None
	polarity_or_channel = None

	if tech == "BJT":
		bjt_data = BJT_CORE_DB.get(core)
		if bjt_data:
			polarity_or_channel = bjt_data["polarity"]
	else:
		if core.startswith("J"):
			subtype = "JFET"
		else:
			subtype = "MOSFET"

		fet_data = FET_CORE_DB.get(core)
		if fet_data:
			subtype = fet_data["family"]
			polarity_or_channel = fet_data["channel"]

	return {
		"raw": normalized,
		"automotive": auto,
		"prefix": prefix,
		"tech": tech,
		"subtype": subtype,
		"core": core,
		"packing": packing,
		"polarity_or_channel": polarity_or_channel,
	}


def _build_onsemi_mpn(automotive: bool, prefix: str, core: str, packing: str) -> str:
	lead = "SZ" if automotive else ""
	return f"{lead}{prefix}{core}{packing}"


def _series_name(parsed: Dict) -> str:
	if parsed["tech"] == "BJT":
		return "MMBT"
	if parsed["subtype"] == "JFET":
		return "MMBF_JFET"
	if parsed["subtype"] == "MOSFET":
		return "MMBF_MOSFET"
	return "MMBF"


def generate_substitutions(part_number: str) -> Dict:
	pre = preprocess_placeholders(part_number)
	cleaned = pre["cleaned"]

	norm = _normalize_part_number(cleaned)
	normalized = norm["normalized"]
	normalization_note = build_normalization_note(pre, norm)

	parsed = _parse_mmb(normalized)
	if not parsed:
		return _build_input_issue(
			normalized,
			"Unsupported onsemi MMB format. Expected MMBT*/MMBF* (optional SZ), e.g. MMBT3904LT1G or MMBFJ111T1G.",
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

	resolved_packing = parsed["packing"] if parsed["packing"] in PACKING_VARIANTS else "T1G"
	canonical = _build_onsemi_mpn(parsed["automotive"], parsed["prefix"], parsed["core"], resolved_packing)

	tech_detail = f"{parsed['tech']}"
	if parsed["subtype"]:
		tech_detail = f"{parsed['tech']} ({parsed['subtype']})"

	add_sub(
		canonical,
		"Original",
		(
			f"onsemi {tech_detail} core {parsed['core']} in SOT-23 (TO-236). "
			f"Packaging suffix {resolved_packing} is a logistics variant and does not change electrical behavior."
		),
	)

	for variant in PACKING_VARIANTS:
		if variant == resolved_packing:
			continue
		add_sub(
			_build_onsemi_mpn(parsed["automotive"], parsed["prefix"], parsed["core"], variant),
			"Packing Change",
			f"Equivalent packing option: {resolved_packing} -> {variant}. Same silicon and SOT-23 footprint.",
		)

	if not parsed["automotive"]:
		add_sub(
			_build_onsemi_mpn(True, parsed["prefix"], parsed["core"], resolved_packing),
			"Automotive Upgrade",
			"AEC-Q101 upgrade path: SZ automotive-grade part can replace standard grade in automotive or high-reliability BOMs.",
		)

	if parsed["tech"] == "BJT":
		source = BJT_CORE_DB.get(parsed["core"])

		if source:
			for core, candidate in BJT_CORE_DB.items():
				if core == parsed["core"]:
					continue
				if candidate["polarity"] != source["polarity"]:
					continue
				if candidate["ic_ma"] < source["ic_ma"] or candidate["vceo_v"] < source["vceo_v"]:
					continue

				upgrade_mpn = _build_onsemi_mpn(parsed["automotive"], "MMBT", core, "T1G")
				add_sub(
					upgrade_mpn,
					"Electrical Upgrade",
					(
						"Safe BJT superset substitution: "
						f"{source['polarity']} preserved, IC {source['ic_ma']}mA -> {candidate['ic_ma']}mA, "
						f"VCEO {source['vceo_v']}V -> {candidate['vceo_v']}V."
					),
				)

		for alt in MMBT_CROSS_BRAND.get(parsed["core"], []):
			add_sub(
				alt,
				"Cross-Brand",
				"Core-match industry equivalent in SOT-23. Verify reel code and procurement lifecycle before release.",
			)

	else:
		source = FET_CORE_DB.get(parsed["core"])
		source_family = source["family"] if source else parsed["subtype"]
		source_channel = source["channel"] if source else parsed["polarity_or_channel"]

		if parsed["core"] == "170":
			add_sub(
				"2N7002",
				"Industry Standard",
				"Industry-standard equivalent for MMBF170 class N-channel MOSFET. Keep VGS(th) compatibility and RDS(on) target <= source.",
			)

		if source and source_family == "JFET":
			jfet_cores = ["J111", "J112", "J113"] if source_channel == "N-Channel" else ["J174", "J175", "J176"]
			for core in jfet_cores:
				if core == parsed["core"]:
					continue
				candidate = FET_CORE_DB.get(core)
				if not candidate or candidate["family"] != "JFET":
					continue
				add_sub(
					_build_onsemi_mpn(parsed["automotive"], "MMBF", core, "T1G"),
					"JFET Variant",
					(
						"Technology-preserving JFET substitution (no MOSFET swap). "
						f"Review VGS(off): source {source['vgs_hint']}, candidate {candidate['vgs_hint']}."
					),
				)

		if source_family == "MOSFET":
			add_sub(
				canonical,
				"Constraint",
				"MOSFET path locked: do not replace with JFET. Maintain equal-or-lower RDS(on) and close VGS(th) in application context.",
			)

	if parsed["automotive"]:
		add_sub(
			canonical,
			"Constraint",
			"Automotive lock: SZ grade requires SZ-grade substitutes. Standard-grade downgrade is not allowed.",
		)

	return {
		"series": _series_name(parsed),
		"substitutions": substitutions,
	}
