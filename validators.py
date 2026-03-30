"""
Validators for filing numbers and URL parameter conversion.
Handles validation of filing number format and conversion to afnb parameter.
"""

import re
from typing import Optional
from config import FILING_PATTERN
from logger_setup import setup_logger

logger = setup_logger(__name__)


def validate_filing_format(filing_number: str) -> bool:
    """
    Validate filing number format:
    - KH/XXXXX/YY (5 digits + 2-digit year)
    - KH/XXXXXX/YY (6 digits + 2-digit year)
    - KH/XXXXXXX/M (7 digits + M suffix)
    
    Args:
        filing_number: Filing number in format KH/XXXXX/YY, KH/XXXXXX/YY, or KH/XXXXXXX/M
    
    Returns:
        True if format is valid, False otherwise
    """
    if not filing_number or not isinstance(filing_number, str):
        logger.warning(f"Invalid filing number type: {type(filing_number)}")
        return False
    
    filing_number = filing_number.strip()
    
    if not re.match(FILING_PATTERN, filing_number):
        logger.warning(f"Filing number format invalid: '{filing_number}'. Expected formats: KH/XXXXX/YY, KH/XXXXXX/YY, or KH/XXXXXXX/M")
        return False
    
    return True


def filing_to_afnb(filing_number: str) -> Optional[str]:
    """
    Convert filing number to afnb parameter format.
    
    Supported conversions:
    - KH/49633/12 -> KHT201249633 (5 digits + year)
    - KH/496330/12 -> KHT2012496330 (6 digits + year)
    - KH/1894763/M -> KHM01894763 (7 digits + M)
    
    Logic:
    - Extract: KH (country code), trademark_id (5-7 digits), suffix (YY or M)
    - If suffix is YY (year): Convert YY to YYYY (12 -> 2012, assume 20XX)
    - If suffix is M: Use M0 prefix
    - Format: KHT + YYYY + ID or KHM0 + ID
    
    Args:
        filing_number: Filing number in format KH/XXXXX/YY, KH/XXXXXX/YY, or KH/XXXXXXX/M
    
    Returns:
        afnb parameter string (KHTYYYYxxxxx, KHTYYYYxxxxxx, or KHM0xxxxxxx) if valid, None otherwise
    """
    if not validate_filing_format(filing_number):
        return None
    
    try:
        # Parse filing number: KH/49633/12, KH/496330/12, or KH/1894763/M
        parts = filing_number.split("/")
        country_code = parts[0]  # KH
        trademark_id = parts[1]  # 49633, 496330, or 1894763
        suffix = parts[2]         # 12, 19, or M
        
        # Handle two different formats
        if suffix == "M":
            # Format 3: KH/XXXXXXX/M -> KHM0XXXXXXX
            afnb = f"{country_code}M0{trademark_id}"
            logger.debug(f"Converted filing '{filing_number}' to afnb (M format): '{afnb}'")
        else:
            # Format 1 & 2: KH/XXXXX/YY or KH/XXXXXX/YY -> KHT20YYXXXXX
            year_int = int(suffix)
            full_year = 2000 + year_int  # Assume 20XX format
            afnb = f"{country_code}T{full_year}{trademark_id}"
            logger.debug(f"Converted filing '{filing_number}' to afnb (year format): '{afnb}'")
        
        return afnb
    
    except (IndexError, ValueError) as e:
        logger.error(f"Error converting filing number '{filing_number}': {e}")
        return None


def extract_filename_from_filing(filing_number: str) -> Optional[str]:
    """
    Extract filename base from filing number.
    
    Example: KH/49633/12 -> KH4963312
    
    Args:
        filing_number: Filing number in format KH/XXXXX/YY
    
    Returns:
        Filename base string (KHxxxxx YY) without separators, None if invalid
    """
    if not validate_filing_format(filing_number):
        return None
    
    try:
        # Remove slashes: KH/49633/12 -> KH4963312
        filename = filing_number.replace("/", "")
        logger.debug(f"Extracted filename from filing '{filing_number}': '{filename}'")
        return filename
    
    except Exception as e:
        logger.error(f"Error extracting filename from '{filing_number}': {e}")
        return None
