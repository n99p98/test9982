"""
Core AI-based alternate parts generation logic.
Orchestrates normalization, classification, LLM calls, and validation.
"""
import time
from typing import Optional
from .schemas import (
    AIAlternateRequest,
    AIAlternateResponse,
    NormalizedPart,
    PartCategory,
    AlternatePart
)
from .normalization import normalize_part_input
from .category_classifier import CategoryClassifier
from .llm_client import LLMClient
from .prompt_templates import SYSTEM_PROMPT, get_category_prompt
from .safety_validator import AlternateValidator


class AIAlternateGenerator:
    """
    Main orchestrator for AI-based alternate part generation.
    Handles the complete pipeline from input to validated output.
    """
    
    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        confidence_threshold: float = 85.0,
        temperature: float = 0.2
    ):
        """
        Initialize the generator.
        
        Args:
            llm_client: LLM client instance (creates new one if None)
            confidence_threshold: Minimum confidence for validation (0-100)
            temperature: LLM temperature for generation (0.0-1.0)
        """
        self.llm_client = llm_client or LLMClient()
        self.classifier = CategoryClassifier()
        self.validator = AlternateValidator(confidence_threshold=confidence_threshold)
        self.temperature = temperature
    
    def generate(self, request: AIAlternateRequest) -> AIAlternateResponse:
        """
        Generate alternate parts for a given component.
        
        Args:
            request: AIAlternateRequest with MPN, brand, description, quantity
            
        Returns:
            AIAlternateResponse with validated alternates or error message
        """
        start_time = time.time()
        description_ai_generated = False
        
        try:
            # Stage 1: Normalization
            norm_mpn, norm_brand, norm_desc = normalize_part_input(
                request.mpn,
                request.brand,
                request.description
            )
            
            # Stage 1.5: Auto-generate description if missing
            if not norm_desc or norm_desc.strip() == "":
                # First do a quick classification to get category
                temp_classification = self.classifier.classify(norm_mpn, norm_brand, None)
                
                # Try to extract specs from MPN
                extracted_desc = self.llm_client.extract_specs_from_mpn(
                    mpn=norm_mpn,
                    brand=norm_brand,
                    category=temp_classification.category.value
                )
                
                if extracted_desc:
                    norm_desc = extracted_desc
                    description_ai_generated = True
            
            normalized_part = NormalizedPart(
                original_mpn=request.mpn,
                original_brand=request.brand,
                normalized_mpn=norm_mpn,
                normalized_brand=norm_brand,
                description=norm_desc,
                quantity=request.quantity
            )
            
            # Stage 2: Category Classification
            classification = self.classifier.classify(norm_mpn, norm_brand, norm_desc)
            
            # Stage 3: Safety Gate Check
            if not classification.is_safe_category:
                processing_time = int((time.time() - start_time) * 1000)
                return AIAlternateResponse(
                    success=True,
                    original_part=normalized_part,
                    category=classification,
                    alternates=[],
                    message=f"Cannot generate alternates: {classification.reasoning}",
                    processing_time_ms=processing_time,
                    description_ai_generated=description_ai_generated
                )
            
            # Stage 4: Extract Specifications
            specs = self.classifier.extract_specifications(
                norm_mpn,
                classification.category,
                norm_desc
            )
            
            # Stage 5: Build LLM Prompt
            user_prompt = get_category_prompt(
                category=classification.category,
                mpn=norm_mpn,
                brand=norm_brand,
                description=norm_desc,
                package=specs.package,
                value=specs.value,
                tolerance=specs.tolerance,
                voltage=specs.voltage_rating,
                dielectric=specs.dielectric,
                impedance=specs.impedance,
                current=specs.current_rating
            )
            
            # Stage 6: LLM Call
            try:
                llm_response = self.llm_client.generate_alternates(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    temperature=self.temperature,
                    max_tokens=1500,
                    timeout=30.0
                )
            except Exception as e:
                processing_time = int((time.time() - start_time) * 1000)
                return AIAlternateResponse(
                    success=False,
                    original_part=normalized_part,
                    category=classification,
                    alternates=[],
                    message=f"LLM call failed: {str(e)}",
                    processing_time_ms=processing_time,
                    description_ai_generated=description_ai_generated
                )
            
            # Stage 7: Post-LLM Validation
            print(f"\n=== DEBUG: LLM Response ===")
            print(f"Raw response: {llm_response}")
            print(f"Number of alternates returned: {len(llm_response.get('alternates', []))}")
            
            validated_alternates = self.validator.validate_alternates(
                llm_response,
                classification.category,
                specs
            )
            
            print(f"Number of validated alternates: {len(validated_alternates)}")
            print(f"=== END DEBUG ===\n")
            
            # Calculate processing time
            processing_time = int((time.time() - start_time) * 1000)
            
            # Build response
            if validated_alternates:
                message = f"Found {len(validated_alternates)} validated alternate(s)"
            else:
                rejection_reason = llm_response.get("rejection_reason", "No safe alternates found")
                message = f"No validated alternates: {rejection_reason}"
            
            return AIAlternateResponse(
                success=True,
                original_part=normalized_part,
                category=classification,
                alternates=validated_alternates,
                message=message,
                processing_time_ms=processing_time,
                description_ai_generated=description_ai_generated
            )
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            return AIAlternateResponse(
                success=False,
                original_part=NormalizedPart(
                    original_mpn=request.mpn,
                    original_brand=request.brand,
                    normalized_mpn=request.mpn,
                    normalized_brand=request.brand,
                    description=request.description,
                    quantity=request.quantity
                ),
                category=self.classifier.classify("", "", ""),
                alternates=[],
                message=f"Error: {str(e)}",
                processing_time_ms=processing_time
            )
