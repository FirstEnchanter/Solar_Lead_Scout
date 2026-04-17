"""
Residential Lead Scout â€” Main Entry Point
"""
import os
import sys
import discord
from discord.ext import commands
from dotenv import load_dotenv

# Force UTF-8 output so emojis don't crash on Windows cp1252 terminals
sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)

# Load environment variables from .env
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

# Import System Guardian
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_SCRIPTS = os.path.join(ROOT_DIR, "04_Agent_Core", "scripts")
if ROOT_SCRIPTS not in sys.path:
    sys.path.append(ROOT_SCRIPTS)

try:
    import guardian
except ImportError:
    guardian = None

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
if not TOKEN or TOKEN == "PASTE_YOUR_BOT_TOKEN_HERE":
    print("ERROR: DISCORD_BOT_TOKEN is not set in your .env file.")
    print("Open Solar_Lead_Scout/.env and paste your bot token.")
    sys.exit(1)

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.dm_messages = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Register commands/events
from bot.commands import register_events
register_events(bot)

@bot.event
async def on_ready():
    print("=" * 50)
    print("[ONLINE] Residential Lead Scout is running!")
    print(f"   Bot: {bot.user} (ID: {bot.user.id})")
    print("   DM me a zip code to find leads!")
    print("=" * 50)

if __name__ == "__main__":
    try:
        bot.run(TOKEN)
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
        if guardian:
            guardian.report_error("LeadScoutBot", str(e))
        sys.exit(1)

