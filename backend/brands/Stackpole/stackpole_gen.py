"""
Stackpole substitution dispatcher.
"""

from typing import Dict

from brands.common.utils import preprocess_placeholders
from brands.Stackpole.series.rmcf import generate_substitutions as generate_rmcf_substitutions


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
	cleaned = pre["cleaned"].replace("-", "")

	if cleaned.startswith(("RMCF", "RMCP", "RNCP")):
		return generate_rmcf_substitutions(cleaned)

	return _build_input_issue(
		cleaned,
		"Unsupported Stackpole series. This generator currently supports RMCF/RMCP/RNCP families.",
	)
