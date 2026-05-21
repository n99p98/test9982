"""
FastAPI routes for AI-based alternate parts finder.
"""
from fastapi import APIRouter, HTTPException
from .schemas import AIAlternateRequest, AIAlternateResponse, FindChipsValidation
from .ai_gen import AIAlternateGenerator
import sys
from pathlib import Path

# Add finchips module to path
finchips_path = Path(__file__).parent.parent / "finchips"
sys.path.insert(0, str(finchips_path))

from findchips_service import get_validator

router = APIRouter(prefix="/api/ai-alternates", tags=["AI Alternates"])

# Initialize generator (singleton)
generator = AIAlternateGenerator()


@router.post("/", response_model=AIAlternateResponse)
async def find_ai_alternates(request: AIAlternateRequest) -> AIAlternateResponse:
    """
    Find AI-powered alternate parts for a given component.
    
    Args:
        request: AIAlternateRequest with mpn, brand, description, quantity
        
    Returns:
        AIAlternateResponse with validated alternates and FindChips validation
    """
    try:
        # Generate alternates (synchronous)
        response = generator.generate(request)
        
        # Validate alternates with FindChips (async)
        if response.alternates:
            validator = get_validator()
            mpns = [alt.mpn for alt in response.alternates]
            
            # Validate all MPNs concurrently
            validation_results = await validator.validate_multiple_mpns(mpns)
            
            # Attach validation results to each alternate
            for alternate in response.alternates:
                validation_data = validation_results.get(alternate.mpn, {
                    'valid': False,
                    'buy_link': None,
                    'supplier_name': None,
                    'stock': None,
                    'error': 'Validation not performed'
                })
                alternate.findchips = FindChipsValidation(**validation_data)
        
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Check if AI alternates service is healthy."""
    return {
        "status": "healthy",
        "service": "AI Alternates Finder",
        "llm_model": generator.llm_client.model
    }

