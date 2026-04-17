"""
Solar Lead Scout â€” Real Estate Service (Apify)
Uses maxcopell/zillow-zip-search to find recently sold homes by zip code.
Actor docs: https://apify.com/maxcopell/zillow-zip-search
"""
import os
from datetime import datetime, timedelta
from apify_client import ApifyClient

APIFY_TOKEN     = os.getenv("APIFY_API_TOKEN", "")
DAYS_SINCE_SOLD = int(os.getenv("DAYS_SINCE_SOLD", "90"))

# Zillow ZIP Code Search Scraper â€” built for zip-based searches
ACTOR_ID = "maxcopell/zillow-zip-search"


def fetch_recently_sold(lat: float, lng: float, zip_codes: list[str] = []) -> list[dict]:
    """
    Use Apify's Zillow ZIP Code Search Scraper to find recently sold homes.
    zip_codes drives the actual search.
    """
    if not APIFY_TOKEN or APIFY_TOKEN == "PASTE_YOUR_APIFY_TOKEN_HERE":
        raise ValueError(
            "APIFY_API_TOKEN is not set in Solar_Lead_Scout/.env\n"
            "Get yours free at https://console.apify.com/account/integrations"
        )

    client = ApifyClient(APIFY_TOKEN)

    run_input = {
        "zipCodes": zip_codes,
        "type": "sold",       # "for_sale" | "for_rent" | "sold"
        "maxItems": 50,
    }

    print(f"  [Apify] Running {ACTOR_ID} for zips {zip_codes}...")
    run = client.actor(ACTOR_ID).call(run_input=run_input)
    dataset_id = run["defaultDatasetId"]
    print(f"  [Apify] Run complete. Dataset: {dataset_id}")

    cutoff = datetime.utcnow() - timedelta(days=DAYS_SINCE_SOLD)
    results = []

    for item in client.dataset(dataset_id).iterate_items():
        # zillow-zip-search returns address as a flat string: "123 Main St, City, ST Zip"
        address = (
            item.get("address")
            or item.get("streetAddress")
            or item.get("formattedAddress", "")
        )
        if isinstance(address, dict):
            street  = address.get("streetAddress", "")
            city    = address.get("city", "")
            state   = address.get("state", "")
            zipcode = address.get("zipcode", "")
        else:
            addr_str = str(address)
            # Parse "123 Main St, Bensalem, PA 19020" format
            parts = [p.strip() for p in addr_str.split(",")]
            street = parts[0] if parts else addr_str
            city   = parts[1] if len(parts) > 1 else item.get("city", "")
            # "PA 19020" -> state="PA", zip from it or use original
            state_zip = parts[2].strip() if len(parts) > 2 else ""
            state_parts = state_zip.split()
            zipcode = state_parts[1] if len(state_parts) > 1 else item.get("zipcode", "")
            
        # Read hdpData for precise home type and clean nested stats
        home_info = item.get("hdpData", {}).get("homeInfo", {})
        
        # Filter out apartments, multifamily, and lots
        home_type = home_info.get("homeType", "")
        if home_type in ["APARTMENT", "MULTI_FAMILY", "MANUFACTURED", "LOT", "COMMERCIAL"]:
            continue

        sold_date_str = (
            item.get("dateSold")
            or item.get("soldDate")
            or item.get("datePosted")
            or item.get("datePostedString", "")
        )
        try:
            sold_dt = datetime.fromisoformat(str(sold_date_str).replace("Z", ""))
            if sold_dt < cutoff:
                continue  # Too old
            sold_date_out = sold_dt.strftime("%Y-%m-%d")
        except Exception:
            sold_date_out = str(sold_date_str)[:10] if sold_date_str else ""

        # beds / baths often nested inside hdpData as pure integers
        beds = item.get("beds") or home_info.get("bedrooms", "")
        baths = item.get("baths") or home_info.get("bathrooms", "")

        # Always grab the unformatted numerical price to avoid 475K strings
        raw_price = item.get("unformattedPrice") or home_info.get("price") or item.get("price", "")
        
        # If the property is an Auction or the price is hidden, Zillow returns 0 or empty. 
        # Fallback to the Zestimate (which is what Zillow shows on their UI as "Est. $452,800")
        if not raw_price or str(raw_price) == "0":
            raw_price = home_info.get("zestimate") or home_info.get("taxAssessedValue") or 0

        if str(raw_price).isdigit() or isinstance(raw_price, (int, float)):
            price = int(float(raw_price))
        else:
            price = str(raw_price).replace("$", "").replace(",", "").strip()

        results.append({
            "address":   street,
            "city":      city,
            "zip_code":  zipcode,
            "beds":      beds,
            "baths":     baths,
            "price":     price,
        })

    return results

