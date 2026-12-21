#!/usr/bin/env python3
"""
bot.cogs.exchangerate - /exchangerate: convert between two currencies

WHAT THIS FILE DOES:
  Adds /exchangerate [from_currency] [to_currency] [amount] (defaults USD, THB, 1).
  Uses currencyapi.com and replies "💰 `1` **USD** is currently `35.1` **THB** (Updated: ...)".
  Rates are cached for 10 minutes in SQLite; server owners, admins and moderators skip the cache.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set CURRENCYAPI_API_KEY in .env.
  - CAN:  Change the cache duration (CACHE_TTL_SECONDS).

AVAILABLE VARIABLES / EXPORTS:
  ExchangerateCog(bot)                  - the cog
  ExchangerateCog.exchangerate_command  - the /exchangerate command
  CACHE_TTL_SECONDS                     - 600
  setup(bot)                            - registers the cog

EXAMPLE:
  In Discord, type: /exchangerate from_currency: EUR to_currency: THB amount: 20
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

# Grab datetime parsing
from datetime import datetime

# Grab discord
import discord

# Grab app_commands
from discord import app_commands

# Grab commands
from discord.ext import commands

# Grab the currency service
from bot.services.exchangerate import fetch_exchange_rate

# Grab the shared error prefix
from bot.utils.messages import ERROR_MESSAGE

# Grab the privileged cache bypass rule
from bot.utils.permissions import is_cache_privileged

# Grab the human-readable time formatter (replaces humanize.naturaltime)
from bot.utils.timeformat import naturaltime

# Cache duration for exchange rates (10 minutes, like v3.9.0)
CACHE_TTL_SECONDS = 600


# Define the exchange rate cog
class ExchangerateCog(commands.Cog):
    """
    Cog with /exchangerate.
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
        name="exchangerate",
        description="Get the current exchange rate between two currencies",
    )
    # Describe the parameters
    @app_commands.describe(
        from_currency="The currency to convert from (Default: USD)",
        to_currency="The currency to convert to (Default: THB)",
        amount="The amount of money to convert (Default: 1)",
    )
    # Define the handler
    async def exchangerate_command(
        self,
        interaction: discord.Interaction,
        from_currency: str = "USD",
        to_currency: str = "THB",
        amount: int = 1,
    ) -> None:
        """
        Replies with the converted amount.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {str} from_currency - Source currency (default USD).
        @param {str} to_currency - Target currency (default THB).
        @param {int} amount - Amount to convert (default 1).
        @returns {None} Returns nothing.
        """
        # Strip whitespace and convert the currency codes to uppercase
        from_currency = from_currency.strip().upper()
        # Same for the target currency
        to_currency = to_currency.strip().upper()

        # Check if the currency codes are valid (3 letters)
        if len(to_currency) != 3 or len(from_currency) != 3:
            # Send an error message if the currency codes are invalid
            await interaction.response.send_message(
                f"{ERROR_MESSAGE} Invalid currency codes. Please use 3-letter currency codes like `USD`, `THB`, `EUR`, etc."
            )
            # Exit the command early
            return

        # Build the cache key
        cache_key = f"exchange:{from_currency}:{to_currency}"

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
                # Fetch the rate
                result = await fetch_exchange_rate(
                    self.bot.api,
                    self.bot.config.currencyapi_api_key,
                    from_currency,
                    to_currency,
                )
                # v3.9.0 treated any status outside 200 as a failure; network errors went to the generic handler
                if result.error in ("timeout", "network") or result.status is None:
                    # Raise to reach the generic error message
                    raise ConnectionError(f"currency API unreachable: {result.error}")
                # Check if the response status is not 200
                if result.status != 200:
                    # Construct an error message if the request was unsuccessful
                    output = f"{ERROR_MESSAGE} Couldn't convert **{from_currency}** into **{to_currency}**. Are you sure they even exist? Coconut money doesn't count."
                    # Send it
                    await interaction.response.send_message(output)
                    # Stop
                    return
                # Invalid JSON raised in v3.9.0 and hit the generic handler
                if result.error == "json":
                    # Raise to reach the generic error message
                    raise ValueError("currency API returned invalid JSON")
                # Use the response data
                data = result.data

                # Cache the successful json response for 10 minutes
                await self.bot.cache.set(cache_key, json.dumps(data), CACHE_TTL_SECONDS)

            # Check if the target currency exists in the response data
            if to_currency not in data.get("data", {}):
                # Tell the user the target is invalid
                output = f"{ERROR_MESSAGE} Invalid target currency **{to_currency}**. Please check the currency code and try again."
            # Otherwise build the result
            else:
                # Convert the last updated time to a human-readable format
                updated_humanized = naturaltime(
                    datetime.strptime(
                        data["meta"]["last_updated_at"],
                        "%Y-%m-%dT%H:%M:%SZ",
                    )
                )

                # Calculate the converted value and round it to 2 decimal places
                value = round(data["data"][to_currency]["value"] * amount, 2)

                # Construct the output message
                output = f"💰 `{amount}` **{from_currency}** is currently `{value}` **{to_currency}** (Updated: {updated_humanized})"

            # Send the output message to the user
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
            # Build the generic error message
            output = (
                f"{ERROR_MESSAGE} An error occurred while fetching exchange rate: {e!s}"
            )
            # Send it (as a follow-up if we already replied)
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
    Adds the ExchangerateCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(ExchangerateCog(bot))
