import ctypes
from ctypes import wintypes
import time

class GhostWindow:
    """
    [PRAXIS STEALTH]
    Manages the physical presence of the Chrome Window.
    Uses 'Fuzzy Beacon Strategy' with Polling to locate and cloak the window.
    """
    
    GWL_EXSTYLE = -20
    WS_EX_APPWINDOW = 0x00040000
    WS_EX_TOOLWINDOW = 0x00000080
    BEACON_STRING = "PRAXIS_CLOAK_TARGET" # The internal signal

    @staticmethod
    def apply_phantom_args(options):
        # Force Full HD rendering (crucial for Canvas Fingerprinting)
        options.add_argument("--window-size=1920,1080")
        # Banish to the void
        options.add_argument("--window-position=-30000,0")
        return options

    def __init__(self, driver):
        self.driver = driver

    def _find_window_by_partial_title(self, partial_title):
        """Scans all windows for a partial title match."""
        result_hwnd = None
        
        def callback(hwnd, extra):
            nonlocal result_hwnd
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
                if partial_title in buff.value:
                    result_hwnd = hwnd
                    return False # Stop enumeration
            return True
            
        ctypes.windll.user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, ctypes.POINTER(ctypes.c_void_p))(callback), None)
        return result_hwnd

    def engage_cloak(self):
        print(f"      [#] Engaging Cloak (Seeking Beacon)...")
        try:
            # 1. SET THE BEACON
            # We navigate to a blank page with our specific unique title
            self.driver.get(f"data:text/html,<title>{self.BEACON_STRING}</title>")
            
            # 2. SEEK THE BEACON (The Polling Loop)
            # We try for up to 10 seconds to find the window.
            # Windows needs a moment to register the title change.
            hwnd = None
            for i in range(10):
                hwnd = self._find_window_by_partial_title(self.BEACON_STRING)
                if hwnd:
                    break
                time.sleep(1) # Wait 1 second before retrying
            
            if not hwnd:
                print(f"      [!] Cloak Failed: Timed out looking for '{self.BEACON_STRING}'")
                return

            # 3. APPLY THE CLOAK
            style = ctypes.windll.user32.GetWindowLongA(hwnd, self.GWL_EXSTYLE)
            
            # Remove Taskbar Icon (AppWindow) | Add Hidden Attribute (ToolWindow)
            new_style = (style & ~self.WS_EX_APPWINDOW) | self.WS_EX_TOOLWINDOW
            
            ctypes.windll.user32.SetWindowLongA(hwnd, self.GWL_EXSTYLE, new_style)
            
            # 4. FORCE REDRAW
            ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0027) 
            
            print("      [#] CLOAK ACTIVE. Taskbar Icon Removed.")
            
        except Exception as e:
            print(f"      [!] Cloak Error: {e}")