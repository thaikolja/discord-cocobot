#!/usr/bin/env python3
"""
bot.cogs.leave - member leave lines and /simulate-leave

WHAT THIS FILE DOES:
  When a person leaves, posts a professional line in the log channel.
  If LEAVE_PUBLIC_ANNOUNCEMENTS is true, also posts a fun line in the last
  text channel that person spoke in. /simulate-leave previews a fun line
  without removing anyone. Codas come from bot/assets/data/messages.json.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. The cog loads with the other files in bot/cogs/.
  - CAN:  Edit the ten codas in bot/assets/data/messages.json.
  - CAN:  Set LEAVE_PUBLIC_ANNOUNCEMENTS and LEAVE_LOG_CHANNEL_ID in .env.

AVAILABLE VARIABLES / EXPORTS:
  load_leave_messages(path) -> list[str]
  format_leave_message(display_name, coda="") -> str
  format_leave_log_message(display_name, user_id) -> str
  LeaveMessageDeck(templates)
  LeaveCog(bot)
  setup(bot)

EXAMPLE:
  In Discord, type: /simulate-leave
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

# Make modern type hints work the same on Python 3.10 through 3.15+
from __future__ import annotations

# Grab json so the coda file can be loaded
import json

# Grab logging so send failures are recorded
import logging

# Grab random so the coda deck can shuffle
import random

# Grab Path so the coda file is found next to this package
from pathlib import Path

# Grab discord for the listener and the slash command
import discord

# Grab app_commands for /simulate-leave
from discord import app_commands

# Grab commands for the cog base class
from discord.ext import commands

# Grab the default log channel already used by config
from core.config import DEFAULT_LEAVE_LOG_CHANNEL_ID

# Grab the same staff check /warn uses
from bot.utils.permissions import is_moderator_or_above

# Get a logger for this cog
logger = logging.getLogger("cocobot.cogs.leave")

# Coda file (ten static lines, never generated at runtime)
MESSAGES_PATH = (
    Path(__file__).resolve().parent.parent / "assets" / "data" / "messages.json"
)

# Public leave lines start with this emoji
LEAVE_PREFIX_EMOJI = "👋"

# A coda must not already contain the prefix, a name placeholder, or markdown bold
FORBIDDEN_CODA_MARKERS = ("{name}", "{user}", LEAVE_PREFIX_EMOJI, "**")


# Define reading one coda out of a JSON entry
def _coda_from_entry(entry: object) -> str | None:
    """
    Returns a leave coda from a string or a {"message": "..."} object.

    @param {object} entry - One value from messages.json.
    @returns {str|None} The coda, or None when the entry is empty or unsafe.
    """
    # A bare string is the coda itself
    if isinstance(entry, str):
        # Use it directly
        text = entry
    # Chrome-locale style objects store the line under "message"
    elif isinstance(entry, dict):
        # Read that field
        text = entry.get("message")
    # Anything else is not a coda
    else:
        # Skip it
        return None
    # Non-text values are skipped
    if not isinstance(text, str):
        # Not a coda
        return None
    # Trim surrounding whitespace
    coda = text.strip()
    # Empty lines are skipped
    if not coda:
        # Not a coda
        return None
    # Reject lines that would break the bold name or smuggle a placeholder
    if any(marker in coda for marker in FORBIDDEN_CODA_MARKERS):
        # Not a coda
        return None
    # Usable coda
    return coda


# Define loading the static coda list
def load_leave_messages(path: str | Path = MESSAGES_PATH) -> list[str]:
    """
    Loads static leave codas. Does not call any LLM.

    @param {str|Path} path - JSON file. Numeric keys are sorted in number order.
    @returns {list<str>} The usable codas.
    @raises {OSError} If the file cannot be read.
    @raises {json.JSONDecodeError} If the file is not JSON.
    """
    # Read the file as UTF-8
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    # Objects are keyed ("1", "2", ...); lists are already in order
    if isinstance(data, dict):
        # Numeric keys first, then any other key as text
        def sort_key(key: str) -> tuple[int, int | str]:
            # Try a numeric key
            try:
                # Numbers sort before stray keys
                return (0, int(key))
            # Non-numeric keys sort after the numbers
            except (TypeError, ValueError):
                # Keep them stable as text
                return (1, str(key))

        # Values in key order
        values = [data[key] for key in sorted(data, key=sort_key)]
    # A JSON list is used as-is
    else:
        # Already a sequence
        values = data
    # Drop empty and unsafe entries
    return [coda for coda in (_coda_from_entry(entry) for entry in values) if coda]


# Define escaping a display name so the bold prefix stays intact
def escape_display_name(display_name: str) -> str:
    """
    Escapes Discord markdown in a display name.

    @param {str} display_name - The member's display name.
    @returns {str} The name with backslash, star, underscore, and backtick escaped.
    """
    # Escape the characters that would close the bold name or start other markdown
    return (
        display_name.replace("\\", "\\\\")
        .replace("*", r"\*")
        .replace("_", r"\_")
        .replace("`", r"\`")
    )


# Define the public leave line
def format_leave_message(display_name: str, coda: str = "") -> str:
    """
    Builds the public leave line: emoji, bold name, then the static coda.

    @param {str} display_name - The member's display name.
    @param {str} coda - Optional coda. Empty means the prefix only.
    @returns {str} The line to send in a channel.
    """
    # Bold the escaped name
    bold_name = f"**{escape_display_name(display_name)}**"
    # Fixed prefix
    prefix = f"{LEAVE_PREFIX_EMOJI} {bold_name} has left the server."
    # Trim the coda
    stripped = coda.strip()
    # Append it only when there is one
    if stripped:
        # Prefix, space, coda
        return f"{prefix} {stripped}"
    # Prefix alone, with no trailing space
    return prefix


# Define the professional log line
def format_leave_log_message(display_name: str, user_id: int | str) -> str:
    """
    Builds the professional log line. No emoji and no coda.

    @param {str} display_name - The member's display name.
    @param {int|str} user_id - The member's Discord ID.
    @returns {str} For example "Bob (7) left the server."
    """
    # Name, id, fixed verb
    return f"{display_name} ({user_id}) left the server."


# Define the no-repeat coda deck
class LeaveMessageDeck:
    """
    Shuffle-bag of templates: each line is used once before any repeat.
    """

    # Define the constructor
    def __init__(self, templates: list[str]) -> None:
        """
        Remembers the template pool. The bag starts empty and refills on draw.

        @param {list<str>} templates - Codas to draw from.
        """
        # Source list, copied so callers can keep their own list
        self._source = list(templates)
        # Unused codas for the current pass
        self._bag: list[str] = []
        # Last coda drawn, so a refill does not repeat it immediately
        self._last: str | None = None

    # Define drawing the next coda
    def draw(self) -> str | None:
        """
        Returns the next unused template, reshuffling after the bag is empty.

        @returns {str|None} A coda, or None when the pool is empty.
        """
        # Nothing to draw
        if not self._source:
            # Empty pool
            return None
        # Refill after every coda has been used
        if not self._bag:
            # Shuffle a fresh bag
            self._refill()
        # Take from the end (shuffle already randomised the order)
        template = self._bag.pop()
        # Remember it so the next refill can avoid an immediate repeat
        self._last = template
        # The coda
        return template

    # Define refilling the bag
    def _refill(self) -> None:
        """
        Copies and shuffles the source. Swaps the end when it matches the last draw.

        @returns {None} Returns nothing.
        """
        # Fresh copy
        self._bag = list(self._source)
        # Random order
        random.shuffle(self._bag)
        # Avoid drawing the same coda twice in a row when there is a choice
        if (
            self._last is not None
            and len(self._bag) > 1
            and self._bag[-1] == self._last
        ):
            # Swap the end with the front
            self._bag[0], self._bag[-1] = self._bag[-1], self._bag[0]


# Define wrapping the next coda in the public prefix
def pick_leave_message(display_name: str, deck: LeaveMessageDeck) -> str:
    """
    Draws the next coda and wraps it in the public leave prefix.

    @param {str} display_name - The member's display name.
    @param {LeaveMessageDeck} deck - The deck to draw from.
    @returns {str} The public line.
    """
    # Empty deck still produces the prefix
    coda = deck.draw() or ""
    # Build the line
    return format_leave_message(display_name, coda)


# Define the leave cog
class LeaveCog(commands.Cog):
    """
    Announces member leaves from a static template pool.
    """

    # Define the constructor
    def __init__(
        self, bot: commands.Bot, messages_path: str | Path = MESSAGES_PATH
    ) -> None:
        """
        Reads leave settings from config and loads the coda file.

        @param {commands.Bot} bot - The bot instance.
        @param {str|Path} messages_path - Override for tests. Default is messages.json.
        """
        # Store the bot
        self.bot = bot
        # Config may be missing on a bare test double
        config = getattr(bot, "config", None)
        # Professional log channel
        self.log_channel_id = int(
            getattr(config, "leave_log_channel_id", DEFAULT_LEAVE_LOG_CHANNEL_ID)
        )
        # Fun lines are off unless the config says true
        self.public_announcements = bool(
            getattr(config, "leave_public_announcements", False)
        )
        # Last text channel each person spoke in, keyed by (guild id, user id)
        self._last_channel_ids: dict[tuple[int, int], int] = {}
        # Load codas, but keep the bot up if the file is missing or broken
        try:
            # Read the file
            templates = load_leave_messages(messages_path)
        # A bad file means no fun lines, not a crashed bot
        except (OSError, json.JSONDecodeError) as exc:
            # Log the path and the error
            logger.error(
                "Failed to load leave messages from %s: %s", messages_path, exc
            )
            # Empty pool
            templates = []
        # Install the deck
        self.use_templates(templates)

    # Define replacing the pool
    def use_templates(self, templates: list[str]) -> None:
        """
        Replaces the template pool and resets the no-repeat deck.

        @param {list<str>} templates - The new codas.
        @returns {None} Returns nothing.
        """
        # Keep a copy
        self.templates = list(templates)
        # New deck
        self.deck = LeaveMessageDeck(self.templates)

    # Define remembering a channel
    def remember_last_channel(
        self, guild_id: int, user_id: int, channel_id: int
    ) -> None:
        """
        Remembers the last text channel a member spoke in.

        @param {int} guild_id - The server ID.
        @param {int} user_id - The member ID.
        @param {int} channel_id - The channel ID.
        @returns {None} Returns nothing.
        """
        # One slot per member per server
        self._last_channel_ids[(guild_id, user_id)] = channel_id

    # Define taking that channel back
    def pop_last_channel(self, guild: discord.Guild, user_id: int):
        """
        Returns the last text channel for this member, or None if they never spoke.

        @param {discord.Guild} guild - The server they left.
        @param {int} user_id - The member ID.
        @returns {discord.abc.GuildChannel|None} The channel, if it still exists.
        """
        # Forget the slot as we read it
        channel_id = self._last_channel_ids.pop((guild.id, user_id), None)
        # They never spoke
        if channel_id is None:
            # No public channel
            return None
        # The channel may have been deleted
        return guild.get_channel(channel_id)

    # Define finding the log channel
    def resolve_log_channel(self, guild: discord.Guild):
        """
        Returns the professional logs channel, or None if it is missing.

        @param {discord.Guild} guild - The server.
        @returns {discord.abc.GuildChannel|None} The log channel.
        """
        # Lookup by the configured id
        return guild.get_channel(self.log_channel_id)

    # Define posting the fun line
    async def announce_leave(self, member: discord.Member, channel) -> bool:
        """
        Posts a random leave template. Returns True if the message was sent.

        @param {discord.Member} member - The member who left.
        @param {discord.abc.Messageable|None} channel - Their last text channel.
        @returns {bool} True when Discord accepted the message.
        """
        # No channel to post in
        if channel is None:
            # Say why
            logger.warning("Leave announcement skipped: no last-message channel")
            # Not sent
            return False
        # Send, and do not raise to the listener
        try:
            # Fun line
            await channel.send(pick_leave_message(member.display_name, self.deck))
            # Sent
            return True
        # Missing permission or a Discord error
        except (discord.Forbidden, discord.HTTPException) as exc:
            # Log it
            logger.error("Failed to send leave announcement: %s", exc)
            # Not sent
            return False

    # Define posting the professional line
    async def log_leave(self, member: discord.Member) -> None:
        """
        Posts a professional leave line to the log channel. Must not raise.

        @param {discord.Member} member - The member who left.
        @returns {None} Returns nothing.
        """
        # Find #logs
        channel = self.resolve_log_channel(member.guild)
        # Missing channel
        if channel is None:
            # Say which id failed
            logger.warning(
                "Leave log skipped: channel %s not found", self.log_channel_id
            )
            # Nothing to send
            return
        # Send, and do not raise to the listener
        try:
            # Professional line
            await channel.send(format_leave_log_message(member.display_name, member.id))
        # Missing permission or a Discord error
        except (discord.Forbidden, discord.HTTPException) as exc:
            # Log it
            logger.error("Failed to send leave log: %s", exc)

    # Listen for messages so we know the last channel
    @commands.Cog.listener()
    # Define on_message
    async def on_message(self, message: discord.Message) -> None:
        """
        Tracks the last guild text channel each human spoke in.

        @param {discord.Message} message - The incoming message.
        @returns {None} Returns nothing.
        """
        # Bots and DMs do not get a leave channel
        if message.author.bot or message.guild is None:
            # Ignore
            return
        # Some partial channels have no id
        channel_id = getattr(message.channel, "id", None)
        # Nothing to remember
        if channel_id is None:
            # Ignore
            return
        # Remember it
        self.remember_last_channel(message.guild.id, message.author.id, channel_id)

    # Listen for leaves, kicks, and bans
    @commands.Cog.listener()
    # Define on_member_remove
    async def on_member_remove(self, member: discord.Member) -> None:
        """
        Posts a leave announcement for humans who leave, are kicked, or are banned.

        @param {discord.Member} member - The member who left.
        @returns {None} Returns nothing.
        """
        # Do not announce bot accounts
        if member.bot:
            # Ignore
            return
        # Last channel they spoke in, if any
        fun_channel = self.pop_last_channel(member.guild, member.id)
        # Fun lines are optional and only go where they last spoke
        if fun_channel is not None and self.public_announcements:
            # Post the coda
            await self.announce_leave(member, fun_channel)
        # The professional line is always attempted
        await self.log_leave(member)

    # Staff preview
    @app_commands.command(
        name="simulate-leave",
        description="Dry-run a leave announcement for a member (does not remove them)",
    )
    # Servers only
    @app_commands.guild_only()
    # Discord UI hint
    @app_commands.default_permissions(moderate_members=True)
    # Parameter help
    @app_commands.describe(user="The member to announce as leaving (defaults to you)")
    # Define the command
    async def simulate_leave(
        self,
        interaction: discord.Interaction,
        user: discord.Member | None = None,
    ) -> None:
        """
        Posts a random leave template without anyone leaving.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {discord.Member|None} user - The member to preview. Defaults to the caller.
        @returns {None} Returns nothing.
        """
        # Staff only, same rule as /warn
        if not isinstance(
            interaction.user, discord.Member
        ) or not is_moderator_or_above(interaction.user):
            # Tell them, and do not raise if Discord rejects the reply
            try:
                # Ephemeral denial
                await interaction.response.send_message(
                    "❌ Only moderators and above can use `/simulate-leave`.",
                    ephemeral=True,
                )
            # Missing permission or a Discord error
            except (discord.Forbidden, discord.HTTPException) as exc:
                # Log it
                logger.error("Failed to send leave announcement: %s", exc)
            # Stop
            return
        # Default to the caller
        target = user or interaction.user
        # Draw a line
        message = pick_leave_message(target.display_name, self.deck)
        # Send it where the command was used
        try:
            # Public preview
            await interaction.response.send_message(message)
        # Missing permission or a Discord error
        except (discord.Forbidden, discord.HTTPException) as exc:
            # Log it
            logger.error("Failed to send leave announcement: %s", exc)


# Define setup(), which discord.py calls when the cog is loaded
async def setup(bot: commands.Bot) -> None:
    """
    Adds the cog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Register it
    await bot.add_cog(LeaveCog(bot))
