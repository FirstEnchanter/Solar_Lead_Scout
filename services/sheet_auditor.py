import os
import gspread
from dotenv import load_dotenv

# Pathing
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_AG_ROOT = os.path.dirname(os.path.dirname(_THIS_DIR))
load_dotenv(os.path.join(_AG_ROOT, ".env"))

SHEET_URL = os.getenv("GOOGLE_SHEET_URL")

def get_scouted_zips():
    """
    Connects to the Google Sheet and returns a list of ZIP codes 
    that already have their own worksheets.
    """
    if not SHEET_URL:
        return []
        
    try:
        creds_path = os.path.join(_AG_ROOT, "credentials.json")
        token_path = os.path.join(_AG_ROOT, "token.json")
        
        gc = gspread.oauth(
            credentials_filename=creds_path,
            authorized_user_filename=token_path,
        )
        sh = gc.open_by_url(SHEET_URL)
        
        # We look for tabs named "Zip 12345"
        worksheets = sh.worksheets()
        zips = []
        for ws in worksheets:
            title = ws.title.strip()
            if title.startswith("Zip "):
                zip_val = title[4:].strip()
                if zip_val.isdigit():
                    zips.append(zip_val)
        return zips
    except Exception as e:
        print(f"Sheet Audit Error: {e}")
        return []

if __name__ == "__main__":
    print(f"Already Scouted: {get_scouted_zips()}")
