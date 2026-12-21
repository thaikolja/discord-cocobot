#!/usr/bin/env python3
"""
core.llm.google - LLM adapter for Google Gemini

WHAT THIS FILE DOES:
  Implements GoogleLLM, which sends prompts to Google Gemini (google-genai).

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set LLM_PROVIDER=google and GOOGLE_API_KEY in .env to use it.
  - CAN:  Normally you don't touch this file; use `await self.bot.llm.ask(...)` in your cogs.
  - CAN:  Adjust request options (temperature, max tokens, ...) inside ask() if needed.

AVAILABLE VARIABLES / EXPORTS:
  GoogleLLM(...)                              - provider class
  await llm.ask(prompt, system=None) -> str  - returns the answer, or "" on error (logged)

EXAMPLE:
  LLM_PROVIDER=google
  GOOGLE_API_KEY=...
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

# Grab the logging module to record LLM errors
import logging

# Grab the shared base class for LLM providers
from core.llm.base import LLM_TIMEOUT, BaseLLM

# Get the central logger of the bot
logger = logging.getLogger("cocobot.llm.google")


# Define the adapter for this provider
class GoogleLLM(BaseLLM):
    """
    LLM provider adapter. The google-genai package is only loaded when the adapter is created,
    so the bot still runs without it when this provider is not used.
    """

    # Define the constructor
    def __init__(self, api_key: str, model: str) -> None:
        """
        Creates the client for this provider.

        @param {str} api_key - The Google API key (GOOGLE_API_KEY).
        @param {str} model - The model name.
        @raises {ValueError} If a required setting (API key, base URL or model) is missing in .env.
        @raises {ImportError} If the google-genai package is not installed.
        """
        # Call the constructor of the base class
        super().__init__(api_key, model)
        # Check whether an API key was provided
        if not api_key:
            # Report that the key is missing and name the variable to set
            raise ValueError(
                "LLM_PROVIDER=google, but GOOGLE_API_KEY is missing. Open .env and set GOOGLE_API_KEY=<your key> (get one at https://aistudio.google.com/apikey), or leave LLM_PROVIDER empty to run without an LLM."
            )
        # Try to load the Google package only now
        try:
            # Import google-genai
            from google import genai
        # Catch the case where the package isn't installed
        except ImportError as error:
            # Give a helpful hint
            raise ImportError(
                "Google needs the google-genai package. Install it with: pip install google-genai (or pip install -r requirements.txt)"
            ) from error
        # Load the google-genai types for the timeout setting
        from google.genai import types

        # Create the Google client with the API key and a timeout (google-genai wants milliseconds)
        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(LLM_TIMEOUT * 1000)),
        )

    # Define the method that sends a question to the LLM
    async def ask(self, prompt: str, system: str | None = None) -> str:
        """
        Sends a prompt to the LLM and returns the answer as text.

        @param {str} prompt - The question or instruction for the LLM.
        @param {str|None} system - Optional system prompt.
        @returns {str} The LLM's answer as text.
        @raises {RuntimeError} If the request fails or times out, or Gemini returns an empty answer.
        """
        # Try to send the request to Gemini
        try:
            # Check whether a system prompt was given
            if system:
                # Load the google-genai types for the configuration
                from google.genai import types

                # Build the configuration with the system prompt
                config = types.GenerateContentConfig(system_instruction=system)
            # Continue if there is no system prompt
            else:
                # Don't use any special configuration then
                config = None
            # Send the request to the model asynchronously
            response = await self.client.aio.models.generate_content(
                model=self.model, contents=prompt, config=config
            )
            # Read the answer text (may be None if the answer was blocked or empty)
            text = response.text
        # Catch all errors so the bot doesn't crash
        except Exception as error:
            # Log the error with a hint
            logger.error(
                "Google Gemini request failed: %s. Check GOOGLE_API_KEY, GOOGLE_MODEL (%s) and your network.",
                error,
                self.model,
            )
            # Raise a clear error that the slash command error handler turns into a friendly message
            raise RuntimeError(
                f"Google Gemini request failed: {error}. Check GOOGLE_API_KEY, GOOGLE_MODEL ({self.model}) and your network."
            ) from error
        # Check whether the model returned nothing useful
        if not text or not text.strip():
            # Log the empty answer
            logger.warning(
                "Google Gemini (%s) returned an empty answer. The prompt may have been blocked by safety filters.",
                self.model,
            )
            # Raise a clear error instead of silently returning nothing
            raise RuntimeError(
                "Google Gemini returned an empty answer. Try rephrasing the prompt or check GOOGLE_MODEL in .env."
            )
        # Return the answer text
        return text
