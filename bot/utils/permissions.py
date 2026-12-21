#!/usr/bin/env python3
"""
bot.utils.permissions - moderator checks, text sanitising and cache bypass rules

WHAT THIS FILE DOES:
  Provides the permission and text helpers that cocobot v3.9.0 kept in utils/security.py,
  plus the "privileged users skip the cache" rule used by /weather, /time,
  /exchangerate and /pollution.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Use is_moderator_or_above(member) for staff-only commands.
  - CAN:  Use sanitize_text() / escape_markdown() before showing user input in embeds.
  - CAN:  Use is_cache_privileged(interaction, enabled) to decide whether to skip cached API data.

AVAILABLE VARIABLES / EXPORTS:
  is_moderator_or_above(member) -> bool   - owner, administrator, moderate/kick/ban members or manage messages
  sanitize_text(text, max_length=1000) -> str
  escape_markdown(text) -> str
  is_cache_privileged(interaction, enabled=True) -> bool

EXAMPLE:
  if not is_moderator_or_above(interaction.user):
      await interaction.response.send_message("❌ Only moderators...", ephemeral=True)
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

# Grab regular expressions for escaping markdown
import re

# Grab discord for type hints
import discord


# Define the moderator check exactly as in cocobot v3.9.0
def is_moderator_or_above(member: discord.Member) -> bool:
    """
    Returns whether the member is the guild owner or has staff permissions.

    @param {discord.Member} member - The member to check.
    @returns {bool} True for the owner, administrators, and members who can moderate, kick, ban or manage messages.
    """
    # Get the guild of the member, if any
    guild = getattr(member, "guild", None)
    # The server owner always counts as moderator or above
    if guild is not None and member.id == getattr(guild, "owner_id", None):
        # Owner
        return True
    # Read the member's server permissions
    permissions = member.guild_permissions
    # Check the staff permissions
    return any(
        (
            permissions.administrator,
            permissions.moderate_members,
            permissions.kick_members,
            permissions.ban_members,
            permissions.manage_messages,
        )
    )


# Define plain text sanitising as in cocobot v3.9.0
def sanitize_text(text: str | None, max_length: int = 1000) -> str:
    """
    Strips whitespace, truncates to max_length and removes control characters.

    @param {str|None} text - The text to sanitise (None becomes "").
    @param {int} max_length - Maximum length after stripping.
    @returns {str} The sanitised text.
    """
    # Treat None as empty text
    if text is None:
        # Nothing to clean
        return ""

    # Strip leading/trailing whitespace
    text = text.strip()

    # Truncate if too long
    if len(text) > max_length:
        # Cut to the limit
        text = text[:max_length]

    # Remove control characters except common whitespace
    text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", text)

    # Return the cleaned text
    return text


# Define markdown escaping as in cocobot v3.9.0
def escape_markdown(text: str) -> str:
    """
    Escapes Discord markdown characters so user input can't break formatting.

    @param {str} text - The text to escape.
    @returns {str} The escaped text.
    """
    # Characters to escape in Discord markdown
    markdown_chars = r"([*_~`\\>\[\](){}#+\-=|.!])"
    # Put a backslash in front of every markdown character
    return re.sub(markdown_chars, r"\\\1", text)


# Define the privileged cache bypass rule from cocobot v3.9.0
def is_cache_privileged(interaction: discord.Interaction, enabled: bool = True) -> bool:
    """
    Returns True if the user is the server owner, an administrator or can manage the server,
    so they always get a fresh API response instead of a cached one.

    @param {discord.Interaction} interaction - The slash command or button interaction.
    @param {bool} enabled - CACHE_BYPASS_PRIVILEGED; if False nobody bypasses the cache.
    @returns {bool} True if the cache should be bypassed.
    """
    # Only bypass inside a server and when the feature is enabled
    if not enabled or interaction.guild is None:
        # No bypass
        return False
    # Read the user's permissions (missing in some edge cases)
    permissions = getattr(interaction.user, "guild_permissions", None)
    # Check owner, administrator or manage_guild
    return bool(
        interaction.user.id == interaction.guild.owner_id
        or (
            permissions is not None
            and (permissions.administrator or permissions.manage_guild)
        )
    )
