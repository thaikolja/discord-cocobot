#!/usr/bin/env python3
"""
bot.cogs.events - message listeners and presence from cocobot v3.9.0

WHAT THIS FILE DOES:
  - on_ready: sets the status "Playing Waiting for a coconut to fall" and logs the guilds.
  - #visa channel: the first time a user writes "visa" there, posts a silent reminder to mention
    their nationality (remembered in the visa_reminders table).
  - Bare @cocobot mention: posts the green "🥥 Cocobot at your service!" info card (once, debounced 2 s).
  - Message containing the word "tate": posts the Bottom G GIF (3-minute cooldown per user).
  - Message containing "@Nal" or mentioning nal_9345: posts the Nal tribute image.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Enable the "Message Content Intent" in the Discord Developer Portal.
  - CAN:  Change the GIF/image URLs or the activity text in the constants below.
  - CAN:  Add more listeners here or in a new cog.

AVAILABLE VARIABLES / EXPORTS:
  EventsCog(bot)                           - the cog
  is_bare_bot_mention(content, mentions, bot_user_id) -> bool
  ACTIVITY_TEXT, TATE_GIF_URL, NAL_IMAGE_URL
  setup(bot)                               - registers the cog

EXAMPLE:
  In Discord, type: @cocobot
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

# Get a logger
import logging

# Grab regular expressions for the "tate" word match
import re

# Grab monotonic time for the info card debounce
import time

# Grab datetime helpers
from datetime import datetime, timedelta

# Grab discord
import discord

# Grab commands
from discord.ext import commands

# Grab visa reminder queries
from bot.db.visa import has_been_reminded_about_visa, mark_user_as_reminded_about_visa

# Grab the version shown in the info card
from core.config import COCOBOT_VERSION

# Stretch short panels to Discord's full embed width
from core.embeds import use_full_width

# Logger instance
logger = logging.getLogger("cocobot.cogs.events")

# Maximum number of mention message IDs remembered for the info card
_INFO_CARD_SEEN_MAX = 256

# Status text shown under the bot's name
ACTIVITY_TEXT = "Waiting for a coconut to fall"

# GIF posted when a message contains the word "tate"
TATE_GIF_URL = "https://c.tenor.com/fyrqnSBR4gcAAAAd/tenor.gif"

# Image posted when a message mentions @Nal
NAL_IMAGE_URL = "https://smmallcdn.net/kolja/1749743431468/nal.avif"


# Define the bare mention check
def is_bare_bot_mention(content: str, mentions, bot_user_id: int) -> bool:
    """
    Returns True when the message is only a mention of this bot (no other text).

    @param {str} content - The message content.
    @param {list} mentions - The mentioned users.
    @param {int} bot_user_id - The bot's user ID.
    @returns {bool} True if the message is just the bot mention.
    """
    # The bot must be mentioned
    if not any(getattr(mention, "id", None) == bot_user_id for mention in mentions):
        # Not a mention of us
        return False
    # Work on a stripped copy
    text = content.strip()
    # Remove every mention from the text
    for mention in mentions:
        # ID of this mention
        mention_id = getattr(mention, "id", None)
        # Skip unknown
        if mention_id is None:
            # Next
            continue
        # Remove both mention spellings
        text = text.replace(f"<@{mention_id}>", "").replace(f"<@!{mention_id}>", "")
    # Bare if nothing is left
    return text.strip() == ""


# Define the events cog
class EventsCog(commands.Cog):
    """
    Message and ready listeners ported from cocobot v3.9.0's bot.py.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Sets up state for the tate cooldown, visa reminders and info card debounce.

        @param {commands.Bot} bot - The bot instance.
        """
        # Store the bot
        self.bot = bot
        # Per-user time of the last tate GIF
        self.tate_cooldowns: dict[int, datetime] = {}
        # In-memory fallback of reminded users if the database fails
        self.reminded_users: set[int] = set()
        # Message IDs that already produced an info card
        self._info_card_message_ids: set[int] = set()
        # Last info card time per (channel, author)
        self._info_card_last_at: dict[tuple[int, int], float] = {}

    # Define the info card claim
    def _claim_info_card(self, message) -> bool:
        """
        Returns True once per mention so the info card cannot send twice.

        @param {discord.Message} message - The mention message.
        @returns {bool} True if the card may be sent.
        """
        # Message ID
        message_id = getattr(message, "id", None)
        # Already handled
        if message_id in self._info_card_message_ids:
            # Don't send again
            return False
        # Channel ID
        channel_id = getattr(getattr(message, "channel", None), "id", 0) or 0
        # Author ID
        author_id = getattr(getattr(message, "author", None), "id", 0) or 0
        # Current monotonic time
        now = time.monotonic()
        # Last card for this channel and author
        last = self._info_card_last_at.get((channel_id, author_id))
        # Debounce within 2 seconds
        if last is not None and now - last < 2.0:
            # Too soon
            return False
        # Remember the message ID
        if message_id is not None:
            # Add it
            self._info_card_message_ids.add(message_id)
            # Trim the set if it grows too big
            if len(self._info_card_message_ids) > _INFO_CARD_SEEN_MAX:
                # Keep the newest half
                self._info_card_message_ids = set(
                    list(self._info_card_message_ids)[-_INFO_CARD_SEEN_MAX // 2 :]
                )
        # Remember the time
        self._info_card_last_at[(channel_id, author_id)] = now
        # Allowed
        return True

    # Listen for ready
    @commands.Cog.listener()
    # Define on_ready
    async def on_ready(self) -> None:
        """
        Sets the activity "Waiting for a coconut to fall" and logs the connected guilds.

        @returns {None} Returns nothing.
        """
        # Set the bot's activity status
        await self.bot.change_presence(activity=discord.Game(name=ACTIVITY_TEXT))

        # Log each server the bot is in. Drop the tagline after " - " so a long name stays one short line.
        for guild in self.bot.guilds:
            # Use the name before the tagline
            short_name = guild.name.split(" - ", 1)[0].strip() or guild.name
            # Log the server
            logger.info("Connected to the %s server!", short_name)

    # Listen for messages
    @commands.Cog.listener()
    # Define on_message
    async def on_message(self, message: discord.Message) -> None:
        """
        Handles the visa reminder, the @cocobot info card, the "tate" GIF and the @Nal tribute.

        @param {discord.Message} message - The incoming message.
        @returns {None} Returns nothing.
        """
        # Ignore our own messages
        if message.author == self.bot.user:
            # Stop
            return

        # Visa channel nationality reminder, only once per user
        if (
            getattr(message.channel, "name", None) == "visa"
            and "visa" in message.content.lower()
        ):
            # Default: not reminded
            user_already_reminded = False
            # Try the database
            try:
                # Check
                user_already_reminded = await has_been_reminded_about_visa(
                    self.bot.db, str(message.author.id)
                )
            # Database error: fall back to memory
            except RuntimeError as e:
                # Log
                logger.error(f"Database error checking visa reminder: {e}")
                # In-memory check
                user_already_reminded = message.author.id in self.reminded_users

            # Not reminded yet
            if not user_already_reminded:
                # Send the reminder silently
                await message.channel.send(
                    f"🥥 **Friendly reminder to {message.author.mention}**: Don't forget "
                    f"to **mention your nationality** when asking questions in this "
                    f"channel. Visa rules can vary "
                    "significantly based on your nationality.",
                    silent=True,
                )
                # Mark in the database
                try:
                    # Mark
                    await mark_user_as_reminded_about_visa(
                        self.bot.db, str(message.author.id)
                    )
                # Database error
                except RuntimeError as e:
                    # Log
                    logger.error(f"Database error marking user as reminded: {e}")

                # Always add to in-memory set
                self.reminded_users.add(message.author.id)
                # Prevent further processing for this message
                return

        # One info card per bare mention message
        if (
            not message.author.bot
            and self.bot.user is not None
            and is_bare_bot_mention(message.content, message.mentions, self.bot.user.id)
            and self._claim_info_card(message)
        ):
            # Create embed for Cocobot info
            embed = discord.Embed(
                timestamp=datetime.now(),
                title="🥥 Cocobot at your service!",
                description=f"Hi, I'm **@cocobot** `v{COCOBOT_VERSION}`, the *actual* "
                f"useful brother of our dearest August Engelhardt. Type "
                f"slash commands to see what I can do for you. I "
                f"promise on the holy coconut, I'm here to help. "
                f"Cocovores are invited to [contribute](https://gitlab.com/thailand-discord/bots/cocobot) to my code.",
                color=discord.Color.green(),
            )
            # Add bot avatar as thumbnail if available
            if self.bot.user.display_avatar:
                # Set it
                embed.set_thumbnail(url=self.bot.user.display_avatar.url)
            # No width spacer here. It renders as a blank row above the footer.
            embed.set_footer(text="© Coconut wisdom since 1875")
            # Send the embed
            await message.channel.send(embed=embed)
            # Stop
            return

        # Regular expression pattern to detect the word 'tate'
        tate_pattern = r"(?<!\w)tate(?!\w)"

        # Search for 'tate' in message content
        if re.search(tate_pattern, message.content, re.IGNORECASE):
            # Get current time
            now = datetime.now()

            # Get message author
            user = message.author

            # Check if user is in cooldown dictionary
            if user.id in self.tate_cooldowns:
                # Get last used timestamp
                last_used = self.tate_cooldowns[user.id]

                # Calculate time since last use
                time_since = now - last_used

                # Check if cooldown period has not passed
                if time_since < timedelta(minutes=3):
                    # Inform user about cooldown
                    await message.channel.send(
                        f"🥥 Sorry, {user.mention}, the Bottom G is tired from all "
                        f"the Bottom G'ing and needs a 3-minute break."
                    )

                    # Stop
                    return

            # Update last used timestamp
            self.tate_cooldowns[user.id] = now

            # Create embed for 'tate' GIF
            embed = discord.Embed()
            # Set the GIF
            embed.set_image(url=TATE_GIF_URL)
            # A short image would otherwise shrink the panel
            use_full_width(embed)

            # Send the embed
            await message.channel.send(embed=embed)
        # Check for tribute to @Nal
        elif "@Nal" in message.content or any(
            getattr(mention, "name", None) == "nal_9345" for mention in message.mentions
        ):
            # Create embed for Nal tribute
            embed = discord.Embed()
            # Set the image
            embed.set_image(url=NAL_IMAGE_URL)
            # A short image would otherwise shrink the panel
            use_full_width(embed)
            # Send the embed
            await message.channel.send(embed=embed)


# Define the setup function
async def setup(bot: commands.Bot) -> None:
    """
    Adds the EventsCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(EventsCog(bot))
