#!/usr/bin/env python3
"""
bot.cogs.pollution - /pollution: air quality (AQI) of a city

WHAT THIS FILE DOES:
  Adds /pollution [city]. If no city is given, the channel decides (e.g. #chiang-mai), otherwise Bangkok.
  Uses the WAQI API and replies with the AQI, a coloured circle, a coconut-flavoured comment and
  how long ago the data was updated. Results are cached for 10 minutes in SQLite;
  server owners, admins and moderators skip the cache.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set ACQIN_API_KEY in .env (WAQI token).
  - CAN:  Map more channels to cities in bot/utils/locations.py.

AVAILABLE VARIABLES / EXPORTS:
  PollutionCog(bot)               - the cog
  PollutionCog.pollution_command  - the /pollution command
  CACHE_TTL_SECONDS               - 600
  setup(bot)                      - registers the cog

EXAMPLE:
  In Discord, type: /pollution city: Chiang Mai
"""

# MIT License
#
# Copyright (c) 2024-2027 Kolja Nolte
# https://gitlab.com/thailand-discord/bots/cocobot
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so. See `LICENSE` for more details.
#
# Author:   Kolja Nolte
# Email:    kolja.nolte@gmail.com
# Date:     2024-2027
# Package:  cocobot
# Docs:     https://docs.yanawa.io/cocostarter

# Make modern type hints (like "str | None") work the same on Python 3.10 through 3.15+
from __future__ import annotations

# Grab JSON for cached data
import json

# Grab datetime helpers
from datetime import datetime

# Grab the Bangkok time zone
from zoneinfo import ZoneInfo

# Grab discord
import discord

# Grab app_commands
from discord import app_commands

# Grab commands
from discord.ext import commands

# Grab the pollution service
from bot.services.pollution import fetch_pollution

# Grab the channel -> city resolver
from bot.utils.locations import resolve_channel_location

# Grab the shared error prefix
from bot.utils.messages import ERROR_MESSAGE

# Grab the privileged cache bypass rule
from bot.utils.permissions import is_cache_privileged

# Grab the human-readable time formatter
from bot.utils.timeformat import naturaltime

# Cache duration for pollution results (10 minutes, like v3.9.0)
CACHE_TTL_SECONDS = 600


