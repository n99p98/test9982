# AI Alternates Module - Phases 1 & 2 Complete ✓

## Overview
Phase 1 implements robust normalization and category classification for electronic components without LLM integration. This provides the foundation for intelligent alternate part suggestions.

## Completed Components

### 1. **schemas.py** - Data Models
- `PartCategory` enum with all component types
- `AIAlternateRequest` - API input schema
- `NormalizedPart` - Normalized component data
- `CategoryClassification` - Classification results with confidence
- `PartSpecifications` - Extracted specifications (package, value, tolerance, etc.)
- `AlternatePart` - Alternate suggestion schema (ready for Phase 2)
- `AIAlternateResponse` - Complete API response schema

### 2. **normalization.py** - Input Cleaning & Brand Mapping
**Functions:**
- `normalize_brand()` - Maps brand aliases to canonical names (e.g., "KYOCERA AVX" → "AVX")
- `normalize_mpn()` - Cleans MPNs (removes "Part:", commas, preserves suffixes)
- `normalize_description()` - Cleans description text
- `normalize_part_input()` - One-call normalization for all fields
- `extract_package_size()` - Extracts case size (0402, 0603, 0805, etc.)
- `is_scientific_notation()` - Detects scientific notation strings

**Brand Aliases Supported:**
- AVX, Vishay, Yageo, Murata, TDK, Samsung, Panasonic, KOA, Stackpole, Rohm, Kemet, Bourns, Littelfuse, Viking, Würth

