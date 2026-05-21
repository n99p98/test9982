"""
Quick debug script to see raw LLM responses.
"""
import sys
sys.path.insert(0, '/Users/nimish/Desktop/Coding/SCI/substitutions/backend')

from ai_alternates.llm_client import LLMClient
from ai_alternates.prompt_templates import SYSTEM_PROMPT, get_resistor_prompt
import json

client = LLMClient()

# Test with a simple resistor
user_prompt = get_resistor_prompt(
    mpn="RC0603FR-0710KL",
    brand="Yageo",
    description="RES, 10.0K, 1%, 0603, 0.1W",
    package="0603",
    value="10.0K",
    tolerance="1%"
)

print("Sending prompt to LLM...")
print("=" * 80)
print(user_prompt)
print("=" * 80)

response = client.generate_alternates(
    system_prompt=SYSTEM_PROMPT,
    user_prompt=user_prompt,
    temperature=0.2
)

print("\nLLM Response:")
print("=" * 80)
print(json.dumps(response, indent=2))
print("=" * 80)
