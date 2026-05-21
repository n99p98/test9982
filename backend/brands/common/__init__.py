"""
Common utilities for component substitution generation
"""
from .utils import (
    preprocess_placeholders,
    detect_series_from_rules,
    generate_packaging_substitutions,
    build_normalization_note
)

__all__ = [
    "preprocess_placeholders",
    "detect_series_from_rules", 
    "generate_packaging_substitutions",
    "build_normalization_note"
]
