"""
Test script for Phase 2: LLM Integration and Validation.
Run this to verify the complete AI alternates pipeline.
"""
import sys
sys.path.insert(0, '/Users/nimish/Desktop/Coding/SCI/substitutions/backend')

from ai_alternates.llm_client import LLMClient
from ai_alternates.ai_gen import AIAlternateGenerator
from ai_alternates.schemas import AIAlternateRequest
import time


def test_llm_connection():
    """Test LLM connection."""
    print("=" * 80)
    print("TESTING LLM CONNECTION")
    print("=" * 80)
    
    try:
        client = LLMClient()
        print(f"✓ LLM Client initialized with model: {client.model}")
        
        if client.test_connection():
            print("✓ Connection test PASSED")
        else:
            print("✗ Connection test FAILED")
            return False
    except Exception as e:
        print(f"✗ Failed to initialize LLM client: {e}")
        return False
    
    print()
    return True


def test_end_to_end():
    """Test complete end-to-end pipeline."""
    print("=" * 80)
    print("TESTING END-TO-END AI ALTERNATES GENERATION")
    print("=" * 80)
    
    generator = AIAlternateGenerator(confidence_threshold=85.0, temperature=0.2)
    
    test_cases = [
        # Resistors
        AIAlternateRequest(
            mpn="RC0603FR-0710KL",
            brand="Yageo",
            description="RES, 10.0K, 1%, 0603, 0.1W",
            quantity=1000
        ),
        AIAlternateRequest(
            mpn="CRCW0805100KFKEA",
            brand="Vishay",
            description="RES, 100K, 1%, 0805",
            quantity=500
        ),
        
        # MLCCs
        AIAlternateRequest(
            mpn="GRM188R71H104KA93D",
            brand="Murata",
            description="CAP, 100nF, X7R, 50V, 0603",
            quantity=2000
        ),
        AIAlternateRequest(
            mpn="CC0603KRX5R7BB475",
            brand="Yageo",
            description="CAP, 4.7uF, X5R, 16V, 0603",
            quantity=1500
        ),
        
        # Ferrite Beads
        AIAlternateRequest(
            mpn="BLM18PG121SN1D",
            brand="Murata",
            description="Ferrite Bead 120 Ohms @ 100MHz 3A 0603",
            quantity=1000
        ),
        
        # Complex IC (should reject)
        AIAlternateRequest(
            mpn="STM32F407VGT6",
            brand="STMicroelectronics",
            description="ARM Cortex-M4 Microcontroller",
            quantity=100
        ),
    ]
    
    results = []
    
    for i, request in enumerate(test_cases, 1):
        print(f"\n{'─' * 80}")
        print(f"TEST CASE {i}/{len(test_cases)}")
        print(f"{'─' * 80}")
        print(f"MPN: {request.mpn}")
        print(f"Brand: {request.brand}")
        print(f"Description: {request.description}")
        print(f"Quantity: {request.quantity}")
        
        try:
            start = time.time()
            response = generator.generate(request)
            elapsed = time.time() - start
            
            print(f"\n✓ Response received in {elapsed:.2f}s")
            print(f"Success: {response.success}")
            print(f"Message: {response.message}")
            print(f"Processing Time: {response.processing_time_ms}ms")
            
            print(f"\nCategory: {response.category.category.value}")
            print(f"Confidence: {response.category.confidence:.1f}%")
            print(f"Safe Category: {'✓ YES' if response.category.is_safe_category else '✗ NO'}")
            print(f"Reasoning: {response.category.reasoning}")
            
            if response.alternates:
                print(f"\n{'Alternates Found:':-^80}")
                for j, alt in enumerate(response.alternates, 1):
                    print(f"\n  [{j}] {alt.brand} - {alt.mpn}")
                    print(f"      EMS Safe: {'✓' if alt.ems_safe else '✗'}")
                    print(f"      Confidence: {alt.confidence:.1f}%")
                    print(f"      Reasoning: {alt.reasoning}")
                    if alt.specifications:
                        specs = alt.specifications
                        if specs.package:
                            print(f"      Package: {specs.package}")
                        if specs.value:
                            print(f"      Value: {specs.value}")
                        if specs.tolerance:
                            print(f"      Tolerance: {specs.tolerance}")
                        if specs.voltage_rating:
                            print(f"      Voltage: {specs.voltage_rating}")
                        if specs.dielectric:
                            print(f"      Dielectric: {specs.dielectric}")
                    if alt.availability_hint:
                        print(f"      Availability: {alt.availability_hint}")
            else:
                print(f"\n⚠ No alternates generated")
            
            results.append({
                "test_case": i,
                "mpn": request.mpn,
                "success": response.success,
                "alternates_found": len(response.alternates),
                "processing_time_ms": response.processing_time_ms
            })
            
        except Exception as e:
            print(f"\n✗ ERROR: {e}")
            results.append({
                "test_case": i,
                "mpn": request.mpn,
                "success": False,
                "alternates_found": 0,
                "error": str(e)
            })
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    total_tests = len(results)
    successful_tests = sum(1 for r in results if r["success"])
    total_alternates = sum(r["alternates_found"] for r in results)
    avg_time = sum(r.get("processing_time_ms", 0) for r in results) / total_tests if total_tests > 0 else 0
    
    print(f"Total Tests: {total_tests}")
    print(f"Successful: {successful_tests}/{total_tests} ({successful_tests/total_tests*100:.1f}%)")
    print(f"Total Alternates Found: {total_alternates}")
    print(f"Average Processing Time: {avg_time:.0f}ms")
    
    for r in results:
        status = "✓" if r["success"] else "✗"
        print(f"\n  {status} Test {r['test_case']}: {r['mpn']}")
        print(f"      Alternates: {r['alternates_found']}")
        if "error" in r:
            print(f"      Error: {r['error']}")
        elif "processing_time_ms" in r:
            print(f"      Time: {r['processing_time_ms']}ms")
    
    print("\n" + "=" * 80)
    return successful_tests == total_tests


