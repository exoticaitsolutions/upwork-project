"""
Browser management module using Selenium with undetected-chromedriver for anti-detection.
"""
import logging
import random
import pickle
import time
from pathlib import Path
import undetected_chromedriver as uc
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from src.diagnostic import run_diagnostic_and_log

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


class BrowserManager:
    """Manages Selenium WebDriver instances with maximum stealth capabilities."""

    def __init__(self):
        self.driver = None
        self.current_proxy_index = 0

    def _get_next_proxy(self) -> str:
        """
        Get next proxy from rotation list.
        
        Returns:
            Proxy string in format "http://proxy:port" or None if no proxies
        """
        if not PROXY_ROTATION_ENABLED or not PROXY_LIST:
            return None
        
        # Filter out empty strings
        valid_proxies = [p.strip() for p in PROXY_LIST if p.strip()]
        if not valid_proxies:
            return None
        
        # Rotate to next proxy
        proxy = valid_proxies[self.current_proxy_index % len(valid_proxies)]
        self.current_proxy_index += 1
        
        # Format proxy string
        if not proxy.startswith("http://") and not proxy.startswith("https://"):
            proxy = f"http://{proxy}"
        
        # Add authentication if provided
        if PROXY_AUTH_USERNAME and PROXY_AUTH_PASSWORD:
            # Extract host and port from proxy
            if "@" not in proxy:  # Only add auth if not already present
                proxy_url = proxy.replace("http://", "").replace("https://", "")
                proxy = f"http://{PROXY_AUTH_USERNAME}:{PROXY_AUTH_PASSWORD}@{proxy_url}"
        
        logger.info(f"Using proxy: {proxy.split('@')[-1] if '@' in proxy else proxy}")  # Don't log credentials
        return proxy

    def _get_stealth_options(self, proxy: str = None) -> Options:
        """Get Chrome options with maximum stealth settings."""
        options = Options()
        
        # Add proxy if provided
        if proxy:
            options.add_argument(f"--proxy-server={proxy}")
            logger.debug(f"Proxy configured: {proxy.split('@')[-1] if '@' in proxy else proxy}")
        
        # Anti-detection arguments (undetected-chromedriver handles excludeSwitches internally)
        stealth_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-sandbox",
            "--disable-setuid-sandbox",
            "--disable-infobars",
            "--disable-web-security",
            "--disable-features=IsolateOrigins,site-per-process",
            "--disable-site-isolation-trials",
            "--disable-background-timer-throttling",
            "--disable-backgrounding-occluded-windows",
            "--disable-renderer-backgrounding",
            "--disable-features=TranslateUI",
            "--disable-ipc-flooding-protection",
            "--force-color-profile=srgb",
            "--mute-audio",
            "--no-first-run",
            "--safebrowsing-disable-auto-update",
            "--password-store=basic",
            "--use-mock-keychain",
            "--disable-extensions",
            "--disable-plugins-discovery",
            "--disable-default-apps",
            "--disable-component-extensions-with-background-pages",
            "--disable-background-networking",
            "--disable-sync",
            "--metrics-recording-only",
            "--no-report-upload",
            "--disable-domain-reliability",
            "--disable-webrtc",  # CRITICAL: Prevent WebRTC IP leaks
            "--disable-webrtc-multiple-routes",
            "--disable-webrtc-hw-decoding",
            "--disable-webrtc-hw-encoding",
        ]
        
        for arg in stealth_args:
            options.add_argument(arg)
        
        # Random viewport to avoid fingerprinting
        viewports = [
            (1920, 1080),
            (1366, 768),
            (1536, 864),
            (1440, 900),
        ]
        viewport = random.choice(viewports)
        options.add_argument(f"--window-size={viewport[0]},{viewport[1]}")
        
        # User agent rotation
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ]
        user_agent = random.choice(user_agents)
        options.add_argument(f"--user-agent={user_agent}")
        
        # Preferences to make browser look more real
        prefs = {
            "credentials_enable_service": False,
            "profile.password_manager_enabled": False,
            "profile.default_content_setting_values.notifications": 2,
            "profile.managed_default_content_settings.images": 1,
        }
        options.add_experimental_option("prefs", prefs)
        
        return options

    def start(self):
        """Start the browser with maximum stealth capabilities and persistent session."""
        try:
            logger.info("Starting Selenium WebDriver with undetected-chromedriver...")
            
            # Get proxy for this session (if rotation enabled)
            proxy = self._get_next_proxy()
            
            options = self._get_stealth_options(proxy=proxy)
            
            # CRITICAL: Persistent user data directory for cookie/session persistence
            # This allows the browser to remember you've solved Cloudflare before
            user_data_dir = Path(__file__).parent.parent / "browser_data"
            user_data_dir.mkdir(exist_ok=True)
            
            options.add_argument(f"--user-data-dir={user_data_dir.absolute()}")
            
            # Use undetected-chromedriver for maximum stealth
            # Note: undetected-chromedriver handles excludeSwitches internally
            self.driver = uc.Chrome(
                options=options,
                headless=BROWSER_HEADLESS,
                version_main=None,  # Auto-detect Chrome version
                use_subprocess=True,
                user_data_dir=str(user_data_dir.absolute()),
            )
            
            # Set timeouts
            self.driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT / 1000)  # Convert to seconds
            self.driver.implicitly_wait(10)
            
            # CRITICAL: Wait a bit for browser to fully initialize
            time.sleep(2)
            
            # Inject comprehensive stealth JavaScript
            self._inject_stealth_js()
            
            # Set window size
            viewports = [
                (1920, 1080),
                (1366, 768),
                (1536, 864),
                (1440, 900),
            ]
            viewport = random.choice(viewports)
            self.driver.set_window_size(viewport[0], viewport[1])
            
            # CRITICAL: Warm-up period to establish legitimacy
            self._warm_up_browser()
            
            # Try to load saved cookies
            self.load_cookies()
            
            logger.info("Browser started successfully with maximum stealth mode and persistent session")
        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            raise

    def _inject_stealth_js(self):
        """Inject comprehensive JavaScript to hide automation fingerprints."""
        stealth_js = """
        // CRITICAL: Remove webdriver property completely
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined,
            configurable: true
        });
        
        // Delete from prototype chain
        delete navigator.__proto__.webdriver;
        delete Object.getPrototypeOf(navigator).webdriver;
        
        // Override plugins with realistic plugin array
        Object.defineProperty(navigator, 'plugins', {
            get: () => {
                const plugins = Array.from(navigator.plugins);
                // Add some common plugins if none exist
                if (plugins.length === 0) {
                    return [
                        {name: 'Chrome PDF Plugin', description: 'Portable Document Format', filename: 'internal-pdf-viewer'},
                        {name: 'Chrome PDF Viewer', description: 'Portable Document Format', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai'},
                        {name: 'Native Client', description: 'Native Client', filename: 'internal-nacl-plugin'}
                    ];
                }
                return plugins;
            },
            configurable: true
        });
        
        // Override languages with realistic values
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en', 'en-GB', 'en-US'],
            configurable: true
        });
        
        // Comprehensive chrome runtime object
        window.chrome = {
            runtime: {
                onConnect: undefined,
                onMessage: undefined,
                connect: function() { return { onMessage: { addListener: function() {} }, postMessage: function() {} }; },
                sendMessage: function() {}
            },
            loadTimes: function() {
                return {
                    requestTime: Date.now() / 1000 - Math.random(),
                    startLoadTime: Date.now() / 1000 - Math.random(),
                    commitLoadTime: Date.now() / 1000 - Math.random(),
                    finishDocumentLoadTime: Date.now() / 1000 - Math.random(),
                    finishLoadTime: Date.now() / 1000 - Math.random(),
                    firstPaintTime: Date.now() / 1000 - Math.random(),
                    firstPaintAfterLoadTime: 0,
                    navigationType: 'Other'
                };
            },
            csi: function() {
                return {
                    startE: Date.now(),
                    onloadT: Date.now(),
                    pageT: Date.now(),
                    tran: 15
                };
            },
            app: {
                isInstalled: false,
                InstallState: {
                    DISABLED: 'disabled',
                    INSTALLED: 'installed',
                    NOT_INSTALLED: 'not_installed'
                },
                RunningState: {
                    CANNOT_RUN: 'cannot_run',
                    READY_TO_RUN: 'ready_to_run',
                    RUNNING: 'running'
                }
            }
        };
        
        // Override permissions API
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
        
        // Override WebGL with realistic values
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function(parameter) {
            if (parameter === 37445) {
                return 'Intel Inc.';
            }
            if (parameter === 37446) {
                return 'Intel Iris OpenGL Engine';
            }
            if (parameter === 37447) {
                return 'Intel Inc.';
            }
            return getParameter(parameter);
        };
        
        // Override Notification
        Object.defineProperty(Notification, 'permission', {
            get: () => 'default',
            configurable: true
        });
        
        // Override toString methods comprehensively
        const originalToString = Function.prototype.toString;
        Function.prototype.toString = function() {
            if (this === navigator.webdriver) {
                return 'function webdriver() { [native code] }';
            }
            if (this.name === 'get webdriver') {
                return 'function get webdriver() { [native code] }';
            }
            return originalToString.call(this);
        };
        
        // Hide automation in console
        Object.defineProperty(navigator, 'webdriver', {
            get: () => false,
            configurable: true
        });
        
        // Override device memory
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => 8,
            configurable: true
        });
        
        // Override hardware concurrency
        Object.defineProperty(navigator, 'hardwareConcurrency', {
            get: () => 4,
            configurable: true
        });
        
        // Override connection
        Object.defineProperty(navigator, 'connection', {
            get: () => ({
                effectiveType: '4g',
                rtt: 100,
                downlink: 10,
                saveData: false
            }),
            configurable: true
        });
        
        // CRITICAL: Disable WebRTC to prevent IP leaks
        const RTCPeerConnectionOriginal = window.RTCPeerConnection;
        window.RTCPeerConnection = function() {
            throw new Error('WebRTC is disabled');
        };
        
        // Also disable webkitRTCPeerConnection for Safari compatibility
        window.webkitRTCPeerConnection = function() {
            throw new Error('WebRTC is disabled');
        };
        
        // Override getUserMedia to prevent camera/microphone access
        const originalGetUserMedia = navigator.mediaDevices.getUserMedia;
        navigator.mediaDevices.getUserMedia = function() {
            return Promise.reject(new Error('Media access is disabled'));
        };
        """
        
        try:
            # Inject on page load
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': stealth_js
            })
            
            # Also inject immediately for current page
            self.driver.execute_script(stealth_js)
            
            logger.debug("Enhanced stealth JavaScript injected")
        except Exception as e:
            logger.warning(f"Failed to inject stealth JavaScript: {e}")
    
    def _warm_up_browser(self):
        """Warm up browser with legitimate browsing pattern."""
        try:
            logger.info("Warming up browser to establish legitimacy...")
            
            # Visit common sites to build browsing history
            warmup_sites = [
                "https://www.google.com",
                "https://www.github.com",
                "https://www.stackoverflow.com"
            ]
            
            for site in warmup_sites:
                try:
                    logger.debug(f"Visiting {site} for warm-up...")
                    self.driver.get(site)
                    time.sleep(random.uniform(1, 3))  # Random delay
                    
                    # Simulate human-like mouse movement
                    self._simulate_human_interaction()
                    
                except Exception as e:
                    logger.debug(f"Warm-up visit to {site} failed: {e}")
                    continue
            
            logger.info("Browser warm-up completed")
        except Exception as e:
            logger.warning(f"Browser warm-up failed: {e}")
    
    def _simulate_human_interaction(self):
        """Simulate human-like interactions."""
        try:
            # Random scroll
            self.driver.execute_script("window.scrollBy(0, Math.random() * 300)")
            time.sleep(random.uniform(0.5, 1.5))
            
            # Random mouse movement (if possible)
            try:
                from selenium.webdriver.common.action_chains import ActionChains
                actions = ActionChains(self.driver)
                actions.move_by_offset(random.randint(-100, 100), random.randint(-100, 100))
                actions.perform()
            except:
                pass  # Mouse movement not critical
                
        except Exception as e:
            logger.debug(f"Human interaction simulation failed: {e}")
    
    def run_diagnostic(self):
        """Run diagnostic on current browser state."""
        if self.driver:
            return run_diagnostic_and_log(self.driver)
        return None


    def get_driver(self):
        """Get the WebDriver instance."""
        return self.driver

    def save_cookies(self, filepath=None):
        """Save cookies to file for persistence."""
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
                # Navigate to domain first before loading cookies
                if cookies and self.driver:
                    try:
                        self.driver.get("https://www.upwork.com")
                        for cookie in cookies:
                            try:
                                # Remove 'expiry' if present (Selenium doesn't like it)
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
        """Close the browser and cleanup resources."""
        try:
            if self.driver:
                # Save cookies before closing
                try:
                    self.save_cookies()
                except Exception as e:
                    logger.debug(f"Error saving cookies on close: {e}")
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
