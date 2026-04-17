# 📍 Solar Lead Scout

A Python-powered Discord bot that automates the discovery and tracking of high-quality leads for door-to-door solar sales.

---

## 🚀 Key Features

- **Zip Code Search**: Simply DM the bot a 5-digit zip code to trigger a lead search.
- **Smart Filtering**: Automatically excludes apartments, commercial properties, and lots to focus on viable residential prospects.
- **Google Sheets Integration**: 
  - **Auto-Categorization**: Creates a separate worksheet (tab) for each zip code.
  - **Strict Deduplication**: Automatically skips addresses already present in your sheet.
  - **Professional Formatting**: Applies currency formatting, bold headers, and custom data validation (Visited/Not Visited) to every sheet.
- **Discord Feedback**: Provides a rich embed report showing new leads added, duplicates skipped, and a quick link to the spreadsheet.

---

## 🛠️ Setup & Installation

### 1. Prerequisites
- **Python 3.10+**
- **Discord Bot Token**: Create one at the [Discord Developer Portal](https://discord.com/developers/applications).
- **Apify API Token**: Sign up for a free account at [Apify](https://apify.com) to access the Zillow scraper.
- **Google Cloud Credentials**: `credentials.json` and `token.json` for Google Sheets API access.

### 2. Configuration
Copy `.env.example` to `.env` and fill in your secrets:
```bash
DISCORD_BOT_TOKEN=your_token_here
APIFY_API_TOKEN=your_token_here
GOOGLE_SHEET_URL=your_google_sheet_url_here
SEARCH_RADIUS_MILES=10
DAYS_SINCE_SOLD=90
```

### 3. Installation
```bash
# Clone the repository
git clone https://github.com/yourusername/LeadScoutBot.git
cd LeadScoutBot

# Install dependencies
pip install -r requirements.txt

# Run the bot
python main.py
```

---

## 🎮 Commands

- **[Zip Code]**: Send any 5-digit zip code (e.g., `19104`) in a DM to the bot to start a search.
- **`!sheet <URL>`**: Dynamically update the Google Sheet URL where leads are sent.

---

## 📂 Project Structure

- `bot/`: Discord bot event handlers and command logic.
- `services/`:
  - `sheets_client.py`: Google Sheets API interactions and deduplication.
  - `real_estate_api.py`: Apify Zillow scraper integration.
  - `geocoder.py`: Zip code to coordinate conversion.
- `main.py`: Entry point for the application.
