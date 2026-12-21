#!/usr/bin/env python3
"""
core.llm.base - shared interface for all LLM providers

WHAT THIS FILE DOES:
  Defines BaseLLM, the common base class that Google, DeepSeek and Custom implement.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Add a new provider: create a class that inherits from BaseLLM, implement ask(),
  - CAN:  and add it to get_llm() in core/llm/__init__.py.

AVAILABLE VARIABLES / EXPORTS:
  BaseLLM(api_key, model)                    - base class
  await llm.ask(prompt, system=None) -> str  - ask the LLM (implemented by each provider)
  llm.api_key, llm.model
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

# Grab ABC and abstractmethod to build an abstract base class
from abc import ABC, abstractmethod

# Maximum time in seconds to wait for an LLM answer before giving up
LLM_TIMEOUT = 60.0


# Define the base class that all LLM providers inherit from
class BaseLLM(ABC):
    """
    Shared interface for all LLM providers.

    Every provider (Google, DeepSeek, Custom) must implement ask().
    This way the bot can use every provider the same way: await bot.llm.ask("Hello")
    """

    # Define the constructor that stores the API key and model
    def __init__(self, api_key: str, model: str) -> None:
        """
        Remembers the API key and model name.

        @param {str} api_key - The API key of the provider.
        @param {str} model - The name of the model to use.
        """
        # Store the API key
        self.api_key = api_key
        # Store the model name
        self.model = model

    # Mark the next method as abstract, so subclasses have to implement it
    @abstractmethod
    # Define the method that sends a question to the LLM
    async def ask(self, prompt: str, system: str | None = None) -> str:
        """
        Sends a prompt to the LLM and returns the answer as text.

        @param {str} prompt - The question or instruction for the LLM.
        @param {str|None} system - Optional system prompt that defines the LLM's behaviour.
        @returns {str} The LLM's answer as text.
        @raises {RuntimeError} If the request fails, times out, or the model returns an empty answer.
        """
        # Nothing happens here; the subclasses do the actual work
        raise NotImplementedError
