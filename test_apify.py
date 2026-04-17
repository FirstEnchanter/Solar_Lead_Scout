import os, sys

# Ensure we can import from Solar_Lead_Scout and its services
BOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BOT_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BOT_DIR, ".env"))

from services.geocoder import zip_to_coords
from services.real_estate_api import fetch_recently_sold

zip_code = "19020"
print(f"[1] Geocoding {zip_code}...")
coords = zip_to_coords(zip_code)
print(f"    -> {coords}")

print("[2] Calling Apify Zillow scraper (takes ~30-60s)...")
results = fetch_recently_sold(coords[0], coords[1], zip_code)
print(f"    -> {len(results)} recently sold homes found")

for r in results[:3]:
    print(f"       {r['address']}, {r['city']} {r['state']} | Sold: {r['sold_date']} | {r['beds']}bd/{r['baths']}ba | ${r['price']}")

print("[3] DONE")

