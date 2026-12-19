#!/usr/bin/env python3
"""
core.llm.custom - LLM adapter for custom OpenAI-compatible APIs

WHAT THIS FILE DOES:
  Implements CustomLLM, which sends prompts to any OpenAI-compatible API (openai).

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set LLM_PROVIDER=custom and CUSTOM_LLM_API_KEY in .env to use it. Also set CUSTOM_LLM_BASE_URL and CUSTOM_LLM_MODEL; the key may stay empty for local servers.
  - CAN:  Normally you don't touch this file; use `await self.bot.llm.ask(...)` in your cogs.
  - CAN:  Adjust request options (temperature, max tokens, ...) inside ask() if needed.

AVAILABLE VARIABLES / EXPORTS:
  CustomLLM(...)                              - provider class
  await llm.ask(prompt, system=None) -> str  - returns the answer, or "" on error (logged)

EXAMPLE:
  LLM_PROVIDER=custom
  CUSTOM_LLM_API_KEY=...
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
logger = logging.getLogger("cocobot.llm.custom")


# Define the adapter for this provider
class CustomLLM(BaseLLM):
    """
    LLM provider adapter. The openai package is only loaded when the adapter is created,
    so the bot still runs without it when this provider is not used.
    """

    # Define the constructor
    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        """
        Creates the client for this provider.

        @param {str} api_key - The API key (CUSTOM_LLM_API_KEY); may be empty for local servers.
        @param {str} model - The model name (CUSTOM_LLM_MODEL).
        @param {str} base_url - The base URL of the API (CUSTOM_LLM_BASE_URL).
        @raises {ValueError} If a required setting (API key, base URL or model) is missing in .env.
        @raises {ImportError} If the openai package is not installed.
        """
        # Call the constructor of the base class
        super().__init__(api_key, model)
        # Check whether the base URL is missing
        if not base_url:
            # Report that the base URL is missing and name the variable to set
            raise ValueError(
                "LLM_PROVIDER=custom, but CUSTOM_LLM_BASE_URL is missing. Open .env and set CUSTOM_LLM_BASE_URL=<API base URL>, e.g. https://api.openai.com/v1 or http://localhost:11434/v1."
            )
        # Check whether the model is missing
        if not model:
            # Report that the model is missing and name the variable to set
            raise ValueError(
                "LLM_PROVIDER=custom, but CUSTOM_LLM_MODEL is missing. Open .env and set CUSTOM_LLM_MODEL=<model name>, e.g. gpt-4o-mini or llama3."
            )
        # Try to load the openai package only now
        try:
            # Import openai
            import openai
        # Catch the case where the package isn't installed
        except ImportError as error:
            # Give a helpful hint
            raise ImportError(
                "Custom LLMs need the openai package. Install it with: pip install openai (or pip install -r requirements.txt)"
            ) from error
        # Create the client with a timeout; without a key we use a placeholder because openai expects one
        self.client = openai.AsyncOpenAI(
            api_key=api_key or "no-key", base_url=base_url, timeout=LLM_TIMEOUT
        )

    # Define the method that sends a question to the LLM
    async def ask(self, prompt: str, system: str | None = None) -> str:
        """
        Sends a prompt to the LLM and returns the answer as text.

        @param {str} prompt - The question or instruction for the LLM.
        @param {str|None} system - Optional system prompt.
        @returns {str} The LLM's answer as text.
        @raises {RuntimeError} If the request fails or times out, or the model returns an empty answer.
        """
        # Start the message list with the system prompt, if there is one
        messages = [{"role": "system", "content": system}] if system else []
        # Add the user's actual question
        messages.append({"role": "user", "content": prompt})
        # Try to send the request to the API
        try:
            # Send the messages to the model
            response = await self.client.chat.completions.create(
                model=self.model, messages=messages
            )
            # Read the answer text, if the response contains at least one choice
            text = response.choices[0].message.content if response.choices else None
        # Catch all errors so the bot doesn't crash
        except Exception as error:
            # Log the error with a hint
            logger.error(
                "Custom LLM request failed: %s. Check CUSTOM_LLM_BASE_URL, CUSTOM_LLM_API_KEY, CUSTOM_LLM_MODEL (%s) and whether the server is running.",
                error,
                self.model,
            )
            # Raise a clear error that the slash command error handler turns into a friendly message
            raise RuntimeError(
                f"Custom LLM request failed: {error}. Check CUSTOM_LLM_BASE_URL, CUSTOM_LLM_API_KEY, CUSTOM_LLM_MODEL ({self.model}) and whether the server is running."
            ) from error
        # Check whether the model returned nothing useful
        if not text or not text.strip():
            # Log the empty answer
            logger.warning("Custom LLM (%s) returned an empty answer.", self.model)
            # Raise a clear error instead of silently returning nothing
            raise RuntimeError(
                "Custom LLM returned an empty answer. Try again or check the model settings in .env."
            )
        # Return the answer text
        return text
