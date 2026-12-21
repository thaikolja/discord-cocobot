#!/usr/bin/env python3
"""
bot.services.http - small HTTP helper that keeps the status code

WHAT THIS FILE DOES:
  Sends GET requests through the shared httpx client of core/api.py (bot.api.client)
  and returns the HTTP status code together with the parsed JSON. core/api.py's
  get() returns None for every error, but cocobot v3.9.0 showed different messages
  for e.g. HTTP 400 vs 401 vs a network error, so the ported services need the status.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Use await fetch_json(bot.api, url, params=..., timeout=...) in your own services.
  - CAN:  Keep using bot.api.get(...) when you don't care about the exact status code.

AVAILABLE VARIABLES / EXPORTS:
  FetchResult(status, data, error)  - status: int | None, data: Any, error: None | "timeout" | "network" | "json"
  await fetch_json(api, url, params=None, timeout=None) -> FetchResult

EXAMPLE:
  result = await fetch_json(self.bot.api, "https://api.example.com/data", timeout=10)
  if result.status == 200: ...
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

# Grab logging for failed requests
import logging

# Grab dataclass for the result container
from dataclasses import dataclass

# Grab Any for flexible JSON data
from typing import Any

# Grab httpx for its exception types
import httpx

# Grab the core REST client type and its URL cleaner so secrets never end up in logs
from core.api import APIClient, _safe_url

# Get a logger for this module
logger = logging.getLogger("cocobot.services.http")


# Define the result of a fetch
@dataclass
class FetchResult:
    """
    Result of a GET request.

    status is the HTTP status code (None if no response arrived), data is the parsed JSON
    (or None), and error is None, "timeout", "network" or "json".
    """

    # The HTTP status code, or None if the request never got a response
    status: int | None = None
    # The parsed JSON body, if any
    data: Any = None
    # The kind of failure, if any
    error: str | None = None


# Define the GET helper
async def fetch_json(
    api: APIClient,
    url: str,
    params: dict[str, Any] | None = None,
    timeout: float | None = None,
) -> FetchResult:
    """
    Sends a GET request and returns status code and JSON without raising.

    @param {APIClient} api - The bot's REST client (bot.api).
    @param {str} url - The URL to request.
    @param {dict|None} params - Optional query parameters.
    @param {float|None} timeout - Optional timeout in seconds for this request.
    @returns {FetchResult} Status, parsed data and error kind.
    """
    # Build the keyword arguments for httpx
    kwargs: dict[str, Any] = {}
    # Add query parameters if given
    if params is not None:
        # Pass them on
        kwargs["params"] = params
    # Add a timeout if given
    if timeout is not None:
        # Pass it on
        kwargs["timeout"] = timeout
    # Try the request
    try:
        # Use the shared httpx client from core/api.py
        response = await api.client.get(url, **kwargs)
    # Catch timeouts
    except httpx.TimeoutException:
        # Log without leaking query parameters
        logger.warning(
            "API timeout for GET %s. The API is slow or unreachable; check the URL or raise API_TIMEOUT.",
            _safe_url(url),
        )
        # Report a timeout
        return FetchResult(error="timeout")
    # Catch network and protocol errors
    except httpx.HTTPError as error:
        # Log the problem
        logger.warning(
            "API request failed for GET %s: %s. Check the URL and your internet connection.",
            _safe_url(url),
            error,
        )
        # Report a network error
        return FetchResult(error="network")
    # Try to parse JSON
    try:
        # Parse the body
        data = response.json()
    # Catch bodies that are not JSON
    except ValueError:
        # Report invalid JSON, keeping the status code
        return FetchResult(status=response.status_code, error="json")
    # Return status and data
    return FetchResult(status=response.status_code, data=data)
