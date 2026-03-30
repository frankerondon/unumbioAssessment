"""
Session manager for obtaining cookies via Playwright headless browser.
Handles initial bootstrap of session with cookies from target website.
"""

import asyncio
from typing import Optional, Dict
from playwright.async_api import async_playwright, BrowserContext, Page
from config import BASE_URL, PLAYWRIGHT_TIMEOUT, MAX_RETRIES_PLAYWRIGHT, IMPORTANT_COOKIES
from logger_setup import setup_logger

logger = setup_logger(__name__)


async def get_session_cookies() -> Optional[Dict[str, str]]:
    """
    Obtain session cookies by loading the base URL in Playwright headless browser.
    
    This function:
    1. Launches Chromium in headless mode
    2. Navigates to the base URL
    3. Waits for network idle state
    4. Extracts session cookies (i18n_redirected, laravel_session, XSRF-TOKEN)
    5. Closes browser
    
    Returns:
        Dictionary of cookies {cookie_name: cookie_value} if successful, None if failed
    """
    
    async def _fetch_cookies_attempt() -> Optional[Dict[str, str]]:
        """Single attempt to fetch cookies."""
        async with async_playwright() as p:
            browser = None
            try:
                # Launch browser in headless mode to minimize resource usage
                logger.debug("Launching Chromium browser (headless)...")
                browser = await p.chromium.launch(headless=True)
                
                # Create context with standard user agent
                context: BrowserContext = await browser.new_context(
                    viewport={"width": 1920, "height": 1080},
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
                )
                
                page: Page = await context.new_page()
                
                logger.info(f"Navigating to: {BASE_URL}")
                
                # Navigate and wait for network idle
                try:
                    await page.goto(BASE_URL, wait_until="networkidle", timeout=PLAYWRIGHT_TIMEOUT)
                except asyncio.TimeoutError:
                    logger.warning(f"Page load timeout after {PLAYWRIGHT_TIMEOUT}ms")
                    await context.close()
                    return None
                
                # Wait for initial content to render
                await asyncio.sleep(2)
                
                # Extract all cookies from browser context
                all_cookies = await context.cookies()
                
                if not all_cookies:
                    logger.warning("No cookies found in browser context")
                    await context.close()
                    return None
                
                # Extract important cookies
                cookies_dict = {cookie["name"]: cookie["value"] for cookie in all_cookies}
                
                # Log captured cookies (with redacted values for security)
                for cookie_name in IMPORTANT_COOKIES:
                    if cookie_name in cookies_dict:
                        logger.debug(f"Captured cookie: {cookie_name}=***")
                
                await context.close()
                logger.info(f"Successfully obtained {len(cookies_dict)} cookies from session")
                
                return cookies_dict
            
            except Exception as e:
                logger.error(f"Error during cookie fetch: {e}")
                return None
            
            finally:
                if browser:
                    await browser.close()
    
    # Retry logic: attempt up to MAX_RETRIES_PLAYWRIGHT times
    for attempt in range(1, MAX_RETRIES_PLAYWRIGHT + 1):
        logger.info(f"Cookie fetch attempt {attempt}/{MAX_RETRIES_PLAYWRIGHT}")
        
        cookies = await _fetch_cookies_attempt()
        
        if cookies:
            logger.info("✓ Session cookies obtained successfully")
            return cookies
        
        if attempt < MAX_RETRIES_PLAYWRIGHT:
            wait_time = 3 * attempt  # 3s, 6s, 9s
            logger.warning(f"Cookie fetch failed, waiting {wait_time}s before retry...")
            await asyncio.sleep(wait_time)
    
    logger.error(f"Failed to obtain cookies after {MAX_RETRIES_PLAYWRIGHT} attempts")
    return None
