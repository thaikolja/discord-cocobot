#!/usr/bin/env python3
"""
bot.cogs.summarize - /summarize: summarize recent messages in the channel

WHAT THIS FILE DOES:
  Adds /summarize [limit] (default 20, 1-50). Reads the last messages of the current channel and
  asks the AI (SUMMARY_PROVIDER: deepseek by default, or gemini/google or groq) for a short,
  slightly sarcastic summary, posted without pinging the invoker.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set the API key of SUMMARY_PROVIDER (DEEPSEEK_API_KEY, GEMINI_API_KEY/GOOGLE_API_KEY or GROQ_API_KEY).
  - CAN:  Change SUMMARY_PROVIDER, or the prompt in bot/prompts/summarize.txt (keep {transcript}).
  - CAN:  Give the bot "Read Message History" in the channels where /summarize is used.

AVAILABLE VARIABLES / EXPORTS:
  SummarizeCog(bot)               - the cog
  SummarizeCog.summarize_command  - the /summarize command
  setup(bot)                      - registers the cog

EXAMPLE:
  In Discord, type: /summarize limit: 50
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
logger = logging.getLogger("cocobot.cogs.summarize")


# Define the reply helper
async def _send_summarize_result(
    interaction: discord.Interaction, content: str
) -> None:
    """
    Delivers a summarize reply without pinging the invoker.

    Prefers the interaction webhook (defer/followup). If Discord already expired the token,
    posts to the channel instead.

    @param {discord.Interaction} interaction - The slash command interaction.
    @param {str} content - The text to send.
    @returns {None} Returns nothing.
    """
    # If we already responded, use a follow-up
    if interaction.response.is_done():
        # Try the follow-up
        try:
            # Send it
            await interaction.followup.send(content)
            # Done
            return
        # Fall back to the channel
        except (discord.HTTPException, discord.NotFound):
            # Log
            logger.warning("Summarize followup failed; falling back to channel send")
    # Otherwise use the first response
    else:
        # Try the response
        try:
            # Send it
            await interaction.response.send_message(content)
            # Done
            return
        # Fall back to the channel
        except (discord.HTTPException, discord.NotFound, discord.InteractionResponded):
            # Log
            logger.warning("Summarize response failed; falling back to channel send")

    # Last resort: post in the channel
    await interaction.channel.send(content)


# Define the summarize cog
class SummarizeCog(commands.Cog):
    """
    Cog with /summarize.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot and the configured summary provider.

        @param {commands.Bot} bot - The bot instance.
        @raises {ValueError} If SUMMARY_PROVIDER is not a known provider (as in v3.9.0).
        """
        # Store the bot
        self.bot = bot
        # Read the provider from the config
        summary_provider = bot.config.summary_provider
        # Build the AI client (raises ValueError for unknown providers)
        self.ai = AIClient.from_config(bot.config, summary_provider)
        # Log the model this cog will call
        logger.info("Summarize: %s", self.ai.model_name)

    # Define the command
    @app_commands.command(
        name="summarize", description="Summarize recent messages in the current channel"
    )
    # Describe the option
    @app_commands.describe(
        limit="Number of recent messages to summarize (Default: 20, Max: 50)"
    )
    # Define the handler
    async def summarize_command(
        self,
        interaction: discord.Interaction,
        limit: app_commands.Range[int, 1, 50] = 20,
    ) -> None:
        """
        Summarizes recent messages in the current channel.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {int} limit - Number of messages (1-50, default 20).
        @returns {None} Returns nothing.
        """
        # ACK within Discord's 3s window
        try:
            # Defer if not done yet
            if not interaction.response.is_done():
                # Show thinking
                await interaction.response.defer(thinking=True)
        # Expired
        except discord.NotFound:
            # Log
            logger.warning(
                "Summarize interaction expired before defer for %s; will post to the channel",
                interaction.user,
            )
        # Already responded
        except discord.InteractionResponded:
            # Ignore
            pass
        # Other HTTP problems
        except discord.HTTPException as exc:
            # Log
            logger.warning("Summarize defer failed: %s", exc)

        # Try to summarize
        try:
            # Pull recent messages from the channel
            messages = [msg async for msg in interaction.channel.history(limit=limit)]

            # If the channel is empty, short-circuit
            if not messages:
                # Tell the user
                await _send_summarize_result(
                    interaction,
                    "Nothing to summarize here. Is the channel as deserted as August's Kabakon?",
                )
                # Stop
                return

            # channel.history returns messages newest to oldest, so flip it
            messages.reverse()

            # Build a simple text transcript
            transcript_lines = []
            # Go through the messages
            for msg in messages:
                # Author display name
                author_name = msg.author.display_name
                # Clean content
                content = msg.clean_content
                # Skip empty messages
                if content:
                    # Add the line
                    transcript_lines.append(f"{author_name}: {content}")

            # Nothing left after cleaning
            if not transcript_lines:
                # Tell the user
                await _send_summarize_result(
                    interaction,
                    "Could not find any text content to summarize.",
                )
                # Stop
                return

            # Combine everything into one string
            transcript = "\n".join(transcript_lines)

            # Build the prompt from the prompt file
            prompt = load_prompt("summarize.txt").replace("{transcript}", transcript)

            # Ask the AI without the strict suffix (v3.9.0 passed strict=False)
            summary = await self.ai.prompt(str(prompt), False)

            # If the AI flakes out, show an error
            if not summary:
                # Error reply
                await _send_summarize_result(
                    interaction,
                    f"{ERROR_MESSAGE} The AI failed to generate a summary.",
                )
                # Stop
                return

            # Avoid a wall of text
            if len(summary) > 1000:
                # Cut it
                summary = summary[:800] + "..."

            # Send the summary
            await _send_summarize_result(interaction, summary)

        # Missing permissions to read history
        except discord.errors.Forbidden:
            # Log
            logger.error("Error: Missing permissions to read message history.")
            # Tell the user
            await _send_summarize_result(
                interaction,
                f"{ERROR_MESSAGE} I don't have permission to read the message history here.",
            )
        # Catch-all
        except (
            discord.DiscordException,
            OSError,
            RuntimeError,
            ValueError,
            TimeoutError,
        ):
            # Log
            logger.exception("Error fetching/summarizing messages")
            # Tell the user
            await _send_summarize_result(
                interaction,
                f"{ERROR_MESSAGE} Couldn't summarize the chat. Is my coconut battery dead?",
            )


# Define the setup function
async def setup(bot: commands.Bot) -> None:
    """
    Adds the SummarizeCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(SummarizeCog(bot))
