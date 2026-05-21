"""
Component category classifier using pattern matching and heuristics.
Determines the type of electronic component for intelligent alternate suggestions.
"""
import re
from typing import Optional
from .schemas import PartCategory, CategoryClassification, PartSpecifications


# Safe categories that can have AI-generated alternates
SAFE_CATEGORIES = {
    PartCategory.RESISTOR_CHIP,
    PartCategory.MLCC,
    PartCategory.FERRITE_BEAD,
    PartCategory.TVS_DIODE,
    PartCategory.INDUCTOR,
}


class CategoryClassifier:
    """
    Classifier for electronic component categories.
    Uses pattern matching on MPN and description to determine component type.
    """
    
    # Resistor patterns
    RESISTOR_PATTERNS = {
        # Yageo: RC, RT, AC series
        r'^R[CT]0[0-9]{3}': ('Yageo chip resistor', 90.0),
        r'^AC0[0-9]{3}': ('Yageo precision resistor', 85.0),
        
        # Vishay: CRCW, TNPW series
        r'^CRCW[0-9]{4}': ('Vishay chip resistor', 90.0),
        r'^TNPW[0-9]{4}': ('Vishay precision resistor', 85.0),
        
        # Panasonic: ERJ series
        r'^ERJ-?[0-9A-Z]+': ('Panasonic chip resistor', 90.0),
        
        # KOA: RK73 series
        r'^RK73[A-Z]': ('KOA chip resistor', 85.0),
        
        # Stackpole: RMCF series
        r'^RMCF[0-9]{4}': ('Stackpole chip resistor', 85.0),
        
        # Rohm: MCR series
        r'^MCR[0-9]{2}': ('Rohm chip resistor', 85.0),
        
        # Viking: CRG series
        r'^CRG-[0-9]{2}': ('Viking chip resistor', 85.0),
        
        # Generic resistor indicators
        r'^R[0-9]{4}': ('Generic chip resistor', 70.0),
        r'RES.*[0-9]{3}[0-9]': ('Resistor from description', 60.0),
    }
    
    # MLCC patterns
    MLCC_PATTERNS = {
        # Murata: GRM, GCM series
        r'^GR[MJ][0-9]{3}': ('Murata MLCC', 95.0),
        r'^GCM[0-9]{3}': ('Murata MLCC', 90.0),
        
        # TDK: C series
        r'^C[0-9]{4}[A-Z][0-9]': ('TDK MLCC', 90.0),
        
        # Samsung: CL series
        r'^CL[0-9]{2}[A-Z]': ('Samsung MLCC', 90.0),
        
        # Kemet: C series
        r'^C[0-9]{4}C': ('Kemet MLCC', 85.0),
        
        # AVX: KGM series
        r'^KGM[0-9]{2}': ('AVX MLCC', 85.0),
        
        # Yageo: CC series
        r'^CC0[0-9]{3}': ('Yageo MLCC', 90.0),
        
        # Generic capacitor indicators
        r'CAP.*MLCC': ('MLCC from description', 75.0),
        r'CAP.*CERAMIC': ('Ceramic cap from description', 70.0),
    }
    
    # Ferrite bead patterns
    FERRITE_PATTERNS = {
        # Murata: BLM series
        r'^BLM[0-9]{2}[A-Z]{2}': ('Murata ferrite bead', 95.0),
        
        # TDK: MPZ series
        r'^MPZ[0-9]{4}': ('TDK ferrite bead', 90.0),
        
        # Würth: WE-CBF series
        r'^74279[0-9]{4}': ('Wurth ferrite bead', 85.0),
        
        # Generic ferrite indicators
        r'FERRITE.*BEAD': ('Ferrite bead from description', 75.0),
        r'EMI.*FILTER': ('EMI filter from description', 70.0),
    }
    
    # TVS diode patterns
    TVS_PATTERNS = {
        # Littelfuse: SMAJ, SMF, SM6T series
        r'^SM[A-Z][JF]': ('Littelfuse TVS', 90.0),
        r'^SM6T': ('Littelfuse TVS', 90.0),
        
        # Bourns: SMBJ series
        r'^SMBJ': ('Bourns TVS', 90.0),
        
        # Vishay: SMAJ series
        r'^SMAJ[0-9]': ('Vishay TVS', 85.0),
        
        # Generic TVS indicators
        r'TVS.*DIODE': ('TVS from description', 75.0),
        r'TRANSIENT.*SUPPRESSOR': ('TVS from description', 70.0),
    }
    
    # Inductor patterns
    INDUCTOR_PATTERNS = {
        # Murata: LQM, LQH series
        r'^LQ[MH][0-9]{2}': ('Murata inductor', 85.0),
        
        # TDK: MLF, MLG, MLK series
        r'^ML[FGKZ][0-9]{4}': ('TDK inductor', 85.0),
        
        # Würth: WE series
        r'^744[0-9]{5}': ('Wurth inductor', 80.0),
        
        # Generic inductor indicators
        r'^L[0-9]{4}': ('Generic inductor', 60.0),
        r'INDUCTOR': ('Inductor from description', 70.0),
    }
    
    # Complex IC patterns (to reject)
    COMPLEX_IC_PATTERNS = {
        r'^AT[0-9]{2,}': ('Microchip/Atmel IC', 95.0),
        r'^STM32[A-Z]': ('STM32 microcontroller', 95.0),
        r'^PIC[0-9]{2}': ('PIC microcontroller', 95.0),
        r'^TPS[0-9]{4,}': ('TI power IC', 90.0),
        r'^LM[0-9]{3,}': ('TI linear IC', 85.0),
        r'^AD[0-9]{3,}': ('Analog Devices IC', 90.0),
        r'^LT[0-9]{4}': ('Linear Tech IC', 90.0),
        r'^MAX[0-9]{4}': ('Maxim IC', 90.0),
        r'^MCP[0-9]{4}': ('Microchip IC', 85.0),
        r'FPGA': ('FPGA', 95.0),
        r'MICROCONTROLLER': ('Microcontroller', 95.0),
        r'PROCESSOR': ('Processor', 95.0),
    }
    
    # Connector patterns (to reject)
    CONNECTOR_PATTERNS = {
        r'CONNECTOR': ('Connector', 90.0),
        r'HEADER': ('Header connector', 85.0),
        r'RECEPTACLE': ('Receptacle connector', 85.0),
        r'JACK': ('Jack connector', 80.0),
        r'PLUG': ('Plug connector', 80.0),
    }
    
    def __init__(self):
        """Initialize the classifier."""
        pass
    
    def _match_patterns(self, mpn: str, description: str, patterns: dict) -> Optional[tuple]:
        """
        Match MPN and description against a set of patterns.
        
        Args:
            mpn: Normalized MPN
            description: Normalized description
            patterns: Dictionary of {pattern: (name, confidence)}
            
        Returns:
            Tuple of (match_name, confidence) or None if no match
        """
        # Try MPN first (higher priority)
        for pattern, (name, confidence) in patterns.items():
            if re.search(pattern, mpn, re.IGNORECASE):
                return (name, confidence)
        
        # Try description if available
        if description:
            for pattern, (name, confidence) in patterns.items():
                if re.search(pattern, description, re.IGNORECASE):
                    # Slightly lower confidence for description-based matches
                    return (name, confidence - 5.0)
        
        return None
    
    def _extract_resistor_specs(self, mpn: str, description: str) -> PartSpecifications:
        """Extract resistor specifications from MPN/description."""
        specs = PartSpecifications()
        
        # Extract package size
        package_match = re.search(r'0[0-9]{3}|1[0-9]{3}|2[0-9]{3}', mpn)
        if package_match:
            specs.package = package_match.group(0)
        
        # Extract value and tolerance from description
        if description:
            # Try to find resistance value (e.g., "10.0K", "10K", "100R")
            value_match = re.search(r'([0-9]+\.?[0-9]*)\s*([KMRΩ])', description, re.IGNORECASE)
            if value_match:
                specs.value = f"{value_match.group(1)}{value_match.group(2).upper()}"
            
            # Try to find tolerance (e.g., "1%", "5%")
            tolerance_match = re.search(r'([0-9]+\.?[0-9]*)\s*%', description)
            if tolerance_match:
                specs.tolerance = f"{tolerance_match.group(1)}%"
            
            # Try to find power rating
            power_match = re.search(r'([0-9]+\.?[0-9]*)\s*(W|mW)', description, re.IGNORECASE)
            if power_match:
                specs.power_rating = f"{power_match.group(1)}{power_match.group(2)}"
        
        return specs
    
    def _extract_mlcc_specs(self, mpn: str, description: str) -> PartSpecifications:
        """Extract MLCC specifications from MPN/description."""
        specs = PartSpecifications()
        
        # Extract package size
        package_match = re.search(r'0[0-9]{3}|1[0-9]{3}|2[0-9]{3}', mpn)
        if package_match:
            specs.package = package_match.group(0)
        
        # Extract voltage rating from MPN (common pattern: ...R71H... where 1H = 50V)
        voltage_match = re.search(r'([0-9]{2})V', description, re.IGNORECASE) if description else None
        if voltage_match:
            specs.voltage_rating = f"{voltage_match.group(1)}V"
        
        # Extract dielectric from description
        if description:
            if re.search(r'X7R', description, re.IGNORECASE):
                specs.dielectric = 'X7R'
            elif re.search(r'X5R', description, re.IGNORECASE):
                specs.dielectric = 'X5R'
            elif re.search(r'C0G|NP0', description, re.IGNORECASE):
                specs.dielectric = 'C0G/NP0'
            elif re.search(r'Y5V', description, re.IGNORECASE):
                specs.dielectric = 'Y5V'
            
            # Extract capacitance value (e.g., "10uF", "100nF", "10pF")
            value_match = re.search(r'([0-9]+\.?[0-9]*)\s*([pnuµμ]?F)', description, re.IGNORECASE)
            if value_match:
                specs.value = f"{value_match.group(1)}{value_match.group(2)}"
        
        return specs
    
    def _extract_ferrite_specs(self, mpn: str, description: str) -> PartSpecifications:
        """Extract ferrite bead specifications from MPN/description."""
        specs = PartSpecifications()
        
        # Extract package size
        package_match = re.search(r'0[0-9]{3}|1[0-9]{3}|2[0-9]{3}', mpn)
        if package_match:
            specs.package = package_match.group(0)
        
        if description:
            # Extract impedance (e.g., "600 Ohms @ 100MHz", "120R@100MHz")
            impedance_match = re.search(r'([0-9]+\.?[0-9]*)\s*(?:Ohms?|R|Ω).*?100\s*MHz', description, re.IGNORECASE)
            if impedance_match:
                specs.impedance = f"{impedance_match.group(1)}Ω@100MHz"
            
            # Extract current rating (e.g., "3A", "500mA")
            current_match = re.search(r'([0-9]+\.?[0-9]*)\s*([m]?A)', description, re.IGNORECASE)
            if current_match:
                specs.current_rating = f"{current_match.group(1)}{current_match.group(2)}"
        
        return specs
    
    def classify(self, mpn: str, brand: str, description: str = None) -> CategoryClassification:
        """
        Classify a component into a category.
        
        Args:
            mpn: Normalized MPN
            brand: Normalized brand
            description: Normalized description (optional)
            
        Returns:
            CategoryClassification with category, confidence, and safety flag
        """
        desc = description or ""
        
        # Check in priority order
        
        # 1. Complex ICs (reject first)
        match = self._match_patterns(mpn, desc, self.COMPLEX_IC_PATTERNS)
        if match:
            name, confidence = match
            return CategoryClassification(
                category=PartCategory.COMPLEX_IC,
                confidence=confidence,
                subcategory=name,
                reasoning=f"Identified as {name} - complex ICs require manual verification",
                is_safe_category=False
            )
        
        # 2. Connectors (reject)
        match = self._match_patterns(mpn, desc, self.CONNECTOR_PATTERNS)
        if match:
            name, confidence = match
            return CategoryClassification(
                category=PartCategory.CONNECTOR,
                confidence=confidence,
                subcategory=name,
                reasoning=f"Identified as {name} - connectors require mechanical verification",
                is_safe_category=False
            )
        
        # 3. Resistors (safe)
        match = self._match_patterns(mpn, desc, self.RESISTOR_PATTERNS)
        if match:
            name, confidence = match
            return CategoryClassification(
                category=PartCategory.RESISTOR_CHIP,
                confidence=confidence,
                subcategory=name,
                reasoning=f"Identified as {name}",
                is_safe_category=True
            )
        
        # 4. MLCCs (safe)
        match = self._match_patterns(mpn, desc, self.MLCC_PATTERNS)
        if match:
            name, confidence = match
            return CategoryClassification(
                category=PartCategory.MLCC,
                confidence=confidence,
                subcategory=name,
                reasoning=f"Identified as {name}",
                is_safe_category=True
            )
        
        # 5. Ferrite beads (safe)
        match = self._match_patterns(mpn, desc, self.FERRITE_PATTERNS)
        if match:
            name, confidence = match
            return CategoryClassification(
                category=PartCategory.FERRITE_BEAD,
                confidence=confidence,
                subcategory=name,
                reasoning=f"Identified as {name}",
                is_safe_category=True
            )
        
        # 6. TVS diodes (safe)
        match = self._match_patterns(mpn, desc, self.TVS_PATTERNS)
        if match:
            name, confidence = match
            return CategoryClassification(
                category=PartCategory.TVS_DIODE,
                confidence=confidence,
                subcategory=name,
                reasoning=f"Identified as {name}",
                is_safe_category=True
            )
        
        # 7. Inductors (safe, but lower confidence)
        match = self._match_patterns(mpn, desc, self.INDUCTOR_PATTERNS)
        if match:
            name, confidence = match
            return CategoryClassification(
                category=PartCategory.INDUCTOR,
                confidence=confidence,
                subcategory=name,
                reasoning=f"Identified as {name}",
                is_safe_category=True
            )
        
        # 8. Unknown category
        return CategoryClassification(
            category=PartCategory.UNKNOWN,
            confidence=0.0,
            reasoning="Could not classify component type from MPN or description",
            is_safe_category=False
        )
    
    def extract_specifications(self, mpn: str, category: PartCategory, description: str = None) -> PartSpecifications:
        """
        Extract detailed specifications based on category.
        
        Args:
            mpn: Normalized MPN
            category: Classified category
            description: Normalized description (optional)
            
        Returns:
            PartSpecifications object
        """
        desc = description or ""
        
        if category == PartCategory.RESISTOR_CHIP:
            return self._extract_resistor_specs(mpn, desc)
        elif category == PartCategory.MLCC:
            return self._extract_mlcc_specs(mpn, desc)
        elif category == PartCategory.FERRITE_BEAD:
            return self._extract_ferrite_specs(mpn, desc)
        else:
            return PartSpecifications()
