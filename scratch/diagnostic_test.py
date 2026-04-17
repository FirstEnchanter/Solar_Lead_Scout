import asyncio
import os
import sys
from dotenv import load_dotenv

# Pathing setup
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJ_ROOT = os.path.dirname(_THIS_DIR)
sys.path.append(_PROJ_ROOT)

load_dotenv(os.path.join(_PROJ_ROOT, ".env"))

from services.query_parser import parse_search_query
from services.real_estate_api import fetch_recently_sold
from services.solar_vetting import get_solar_potential
from services.sheets_client import add_leads

async def run_diagnostic(query_str):
    print(f"--- DIAGNOSTIC START: '{query_str}' ---")
    
    try:
        # 1. Parse Query
        print("[1/4] Parsing Query via OpenAI...")
        params = parse_search_query(query_str)
        location = params.get("location", "Unknown")
        zip_codes = params.get("zip_codes", [])
        max_price = params.get("max_price")
        print(f"      Target Location: {location}")
        print(f"      Found Zips: {zip_codes}")
        
        if not zip_codes:
            print("FAILED: No zip codes parsed.")
            return

        # 2. Fetch Real Estate (Single Zip for test)
        target_zip = zip_codes[0]
        print(f"[2/4] Fetching Listings for Zip {target_zip} via Apify...")
        # Note: We pass 0,0 because this scraper is zip-based now
        listings = fetch_recently_sold(0, 0, [target_zip])
        
        if max_price:
            listings = [p for p in listings if isinstance(p['price'], (int, float)) and p['price'] <= max_price]
        
        print(f"      Found {len(listings)} listings.")
        if not listings:
            print("INFO: No listings found in the specified price range.")
            return

        # 3. Solar Vetting (Top 3 for test)
        print("[3/4] Enrichment: Solar Vetting (Top 3)...")
        test_leads = listings[:3]
        for lead in test_leads:
            full_addr = f"{lead['address']}, {lead['city']}, {lead['zip_code']}"
            solar = get_solar_potential(full_addr)
            lead.update(solar)
            print(f"      {lead['address']} -> Solar Score: {lead.get('solar_score', 'N/A')}")

        # 4. Sheets Integration
        print("[4/4] Writing to Google Sheets...")
        added, skipped, url = add_leads(test_leads)
        print(f"      Success! Added: {added}, Skipped: {skipped}")
        print(f"      Sheet URL: {url}")
        
        print("\n--- DIAGNOSTIC COMPLETE: SUCCESS ---")
        
    except Exception as e:
        print(f"\n--- DIAGNOSTIC FAILED ---")
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_query = "Find houses in Chesapeake 200-350k with good sun"
    if len(sys.argv) > 1:
        test_query = " ".join(sys.argv[1:])
    
    asyncio.run(run_diagnostic(test_query))
