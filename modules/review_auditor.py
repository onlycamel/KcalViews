import time
import os
import re
import urllib.parse
from selenium.webdriver.common.by import By
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.keys import Keys
from modules.stealth import Stealth 
from modules.screenshot_manager import ScreenshotManager

class ReviewAuditor:
    def __init__(self, driver):
        self.driver = driver
        self.screenshot_manager = ScreenshotManager(driver) 
        self.stop_words = {'the', 'and', 'was', 'this', 'that', 'for', 'with', 'you', 'are', 'not', 'have', 'had', 'but', 'they', 'she', 'him', 'her', 'there', 'just', 'very', 'really', 'would', 'is', 'it', 'to', 'in', 'on', 'at', 'my', 'of'}

    def safe_get_text(self, element):
        """[PRAXIS] Retries text extraction if DOM updates mid-read."""
        for _ in range(3):
            try:
                return element.text
            except StaleElementReferenceException:
                time.sleep(0.5)
        return ""

    def generate_semantic_filename(self, text, rating):
        if not text:
            return f"{rating}Star_Media_{int(time.time())}.png"
        clean = re.sub(r'[^\w\s]', '', text.lower())
        words = clean.split()
        meaningful = [w for w in words if w not in self.stop_words and len(w) > 2]
        slug = "_".join(meaningful[:4])
        if not slug: slug = "complaint"
        return f"review_{slug}.png"

    def _perform_search_rescue(self, business_name):
        """
        [PRAXIS RESCUE] 
        If the provided URL is garbage, we manually search Google Maps 
        for the business name and click the first result.
        """
        print(f"         [!] Bad URL detected. Initiating Search Rescue for: '{business_name}'")
        try:
            # 1. Go to Search URL
            encoded_name = urllib.parse.quote(business_name)
            search_url = f"https://www.google.com/maps/search/{encoded_name}"
            self.driver.get(search_url)
            Stealth.jitter_sleep(4)

            # 2. Check if we landed directly on a listing
            try:
                if self.driver.find_elements(By.XPATH, "//button[contains(@aria-label, 'Reviews')]"):
                    try:
                        addr = self.driver.find_element(By.CSS_SELECTOR, "button[data-item-id='address']").text
                        print(f"         [?] Landed on: {addr}")
                    except: pass
                    return True 
            except: pass

            # 3. If not, click the first result
            try:
                first_result = self.driver.find_element(By.CSS_SELECTOR, "a[href*='/maps/place/']")
                first_result.click()
                Stealth.jitter_sleep(3)
                try:
                    addr = self.driver.find_element(By.CSS_SELECTOR, "button[data-item-id='address']").text
                    print(f"         [?] Rescue Landed on: {addr}")
                except: pass
                return True
            except:
                print("         [!] Rescue Failed: Could not click first result.")
                return False

        except Exception as e:
            print(f"         [!] Rescue Error: {e}")
            return False

    def _is_media_below_header(self, review_element, media_candidates):
        """
        [PRAXIS SPATIAL CHECK]
        Ensures the detected 'media' is actually at the bottom of the review,
        filtering out Profile Avatars which are often detected as image buttons.
        """
        if not media_candidates:
            return False
            
        try:
            # 1. Find the Anchor (Stars or Name)
            # We use the Star Rating as the 'Horizon Line'. 
            # Anything above the stars (like an Avatar) is ignored.
            header = review_element.find_element(By.CSS_SELECTOR, "span[role='img']")
            header_y = header.location['y']
            
            valid_media = []
            for media in media_candidates:
                # 2. Check Y-Coordinate
                # Media must be strictly BELOW the stars.
                if media.location['y'] > header_y:
                    valid_media.append(media)
            
            return len(valid_media) > 0
            
        except Exception:
            # If we can't measure positions (e.g. element invisible), assume False to be safe.
            return False

    def audit_listing(self, url, business_name, evidence_path):
        stats = {
            "1 Star Reviews": 0, "2 Star Reviews": 0,
            "1 Star Reviews w/ Media": 0, "2 Star Reviews w/ Media": 0,
            "Status": "Success"
        }

        try:
            # https://play.google.com/store/apps/details?id=gr.nikolasspyr.integritycheck&hl=en
            is_junk_url = "googleusercontent" in str(url) or "http://http" in str(url) or len(str(url)) < 15
            
            if is_junk_url:
                nav_success = self._perform_search_rescue(business_name)
                if not nav_success:
                    stats["Status"] = "Rescue_Failed"
                    return stats
            else:
                self.driver.get(url)
                Stealth.jitter_sleep(4) 

            # 1. FIND TABS
            tab_clicked = False
            selectors = [
                "//button//div[contains(text(), 'Reviews')]",
                "//button[contains(@aria-label, 'Reviews')]",
                "//div[@role='tablist']//button[2]",
                "//span[contains(text(), 'Reviews')]"
            ]
            for xpath in selectors:
                try:
                    reviews_tab = self.driver.find_element(By.XPATH, xpath)
                    reviews_tab.click()
                    tab_clicked = True
                    Stealth.jitter_sleep(2)
                    break
                except: continue
            
            if not tab_clicked:
                stats["Status"] = "No_Reviews_Tab"
                return stats

            # 2. SCROLL BUFFER
            SCROLL_LIMIT = 20
            try:
                for _ in range(SCROLL_LIMIT):
                    reviews = self.driver.find_elements(By.CSS_SELECTOR, "div[data-review-id]")
                    if reviews:
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", reviews[-1])
                        Stealth.short_pause() 
                    else: break
            except: pass 

            # 3. SCAN LOOP
            all_reviews = self.driver.find_elements(By.CSS_SELECTOR, "div[data-review-id]")
            processed_ids = set()

            for i in range(len(all_reviews)):
                try:
                    # Refetch to avoid StaleElement
                    all_reviews = self.driver.find_elements(By.CSS_SELECTOR, "div[data-review-id]")
                    if i >= len(all_reviews): break 
                    review = all_reviews[i]
                    
                    rid = review.get_attribute("data-review-id")
                    if rid in processed_ids: continue
                    processed_ids.add(rid)

                    try:
                        star_elem = review.find_element(By.CSS_SELECTOR, "span[role='img']")
                        rating = int(re.search(r"(\d+)", star_elem.get_attribute("aria-label")).group(1))
                    except: continue 
                    
                    if rating > 2: continue 

                    # [PRAXIS UPDATE] Strict Media Detection
                    has_media = False
                    candidates = []
                    
                    # Gather all potential image buttons / videos
                    candidates.extend(review.find_elements(By.XPATH, ".//button[contains(@style, 'background-image')]"))
                    candidates.extend(review.find_elements(By.TAG_NAME, "video"))
                    
                    # SPATIAL CHECK: Must be below the stars
                    if self._is_media_below_header(review, candidates):
                        has_media = True

                    if rating == 1:
                        stats["1 Star Reviews"] += 1
                        if has_media: stats["1 Star Reviews w/ Media"] += 1
                    elif rating == 2:
                        stats["2 Star Reviews"] += 1
                        if has_media: stats["2 Star Reviews w/ Media"] += 1

                    if has_media:
                        os.makedirs(evidence_path, exist_ok=True)
                        try:
                            # Expand text if needed
                            more_btns = review.find_elements(By.XPATH, ".//button[contains(@aria-label, 'See more') or contains(text(), 'More')]")
                            if more_btns:
                                self.driver.execute_script("arguments[0].click();", more_btns[0])
                                Stealth.short_pause()
                        except: pass
                        
                        try:
                            text_elem = review.find_element(By.CSS_SELECTOR, ".wiI7pd")
                            review_text = self.safe_get_text(text_elem)
                        except: review_text = ""

                        filename = self.generate_semantic_filename(review_text, rating)
                        full_path = os.path.join(evidence_path, filename)
                        
                        if not os.path.exists(full_path):
                            self.screenshot_manager.capture(review, full_path)

                except Exception: continue 

            return stats

        except Exception as e:
            stats["Status"] = f"Error: {str(e)[:20]}"
            return stats