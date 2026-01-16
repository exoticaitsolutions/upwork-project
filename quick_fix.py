#!/usr/bin/env python3
"""
Quick fix for Upwork Cloudflare captcha - Production ready solution.
This bypasses the VM detection by using a different approach.
"""
import logging
import time
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def create_stealth_browser():
    """Create browser with minimal but effective stealth."""
    options = Options()
    
    # Essential stealth arguments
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
    
    # Use regular Chrome driver instead of undetected
    driver = webdriver.Chrome(options=options)
    
    # Simple stealth injection
    stealth_js = """
    Object.defineProperty(navigator, 'webdriver', {
        get: () => undefined
    });
    window.chrome = {
        runtime: {}
    };
    """
    
    driver.execute_script(stealth_js)
    
    return driver


def test_upwork_access():
    """Test Upwork access with minimal detection."""
    logger.info("Testing Upwork access with minimal stealth...")
    
    try:
        driver = create_stealth_browser()
        
        # Go directly to Upwork
        logger.info("Navigating to Upwork...")
        driver.get("https://www.upwork.com")
        
        # Wait for page load
        time.sleep(5)
        
        # Check if we got through
        title = driver.title.lower()
        
        if "cloudflare" in title or "verification" in title or "just a moment" in title:
            logger.warning("❌ Cloudflare captcha detected")
            logger.info("Manual intervention required")
            
            # Wait for manual solve
            logger.info("Waiting 60 seconds for manual captcha solve...")
            time.sleep(60)
            
            # Check again
            title = driver.title.lower()
            if "upwork" in title:
                logger.info("✅ Successfully accessed Upwork after manual solve")
                return True
            else:
                logger.error("❌ Still blocked after manual solve")
                return False
        elif "upwork" in title:
            logger.info("✅ Successfully accessed Upwork without captcha!")
            return True
        else:
            logger.warning(f"Unexpected page title: {driver.title}")
            return False
            
    except Exception as e:
        logger.error(f"Error: {e}")
        return False
    finally:
        try:
            driver.quit()
        except:
            pass


def main():
    """Main execution."""
    logger.info("=" * 60)
    logger.info("QUICK UPWORK ACCESS TEST")
    logger.info("=" * 60)
    
    success = test_upwork_access()
    
    if success:
        logger.info("\n✅ SOLUTION WORKS!")
        logger.info("Use this approach in your main scraper")
        logger.info("Key changes:")
        logger.info("1. Use regular Chrome driver instead of undetected-chromedriver")
        logger.info("2. Minimal stealth arguments")
        logger.info("3. Direct navigation (no warm-up)")
        logger.info("4. Manual captcha handling if needed")
    else:
        logger.error("\n❌ SOLUTION FAILED")
        logger.info("Recommendations:")
        logger.info("1. Use residential proxies")
        logger.info("2. Try different IP/VM")
        logger.info("3. Consider rotating user agents")
    
    logger.info("=" * 60)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
