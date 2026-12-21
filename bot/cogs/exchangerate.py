#!/usr/bin/env python3
"""
bot.cogs.exchangerate - /exchangerate: convert between two currencies

WHAT THIS FILE DOES:
  Adds /exchangerate [from_currency] [to_currency] [amount] (defaults USD, THB, 1).
  Major names such as baht work as well as 3-letter codes. 1.5 and 1,5 are the same amount.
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

# Grab math so NaN and infinity are rejected as amounts
import math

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

# Major currency names. A 3-letter code is always accepted as itself.
# Bare "peso" and "krone" are left out because more than one currency uses them.
_MAJOR_CURRENCIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "USD",
        (
            "dollar",
            "dollars",
            "us dollar",
            "us dollars",
            "united states dollar",
            "american dollar",
        ),
    ),
    ("EUR", ("euro", "euros")),
    (
        "GBP",
        (
            "pound",
            "pounds",
            "sterling",
            "pound sterling",
            "british pound",
            "british pounds",
        ),
    ),
    ("JPY", ("yen", "japanese yen")),
    ("CNY", ("yuan", "renminbi", "rmb", "chinese yuan")),
    ("AUD", ("australian dollar", "australian dollars")),
    ("CAD", ("canadian dollar", "canadian dollars")),
    ("CHF", ("franc", "francs", "swiss franc", "swiss francs")),
    ("HKD", ("hong kong dollar", "hong kong dollars")),
    ("NZD", ("new zealand dollar", "new zealand dollars")),
    ("SEK", ("krona", "kronor", "swedish krona", "swedish kronor")),
    ("NOK", ("norwegian krone", "norwegian kroner")),
    ("DKK", ("danish krone", "danish kroner")),
    ("SGD", ("singapore dollar", "singapore dollars")),
    ("KRW", ("won", "korean won", "south korean won")),
    ("INR", ("rupee", "rupees", "indian rupee", "indian rupees")),
    ("THB", ("baht", "bahts", "thai baht", "thai bahts")),
    ("MXN", ("mexican peso", "mexican pesos")),
    ("BRL", ("real", "reais", "brazilian real", "brazilian reais")),
    ("ZAR", ("rand", "south african rand")),
    ("TRY", ("lira", "liras", "turkish lira")),
    (
        "RUB",
        ("ruble", "rubles", "rouble", "roubles", "russian ruble", "russian rouble"),
    ),
    ("PLN", ("zloty", "zlotys", "polish zloty")),
    ("TWD", ("taiwan dollar", "taiwan dollars", "new taiwan dollar")),
    ("MYR", ("ringgit", "malaysian ringgit")),
    ("IDR", ("rupiah", "indonesian rupiah")),
    ("PHP", ("philippine peso", "philippine pesos")),
    ("VND", ("dong", "vietnamese dong")),
)

# Lookup used by the command. Keys are already normalized.
CURRENCY_NAMES: dict[str, str] = {
    name: code for code, names in _MAJOR_CURRENCIES for name in names
}


# Define the currency resolver
def _currency_code(value: str) -> str | None:
    """
    Turns a 3-letter code or a major currency name into an ISO code.

    @param {str} value - User text such as THB, baht, or U.S. dollar.
    @returns {str | None} The code, or None when it is not recognized.
    """
    # Ignore case and periods, then collapse whitespace
    text = " ".join(value.strip().lower().replace(".", "").split())
    # Names win so rmb becomes CNY instead of an unknown code
    named = CURRENCY_NAMES.get(text)
    # Known name
    if named is not None:
        # Use it
        return named
    # Anything else that is three letters is a code
    if len(text) == 3 and text.isalpha():
        # USD stays USD
        return text.upper()
    # Not a code and not a major name
    return None


# Define the amount parser
def _parse_amount(amount: str | int | float) -> float | None:
    """
    Reads an amount. A comma and a dot are the same decimal mark.

    @param {str | int | float} amount - User input, or a number from a direct call.
    @returns {float | None} The number, or None when it is not a single decimal.
    """
    # Bool is an int subclass and is not an amount
    if isinstance(amount, bool):
        # Reject it
        return None
    # Direct callers still pass a number
    if isinstance(amount, (int, float)):
        # NaN and infinity are not money
        if not math.isfinite(float(amount)):
            # Reject them
            return None
        # Use the number
        return float(amount)
    # The slash command sends text so a comma can get through
    if not isinstance(amount, str):
        # Reject anything else
        return None
    # Treat both marks as the decimal point
    text = amount.strip().replace(",", ".")
    # Two marks would be a thousands separator, which this command does not use
    if text.count(".") > 1:
        # Reject it
        return None
    # Optional leading minus
    body = text[1:] if text.startswith("-") else text
    # Empty, or a bare decimal mark
    if not body or body == ".":
        # Reject it
        return None
    # Digits and one decimal mark only
    if not all(char.isdigit() or char == "." for char in body):
        # Reject letters and extra signs
        return None
    # Parse
    value = float(text)
    # NaN and infinity are not money
    if not math.isfinite(value):
        # Reject them
        return None
    # Use the number
    return value


# Define the amount formatter
def _format_amount(amount: float) -> str:
    """
    Shows a whole amount without a trailing decimal.

    @param {float} amount - Parsed amount.
    @returns {str} Display text.
    """
    # Keep today's "2" rather than "2.0"
    if amount.is_integer():
        # Whole number
        return str(int(amount))
    # Drop binary noise and trailing zeros
    return f"{amount:.10f}".rstrip("0").rstrip(".")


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
        from_currency="Source currency: a code or a name, such as USD or baht (Default: USD)",
        to_currency="Target currency: a code or a name, such as THB or euro (Default: THB)",
        amount="Amount to convert. 1.5 and 1,5 are the same (Default: 1)",
    )
    # Define the handler
    async def exchangerate_command(
        self,
        interaction: discord.Interaction,
        from_currency: str = "USD",
        to_currency: str = "THB",
        amount: str = "1",
    ) -> None:
        """
        Replies with the converted amount.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {str} from_currency - Source code or major name (default USD).
        @param {str} to_currency - Target code or major name (default THB).
        @param {str} amount - Amount to convert. Comma and dot are both the decimal mark.
        @returns {None} Returns nothing.
        """
        # Resolve baht, dollar, and the other major names to ISO codes
        from_code = _currency_code(from_currency)
        # Same for the target currency
        to_code = _currency_code(to_currency)

        # Check if both currencies are a code or a known name
        if from_code is None or to_code is None:
            # Send an error message if the currency codes are invalid
            await interaction.response.send_message(
                f"{ERROR_MESSAGE} Invalid currency codes. Use a 3-letter code like `USD` or a name like `baht`."
            )
            # Exit the command early
            return

        # Read the amount. A comma and a dot are the same decimal mark
        parsed_amount = _parse_amount(amount)
        # Reject anything that is not one finite number
        if parsed_amount is None:
            # Tell the user both marks are accepted
            await interaction.response.send_message(
                f"{ERROR_MESSAGE} Invalid amount. Use a number like `1.5` or `1,5`."
            )
            # Exit the command early
            return

        # Use the codes from here on
        from_currency = from_code
        # Same for the target
        to_currency = to_code
        # Whole amounts stay bare, so 2 does not become 2.0
        amount_text = _format_amount(parsed_amount)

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
                value = round(data["data"][to_currency]["value"] * parsed_amount, 2)

                # Construct the output message
                output = f"💰 `{amount_text}` **{from_currency}** is currently `{value}` **{to_currency}** (Updated: {updated_humanized})"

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
