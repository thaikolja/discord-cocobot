#!/usr/bin/env python3
"""
core.llm - chooses the LLM provider from LLM_PROVIDER

WHAT THIS FILE DOES:
  Provides get_llm(config), which returns a Google, DeepSeek or Custom LLM,
  or None if LLM_PROVIDER is empty. Provider packages are imported lazily.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. Leave LLM_PROVIDER empty to run without an LLM.
  - CAN:  Switch provider by changing LLM_PROVIDER in .env (google, deepseek, custom).
  - CAN:  Use the LLM in cogs via self.bot.llm (check for None first).
  - CAN:  Register a new provider by adding a branch in get_llm().

AVAILABLE VARIABLES / EXPORTS:
  get_llm(config) -> BaseLLM | None
  BaseLLM  - shared interface with ask(prompt, system=None)

EXAMPLE:
  if self.bot.llm is not None:
      answer = await self.bot.llm.ask("Say hi in Thai")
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

# Grab the logging module to record the LLM choice
import logging

# Grab the Config class for the type hint
from core.config import Config

# Grab the base class for the type hint
from core.llm.base import BaseLLM

# Get the central logger of the bot
logger = logging.getLogger("cocobot.llm")


# Define the factory function that builds the right LLM provider
def get_llm(config: Config) -> BaseLLM | None:
    """
    Creates the LLM provider configured in LLM_PROVIDER.

    @param {Config} config - The loaded configuration of the bot.
    @returns {BaseLLM|None} The matching provider, or None if LLM_PROVIDER is empty.
    @raises {ValueError} If LLM_PROVIDER has an unknown value or required keys/settings are missing.
        The message names the exact variable to set in .env.
    """
    # Read the configured provider
    provider = config.llm_provider

    # Check whether no provider is configured
    if not provider:
        # Return None; the bot then runs without an LLM
        return None

    # Check whether Google is configured
    if provider == "google":
        # Load the Google adapter only now
        from core.llm.google import GoogleLLM

        # Log which provider is used
        logger.info("LLM provider: Google (%s)", config.google_model)
        # Return the Google adapter
        return GoogleLLM(config.google_api_key, config.google_model)

    # Check whether DeepSeek is configured
    if provider == "deepseek":
        # Load the DeepSeek adapter only now
        from core.llm.deepseek import DeepSeekLLM

        # Log which provider is used
        logger.info("LLM provider: DeepSeek (%s)", config.deepseek_model)
        # Return the DeepSeek adapter
        return DeepSeekLLM(config.deepseek_api_key, config.deepseek_model)

    # Check whether Groq is configured
    if provider == "groq":
        # Load the Groq adapter only now
        from core.llm.groq import GroqLLM

        # Log which provider is used
        logger.info("LLM provider: Groq (%s)", config.groq_model)
        # Return the Groq adapter
        return GroqLLM(config.groq_api_key, config.groq_model)

    # Check whether a custom provider is configured
    if provider == "custom":
        # Load the custom adapter only now
        from core.llm.custom import CustomLLM

        # Log which provider is used
        logger.info("LLM provider: Custom (%s)", config.custom_llm_model)
        # Return the custom adapter
        return CustomLLM(
            config.custom_llm_api_key,
            config.custom_llm_model,
            config.custom_llm_base_url,
        )

    # Report that the configured provider is unknown
    raise ValueError(
        f"Unknown LLM_PROVIDER: {provider!r}. Open .env and set LLM_PROVIDER to one of: google, deepseek, groq, custom, or leave it empty for no LLM."
    )
