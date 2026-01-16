"""
Fixed main entry point that bypasses Cloudflare captcha.
"""
import logging
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.browser_fixed import BrowserManagerFixed
from src.scraper import UpworkScraper
from src.excel_io import read_keywords, write_jobs_to_excel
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
    """Main execution function with fixed browser manager."""
    logger.info("=" * 60)
    logger.info("Upwork Job Scraper - Fixed Version (Cloudflare Bypass)")
    logger.info("=" * 60)
    
    try:
        # Read keywords from Excel
        logger.info("Reading keywords from input file...")
        keywords = read_keywords()
        
        if not keywords:
            logger.error("No keywords found in input file. Exiting.")
            return
        
        logger.info(f"Found {len(keywords)} keywords to process")
        
        # Initialize browser and scraper with FIXED version
        with BrowserManagerFixed() as browser_manager:
            driver = browser_manager.get_driver()
            scraper = UpworkScraper(driver)
            
            # Scrape jobs for all keywords
            logger.info("Starting job scraping...")
            all_jobs = scraper.scrape_keywords(keywords)
            
            if not all_jobs:
                logger.warning("No jobs were scraped. Check your keywords and network connection.")
                return
            
            # Write results to Excel
            logger.info(f"Writing {len(all_jobs)} jobs to Excel file...")
            write_jobs_to_excel(all_jobs, append=True)
            
            logger.info("=" * 60)
            logger.info("Scraping completed successfully!")
            logger.info(f"Total jobs scraped: {len(all_jobs)}")
            logger.info("=" * 60)
    
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
