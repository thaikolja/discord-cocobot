#!/usr/bin/env python3
"""
bot.services.localtime - ipgeolocation timezone client for /time

WHAT THIS FILE DOES:
  Fetches the local time of a city or country from https://api.ipgeolocation.io/timezone.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set LOCALTIME_API_KEY in .env (https://api.ipgeolocation.io/timezone).
  - CAN:  Reuse fetch_local_time() in your own commands.

AVAILABLE VARIABLES / EXPORTS:
  TIME_URL - the ipgeolocation endpoint
  await fetch_local_time(api, api_key, location) -> FetchResult

EXAMPLE:
  result = await fetch_local_time(self.bot.api, self.bot.config.localtime_api_key, "Bangkok")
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

# The ipgeolocation timezone endpoint
TIME_URL = "https://api.ipgeolocation.io/timezone"


# Define the local time fetch
async def fetch_local_time(api: APIClient, api_key: str, location: str) -> FetchResult:
    """
    Fetches the local time for a location (10 second timeout, like v3.9.0).

    @param {APIClient} api - The bot's REST client.
    @param {str} api_key - LOCALTIME_API_KEY.
    @param {str} location - City or country name.
    @returns {FetchResult} Status code and JSON data.
    """
    # Pass parameters for safe URL encoding, like v3.9.0
    params = {"apiKey": api_key, "location": location}
    # Request the endpoint
    return await fetch_json(api, TIME_URL, params=params, timeout=10)
