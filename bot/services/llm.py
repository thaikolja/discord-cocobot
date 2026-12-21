#!/usr/bin/env python3
"""
bot.services.llm - AI helper for /translate, /transliterate and /summarize (replaces utils.helpers.UseAI)

WHAT THIS FILE DOES:
  Sends prompts to Gemini, DeepSeek or Groq and returns the answer text, behaving like
  cocobot v3.9.0's UseAI class:
  - gemini: same generation settings (temperature 0.9, top_p 0.7, top_k 40, max 2024 tokens), answer stripped
  - deepseek / groq: OpenAI-compatible chat completion, answer returned as-is
  - strict=True (default) appends ". Only return the result, nothing else."
  Unlike v3.9.0, requests are async, time out after 60 seconds and failures raise a clear RuntimeError
  instead of an SDK traceback.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set the API key of the provider you use: GEMINI_API_KEY/GOOGLE_API_KEY, DEEPSEEK_API_KEY or GROQ_API_KEY.
  - CAN:  ai = AIClient.from_config(bot.config, "gemini"); answer = await ai.prompt("...")
  - CAN:  Change models with GEMINI_MODEL/GOOGLE_MODEL, DEEPSEEK_MODEL, GROQ_MODEL.
  - CAN:  /summarize picks its provider with SUMMARY_PROVIDER (deepseek, gemini or groq).

AVAILABLE VARIABLES / EXPORTS:
  AIClient(provider, api_key, model)         - provider: "gemini" (or "google"), "deepseek", "groq"
  AIClient.from_config(config, provider)     - builds the client from the bot config
  await ai.prompt(prompt, strict=True)       - returns the answer text
  AVAILABLE_PROVIDERS                        - ('groq', 'gemini', 'deepseek')

EXAMPLE:
  ai = AIClient.from_config(self.bot.config, "gemini")
  output = await ai.prompt('Translate "สวัสดี" from Thai to English.')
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

# Grab logging to record provider problems
import logging

# Grab ClassVar so the shared provider list and config are marked as class data
from typing import ClassVar

# Grab the bot config type
from core.config import Config

# Grab the shared LLM timeout (60 seconds)
from core.llm.base import LLM_TIMEOUT

# Get a logger for this module
logger = logging.getLogger("cocobot.services.llm")

# DeepSeek's OpenAI-compatible base URL
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"

# Groq's OpenAI-compatible base URL
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


# Define the AI helper
class AIClient:
    """
    A small async wrapper around Gemini, DeepSeek and Groq that mirrors cocobot v3.9.0's UseAI.
    """

    # Define a list of available AI providers
    AVAILABLE_PROVIDERS: ClassVar[list[str]] = ["groq", "gemini", "deepseek"]

    # Define the configuration for Google's generative AI model
    GOOGLE_GENERATION_CONFIG: ClassVar[dict[str, float | str | int]] = {
        # Controls randomness in generation
        "temperature": 0.9,
        # Controls diversity of responses
        "top_p": 0.7,
        # Limits the number of tokens considered
        "top_k": 40,
        # Maximum length of the answer
        "max_output_tokens": 2024,
        # Format of the response
        "response_mime_type": "text/plain",
    }

    # Define the constructor
    def __init__(self, provider: str, api_key: str, model: str) -> None:
        """
        Creates the client for one provider.

        @param {str} provider - 'groq', 'gemini' (or 'google'), or 'deepseek'.
        @param {str} api_key - The API key of that provider.
        @param {str} model - The model name.
        @raises {ValueError} If the provider is unknown.
        """
        # Treat "google" as an alias of "gemini"
        provider = "gemini" if provider == "google" else provider
        # Check if the provided provider is in the list of available providers
        if provider not in self.AVAILABLE_PROVIDERS:
            # Raise the same error text as v3.9.0
            raise ValueError(
                f"Invalid provider. Available providers: {self.AVAILABLE_PROVIDERS}"
            )

        # Assign the provider to the instance variable
        self.provider = provider
        # Store the API key
        self.api_key = api_key or ""
        # Set the model name
        self.model_name = model
        # The SDK client is created lazily on the first request
        self._client = None

    # Build a client from the bot configuration
    @classmethod
    def from_config(cls, config: Config, provider: str) -> AIClient:
        """
        Creates an AIClient for a provider using the keys and models from the bot config.

        @param {Config} config - The bot configuration.
        @param {str} provider - 'gemini'/'google', 'deepseek' or 'groq'.
        @returns {AIClient} The configured client.
        @raises {ValueError} If the provider is unknown.
        """
        # Normalise the name
        name = (provider or "").strip().lower()
        # Gemini uses the Google key and model
        if name in ("gemini", "google"):
            # Build the Gemini client
            return cls("gemini", config.google_api_key, config.google_model)
        # DeepSeek
        if name == "deepseek":
            # Build the DeepSeek client
            return cls("deepseek", config.deepseek_api_key, config.deepseek_model)
        # Groq
        if name == "groq":
            # Build the Groq client
            return cls("groq", config.groq_api_key, config.groq_model)
        # Unknown provider: let the constructor raise the v3.9.0 error
        return cls(name, "", "")

    # Define the prompt method
    async def prompt(self, prompt: str, strict: bool = True) -> str | None:
        """
        Sends a prompt to the configured provider and returns the answer.

        @param {str} prompt - The prompt text.
        @param {bool} strict - If True, appends ". Only return the result, nothing else." (default True).
        @returns {str|None} The answer text (may be None if the provider returned no content).
        @raises {RuntimeError} If the API key is missing or the request fails or times out.
        """
        # Append instruction to the prompt if strict mode is enabled
        if strict:
            # Add the strict suffix
            prompt = f"{prompt}. Only return the result, nothing else."

        # Fail early with a clear hint if the key is missing
        if not self.api_key:
            # Map provider to its .env variable
            key_name = {
                "gemini": "GEMINI_API_KEY (or GOOGLE_API_KEY)",
                "deepseek": "DEEPSEEK_API_KEY",
                "groq": "GROQ_API_KEY",
            }[self.provider]
            # Raise a helpful error
            raise RuntimeError(
                f"{key_name} is missing. Open .env and set it so AI commands like /translate can work."
            )

        # Handle the prompt based on the selected provider
        if self.provider == "gemini":
            # Gemini
            return await self._handle_google(prompt)
        # DeepSeek and Groq are both OpenAI-compatible
        return await self._handle_openai_compatible(prompt)

    # Define the Gemini request
    async def _handle_google(self, prompt: str) -> str:
        """
        Generates content with Google Gemini using the v3.9.0 generation settings.

        @param {str} prompt - The prompt text.
        @returns {str} The stripped answer text.
        @raises {RuntimeError} If the request fails.
        """
        # Create the client once
        if self._client is None:
            # Try to import google-genai
            try:
                # Import the SDK
                from google import genai
            # Catch a missing package
            except ImportError as error:
                # Explain how to install it
                raise RuntimeError(
                    "Gemini needs the google-genai package. Install it with: pip install -r requirements.txt"
                ) from error
            # Load the types for the timeout
            from google.genai import types

            # Create the client with a timeout in milliseconds
            self._client = genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=int(LLM_TIMEOUT * 1000)),
            )
        # Try the request
        try:
            # Load types for the generation config
            from google.genai import types

            # Generate content using the model with the v3.9.0 configuration
            response = await self._client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=self.GOOGLE_GENERATION_CONFIG["temperature"],
                    top_p=self.GOOGLE_GENERATION_CONFIG["top_p"],
                    top_k=self.GOOGLE_GENERATION_CONFIG["top_k"],
                    max_output_tokens=self.GOOGLE_GENERATION_CONFIG[
                        "max_output_tokens"
                    ],
                ),
            )
        # Catch all SDK errors
        except Exception as error:
            # Log with a hint
            logger.error(
                "Gemini request failed: %s. Check GEMINI_API_KEY/GOOGLE_API_KEY and GEMINI_MODEL (%s).",
                error,
                self.model_name,
            )
            # Raise a clear error
            raise RuntimeError(f"Gemini request failed: {error}") from error
        # Read the text (may be None)
        text = response.text
        # Return the stripped text, like v3.9.0 (None raises and is handled by the caller)
        return text.strip()

    # Define the OpenAI-compatible request for DeepSeek and Groq
    async def _handle_openai_compatible(self, prompt: str) -> str | None:
        """
        Sends a chat completion to DeepSeek or Groq through the OpenAI-compatible API.

        @param {str} prompt - The prompt text.
        @returns {str|None} The content of the first choice.
        @raises {RuntimeError} If the request fails.
        """
        # Pick the base URL for the provider
        base_url = GROQ_BASE_URL if self.provider == "groq" else DEEPSEEK_BASE_URL
        # Create the client once
        if self._client is None:
            # Try to import openai
            try:
                # Import the SDK
                import openai
            # Catch a missing package
            except ImportError as error:
                # Explain how to install it
                raise RuntimeError(
                    "DeepSeek and Groq need the openai package. Install it with: pip install -r requirements.txt"
                ) from error
            # Create the async client with a timeout
            self._client = openai.AsyncOpenAI(
                api_key=self.api_key, base_url=base_url, timeout=LLM_TIMEOUT
            )
        # Try the request
        try:
            # Create a chat completion request with the specified messages and model
            chat = await self._client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=self.model_name,
            )
        # Catch all SDK errors
        except Exception as error:
            # Log with a hint
            logger.error(
                "%s request failed: %s. Check the API key and model (%s).",
                self.provider,
                error,
                self.model_name,
            )
            # Raise a clear error
            raise RuntimeError(f"{self.provider} request failed: {error}") from error
        # Return the content of the first choice's message
        return chat.choices[0].message.content
