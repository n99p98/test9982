"""
KEMET T49-series (T491/T495) tantalum capacitor substitution engine.
"""

from typing import Dict, List, Optional
import re

from brands.common import preprocess_placeholders, build_normalization_note


CASE_DESC = {
	"A": "3216-18 (3.2 x 1.6mm)",
	"B": "3528-21 (3.5 x 2.8mm)",
	"C": "6032-28 (6.0 x 3.2mm)",
	"D": "7343-31 (7.3 x 4.3mm)",
	"X": "7343-43 (7.3 x 4.3mm, taller)",
}

TOL_DESC = {
	"K": "±10%",
	"M": "±20%",
}

VOLTAGE_LADDER = ["2R5", "004", "006", "010", "016", "020", "025", "035", "050"]

# Approximate standard ESR references for T491 AT variants when ESR is not explicit.
T491_STANDARD_ESR_OHM = {
	"A": 5.0,
	"B": 3.0,
	"C": 2.0,
	"D": 1.0,
	"X": 0.9,
}

# Practical low-ESR target defaults for T495 upgrades by case.
T495_DEFAULT_ESR_CODE = {
	"A": "2K0",
	"B": "1K0",
	"C": "600",
	"D": "300",
	"X": "250",
}

# Lower ESR is better; values in ohms.
ESR_UPGRADE_VALUES_OHM = [2.0, 1.0, 0.6, 0.3, 0.25, 0.15, 0.1, 0.08, 0.06, 0.04]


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


def _decode_capacitance_uf(code: str) -> Optional[float]:
	if not re.fullmatch(r"\d{3}", code):
		return None
	pf = int(code[:2]) * (10 ** int(code[2]))
	return pf / 1_000_000.0


def _decode_voltage(vcode: str) -> Optional[float]:
	if re.fullmatch(r"\d{3}", vcode):
		return float(int(vcode))
	if re.fullmatch(r"\dR\d", vcode):
		return float(vcode.replace("R", "."))
	return None


def _decode_esr_ohm(esr_code: str) -> Optional[float]:
	code = esr_code.upper()
	if re.fullmatch(r"\d{3}", code):
		# KEMET T495 E100 means 100 mOhm
		return int(code) / 1000.0
	if re.fullmatch(r"\dK\d", code):
		return float(code.replace("K", "."))
	return None


def _encode_esr_code(esr_ohm: float) -> Optional[str]:
	if esr_ohm >= 1.0:
		whole = int(esr_ohm)
		frac = int(round((esr_ohm - whole) * 10))
		return f"{whole}K{frac}"
	milliohm = int(round(esr_ohm * 1000))
	if 0 < milliohm <= 999:
		return f"{milliohm:03d}"
	return None


def _parse_t49(mpn: str) -> Optional[Dict]:
	mpn = mpn.strip().upper()

	# With explicit ESR (e.g., T495X477K010ATE100)
	explicit = re.fullmatch(
		r"(?P<series>T49[15])(?P<case>[ABCDX])(?P<cap>\d{3})(?P<tol>[KM])(?P<vol>[0-9R]{3})(?P<fail>[A-Z0-9])(?P<term>[A-Z])(?P<esr_ind>E)(?P<esr>[0-9A-Z]{3})",
		mpn,
	)
	if explicit:
		data = explicit.groupdict()
	else:
		# Standard AT form without explicit ESR (e.g., T491A106M020AT)
		standard = re.fullmatch(
			r"(?P<series>T49[15])(?P<case>[ABCDX])(?P<cap>\d{3})(?P<tol>[KM])(?P<vol>[0-9R]{3})(?P<fail>[A-Z0-9])(?P<term>[A-Z])",
			mpn,
		)
		if not standard:
			return None
		data = standard.groupdict()
		data["esr_ind"] = ""
		data["esr"] = ""

	cap_uf = _decode_capacitance_uf(data["cap"])
	voltage_v = _decode_voltage(data["vol"])
	if cap_uf is None or voltage_v is None:
		return None

	if data["esr"]:
		esr_ohm = _decode_esr_ohm(data["esr"])
		if esr_ohm is None:
			return None
	else:
		if data["series"] == "T495":
			fallback_code = T495_DEFAULT_ESR_CODE.get(data["case"])
			esr_ohm = _decode_esr_ohm(fallback_code) if fallback_code else None
		else:
			esr_ohm = T491_STANDARD_ESR_OHM.get(data["case"])

	data["cap_uf"] = cap_uf
	data["voltage_v"] = voltage_v
	data["esr_ohm"] = esr_ohm
	return data


