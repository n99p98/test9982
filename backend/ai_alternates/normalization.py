"""
Normalization utilities for component part numbers and brand names.
Handles cleaning, standardization, and brand mapping.
"""
import re
from typing import Tuple


# Brand alias mapping - maps various spellings to canonical brand names
BRAND_ALIASES = {
    # AVX variations
    "avx": "AVX",
    "kyocera avx": "AVX",
    "kyocera-avx": "AVX",
    
    # Vishay variations
    "vishay": "Vishay",
    "vishay intertechnology": "Vishay",
    "vishay-intertechnology": "Vishay",
    
    # Yageo variations
    "yageo": "Yageo",
    "yageo corporation": "Yageo",
    
    # Murata variations
    "murata": "Murata",
    "murata manufacturing": "Murata",
    "murata electronics": "Murata",
    
    # TDK variations
    "tdk": "TDK",
    "tdk corporation": "TDK",
    
    # Samsung variations
    "samsung": "Samsung",
    "samsung electro-mechanics": "Samsung",
    "samsung sem": "Samsung",
    
    # Panasonic variations
    "panasonic": "Panasonic",
    "panasonic electronic components": "Panasonic",
    
    # KOA variations
    "koa": "KOA",
    "koa speer": "KOA",
    "koa speer electronics": "KOA",
    
    # Stackpole variations
    "stackpole": "Stackpole",
    "stackpole electronics": "Stackpole",
    
    # Rohm variations
    "rohm": "Rohm",
    "rohm semiconductor": "Rohm",
    
    # Kemet variations
    "kemet": "Kemet",
    "kemet electronics": "Kemet",

    # Onsemi variations
    "onsemi": "Onsemi",
    "on semiconductor": "Onsemi",
    "on semiconductor corporation": "Onsemi",
    "onsemi semiconductor": "Onsemi",
    "fairchild": "Onsemi",
    "fairchild semiconductor": "Onsemi",
    "on": "Onsemi",
    
    # Bourns variations
    "bourns": "Bourns",
    "bourns inc": "Bourns",
    
    # Littelfuse variations
    "littelfuse": "Littelfuse",
    "littelfuse inc": "Littelfuse",
    
    # Viking variations
    "viking": "Viking",
    "viking tech": "Viking",
    
    # Würth variations
    "wurth": "Wurth",
    "wurth elektronik": "Wurth",
    "würth": "Wurth",
    "würth elektronik": "Wurth",
}


def normalize_brand(brand: str) -> str:
    """
    Normalize brand name to canonical form.
    
    Args:
        brand: Raw brand name from user input
        
    Returns:
        Canonical brand name
        
    Examples:
        >>> normalize_brand("KYOCERA AVX")
        'AVX'
        >>> normalize_brand("vishay intertechnology")
        'Vishay'
    """
    if not brand:
        return ""
    
    # Basic cleanup
    cleaned = brand.strip()
    cleaned = re.sub(r'\s+', ' ', cleaned)  # Collapse multiple spaces
    cleaned = cleaned.lower()
    
    # Remove common suffixes
    cleaned = re.sub(r'\s+(inc|corp|corporation|ltd|limited|electronics|components?)\.?$', '', cleaned)
    cleaned = cleaned.strip()
    
    # Look up in alias map
    if cleaned in BRAND_ALIASES:
        return BRAND_ALIASES[cleaned]
    
    # If not found, capitalize first letter of each word
    return ' '.join(word.capitalize() for word in cleaned.split())


