#!/usr/bin/env python3
"""
bot.services.example_api - example REST API service (EUR to THB exchange rate)

WHAT THIS FILE DOES:
  Shows how to wrap an external REST API in a small service class using core.api.APIClient.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. This is an example; it is not used by /hello.
  - CAN:  Copy this file to bot/services/<api_name>.py, change the URL and methods.
  - CAN:  Use it in a cog: `rate = await ExchangeRateService(self.bot.api).get_thb_rate()`.

AVAILABLE VARIABLES / EXPORTS:
  ExchangeRateService(api)
  await service.get_thb_rate() -> float | None   - None if the API failed
  EXCHANGE_RATE_URL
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

# Grab the logging module to record errors in the service
import logging

# Grab the REST API client from the core
from core.api import APIClient

# Get the central logger of the bot
logger = logging.getLogger("cocobot.services.example_api")

# Remember the address of the free exchange rate API
EXCHANGE_RATE_URL = "https://open.er-api.com/v6/latest/EUR"


# Define an example service for exchange rates
class ExchangeRateService:
    """
    Example of your own service that uses an external REST API.

    Usage inside a cog:
        service = ExchangeRateService(self.bot.api)
        rate = await service.get_thb_rate()
    """

    # Define the constructor
    def __init__(self, api: APIClient) -> None:
        """
        Remembers the API client.

        @param {APIClient} api - The bot's REST API client (self.bot.api).
        """
        # Store the API client
        self.api = api

    # Define the method that fetches the Euro to Baht rate
    async def get_thb_rate(self) -> float | None:
        """
        Fetches the current exchange rate of 1 EUR in THB.

        @returns {float|None} The rate, or None if the API couldn't be reached.
        """
        # Call the exchange rate API
        data = await self.api.get(EXCHANGE_RATE_URL)
        # Check whether the response is a dictionary containing rates
        if not isinstance(data, dict) or "rates" not in data:
            # Log that something went wrong
            logger.warning(
                "Could not load exchange rates from %s. Check the URL and your internet connection.",
                EXCHANGE_RATE_URL,
            )
            # Return None
            return None
        # Get the Baht rate from the data
        rate = data["rates"].get("THB")
        # Return the rate as a float (or None if it's missing)
        return float(rate) if rate is not None else None
