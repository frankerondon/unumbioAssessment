"""
Trademark scraper using HTTP-first strategy with Playwright fallback.
Implements multi-method validation for robust trademark detection.
"""

from typing import Optional, Dict, Tuple
import asyncio
from playwright.async_api import Browser
from bs4 import BeautifulSoup
import aiohttp
from config import TRADEMARK_DETAIL_BASE_URL, TRADEMARK_IMAGE_BASE_URL, DEFAULT_HEADERS, HTTP_TIMEOUT
from logger_setup import setup_logger

logger = setup_logger(__name__)


class TrademarkScraper:
    """Scraper for trademark details using HTTP-first approach with Playwright fallback."""
    
    # Content indicators that signal a valid trademark page
    CONTENT_INDICATORS = [
        "Filing Number",
        "Registration Number", 
        "Kind of mark",
        "Type of mark",
        "Nice classification",
        "Priority claim"
    ]
    
    def __init__(
        self, 
        browser: Optional[Browser] = None, 
        cookies: Optional[Dict[str, str]] = None,
        session: Optional[aiohttp.ClientSession] = None
    ):
        """
        Initialize scraper.
        
        Args:
            browser: Playwright Browser instance (fallback for JS rendering)
            cookies: Session cookies dictionary for requests
            session: aiohttp ClientSession for HTTP requests
        """
        self.browser = browser
        self.cookies = cookies or {}
        self.session = session
    
    async def _fetch_trademark_page_http(self, url: str) -> Optional[str]:
        """
        Fetch trademark detail page using HTTP (fastest approach).
        
        Args:
            url: Full trademark detail URL
        
        Returns:
            HTML content if successful, None if failed
        """
        if not self.session:
            logger.debug("No session available for HTTP fetch")
            return None
        
        try:
            logger.debug(f"HTTP fetch for: {url}")
            
            async with self.session.get(
                url,
                headers=DEFAULT_HEADERS,
                timeout=aiohttp.ClientTimeout(total=HTTP_TIMEOUT),
                ssl=False
            ) as response:
                if response.status == 200:
                    html = await response.text(errors='replace')
                    logger.debug(f"HTTP fetch successful: {url}")
                    return html
                else:
                    logger.warning(f"HTTP fetch failed with status {response.status}: {url}")
                    return None
        
        except asyncio.TimeoutError:
            logger.warning(f"HTTP fetch timeout: {url}")
            return None
        except Exception as e:
            logger.warning(f"HTTP fetch error for {url}: {e}")
            return None
    
    async def _fetch_trademark_page_playwright(self, url: str) -> Optional[str]:
        """
        Fetch trademark detail page using Playwright (fallback when HTTP doesn't work).
        Reuses existing browser instance to avoid conflicts.
        
        Args:
            url: Full trademark detail URL
        
        Returns:
            Rendered HTML content if successful, None if failed
        """
        page = None
        context = None
        try:
            if not self.browser:
                logger.debug("Browser not initialized for Playwright fallback")
                return None
            
            # Create fresh context for each request
            context = await self.browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
            )
            
            # Add cookies to context
            if self.cookies:
                cookie_list = [
                    {"name": key, "value": value, "url": url}
                    for key, value in self.cookies.items()
                ]
                await context.add_cookies(cookie_list)
            
            page = await context.new_page()
            
            logger.debug(f"Playwright fallback for: {url}")
            
            # Navigate with timeout and explicit wait for page to stabilize
            try:
                await page.goto(url, wait_until="networkidle", timeout=HTTP_TIMEOUT * 1000)
            except asyncio.TimeoutError:
                logger.warning(f"Playwright page load timeout: {url}")
                return None
            
            # Wait for dynamic content to render - extended wait for SPA content
            await asyncio.sleep(2.5)
            
            # Explicitly wait for wrap div if it exists
            try:
                await page.wait_for_selector("div.wrap", timeout=5000)
                logger.debug("wrap div appeared after wait")
            except:
                # wrap div may not exist, but continue anyway
                logger.debug("wrap div did not appear - might not exist for this trademark")
            
            # Get rendered HTML
            html = await page.content()
            
            logger.debug(f"Playwright fetch successful: {url} (HTML size: {len(html)} bytes)")
            return html
        
        except Exception as e:
            logger.warning(f"Playwright error for {url}: {e}")
            return None
        
        finally:
            # Clean up page and context for this request
            if page:
                try:
                    await page.close()
                except:
                    pass
            if context:
                try:
                    await context.close()
                except:
                    pass
    
    
    def _check_trademark_exists(self, html: str) -> Tuple[bool, str]:
        """
        Multi-method validation to check if trademark exists in HTML.
        Uses three validation approaches with fallback chain.
        
        Args:
            html: HTML content from page
        
        Returns:
            Tuple of (bool: exists, str: method used)
        """
        if not html:
            return False, "empty"
        
        soup = BeautifulSoup(html, "html.parser")
        
        # Method 1: Check for "wrap" div (most reliable indicator)
        wrap_div = soup.find("div", class_="wrap")
        if wrap_div:
            logger.debug("Trademark validation: Method 1 (wrap div) - SUCCESS")
            return True, "wrap_div"
        
        # Method 2: Check for specific trademark content sections
        # Look for div containing trademark detail info
        detail_sections = soup.find_all("div", class_=["detail-content", "trademark-detail", "main-content"])
        if detail_sections:
            logger.debug(f"Trademark validation: Method 2 (detail sections) - SUCCESS ({len(detail_sections)} sections found)")
            return True, "detail_sections"
        
        # Method 3: Check for content indicators in full page text
        html_text = html.lower()
        found_indicators = []
        for indicator in self.CONTENT_INDICATORS:
            if indicator.lower() in html_text:
                found_indicators.append(indicator)
        
        if len(found_indicators) >= 2:  # At least 2 indicators needed
            logger.debug(f"Trademark validation: Method 3 (content indicators) - SUCCESS ({len(found_indicators)} indicators: {found_indicators})")
            return True, f"content_indicators({len(found_indicators)})"
        elif len(found_indicators) >= 1:
            logger.debug(f"Trademark validation: Method 3 partial (1 indicator: {found_indicators[0]})")
        
        # Method 4: Check for trademark data tables/rows
        table_rows = soup.find_all(["tr", "table"], class_=["trademark-row", "info-row", "details-row"])
        if table_rows:
            logger.debug(f"Trademark validation: Method 4 (data tables) - SUCCESS ({len(table_rows)} rows found)")
            return True, "data_tables"
        
        # Method 5: Check for h1/h2 headers with common trademark patterns
        headers = soup.find_all(["h1", "h2", "h3"])
        trademark_headers = [h for h in headers if any(word in h.get_text().lower() for word in ["mark", "trademark", "filing", "khт"])]
        if trademark_headers:
            logger.debug(f"Trademark validation: Method 5 (headers) - SUCCESS ({len(trademark_headers)} headers found)")
            return True, "trademark_headers"
        
        logger.debug(f"Trademark validation: All methods FAILED. Found indicators: {found_indicators}")
        return False, "none"
    
    def _extract_image_url(self, afnb: str) -> str:
        """
        Generate image URL for trademark.
        
        Args:
            afnb: Trademark ID in afnb format (e.g., KHT201249633)
        
        Returns:
            Full image URL
        """
        return f"{TRADEMARK_IMAGE_BASE_URL}/{afnb}?type=ts_logo_detail_screen"
    
    async def scrape_trademark(self, afnb: str) -> Dict:
        """
        Scrape trademark details using Playwright with robust multi-method validation.
        
        Args:
            afnb: Trademark ID in afnb format (e.g., KHT201249633)
        
        Returns:
            Dictionary with:
            - success: bool (True if trademark found)
            - html: str (HTML content if found)
            - image_url: str (URL to trademark image)
            - error: str (error message if failed)
            - method: str (HTTP or Playwright)
        """
        logger.debug(f"Scraping trademark: {afnb}")
        
        # Construct detail page URL
        detail_url = f"{TRADEMARK_DETAIL_BASE_URL}?afnb={afnb}&mdftyp=biblio"
        
        try:
            html = None
            method = None
            
            # Use Playwright for rendering (required for JavaScript content)
            logger.debug(f"[Playwright] Fetching {afnb}...")
            html = await self._fetch_trademark_page_playwright(detail_url)
            
            if html:
                method = "Playwright"
                logger.debug(f"[Playwright] Successfully fetched {afnb}")
            else:
                logger.warning(f"Failed to fetch page for {afnb} via Playwright")
                return {
                    "success": False,
                    "html": None,
                    "image_url": None,
                    "error": "Failed to fetch page",
                    "method": None
                }
            
            # Validate trademark existence using multi-method approach
            trademark_exists, validation_method = self._check_trademark_exists(html)
            
            if not trademark_exists:
                # Save debug HTML for analysis
                try:
                    debug_file = f"debug_failed_{afnb}.html"
                    with open(debug_file, "w", encoding="utf-8") as f:
                        f.write(html)
                    logger.debug(f"Saved debug HTML to {debug_file}")
                except Exception as e:
                    logger.debug(f"Failed to save debug HTML: {e}")
                
                logger.warning(f"Trademark not found in database: {afnb} (validation: {validation_method})")
                logger.debug(f"HTML size: {len(html) if html else 0} bytes")
                
                return {
                    "success": False,
                    "html": None,
                    "image_url": None,
                    "error": "Trademark not found in database",
                    "method": method
                }
            
            # Extract image URL
            image_url = self._extract_image_url(afnb)
            
            logger.info(f"✓ Trademark found: {afnb} (validated via {validation_method})")
            return {
                "success": True,
                "html": html,
                "image_url": image_url,
                "error": None,
                "method": method
            }
        
        except Exception as e:
            logger.error(f"Error scraping {afnb}: {e}")
            return {
                "success": False,
                "html": None,
                "image_url": None,
                "error": str(e),
                "method": None
            }
