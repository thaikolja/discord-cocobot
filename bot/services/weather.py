#!/usr/bin/env python3
"""
bot.services.weather - WeatherAPI client for /weather

WHAT THIS FILE DOES:
  Fetches the current weather from https://api.weatherapi.com/v1/current.json.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set WEATHERAPI_API_KEY in .env (https://www.weatherapi.com/signup.aspx).
  - CAN:  Reuse fetch_weather() in your own commands.

AVAILABLE VARIABLES / EXPORTS:
  WEATHER_URL - the WeatherAPI endpoint
  await fetch_weather(api, api_key, location) -> FetchResult

EXAMPLE:
  result = await fetch_weather(self.bot.api, self.bot.config.weatherapi_api_key, "Bangkok")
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

# The WeatherAPI current weather endpoint
WEATHER_URL = "https://api.weatherapi.com/v1/current.json"


# Define the weather fetch
async def fetch_weather(api: APIClient, api_key: str, location: str) -> FetchResult:
    """
    Fetches current weather for a location from WeatherAPI (10 second timeout, like v3.9.0).

    @param {APIClient} api - The bot's REST client.
    @param {str} api_key - WEATHERAPI_API_KEY.
    @param {str} location - The (already sanitised) location.
    @returns {FetchResult} Status code and JSON data.
    """
    # Build the URL exactly like v3.9.0 did
    url = f"{WEATHER_URL}?key={api_key}&q={location}"
    # Request it with a 10 second timeout
    return await fetch_json(api, url, timeout=10)
