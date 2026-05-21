"""
Panasonic substitution dispatcher.
"""

from typing import Dict

from brands.common.utils import preprocess_placeholders
from brands.Panasonic.era_erj import generate_substitutions as generate_era_erj_substitutions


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
	cleaned = pre["cleaned"]

	compact = cleaned.replace("-", "")
	if compact.startswith("ERJ") or compact.startswith("ERA"):
		return generate_era_erj_substitutions(cleaned)

	return _build_input_issue(
		cleaned,
		"Unsupported Panasonic series. This generator supports ERJ/ERJ-P/ERJ-A and ERA/ERA-V/ERA-K families.",
	)
