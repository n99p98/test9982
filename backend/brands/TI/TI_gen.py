"""
Texas Instruments substitution generator (extensible by series).
"""
from typing import Callable, Dict

from brands.common.utils import preprocess_placeholders
from brands.TI.series.ti_74xx import generate_74_series_substitutions
from brands.TI.series.DRV import generate_drv_substitutions
from brands.TI.series.LM import generate_lm_substitutions
from brands.TI.series.TSPX import generate_tps_substitutions
from brands.TI.series.TX_X import generate_txbxs_substitutions
from brands.TI.series.TCA import generate_tca_substitutions
from brands.TI.period_subs import cleanse_period_suffix, build_traceability_variants


SeriesGenerator = Callable[[str], Dict]


SERIES_GENERATORS: Dict[str, SeriesGenerator] = {
	"74": generate_74_series_substitutions,
	"DRV": generate_drv_substitutions,
	"LM": generate_lm_substitutions,
	"TPS": generate_tps_substitutions,
	"TXB": generate_txbxs_substitutions,
	"TXS": generate_txbxs_substitutions,
	"TCA": generate_tca_substitutions,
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


def _with_period_variants(series_result: Dict, base_opn: str, series_key: str) -> Dict:
	"""Append TI period variants to existing substitutions without duplication."""
	if series_result.get("series") == "UNKNOWN":
		return series_result

	existing = list(series_result.get("substitutions", []))
	period_variants = build_traceability_variants(base_opn, series_key)

	seen = {item.get("part_number") for item in existing}
	for variant in period_variants:
		pn = variant.get("part_number")
		if pn not in seen:
			existing.append(variant)
			seen.add(pn)

	return {
		"series": series_result.get("series", series_key),
		"substitutions": existing,
	}


def generate_substitutions(part_number: str) -> Dict:
	preprocessing = preprocess_placeholders(part_number)
	cleaned = preprocessing["cleaned"]
	base_opn = cleanse_period_suffix(cleaned)

	if base_opn.startswith("74") or base_opn.startswith("SN74") or base_opn.startswith("SN54") or base_opn.startswith("54"):
		validation = SERIES_GENERATORS["74"](base_opn)
		return _with_period_variants(validation, base_opn, "74")

	if base_opn.startswith("DRV"):
		validation = SERIES_GENERATORS["DRV"](base_opn)
		return _with_period_variants(validation, base_opn, "DRV")

	# LMV is a separate low-voltage family; the LM generator handles the guard.
	if base_opn.startswith("LM"):
		validation = SERIES_GENERATORS["LM"](base_opn)
		return _with_period_variants(validation, base_opn, "LM")

	# TPS5 = Buck, TPS6 = Boost, TPS7 = LDO (modern power portfolio)
	if base_opn.startswith(("TPS5", "TPS6", "TPS7")):
		validation = SERIES_GENERATORS["TPS"](base_opn)
		return _with_period_variants(validation, base_opn, "TPS")

	# TXB = Push-Pull level translator; TXS = Switch-type level translator
	if base_opn.startswith("TXB") or base_opn.startswith("TXS"):
		validation = SERIES_GENERATORS["TXB"](base_opn)
		return _with_period_variants(validation, base_opn, "TX")

	# TCA9 = Standard I²C/SMBus interface; TCA3 = Low-voltage variant
	if base_opn.startswith("TCA9") or base_opn.startswith("TCA3"):
		validation = SERIES_GENERATORS["TCA"](base_opn)
		return _with_period_variants(validation, base_opn, "TCA")

	return _build_input_issue(
		base_opn,
		"Unsupported TI series. Add a series generator for this prefix.",
	)
