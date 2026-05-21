"""
Test script for Phase 1: Normalization and Category Classification.
Run this to verify the implementation works correctly.
"""
import sys
sys.path.insert(0, '/Users/nimish/Desktop/Coding/SCI/substitutions/backend')

from ai_alternates.normalization import normalize_part_input, normalize_brand, normalize_mpn
from ai_alternates.category_classifier import CategoryClassifier
from ai_alternates.schemas import NormalizedPart, CategoryClassification


def test_normalization():
    """Test normalization functions."""
    print("=" * 80)
    print("TESTING NORMALIZATION")
    print("=" * 80)
    
    test_cases = [
        ("Part: RC0603FR-0710KL", "VIKING TECH", "RES, 10.0K, 1%, 0402"),
        ("  GRM188R71H104KA93D  ,,,", "murata manufacturing", "CAP, 100nF, X7R, 50V"),
        ("2.22291E+11", "YAGEO", None),
        ("BLM18PG121SN1D", "Murata Electronics", "Ferrite Bead 120 Ohms @ 100MHz 3A"),
    ]
    
    for mpn, brand, desc in test_cases:
        norm_mpn, norm_brand, norm_desc = normalize_part_input(mpn, brand, desc)
        print(f"\nOriginal: MPN='{mpn}', Brand='{brand}', Desc='{desc}'")
        print(f"Normalized: MPN='{norm_mpn}', Brand='{norm_brand}', Desc='{norm_desc}'")
    
    print("\n")


def test_classification():
    """Test category classification."""
    print("=" * 80)
    print("TESTING CATEGORY CLASSIFICATION")
    print("=" * 80)
    
    classifier = CategoryClassifier()
    
    test_cases = [
        # Resistors
        ("RC0603FR-0710KL", "Yageo", "RES, 10.0K, 1%, 0402, 0.1W"),
        ("CRCW0805100KFKEA", "Vishay", "RES, 100K, 1%, 0805"),
        ("ERJ-6ENF1002V", "Panasonic", "RES, 10K, 1%, 0805"),
        
        # MLCCs
        ("GRM188R71H104KA93D", "Murata", "CAP, 100nF, X7R, 50V, 0603"),
        ("CC0603KRX5R7BB475", "Yageo", "CAP, 4.7uF, X5R, 16V, 0603"),
        ("CL10B104KB8NNNC", "Samsung", "CAP, 100nF, X7R, 50V, 0603"),
        
        # Ferrite Beads
        ("BLM18PG121SN1D", "Murata", "Ferrite Bead 120 Ohms @ 100MHz 3A 0603"),
        ("MPZ1608S221A", "TDK", "Ferrite Bead 220 Ohms @ 100MHz 2A 0603"),
        
        # TVS Diodes
        ("SMAJ5.0A", "Littelfuse", "TVS Diode 5V Unidirectional SMA"),
        ("SMBJ15CA", "Bourns", "TVS Diode 15V Bidirectional SMB"),
        
        # Inductors
        ("LQM18PN100M00D", "Murata", "Inductor 10uH 20% 0603"),
        
        # Complex ICs (should reject)
        ("STM32F407VGT6", "STMicroelectronics", "ARM Cortex-M4 Microcontroller"),
        ("TPS54620RGYR", "Texas Instruments", "DC-DC Converter"),
        ("ATMEGA328P-AU", "Microchip", "AVR Microcontroller"),
        
        # Connectors (should reject)
        ("10118194-0001LF", "Amphenol", "USB Micro B Connector Receptacle"),
        
        # Unknown
        ("UNKNOWN-PART-123", "Generic", "Unknown component"),
    ]
    
    for mpn, brand, desc in test_cases:
        # Normalize first
        norm_mpn, norm_brand, norm_desc = normalize_part_input(mpn, brand, desc)
        
        # Classify
        classification = classifier.classify(norm_mpn, norm_brand, norm_desc)
        
        print(f"\n{'─' * 80}")
        print(f"MPN: {mpn}")
        print(f"Brand: {brand}")
        print(f"Description: {desc}")
        print(f"\nCategory: {classification.category.value}")
        print(f"Confidence: {classification.confidence:.1f}%")
        print(f"Subcategory: {classification.subcategory}")
        print(f"Safe for AI Alternates: {'✓ YES' if classification.is_safe_category else '✗ NO'}")
        print(f"Reasoning: {classification.reasoning}")
        
        # Extract specifications if safe category
        if classification.is_safe_category:
            specs = classifier.extract_specifications(norm_mpn, classification.category, norm_desc)
            if specs.package or specs.value or specs.tolerance:
                print(f"\nExtracted Specifications:")
                if specs.package:
                    print(f"  Package: {specs.package}")
                if specs.value:
                    print(f"  Value: {specs.value}")
                if specs.tolerance:
                    print(f"  Tolerance: {specs.tolerance}")
                if specs.voltage_rating:
                    print(f"  Voltage: {specs.voltage_rating}")
                if specs.dielectric:
                    print(f"  Dielectric: {specs.dielectric}")
                if specs.impedance:
                    print(f"  Impedance: {specs.impedance}")
                if specs.current_rating:
                    print(f"  Current: {specs.current_rating}")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    test_normalization()
    print("\n")
    test_classification()
