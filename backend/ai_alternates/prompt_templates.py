"""
Prompt templates for LLM-based alternate part generation.
Category-specific prompts with strict rules and examples.
"""
from .schemas import PartCategory


# System prompt - used for all categories
SYSTEM_PROMPT = """You are an expert electronics component engineer specializing in finding safe, drop-in replacement parts for EMS (Electronics Manufacturing Services) production.

Your job is to suggest alternate manufacturer part numbers (MPNs) that are:
1. Pin-to-pin or form-fit-function compatible
2. Commonly stocked by major distributors
3. From reputable, high-volume manufacturers
4. Safe for production use (≥95% confidence)

CRITICAL RULES:
- Suggest alternates even if some specs are unknown - use your knowledge of typical component characteristics
- Focus on matching the CRITICAL specs (impedance, package) - other specs can be similar
- NEVER use placeholder part numbers (no "XXXX" or wildcards)
- NEVER suggest complex ICs, microcontrollers, FPGAs, or connectors
- Package/footprint MUST match exactly
- Key electrical specifications should match or exceed when known
- Only suggest parts from major, well-known manufacturers
- Confidence ≥85% is acceptable - prefer providing alternates over rejecting

Output ONLY valid JSON matching the schema. No explanations or commentary."""


def get_resistor_prompt(mpn: str, brand: str, description: str, package: str = None, value: str = None, tolerance: str = None) -> str:
    """Get prompt for resistor alternates."""
    context = f"""
ORIGINAL PART:
- MPN: {mpn}
- Brand: {brand}
- Description: {description or 'Not provided'}
- Package: {package or 'Unknown'}
- Value: {value or 'Unknown'}
- Tolerance: {tolerance or 'Unknown'}

TASK: Find 2-3 safe alternate chip resistors.

REQUIREMENTS:
- Same package size (e.g., 0402, 0603, 0805, 1206)
- Same resistance value
- Same or better tolerance
- Same or higher power rating
- Only from these vendors: Yageo, Vishay, Panasonic, KOA, Stackpole, Rohm

COMMON SERIES:
- Yageo: RC, RT, AC series
- Vishay: CRCW, TNPW series
- Panasonic: ERJ series
- KOA: RK73 series
- Stackpole: RMCF series
- Rohm: MCR series

OUTPUT FORMAT (JSON):
{{
  "alternates": [
    {{
      "brand": "VendorName",
      "mpn": "COMPLETE-PART-NUMBER",
      "confidence": 95.0,
      "reasoning": "Brief reason why this is a safe alternate",
      "ems_safe": true,
      "specifications": {{
        "package": "0603",
        "value": "10K",
        "tolerance": "1%"
      }}
    }}
  ]
}}

If you cannot find safe alternates with ≥85% confidence, return: {{"alternates": [], "rejection_reason": "explanation"}}
"""
    return context


def get_mlcc_prompt(mpn: str, brand: str, description: str, package: str = None, value: str = None, voltage: str = None, dielectric: str = None) -> str:
    """Get prompt for MLCC alternates."""
    context = f"""
ORIGINAL PART:
- MPN: {mpn}
- Brand: {brand}
- Description: {description or 'Not provided'}
- Package: {package or 'Unknown'}
- Value: {value or 'Unknown'}
- Voltage Rating: {voltage or 'Unknown'}
- Dielectric: {dielectric or 'Unknown'}

TASK: Find 2-3 safe alternate MLCC capacitors.

REQUIREMENTS:
- EXACT same package size (e.g., 0402, 0603, 0805, 1206)
- EXACT same capacitance value
- EXACT same or higher voltage rating
- EXACT same dielectric type (X7R, X5R, C0G/NP0, Y5V)
- Only from these vendors: Murata, TDK, Samsung, Yageo, Kemet, AVX

COMMON SERIES:
- Murata: GRM, GCM series
- TDK: C series
- Samsung: CL series
- Yageo: CC series
- Kemet: C series
- AVX: KGM series

CRITICAL: Dielectric type affects temperature stability and capacitance tolerance.
- X7R and X5R are NOT interchangeable
- C0G/NP0 is for precision applications
- Never mix dielectric types

OUTPUT FORMAT (JSON):
{{
  "alternates": [
    {{
      "brand": "VendorName",
      "mpn": "COMPLETE-PART-NUMBER",
      "confidence": 95.0,
      "reasoning": "Brief reason",
      "ems_safe": true,
      "specifications": {{
        "package": "0603",
        "value": "100nF",
        "voltage_rating": "50V",
        "dielectric": "X7R"
      }}
    }}
  ]
}}

If you cannot find safe alternates with ≥95% confidence, return: {{"alternates": [], "rejection_reason": "explanation"}}
"""
    return context


def get_ferrite_bead_prompt(mpn: str, brand: str, description: str, package: str = None, impedance: str = None, current: str = None) -> str:
    """Get prompt for ferrite bead alternates."""
    context = f"""
ORIGINAL PART:
- MPN: {mpn}
- Brand: {brand}
- Description: {description or 'Not provided'}
- Package: {package or 'Unknown'}
- Impedance @ 100MHz: {impedance or 'Unknown'}
- Current Rating: {current or 'Unknown'}

TASK: Find 2-3 safe alternate ferrite beads.

REQUIREMENTS:
- Match package size when known
- Match impedance @ 100MHz (±20% acceptable)
- Current rating: same or higher if known; if unknown, suggest typical values for the package size
- Only from these vendors: Murata, TDK, Würth

COMMON SERIES:
- Murata: BLM series
- TDK: MPZ series
- Würth: WE-CBF series

NOTE: If current rating is not specified, suggest alternates based on impedance and package.
Typical current ratings: 0402 (0.3-0.5A), 0603 (0.5-1A), 0805 (1-3A), 1206 (2-4A)

OUTPUT FORMAT (JSON):
{{
  "alternates": [
    {{
      "brand": "VendorName",
      "mpn": "COMPLETE-PART-NUMBER",
      "confidence": 88.0,
      "reasoning": "Brief reason",
      "ems_safe": true,
      "specifications": {{
        "package": "0805",
        "impedance": "120Ω@100MHz",
        "current_rating": "2A"
      }}
    }}
  ]
}}

If you cannot find safe alternates with ≥85% confidence, return: {{"alternates": [], "rejection_reason": "explanation"}}
"""
    return context


