"""
Configuration file for Unumbio Trademark Scraper
Contains URLs, constants, timeouts, and default filing numbers.
"""

# Base URLs
BASE_URL = "https://digitalip.cambodiaip.gov.kh/en/trademark-search"
TRADEMARK_DETAIL_BASE_URL = "https://digitalip.cambodiaip.gov.kh/en/trademark-search/trademark-detail"
TRADEMARK_IMAGE_BASE_URL = "https://digitalip.cambodiaip.gov.kh/trademark-detail-logo"

# Timeouts and retries
PLAYWRIGHT_TIMEOUT = 60000  # 60 seconds in milliseconds
HTTP_TIMEOUT = 30  # 30 seconds for aiohttp
MAX_RETRIES_HTTP = 3
MAX_RETRIES_PLAYWRIGHT = 3
RETRY_BACKOFF_FACTOR = 2  # exponential backoff: 2, 4, 8 seconds

# Default filing numbers for testing
# Format: KH/XXXXX/YY, KH/XXXXXX/YY (5 or 6 digits + 2-digit year), or KH/XXXXXXX/M (7 digits + M)
# Note: Only valid filing numbers should be included (verified to exist in database)
DEFAULT_FILING_NUMBERS = [
    "KH/59286/14",   # Eesatto - DIAMOND POINT Sdn Bhd - ✓ VERIFIED VALID
    "KH/83498/19",   # FORCE - TIFORCE INTERNATIONAL CO., LTD. - ✓ VERIFIED VALID
    "KH/49633/12",   # MINGFAI - Ming Fai International Co., Ltd. - ✓ VERIFIED VALID
    "KH/122318/26",
    "KH/121041/26",
    "KH/120853/25",
    "KH/1893540/M",
    "KH/1819638/M",
    "KH/1909016/M"
]

# HTTP Headers
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

# Output directory
OUTPUT_DIR = "output"

# Logging
LOG_LEVEL = "INFO"
LOG_FORMAT = "[%(asctime)s] [%(levelname)-8s] [%(name)s] %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Filing number validation patterns
# Supports three formats:
#   1. KH/XXXXX/YY   (5 digits + 2-digit year) -> KHT20YYXXXXX
#   2. KH/XXXXXX/YY  (6 digits + 2-digit year) -> KHT20YYYYXXXXXX
#   3. KH/XXXXXXX/M  (7 digits + M suffix)    -> KHM0XXXXXXX
FILING_PATTERN = r"^KH/\d{5,7}/(M|\d{2})$"

# Important cookies to capture from Playwright session
IMPORTANT_COOKIES = ["i18n_redirected", "laravel_session", "XSRF-TOKEN"]
