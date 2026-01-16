"""
Fixed BrowserManager - Production ready solution that bypasses Cloudflare.
"""
import logging
import random
import pickle
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from config.settings import (
    BROWSER_HEADLESS,
    BROWSER_TIMEOUT,
    PAGE_LOAD_TIMEOUT,
    PROXY_LIST,
    PROXY_ROTATION_ENABLED,
    PROXY_AUTH_USERNAME,
    PROXY_AUTH_PASSWORD,
)

logger = logging.getLogger(__name__)


class BrowserManagerFixed:
    """Production-ready BrowserManager that bypasses Cloudflare detection."""

    def __init__(self):
        self.driver = None
        self.current_proxy_index = 0

    def _get_next_proxy(self) -> str:
        """Get next proxy from rotation list."""
        if not PROXY_ROTATION_ENABLED or not PROXY_LIST:
            return None
        
        valid_proxies = [p.strip() for p in PROXY_LIST if p.strip()]
        if not valid_proxies:
            return None
        
        proxy = valid_proxies[self.current_proxy_index % len(valid_proxies)]
        self.current_proxy_index += 1
        
        if not proxy.startswith("http://") and not proxy.startswith("https://"):
            proxy = f"http://{proxy}"
        
        if PROXY_AUTH_USERNAME and PROXY_AUTH_PASSWORD:
            if "@" not in proxy:
                proxy_url = proxy.replace("http://", "").replace("https://", "")
                proxy = f"http://{PROXY_AUTH_USERNAME}:{PROXY_AUTH_PASSWORD}@{proxy_url}"
        
        logger.info(f"Using proxy: {proxy.split('@')[-1] if '@' in proxy else proxy}")
        return proxy

    def _get_minimal_stealth_options(self, proxy: str = None) -> Options:
        """Get Chrome options with minimal but effective stealth."""
        options = Options()
        
        # Add proxy if provided
        if proxy:
            options.add_argument(f"--proxy-server={proxy}")
        
        # Minimal stealth arguments - LESS IS MORE
        stealth_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-web-security",
            "--disable-features=VizDisplayCompositor",
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ]
        
        for arg in stealth_args:
            options.add_argument(arg)
        
        # Random viewport
        viewports = [(1920, 1080), (1366, 768), (1536, 864), (1440, 900)]
        viewport = random.choice(viewports)
        options.add_argument(f"--window-size={viewport[0]},{viewport[1]}")
        
        return options

    def start(self):
        """Start browser with minimal stealth approach."""
        try:
            logger.info("Starting browser with minimal stealth configuration...")
            
            # Get proxy if enabled
            proxy = self._get_next_proxy()
            options = self._get_minimal_stealth_options(proxy)
            
            # Use regular Chrome driver (NOT undetected-chromedriver)
            self.driver = webdriver.Chrome(options=options)
            
            # Set timeouts
            self.driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT / 1000)
            self.driver.implicitly_wait(10)
            
            # Simple stealth injection
            self._inject_minimal_stealth()
            
            # Set window size
            viewports = [(1920, 1080), (1366, 768), (1536, 864), (1440, 900)]
            viewport = random.choice(viewports)
            self.driver.set_window_size(viewport[0], viewport[1])
            
            # Load saved cookies if available
            self.load_cookies()
            
            logger.info("Browser started successfully with minimal stealth mode")
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise

    def _inject_minimal_stealth(self):
        """Inject minimal stealth JavaScript."""
        stealth_js = """
        // Remove webdriver property
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        
        // Add basic chrome object
        window.chrome = {
            runtime: {}
        };
        """
        
        try:
            self.driver.execute_script(stealth_js)
            logger.debug("Minimal stealth JavaScript injected")
        except Exception as e:
            logger.warning(f"Failed to inject stealth JavaScript: {e}")

    def get_driver(self):
        """Get the WebDriver instance."""
        return self.driver

    def save_cookies(self, filepath=None):
        """Save cookies to file."""
        if filepath is None:
            filepath = Path(__file__).parent.parent / "browser_data" / "cookies.pkl"
        
        try:
            if self.driver:
                cookies = self.driver.get_cookies()
                filepath.parent.mkdir(parents=True, exist_ok=True)
                with open(filepath, 'wb') as f:
                    pickle.dump(cookies, f)
                logger.info(f"Saved {len(cookies)} cookies to {filepath}")
        except Exception as e:
            logger.debug(f"Error saving cookies: {e}")

    def load_cookies(self, filepath=None):
        """Load cookies from file."""
        if filepath is None:
            filepath = Path(__file__).parent.parent / "browser_data" / "cookies.pkl"
        
        try:
            if Path(filepath).exists():
                with open(filepath, 'rb') as f:
                    cookies = pickle.load(f)
                if cookies and self.driver:
                    try:
                        self.driver.get("https://www.upwork.com")
                        time.sleep(2)
                        for cookie in cookies:
                            try:
                                if 'expiry' in cookie:
                                    del cookie['expiry']
                                self.driver.add_cookie(cookie)
                            except Exception as e:
                                logger.debug(f"Error adding cookie: {e}")
                        logger.info(f"Loaded {len(cookies)} cookies from {filepath}")
                        return True
                    except Exception as e:
                        logger.debug(f"Error loading cookies: {e}")
        except Exception as e:
            logger.debug(f"Error loading cookies from file: {e}")
        return False

    def close(self):
        """Close the browser."""
        try:
            if self.driver:
                self.save_cookies()
                self.driver.quit()
            logger.info("Browser closed successfully")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