def _build_mpn(
	series: str,
	case: str,
	cap: str,
	tol: str,
	vol: str,
	fail: str,
	term: str,
	esr_code: str = "",
) -> str:
	if esr_code:
		return f"{series}{case}{cap}{tol}{vol}{fail}{term}E{esr_code}"
	return f"{series}{case}{cap}{tol}{vol}{fail}{term}"


def generate_substitutions(part_number: str) -> Dict:
	pre = preprocess_placeholders(part_number)
	cleaned = pre["cleaned"]

	norm = _normalize_part_number(cleaned)
	normalized = norm["normalized"]
	normalization_note = build_normalization_note(pre, norm)

	parsed = _parse_t49(normalized)
	if not parsed:
		return _build_input_issue(
			normalized,
			"Unsupported KEMET T49 format. Expected T491/T495 positional format, e.g. T495X477K010ATE100 or T491A106M020AT.",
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

	base_esr_note = (
		f"ESR {parsed['esr_ohm']:.3f} ohm"
		if parsed["esr_ohm"] is not None
		else "ESR unspecified"
	)

	add_sub(
		normalized,
		"Original",
		(
			f"KEMET {parsed['series']} {parsed['case']}-case ({CASE_DESC.get(parsed['case'], parsed['case'])}), "
			f"{parsed['cap_uf']:.3g}uF, {TOL_DESC.get(parsed['tol'], parsed['tol'])}, {parsed['voltage_v']:.3g}V, {base_esr_note}."
		),
	)

	# T491 -> T495 low-ESR/surge upgrade.
	if parsed["series"] == "T491":
		target_esr_code = T495_DEFAULT_ESR_CODE.get(parsed["case"], "2K0")
		target_esr = _decode_esr_ohm(target_esr_code)
		if parsed["esr_ohm"] is None or (target_esr is not None and target_esr <= parsed["esr_ohm"]):
			add_sub(
				_build_mpn(
					"T495",
					parsed["case"],
					parsed["cap"],
					parsed["tol"],
					parsed["vol"],
					parsed["fail"],
					parsed["term"],
					target_esr_code,
				),
				"Performance Upgrade",
				"Performance Upgrade: T495 series offers lower ESR and higher surge robustness than T491. Safe and recommended drop-in.",
			)

	# Voltage headroom upgrades in same series/case/cap/tolerance.
	current_v = parsed["vol"]
	if current_v in VOLTAGE_LADDER:
		idx = VOLTAGE_LADDER.index(current_v)
		for v in VOLTAGE_LADDER[idx + 1 : idx + 3]:
			add_sub(
				_build_mpn(
					parsed["series"],
					parsed["case"],
					parsed["cap"],
					parsed["tol"],
					v,
					parsed["fail"],
					parsed["term"],
					parsed["esr"],
				),
				"Voltage Upgrade",
				"Electrical Upgrade: Higher voltage rating provides increased reliability margin.",
			)

	# ESR upgrade for explicit ESR parts: equal or lower ESR only.
	if parsed["esr"]:
		current_esr = parsed["esr_ohm"]
		for candidate in ESR_UPGRADE_VALUES_OHM:
			if current_esr is None or candidate >= current_esr:
				continue
			code = _encode_esr_code(candidate)
			if not code:
				continue
			add_sub(
				_build_mpn(
					parsed["series"],
					parsed["case"],
					parsed["cap"],
					parsed["tol"],
					parsed["vol"],
					parsed["fail"],
					parsed["term"],
					code,
				),
				"ESR Upgrade",
				"Electrical Upgrade: Lower ESR provides reduced thermal dissipation and better ripple handling.",
			)

	# D/X case interchange rules.
	if parsed["case"] == "D":
		add_sub(
			_build_mpn(
				parsed["series"],
				"X",
				parsed["cap"],
				parsed["tol"],
				parsed["vol"],
				parsed["fail"],
				parsed["term"],
				parsed["esr"],
			),
			"Case Upgrade",
			"Mechanical Substitute: D -> X keeps the same PCB footprint; X is taller and requires vertical clearance.",
		)
	elif parsed["case"] == "X":
		add_sub(
			_build_mpn(
				parsed["series"],
				"D",
				parsed["cap"],
				parsed["tol"],
				parsed["vol"],
				parsed["fail"],
				parsed["term"],
				parsed["esr"],
			),
			"Case Downgrade",
			"Mechanical Substitute: X -> D keeps the same PCB footprint with shorter height.",
		)

	return {
		"series": parsed["series"],
		"substitutions": substitutions,
	}