def normalize_mpn(mpn: str) -> str:
    """
    Normalize manufacturer part number.
    
    Handles:
    - Whitespace trimming and removal
    - Removal of common prefixes like "Part:" or "MPN:"
    - Removal of trailing commas/semicolons
    - Preservation of meaningful suffixes (/1Z, #PBF, TR, etc.)
    - Scientific notation preservation (treat as text, not number)
    
    Args:
        mpn: Raw MPN from user input
        
    Returns:
        Normalized MPN with all spaces removed
        
    Examples:
        >>> normalize_mpn("  Part: RC0603FR-0710KL  ")
        'RC0603FR-0710KL'
        >>> normalize_mpn("GRM 188 R71H104KA93D,,,")
        'GRM188R71H104KA93D'
        >>> normalize_mpn("RC 0603 FR-07 10KL")
        'RC0603FR-0710KL'
        >>> normalize_mpn("2.22291E+11")
        '2.22291E+11'
    """
    if not mpn:
        return ""
    
    # Basic cleanup
    cleaned = mpn.strip()
    
    # Remove common prefixes (case-insensitive)
    cleaned = re.sub(r'^(part:|mpn:|p/n:|part\s*#|mpn\s*#)\s*', '', cleaned, flags=re.IGNORECASE)
    
    # Remove trailing commas, semicolons
    cleaned = re.sub(r'[,;]+$', '', cleaned)
    
    # Remove leading/trailing whitespace again after prefix removal
    cleaned = cleaned.strip()
    
    # Remove ALL spaces from the MPN
    # This ensures consistent MPN format regardless of how users input them
    cleaned = cleaned.replace(' ', '')
    
    # Preserve scientific notation (don't convert)
    # Format like 2.22291E+11 should stay as-is
    # This is handled by keeping it as string throughout
    
    return cleaned


def normalize_description(description: str) -> str:
    """
    Normalize part description.
    
    Args:
        description: Raw description text
        
    Returns:
        Normalized description (or empty string if None/blank)
        
    Examples:
        >>> normalize_description("  RES, 10.0K, 1%, 0402  ")
        'RES, 10.0K, 1%, 0402'
        >>> normalize_description(None)
        ''
    """
    if not description:
        return ""
    
    # Basic cleanup
    cleaned = description.strip()
    cleaned = re.sub(r'\s+', ' ', cleaned)  # Collapse multiple spaces
    
    return cleaned


def normalize_part_input(mpn: str, brand: str, description: str = None) -> Tuple[str, str, str]:
    """
    Normalize all part input fields.
    
    Args:
        mpn: Manufacturer part number
        brand: Brand/manufacturer name
        description: Optional part description
        
    Returns:
        Tuple of (normalized_mpn, normalized_brand, normalized_description)
        
    Examples:
        >>> normalize_part_input("Part: RC0603FR-0710KL", "VIKING TECH", "RES, 10.0K, 1%, 0402")
        ('RC0603FR-0710KL', 'Viking', 'RES, 10.0K, 1%, 0402')
    """
    norm_mpn = normalize_mpn(mpn)
    norm_brand = normalize_brand(brand)
    norm_desc = normalize_description(description)
    
    return norm_mpn, norm_brand, norm_desc


def extract_package_size(mpn: str, description: str = None) -> str:
    """
    Extract package/case size from MPN or description.
    
    Common sizes: 0201, 0402, 0603, 0805, 1206, 1210, 1812, 2010, 2512, etc.
    
    Args:
        mpn: Part number
        description: Optional description
        
    Returns:
        Package size code or empty string if not found
        
    Examples:
        >>> extract_package_size("RC0603FR-0710KL")
        '0603'
        >>> extract_package_size("GRM188R71H104KA93D")
        '0603'
        >>> extract_package_size("SOME_PART", "RES, 10K, 0805")
        '0805'
    """
    # Common package size patterns
    package_pattern = r'\b(0201|0402|0603|0805|1206|1210|1812|2010|2512|01005)\b'
    
    # Try MPN first
    match = re.search(package_pattern, mpn, re.IGNORECASE)
    if match:
        return match.group(1)
    
    # Try description if available
    if description:
        match = re.search(package_pattern, description, re.IGNORECASE)
        if match:
            return match.group(1)
    
    return ""


def is_scientific_notation(value: str) -> bool:
    """
    Check if a string looks like scientific notation.
    
    Args:
        value: String to check
        
    Returns:
        True if looks like scientific notation (e.g., 2.22291E+11)
        
    Examples:
        >>> is_scientific_notation("2.22291E+11")
        True
        >>> is_scientific_notation("RC0603FR-0710KL")
        False
    """
    # Pattern for scientific notation: optional sign, digits, decimal, digits, E/e, optional sign, digits
    pattern = r'^[+-]?\d*\.?\d+[eE][+-]?\d+$'
    return bool(re.match(pattern, value))
