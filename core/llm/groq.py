#!/usr/bin/env python3
"""
core.llm.groq - Groq adapter (OpenAI-compatible API)

WHAT THIS FILE DOES:
  Talks to Groq through its OpenAI-compatible endpoint https://api.groq.com/openai/v1,
  so cocobot features that used Groq in v3.9.0 keep working without the groq SDK.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing directly. Set GROQ_API_KEY (and optionally GROQ_MODEL) in .env.
  - CAN:  Use it via LLM_PROVIDER=groq (then bot.llm.ask(...)), or via
          bot.services.llm / the per-feature providers (e.g. SUMMARY_PROVIDER=groq).

AVAILABLE VARIABLES / EXPORTS:
  GroqLLM(api_key, model)       - the adapter
  await groq.ask(prompt, system=None) - returns the answer text
  GROQ_BASE_URL                 - https://api.groq.com/openai/v1

EXAMPLE:
  llm = GroqLLM(config.groq_api_key, config.groq_model)
  answer = await llm.ask("Summarize this")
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

# Grab the custom OpenAI-compatible adapter that Groq reuses
from core.llm.custom import CustomLLM

# Groq's OpenAI-compatible API base URL
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


# Define the Groq adapter as a thin preset of the custom adapter
class GroqLLM(CustomLLM):
    """
    Groq provider. Works exactly like CustomLLM, but always uses Groq's base URL.
    """

    # Define the constructor
    def __init__(self, api_key: str, model: str) -> None:
        """
        Creates the Groq client.

        @param {str} api_key - The Groq API key (GROQ_API_KEY).
        @param {str} model - The Groq model name (GROQ_MODEL).
        @raises {ValueError} If the API key or model is missing.
        """
        # Check whether the API key is missing, with a Groq-specific hint
        if not api_key:
            # Report the missing key
            raise ValueError(
                "Groq is selected, but GROQ_API_KEY is missing. Open .env and set GROQ_API_KEY=<your key> (get one at https://console.groq.com/keys)."
            )
        # Check whether the model is missing
        if not model:
            # Report the missing model
            raise ValueError(
                "Groq is selected, but GROQ_MODEL is empty. Open .env and set e.g. GROQ_MODEL=openai/gpt-oss-120b."
            )
        # Let the custom adapter do the real work against Groq's endpoint
        super().__init__(api_key, model, GROQ_BASE_URL)
