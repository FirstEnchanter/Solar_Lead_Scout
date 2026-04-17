import os
import requests
from dotenv import load_dotenv

# Pathing setup
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_AG_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
load_dotenv(os.path.join(_AG_ROOT, ".env"))

SOLAR_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY") # Shared with Maps usually

def get_solar_potential(address: str):
    """
    Fetches solar potential data from the Google Solar API.
    Returns: { 'sunshine_hours': int, 'panel_capacity': int, 'score': float }
    """
    if not SOLAR_API_KEY:
        # Fallback to simulated data if no key is provided (for testing baseline)
        return {
            "sunshine_hours": "KEY_MISSING",
            "max_panels": 0,
            "solar_score": 0.0
        }

    # 1. Geocode address to lat/lng (Internal Google call)
    # 2. Call buildingInsights:findClosest
    base_url = "https://solar.googleapis.com/v1/buildingInsights:findClosest"
    params = {
        "location.address": address,
        "key": SOLAR_API_KEY
    }
    
    try:
        response = requests.get(base_url, params=params, timeout=10)
        data = response.json()
        
        if "solarPotential" in data:
            potential = data["solarPotential"]
            sun_hours = potential.get("maxSunshineHoursPerYear", 0)
            max_panels = potential.get("maxArrayPanelsCount", 0)
            
            # Simple scoring: 1500+ hours is "High", < 800 is "Low"
            score = min(100.0, (sun_hours / 1500.0) * 100)
            
            return {
                "sunshine_hours": sun_hours,
                "max_panels": max_panels,
                "solar_score": round(score, 1)
            }
    except Exception as e:
        print(f"Solar API Error for {address}: {e}")
        
    return {"sunshine_hours": 0, "max_panels": 0, "solar_score": 0.0}

if __name__ == "__main__":
    # Test with a known sunny area if key exists
    res = get_solar_potential("123 Main St, Chesapeake, VA")
    print(res)
