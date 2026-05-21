"""
KEMET substitution dispatcher.
"""

from typing import Dict

from brands.common.utils import preprocess_placeholders
from brands.Kemet.series.T49 import generate_substitutions as generate_t49_substitutions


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
	cleaned = pre["cleaned"].replace(" ", "").replace("-", "")

	if cleaned.startswith(("T491", "T495")):
		return generate_t49_substitutions(cleaned)

	return _build_input_issue(
		cleaned,
		"Unsupported KEMET series. This generator currently supports T491/T495 (T49 family).",
	)
