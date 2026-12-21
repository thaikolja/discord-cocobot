#!/usr/bin/env python3
"""
bot.utils.example_helpers - example helper: load prompts from bot/prompts/

WHAT THIS FILE DOES:
  Provides load_prompt(), which reads a prompt file from bot/prompts/ and skips its '#' guide lines.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Add your own small helper functions here or in new files in bot/utils/.

AVAILABLE VARIABLES / EXPORTS:
  load_prompt(filename) -> str   - e.g. load_prompt('_example.txt')
  PROMPTS_DIR                    - path to bot/prompts/

EXAMPLE:
  from bot.utils.example_helpers import load_prompt
  system = load_prompt("_example.txt")
  answer = await self.bot.llm.ask("Hello!", system=system)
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

# Grab Path to work with file paths cleanly
from pathlib import Path

# Remember the folder where the prompts live (next to utils/ inside bot/)
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


# Define the helper function that reads a prompt
def load_prompt(filename: str) -> str:
    """
    Reads a prompt file from bot/prompts/, ignoring guide lines that start with "#".

    @param {str} filename - File name inside bot/prompts/, e.g. "_example.txt".
    @returns {str} The prompt text without guide lines and without surrounding whitespace.
    @raises {FileNotFoundError} If the file doesn't exist. The message names the expected path.
    @raises {ValueError} If the file name contains a folder or "..".
    """
    # Reject names with folders or "..", so only files inside bot/prompts/ can be read
    if Path(filename).name != filename:
        # Raise a clear error
        raise ValueError(
            f"Invalid prompt file name: {filename!r}. Use just a file name inside bot/prompts/, e.g. '_example.txt'."
        )
    # Build the complete path to the prompt file
    path = PROMPTS_DIR / filename
    # Check whether the file is missing
    if not path.is_file():
        # Raise a clear error naming the file and folder
        raise FileNotFoundError(
            f"Prompt file not found: {path}. Put the file in bot/prompts/ and check the file name."
        )
    # Read all lines of the file
    lines = path.read_text(encoding="utf-8").splitlines()
    # Keep only lines that are not guide comments
    content = [line for line in lines if not line.lstrip().startswith("#")]
    # Join the lines back together, strip whitespace and return the prompt
    return "\n".join(content).strip()
