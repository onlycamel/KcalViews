import time
import json
from selenium.webdriver.common.by import By

class ScreenshotManager:
    """
    [THE CLEAN ROOM]
    Constructs a perfect 'Clone Card' using safely serialized JSON data.
    Eliminates all Syntax Errors caused by quotes/newlines in reviews.
    """
    def __init__(self, driver):
        self.driver = driver

    def _build_clean_card_js(self, data):
        # [PRAXIS SAFETY] Serialize the entire data dict to JSON.
        # This prevents quotes inside names/text from breaking the JS syntax.
        safe_json = json.dumps(data)

        # Star SVGs
        star_gold = '<svg style="width:14px;height:14px;fill:#F4B400;margin-right:1px" viewBox="0 0 14 14"><path d="M7 10.6L10.8 13L9.8 8.7L13.2 5.9L8.8 5.5L7 1.4L5.2 5.5L0.8 5.9L4.2 8.7L3.2 13L7 10.6Z"/></svg>'
        star_grey = '<svg style="width:14px;height:14px;fill:#E0E0E0;margin-right:1px" viewBox="0 0 14 14"><path d="M7 10.6L10.8 13L9.8 8.7L13.2 5.9L8.8 5.5L7 1.4L5.2 5.5L0.8 5.9L4.2 8.7L3.2 13L7 10.6Z"/></svg>'

        js = f"""
        (function() {{
            // 1. Receive Safe Data
            var data = {safe_json};
            
            // Helper to build stars
            var starHtml = '';
            for (var i = 0; i < 5; i++) {{
                starHtml += (i < data.stars) ? '{star_gold}' : '{star_grey}';
            }}

            // 2. Create Host Container
            var host = document.createElement('div');
            host.id = 'praxis-clean-room';
            host.style.position = 'fixed';
            host.style.top = '50%';
            host.style.left = '50%';
            host.style.transform = 'translate(-50%, -50%)';
            host.style.zIndex = '999999';
            host.style.backgroundColor = 'transparent';
            document.body.appendChild(host);

            // 3. Create Card
            var card = document.createElement('div');
            card.style.width = '380px'; 
            card.style.backgroundColor = '#ffffff';
            card.style.borderRadius = '16px';
            card.style.boxShadow = '0 4px 20px rgba(0,0,0,0.15)';
            card.style.fontFamily = '"Segoe UI", Roboto, Arial, sans-serif';
            card.style.padding = '24px';
            card.style.boxSizing = 'border-box';
            card.style.display = 'flex';
            card.style.flexDirection = 'column';
            host.appendChild(card);

            // 4. Header
            var header = document.createElement('div');
            header.style.display = 'flex';
            header.style.alignItems = 'center';
            header.style.marginBottom = '12px';
            
            var img = document.createElement('img');
            img.src = data.avatar_src;
            img.style.width = '40px';
            img.style.height = '40px';
            img.style.borderRadius = '50%';
            img.style.marginRight = '12px';
            img.style.objectFit = 'cover';
            img.onerror = function() {{ this.src = 'https://lh3.googleusercontent.com/a/default-user=s40-p'; }};
            
            var meta = document.createElement('div');
            meta.style.display = 'flex';
            meta.style.flexDirection = 'column';
            
            var name = document.createElement('div');
            name.innerText = data.name;
            name.style.fontWeight = '600';
            name.style.fontSize = '15px';
            name.style.color = '#202124';
            
            var date = document.createElement('div');
            date.innerText = data.date;
            date.style.fontSize = '12px';
            date.style.color = '#70757A';
            
            meta.appendChild(name);
            meta.appendChild(date);
            header.appendChild(img);
            header.appendChild(meta);
            card.appendChild(header);

            // 5. Rating Row
            var ratingRow = document.createElement('div');
            ratingRow.style.display = 'flex';
            ratingRow.style.alignItems = 'center';
            ratingRow.style.marginBottom = '12px';
            ratingRow.innerHTML = starHtml;
            
            if (data.service) {{
                var service = document.createElement('span');
                service.innerText = data.service;
                service.style.fontSize = '12px';
                service.style.color = '#70757A';
                service.style.marginLeft = '8px';
                ratingRow.appendChild(service);
            }}
            card.appendChild(ratingRow);

            // 6. Body Text
            var body = document.createElement('div');
            body.innerText = data.text; 
            body.style.fontSize = '14px';
            body.style.lineHeight = '1.5';
            body.style.color = '#3C4043';
            body.style.marginBottom = '20px'; 
            
            body.style.display = '-webkit-box';
            body.style.webkitLineClamp = '7'; 
            body.style.webkitBoxOrient = 'vertical';
            body.style.overflow = 'hidden';
            card.appendChild(body);

            // 7. Footer
            var footer = document.createElement('div');
            footer.style.borderTop = '1px solid #F0F0F0';
            footer.style.paddingTop = '12px';
            footer.style.display = 'flex';
            footer.style.alignItems = 'center';
            
            var likeIcon = '<svg style="width:16px;height:16px;fill:#70757A;margin-right:6px" viewBox="0 0 24 24"><path d="M1 21h4V9H1v12zm22-11c0-1.1-.9-2-2-2h-6.31l.95-4.57.03-.32c0-.41-.17-.79-.44-1.06L14.17 1 7.59 7.59C7.22 7.95 7 8.45 7 9v10c0 1.1.9 2 2 2h9c.83 0 1.54-.5 1.84-1.22l3.02-7.05c.09-.23.14-.47.14-.73v-1.91l-.99-.01z"/></svg>';
            
            var helpfulText = document.createElement('span');
            helpfulText.innerHTML = likeIcon + ' Helpful';
            helpfulText.style.fontSize = '12px';
            helpfulText.style.color = '#70757A';
            helpfulText.style.display = 'flex';
            helpfulText.style.alignItems = 'center';
            
            footer.appendChild(helpfulText);
            card.appendChild(footer);
            
            return card;
        }})();
        """
        return js

    def capture(self, element, filepath):
        try:
            # 1. EXTRACT DATA
            name = "Google User"
            try: name = element.find_element(By.CSS_SELECTOR, ".d4r55").text
            except: pass
            
            avatar_src = ""
            try:
                avatar_elem = element.find_element(By.CSS_SELECTOR, "img.NBa7we")
                avatar_src = avatar_elem.get_attribute("src")
            except: pass
            
            date = ""
            try: date = element.find_element(By.CSS_SELECTOR, ".rsqaWe").text
            except: pass
            
            text = ""
            try:
                raw_text_elem = element.find_element(By.CSS_SELECTOR, ".wiI7pd")
                text = raw_text_elem.get_attribute("textContent").replace("\n", " ").strip()
            except: pass
            
            stars = 5
            try:
                star_elem = element.find_element(By.CSS_SELECTOR, "span[role='img']")
                stars = int(star_elem.get_attribute("aria-label").split()[0])
            except: pass
            
            service = ""
            try: service = element.find_element(By.CSS_SELECTOR, ".GHT2ce").text
            except: pass

            data = {
                "name": name,
                "avatar_src": avatar_src,
                "date": date,
                "text": text,
                "stars": stars,
                "service": service
            }

            # 2. INJECT CLONE (Safe JSON)
            js_builder = self._build_clean_card_js(data)
            self.driver.execute_script("window.praxisTarget = " + js_builder)
            
            time.sleep(0.5) 

            # 3. CAPTURE
            clone_element = self.driver.find_element(By.ID, "praxis-clean-room")
            clone_element.screenshot(filepath)
            
            # 4. CLEANUP
            self.driver.execute_script("document.getElementById('praxis-clean-room').remove();")
            
            return True
            
        except Exception as e:
            print(f"         [!] Screenshot Failed: {e}")
            try: self.driver.execute_script("if(document.getElementById('praxis-clean-room')) document.getElementById('praxis-clean-room').remove();")
            except: pass
            return False