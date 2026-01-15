import os
import sys
import re
import pandas as pd
import time
import random  # [PRAXIS ADDITION] Required for human variance
from datetime import datetime
from selenium import webdriver

sys.path.append(os.getcwd())
from modules.review_auditor import ReviewAuditor
from modules.stealth import Stealth
from modules.ghost_window import GhostWindow

INPUT_DIR = "input"
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def clean_name(name):
    # Truncate to 30 chars to prevent Windows Path Error
    cleaned = re.sub(r'[\\/*?:"<>|]', "", str(name)).replace(" ", "_").strip()
    return cleaned[:30]

def clean_url(url):
    """
    [PRAXIS SANITIZER]
    Fixes common Excel scraping errors:
    1. Removes whitespace.
    2. Fixes double protocols (http://http://).
    """
    url = str(url).strip()
    if url.startswith("http://http://"):
        url = url.replace("http://http://", "http://")
    if url.startswith("https://http://"):
        url = url.replace("https://http://", "http://")
    return url

def run_enrichment():
    print("[*] Spooling up Praxis V2 (HUMAN MODE)...")
    
    # 1. SETUP
    options = Stealth.get_stealth_options()
    options = GhostWindow.apply_phantom_args(options)
    
    # 2. LAUNCH
    driver = webdriver.Chrome(options=options)
    
    # 3. CLOAK
    ghost = GhostWindow(driver)
    ghost.engage_cloak()
    
    auditor = ReviewAuditor(driver)

    # [PRAXIS UPDATE]
    # We relax the batch size because we are sleeping heavily between rows.
    # The 'Batch' is now just a 'Coffee Break' every hour.
    BATCH_SIZE = 100 
    COOLDOWN_SEC = 300 # 5 Minute break every 100 leads
    total_processed_session = 0

    try:
        files = [f for f in os.listdir(INPUT_DIR) if f.endswith((".csv", ".xlsx"))]
        
        for filename in files:
            input_path = os.path.join(INPUT_DIR, filename)
            input_base_name = os.path.splitext(filename)[0] 
            safe_input_name = clean_name(input_base_name)
            
            print(f"\n[FILE] Loading: {filename}")
            
            try:
                data_map = {}
                if filename.endswith(".xlsx"):
                    data_map = pd.read_excel(input_path, sheet_name=None)
                else:
                    df = pd.read_csv(input_path)
                    sheet_name = filename.replace(".csv", "")[:30]
                    data_map = {sheet_name: df}

                for sheet_name, df in data_map.items():
                    print(f"\n   [>] Processing Sheet: {sheet_name}")
                    
                    if "Gmaps_URL" not in df.columns: continue

                    # INIT COLUMNS
                    cols = ["1 Star Reviews", "2 Star Reviews", "1 Star Reviews w/ Media", "2 Star Reviews w/ Media"]
                    for col in cols: 
                        if col not in df.columns: df[col] = 0
                    
                    if "Audit_Status" not in df.columns: df["Audit_Status"] = "Pending"
                    if "Evidence_Location" not in df.columns: df["Evidence_Location"] = ""

                    total = len(df)
                    safe_sheet = clean_name(sheet_name)
                    
                    timestamp = datetime.now().strftime("%Y%m%d")
                    output_filename = f"LEADS-{safe_input_name}-{safe_sheet}-{timestamp}.xlsx"
                    output_path = os.path.join(OUTPUT_DIR, output_filename)
                    evidence_root = os.path.join(OUTPUT_DIR, f"{safe_input_name}_Evidence")

                    for index, row in df.iterrows():
                        raw_url = row.get("Gmaps_URL")
                        name = row.get("BusinessName", "Unknown")
                        status = row.get("Audit_Status", "Pending")

                        url = clean_url(raw_url)

                        if pd.isna(url) or ("google" not in url and "g.page" not in url): 
                            continue
                            
                        if status != "Pending" and status != 0 and status != "Invalid_URL": 
                            continue

                        # [BATCH BREAK] The "Coffee Break"
                        if total_processed_session > 0 and total_processed_session % BATCH_SIZE == 0:
                            print(f"\n      [!] WORKER FATIGUE SIMULATION. Taking a break for {COOLDOWN_SEC}s...")
                            time.sleep(COOLDOWN_SEC)
                            print("      [*] BACK TO WORK...\n")

                        print(f"      [{index+1}/{total}] Auditing: {name}...")

                        safe_biz = clean_name(name)
                        biz_evidence_path = os.path.join(evidence_root, safe_sheet, safe_biz)
                        
                        # EXECUTE AUDIT
                        results = auditor.audit_listing(url, name, biz_evidence_path)
                        
                        total_processed_session += 1
                        
                        # UPDATE DATA
                        df.at[index, "1 Star Reviews"] = results["1 Star Reviews"]
                        df.at[index, "2 Star Reviews"] = results["2 Star Reviews"]
                        df.at[index, "1 Star Reviews w/ Media"] = results["1 Star Reviews w/ Media"]
                        df.at[index, "2 Star Reviews w/ Media"] = results["2 Star Reviews w/ Media"]
                        df.at[index, "Audit_Status"] = str(results["Status"])
                        
                        if results['1 Star Reviews w/ Media'] > 0 or results['2 Star Reviews w/ Media'] > 0:
                             df.at[index, "Evidence_Location"] = biz_evidence_path
                        else:
                             df.at[index, "Evidence_Location"] = "None"
                             if os.path.exists(biz_evidence_path) and not os.listdir(biz_evidence_path):
                                os.rmdir(biz_evidence_path)

                        if results['1 Star Reviews w/ Media'] > 0:
                            print(f"         [+] Evidence Saved: {biz_evidence_path}")

                        # AUTOSAVE
                        try:
                            df.to_excel(output_path, index=False)
                        except Exception as e:
                            print(f"         [!] Autosave Failed: {e}")

                        # [PRAXIS HUMAN HEARTBEAT]
                        # 1. Standard: 15s to 30s (Most common)
                        # 2. Distraction: 10% chance to wait 45s (Checking phone)
                        # 3. Burst: 10% chance to wait only 8s (Fast clicker)
                        
                        chance = random.random()
                        if chance > 0.90:
                            nap = random.uniform(35.0, 55.0) # Distraction
                            tag = "(Distraction)"
                        elif chance < 0.10:
                            nap = random.uniform(8.0, 12.0) # Burst
                            tag = "(Fast Mode)"
                        else:
                            nap = random.uniform(15.0, 30.0) # Standard Rhythm
                            tag = ""

                        print(f"      [~] Humanizing... Sleeping {nap:.1f}s {tag}")
                        time.sleep(nap)

            except Exception as e:
                print(f"   [!] Critical Error: {e}")

    finally:
        print("\n[*] Closing Driver...")
        driver.quit()

if __name__ == "__main__":
    run_enrichment()