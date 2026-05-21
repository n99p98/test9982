"""
TI period-based traceability variant generator.

These are not electrical substitutions; they are manufacturing traceability
variants derived from a valid TI base OPN.
"""

import re
from typing import Dict, List


MODERN_SUFFIXES = [".A", ".B", ".C", ".G4"]
LEGACY_SUFFIXES = [".1", ".2", ".3", ".G4", ".E4"]

LEGACY_PREFIXES = (
	"LM",
	"SN74",
	"74",
	"SN54",
	"54",
	"CD4",
	"CD40",
	"CD4000",
)

MODERN_PREFIXES = (
	"TPS",
	"TLV",
	"DRV",
	"TCA",
	"TXB",
	"TXS",
)


def cleanse_period_suffix(part_number: str) -> str:
	"""Remove any existing period suffix (e.g. '.A', '.2', '.G4')."""
	return re.sub(r"\..*$", "", part_number.strip().upper())


def suffixes_for_series(series_key: str) -> List[str]:
	"""Return period suffixes by TI family bucket."""
	series_key = (series_key or "").upper()
	if series_key in {"74", "LM", "CD4000"}:
		return LEGACY_SUFFIXES
	return MODERN_SUFFIXES


def classify_series_bucket(base_part_number: str) -> str:
	"""Classify TI base OPN into legacy vs modern bucket key."""
	pn = base_part_number.upper()
	if pn.startswith(LEGACY_PREFIXES):
		return "LM"
	if pn.startswith(MODERN_PREFIXES):
		return "TPS"
	return "TPS"


def is_valid_ti_base_opn(base_part_number: str) -> bool:
	"""Basic TI OPN sanity check after period-suffix stripping."""
	pn = base_part_number.strip().upper()
	return bool(re.match(r"^[A-Z0-9][A-Z0-9/\-]*$", pn))


def build_traceability_variants(base_part_number: str, series_key: str) -> List[Dict[str, str]]:
	"""Build traceability variant records for API output."""
	suffixes = suffixes_for_series(series_key)
	output: List[Dict[str, str]] = []

	for suffix in suffixes:
		variant = f"{base_part_number}{suffix}"

		if suffix in {".A", ".B", ".C"}:
			details = "Manufacturing Traceability Variant: silicon mask revision"
			type_name = "Manufacturing Traceability Variant"
		elif suffix in {".1", ".2", ".3"}:
			details = "Manufacturing Traceability Variant: process stepping"
			type_name = "Manufacturing Traceability Variant"
		else:
			details = "Compliance Variant: legacy green lead-finish tracking"
			type_name = "Compliance"

		output.append(
			{
				"part_number": variant,
				"type": type_name,
				"details": details,
			}
		)

	return output
