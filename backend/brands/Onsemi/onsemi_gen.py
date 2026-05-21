"""
onsemi substitution dispatcher.
"""

from typing import Dict

from brands.common.utils import preprocess_placeholders
from brands.Onsemi.series.MMB import generate_substitutions as generate_mmb_substitutions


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


def generate_substitutions(part_number: str) -> Dict:
	pre = preprocess_placeholders(part_number)
	cleaned = pre["cleaned"].replace(" ", "").replace("-", "").upper()

	if cleaned.startswith(("MMBT", "MMBF", "SZMMBT", "SZMMBF")):
		return generate_mmb_substitutions(cleaned)

	return _build_input_issue(
		cleaned,
		"Unsupported onsemi series. This generator currently supports MMBT/MMBF (including SZ automotive variants).",
	)
