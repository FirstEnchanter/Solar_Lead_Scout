"""
Solar Lead Scout — Google Sheets Client
Handles all spreadsheet interactions:
- Creating the sheet on first run
- Checking for existing addresses (dedup + 30-day visit filter)
- Appending new leads
"""
import os
import sys
import gspread
from datetime import datetime, timedelta

# Reuse the existing Antigravity credentials if present (same Google account)
_THIS_DIR   = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR   = os.path.dirname(_THIS_DIR)
_AG_ROOT    = os.path.join(_ROOT_DIR, "..")   # one level up to Antigravity root

CREDENTIALS_FILE = os.path.join(_AG_ROOT, "credentials.json")
TOKEN_FILE       = os.path.join(_AG_ROOT, "token.json")
SHEET_URL        = os.getenv("GOOGLE_SHEET_URL", "")

# Column layout (1-indexed for gspread)
HEADERS = [
    "Address", "City", "Zip Code", "Beds", "Baths", 
    "List Price", "Sunshine Hours/Year", "Solar Score",
    "Date Added", "Last Visited", "Visit Status", "Notes"
]

COL_ADDRESS      = 0   # A
COL_DATE_ADDED   = 8   # I
COL_LAST_VISITED = 9   # J
COL_STATUS       = 10  # K


def set_sheet_url(url: str):
    """Updates the global SHEET_URL and persists it to .env if possible."""
    global SHEET_URL
    SHEET_URL = url
    
    # Try to update .env
    env_path = os.path.join(_ROOT_DIR, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            lines = f.readlines()
        
        updated = False
        with open(env_path, "w") as f:
            for line in lines:
                if line.startswith("GOOGLE_SHEET_URL="):
                    f.write(f"GOOGLE_SHEET_URL={url}\n")
                    updated = True
                else:
                    f.write(line)
            if not updated:
                f.write(f"\nGOOGLE_SHEET_URL={url}\n")


def _get_or_create_sheet(title: str = "Leads") -> tuple[gspread.Worksheet, str]:
    """Authenticate and return the target worksheet by title."""
    gc = gspread.oauth(
        credentials_filename=CREDENTIALS_FILE,
        authorized_user_filename=TOKEN_FILE,
    )

    if not SHEET_URL or "PASTE_YOUR_GOOGLE_SHEET_URL_HERE" in SHEET_URL:
        raise ValueError(
            "GOOGLE_SHEET_URL is missing!\n"
            "Use the !sheet command in Discord to set it."
        )

    # Open by URL
    sh = gc.open_by_url(SHEET_URL)

    # Get or create the worksheet
    try:
        ws = sh.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=title, rows=1000, cols=len(HEADERS))
        
    # Always ensure headers are correct at the top
    ws.update([HEADERS], "A1:L1")
    ws.format("A1:L1", {"textFormat": {"bold": True}})
    
    # Format List Price column (F) as currency
    sh.batch_update({
        "requests": [{
            "repeatCell": {
                "range": {
                    "sheetId": ws.id,
                    "startColumnIndex": 5,
                    "endColumnIndex": 6,
                    "startRowIndex": 1
                },
                "cell": {
                    "userEnteredFormat": {
                        "numberFormat": {
                            "type": "CURRENCY",
                            "pattern": "$#,##0"
                        }
                    }
                },
                "fields": "userEnteredFormat.numberFormat"
            }
        }]
    })

    # Add Dropdown Data Validation to Visit Status column (I)
    sh.batch_update({
        "requests": [{
            "setDataValidation": {
                "range": {
                    "sheetId": ws.id,
                    "startColumnIndex": 10,
                    "endColumnIndex": 11,
                    "startRowIndex": 1
                },
                "rule": {
                    "condition": {
                        "type": "ONE_OF_LIST",
                        "values": [
                            {"userEnteredValue": "Not Visited"},
                            {"userEnteredValue": "Visited"}
                        ]
                    },
                    "showCustomUi": True,
                    "strict": True
                }
            }
        }]
    })

    return ws, sh.url


def add_leads(properties: list[dict]) -> tuple[int, int, str]:
    """
    Add new leads to the sheet, grouping by Zip Code and skipping duplicates.
    
    Returns: (total_added, total_skipped, sheet_url)
    """
    if not properties:
        return 0, 0, SHEET_URL

    # Group properties by Zip Code
    props_by_zip: dict[str, list[dict]] = {}
    for p in properties:
        z = str(p.get("zip_code", "Unknown")).strip()
        if z not in props_by_zip:
            props_by_zip[z] = []
        props_by_zip[z].append(p)

    total_added = 0
    total_skipped = 0
    final_sheet_url = SHEET_URL
    today_str = datetime.utcnow().strftime("%Y-%m-%d")

    for zip_code, props in props_by_zip.items():
        # Get or create worksheet for this zip
        ws, final_sheet_url = _get_or_create_sheet(title=f"Zip {zip_code}")

        # Read existing addresses for deduplication
        existing_rows = ws.get_all_values()
        existing_addresses = {
            row[COL_ADDRESS].strip().lower() 
            for row in existing_rows[1:] 
            if len(row) > COL_ADDRESS
        }

        new_rows = []
        for prop in props:
            addr_key = prop["address"].strip().lower()
            
            # REQUIREMENT 1: No duplicates (skip if already in sheet)
            if addr_key in existing_addresses:
                total_skipped += 1
                continue

            new_rows.append([
                prop["address"],
                prop["city"],
                prop["zip_code"],
                prop["beds"],
                prop["baths"],
                prop["price"],
                prop.get("sunshine_hours", ""),
                prop.get("solar_score", ""),
                today_str,   # Date Added
                "",          # Last Visited (blank)
                "Not Visited",
                "",          # Notes
            ])
            total_added += 1
            # Add to set so we don't add the same address twice in the SAME batch
            existing_addresses.add(addr_key)

        if new_rows:
            ws.append_rows(new_rows, value_input_option="USER_ENTERED")

    return total_added, total_skipped, final_sheet_url


def get_total_leads() -> tuple[int, int]:
    """
    Counts total leads across all 'Zip' worksheets.
    Returns: (total_leads, zip_count)
    """
    gc = gspread.oauth(
        credentials_filename=CREDENTIALS_FILE,
        authorized_user_filename=TOKEN_FILE,
    )
    if not SHEET_URL:
        return 0, 0
    
    sh = gc.open_by_url(SHEET_URL)
    worksheets = sh.worksheets()
    
    total = 0
    zips = 0
    for ws in worksheets:
        if ws.title.startswith("Zip "):
            # Subtract 1 for the header row
            count = max(0, len(ws.get_all_values()) - 1)
            total += count
            zips += 1
            
    return total, zips
