#!/usr/bin/env python3
"""
core.llm.deepseek - LLM adapter for DeepSeek

WHAT THIS FILE DOES:
  Implements DeepSeekLLM, which sends prompts to DeepSeek via the OpenAI-compatible API (openai).

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set LLM_PROVIDER=deepseek and DEEPSEEK_API_KEY in .env to use it.
  - CAN:  Normally you don't touch this file; use `await self.bot.llm.ask(...)` in your cogs.
  - CAN:  Adjust request options (temperature, max tokens, ...) inside ask() if needed.

AVAILABLE VARIABLES / EXPORTS:
  DeepSeekLLM(...)                              - provider class
  await llm.ask(prompt, system=None) -> str  - returns the answer, or "" on error (logged)

EXAMPLE:
  LLM_PROVIDER=deepseek
  DEEPSEEK_API_KEY=...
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
logger = logging.getLogger("cocobot.llm.deepseek")

# Remember the address of the DeepSeek API
DEEPSEEK_BASE_URL = "https://api.deepseek.com"


# Define the adapter for this provider
class DeepSeekLLM(BaseLLM):
    """
    LLM provider adapter. The openai package is only loaded when the adapter is created,
    so the bot still runs without it when this provider is not used.
    """

    # Define the constructor
    def __init__(self, api_key: str, model: str) -> None:
        """
        Creates the client for this provider.

        @param {str} api_key - The DeepSeek API key (DEEPSEEK_API_KEY).
        @param {str} model - The model name.
        @raises {ValueError} If a required setting (API key, base URL or model) is missing in .env.
        @raises {ImportError} If the openai package is not installed.
        """
        # Call the constructor of the base class
        super().__init__(api_key, model)
        # Check whether an API key was provided
        if not api_key:
            # Report that the key is missing and name the variable to set
            raise ValueError(
                "LLM_PROVIDER=deepseek, but DEEPSEEK_API_KEY is missing. Open .env and set DEEPSEEK_API_KEY=<your key> (get one at https://platform.deepseek.com), or leave LLM_PROVIDER empty to run without an LLM."
            )
        # Try to load the openai package only now
        try:
            # Import openai
            import openai
        # Catch the case where the package isn't installed
        except ImportError as error:
            # Give a helpful hint
            raise ImportError(
                "DeepSeek needs the openai package. Install it with: pip install openai (or pip install -r requirements.txt)"
            ) from error
        # Create the client with the key, the DeepSeek address and a timeout
        self.client = openai.AsyncOpenAI(
            api_key=api_key, base_url=DEEPSEEK_BASE_URL, timeout=LLM_TIMEOUT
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
        # Try to send the request to DeepSeek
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
                "DeepSeek request failed: %s. Check DEEPSEEK_API_KEY, DEEPSEEK_MODEL (%s), your balance and network.",
                error,
                self.model,
            )
            # Raise a clear error that the slash command error handler turns into a friendly message
            raise RuntimeError(
                f"DeepSeek request failed: {error}. Check DEEPSEEK_API_KEY, DEEPSEEK_MODEL ({self.model}), your balance and network."
            ) from error
        # Check whether the model returned nothing useful
        if not text or not text.strip():
            # Log the empty answer
            logger.warning("DeepSeek (%s) returned an empty answer.", self.model)
            # Raise a clear error instead of silently returning nothing
            raise RuntimeError(
                "DeepSeek returned an empty answer. Try again or check the model settings in .env."
            )
        # Return the answer text
        return text
