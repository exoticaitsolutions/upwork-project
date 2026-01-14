"""
Configuration settings for Upwork job scraper.
"""
import os
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# Data directories
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = DATA_DIR / "output"
KEYWORDS_FILE = DATA_DIR / "keywords.xlsx"
OUTPUT_FILE = OUTPUT_DIR / "upwork_jobs.xlsx"

# Browser settings
BROWSER_HEADLESS = os.getenv("BROWSER_HEADLESS", "false").lower() == "true"  # Default: visible browser (set to "true" for headless)
BROWSER_TIMEOUT = 30000  # 30 seconds in milliseconds
PAGE_LOAD_TIMEOUT = 30000

# Upwork search settings
BASE_URL = "https://www.upwork.com/nx/search/jobs/"
MIN_HOURLY_RATE = 15
JOBS_PER_PAGE = 20
SORT_BY = "recency"  # Newest jobs first
JOB_TYPE = "hourly"  # Hourly jobs only

# Scraping settings
WAIT_AFTER_LOAD = 2  # Seconds to wait after page load
MAX_RETRIES = 3
RETRY_DELAY = 2  # Seconds between retries
CLOUDFLARE_MAX_WAIT = 60  # Maximum seconds to wait for Cloudflare challenge
INTERACTIVE_MODE = os.getenv("INTERACTIVE_MODE", "true").lower() == "true"  # Wait for manual Cloudflare solve (default: true)

# Proxy settings (optional - for proxy rotation)
# Format: "http://username:password@proxy:port" or "http://proxy:port"
# For multiple proxies, use comma-separated list: "proxy1:port,proxy2:port"
PROXY_LIST = os.getenv("PROXY_LIST", "").split(",") if os.getenv("PROXY_LIST") else []
PROXY_ROTATION_ENABLED = os.getenv("PROXY_ROTATION_ENABLED", "false").lower() == "true"
PROXY_AUTH_USERNAME = os.getenv("PROXY_AUTH_USERNAME", "")
PROXY_AUTH_PASSWORD = os.getenv("PROXY_AUTH_PASSWORD", "")

# Logging settings
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "upwork_scraper.log"
LOG_LEVEL = "INFO"

# Ensure directories exist
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)