def test_validation_layer():
    """Test validation layer with edge cases."""
    print("=" * 80)
    print("TESTING VALIDATION LAYER")
    print("=" * 80)
    
    from ai_alternates.safety_validator import AlternateValidator
    from ai_alternates.schemas import PartCategory, PartSpecifications
    
    validator = AlternateValidator(confidence_threshold=85.0)
    
    # Test cases for validation
    test_cases = [
        {
            "name": "Valid resistor alternate",
            "alternate": {
                "brand": "Yageo",
                "mpn": "RC0603FR-0710KL",
                "confidence": 95.0,
                "ems_safe": True,
                "reasoning": "Exact equivalent",
                "specifications": {"package": "0603", "value": "10K", "tolerance": "1%"}
            },
            "category": PartCategory.RESISTOR_CHIP,
            "original_specs": PartSpecifications(package="0603", value="10K", tolerance="1%"),
            "should_pass": True
        },
        {
            "name": "Invalid MPN (placeholder)",
            "alternate": {
                "brand": "Yageo",
                "mpn": "XXXX-PLACEHOLDER",
                "confidence": 95.0,
                "ems_safe": True,
                "reasoning": "Test",
                "specifications": {}
            },
            "category": PartCategory.RESISTOR_CHIP,
            "original_specs": PartSpecifications(),
            "should_pass": False
        },
        {
            "name": "Low confidence",
            "alternate": {
                "brand": "Yageo",
                "mpn": "RC0603FR-0710KL",
                "confidence": 50.0,
                "ems_safe": True,
                "reasoning": "Low confidence",
                "specifications": {}
            },
            "category": PartCategory.RESISTOR_CHIP,
            "original_specs": PartSpecifications(),
            "should_pass": False
        },
        {
            "name": "Unapproved vendor",
            "alternate": {
                "brand": "UnknownBrand",
                "mpn": "SOME-PART-123",
                "confidence": 95.0,
                "ems_safe": True,
                "reasoning": "Test",
                "specifications": {}
            },
            "category": PartCategory.RESISTOR_CHIP,
            "original_specs": PartSpecifications(),
            "should_pass": False
        },
        {
            "name": "MLCC dielectric mismatch",
            "alternate": {
                "brand": "Murata",
                "mpn": "GRM188R71H104KA93D",
                "confidence": 95.0,
                "ems_safe": True,
                "reasoning": "Test",
                "specifications": {"dielectric": "X5R"}
            },
            "category": PartCategory.MLCC,
            "original_specs": PartSpecifications(dielectric="X7R"),
            "should_pass": False
        },
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        is_valid, reason, score = validator.validate_alternate(
            test["alternate"],
            test["category"],
            test["original_specs"]
        )
        
        expected_pass = test["should_pass"]
        actual_pass = is_valid
        
        if expected_pass == actual_pass:
            status = "✓ PASS"
            passed += 1
        else:
            status = "✗ FAIL"
            failed += 1
        
        print(f"\n{status}: {test['name']}")
        print(f"  Expected: {'Pass' if expected_pass else 'Fail'}")
        print(f"  Actual: {'Pass' if actual_pass else 'Fail'}")
        print(f"  Reason: {reason}")
        print(f"  Score: {score:.1f}%")
    
    print(f"\n{'─' * 80}")
    print(f"Validation Tests: {passed} passed, {failed} failed out of {len(test_cases)}")
    print("=" * 80)
    print()
    
    return failed == 0


if __name__ == "__main__":
    print("\n" + "🚀 PHASE 2: AI ALTERNATES - COMPREHENSIVE TESTING" + "\n")
    
    # Test 1: LLM Connection
    if not test_llm_connection():
        print("\n⚠️  LLM connection failed. Check your API key in .env file.")
        sys.exit(1)
    
    print("\n")
    
    # Test 2: Validation Layer
    if not test_validation_layer():
        print("\n⚠️  Validation layer tests failed.")
        sys.exit(1)
    
    print("\n")
    
    # Test 3: End-to-End
    print("⏳ Running end-to-end tests (this may take 1-2 minutes)...\n")
    if test_end_to_end():
        print("\n✅ ALL PHASE 2 TESTS PASSED!")
    else:
        print("\n⚠️  Some end-to-end tests failed.")
        sys.exit(1)
