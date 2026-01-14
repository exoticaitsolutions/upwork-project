"""
Human behavior simulation module for realistic browser automation.
"""
import logging
import random
import time
from typing import Tuple

from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.common.keys import Keys

logger = logging.getLogger(__name__)


class HumanBehavior:
    """Simulates realistic human behavior in browser automation."""

    @staticmethod
    def random_delay(min_seconds: float = 0.5, max_seconds: float = 2.0):
        """Add random delay to simulate human thinking time."""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)

    @staticmethod
    def human_typing(driver, element: WebElement, text: str, min_delay: int = 50, max_delay: int = 200):
        """
        Type text character by character with human-like delays and occasional mistakes.
        
        Args:
            driver: Selenium WebDriver instance
            element: Input element to type into
            text: Text to type
            min_delay: Minimum delay between keystrokes (ms)
            max_delay: Maximum delay between keystrokes (ms)
        """
        element.click()
        HumanBehavior.random_delay(0.3, 0.7)
        
        for char in text:
            # Occasional "typing mistakes" - backspace and retype
            if random.random() < 0.05:  # 5% chance of mistake
                element.send_keys(Keys.BACKSPACE)
                HumanBehavior.random_delay(0.1, 0.3)
            
            # Type character
            element.send_keys(char)
            
            # Variable delay between keystrokes
            delay_ms = random.uniform(min_delay, max_delay) / 1000.0
            time.sleep(delay_ms)
        
        # Final pause after typing (human reads what they typed)
        HumanBehavior.random_delay(0.5, 1.5)

    @staticmethod
    def human_mouse_movement(driver, target_element: WebElement = None, target_x: int = None, target_y: int = None):
        """
        Move mouse in a human-like curved path to target.
        
        Args:
            driver: Selenium WebDriver instance
            target_element: Element to move to (optional)
            target_x: Target X coordinate (optional)
            target_y: Target Y coordinate (optional)
        """
        actions = ActionChains(driver)
        
        if target_element:
            # Move to element with slight offset
            try:
                location = target_element.location
                size = target_element.size
                target_x = location['x'] + size['width'] / 2 + random.uniform(-5, 5)
                target_y = location['y'] + size['height'] / 2 + random.uniform(-5, 5)
            except:
                return
        
        if target_x is None or target_y is None:
            return
        
        # Get current mouse position (approximate)
        current_x = random.randint(100, 500)
        current_y = random.randint(100, 500)
        
        # Create curved path with multiple intermediate points
        steps = random.randint(3, 6)
        for i in range(steps):
            # Bezier-like curve calculation
            t = (i + 1) / steps
            # Add some randomness to the curve
            curve_offset = random.uniform(-20, 20)
            x = current_x + (target_x - current_x) * t + curve_offset * t * (1 - t)
            y = current_y + (target_y - current_y) * t + curve_offset * t * (1 - t)
            
            actions.move_by_offset(int(x - current_x), int(y - current_y))
            current_x, current_y = x, y
            time.sleep(random.uniform(0.05, 0.15))
        
        actions.perform()

    @staticmethod
    def human_click(driver, element: WebElement):
        """
        Click element with human-like behavior: move mouse, pause, click.
        
        Args:
            driver: Selenium WebDriver instance
            element: Element to click
        """
        try:
            # Move mouse to element
            HumanBehavior.human_mouse_movement(driver, target_element=element)
            
            # Pause before clicking (human reaction time)
            HumanBehavior.random_delay(0.2, 0.5)
            
            # Click with slight randomness
            actions = ActionChains(driver)
            actions.move_to_element(element)
            actions.pause(random.uniform(0.1, 0.3))
            actions.click()
            actions.perform()
            
            # Pause after clicking
            HumanBehavior.random_delay(0.3, 0.7)
        except Exception as e:
            logger.debug(f"Error in human_click: {e}")
            # Fallback to simple click
            element.click()

    @staticmethod
    def human_scroll(driver, direction: str = "down", amount: int = None):
        """
        Scroll page in human-like manner with variable speed and pauses.
        
        Args:
            driver: Selenium WebDriver instance
            direction: "up" or "down"
            amount: Scroll amount in pixels (random if None)
        """
        if amount is None:
            amount = random.randint(200, 800)
        
        # Scroll in multiple smaller steps (more human-like)
        steps = random.randint(3, 6)
        step_size = amount // steps
        
        for i in range(steps):
            if direction == "down":
                driver.execute_script(f"window.scrollBy(0, {step_size});")
            else:
                driver.execute_script(f"window.scrollBy(0, -{step_size});")
            
            # Variable pause between scroll steps
            HumanBehavior.random_delay(0.1, 0.3)
        
        # Pause after scrolling (human reads content)
        HumanBehavior.random_delay(0.5, 1.5)

    @staticmethod
    def random_mouse_movement(driver):
        """Move mouse to random position (simulates idle movement)."""
        x = random.randint(50, 1000)
        y = random.randint(50, 700)
        actions = ActionChains(driver)
        actions.move_by_offset(x, y)
        actions.perform()
        HumanBehavior.random_delay(0.2, 0.5)

    @staticmethod
    def look_around_page(driver):
        """
        Simulate human looking around the page: random mouse movements and scrolling.
        
        Args:
            driver: Selenium WebDriver instance
        """
        # Random mouse movements
        for _ in range(random.randint(2, 4)):
            HumanBehavior.random_mouse_movement(driver)
            HumanBehavior.random_delay(0.5, 1.0)
        
        # Random scroll
        if random.random() < 0.7:  # 70% chance to scroll
            direction = random.choice(["up", "down"])
            HumanBehavior.human_scroll(driver, direction=direction)
        
        # Final pause
        HumanBehavior.random_delay(1.0, 2.0)

    @staticmethod
    def wait_like_human(min_seconds: float = 2.0, max_seconds: float = 5.0):
        """
        Wait with random pauses to simulate human reading/thinking time.
        
        Args:
            min_seconds: Minimum wait time
            max_seconds: Maximum wait time
        """
        # Sometimes humans wait longer (reading content)
        if random.random() < 0.3:  # 30% chance of longer wait
            max_seconds *= 1.5
        
        HumanBehavior.random_delay(min_seconds, max_seconds)

    @staticmethod
    def warm_up_browser(driver):
        """
        Warm up browser with realistic activity to build trust.
        
        Args:
            driver: Selenium WebDriver instance
        """
        logger.debug("Warming up browser with realistic activity...")
        
        # Random mouse movements
        for _ in range(random.randint(3, 6)):
            HumanBehavior.random_mouse_movement(driver)
            HumanBehavior.random_delay(0.5, 1.5)
        
        # Scroll up and down (like reading)
        HumanBehavior.human_scroll(driver, "down", random.randint(200, 500))
        HumanBehavior.random_delay(1, 2)
        HumanBehavior.human_scroll(driver, "up", random.randint(100, 300))
        HumanBehavior.random_delay(1, 2)
        
        # Click somewhere random (like exploring)
        try:
            actions = ActionChains(driver)
            x = random.randint(100, 800)
            y = random.randint(100, 600)
            actions.move_by_offset(x, y).click().perform()
            HumanBehavior.random_delay(0.5, 1.0)
        except:
            pass
