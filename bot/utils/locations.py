#!/usr/bin/env python3
"""
bot.utils.locations - default city per Discord channel, plus URL sanitising

WHAT THIS FILE DOES:
  /weather and /pollution use the channel the command was typed in to pick a default
  city when the user doesn't give one (channel ID first, then channel name, then Bangkok).
  Also percent-encodes URLs the same way cocobot v3.9.0 did.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Add your own channel -> city mappings to CHANNEL_ID_LOCATION_MAP (preferred) or CHANNEL_LOCATION_DEFAULTS.
  - CAN:  Call resolve_channel_location(interaction) in your own commands.

AVAILABLE VARIABLES / EXPORTS:
  CHANNEL_ID_LOCATION_MAP                    - channel ID -> city
  CHANNEL_LOCATION_DEFAULTS                  - channel name -> city
  resolve_channel_location(interaction, fallback="Bangkok") -> str
  sanitize_url(url) -> str

EXAMPLE:
  city = resolve_channel_location(interaction)   # "Chiang Mai" in #chiang-mai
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

# Grab URL parsing and quoting for sanitize_url
import urllib.parse

# Grab Final so the maps are marked as constants
from typing import Final

# Grab discord for the type hint
import discord

# ---------------------------------------------------------------------------
# CHANNEL ID -> LOCATION MAP  (takes priority over the name-based map below)
# ---------------------------------------------------------------------------
# Format:  <channel_id_as_int>: '<City Name>',
# Example: 1234567890123456789: 'Bangkok',
# ---------------------------------------------------------------------------
CHANNEL_ID_LOCATION_MAP: Final[dict[int, str]] = {
    # Bangkok channel
    1148765003005042719: "Bangkok",
    # Chiang Mai channel
    1148765027873083392: "Chiang Mai",
    # Chon Buri channel
    1148765313891041392: "Chon Buri",
    # Khon Kaen channel
    1148765077797863464: "Khon Kaen",
    # Krabi channel
    1241487264735821844: "Krabi",
    # Pattaya channel
    1148765044688039986: "Pattaya",
}

# Name-based fallback map (used when a channel ID is not listed above)
CHANNEL_LOCATION_DEFAULTS: Final[dict[str, str]] = {
    # Bangkok by name
    "bangkok": "Bangkok",
    # Chiang Mai by name
    "chiang-mai": "Chiang Mai",
    # Chon Buri by name
    "chon-buri": "Chon Buri",
    # Khon Kaen by name
    "khon-kaen": "Khon Kaen",
    # Krabi by name
    "krabi": "Krabi",
    # Pattaya by name
    "pattaya": "Pattaya",
}


# Define the function that picks a default city from the channel
def resolve_channel_location(
    interaction: discord.Interaction, fallback: str = "Bangkok"
) -> str:
    """
    Resolves a default city/location from the channel the interaction came from.

    Resolution order:
    1. CHANNEL_ID_LOCATION_MAP - exact channel ID match (highest priority).
    2. CHANNEL_LOCATION_DEFAULTS - channel name match (fallback).
    3. fallback - hardcoded default (lowest priority, default: Bangkok).

    @param {discord.Interaction} interaction - The slash command interaction.
    @param {str} fallback - City used when the channel is not mapped.
    @returns {str} The resolved city name.
    """
    # Get the channel of the interaction
    channel = interaction.channel
    # Get the channel ID if there is one
    channel_id: int | None = getattr(channel, "id", None)

    # 1. ID-based lookup (priority)
    if channel_id is not None and channel_id in CHANNEL_ID_LOCATION_MAP:
        # Return the mapped city
        return CHANNEL_ID_LOCATION_MAP[channel_id]

    # 2. Name-based lookup (fallback)
    channel_name: str | None = getattr(channel, "name", None)
    # Check the channel name against the name map
    if channel_name is not None and channel_name in CHANNEL_LOCATION_DEFAULTS:
        # Return the mapped city
        return CHANNEL_LOCATION_DEFAULTS[channel_name]

    # 3. Final hardcoded default
    return fallback


# Define the URL sanitiser
def sanitize_url(url: str) -> str:
    """
    Percent-encodes special characters in the path, query and fragment of a URL.

    @param {str} url - The URL to sanitise.
    @returns {str} The sanitised URL.
    """
    # Split the URL into its components
    parsed = urllib.parse.urlsplit(url)

    # Rebuild the URL with encoded components
    return urllib.parse.urlunsplit(
        (
            parsed.scheme,
            parsed.netloc,
            urllib.parse.quote(parsed.path, safe="/"),
            urllib.parse.quote(parsed.query, safe="=&?"),
            urllib.parse.quote(parsed.fragment, safe=""),
        )
    )
