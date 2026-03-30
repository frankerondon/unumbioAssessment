"""
Main orchestrator for Unumbio Trademark Scraper.
Coordinates session management, validation, scraping, and file I/O.
"""

import asyncio
import argparse
import sys
from typing import List, Optional
from pathlib import Path
import aiohttp
import ssl
from datetime import datetime
from playwright.async_api import async_playwright

from config import DEFAULT_FILING_NUMBERS
from logger_setup import setup_logger
from validators import validate_filing_format, filing_to_afnb
from session_manager import get_session_cookies
from trademark_scraper import TrademarkScraper
from file_handler import ensure_output_directory, save_html, download_image

logger = setup_logger(__name__)


async def process_trademark(
    filing_number: str,
    afnb: str,
    scraper: TrademarkScraper,
    session: aiohttp.ClientSession,
    cookies: dict
) -> dict:
    """
    Process a single trademark: scrape, download HTML and image.
    
    Args:
        filing_number: Original filing number (KH/49633/12)
        afnb: Converted afnb parameter (KHT201249633)
        scraper: TrademarkScraper instance with Playwright browser
        session: aiohttp ClientSession for image downloads
        cookies: Session cookies dict
    
    Returns:
        Result dictionary with status and metrics
    """
    result = {
        "filing_number": filing_number,
        "afnb": afnb,
        "success": False,
        "html_saved": False,
        "image_saved": False,
        "error": None
    }
    
    try:
        # Scrape trademark details (uses Playwright for rendering)
        scrape_result = await scraper.scrape_trademark(afnb)
        
        if not scrape_result["success"]:
            logger.error(f"✗ Trademark not found: {filing_number} ({scrape_result['error']})")
            result["error"] = scrape_result["error"]
            return result
        
        # Save HTML
        html_saved = await save_html(filing_number, 1, scrape_result["html"])
        result["html_saved"] = html_saved
        
        # Download and save image
        image_url = scrape_result["image_url"]
        image_saved = await download_image(filing_number, 2, image_url, session, cookies)
        result["image_saved"] = image_saved
        
        # Mark as success if HTML was saved (image is optional)
        result["success"] = html_saved
        
        if result["success"]:
            logger.info(f"✓ Successfully processed: {filing_number}")
        
        return result
    
    except Exception as e:
        logger.error(f"Error processing {filing_number}: {e}")
        result["error"] = str(e)
        return result


