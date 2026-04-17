import os
import json
from datetime import datetime

# Pathing
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_THIS_DIR)
DATA_DIR = os.path.join(_PROJECT_ROOT, "data")
USAGE_FILE = os.path.join(DATA_DIR, "api_usage.json")

# Safety Cap (Monthly)
SAFE_MONTHLY_LIMIT = 500 

def _ensure_data_dir():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

def _load_usage():
    _ensure_data_dir()
    if not os.path.exists(USAGE_FILE):
        return {"month": datetime.now().strftime("%Y-%m"), "count": 0}
    
    with open(USAGE_FILE, "r") as f:
        data = json.load(f)
        
    # Check for month reset
    current_month = datetime.now().strftime("%Y-%m")
    if data.get("month") != current_month:
        data = {"month": current_month, "count": 0}
        _save_usage(data)
        
    return data

def _save_usage(data):
    with open(USAGE_FILE, "w") as f:
        json.dump(data, f, indent=2)

def can_call_api(increment=0):
    """
    Checks if we are within the monthly quota.
    Optional: increment the count in the same call.
    Returns: (allowed: bool, current_count: int, remaining: int)
    """
    usage = _load_usage()
    
    if increment > 0:
        usage["count"] += increment
        _save_usage(usage)
        
    allowed = usage["count"] < SAFE_MONTHLY_LIMIT
    remaining = max(0, SAFE_MONTHLY_LIMIT - usage["count"])
    
    return allowed, usage["count"], remaining

def get_next_reset_date():
    """Returns the 1st of the next month."""
    now = datetime.now()
    if now.month == 12:
        return datetime(now.year + 1, 1, 1).strftime("%Y-%m-%d")
    return datetime(now.year, now.month + 1, 1).strftime("%Y-%m-%d")

if __name__ == "__main__":
    # Test
    ok, count, rem = can_call_api(increment=1)
    print(f"Usage: {count}/{SAFE_MONTHLY_LIMIT}. Allowed: {ok}. Next reset: {get_next_reset_date()}")
