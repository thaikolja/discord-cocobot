#!/usr/bin/env python3
"""
bot.services.exchangerate - currencyapi client for /exchangerate

WHAT THIS FILE DOES:
  Fetches the latest exchange rate between two currencies from https://api.currencyapi.com/v3/latest.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set CURRENCYAPI_API_KEY in .env (https://app.currencyapi.com/register).
  - CAN:  Reuse fetch_exchange_rate() in your own commands.

AVAILABLE VARIABLES / EXPORTS:
  CURRENCY_URL - the currencyapi endpoint
  await fetch_exchange_rate(api, api_key, from_currency, to_currency) -> FetchResult

EXAMPLE:
  result = await fetch_exchange_rate(self.bot.api, self.bot.config.currencyapi_api_key, "USD", "THB")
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

# Grab the status-aware HTTP helper
from bot.services.http import FetchResult, fetch_json

# Grab the core REST client type
from core.api import APIClient

# The currencyapi latest rates endpoint
CURRENCY_URL = "https://api.currencyapi.com/v3/latest"


# Define the exchange rate fetch
async def fetch_exchange_rate(
    api: APIClient, api_key: str, from_currency: str, to_currency: str
) -> FetchResult:
    """
    Fetches the latest rate from one currency to another.

    @param {APIClient} api - The bot's REST client.
    @param {str} api_key - CURRENCYAPI_API_KEY.
    @param {str} from_currency - Base currency code, e.g. USD.
    @param {str} to_currency - Target currency code, e.g. THB.
    @returns {FetchResult} Status code and JSON data.
    """
    # Build the URL exactly like v3.9.0
    api_url = f"{CURRENCY_URL}?apikey={api_key}&currencies={to_currency}&base_currency={from_currency}"
    # Request it
    return await fetch_json(api, api_url)