def get_tvs_diode_prompt(mpn: str, brand: str, description: str) -> str:
    """Get prompt for TVS diode alternates."""
    context = f"""
ORIGINAL PART:
- MPN: {mpn}
- Brand: {brand}
- Description: {description or 'Not provided'}

TASK: Find 2-3 safe alternate TVS diodes.

REQUIREMENTS:
- Same package (SMA, SMB, SMC, SOD-123FL, etc.)
- Same standoff voltage (Vr)
- Same breakdown voltage (Vbr)
- Same or better clamping voltage
- Same polarity (unidirectional vs bidirectional)
- Only from these vendors: Littelfuse, Bourns, Vishay

COMMON SERIES:
- Littelfuse: SMAJ, SMF, SM6T series
- Bourns: SMBJ series
- Vishay: SMAJ series

CRITICAL: Standoff voltage and polarity MUST match exactly.
Unidirectional and bidirectional are NOT interchangeable.

OUTPUT FORMAT (JSON):
{{
  "alternates": [
    {{
      "brand": "VendorName",
      "mpn": "COMPLETE-PART-NUMBER",
      "confidence": 88.0,
      "reasoning": "Brief reason",
      "ems_safe": true,
      "specifications": {{
        "package": "SMA"
      }}
    }}
  ]
}}

If you cannot find safe alternates with ≥85% confidence, return: {{"alternates": [], "rejection_reason": "explanation"}}
"""
    return context


def get_inductor_prompt(mpn: str, brand: str, description: str) -> str:
    """Get prompt for inductor alternates."""
    context = f"""
ORIGINAL PART:
- MPN: {mpn}
- Brand: {brand}
- Description: {description or 'Not provided'}

TASK: Find 1-2 safe alternate inductors.

REQUIREMENTS:
- Same package size
- Same inductance value
- Same or better tolerance
- Same or higher current rating
- Same or lower DC resistance
- Only from these vendors: Murata, TDK, Würth

COMMON SERIES:
- Murata: LQM, LQH series
- TDK: MLF, MLG, MLK series
- Würth: WE series

NOTE: Suggest alternates based on matching inductance and package.
If some specs are unknown, use typical values for the component series.

OUTPUT FORMAT (JSON):
{{
  "alternates": [
    {{
      "brand": "VendorName",
      "mpn": "COMPLETE-PART-NUMBER",
      "confidence": 88.0,
      "reasoning": "Brief reason",
      "ems_safe": true,
      "specifications": {{
        "package": "0603"
      }}
    }}
  ]
}}

If you cannot find safe alternates with ≥85% confidence, return: {{"alternates": [], "rejection_reason": "explanation"}}
"""
    return context


# JSON schema for structured output
ALTERNATE_SCHEMA = {
    "type": "object",
    "properties": {
        "alternates": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "brand": {"type": "string"},
                    "mpn": {"type": "string"},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 100},
                    "reasoning": {"type": "string"},
                    "ems_safe": {"type": "boolean"},
                    "specifications": {
                        "type": "object",
                        "properties": {
                            "package": {"type": "string"},
                            "value": {"type": "string"},
                            "tolerance": {"type": "string"},
                            "voltage_rating": {"type": "string"},
                            "dielectric": {"type": "string"},
                            "impedance": {"type": "string"},
                            "current_rating": {"type": "string"},
                        },
                        "required": []
                    }
                },
                "required": ["brand", "mpn", "confidence", "reasoning", "ems_safe"]
            }
        },
        "rejection_reason": {
            "type": "string"
        }
    },
    "required": ["alternates"]
}


def get_category_prompt(
    category: PartCategory,
    mpn: str,
    brand: str,
    description: str,
    package: str = None,
    value: str = None,
    tolerance: str = None,
    voltage: str = None,
    dielectric: str = None,
    impedance: str = None,
    current: str = None
) -> str:
    """
    Get the appropriate prompt for a given category.
    
    Args:
        category: Component category
        mpn: Manufacturer part number
        brand: Brand name
        description: Part description
        package: Package size (optional)
        value: Component value (optional)
        tolerance: Tolerance (optional)
        voltage: Voltage rating (optional)
        dielectric: Dielectric type (optional)
        impedance: Impedance value (optional)
        current: Current rating (optional)
        
    Returns:
        Formatted prompt string
    """
    if category == PartCategory.RESISTOR_CHIP:
        return get_resistor_prompt(mpn, brand, description, package, value, tolerance)
    elif category == PartCategory.MLCC:
        return get_mlcc_prompt(mpn, brand, description, package, value, voltage, dielectric)
    elif category == PartCategory.FERRITE_BEAD:
        return get_ferrite_bead_prompt(mpn, brand, description, package, impedance, current)
    elif category == PartCategory.TVS_DIODE:
        return get_tvs_diode_prompt(mpn, brand, description)
    elif category == PartCategory.INDUCTOR:
        return get_inductor_prompt(mpn, brand, description)
    else:
        return f"Cannot generate alternates for category: {category}"
