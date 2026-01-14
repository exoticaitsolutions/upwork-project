"""
Upwork job scraping module with Cloudflare bypass using Selenium.
"""
import logging
import time
import random
import re
from datetime import datetime
from typing import List, Dict, Any, Optional

from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException

from src.human_behavior import HumanBehavior

from config.settings import (
    BASE_URL,
    MIN_HOURLY_RATE,
    JOBS_PER_PAGE,
    SORT_BY,
    WAIT_AFTER_LOAD,
    MAX_RETRIES,
    RETRY_DELAY,
    CLOUDFLARE_MAX_WAIT,
    INTERACTIVE_MODE,
)

logger = logging.getLogger(__name__)


class UpworkScraper:
    """Scrapes job listings from Upwork with Cloudflare bypass using Selenium."""

    def __init__(self, driver: WebDriver):
        self.driver = driver
        self._initialized = False

    def _initialize_session(self):
        """Initialize browser session with warm-up visits and cookie persistence."""
        if self._initialized:
            return
        
        try:
            logger.info("Initializing browser session with warm-up visits...")
            
            # Warm-up: Visit Upwork homepage multiple times to build trust
            # This helps establish a legitimate browsing pattern
            for i in range(2):
                logger.info(f"Warm-up visit {i+1}/2 to build browser trust...")
                self.driver.get("https://www.upwork.com")
                HumanBehavior.wait_like_human(5, 8)  # Longer delays for warm-up
                
                if self._detect_cloudflare():
                    logger.info("Cloudflare detected during warm-up, handling...")
                    if not self._handle_cloudflare_challenge():
                        logger.warning("Cloudflare challenge during warm-up not resolved")
                
                # Simulate realistic browsing behavior
                HumanBehavior.look_around_page(self.driver)
                HumanBehavior.human_scroll(self.driver, "down", random.randint(300, 600))
                HumanBehavior.wait_like_human(3, 5)
                
                # Visit a different page to simulate normal browsing
                if i == 0:
                    try:
                        self.driver.get("https://www.upwork.com/about")
                        HumanBehavior.wait_like_human(3, 5)
                        HumanBehavior.look_around_page(self.driver)
                        HumanBehavior.warm_up_browser(self.driver)
                    except:
                        pass
            
            # Final visit to homepage
            self.driver.get("https://www.upwork.com")
            HumanBehavior.wait_like_human(3, 5)
            
            # Check for Cloudflare on homepage
            if self._detect_cloudflare():
                logger.info("Cloudflare detected on homepage, handling...")
                if not self._handle_cloudflare_challenge():
                    logger.warning("Cloudflare challenge on homepage not resolved, continuing anyway...")
            
            # Simulate human behavior
            HumanBehavior.look_around_page(self.driver)
            HumanBehavior.warm_up_browser(self.driver)
            
            # Wait a bit more
            HumanBehavior.wait_like_human(2, 3)
            
            self._initialized = True
            logger.info("Browser session initialized successfully with warm-up visits")
        except Exception as e:
            logger.warning(f"Error initializing session: {e}, continuing anyway...")
            self._initialized = True  # Mark as initialized to avoid retry loops

    def _detect_cloudflare(self) -> bool:
        """
        Detect if Cloudflare challenge is present on the page.
        
        Returns:
            True if Cloudflare challenge is detected, False otherwise
        """
        try:
            # Check page title
            title = self.driver.title.lower()
            if "just a moment" in title or "checking your browser" in title:
                logger.warning("Cloudflare challenge detected in page title")
                return True
            
            # Check URL
            url = self.driver.current_url
            if "challenges.cloudflare.com" in url:
                logger.warning("Cloudflare challenge URL detected")
                return True
            
            # Check for Cloudflare challenge indicators
            cloudflare_selectors = [
                (By.XPATH, "//*[contains(text(), 'Verify you are human')]"),
                (By.XPATH, "//*[contains(text(), 'Just a moment')]"),
                (By.XPATH, "//*[contains(text(), 'Checking your browser')]"),
                (By.CSS_SELECTOR, '[data-ray]'),
                (By.CSS_SELECTOR, 'iframe[src*="challenges.cloudflare.com"]'),
                (By.CSS_SELECTOR, '.cf-browser-verification'),
                (By.CSS_SELECTOR, '#challenge-form'),
            ]
            
            for by, selector in cloudflare_selectors:
                try:
                    elements = self.driver.find_elements(by, selector)
                    if elements:
                        logger.warning("Cloudflare challenge detected")
                        return True
                except:
                    continue
            
            return False
        except Exception as e:
            logger.debug(f"Error detecting Cloudflare: {e}")
            return False

    def _handle_cloudflare_challenge(self, max_wait: int = None) -> bool:
        """
        Handle Cloudflare challenge by waiting and attempting to solve it.
        
        Args:
            max_wait: Maximum seconds to wait for challenge to complete (defaults to CLOUDFLARE_MAX_WAIT)
        
        Returns:
            True if challenge was bypassed, False otherwise
        """
        if max_wait is None:
            max_wait = CLOUDFLARE_MAX_WAIT
        
        logger.info("Attempting to bypass Cloudflare challenge...")
        
        # If interactive mode, wait for user to manually solve
        if INTERACTIVE_MODE:
            logger.info("=" * 60)
            logger.info("INTERACTIVE MODE ENABLED")
            logger.info("=" * 60)
            logger.info("Please manually solve the Cloudflare challenge in the browser window:")
            logger.info("  1. Look for the 'Verify you are human' checkbox")
            logger.info("  2. Click the checkbox")
            logger.info("  3. Wait for verification to complete")
            logger.info("")
            logger.info("The script will automatically detect when the challenge is solved")
            logger.info("and continue scraping. You don't need to do anything else.")
            logger.info("=" * 60)
            max_wait = 999999  # Effectively infinite wait in interactive mode
        
        try:
            # Try to find and click checkbox
            checkbox_found = False
            
            # Strategy 1: Find checkbox by multiple methods
            checkbox_selectors = [
                (By.CSS_SELECTOR, 'input[type="checkbox"]'),
                (By.XPATH, "//label[contains(text(), 'Verify')]//input[@type='checkbox']"),
                (By.XPATH, "//label[contains(text(), 'human')]//input[@type='checkbox']"),
                (By.CSS_SELECTOR, '.cb-lb input'),
                (By.CSS_SELECTOR, '#challenge-form input[type="checkbox"]'),
            ]
            
            for by, selector in checkbox_selectors:
                try:
                    checkbox = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_element_located((by, selector))
                    )
                    if checkbox and checkbox.is_displayed():
                        logger.info(f"Found Cloudflare checkbox using {by}")
                        # Use human-like click
                        HumanBehavior.human_click(self.driver, checkbox)
                        checkbox_found = True
                        break
                except (TimeoutException, NoSuchElementException):
                    continue
                except Exception as e:
                    logger.debug(f"Error with checkbox selector: {e}")
                    continue
            
            # Strategy 2: Use JavaScript to find and click
            if not checkbox_found:
                try:
                    clicked = self.driver.execute_script("""
                        const checkboxes = document.querySelectorAll('input[type="checkbox"]');
                        const verifyTexts = Array.from(document.querySelectorAll('*')).filter(el => {
                            const text = el.textContent || el.innerText || '';
                            return text.toLowerCase().includes('verify') && 
                                   text.toLowerCase().includes('human');
                        });
                        
                        for (const verifyEl of verifyTexts) {
                            const parent = verifyEl.closest('div, form, label, span');
                            if (parent) {
                                const nearbyCheckbox = parent.querySelector('input[type="checkbox"]');
                                if (nearbyCheckbox) {
                                    nearbyCheckbox.click();
                                    return true;
                                }
                            }
                        }
                        
                        for (const checkbox of checkboxes) {
                            const rect = checkbox.getBoundingClientRect();
                            if (rect.width > 0 && rect.height > 0) {
                                checkbox.click();
                                return true;
                            }
                        }
                        return false;
                    """)
                    if clicked:
                        logger.info("Found and clicked checkbox via JavaScript")
                        checkbox_found = True
                        HumanBehavior.random_delay(1, 2)
                except Exception as e:
                    logger.debug(f"Error with JavaScript checkbox search: {e}")
            
            if not checkbox_found:
                logger.warning("Cloudflare checkbox not found, waiting for auto-verification...")
            
            # Wait for challenge to complete
            logger.info(f"Waiting up to {max_wait} seconds for Cloudflare challenge to complete...")
            start_time = time.time()
            check_interval = 2
            last_log_time = 0
            log_interval = 10
            
            while time.time() - start_time < max_wait:
                elapsed = time.time() - start_time
                time.sleep(check_interval)
                
                if elapsed - last_log_time >= log_interval:
                    logger.info(f"Still waiting for Cloudflare challenge... ({int(elapsed)}s elapsed)")
                    last_log_time = elapsed
                
                # Check if challenge is still present
                if not self._detect_cloudflare():
                    logger.info("Cloudflare challenge bypassed successfully!")
                    HumanBehavior.wait_like_human(2, 4)
                    return True
                
                # Check for Upwork content
                try:
                    upwork_indicators = [
                        (By.CSS_SELECTOR, '[data-test="JobTile"]'),
                        (By.CSS_SELECTOR, 'article[data-test="JobTile"]'),
                        (By.XPATH, "//a[contains(@href, '/jobs/')]"),
                        (By.XPATH, "//*[contains(text(), 'Find work')]"),
                        (By.XPATH, "//*[contains(text(), 'Find talent')]"),
                    ]
                    
                    for by, selector in upwork_indicators:
                        try:
                            elements = self.driver.find_elements(by, selector)
                            if elements:
                                logger.info("Upwork content detected, challenge likely bypassed")
                                HumanBehavior.wait_like_human(2, 4)
                                return True
                        except:
                            continue
                    
                    # Check URL change
                    current_url = self.driver.current_url
                    if "upwork.com" in current_url and "challenges" not in current_url:
                        logger.info("URL changed, challenge likely bypassed")
                        HumanBehavior.wait_like_human(2, 4)
                        return True
                except:
                    pass
            
            # Final check
            if not self._detect_cloudflare():
                logger.info("Cloudflare challenge bypassed!")
                return True
            else:
                if INTERACTIVE_MODE:
                    logger.info("Continuing to wait for manual solve in interactive mode...")
                    check_count = 0
                    while True:
                        time.sleep(3)
                        check_count += 1
                        
                        if check_count % 10 == 0:
                            elapsed_minutes = (check_count * 3) // 60
                            logger.info(f"Still waiting... ({elapsed_minutes} minutes elapsed)")
                        
                        if not self._detect_cloudflare():
                            logger.info("=" * 60)
                            logger.info("SUCCESS! Cloudflare challenge bypassed!")
                            logger.info("=" * 60)
                            return True
                        
                        try:
                            if self.driver.find_elements(By.CSS_SELECTOR, '[data-test="JobTile"]'):
                                logger.info("SUCCESS! Upwork content detected!")
                                return True
                        except:
                            pass
                else:
                    logger.warning("Cloudflare challenge not bypassed within timeout")
                    return False
                
        except Exception as e:
            logger.error(f"Error handling Cloudflare challenge: {e}")
            return False

    def build_search_url(self, keyword: str) -> str:
        """Build Upwork search URL with filters (used as fallback)."""
        url = (
            f"{BASE_URL}?"
            f"hourly_rate={MIN_HOURLY_RATE}-&"
            f"nbs=1&"
            f"per_page={JOBS_PER_PAGE}&"
            f"q={keyword}&"
            f"sort={SORT_BY}&"
            f"t=0"
        )
        return url

    def _perform_browser_search(self, keyword: str) -> bool:
        """
        Perform browser-based search with step-by-step filter application:
        1. Enter search keyword
        2. Apply Job Type: Hourly
        3. Apply Min Rate: $15
        4. Apply Sort: Newest
        5. Submit search
        
        Args:
            keyword: Search keyword to enter
        
        Returns:
            True if search was successful, False otherwise
        """
        try:
            # Find search input field
            logger.info("Looking for search input field...")
            search_selectors = [
                (By.CSS_SELECTOR, 'input[type="search"]'),
                (By.CSS_SELECTOR, 'input[placeholder*="Search" i]'),
                (By.CSS_SELECTOR, 'input[name="q"]'),
                (By.CSS_SELECTOR, 'input[data-test*="search" i]'),
                (By.CSS_SELECTOR, 'input#search'),
                (By.CSS_SELECTOR, 'input.search-input'),
                (By.CSS_SELECTOR, 'input[aria-label*="Search" i]'),
            ]
            
            search_input = None
            for by, selector in search_selectors:
                try:
                    search_input = WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((by, selector))
                    )
                    if search_input and search_input.is_displayed():
                        logger.info(f"Found search input using {by}")
                        break
                except TimeoutException:
                    continue
                except Exception as e:
                    logger.debug(f"Error with selector {selector}: {e}")
                    continue
            
            if not search_input:
                logger.warning("Search input not found, will fallback to direct URL")
                return False
            
            # Enter search keyword
            logger.info(f"Entering search keyword: '{keyword}'")
            HumanBehavior.human_click(self.driver, search_input)
            HumanBehavior.random_delay(0.3, 0.7)
            search_input.clear()
            HumanBehavior.random_delay(0.3, 0.7)
            HumanBehavior.human_typing(self.driver, search_input, keyword)
            
            # STEP 4: Apply filters
            logger.info("=" * 60)
            logger.info("STEP 4: Applying filters...")
            logger.info("=" * 60)
            
            # Filter 1: Job Type - Hourly
            logger.info("Applying filter: Job Type = Hourly")
            job_type_applied = False
            job_type_selectors = [
                (By.XPATH, "//label[contains(text(), 'Hourly')]"),
                (By.XPATH, "//input[@type='radio' and @value='hourly']"),
                (By.XPATH, "//input[@type='checkbox' and contains(@name, 'hourly')]"),
                (By.CSS_SELECTOR, 'input[value="hourly"]'),
                (By.CSS_SELECTOR, 'input[value="0"]'),  # Sometimes hourly is value 0
            ]
            
            for by, selector in job_type_selectors:
                try:
                    job_type_element = self.driver.find_element(by, selector)
                    if job_type_element.is_displayed():
                        # Check if already selected
                        if job_type_element.get_attribute("type") == "radio" or job_type_element.get_attribute("type") == "checkbox":
                            if not job_type_element.is_selected():
                                HumanBehavior.human_click(self.driver, job_type_element)
                                job_type_applied = True
                                logger.info("Selected Hourly job type")
                                HumanBehavior.random_delay(0.5, 1.0)
                                break
                        else:
                            HumanBehavior.human_click(self.driver, job_type_element)
                            job_type_applied = True
                            logger.info("Selected Hourly job type")
                            HumanBehavior.random_delay(0.5, 1.0)
                            break
                except:
                    continue
            
            if not job_type_applied:
                logger.debug("Hourly job type filter not found or already selected")
            
            # Filter 2: Minimum Hourly Rate = $15
            logger.info(f"Applying filter: Minimum Hourly Rate = ${MIN_HOURLY_RATE}")
            rate_filter_applied = False
            rate_filter_selectors = [
                (By.CSS_SELECTOR, 'input[placeholder*="Min hourly rate" i]'),
                (By.CSS_SELECTOR, 'input[placeholder*="Minimum" i]'),
                (By.CSS_SELECTOR, 'input[name*="hourly_rate" i]'),
                (By.CSS_SELECTOR, 'input[name*="rate" i]'),
                (By.CSS_SELECTOR, 'select[name*="hourly" i]'),
                (By.XPATH, "//input[contains(@placeholder, 'rate') or contains(@placeholder, 'Rate')]"),
            ]
            
            for by, selector in rate_filter_selectors:
                try:
                    rate_input = self.driver.find_element(by, selector)
                    if rate_input.is_displayed():
                        HumanBehavior.human_click(self.driver, rate_input)
                        HumanBehavior.random_delay(0.5, 1.0)
                        if rate_input.tag_name.lower() == "select":
                            try:
                                select = Select(rate_input)
                                select.select_by_value(str(MIN_HOURLY_RATE))
                            except:
                                try:
                                    select.select_by_visible_text(f"${MIN_HOURLY_RATE}")
                                except:
                                    pass
                        else:
                            rate_input.clear()
                            HumanBehavior.random_delay(0.2, 0.5)
                            rate_input.send_keys(str(MIN_HOURLY_RATE))
                        logger.info(f"Set minimum hourly rate to ${MIN_HOURLY_RATE}")
                        rate_filter_applied = True
                        HumanBehavior.random_delay(0.5, 1.0)
                        break
                except:
                    continue
            
            if not rate_filter_applied:
                logger.debug("Minimum hourly rate filter not found")
            
            # Filter 3: Sort by "Newest"
            logger.info("Applying filter: Sort by 'Newest'")
            sort_applied = False
            sort_selectors = [
                (By.CSS_SELECTOR, 'select[name*="sort" i]'),
                (By.CSS_SELECTOR, 'select[data-test*="sort" i]'),
                (By.XPATH, "//select[contains(@name, 'sort')]"),
                (By.XPATH, "//button[contains(text(), 'Sort')]"),
            ]
            
            for by, selector in sort_selectors:
                try:
                    sort_element = self.driver.find_element(by, selector)
                    if sort_element.is_displayed():
                        if sort_element.tag_name.lower() == "select":
                            select = Select(sort_element)
                            # Try multiple ways to select "Newest"
                            try:
                                select.select_by_value("recency")
                                sort_applied = True
                            except:
                                try:
                                    select.select_by_visible_text("Newest")
                                    sort_applied = True
                                except:
                                    try:
                                        select.select_by_visible_text("Most Recent")
                                        sort_applied = True
                                    except:
                                        pass
                        elif sort_element.tag_name.lower() == "button":
                            # Click sort button and select "Newest" from dropdown
                            HumanBehavior.human_click(self.driver, sort_element)
                            HumanBehavior.random_delay(0.5, 1.0)
                            try:
                                newest_option = self.driver.find_element(By.XPATH, "//*[contains(text(), 'Newest')]")
                                if newest_option.is_displayed():
                                    HumanBehavior.human_click(self.driver, newest_option)
                                    sort_applied = True
                            except:
                                pass
                        
                        if sort_applied:
                            logger.info("Set sort to 'Newest'")
                            HumanBehavior.random_delay(0.5, 1.0)
                            break
                except:
                    continue
            
            if not sort_applied:
                logger.debug("Sort filter not found or already set")
            
            # Submit search
            logger.info("Submitting search...")
            search_button_selectors = [
                (By.CSS_SELECTOR, 'button[type="submit"]'),
                (By.XPATH, "//button[contains(text(), 'Search')]"),
                (By.CSS_SELECTOR, 'button[data-test*="search" i]'),
                (By.XPATH, "//button[contains(@aria-label, 'Search')]"),
            ]
            
            search_submitted = False
            for by, selector in search_button_selectors:
                try:
                    search_button = self.driver.find_element(by, selector)
                    if search_button.is_displayed():
                        HumanBehavior.human_click(self.driver, search_button)
                        search_submitted = True
                        logger.info("Clicked search button")
                        break
                except:
                    continue
            
            if not search_submitted:
                # Fallback: Press Enter
                logger.info("No search button found, pressing Enter...")
                from selenium.webdriver.common.keys import Keys
                search_input.send_keys(Keys.RETURN)
                search_submitted = True
            
            # Wait for results
            logger.info("Waiting for search results...")
            HumanBehavior.wait_like_human(3, 5)
            
            # Check for Cloudflare after search
            if self._detect_cloudflare():
                logger.warning("Cloudflare challenge detected after search")
                if not self._handle_cloudflare_challenge():
                    logger.error("Failed to bypass Cloudflare after search")
                    return False
            
            logger.info("Browser-based search completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error performing browser-based search: {e}")
            return False

    def scrape_jobs(self, keyword: str) -> List[Dict[str, Any]]:
        """
        Scrape jobs for a given keyword with step-by-step approach:
        1. Open Upwork website
        2. Navigate to Jobs section
        3. Search for keyword
        4. Apply filters (Sort by Newest, Hourly, Min rate $15)
        
        Args:
            keyword: Search keyword
        
        Returns:
            List of job dictionaries
        """
        jobs = []
        extraction_timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        try:
            # Initialize session if not already done
            if not self._initialized:
                self._initialize_session()
            
            logger.info(f"Scraping jobs for keyword: '{keyword}'")
            
            # STEP 1: Open Upwork website
            logger.info("=" * 60)
            logger.info("STEP 1: Opening Upwork website...")
            logger.info("=" * 60)
            self.driver.get("https://www.upwork.com")
            HumanBehavior.wait_like_human(3, 5)
            
            # Check for Cloudflare challenge
            if self._detect_cloudflare():
                logger.warning("Cloudflare challenge detected, attempting to bypass...")
                if not self._handle_cloudflare_challenge():
                    logger.error("Failed to automatically bypass Cloudflare challenge")
                    time.sleep(5)
                    if not self._detect_cloudflare():
                        logger.info("Cloudflare challenge appears to be resolved, continuing...")
                    else:
                        logger.error("Cloudflare challenge still present, skipping this keyword")
                        return jobs
                HumanBehavior.wait_like_human(2, 3)
            
            # Simulate human behavior - look around homepage
            HumanBehavior.look_around_page(self.driver)
            
            # STEP 2: Navigate to Jobs section
            logger.info("=" * 60)
            logger.info("STEP 2: Navigating to Jobs section...")
            logger.info("=" * 60)
            
            # Try to find and click "Find Work" or "Jobs" link
            jobs_link_selectors = [
                (By.XPATH, "//a[contains(text(), 'Find Work')]"),
                (By.XPATH, "//a[contains(text(), 'Jobs')]"),
                (By.XPATH, "//a[contains(@href, '/jobs')]"),
                (By.CSS_SELECTOR, 'a[href*="/jobs"]'),
                (By.CSS_SELECTOR, 'a[href*="/find-work"]'),
            ]
            
            jobs_link_clicked = False
            for by, selector in jobs_link_selectors:
                try:
                    jobs_link = WebDriverWait(self.driver, 10).until(
                        EC.element_to_be_clickable((by, selector))
                    )
                    if jobs_link.is_displayed():
                        logger.info(f"Found Jobs link using {by}")
                        HumanBehavior.human_click(self.driver, jobs_link)
                        jobs_link_clicked = True
                        HumanBehavior.wait_like_human(3, 5)
                        break
                except (TimeoutException, NoSuchElementException):
                    continue
            
            # If link not found, navigate directly to jobs page
            if not jobs_link_clicked:
                logger.info("Jobs link not found, navigating directly to jobs page...")
                self.driver.get("https://www.upwork.com/nx/search/jobs/")
                HumanBehavior.wait_like_human(3, 5)
            
            # Check for Cloudflare on jobs page
            if self._detect_cloudflare():
                logger.warning("Cloudflare challenge detected on jobs page, handling...")
                if not self._handle_cloudflare_challenge():
                    logger.error("Failed to bypass Cloudflare on jobs page")
                    time.sleep(5)
                    if not self._detect_cloudflare():
                        logger.info("Cloudflare challenge resolved, continuing...")
                    else:
                        logger.error("Cloudflare challenge still present, skipping this keyword")
                        return jobs
                HumanBehavior.wait_like_human(2, 3)
            
            # Simulate human behavior - look around jobs page
            HumanBehavior.look_around_page(self.driver)
            
            # STEP 3: Search for keyword
            logger.info("=" * 60)
            logger.info(f"STEP 3: Searching for keyword: '{keyword}'...")
            logger.info("=" * 60)
            
            search_successful = self._perform_browser_search(keyword)
            
            if not search_successful:
                logger.warning("Browser-based search failed, falling back to direct URL...")
                url = self.build_search_url(keyword)
                self.driver.get(url)
                HumanBehavior.wait_like_human(2, 4)
                
                if self._detect_cloudflare():
                    logger.warning("Cloudflare challenge detected with direct URL, handling...")
                    if not self._handle_cloudflare_challenge():
                        logger.error("Failed to bypass Cloudflare with direct URL")
                        time.sleep(5)
                        if not self._detect_cloudflare():
                            logger.info("Cloudflare challenge resolved, continuing...")
                        else:
                            logger.error("Cloudflare challenge still present, skipping this keyword")
                            return jobs
            
            # Wait for results to load
            logger.info("Waiting for search results to load...")
            HumanBehavior.wait_like_human(WAIT_AFTER_LOAD, WAIT_AFTER_LOAD + 2)
            
            # Find job listings
            job_selectors = [
                (By.CSS_SELECTOR, 'article[data-test="JobTile"]'),
                (By.CSS_SELECTOR, 'section[data-test="JobTile"]'),
                (By.CSS_SELECTOR, 'div[data-test="JobTile"]'),
                (By.CSS_SELECTOR, 'article.job-tile'),
                (By.CSS_SELECTOR, 'section.job-tile'),
            ]
            
            job_elements = None
            for by, selector in job_selectors:
                try:
                    WebDriverWait(self.driver, 15).until(
                        EC.presence_of_element_located((by, selector))
                    )
                    job_elements = self.driver.find_elements(by, selector)
                    if job_elements:
                        logger.debug(f"Found jobs using selector: {selector}")
                        break
                except TimeoutException:
                    continue
            
            if not job_elements:
                logger.warning(f"No job listings found for keyword: '{keyword}'")
                try:
                    job_elements = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/jobs/')]")
                except:
                    pass
                if not job_elements:
                    return jobs
            
            logger.info(f"Found {len(job_elements)} job listings")
            
            # Extract job data
            for idx, element in enumerate(job_elements[:JOBS_PER_PAGE]):
                try:
                    job_data = self._extract_job_data(element, keyword, extraction_timestamp)
                    if job_data:
                        jobs.append(job_data)
                except Exception as e:
                    logger.warning(f"Error extracting job {idx + 1}: {e}")
                    continue
            
            logger.info(f"Successfully extracted {len(jobs)} jobs for keyword: '{keyword}'")
            
        except Exception as e:
            logger.error(f"Error scraping jobs for keyword '{keyword}': {e}")
        
        return jobs

    def _extract_job_data(
        self, element, keyword: str, extraction_timestamp: str
    ) -> Optional[Dict[str, Any]]:
        """
        Extract data from a single job element.
        
        Args:
            element: Selenium WebElement
            keyword: Search keyword used
            extraction_timestamp: Timestamp of extraction
        
        Returns:
            Job data dictionary or None if extraction fails
        """
        try:
            job_data = {
                "Search Keyword": keyword,
                "Job Title": "",
                "Job URL": "",
                "Hourly Rate": "",
                "Posted Time": "",
                "Job Description": "",
                "Job Type": "Hourly",
                "Extraction Timestamp": extraction_timestamp,
            }
            
            # Extract job title and URL
            try:
                title_element = element.find_element(By.CSS_SELECTOR, 'h4 a, h3 a, a[data-test="UpLink"]')
            except:
                try:
                    title_element = element.find_element(By.XPATH, ".//a[contains(@href, '/jobs/')]")
                except:
                    title_element = None
            
            if title_element:
                job_data["Job Title"] = title_element.text.strip()
                href = title_element.get_attribute("href")
                if href:
                    if href.startswith("/"):
                        job_data["Job URL"] = f"https://www.upwork.com{href}"
                    else:
                        job_data["Job URL"] = href
            
            # Extract hourly rate
            rate_selectors = [
                '[data-test="HourlyRate"]',
                '.hourly-rate',
                '[data-ev-label="hourly_rate"]',
            ]
            
            for selector in rate_selectors:
                try:
                    rate_element = element.find_element(By.CSS_SELECTOR, selector)
                    rate_text = rate_element.text.strip()
                    if "$" in rate_text:
                        job_data["Hourly Rate"] = rate_text
                        break
                except:
                    continue
            
            # If no rate found, search in all text
            if not job_data["Hourly Rate"]:
                element_text = element.text
                rate_match = re.search(r'\$[\d,]+(?:\.\d+)?(?:\s*-\s*\$[\d,]+(?:\.\d+)?)?', element_text)
                if rate_match:
                    job_data["Hourly Rate"] = rate_match.group(0)
            
            # Extract posted time
            time_selectors = [
                '[data-test="PostedOn"]',
                '.posted-on',
                'time',
                '[data-ev-label="posted_on"]',
            ]
            
            for selector in time_selectors:
                try:
                    time_element = element.find_element(By.CSS_SELECTOR, selector)
                    time_text = time_element.text.strip()
                    if time_text:
                        job_data["Posted Time"] = time_text
                        break
                except:
                    continue
            
            # Extract job description
            desc_selectors = [
                '[data-test="JobDescription"]',
                '.job-description',
                'p',
                'span[data-test="JobDescription"]',
            ]
            
            for selector in desc_selectors:
                try:
                    desc_element = element.find_element(By.CSS_SELECTOR, selector)
                    desc_text = desc_element.text.strip()
                    if desc_text and len(desc_text) > 20:
                        job_data["Job Description"] = desc_text[:500]
                        break
                except:
                    continue
            
            # Validate that we have at least title and URL
            if not job_data["Job Title"] or not job_data["Job URL"]:
                logger.debug("Skipping job - missing title or URL")
                return None
            
            return job_data
        
        except Exception as e:
            logger.debug(f"Error extracting job data: {e}")
            return None

    def scrape_keywords(self, keywords: List[str]) -> List[Dict[str, Any]]:
        """
        Scrape jobs for multiple keywords with proxy rotation support.
        
        Args:
            keywords: List of search keywords
        
        Returns:
            Combined list of all job dictionaries
        """
        all_jobs = []
        
        for idx, keyword in enumerate(keywords, 1):
            logger.info(f"Processing keyword {idx}/{len(keywords)}: '{keyword}'")
            
            for attempt in range(MAX_RETRIES):
                try:
                    jobs = self.scrape_jobs(keyword)
                    all_jobs.extend(jobs)
                    break
                except Exception as e:
                    if attempt < MAX_RETRIES - 1:
                        logger.warning(
                            f"Attempt {attempt + 1} failed for keyword '{keyword}': {e}. Retrying..."
                        )
                        HumanBehavior.wait_like_human(RETRY_DELAY, RETRY_DELAY + 1)
                    else:
                        logger.error(f"Failed to scrape keyword '{keyword}' after {MAX_RETRIES} attempts")
            
            # Delay between keywords
            if idx < len(keywords):
                HumanBehavior.wait_like_human(2, 4)
        
        return all_jobs
