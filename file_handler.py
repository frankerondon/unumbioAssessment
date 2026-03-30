"""
File handler for saving HTML and downloading images.
Manages output directory and file I/O operations asynchronously.
"""

import os
import asyncio
from pathlib import Path
from typing import Optional
import aiohttp
from config import OUTPUT_DIR
from logger_setup import setup_logger
from validators import extract_filename_from_filing

logger = setup_logger(__name__)


def ensure_output_directory() -> bool:
    """
    Ensure output directory exists, create if necessary.
    
    Returns:
        True if directory exists or was created, False otherwise
    """
    try:
        output_path = Path(OUTPUT_DIR)
        output_path.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Output directory ensured: {output_path.absolute()}")
        return True
    except Exception as e:
        logger.error(f"Failed to create output directory: {e}")
        return False


async def save_html(filing_number: str, counter: int, html_content: str) -> bool:
    """
    Save trademark detail HTML to file.
    
    Args:
        filing_number: Filing number (e.g., KH/49633/12)
        counter: File counter (typically 1 for HTML)
        html_content: HTML content to save
    
    Returns:
        True if saved successfully, False otherwise
    """
    try:
        filename_base = extract_filename_from_filing(filing_number)
        if not filename_base:
            logger.error(f"Could not generate filename from filing: {filing_number}")
            return False
        
        filepath = Path(OUTPUT_DIR) / f"{filename_base}_{counter}.html"
        
        # Write asynchronously using loop with UTF-8 encoding
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None, 
            lambda: filepath.write_text(html_content, encoding="utf-8")
        )
        
        logger.info(f"Saved HTML: {filepath.name}")
        return True
    
    except Exception as e:
        logger.error(f"Failed to save HTML for {filing_number}: {e}")
        return False


async def download_image(
    filing_number: str,
    counter: int,
    image_url: str,
    session: aiohttp.ClientSession,
    cookies: dict
) -> bool:
    """
    Download trademark image from URL and save to file.
    
    Args:
        filing_number: Filing number (e.g., KH/49633/12)
        counter: File counter (typically 2 for JPG)
        image_url: Full URL to image
        session: aiohttp ClientSession with cookies
        cookies: Cookie dict to pass with request
    
    Returns:
        True if downloaded successfully, False if image unavailable (warning) or error
    """
    try:
        filename_base = extract_filename_from_filing(filing_number)
        if not filename_base:
            logger.error(f"Could not generate filename from filing: {filing_number}")
            return False
        
        filepath = Path(OUTPUT_DIR) / f"{filename_base}_{counter}.jpg"
        
        # Download image with cookies
        async with session.get(image_url, cookies=cookies, timeout=30) as response:
            if response.status == 404:
                logger.warning(f"Image not available for {filing_number}: 404 Not Found")
                return False
            
            if response.status == 403:
                logger.warning(f"Image not available for {filing_number}: 403 Forbidden (likely restricted access)")
                return False
            
            if response.status != 200:
                logger.warning(f"Image download failed for {filing_number}: HTTP {response.status}")
                return False
            
            # Read image content
            image_data = await response.read()
            
            if not image_data:
                logger.warning(f"Image empty for {filing_number}")
                return False
            
            # Write image asynchronously
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, filepath.write_bytes, image_data)
            
            logger.info(f"Saved image: {filepath.name}")
            return True
    
    except asyncio.TimeoutError:
        logger.warning(f"Image download timeout for {filing_number}")
        return False
    except Exception as e:
        logger.warning(f"Failed to download image for {filing_number}: {e}")
        return False