**Handles:**
- Whitespace trimming/collapsing
- Prefix removal ("Part:", "MPN:")
- Trailing comma/semicolon removal
- Scientific notation preservation (2.22291E+11)
- Suffix preservation (/1Z, #PBF, TR)

### 3. **category_classifier.py** - Component Type Detection
**Categories Supported:**

#### Safe Categories (can have AI alternates):
- ✅ **RESISTOR_CHIP** - Chip resistors (0402-2512)
  - Yageo RC/RT/AC series
  - Vishay CRCW/TNPW series
  - Panasonic ERJ series
  - KOA RK73, Stackpole RMCF, Rohm MCR, Viking CRG

- ✅ **MLCC** - Multilayer ceramic capacitors
  - Murata GRM/GCM series
  - TDK C series
  - Samsung CL series
  - Kemet, AVX KGM, Yageo CC series

- ✅ **FERRITE_BEAD** - EMI suppression beads
  - Murata BLM series
  - TDK MPZ series
  - Würth WE-CBF series

- ✅ **TVS_DIODE** - Transient voltage suppressors
  - Littelfuse SMAJ/SMF/SM6T
  - Bourns SMBJ
  - Vishay SMAJ

- ✅ **INDUCTOR** - Power inductors
  - Murata LQM/LQH series
  - TDK MLF/MLG/MLK series
  - Würth WE series

#### Unsafe Categories (rejected for AI alternates):
- ❌ **COMPLEX_IC** - Microcontrollers, FPGAs, processors
- ❌ **CONNECTOR** - Mechanical connectors
- ❌ **SIMPLE_LOGIC** - Logic gates (reserved for future)
- ❌ **UNKNOWN** - Cannot classify

**Features:**
- Pattern matching on MPN and description
- Confidence scoring (0-100%)
- Specification extraction per category
- Safety gating (only safe categories proceed to LLM)

**Extracted Specifications:**
- Package/case size (0402, 0603, 0805, etc.)
- Resistance value & tolerance
- Capacitance value, voltage rating, dielectric
- Impedance @ 100MHz, current rating
- Power rating

## Architecture

```
User Input (MPN, Brand, Description)
         ↓
   Normalization Layer
    - Clean whitespace
    - Map brand aliases
    - Remove prefixes
    - Preserve suffixes
         ↓
  Category Classifier
    - Pattern matching
    - Confidence scoring
    - Specification extraction
         ↓
   Safety Gate Check
    - Is category safe for AI?
    - Confidence threshold met?
         ↓
   [Phase 2: LLM Integration]
```

## Testing

Run the test suite:
```bash
cd backend
python3 ai_alternates/test_phase1.py
```

**Test Coverage:**
- ✅ Brand normalization (15+ brand aliases)
- ✅ MPN normalization (prefixes, suffixes, scientific notation)
- ✅ Resistor classification (Yageo, Vishay, Panasonic, KOA, etc.)
- ✅ MLCC classification (Murata, TDK, Samsung, Yageo)
- ✅ Ferrite bead classification (Murata, TDK)
- ✅ TVS diode classification (Littelfuse, Bourns)
- ✅ Inductor classification (Murata, TDK)
- ✅ Complex IC rejection (STM32, TI chips, Atmel)
- ✅ Connector rejection
- ✅ Unknown part handling
- ✅ Specification extraction (package, value, tolerance, voltage, dielectric, impedance, current)

## Example Usage

```python
from ai_alternates.normalization import normalize_part_input
from ai_alternates.category_classifier import CategoryClassifier

# Normalize input
mpn, brand, desc = normalize_part_input(
    "Part: RC0603FR-0710KL",
    "VIKING TECH",
    "RES, 10.0K, 1%, 0402"
)
# Result: ('RC0603FR-0710KL', 'Viking', 'RES, 10.0K, 1%, 0402')

# Classify component
classifier = CategoryClassifier()
classification = classifier.classify(mpn, brand, desc)
# Result: RESISTOR_CHIP, 90.0% confidence, safe=True

# Extract specifications
if classification.is_safe_category:
    specs = classifier.extract_specifications(mpn, classification.category, desc)
    # Result: package='0603', value='10.0K', tolerance='1%'
```

---

## Phase 2: LLM Integration ✓

### Overview
Phase 2 integrates GPT-4o to generate intelligent alternate parts for electronic components. The system uses a multi-layer approach combining normalization, classification, and AI-powered generation with strict safety validation.

### Architecture

**Multi-Phase Pipeline:**
```
Input → Normalization → Classification → Safety Gate → LLM → Validation → Output
```

### New Components

#### 4. **llm_client.py** - OpenAI Integration
- GPT-4o integration with structured JSON output
- Temperature: 0.2 for consistency
- 30-second timeout protection
- Connection testing
- Error handling and fallback

#### 5. **prompt_templates.py** - Category-Specific Prompts
- Resistor prompt with vendor series info
- MLCC prompt with dielectric requirements
- Ferrite bead prompt with current rating rules
- TVS diode prompt with polarity requirements
- Inductor prompt with conservative matching
- Explicit JSON schema in all prompts

#### 6. **safety_validator.py** - Post-LLM Validation
- **MPN Validity Check**: No placeholders (XXX, PLACEHOLDER), minimum 5 chars
- **Vendor Approval**: Category-specific approved vendor lists
- **Confidence Threshold**: Minimum 85% confidence required
- **Specification Matching**:
  - MLCC: Dielectric type must match exactly (X7R ≠ X5R)
  - Ferrite: Current rating must be ≥ original
  - Resistor: Package, value, tolerance must match

#### 7. **ai_gen.py** - Main Orchestrator
- Complete pipeline orchestration
- Safety gate for complex ICs
- Error handling and timeout management
- Processing time tracking
- Returns structured AIAlternateResponse

#### 8. **api_routes.py** - FastAPI Endpoints
- POST `/api/ai-alternates/` endpoint
- Request/response validation
- Error handling
- Integration with main FastAPI app

### Test Results

**Phase 2 End-to-End Tests:**
```
Total Tests: 6
Successful: 6/6 (100.0%)
Total Alternates Found: 11
Average Processing Time: 3592ms
```

**Test Cases:**
1. **Vishay CRCW0805100KFKEA** (100K resistor) → 3 alternates (Yageo, Panasonic, KOA)
2. **Murata GRM188R71H104KA93D** (100nF X7R MLCC) → 3 alternates (TDK, Samsung, Yageo)
3. **Yageo CC0603KRX5R7BB475** (4.7µF X5R MLCC) → 3 alternates (Murata, TDK, Samsung)
4. **Murata BLM18PG121SN1D** (120Ω ferrite) → 2 alternates (Murata, TDK)
5. **STM32F407VGT6** (Microcontroller) → Correctly rejected (COMPLEX_IC, safety gate)

**Validation Layer Tests:**
- ✓ Valid resistor alternate: PASS
- ✓ Invalid MPN (placeholder): CORRECTLY REJECTED
- ✓ Low confidence (50%): CORRECTLY REJECTED
- ✓ Unapproved vendor: CORRECTLY REJECTED
- ✓ MLCC dielectric mismatch (X7R vs X5R): CORRECTLY REJECTED

### API Usage

**Request:**
```json
POST /api/ai-alternates/
{
  "mpn": "RC0603FR-0710KL",
  "brand": "Yageo",
  "description": "RES, 10.0K, 1%, 0603, 0.1W",
  "quantity": 1000
}
```

**Response (Success):**
```json
{
  "success": true,
  "message": "Found 3 validated alternate(s)",
  "category": "RESISTOR_CHIP",
  "confidence": 90.0,
  "ems_safe": true,
  "reasoning": "Identified as Yageo chip resistor",
  "alternates": [
    {
      "brand": "Vishay",
      "mpn": "CRCW060310K0FKEA",
      "confidence": 95.0,
      "reasoning": "Matches package size, resistance value, and tolerance",
      "ems_safe": true,
      "specifications": {
        "package": "0603",
        "value": "10K",
        "tolerance": "1%"
      }
    }
  ],
  "processing_time_ms": 3427
}
```

### Configuration

**Environment Variables (.env):**
```
NIMISH_OPENAI_KEY=your_openai_api_key_here
```

**Dependencies (pyproject.toml):**
```toml
openai = ">=1.58.1"
python-dotenv = ">=1.0.0"
```

### Approved Vendors by Category

- **Resistors**: Yageo, Vishay, Panasonic, KOA, Stackpole, Rohm
- **MLCCs**: Murata, TDK, Samsung, Yageo, Kemet, AVX
- **Ferrite Beads**: Murata, TDK, Würth Elektronik
- **TVS Diodes**: Littelfuse, Bourns, STMicroelectronics, Vishay
- **Inductors**: Murata, TDK, Vishay, Coilcraft, Würth Elektronik

### Safety Features

**Pre-LLM Gates:**
1. Category filtering (only 5 safe types)
2. Vendor pattern recognition
3. Complexity detection (microcontrollers, FPGAs, CPUs)

**Post-LLM Validation:**
1. MPN validity (no placeholders, minimum length)
2. Vendor approval (category-specific lists)
3. Confidence threshold (≥85%)
4. Specification matching (dielectric, current rating, etc.)

### Performance

- **Normalization:** 0-10ms
- **Classification:** 0-10ms
- **LLM Call:** 1400-3700ms
- **Validation:** 0-10ms
- **Total:** ~2-4 seconds per part

---

## Design Decisions

### 1. **Lightweight Rules, Not Harsh**
- Confidence thresholds are moderate (60-95%)
- Fallback to description-based matching if MPN doesn't match
- Multiple pattern variations per vendor
- Permissive specification extraction

### 2. **Fast Processing**
- Pure Python pattern matching (no external API calls in Phase 1)
- Regex-based classification (microseconds per part)
- Phase 2: LLM calls optimized with temperature=0.2
- Ready for sub-4-second response times

### 3. **Robust Error Handling**
- Handles None/empty inputs gracefully
- Preserves original data in response
- Never crashes on malformed input
- Clear reasoning for rejections
- LLM timeout protection (30s)

### 4. **Extensibility**
- Easy to add new brand patterns
- Category-specific specification extractors
- Modular design for future enhancements
- Pydantic schemas for type safety

## Files Structure

```
backend/
└── ai_alternates/
    ├── __init__.py
    ├── schemas.py                  # Pydantic models
    ├── normalization.py            # Input cleaning & brand mapping
    ├── category_classifier.py      # Component type detection
    ├── llm_client.py               # OpenAI GPT-4o integration
    ├── prompt_templates.py         # Category-specific prompts
    ├── safety_validator.py         # Post-LLM validation layer
    ├── ai_gen.py                   # Main orchestrator
    ├── api_routes.py               # FastAPI endpoints
    ├── test_phase1.py              # Phase 1 test suite
    ├── test_phase2.py              # Phase 2 end-to-end tests
    └── debug_llm.py                # LLM debugging utility
```

## Performance

**Phase 1 Processing Time:**
- Normalization: <1ms per part
- Classification: <5ms per part
- Total Phase 1: <10ms per part

**Phase 2 Processing Time:**
- Phase 1: <10ms per part
- LLM call: 1400-3700ms (depends on complexity)
- Validation: <10ms per part
- Total: 1500-4000ms per part

## Status: Phases 1 & 2 ✅ COMPLETE & TESTED

All Phase 1 & 2 functionality is implemented, tested, and verified working correctly.
- Phase 1: Normalization and classification ✓
- Phase 2: LLM integration with GPT-4o ✓
- Backend API integrated into main.py ✓
- Frontend connected to backend API ✓
- Full end-to-end testing complete ✓

Ready for production use!