async def main(filing_numbers: Optional[List[str]] = None):
    """
    Main orchestrator function.
    
    Flow:
    1. Validate filing numbers
    2. Obtain session cookies via Playwright
    3. Create aiohttp session
    4. Scrape each trademark
    5. Report results
    
    Args:
        filing_numbers: List of filing numbers to process. If None, uses defaults.
    """
    start_time = datetime.now()
    
    logger.info("=" * 70)
    logger.info("Starting Unumbio Trademark Scraper v1.0")
    logger.info("=" * 70)
    
    # Use default filing numbers if not provided
    if not filing_numbers:
        filing_numbers = DEFAULT_FILING_NUMBERS
        logger.info(f"Using {len(filing_numbers)} default filing numbers")
    else:
        logger.info(f"Processing {len(filing_numbers)} provided filing numbers")
    
    # Ensure output directory exists
    if not ensure_output_directory():
        logger.error("Failed to create output directory. Aborting.")
        return
    
    # Validate filing numbers
    valid_filings = []
    invalid_count = 0
    
    logger.info("\n[1/4] Validating filing number formats...")
    for filing_num in filing_numbers:
        if validate_filing_format(filing_num):
            afnb = filing_to_afnb(filing_num)
            if afnb:
                valid_filings.append((filing_num, afnb))
            else:
                logger.error(f"Failed to convert {filing_num} to afnb")
                invalid_count += 1
        else:
            logger.error(f"Invalid format: {filing_num}")
            invalid_count += 1
    
    logger.info(f"Valid: {len(valid_filings)}, Invalid: {invalid_count}")
    
    if not valid_filings:
        logger.error("No valid filing numbers to process. Aborting.")
        return
    
    # Obtain session cookies
    logger.info("\n[2/4] Obtaining session cookies...")
    cookies = await get_session_cookies()
    
    if not cookies:
        logger.error("Failed to obtain session cookies. Aborting.")
        return
    
    # Create Playwright browser for scraping
    logger.info("\n[3/4] Starting trademark scraping...")
    
    results = []
    
    try:
        async with async_playwright() as p:
            # Launch a single browser instance to be shared for all scraping
            logger.debug("Launching Chromium browser...")
            browser = await p.chromium.launch(headless=True)
            
            # Create SSL context for image downloads
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            
            async with aiohttp.ClientSession(connector=connector) as session:
                # Create scraper with shared browser instance and session for HTTP requests
                scraper = TrademarkScraper(browser, cookies, session)
                
                # Process each trademark SEQUENTIALLY to avoid browser context conflicts
                results = []
                for filing_num, afnb in valid_filings:
                    result = await process_trademark(filing_num, afnb, scraper, session, cookies)
                    results.append(result)
            
            # Clean up browser
            await browser.close()
            logger.debug("Browser closed")
    
    except Exception as e:
        logger.error(f"Error during scraping: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Report results
    logger.info("\n[4/4] Processing complete. Results summary:")
    logger.info("=" * 70)
    
    success_count = sum(1 for r in results if r["success"])
    html_count = sum(1 for r in results if r["html_saved"])
    image_count = sum(1 for r in results if r["image_saved"])
    failed_count = len(results) - success_count
    
    for result in results:
        if result["success"]:
            status = "✓ SUCCESS"
            details = "HTML + Image"
            if not result["image_saved"]:
                details = "HTML only (image unavailable)"
        else:
            status = "✗ FAILED"
            details = result["error"] or "Unknown error"
        
        logger.info(f"{status:12} | {result['filing_number']:15} | {details}")
    
    logger.info("=" * 70)
    logger.info(f"\nSummary:")
    logger.info(f"  Total processed:     {len(results)}")
    logger.info(f"  Successful:          {success_count}")
    logger.info(f"  Failed:              {failed_count}")
    logger.info(f"  HTML files saved:    {html_count}")
    logger.info(f"  Images saved:        {image_count}")
    
    end_time = datetime.now()
    elapsed = (end_time - start_time).total_seconds()
    logger.info(f"  Time elapsed:        {elapsed:.2f} seconds")
    
    logger.info("\nOutput directory: output/")
    logger.info("=" * 70)


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Unumbio Trademark Scraper - Extract trademark details from Cambodia IP office",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                          # Use default filing numbers
  python main.py -f filing_list.txt       # Read filing numbers from file
  python main.py --filing "KH/49633/12"   # Process single filing number
        """
    )
    
    parser.add_argument(
        "-f", "--filing-file",
        type=str,
        help="Path to file with filing numbers (one per line)"
    )
    
    parser.add_argument(
        "--filing",
        type=str,
        help="Single filing number to process"
    )
    
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_arguments()
    
    filing_numbers = None
    
    # Handle filing number input
    if args.filing:
        filing_numbers = [args.filing]
    elif args.filing_file:
        try:
            filepath = Path(args.filing_file)
            if not filepath.exists():
                logger.error(f"File not found: {args.filing_file}")
                sys.exit(1)
            
            with open(filepath, "r") as f:
                filing_numbers = [line.strip() for line in f if line.strip()]
            
            if not filing_numbers:
                logger.error(f"No filing numbers found in {args.filing_file}")
                sys.exit(1)
        
        except Exception as e:
            logger.error(f"Error reading file: {e}")
            sys.exit(1)
    
    # Run main
    try:
        asyncio.run(main(filing_numbers))
    except KeyboardInterrupt:
        logger.info("\n\nInterrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
