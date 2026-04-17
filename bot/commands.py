"""
Residential Lead Scout — Bot Command Handler
Listens for DMs containing a 5-digit zip code and runs the full lead pipeline.
"""
import re
import asyncio
import sys
import os
import discord
from discord.ext import commands

from services.geocoder      import zip_to_coords
from services.real_estate_api import fetch_recently_sold
from services.sheets_client   import add_leads, set_sheet_url, get_total_leads
from services.query_parser    import parse_search_query
from services.solar_vetting   import get_solar_potential
from services.sheet_auditor   import get_scouted_zips
from services.quota_service   import can_call_api, get_next_reset_date

ZIP_PATTERN = re.compile(r"^\s*(\d{5})\s*$")


def make_success_embed(zip_code: str, added: int, skipped: int, sheet_url: str, leads: list[dict]) -> discord.Embed:
    """Creates a rich Discord embed for a successful search."""
    embed = discord.Embed(
        title=f"📍 Lead Search — Zip Code {zip_code}",
        color=0x2ECC71,  # Green
    )
    embed.add_field(name="✅ New Leads Added", value=str(added), inline=True)
    embed.add_field(name="⏭️ Skipped (Duplicate)", value=str(skipped), inline=True)
    embed.add_field(name="📊 View Sheet", value=f"[Open Google Sheet]({sheet_url})", inline=False)

    if leads:
        preview_lines = []
        for prop in leads[:5]:   # Show max 5 in Discord to keep it clean
            price = f"${int(prop['price']):,}" if str(prop.get("price", "")).isdigit() else prop.get("price", "N/A")
            preview_lines.append(
                f"• **{prop['address']}**, {prop['city']}\n"
                f"  {price} · {prop['beds']}bd/{prop['baths']}ba"
            )
        embed.add_field(
            name=f"🏠 New Leads Preview (showing {min(len(leads), 5)} of {added})",
            value="\n".join(preview_lines) or "—",
            inline=False,
        )

    embed.set_footer(text="Residential Lead Scout · !stats | !limit <mi> | !sheet <url>")
    return embed


def make_error_embed(title: str, message: str) -> discord.Embed:
    embed = discord.Embed(title=f"⚠️ {title}", description=message, color=0xE74C3C)
    embed.set_footer(text="Solar Lead Scout")
    return embed


