#!/usr/bin/env python3
"""
bot.cogs.time - /time: current local time in a city or country

WHAT THIS FILE DOES:
  Adds /time [location] (default Bangkok). Asks the ipgeolocation timezone API and replies
  "🕓 In **City**, **Country**, it's currently `Weekday, Mon DD, HH:MM`".
  Answers are cached for 10 minutes in SQLite; server owners, admins and moderators skip the cache.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set LOCALTIME_API_KEY in .env.
  - CAN:  Change the cache duration (CACHE_TTL_SECONDS) or disable caching with CACHE_ENABLED=false.

AVAILABLE VARIABLES / EXPORTS:
  TimeCog(bot)          - the cog
  TimeCog.time_command  - the /time command
  CACHE_TTL_SECONDS     - 600
  setup(bot)            - registers the cog

EXAMPLE:
  In Discord, type: /time location: Tokyo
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

# Grab logging
import logging

# Grab datetime parsing
from datetime import datetime

# Grab discord
import discord

# Grab app_commands
from discord import app_commands

# Grab commands
from discord.ext import commands

# Grab the local time service
from bot.services.localtime import fetch_local_time

# Grab the shared error prefix
from bot.utils.messages import ERROR_MESSAGE

# Grab the privileged cache bypass rule
from bot.utils.permissions import is_cache_privileged

# Get a logger
logger = logging.getLogger("cocobot.cogs.time")

# Cache duration for time results (10 minutes, like v3.9.0)
CACHE_TTL_SECONDS = 600


# Define the time cog
class TimeCog(commands.Cog):
    """
    Cog with /time.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot.

        @param {commands.Bot} bot - The bot instance.
        """
        # Store the bot
        self.bot = bot

    # Define the /time command
    @app_commands.command(
        name="time", description="Get the current time at a certain city or country"
    )
    # Describe the option
    @app_commands.describe(
        location="The city or country for which to get the current time (Default: Bangkok)",
    )
    # Define the handler
    async def time_command(
        self, interaction: discord.Interaction, location: str = "Bangkok"
    ) -> None:
        """
        Replies with the current local time at a location.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {str} location - City or country (default Bangkok).
        @returns {None} Returns nothing.
        """
        # Build the cache key like v3.9.0
        cache_key = f"time:{location.lower()}"

        # Bypass the cache for privileged users if configured
        user_is_privileged = is_cache_privileged(
            interaction, self.bot.config.cache_bypass_privileged
        )

        # Try to fetch and format the time
        try:
            # Look in the cache unless the user is privileged
            cached_data = (
                None if user_is_privileged else await self.bot.cache.get(cache_key)
            )
            # Use cached data if present
            if cached_data:
                # Parse the cached JSON
                data = json.loads(cached_data)
            # Otherwise call the API
            else:
                # Fetch from ipgeolocation
                result = await fetch_local_time(
                    self.bot.api, self.bot.config.localtime_api_key, location
                )

                # v3.9.0 raised for HTTP errors (4xx or 5xx) and for network errors/timeouts
                if (
                    result.error in ("timeout", "network")
                    or result.status is None
                    or result.status >= 400
                ):
                    # Go to the error reply
                    raise LookupError(
                        f"time API failed: status={result.status} error={result.error}"
                    )
                # Invalid JSON also failed in v3.9.0
                if result.error == "json":
                    # Go to the error reply
                    raise LookupError("time API returned invalid JSON")

                # Use the response data
                data = result.data

                # Store the result in cache for 10 minutes
                await self.bot.cache.set(cache_key, json.dumps(data), CACHE_TTL_SECONDS)

            # Extract country from the response data
            country = data["geo"]["country"]

            # Get city from response data, fallback to location if not available
            city = data["geo"]["city"] or location

            # Parse the date_time string into a datetime object
            time = datetime.strptime(data["date_time"], "%Y-%m-%d %H:%M:%S")

            # Format the output message
            output = f"🕓 In **{city}**, **{country}**, it's currently `{time.strftime('%A, %b %d, %H:%M')}`"

            # Send the response
            await interaction.response.send_message(output)

        # Catch API failures and missing data
        except (LookupError, KeyError, TypeError, ValueError) as e:
            # Log the error
            logger.error(f"Error fetching time for {location}: {e}")

            # Send the v3.9.0 error message
            await interaction.response.send_message(
                f"{ERROR_MESSAGE} Couldn't find time for `{location}`. Maybe it's in a coconut timezone?"
            )


# Define the setup function
async def setup(bot: commands.Bot) -> None:
    """
    Adds the TimeCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(TimeCog(bot))
