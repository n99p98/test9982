"""
Samsung substitution dispatcher.
Routes Samsung part numbers to the correct family generator.
"""

from typing import Dict

from brands.common.utils import preprocess_placeholders
from brands.samsung.s2m_s5m import generate_substitutions as generate_s2m_s5m_substitutions
from brands.samsung.s5k import generate_substitutions as generate_s5k_substitutions
from brands.samsung.s3X import generate_substitutions as generate_s3x_substitutions


def generate_substitutions(part_number: str) -> Dict:
    pre = preprocess_placeholders(part_number)
    cleaned = pre["cleaned"]

    if cleaned.startswith("S5K"):
        return generate_s5k_substitutions(part_number)

    if cleaned.startswith(("S3C", "S3F", "S3P")):
        return generate_s3x_substitutions(part_number)

    if cleaned.startswith(("S2M", "S5M")):
        return generate_s2m_s5m_substitutions(part_number)

    # Fall back to PMIC/MUIC engine for unsupported Samsung prefixes so
    # callers still receive a consistent "Input Issue" response shape.
    return generate_s2m_s5m_substitutions(part_number)