# Define the pollution cog
class PollutionCog(commands.Cog):
    """
    Cog with /pollution, showing up-to-date pollution data and AQI for a city.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot.

        @param {commands.Bot} bot - The bot instance.
        """
        # Store the bot
        self.bot = bot

    # Define the slash command
    @app_commands.command(
        name="pollution",
        description="Shows up-to-date pollution data and AQI in the specified city",
    )
    # Describe the option
    @app_commands.describe(
        city="The city to check the pollution data for (defaults to the channel's city, or Bangkok)"
    )
    # Define the handler
    async def pollution_command(
        self, interaction: discord.Interaction, city: str | None = None
    ) -> None:
        """
        Replies with the AQI of a city.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {str|None} city - The city, or None to infer it from the channel.
        @returns {None} Returns nothing.
        """
        # Infer the city from the channel if omitted
        if city is None:
            # Resolve from channel ID/name
            city = resolve_channel_location(interaction)

        # Build the cache key
        cache_key = f"pollution:{city.lower()}"

        # Bypass the cache for privileged users if configured
        user_is_privileged = is_cache_privileged(
            interaction, self.bot.config.cache_bypass_privileged
        )

        # Try the lookup
        try:
            # Read the cache unless privileged
            cached_data = (
                None if user_is_privileged else await self.bot.cache.get(cache_key)
            )
            # Use cached data if present
            if cached_data:
                # Parse it
                data = json.loads(cached_data)
            # Otherwise call the API
            else:
                # Fetch from WAQI
                result = await fetch_pollution(
                    self.bot.api, self.bot.config.acqin_api_key, city
                )
                # Network errors went to the generic handler in v3.9.0
                if result.error in ("timeout", "network") or result.status is None:
                    # Raise to reach the generic error message
                    raise ConnectionError(f"pollution API unreachable: {result.error}")
                # Check if the response was successful
                if result.status != 200:
                    # Send an error message if the request failed
                    await interaction.response.send_message(
                        f"{ERROR_MESSAGE} Looks like there's been some connection error. Give it another shot."
                    )
                    # Stop
                    return
                # Invalid JSON raised in v3.9.0
                if result.error == "json":
                    # Raise to reach the generic error message
                    raise ValueError("pollution API returned invalid JSON")
                # Use the response data
                data = result.data

                # Check if the API returned a successful status
                if data["status"] != "ok":
                    # Send an error message if the city name is incorrect
                    await interaction.response.send_message(
                        f'{ERROR_MESSAGE} Check your spelling of "{city}" and give it another shot.'
                    )
                    # Stop
                    return
                # Store the successful data in cache for 10 minutes
                await self.bot.cache.set(cache_key, json.dumps(data), CACHE_TTL_SECONDS)

            # Extract the main data from the response
            data = data["data"]

            # Get the AQI value from the data
            aqi = data["aqi"]

            # Get the city name from the data
            city = data["city"]["name"]

            # Calculate how long ago the data was updated
            parsed_time = datetime.fromisoformat(data["time"]["iso"])
            # Current Bangkok time
            bangkok_now = datetime.now(ZoneInfo("Asia/Bangkok"))
            # Difference
            time_diff = bangkok_now - parsed_time

            # Force "ago" by using absolute value if time difference is negative
            updated_ago = naturaltime(abs(time_diff.total_seconds()))

            # Construct the base output message with AQI value
            pre_output = f"The PM2.5 level in **{city}** is at `{aqi}` **AQI**."

            # Determine the appropriate emoji and message based on AQI level
            if aqi <= 50:
                # Good air
                emoji, message = (
                    "🟢",
                    "The air is so clean, it's like a vacuum sealed coconut fresh off the tree. August Engelhardt would be proud (and probably try to worship it, too).",
                )
            # Moderate
            elif aqi <= 100:
                # Decent air
                emoji, message = (
                    "🟡",
                    "Decent air. Like a coconut: refreshing, but not life-changing.",
                )
            # Unhealthy for sensitive groups
            elif aqi <= 150:
                # Not great
                emoji, message = (
                    "🟠",
                    "Not great, not terrible. Stay in, unless you fancy a diet of delusions. Wear a mask.",
                )
            # Unhealthy
            elif aqi <= 200:
                # Bad
                emoji, message = (
                    "🔴",
                    "Unhealthy. Breathing's like Engelhardt's coconut-only dreams. Wear a mask - and, no, it's not \"infringing on your freedom.\"",
                )
            # Worse
            else:
                # Apocalypse
                emoji, message = (
                    "⚫️",
                    "Apocalypse air! Even Engelhardt's coconuts couldn't save this. Mask up, or you'll be seeing coconuts soon.",
                )

            # Combine all elements into the final output message
            output = f"{emoji} {pre_output} {message} (Last checked: {updated_ago})"

            # Send the final message
            await interaction.response.send_message(output)

        # Handle any unexpected errors
        except (
            discord.DiscordException,
            OSError,
            RuntimeError,
            ValueError,
            KeyError,
            TypeError,
            TimeoutError,
        ) as e:
            # Build the error message
            output = f"{ERROR_MESSAGE} An error occurred while fetching pollution data: {e!s}"
            # Send it
            if interaction.response.is_done():
                # Follow-up
                await interaction.followup.send(output)
            # Otherwise normal reply
            else:
                # Reply
                await interaction.response.send_message(output)


# Define the setup function
async def setup(bot: commands.Bot) -> None:
    """
    Adds the PollutionCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(PollutionCog(bot))
