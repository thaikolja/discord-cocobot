#!/usr/bin/env python3
"""
core.api - async REST API client (httpx)

WHAT THIS FILE DOES:
  Provides one shared HTTP client with a timeout. Returns parsed JSON
  (dict/list) or text, and None on errors, so a failing API never crashes the bot.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. CocoBot creates self.api for you.
  - CAN:  Call self.bot.api.get/post/put/delete(...) directly in a cog.
  - CAN:  Better: write one service class per external API in bot/services/ (see example_api.py).
  - CAN:  Change the timeout with API_TIMEOUT in .env.

AVAILABLE VARIABLES / EXPORTS:
  APIClient(timeout=15.0, base_url='')  - client object (bot.api)
  await api.get(url, params=, headers=)
  await api.post(url, json=, data=, headers=)
  await api.put(url, json=, data=)
  await api.delete(url, params=)
  await api.request(method, url, **kwargs)
  await api.close()

EXAMPLE:
  data = await self.bot.api.get("https://open.er-api.com/v6/latest/EUR")
  if data is None:
      ...  # request failed, details are in logs/bot.log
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

# Grab the logging module to record API errors
import logging

# Grab Any for type hints where the type doesn't matter
from typing import Any

# Grab urlsplit to remove query strings (which may contain API keys) from logged URLs
from urllib.parse import urlsplit, urlunsplit

# Grab httpx, the async library for HTTP requests
import httpx

# Get the central logger of the bot
logger = logging.getLogger("cocobot.api")

# Identify this client to APIs with a User-Agent header
USER_AGENT = "cocobot/4.0.0"


# Define a helper that makes a URL safe to log
def _safe_url(url: str) -> str:
    """
    Removes the query string and user info from a URL so secrets like "?api_key=..." never end up in logs.

    @param {str} url - The URL that is about to be logged.
    @returns {str} The URL without query string, fragment or credentials.
    """
    # Try to split the URL into its parts
    try:
        # Split the URL
        parts = urlsplit(str(url))
        # Drop credentials (user:password@) from the host part
        host = parts.netloc.rsplit("@", 1)[-1]
        # Rebuild the URL without query and fragment
        return urlunsplit((parts.scheme, host, parts.path, "", ""))
    # If the URL can't be parsed, don't risk logging it
    except ValueError:
        # Return a placeholder instead
        return "<invalid URL>"


# Define the client class for external REST APIs
class APIClient:
    """
    Simple async REST client based on httpx.

    Returns a dict/list for JSON responses, otherwise the text.
    On network errors, timeouts and HTTP errors it logs a hint and returns None so the bot doesn't crash.
    If a response claims to be JSON but can't be parsed, it raises RuntimeError.

    Example:
        data = await api.get("https://open.er-api.com/v6/latest/EUR")
    """

    # Define the constructor with a timeout and an optional base URL
    def __init__(self, timeout: float = 15.0, base_url: str = "") -> None:
        """
        Creates the HTTP client.

        @param {float} timeout - Maximum waiting time per request in seconds.
        @param {str} base_url - Optional base URL that is put in front of relative paths.
        """
        # Create the httpx client with the timeout, base URL and our User-Agent
        self.client = httpx.AsyncClient(
            timeout=timeout, base_url=base_url, headers={"User-Agent": USER_AGENT}
        )

    # Define the central method that all requests go through
    async def request(self, method: str, url: str, **kwargs: Any) -> Any:
        """
        Sends an HTTP request and returns the response.

        @param {str} method - HTTP method, e.g. "GET" or "POST".
        @param {str} url - The full URL or a path relative to base_url.
        @param {Any} kwargs - Extra httpx options, e.g. params=, json= or headers=.
        @returns {Any} JSON as dict/list, otherwise text, or None on network/HTTP error (details are logged).
        @raises {RuntimeError} If the response says it is JSON but the body is not valid JSON.
        """
        # Make a version of the URL that is safe to write into logs
        safe_url = _safe_url(url)
        # Try to send the request and process the response
        try:
            # Send the request with the requested method
            response = await self.client.request(method, url, **kwargs)
            # Raise an error if the status code is an error (4xx or 5xx)
            response.raise_for_status()
        # Catch timeouts
        except httpx.TimeoutException:
            # Log the timeout with a hint
            logger.warning(
                "API timeout for %s %s. The API is slow or unreachable; check the URL or raise API_TIMEOUT in .env.",
                method,
                safe_url,
            )
            # Return None so the caller can handle the error
            return None
        # Catch error status codes like 401, 404 or 500
        except httpx.HTTPStatusError as error:
            # Log the status code with a hint
            logger.warning(
                "API returned HTTP %s for %s %s. Check the URL, and for 401/403 check the API key or headers.",
                error.response.status_code,
                method,
                safe_url,
            )
            # Return None
            return None
        # Catch invalid URLs, which httpx reports separately
        except httpx.InvalidURL as error:
            # Log the invalid URL
            logger.warning(
                "Invalid API URL %s: %s. Check the URL in your service file in bot/services/.",
                safe_url,
                error,
            )
            # Return None
            return None
        # Catch all other HTTP problems, e.g. no connection or DNS errors
        except httpx.HTTPError as error:
            # Log the error with a hint
            logger.warning(
                "API request failed for %s %s: %s. Check the URL, your internet connection and DNS.",
                method,
                safe_url,
                error,
            )
            # Return None
            return None
        # Catch requests made after the client was closed, or bad header values
        except (RuntimeError, TypeError) as error:
            # Log the problem with a hint
            logger.warning(
                "API request %s %s could not be sent: %s. Was the client already closed, or is a header value invalid?",
                method,
                safe_url,
                error,
            )
            # Return None
            return None

        # Check whether the response is JSON according to its header
        if "application/json" in response.headers.get("content-type", ""):
            # Try to parse the JSON
            try:
                # Return the parsed JSON data
                return response.json()
            # Catch broken JSON
            except ValueError as error:
                # Log that the JSON couldn't be read
                logger.error(
                    "API response from %s says JSON but could not be parsed. Check what the API really returns.",
                    safe_url,
                )
                # Raise a clear error so the caller doesn't mistake broken JSON for normal text
                raise RuntimeError(
                    f"API response from {safe_url} is not valid JSON. Check the API URL and what it returns, or handle this error in your service."
                ) from error
        # Otherwise just return the text of the response
        return response.text

    # Define the GET method for fetching data
    async def get(self, url: str, **kwargs: Any) -> Any:
        """
        Sends a GET request.

        @param {str} url - The URL or a relative path.
        @param {Any} kwargs - Extra options, e.g. params= or headers=.
        @returns {Any} The response (JSON, text) or None on error.
        """
        # Pass the request on to the central method as GET
        return await self.request("GET", url, **kwargs)

    # Define the POST method for sending data
    async def post(self, url: str, **kwargs: Any) -> Any:
        """
        Sends a POST request.

        @param {str} url - The URL or a relative path.
        @param {Any} kwargs - Extra options, e.g. json= or data=.
        @returns {Any} The response (JSON, text) or None on error.
        """
        # Pass the request on to the central method as POST
        return await self.request("POST", url, **kwargs)

    # Define the PUT method for replacing data
    async def put(self, url: str, **kwargs: Any) -> Any:
        """
        Sends a PUT request.

        @param {str} url - The URL or a relative path.
        @param {Any} kwargs - Extra options, e.g. json= or data=.
        @returns {Any} The response (JSON, text) or None on error.
        """
        # Pass the request on to the central method as PUT
        return await self.request("PUT", url, **kwargs)

    # Define the DELETE method for removing data
    async def delete(self, url: str, **kwargs: Any) -> Any:
        """
        Sends a DELETE request.

        @param {str} url - The URL or a relative path.
        @param {Any} kwargs - Extra options, e.g. params= or headers=.
        @returns {Any} The response (JSON, text) or None on error.
        """
        # Pass the request on to the central method as DELETE
        return await self.request("DELETE", url, **kwargs)

    # Define the method that cleanly closes the HTTP client
    async def close(self) -> None:
        """
        Closes the HTTP client and releases all connections. Safe to call more than once.

        @returns {None} Returns nothing.
        """
        # Check whether the client is already closed
        if self.client.is_closed:
            # Nothing to do
            return
        # Close the httpx client
        await self.client.aclose()
