#!/usr/bin/env python3
"""
Diagnostic script to test browser fingerprint and proxy status.
Run this to verify your setup before using the main scraper.
"""
import logging
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.browser import BrowserManager
from config.settings import LOG_DIR, LOG_FILE, LOG_LEVEL

# Configure logging
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)

logger = logging.getLogger(__name__)


def main():
    """Run comprehensive diagnostic on browser setup."""
    logger.info("=" * 60)
    logger.info("UPWORK SCRAPER - BROWSER DIAGNOSTIC")
    logger.info("=" * 60)
    
    try:
        with BrowserManager() as browser_manager:
            driver = browser_manager.get_driver()
            
            # Run comprehensive diagnostic
            logger.info("Running comprehensive browser diagnostic...")
            results = browser_manager.run_diagnostic()
            
            if results:
                logger.info("\n" + "=" * 60)
                logger.info("DIAGNOSTIC SUMMARY")
                logger.info("=" * 60)
                
                # Key findings
                logger.info(f"User-Agent: {results['user_agent']}")
                logger.info(f"Public IP: {results['ip_info']['ip']} ({results['ip_info']['country']})")
                logger.info(f"Proxy Status: {results['proxy_status']['details']}")
                logger.info(f"Risk Level: {results['summary']['risk_level']}")
                
                # Issues found
                if results['summary']['issues']:
                    logger.warning("\nISSUES DETECTED:")
                    for issue in results['summary']['issues']:
                        logger.warning(f"  - {issue}")
                else:
                    logger.info("\n✓ No major issues detected")
                
                # Recommendations
                logger.info("\nRECOMMENDATIONS:")
                if results['summary']['risk_level'] == 'High':
                    logger.warning("HIGH RISK detected. Consider:")
                    logger.warning("  1. Using residential proxies")
                    logger.warning("  2. Rotating User-Agents more frequently")
                    logger.warning("  3. Adding longer delays between requests")
                    logger.warning("  4. Using different VM/IP")
                elif results['summary']['risk_level'] == 'Medium':
                    logger.info("MEDIUM RISK. Minor improvements recommended:")
                    logger.info("  1. Monitor for detection during scraping")
                    logger.info("  2. Consider additional stealth measures")
                else:
                    logger.info("✓ LOW RISK - Setup looks good for scraping")
                
                # Test Upwork access
                logger.info("\n" + "=" * 60)
                logger.info("TESTING UPWORK ACCESS")
                logger.info("=" * 60)
                
                try:
                    logger.info("Navigating to Upwork homepage...")
                    driver.get("https://www.upwork.com")
                    
                    # Wait and check for Cloudflare
                    import time
                    time.sleep(5)
                    
                    title = driver.title.lower()
                    if "cloudflare" in title or "verification" in title:
                        logger.warning("⚠️  Cloudflare verification detected!")
                        logger.warning("Manual intervention may be required")
                    elif "upwork" in title:
                        logger.info("✓ Successfully accessed Upwork without captcha")
                    else:
                        logger.warning(f"Unexpected page title: {driver.title}")
                        
                except Exception as e:
                    logger.error(f"Failed to access Upwork: {e}")
                
            else:
                logger.error("Diagnostic failed to return results")
                
    except Exception as e:
        logger.error(f"Diagnostic failed: {e}", exc_info=True)
        return 1
    
    logger.info("\n" + "=" * 60)
    logger.info("DIAGNOSTIC COMPLETE")
    logger.info("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
