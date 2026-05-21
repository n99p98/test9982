"""
OpenAI LLM client wrapper for AI alternate generation.
"""
import os
import json
from typing import Dict, Any, Optional
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class LLMClient:
    """
    Wrapper for OpenAI API calls with structured output support.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o"):
        """
        Initialize LLM client.
        
        Args:
            api_key: OpenAI API key (defaults to NIMISH_OPENAI_KEY env var)
            model: Model to use (default: gpt-4o)
        """
        self.api_key = api_key or os.getenv("NIMISH_OPENAI_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key not found. Set NIMISH_OPENAI_KEY environment variable.")
        
        self.model = model
        self.client = OpenAI(api_key=self.api_key)
    
    def generate_alternates(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 1500,
        timeout: float = 30.0
    ) -> Dict[str, Any]:
        """
        Generate alternate parts using LLM with structured JSON output.
        
        Args:
            system_prompt: System instructions
            user_prompt: User query with part details
            temperature: Temperature for generation (0.0-1.0, lower = more deterministic)
            max_tokens: Maximum tokens to generate
            timeout: Timeout in seconds
            
        Returns:
            Parsed JSON response
            
        Raises:
            Exception: If API call fails or response is invalid
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
                timeout=timeout
            )
            
            # Extract and parse JSON response
            content = response.choices[0].message.content
            result = json.loads(content)
            
            return result
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse LLM response as JSON: {e}")
        except Exception as e:
            raise Exception(f"LLM API call failed: {e}")
    
    def test_connection(self) -> bool:
        """
        Test if API connection works.
        
        Returns:
            True if connection successful
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Say 'OK' if you can read this."}],
                max_tokens=10,
                timeout=10.0
            )
            return response.choices[0].message.content is not None
        except Exception as e:
            print(f"Connection test failed: {e}")
            return False
    
    def extract_specs_from_mpn(
        self,
        mpn: str,
        brand: str,
        category: str,
        timeout: float = 20.0
    ) -> Optional[str]:
        """
        Extract component specifications from MPN using LLM.
        
        Args:
            mpn: Manufacturer Part Number
            brand: Brand/Manufacturer name
            category: Component category (e.g., RESISTOR_CHIP, MLCC)
            timeout: Timeout in seconds
            
        Returns:
            Extracted description string or None if extraction fails
        """
        system_prompt = """You are an expert in electronic components. Your task is to analyze a manufacturer part number (MPN) and extract its specifications.

Return a JSON object with a single field:
{
  "description": "brief one-line spec summary"
}

CRITICAL: Keep description to ONE LINE MAXIMUM. Use technical abbreviations and short forms.
Examples:
- "100kΩ ±1% 0805 125mW"
- "0.1µF 50V X7R 0603"
- "120Ω @100MHz 0805 ferrite bead"

If you cannot extract meaningful specifications, return:
{
  "description": null
}"""

        user_prompt = f"""Analyze this component and extract ONLY the key specs from the MPN in ONE SHORT LINE:

Brand: {brand}
MPN: {mpn}
Category: {category}

Extract in this format:
- Resistors: "VALUE TOLERANCE PACKAGE POWER" (e.g., "10kΩ ±1% 0603 100mW")
- Capacitors: "VALUE VOLTAGE DIELECTRIC PACKAGE" (e.g., "4.7µF 16V X5R 0805")
- Ferrite beads: "IMPEDANCE @FREQ PACKAGE" (e.g., "600Ω @100MHz 0805")
- Diodes: "VOLTAGE PACKAGE" (e.g., "5V SOD-323 TVS")
- Inductors: "VALUE CURRENT PACKAGE" (e.g., "10µH 1A 0805")

Be concise. Use abbreviations. One line only."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,  # Lower temperature for more factual extraction
                max_tokens=100,  # Reduced for brief descriptions
                response_format={"type": "json_object"},
                timeout=timeout
            )
            
            content = response.choices[0].message.content
            result = json.loads(content)
            
            return result.get("description")
            
        except Exception as e:
            print(f"Failed to extract specs from MPN: {e}")
            return None

