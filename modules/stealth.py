import time
import random
from selenium.webdriver.chrome.options import Options

class Stealth:
    @staticmethod
    def jitter_sleep(base_time):
        """Sleeps for 'base_time' + a random variance."""
        variance = random.uniform(0.5, 1.5)
        time.sleep(base_time + variance)

    @staticmethod
    def short_pause():
        """Micro-pause for clicks (0.8s - 1.5s)"""
        time.sleep(random.uniform(0.8, 1.5))

    @staticmethod
    def get_stealth_options():
        """Returns Chrome Options masked as a human user."""
        opts = Options()
        opts.add_argument("--log-level=3")
        
        # Identity
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        opts.add_argument(f"user-agent={user_agent}")
        
        # Automation Flags
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])
        opts.add_experimental_option("useAutomationExtension", False)
        opts.add_argument("--disable-infobars")
        
        return opts