def register_events(bot: commands.Bot):
    """Registers the DM listener on the bot."""

    @bot.event
    async def on_message(message: discord.Message):
        # Ignore messages from the bot itself
        if message.author == bot.user:
            return

        # Standard checks for both DMs and Server Channels
        content = message.content.strip()

        # If we are in a server channel, only respond if it looks like a command or a zip
        if not isinstance(message.channel, discord.DMChannel):
            if not content.startswith("!") and not ZIP_PATTERN.match(content):
                return

        # Handle !sheet command
        if content.startswith("!sheet "):
            url = content[7:].strip()
            if not url.startswith("https://docs.google.com/spreadsheets/"):
                await message.channel.send(embed=make_error_embed("Invalid URL", "Please provide a valid Google Sheets URL."))
                return
            
            try:
                set_sheet_url(url)
                await message.channel.send("✅ **Google Sheet URL updated!** New leads will be sent to this sheet.")
            except Exception as e:
                await message.channel.send(embed=make_error_embed("Error", f"Could not update sheet URL: {e}"))
            return

            return

        # Handle !stop command
        if content.lower() == "!stop":
            try:
                if await bot.is_owner(message.author):
                    await message.channel.send("🛑 **Shutting down System Node...** The command box will now close.")
                    await asyncio.sleep(1)
                    await bot.close()
                    sys.exit(0)
                else:
                    await message.channel.send("⛔ **Access Denied.** Only the System Admin can stop this bot.")
            except Exception as e:
                print(f"Error checking owner during !stop: {e}")
            return

        # Handle !search command (Natural Language)
        if content.startswith("!search "):
            query_str = content[8:].strip()
            async with message.channel.typing():
                try:
                    # 1. Parse NL Query
                    params = await asyncio.to_thread(parse_search_query, query_str)
                    location = params.get("location", "Search Area")
                    zip_codes = params.get("zip_codes", [])
                    max_price = params.get("max_price")
                    
                    if not zip_codes:
                        await message.channel.send(embed=make_error_embed("No Zip Codes", f"Could not find any neighborhoods matching '{location}'."))
                        return

                    # 2. Sequential Audit (MAXIMIZE API EFFICIENCY)
                    scouted = await asyncio.to_thread(get_scouted_zips)
                    available_zips = [z for z in zip_codes if z not in scouted]
                    
                    if not available_zips:
                        await message.channel.send(f"✅ **Mission Accomplished!** All neighborhoods in **{location}** have already been scouted.")
                        return
                    
                    # Select ONLY ONE zip code for this search
                    target_zip = available_zips[0]
                    await message.channel.send(f"🔍 **Strategic Search:** Selecting neighborhood / zip `{target_zip}` from {len(available_zips)} remaining areas in {location}.")

                    # 3. Fetch Listing (Single Zip now)
                    all_listings = await asyncio.to_thread(fetch_recently_sold, 0, 0, [target_zip])
                    
                    # 4. Filter by Price
                    if max_price:
                        all_listings = [p for p in all_listings if isinstance(p['price'], (int, float)) and p['price'] <= max_price]
                    
                    if not all_listings:
                        await message.channel.send(embed=make_error_embed("No Results", f"No houses found in `{target_zip}` within the requested price range."))
                        return

                    # 5. Quota Check
                    allowed, current, rem = await asyncio.to_thread(can_call_api)
                    if not allowed:
                        reset_date = get_next_reset_date()
                        quota_msg = f"⚠️ **Hard Limit Reached!** You have sent {current} Solar API calls this month.\n\nNext Reset: **{reset_date}**"
                        await message.channel.send(embed=make_error_embed("Quota Guard", quota_msg))
                        return

                    await message.channel.send(f"🏠 **Found {len(all_listings)} potential homes.** Applying System Quota Guard (Balance: {rem}).")

                    # 6. Solar Vetting (Enrich Top 10)
                    final_leads = all_listings[:10] # Reduced to 10 for efficiency
                    for lead in final_leads:
                        # Check quota per call in loop
                        allowed, _, _ = await asyncio.to_thread(can_call_api, increment=1)
                        if not allowed:
                            await message.channel.send("🚧 **Soft Limit Hit mid-run.** Processing remaining leads without solar scores.")
                            break
                            
                        full_addr = f"{lead['address']}, {lead['city']}, {lead['zip_code']}"
                        solar_data = await asyncio.to_thread(get_solar_potential, full_addr)
                        lead.update(solar_data)

                    # 7. Save to Sheets
                    added, skipped, sheet_url = await asyncio.to_thread(add_leads, final_leads)
                    
                    # 8. Respond
                    embed = make_success_embed(f"{target_zip} (Next Area)", added, skipped, sheet_url, final_leads[:added])
                    if os.getenv("GOOGLE_MAPS_API_KEY") is None:
                        embed.set_footer(text="⚠️ Solar API Key missing. Using simulated scores.")
                    await message.channel.send(embed=embed)
                    
                except Exception as e:
                    await message.channel.send(embed=make_error_embed("Search Error", f"Something went wrong while processing your query: {e}"))
            return

        # Handle !stats command
        if content.lower() == "!stats":
            async with message.channel.typing():
                try:
                    total, zip_count = await asyncio.to_thread(get_total_leads)
                    stats_embed = discord.Embed(
                        title="📊 Cumulative Ecosystem Statistics",
                        color=0x3498db # Blue
                    )
                    stats_embed.add_field(name="📦 Total Leads Collected", value=f"**{total:,}**", inline=False)
                    stats_embed.add_field(name="📍 Markets covered", value=f"**{zip_count}** Zip Codes", inline=False)
                    stats_embed.set_footer(text="Solar Lead Scout · Data pulled from Google Sheets")
                    await message.channel.send(embed=stats_embed)
                except Exception as e:
                    await message.channel.send(embed=make_error_embed("Stats Error", f"Could not retrieve totals: {e}"))
            return

        # Handle !limit command
        if content.lower().startswith("!limit "):
            try:
                parts = content.split()
                if len(parts) < 2: raise ValueError()
                miles = int(parts[1])
                os.environ["SEARCH_RADIUS_MILES"] = str(miles)
                await message.channel.send(f"🎯 **Search limit updated!** Radius set to `{miles} miles`. *(Note: This applies to future coordinate-based searches)*")
            except:
                await message.channel.send(embed=make_error_embed("Invalid Limit", "Please provide a number: `!limit 15`"))
            return

        # ZIP Pattern matching for legacy/direct ZIP entry
        match = ZIP_PATTERN.match(content)
        if not match:
            # If it's not a zip and not a command, ignore
            if len(content) == 5 and content.isdigit():
                pass # continue to zip processing
            else:
                return

        zip_code = match.group(1) if match else content

        # Typing indicator while working
        async with message.channel.typing():
            # 1. Geocode
            coords = zip_to_coords(zip_code)
            if not coords:
                await message.channel.send(
                    embed=make_error_embed("Invalid Zip Code", f"`{zip_code}` could not be resolved to a location.")
                )
                return

            lat, lng = coords

            # 2. Fetch listings
            try:
                properties = await asyncio.to_thread(fetch_recently_sold, lat, lng, [zip_code])
            except Exception as e:
                await message.channel.send(
                    embed=make_error_embed("API Error", f"Could not fetch listings: {e}")
                )
                return

            if not properties:
                await message.channel.send(
                    embed=make_error_embed(
                        "No Results",
                        f"No recently sold homes found within 10 miles of `{zip_code}`."
                    )
                )
                return

            # 3. Write to Google Sheets
            try:
                added, skipped, sheet_url = await asyncio.to_thread(add_leads, properties)
            except Exception as e:
                await message.channel.send(
                    embed=make_error_embed("Sheets Error", f"Could not update Google Sheet: {e}")
                )
                return

        # 4. Respond
        new_leads = [p for p in properties][:added]
        embed = make_success_embed(zip_code, added, skipped, sheet_url, new_leads)
        await message.channel.send(embed=embed)

        # Also process any slash commands
        await bot.process_commands(message)
