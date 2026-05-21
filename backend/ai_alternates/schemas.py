"""
Pydantic schemas for AI alternates API.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class PartCategory(str, Enum):
    """Component categories for classification."""
    RESISTOR_CHIP = "RESISTOR_CHIP"
    MLCC = "MLCC"
    FERRITE_BEAD = "FERRITE_BEAD"
    TVS_DIODE = "TVS_DIODE"
    INDUCTOR = "INDUCTOR"
    SIMPLE_LOGIC = "SIMPLE_LOGIC"
    COMPLEX_IC = "COMPLEX_IC"
    CONNECTOR = "CONNECTOR"
    UNKNOWN = "UNKNOWN"


class AIAlternateRequest(BaseModel):
    """Request schema for AI alternate parts finder."""
    mpn: str = Field(..., description="Manufacturer Part Number")
    brand: str = Field(..., description="Brand/Manufacturer name")
    description: Optional[str] = Field(None, description="Optional part description")
    quantity: Optional[int] = Field(None, description="Optional quantity", gt=0)


class NormalizedPart(BaseModel):
    """Normalized part information."""
    original_mpn: str
    original_brand: str
    normalized_mpn: str
    normalized_brand: str
    description: Optional[str] = None
    quantity: Optional[int] = None


class CategoryClassification(BaseModel):
    """Category classification result."""
    category: PartCategory
    confidence: float = Field(..., ge=0.0, le=100.0, description="Confidence score 0-100")
    subcategory: Optional[str] = None
    reasoning: str
    is_safe_category: bool = Field(..., description="Whether this category can have AI alternates")


class PartSpecifications(BaseModel):
    """Part specifications extracted from classification."""
    package: Optional[str] = None
    value: Optional[str] = None
    tolerance: Optional[str] = None
    voltage_rating: Optional[str] = None
    power_rating: Optional[str] = None
    impedance: Optional[str] = None
    current_rating: Optional[str] = None
    dielectric: Optional[str] = None


class FindChipsValidation(BaseModel):
    """FindChips validation result for an MPN."""
    valid: bool
    buy_link: Optional[str] = None
    supplier_name: Optional[str] = None
    stock: Optional[str] = None
    error: Optional[str] = None


class AlternatePart(BaseModel):
    """Single alternate part suggestion."""
    brand: str
    mpn: str
    ems_safe: bool
    confidence: float = Field(..., ge=0.0, le=100.0)
    reasoning: str
    specifications: Optional[PartSpecifications] = None
    availability_hint: Optional[str] = None
    findchips: Optional[FindChipsValidation] = None


class AIAlternateResponse(BaseModel):
    """Response schema for AI alternate parts finder."""
    success: bool
    original_part: NormalizedPart
    category: CategoryClassification
    alternates: List[AlternatePart] = []
    message: Optional[str] = None
    processing_time_ms: Optional[int] = None
    description_ai_generated: bool = Field(default=False, description="Whether the description was auto-generated from MPN")
