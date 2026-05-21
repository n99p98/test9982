"""
Post-LLM validation layer to ensure suggested alternates are safe and valid.
"""
import re
from typing import List, Dict, Any
from .schemas import PartCategory, AlternatePart, PartSpecifications


# Approved vendor lists per category
APPROVED_RESISTOR_VENDORS = {
    "yageo", "vishay", "panasonic", "koa", "stackpole", "rohm", "bourns", "viking"
}

APPROVED_MLCC_VENDORS = {
    "murata", "tdk", "samsung", "yageo", "kemet", "avx", "panasonic"
}

APPROVED_FERRITE_VENDORS = {
    "murata", "tdk", "wurth", "würth"
}

APPROVED_TVS_VENDORS = {
    "littelfuse", "bourns", "vishay", "on semiconductor", "onsemi", "stmicroelectronics"
}

APPROVED_INDUCTOR_VENDORS = {
    "murata", "tdk", "wurth", "würth", "coilcraft", "bourns"
}


class AlternateValidator:
    """
    Validates LLM-generated alternates against safety rules.
    """
    
    def __init__(self, confidence_threshold: float = 85.0):
        """
        Initialize validator.
        
        Args:
            confidence_threshold: Minimum confidence score to accept (0-100)
        """
        self.confidence_threshold = confidence_threshold
    
    def _is_valid_mpn(self, mpn: str) -> bool:
        """
        Check if MPN is valid (not a placeholder).
        
        Args:
            mpn: Part number to check
            
        Returns:
            True if valid
        """
        if not mpn or len(mpn) < 4:
            return False
        
        # Check for placeholder patterns
        invalid_patterns = [
            r'X{3,}',  # XXX, XXXX, etc.
            r'\?\?',   # ??
            r'TODO',
            r'TBD',
            r'PLACEHOLDER',
            r'^N/A$',
            r'^NONE$',
        ]
        
        for pattern in invalid_patterns:
            if re.search(pattern, mpn, re.IGNORECASE):
                return False
        
        return True
    
    def _is_approved_vendor(self, brand: str, category: PartCategory) -> bool:
        """
        Check if brand is in approved vendor list for category.
        
        Args:
            brand: Brand name
            category: Component category
            
        Returns:
            True if approved
        """
        brand_lower = brand.lower().strip()
        
        if category == PartCategory.RESISTOR_CHIP:
            return brand_lower in APPROVED_RESISTOR_VENDORS
        elif category == PartCategory.MLCC:
            return brand_lower in APPROVED_MLCC_VENDORS
        elif category == PartCategory.FERRITE_BEAD:
            return brand_lower in APPROVED_FERRITE_VENDORS
        elif category == PartCategory.TVS_DIODE:
            return brand_lower in APPROVED_TVS_VENDORS
        elif category == PartCategory.INDUCTOR:
            return brand_lower in APPROVED_INDUCTOR_VENDORS
        else:
            return False
    
    def _validate_resistor(self, alternate: Dict[str, Any], original_specs: PartSpecifications) -> tuple[bool, str]:
        """Validate resistor alternate."""
        specs = alternate.get("specifications", {})
        
        # Check package matches
        if original_specs.package and specs.get("package"):
            if original_specs.package != specs["package"]:
                return False, f"Package mismatch: original {original_specs.package} vs {specs['package']}"
        
        # Check value matches (if available)
        if original_specs.value and specs.get("value"):
            # Normalize values for comparison
            orig_val = original_specs.value.upper().replace(" ", "")
            alt_val = specs["value"].upper().replace(" ", "")
            if orig_val != alt_val:
                return False, f"Resistance value mismatch: {original_specs.value} vs {specs['value']}"
        
        return True, "Resistor validation passed"
    
    def _validate_mlcc(self, alternate: Dict[str, Any], original_specs: PartSpecifications) -> tuple[bool, str]:
        """Validate MLCC alternate."""
        specs = alternate.get("specifications", {})
        
        # Check package matches
        if original_specs.package and specs.get("package"):
            if original_specs.package != specs["package"]:
                return False, f"Package mismatch: original {original_specs.package} vs {specs['package']}"
        
        # Check dielectric matches (CRITICAL for MLCCs)
        if original_specs.dielectric and specs.get("dielectric"):
            orig_diel = original_specs.dielectric.upper().replace("/", "")
            alt_diel = specs["dielectric"].upper().replace("/", "")
            # X7R and X5R are NOT interchangeable
            if orig_diel != alt_diel:
                return False, f"Dielectric mismatch: {original_specs.dielectric} vs {specs['dielectric']} - NOT interchangeable"
        
        # Check voltage rating (alternate must be >= original)
        if original_specs.voltage_rating and specs.get("voltage_rating"):
            orig_v = self._extract_voltage(original_specs.voltage_rating)
            alt_v = self._extract_voltage(specs["voltage_rating"])
            if orig_v and alt_v and alt_v < orig_v:
                return False, f"Voltage rating too low: {specs['voltage_rating']} < {original_specs.voltage_rating}"
        
        return True, "MLCC validation passed"
    
    def _validate_ferrite(self, alternate: Dict[str, Any], original_specs: PartSpecifications) -> tuple[bool, str]:
        """Validate ferrite bead alternate."""
        specs = alternate.get("specifications", {})
        
        # Check current rating (alternate must be >= original)
        if original_specs.current_rating and specs.get("current_rating"):
            orig_i = self._extract_current(original_specs.current_rating)
            alt_i = self._extract_current(specs["current_rating"])
            if orig_i and alt_i and alt_i < orig_i:
                return False, f"Current rating too low: {specs['current_rating']} < {original_specs.current_rating} - NEVER acceptable"
        
        return True, "Ferrite bead validation passed"
    
    def _extract_voltage(self, voltage_str: str) -> float:
        """Extract voltage value as float."""
        match = re.search(r'([0-9]+\.?[0-9]*)\s*V', voltage_str, re.IGNORECASE)
        if match:
            return float(match.group(1))
        return 0.0
    
    def _extract_current(self, current_str: str) -> float:
        """Extract current value as float (in Amps)."""
        match = re.search(r'([0-9]+\.?[0-9]*)\s*(m?A)', current_str, re.IGNORECASE)
        if match:
            value = float(match.group(1))
            unit = match.group(2).upper()
            if unit == "MA":
                value = value / 1000.0  # Convert mA to A
            return value
        return 0.0
    
    def validate_alternate(
        self,
        alternate: Dict[str, Any],
        category: PartCategory,
        original_specs: PartSpecifications
    ) -> tuple[bool, str, float]:
        """
        Validate a single alternate part.
        
        Args:
            alternate: Alternate part data from LLM
            category: Component category
            original_specs: Original part specifications
            
        Returns:
            Tuple of (is_valid, reason, validation_score)
        """
        # Check MPN is valid
        mpn = alternate.get("mpn", "")
        if not self._is_valid_mpn(mpn):
            return False, f"Invalid MPN: {mpn}", 0.0
        
        # Check brand is approved
        brand = alternate.get("brand", "")
        if not self._is_approved_vendor(brand, category):
            return False, f"Brand '{brand}' not in approved vendor list for {category.value}", 0.0
        
        # Check confidence threshold
        confidence = alternate.get("confidence", 0.0)
        if confidence < self.confidence_threshold:
            return False, f"Confidence {confidence}% below threshold {self.confidence_threshold}%", confidence
        
        # Check ems_safe flag
        if not alternate.get("ems_safe", False):
            return False, "EMS Safe flag is False", confidence
        
        # Category-specific validation
        validation_score = confidence
        
        if category == PartCategory.RESISTOR_CHIP:
            valid, reason = self._validate_resistor(alternate, original_specs)
            if not valid:
                return False, reason, confidence * 0.5
        
        elif category == PartCategory.MLCC:
            valid, reason = self._validate_mlcc(alternate, original_specs)
            if not valid:
                return False, reason, confidence * 0.5
        
        elif category == PartCategory.FERRITE_BEAD:
            valid, reason = self._validate_ferrite(alternate, original_specs)
            if not valid:
                return False, reason, confidence * 0.5
        
        # Passed all checks
        return True, "Validation passed", validation_score
    
    def validate_alternates(
        self,
        llm_response: Dict[str, Any],
        category: PartCategory,
        original_specs: PartSpecifications
    ) -> List[AlternatePart]:
        """
        Validate all alternates from LLM response.
        
        Args:
            llm_response: Raw LLM response
            category: Component category
            original_specs: Original part specifications
            
        Returns:
            List of validated AlternatePart objects
        """
        validated_alternates = []
        
        alternates = llm_response.get("alternates", [])
        
        print(f"  Validating {len(alternates)} alternates from LLM...")
        
        for idx, alt in enumerate(alternates):
            is_valid, reason, score = self.validate_alternate(alt, category, original_specs)
            
            print(f"  [{idx+1}] {alt.get('brand', 'Unknown')} {alt.get('mpn', 'Unknown')}: {'✓ VALID' if is_valid else f'✗ REJECTED - {reason}'}")
            
            if is_valid:
                # Convert to AlternatePart schema
                specs = alt.get("specifications", {})
                
                alternate_part = AlternatePart(
                    brand=alt["brand"],
                    mpn=alt["mpn"],
                    ems_safe=True,  # Already validated
                    confidence=score,
                    reasoning=alt.get("reasoning", "LLM-generated alternate"),
                    specifications=PartSpecifications(**specs) if specs else None,
                    availability_hint=self._get_availability_hint(alt["brand"])
                )
                validated_alternates.append(alternate_part)
        
        return validated_alternates
    
    def _get_availability_hint(self, brand: str) -> str:
        """Get availability hint based on brand."""
        high_volume_brands = {
            "yageo", "vishay", "murata", "tdk", "samsung", "panasonic"
        }
        
        if brand.lower() in high_volume_brands:
            return "High volume, widely stocked"
        else:
            return "Common, generally available"
