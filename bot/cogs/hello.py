#!/usr/bin/env python3
"""
bot.cogs.hello - example cog with the /hello slash command

WHAT THIS FILE DOES:
  Adds /hello, which greets the user with a green success embed,
  saves the greeting in SQLite and shows how many greetings there were.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. This is a working example; keep it as a template or replace it.
  - CAN:  Copy this file to bot/cogs/<name>.py to create a new command. Every .py file in
  - CAN:  bot/cogs/ is loaded automatically (except files starting with _). Rename the class and command.
  - CAN:  Use self.bot.db, self.bot.api and self.bot.llm (see the commented examples below).

AVAILABLE VARIABLES / EXPORTS:
  HelloCog(bot)        - the cog
  HelloCog.hello       - the /hello command
  setup(bot)           - required by discord.py to register the cog

EXAMPLE:
  In Discord, type: /hello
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

# Grab the logging module to record events in the cog
import logging

# Grab discord for type hints on interactions
import discord

# Grab app_commands for slash commands
from discord import app_commands

# Grab the commands extension for cogs
from discord.ext import commands

# Grab the example database queries
from bot.db.example_queries import count_greetings, save_greeting

# Grab the success embed helper for a clean reply
from core.embeds import success_embed

# Get the central logger of the bot
logger = logging.getLogger("cocobot.cogs.hello")


# Define the cog that contains the /hello command
class HelloCog(commands.Cog):
    """
    Example cog with the /hello slash command.

    Shows how to access self.bot.db, self.bot.llm and self.bot.api inside a cog.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot.

        @param {commands.Bot} bot - The bot instance (CocoBot).
        """
        # Store the bot so we can access db, llm and api later
        self.bot = bot

    # Turn the next method into a slash command named "hello"
    @app_commands.command(name="hello", description="Says a friendly hello")
    # Define the command itself
    async def hello(self, interaction: discord.Interaction) -> None:
        """
        Greets the user with a success embed and saves the greeting in the database.

        @param {discord.Interaction} interaction - The slash command interaction from Discord.
        @returns {None} Returns nothing, but replies in Discord.
        """
        # Save the greeting in the SQLite database
        await save_greeting(self.bot.db, interaction.user.id, str(interaction.user))
        # Count how many greetings there have been so far
        total = await count_greetings(self.bot.db)

        # --- Examples of how to use db, llm and api (just uncomment) ---
        #
        # Query the SQLite database directly:
        # row = await self.bot.db.fetchone("SELECT COUNT(*) AS total FROM greetings")
        #
        # Ask the LLM (only if LLM_PROVIDER is set in the .env):
        # if self.bot.llm is not None:
        #     answer = await self.bot.llm.ask("Greet me in Thai", system="You are a friendly bot.")
        #
        # Call a REST API through your own service:
        # from bot.services.example_api import ExchangeRateService
        # rate = await ExchangeRateService(self.bot.api).get_thb_rate()

        # Build a green embed with the greeting and the greeting count
        embed = success_embed(
            "Hello!",
            f"Hello {interaction.user.mention}! Nice to see you here. (Greeting #{total})",
        )
        # Reply to the user with the embed
        await interaction.response.send_message(embed=embed)
        # Log who used the command
        logger.info("/hello was used by %s.", interaction.user)


# Define setup(), which discord.py calls when the cog is loaded
async def setup(bot: commands.Bot) -> None:
    """
    Adds the cog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Register the HelloCog with the bot
    await bot.add_cog(HelloCog(bot))
