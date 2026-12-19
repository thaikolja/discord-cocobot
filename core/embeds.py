#!/usr/bin/env python3
"""
core.embeds - consistent Discord embeds

WHAT THIS FILE DOES:
  Builds Discord embeds with a uniform look: title, optional description,
  a color per type (info, success, warning, error) and a timestamp.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Use the helpers in any cog: `await interaction.response.send_message(embed=success_embed("Done"))`.
  - CAN:  Add fields afterwards: `embed.add_field(name="Rate", value="36.5")`.
  - CAN:  Add your own embed type by calling build_embed() with another color.

AVAILABLE VARIABLES / EXPORTS:
  info_embed(title, description='')     - blue
  success_embed(title, description='')  - green
  warning_embed(title, description='')  - gold
  error_embed(title='Something went wrong', description='')  - red
  build_embed(title, description='', color=COLOR_INFO)
  COLOR_INFO, COLOR_SUCCESS, COLOR_WARNING, COLOR_ERROR

EXAMPLE:
  from core.embeds import error_embed
  await interaction.response.send_message(embed=error_embed("Nope", "You can't do that."), ephemeral=True)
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

# Grab discord.py so we can build embeds
import discord

# Define the colors used for the different kinds of embeds
COLOR_INFO = discord.Color.blurple()
# Green for good news
COLOR_SUCCESS = discord.Color.green()
# Yellow/orange for warnings
COLOR_WARNING = discord.Color.gold()
# Red for errors
COLOR_ERROR = discord.Color.red()


# Define the central helper that all other embed functions use
def build_embed(
    title: str, description: str = "", color: discord.Color = COLOR_INFO
) -> discord.Embed:
    """
    Builds an embed with a title, an optional description, a color and the current timestamp.

    @param {str} title - The bold title at the top of the embed.
    @param {str} description - Optional text below the title.
    @param {discord.Color} color - The color of the bar on the left side.
    @returns {discord.Embed} The finished embed.
    """
    # Create the embed with title, description, color and the current UTC time
    return discord.Embed(
        title=title,
        description=description or None,
        color=color,
        timestamp=discord.utils.utcnow(),
    )


# Define the helper for neutral information
def info_embed(title: str, description: str = "") -> discord.Embed:
    """
    Builds a blue info embed.

    @param {str} title - The title of the embed.
    @param {str} description - Optional text below the title.
    @returns {discord.Embed} The finished info embed.
    """
    # Build the embed with the info color
    return build_embed(title, description, COLOR_INFO)


# Define the helper for successful actions
def success_embed(title: str, description: str = "") -> discord.Embed:
    """
    Builds a green success embed.

    @param {str} title - The title of the embed.
    @param {str} description - Optional text below the title.
    @returns {discord.Embed} The finished success embed.
    """
    # Build the embed with the success color
    return build_embed(title, description, COLOR_SUCCESS)


# Define the helper for warnings
def warning_embed(title: str, description: str = "") -> discord.Embed:
    """
    Builds a yellow warning embed.

    @param {str} title - The title of the embed.
    @param {str} description - Optional text below the title.
    @returns {discord.Embed} The finished warning embed.
    """
    # Build the embed with the warning color
    return build_embed(title, description, COLOR_WARNING)


# Define the helper for errors
def error_embed(
    title: str = "Something went wrong", description: str = ""
) -> discord.Embed:
    """
    Builds a red error embed.

    @param {str} title - The title of the embed (defaults to "Something went wrong").
    @param {str} description - Optional text below the title.
    @returns {discord.Embed} The finished error embed.
    """
    # Build the embed with the error color
    return build_embed(title, description, COLOR_ERROR)
