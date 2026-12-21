#!/usr/bin/env python3
"""
bot.cogs.learn - /learn: shows a random Thai word

WHAT THIS FILE DOES:
  Adds /learn, which picks a random word from bot/assets/data/thai-words.json and shows
  its English meaning, Thai spelling and pronunciation, exactly like cocobot v3.9.0.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. The word list ships with the bot.
  - CAN:  Add or edit words in bot/assets/data/thai-words.json (each entry needs english, thai, transliteration).

AVAILABLE VARIABLES / EXPORTS:
  LearnCog(bot)     - the cog
  LearnCog.learn    - the /learn command
  WORD_LIST_PATH    - path to thai-words.json
  setup(bot)        - registers the cog

EXAMPLE:
  In Discord, type: /learn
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

# Grab JSON parsing for the word list
import json

# Grab random choice
import random

# Grab Path for the word list location
from pathlib import Path

# Grab discord for the interaction type
import discord

# Grab app_commands for slash commands
from discord import app_commands

# Grab the commands extension for cogs
from discord.ext import commands

# Grab the shared error prefix
from bot.utils.messages import ERROR_MESSAGE

# The vocabulary file (v3.9.0 used ./assets/data/thai-words.json relative to the working folder)
WORD_LIST_PATH = (
    Path(__file__).resolve().parent.parent / "assets" / "data" / "thai-words.json"
)


# Define the learn cog
class LearnCog(commands.Cog):
    """
    Cog with /learn, which shows one random Thai word with its translation.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot.

        @param {commands.Bot} bot - The bot instance.
        """
        # Store the bot
        self.bot = bot

    # Define the /learn command
    @app_commands.command(
        name="learn",
        description="Displays one of 250 core Thai words and its translation",
    )
    # Define the command handler
    async def learn_command(self, interaction: discord.Interaction) -> None:
        """
        Sends a random Thai word.

        @param {discord.Interaction} interaction - The slash command interaction.
        @returns {None} Returns nothing.
        """
        # Check if the word list file exists
        if not WORD_LIST_PATH.is_file():
            # Tell the user no vocabulary was found
            await interaction.response.send_message(
                f"{ERROR_MESSAGE}: No vocabulary found."
            )
            # Stop here
            return

        # Attempt to open and read the content of the word list file
        try:
            # Load the JSON data
            data = json.loads(WORD_LIST_PATH.read_text(encoding="utf-8"))
        # Catch invalid JSON
        except json.JSONDecodeError:
            # Tell the user the file is broken
            await interaction.response.send_message(
                f"{ERROR_MESSAGE}: Failed to read vocabulary data. The file may be "
                f"corrupted."
            )
            # Stop here
            return
        # Catch all other exceptions
        except (OSError, UnicodeError) as e:
            # Show the unexpected error
            await interaction.response.send_message(
                f"{ERROR_MESSAGE}: An unexpected error occurred: {e!s}"
            )
            # Stop here
            return

        # Check if the word list is empty
        if not data:
            # Tell the user the list is empty
            await interaction.response.send_message(
                f"{ERROR_MESSAGE}: I found the vocabulary file, but it contains no "
                f"words. Weird."
            )
            # Stop here
            return

        # Select a random word from the word list
        word = random.choice(data)

        # Check if the selected word contains necessary fields
        if (
            not word.get("english")
            or not word.get("thai")
            or not word.get("transliteration")
        ):
            # Tell the user the entry is incomplete
            await interaction.response.send_message(
                f"{ERROR_MESSAGE}: Something's wrong with this word entry. Missing "
                f"key data."
            )
            # Stop here
            return

        # Send the word with its translation and pronunciation
        await interaction.response.send_message(
            f'💡 **"{word["english"]}"** means **"{word["thai"]}"** in Thai and is '
            f"spoken like `{word['transliteration']}`"
        )


# Define the setup function that registers the cog
async def setup(bot: commands.Bot) -> None:
    """
    Adds the LearnCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(LearnCog(bot))
