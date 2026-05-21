"""
Texas Instruments DRV-series substitution generator.
"""
from typing import Dict, List, Optional, Tuple


REEL_CODES = {
	"R": "Large tape & reel",
	"T": "Small tape & reel",
	"": "Tube / tray",
}


PACKAGE_GROUPS = {
	"leadless": {"RTY", "RGE", "RUM"},
	"leaded": {"PWP", "PW", "DCP", "DW"},
	"micro": {"DGV", "DGS", "DGE", "DSG"},
	"sot3": {"DBZ"},
}


REVISION_UPGRADES = {
	"": "A",
	"A": "B",
	"B": "C",
}


FAMILY_CLONES = {
	"8833": "8410",
	"8871": "8251",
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


def _parse_drv_series(mpn: str) -> Dict:
	cleaned = mpn.strip().upper()
	if not cleaned.startswith("DRV"):
		return {
			"valid": False,
			"reason": "MPN does not start with DRV prefix",
			"mpn": cleaned,
		}

	base = cleaned[3:]
	if not base[:4].isdigit():
		return {
			"valid": False,
			"reason": "MPN does not contain a valid DRV base number",
			"mpn": cleaned,
		}

	base_digits = 5 if len(base) >= 5 and base[:5].isdigit() else 4
	base_number = base[:base_digits]
	remainder = base[base_digits:]

	reel = ""
	if remainder.endswith("R") or remainder.endswith("T"):
		reel = remainder[-1]
		remainder = remainder[:-1]

	all_packages = {pkg for packages in PACKAGE_GROUPS.values() for pkg in packages}
	variation = ""
	package = ""

	if remainder in all_packages:
		package = remainder
	elif len(remainder) >= 3 and remainder[-3:] in all_packages:
		variation = remainder[:-3]
		if len(variation) > 4:
			return {
				"valid": False,
				"reason": "MPN variation segment is invalid length",
				"mpn": cleaned,
			}
		package = remainder[-3:]
	elif len(remainder) >= 2 and remainder[-2:] in all_packages:
		variation = remainder[:-2]
		if len(variation) > 4:
			return {
				"valid": False,
				"reason": "MPN variation segment is invalid length",
				"mpn": cleaned,
			}
		package = remainder[-2:]
	else:
		return {
			"valid": False,
			"reason": "MPN does not match expected DRV-series package codes",
			"mpn": cleaned,
		}

	return {
		"valid": True,
		"prefix": "DRV",
		"base": base_number,
		"variation": variation,
		"package": package,
		"reel": reel,
		"mpn": cleaned,
	}


def _package_group(package: str) -> Optional[str]:
	for group_name, packages in PACKAGE_GROUPS.items():
		if package in packages:
			return group_name
	return None


def _build_mpn(prefix: str, base: str, variation: str, package: str, reel: str) -> str:
	return f"{prefix}{base}{variation}{package}{reel}" if reel else f"{prefix}{base}{variation}{package}"


def generate_drv_substitutions(cleaned: str) -> Dict:
	parsed = _parse_drv_series(cleaned)
	if not parsed.get("valid"):
		return _build_input_issue(
			cleaned,
			parsed.get("reason", "Unrecognized TI DRV-series MPN format"),
		)

	package_group = _package_group(parsed["package"])
	if not package_group:
		return _build_input_issue(
			cleaned,
			"Unknown DRV package code; cannot determine package swap group.",
		)

	series = f"DRV{parsed['base']}"
	substitutions: List[Dict] = []

	substitutions.append(
		{
			"part_number": parsed["mpn"],
			"type": "Original",
			"details": "Original TI DRV-series part",
		}
	)

	# Reel swaps (exact drop-in)
	for reel_code, reel_desc in REEL_CODES.items():
		if reel_code == parsed["reel"]:
			continue
		substitutions.append(
			{
				"part_number": _build_mpn(
					parsed["prefix"],
					parsed["base"],
					parsed["variation"],
					parsed["package"],
					reel_code,
				),
				"type": "Exact Match",
				"details": f"Reel swap ({reel_desc})",
			}
		)

	# Revision upgrades
	upgrade = REVISION_UPGRADES.get(parsed["variation"])
	if upgrade:
		substitutions.append(
			{
				"part_number": _build_mpn(
					parsed["prefix"],
					parsed["base"],
					upgrade,
					parsed["package"],
					parsed["reel"],
				),
				"type": "Revision Upgrade",
				"details": f"Revision upgrade {parsed['variation'] or 'base'} -> {upgrade}",
			}
		)

	# Package swaps within group
	for package in sorted(PACKAGE_GROUPS[package_group]):
		if package == parsed["package"]:
			continue
		substitutions.append(
			{
				"part_number": _build_mpn(
					parsed["prefix"],
					parsed["base"],
					parsed["variation"],
					package,
					parsed["reel"],
				),
				"type": "Package Substitute",
				"details": "Functional match - requires PCB redesign",
			}
		)

	# Cross-family drop-ins
	clone_base = FAMILY_CLONES.get(parsed["base"])
	if clone_base:
		substitutions.append(
			{
				"part_number": _build_mpn(
					parsed["prefix"],
					clone_base,
					parsed["variation"],
					parsed["package"],
					parsed["reel"],
				),
				"type": "Family Clone",
				"details": "Cross-family pin-to-pin drop-in",
			}
		)

	return {
		"series": series,
		"substitutions": substitutions,
	}
