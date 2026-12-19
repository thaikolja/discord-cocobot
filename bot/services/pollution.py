#!/usr/bin/env python3
"""
bot.services.pollution - WAQI air quality client for /pollution

WHAT THIS FILE DOES:
  Fetches air quality (AQI / PM2.5) for a city from https://api.waqi.info/feed/.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set ACQIN_API_KEY in .env (the WAQI token, https://aqicn.org/data-platform/token/).
  - CAN:  Reuse fetch_pollution() in your own commands.

AVAILABLE VARIABLES / EXPORTS:
  POLLUTION_URL - the WAQI feed base URL
  await fetch_pollution(api, token, city) -> FetchResult

EXAMPLE:
  result = await fetch_pollution(self.bot.api, self.bot.config.acqin_api_key, "Bangkok")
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

# Grab the URL sanitiser used by v3.9.0
from bot.utils.locations import sanitize_url

# Grab the core REST client type
from core.api import APIClient

# The WAQI feed base URL
POLLUTION_URL = "https://api.waqi.info/feed/"


# Define the pollution fetch
async def fetch_pollution(api: APIClient, token: str, city: str) -> FetchResult:
    """
    Fetches air quality data for a city from WAQI.

    @param {APIClient} api - The bot's REST client.
    @param {str} token - ACQIN_API_KEY (WAQI token).
    @param {str} city - The city name.
    @returns {FetchResult} Status code and JSON data.
    """
    # Build and sanitise the URL exactly like v3.9.0
    api_url = sanitize_url(f"{POLLUTION_URL}{city}/?token={token}")
    # Request it
    return await fetch_json(api, api_url)
