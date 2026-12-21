#!/usr/bin/env python3
"""
bot.cogs.translate - /translate: translate text with Gemini

WHAT THIS FILE DOES:
  Adds /translate <text> [from_language] [to_language]. Without languages, Thai text is detected
  as Thai and Latin text as English; the target defaults to the opposite language.
  Replies with a blurple embed "🌐 Translation" showing input and output with their languages.
  Same source and target language gives an ephemeral error.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set GEMINI_API_KEY (or GOOGLE_API_KEY) in .env.
  - CAN:  Change the prompt in bot/prompts/translate.txt or the model with GEMINI_MODEL/GOOGLE_MODEL.

AVAILABLE VARIABLES / EXPORTS:
  TranslateCog(bot)               - the cog
  TranslateCog.translate_command  - the /translate command
  setup(bot)                      - registers the cog

EXAMPLE:
  In Discord, type: /translate text: สวัสดี to_language: German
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

# Stretch short panels to Discord's full embed width
from core.embeds import use_full_width

# Get a logger
logger = logging.getLogger(__name__)

# Discord embed limits
DISCORD_EMBED_FIELD_NAME_LIMIT = 256
# Discord embed field value limit
DISCORD_EMBED_FIELD_VALUE_LIMIT = 1024


# Define language normalisation
def _normalize_language(language: str | None) -> str | None:
    """
    Normalizes a user-provided language name for comparisons and prompts.

    @param {str|None} language - The language typed by the user.
    @returns {str|None} The trimmed, title-cased language, or None if empty.
    """
    # Nothing given
    if language is None:
        # No language
        return None

    # Strip whitespace
    normalized = language.strip()
    # Empty after stripping
    if not normalized:
        # No language
        return None

    # Title case it
    return normalized.title()


# Define source language detection
def _detect_source_language(text: str) -> str:
    """
    Guesses the source language: Thai if any Thai character is present, English if Latin letters, else Unknown.

    @param {str} text - The input text.
    @returns {str} "Thai", "English" or "Unknown".
    """
    # Thai Unicode block
    if any("\u0e00" <= character <= "\u0e7f" for character in text):
        # Thai
        return "Thai"
    # Latin letters
    if any(("a" <= character.casefold() <= "z") for character in text):
        # English
        return "English"
    # Unknown
    return "Unknown"


# Define default target
def _default_target_language(source_language: str) -> str:
    """
    Infers the default target language from the resolved source language.

    @param {str} source_language - The source language.
    @returns {str} "English" unless the source is English, then "Thai".
    """
    # Opposite of the source
    return "English" if source_language.casefold() != "english" else "Thai"


# Define escaping
def _escape_response_text(text: str) -> str:
    """
    Escapes user- or AI-provided text before placing it in a Discord message.

    @param {str} text - The text.
    @returns {str} Escaped text.
    """
    # Escape markdown and mentions
    return discord.utils.escape_markdown(discord.utils.escape_mentions(text))


# Define UTF-16 length
def _utf16_length(text: str) -> int:
    """
    Returns the number of UTF-16 code units Discord counts for a message.

    @param {str} text - The text.
    @returns {int} The UTF-16 length.
    """
    # Astral characters count as two units
    return sum(2 if ord(character) > 0xFFFF else 1 for character in text)


# Define truncation
def _truncate(text: str, limit: int) -> str:
    """
    Truncates text to a UTF-16 unit limit while making the omission visible with an ellipsis.

    @param {str} text - The text.
    @param {int} limit - Maximum UTF-16 units.
    @returns {str} The text, truncated if needed.
    """
    # Fits already
    if _utf16_length(text) <= limit:
        # Return unchanged
        return text
    # Tiny limit
    if limit <= 1:
        # Just an ellipsis
        return "…"[:limit]

    # Collect characters that fit
    truncated = []
    # Units used so far
    used_units = 0
    # Leave room for the ellipsis
    content_limit = limit - 1
    # Walk the characters
    for character in text:
        # Units of this character
        character_units = 2 if ord(character) > 0xFFFF else 1
        # Stop if it doesn't fit
        if used_units + character_units > content_limit:
            # Done
            break
        # Keep it
        truncated.append(character)
        # Count it
        used_units += character_units
    # Add the ellipsis
    return f"{''.join(truncated)}…"


# Define field value formatting
def _format_embed_value(text: str) -> str:
    """
    Formats content for a non-empty Discord embed field value.

    @param {str} text - The text.
    @returns {str} Escaped, truncated text or "*(empty)*".
    """
    # Escape it
    escaped = _escape_response_text(text)
    # Empty content
    if not escaped.strip():
        # Placeholder
        return "*(empty)*"
    # Truncate to the limit
    return _truncate(escaped, DISCORD_EMBED_FIELD_VALUE_LIMIT)


# Define field name formatting
def _format_field_name(icon: str, label: str, language: str) -> str:
    """
    Builds a safe embed field name while retaining the resolved language.

    @param {str} icon - The emoji.
    @param {str} label - "Input" or "Output".
    @param {str} language - The language name.
    @returns {str} The field name.
    """
    # Fixed prefix
    prefix = f"{icon} {label} · "
    # Remaining budget for the language
    language_budget = DISCORD_EMBED_FIELD_NAME_LIMIT - _utf16_length(prefix)
    # Escape and truncate the language
    safe_language = _truncate(_escape_response_text(language), language_budget)
    # Join
    return f"{prefix}{safe_language}"


# Define embed building
def _build_translation_embed(
    text: str,
    output: str,
    source_language: str,
    target_language: str,
) -> discord.Embed:
    """
    Builds the compact, single-column translation card.

    @param {str} text - The input text.
    @param {str} output - The translated text.
    @param {str} source_language - Displayed source language.
    @param {str} target_language - Target language.
    @returns {discord.Embed} The embed.
    """
    # Create the embed
    embed = discord.Embed(title="🌐 Translation", color=discord.Color.blurple())
    # Input field
    embed.add_field(
        name=_format_field_name("📥", "Input", source_language),
        value=_format_embed_value(text),
        inline=False,
    )
    # Output field
    embed.add_field(
        name=_format_field_name("📤", "Output", target_language),
        value=_format_embed_value(output),
        inline=False,
    )
    # Short field text would otherwise shrink the panel
    return use_full_width(embed)


# Define the translate cog
class TranslateCog(commands.Cog):
    """
    Cog with /translate.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot.

        @param {commands.Bot} bot - The bot instance.
        """
        # Store the bot
        self.bot = bot

    # Define the slash command
    @app_commands.command(
        name="translate", description="Translate text from one language to another"
    )
    # Describe parameters
    @app_commands.describe(
        text="The text to translate",
        from_language="Source language name (Default: Thai/English)",
        to_language="Target language name (Default: Opposite of `from_language`)",
    )
    # Define the handler
    async def translate_command(
        self,
        interaction: discord.Interaction,
        text: str,
        from_language: str | None = None,
        to_language: str | None = None,
    ) -> None:
        """
        Handles /translate.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {str} text - The text to translate.
        @param {str|None} from_language - Source language; guessed when omitted.
        @param {str|None} to_language - Target language; inferred when omitted.
        @returns {None} Returns nothing.
        """
        # Normalise the language options
        from_language = _normalize_language(from_language)
        # Normalise the target
        to_language = _normalize_language(to_language)

        # Remember what to display as source
        displayed_source_language = from_language

        # Fill in missing languages
        if from_language is None or to_language is None:
            # Detect the language of the text
            detected_language = _detect_source_language(text)

            # Source missing
            if from_language is None:
                # Show the detected language
                displayed_source_language = detected_language
                # Preserve the existing non-Thai fallback for translation routing,
                # but do not present unknown input as detected English.
                from_language = (
                    detected_language if detected_language != "Unknown" else "English"
                )
            # Target missing
            if to_language is None:
                # Use the opposite language
                to_language = _default_target_language(from_language)

        # If the user gave a source, display it
        if displayed_source_language is None:
            # Fall back to the source
            displayed_source_language = from_language

        # Same language twice
        if from_language.casefold() == to_language.casefold():
            # Ephemeral error
            await interaction.response.send_message(
                "❌ Source and target languages must be different.",
                ephemeral=True,
            )
            # Stop
            return

        # Try to defer the response immediately to avoid timeout
        try:
            # Defer
            await interaction.response.defer()
        # Interaction has already expired
        except discord.errors.NotFound:
            # Log and return
            logger.warning(
                f"Interaction expired for translate command by {interaction.user}"
            )
            # Stop
            return
        # Other defer errors
        except (discord.DiscordException, OSError) as e:
            # Log and stop
            logger.error(f"Failed to defer interaction: {e}")
            # Stop
            return

        # Try the translation
        try:
            # Initialize the AI helper with the preferred provider
            ai = AIClient.from_config(self.bot.config, "gemini")
            # Construct the prompt from the prompt file
            prompt = (
                load_prompt("translate.txt")
                .replace("{text}", text)
                .replace("{from_language}", from_language)
                .replace("{to_language}", to_language)
            )

            # Get the response from the AI (strict mode adds the "only return the result" suffix, like v3.9.0)
            output = await ai.prompt(prompt)

            # Check if the response is valid
            if not output or not str(output).strip():
                # Send error message if response is empty
                await interaction.followup.send(
                    ERROR_MESSAGE,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                # Stop
                return

            # Build the stacked embed
            embed = _build_translation_embed(
                text,
                str(output),
                displayed_source_language,
                to_language,
            )
            # Send it without pinging anyone
            await interaction.followup.send(
                embed=embed,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        # Handle API timeout errors
        except TimeoutError:
            # Timeout message
            await interaction.followup.send(
                "⏰ Request timed out after 10 seconds",
                allowed_mentions=discord.AllowedMentions.none(),
            )
        # Handle other exceptions
        except (discord.DiscordException, OSError, RuntimeError, ValueError) as e:
            # Log
            logger.exception("Translation error")
            # Escape and truncate the error
            error = _truncate(
                _escape_response_text(str(e)),
                2000 - _utf16_length("❌ Error: "),
            )
            # Send it
            await interaction.followup.send(
                f"❌ Error: {error}",
                allowed_mentions=discord.AllowedMentions.none(),
            )


# Define the setup function
async def setup(bot: commands.Bot) -> None:
    """
    Adds the TranslateCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(TranslateCog(bot))
