#!/usr/bin/env python3
"""
bot.cogs.transliterate - /transliterate: Thai text to Latin script with tone marks

WHAT THIS FILE DOES:
  Adds /transliterate <text>. Sends the Thai text to Gemini with the prompt in
  bot/prompts/transliterate.txt and replies "✍️ **Transliteration:** sà-wàt-dii".

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set GEMINI_API_KEY (or GOOGLE_API_KEY) in .env.
  - CAN:  Change the transliteration rules in bot/prompts/transliterate.txt (keep {text}).

AVAILABLE VARIABLES / EXPORTS:
  Transliterate(bot)                   - the cog
  Transliterate.transliterate_command  - the /transliterate command
  setup(bot)                           - registers the cog

EXAMPLE:
  In Discord, type: /transliterate text: สวัสดี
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

# Grab logging
import logging

# Grab discord
import discord

# Grab app_commands
from discord import app_commands

# Grab commands
from discord.ext import commands

# Grab the AI helper
from bot.services.llm import AIClient

# Grab the prompt loader
from bot.utils.example_helpers import load_prompt

# Grab the shared error prefix
from bot.utils.messages import ERROR_MESSAGE

# Get a logger
logger = logging.getLogger(__name__)


# Define the transliterate cog
class Transliterate(commands.Cog):
    """
    Cog with /transliterate, which turns Thai text into Latin script using Gemini.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot and sets the AI provider.

        @param {commands.Bot} bot - The bot instance.
        """
        # Store the bot
        self.bot = bot
        # Set the default AI provider
        self.ai_provider = "gemini"

    # Define the command
    @app_commands.command(
        name="transliterate",
        description="Transliterates Thai words and sentences into the English alphabet",
    )
    # Describe the option
    @app_commands.describe(text="The Thai text to be butchered into Latin script.")
    # Define the handler
    async def transliterate_command(
        self, interaction: discord.Interaction, text: str
    ) -> None:
        """
        Handles /transliterate.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {str} text - The Thai input.
        @returns {None} Returns nothing.
        """
        # Try to defer because the AI may take a while
        try:
            # Defer
            await interaction.response.defer()
        # Interaction expired
        except discord.errors.NotFound:
            # Log and stop
            logger.warning(
                f"Interaction expired for transliterate command by {interaction.user}"
            )
            # Stop
            return
        # Other defer errors
        except (discord.DiscordException, OSError) as e:
            # Log and stop
            logger.error(f"Failed to defer interaction: {e}")
            # Stop
            return

        # Check if the input is just whitespace
        if not text or text.isspace():
            # Tell the user to add Thai text
            await interaction.followup.send(
                "✍️ How about adding some text in Thai, you cocotwat!"
            )
            # Stop
            return

        # Try the transliteration
        try:
            # Initialize the AI helper for the requested task
            ai = AIClient.from_config(self.bot.config, self.ai_provider)

            # Construct the prompt from the prompt file
            prompt = load_prompt("transliterate.txt").replace("{text}", text)

            # Send the prompt to the AI
            answer = await ai.prompt(prompt)

            # Check if the AI responded with content
            if not answer or answer.isspace():
                # Log at debug level
                logger.debug(
                    f"AI returned an empty or whitespace response for input: {text}"
                )
                # Inform the user
                await interaction.followup.send(
                    f"{ERROR_MESSAGE} @cocobot seems to be speechless. It didn't give anything useful. Poetic as always..."
                )
                # Stop
                return

            # Clean the AI response to remove extraneous characters
            transliteration = (
                answer.strip().replace(":", "").replace('"', "").replace("'", "")
            )

            # Collapse multiple spaces
            transliteration = " ".join(transliteration.split())

            # Send the final transliterated text
            await interaction.followup.send(f"✍️ **Transliteration:** {transliteration}")

        # Handle ValueError exceptions
        except ValueError as ve:
            # Log
            logger.warning(
                f"ValueError during transliteration for input '{text}': {ve}"
            )
            # Inform the user
            await interaction.followup.send(
                f"{ERROR_MESSAGE} Looks like there was invalid data somewhere. Check your input, maybe?"
            )
        # Handle unexpected exceptions
        except (discord.DiscordException, OSError, RuntimeError, TimeoutError) as e:
            # Log
            logger.warning(
                f"An error occurred during transliteration for input '{text}': {e}"
            )
            # Blame the programmer, as v3.9.0 did
            await interaction.followup.send(
                f"{ERROR_MESSAGE} Blame @Kolja, the coconut head; he programmed me, after all!"
            )


# Define the setup function
async def setup(bot: commands.Bot) -> None:
    """
    Adds the Transliterate cog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(Transliterate(bot))
