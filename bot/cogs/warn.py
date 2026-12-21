#!/usr/bin/env python3
"""
bot.cogs.warn - /warn and /unwarn: three-strike warning system

WHAT THIS FILE DOES:
  Adds /warn <user> [reason] and /unwarn <user> [all] for moderators (guild only,
  default permission: moderate members). Warnings are stored in SQLite (warning_entries).
  The warned member gets a DM and the channel gets an embed; the 3rd warning kicks the member.
  If WARNED_ROLE_ID is set, the warned role is added on warning and removed on unwarn/kick.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Give the bot the "Kick Members" permission (and "Manage Roles" if you use WARNED_ROLE_ID).
  - CAN:  Set WARNED_ROLE_ID in .env to mark warned members with a role.
  - CAN:  Change MAX_WARNINGS or DEFAULT_REASON below.

AVAILABLE VARIABLES / EXPORTS:
  WarnCog(bot)            - the cog
  WarnCog.warn_command    - /warn
  WarnCog.unwarn_command  - /unwarn
  MISSING_USER_MESSAGE    - "❌ You must specify a user."
  setup(bot)              - registers the cog

EXAMPLE:
  In Discord, type: /warn user: @someone reason: spam
  In Discord, type: /unwarn user: @someone all: True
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

# Grab warning queries
from bot.db.warnings import (
    clear_active_warnings,
    clear_all_warnings,
    create_warning_entry,
    get_active_warnings,
)

# Grab permission and text helpers
from bot.utils.permissions import escape_markdown, is_moderator_or_above, sanitize_text

# Stretch short panels to Discord's full embed width
from core.embeds import use_full_width

# Get a logger
logger = logging.getLogger(__name__)

# Message when the required user option is missing
MISSING_USER_MESSAGE = "❌ You must specify a user."


# Define the warn cog
class WarnCog(commands.Cog):
    """
    Slash commands for warning members and kicking them on the third warning.
    """

    # Strike three is the door
    MAX_WARNINGS = 3

    # Default reason if the mod is too busy to type
    DEFAULT_REASON = "Probably not read the #rules ¯\\_(ツ)_/¯"

    # Footer
    FOOTER_TEXT = "© Coconut wisdom since 1875"

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot and the warned role ID.

        @param {commands.Bot} bot - The bot instance.
        """
        # Store the bot
        self.bot = bot

        # 0 means "role not configured"
        self.warned_role_id = bot.config.warned_role_id

    # Define the moderator check
    @staticmethod
    def _is_moderator(member: discord.Member) -> bool:
        """
        Returns whether the member has moderator-or-higher privileges.

        @param {discord.Member} member - The member.
        @returns {bool} True if moderator or above.
        """
        # Use the shared check
        return is_moderator_or_above(member)

    # Define target validation
    def _validate_target(
        self,
        interaction: discord.Interaction,
        moderator: discord.Member,
        target: discord.Member,
    ) -> str | None:
        """
        Validates moderator and bot hierarchy for the warning target.

        @param {discord.Interaction} interaction - The interaction.
        @param {discord.Member} moderator - The member issuing the warning.
        @param {discord.Member} target - The member to warn.
        @returns {str|None} An error message, or None if the target is valid.
        """
        # Don't warn other bots
        if target.bot:
            # Original copy
            return "❌ Bots cannot be warned."

        # No self-warn
        if target.id == moderator.id:
            # Original copy
            return "❌ You cannot warn yourself."

        # DMs have no guild hierarchy
        if interaction.guild is None:
            # Original copy
            return "❌ This command can only be used in a server."

        # Owner can't be warned
        if target.id == interaction.guild.owner_id:
            # Original copy
            return "❌ The server owner cannot be warned."

        # Staff can't be warned
        if self._is_moderator(target):
            # Original copy
            return "❌ Moderators and above cannot be warned."

        # Role positions; missing top_role -> 0
        moderator_role_position = getattr(moderator.top_role, "position", 0)

        # Same for the target
        target_role_position = getattr(target.top_role, "position", 0)

        # Owner can warn down; everyone else must outrank the target
        if (
            moderator.id != interaction.guild.owner_id
            and target_role_position >= moderator_role_position
        ):
            # Original copy
            return "❌ You can only warn members below your highest role."

        # Need the bot member to check kick perms
        bot_member = interaction.guild.me or interaction.guild.get_member(
            self.bot.user.id
        )

        # Cache miss on ourselves: fail closed
        if bot_member is None:
            # Original copy
            return "❌ I could not verify my server permissions."

        # Kick is required for strike three
        if not bot_member.guild_permissions.kick_members:
            # Original copy
            return "❌ I need the **Kick Members** permission for the warning system."

        # Bot must sit above the target
        bot_role_position = getattr(bot_member.top_role, "position", 0)

        # Target too high
        if target_role_position >= bot_role_position:
            # Original copy
            return "❌ I cannot moderate or kick that member because their top role is too high."

        # All checks passed
        return None

    # Define ordinal formatting
    @staticmethod
    def _format_ordinal(number: int) -> str:
        """
        Returns a human-friendly ordinal string (1st, 2nd, 3rd, 11th...).

        @param {int} number - The number.
        @returns {str} The ordinal.
        """
        # 11th, 12th, 13th
        if 10 <= number % 100 <= 20:
            # th
            suffix = "th"

        # Everyone else
        else:
            # Lookup
            suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")

        # Glue number and suffix
        return f"{number}{suffix}"

    # Define warned role lookup
    @staticmethod
    def _get_warned_role(guild: discord.Guild, role_id: int) -> discord.Role | None:
        """
        Returns the configured warned role, if available.

        @param {discord.Guild} guild - The server.
        @param {int} role_id - WARNED_ROLE_ID.
        @returns {discord.Role|None} The role or None.
        """
        # 0 or negative: not configured
        if role_id <= 0:
            # None
            return None

        # May still be None if the role was deleted
        return guild.get_role(role_id)

    # Define role manageability check
    @staticmethod
    def _can_manage_role(
        guild: discord.Guild,
        bot_member: discord.Member,
        role: discord.Role | None,
    ) -> bool:
        """
        Checks whether the bot can assign or remove the configured role.

        @param {discord.Guild} guild - The server.
        @param {discord.Member} bot_member - The bot's member object.
        @param {discord.Role|None} role - The warned role.
        @returns {bool} True if the bot's top role is above the warned role.
        """
        # Missing or @everyone: no
        if role is None or role == guild.default_role:
            # Fail closed
            return False

        # Bot top role must be strictly above the warned role
        return getattr(bot_member.top_role, "position", 0) > getattr(
            role, "position", 0
        )

    # Define role sync
    async def _sync_warned_role(
        self,
        guild: discord.Guild,
        member: discord.Member,
        should_have_role: bool,
    ) -> str | None:
        """
        Assigns or removes the warned role and returns a user-facing note on failure.

        @param {discord.Guild} guild - The server.
        @param {discord.Member} member - The member.
        @param {bool} should_have_role - True to add the role, False to remove it.
        @returns {str|None} A warning note, or None on success.
        """
        # Resolve ourselves
        bot_member = guild.me or guild.get_member(self.bot.user.id)

        # Can't check hierarchy without a Member
        if bot_member is None:
            # Log
            logger.warning("Could not resolve bot member for warned role management.")

            # Warning still recorded
            return "⚠️ Warning recorded, but I could not verify my role permissions."

        # Fetch the role
        warned_role = self._get_warned_role(guild, self.warned_role_id)

        # Missing config or deleted role
        if warned_role is None:
            # Log
            logger.warning(
                "WARNED_ROLE_ID is not configured or the warned role is missing."
            )

            # User note
            return "⚠️ Warning recorded, but the configured warned role was not found."

        # Hierarchy fail
        if not self._can_manage_role(guild, bot_member, warned_role):
            # Log
            logger.warning(
                "Warned role %s is above the bot role hierarchy.", warned_role.id
            )

            # User note
            return (
                "⚠️ Warning recorded, but I could not manage the configured warned role."
            )

        # Add or remove as needed
        try:
            # Should have it and doesn't
            if should_have_role and warned_role not in member.roles:
                # Add it
                await member.add_roles(
                    warned_role, reason="Warning system: warned role assigned"
                )

            # Shouldn't have it but does
            elif not should_have_role and warned_role in member.roles:
                # Remove it
                await member.remove_roles(
                    warned_role,
                    reason="Warning system: warned role removed",
                )

        # Missing Manage Roles
        except discord.Forbidden:
            # Log
            logger.warning(
                "Missing permissions while managing warned role for %s.", member
            )

            # User note
            return "⚠️ Warning recorded, but I do not have permission to manage the warned role."

        # Other HTTP errors
        except discord.HTTPException as exc:
            # Log
            logger.error("Discord rejected warned role update for %s: %s", member, exc)

            # User note
            return "⚠️ Warning recorded, but Discord rejected the warned role update."

        # Role in the desired state
        return None

    # Define embed building
    @staticmethod
    def _build_warning_embed(
        member: discord.Member,
        moderator: discord.Member,
        reason: str,
        warning_number: int,
        kicked: bool,
    ) -> discord.Embed:
        """
        Builds the warning card embed for the channel and optional DM.

        @param {discord.Member} member - The warned member.
        @param {discord.Member} moderator - The moderator.
        @param {str} reason - The escaped reason.
        @param {int} warning_number - 1, 2 or 3.
        @param {bool} kicked - True if this warning leads to a kick.
        @returns {discord.Embed} The embed.
        """
        # Strike three: red
        if kicked:
            # Title
            title = "🛑 Warning limit reached"

            # Color
            color = discord.Color.red()

        # Second: orange
        elif warning_number == 2:
            # Title
            title = "⚠️ Final warning"

            # Color
            color = discord.Color.orange()

        # First: gold
        else:
            # Title
            title = "⚠️ Warning issued"

            # Color
            color = discord.Color.gold()

        # Ordinal
        ordinal = WarnCog._format_ordinal(warning_number)

        # Original user-facing copy
        summary = (
            "You've just been warned by a coconut. Isn't that embarrassing? "
            f"Anyway, **this is your {ordinal} warning**. Warning #3 results "
            "in a kick off this server. You can still join again."
        )

        # Card body
        embed = discord.Embed(
            title=title,
            description=summary,
            color=color,
            timestamp=discord.utils.utcnow(),
        )

        # Who got it
        embed.add_field(name="Member", value=member.mention, inline=True)

        # Who issued it
        embed.add_field(name="Moderator", value=moderator.mention, inline=True)

        # Why
        embed.add_field(name="Reason", value=reason, inline=False)

        # Footer
        embed.set_footer(text=WarnCog.FOOTER_TEXT)

        # Thumbnail if they have an avatar
        if member.display_avatar:
            # Set it
            embed.set_thumbnail(url=member.display_avatar.url)

        # Short summary text would otherwise shrink the panel
        return use_full_width(embed)

    # Define DM notification
    @staticmethod
    async def _try_notify_member(member: discord.Member, embed: discord.Embed) -> None:
        """
        Attempts to DM the warned member without failing the command.

        @param {discord.Member} member - The member.
        @param {discord.Embed} embed - The warning card.
        @returns {None} Returns nothing.
        """
        # Try the DM
        try:
            # Same embed as the channel
            await member.send(embed=embed)

        # Closed DMs
        except (discord.Forbidden, discord.HTTPException):
            # Info
            logger.info("Could not DM warning card to %s", member)

    # Define /warn
    @app_commands.command(
        name="warn",
        description="Warn a member. The third warning automatically kicks them.",
    )
    # Servers only
    @app_commands.guild_only()
    # Discord UI hint
    @app_commands.default_permissions(moderate_members=True)
    # Parameter help
    @app_commands.describe(
        user="Required. The member to warn",
        reason="Reason for the warning (optional)",
    )
    # Define the handler
    async def warn_command(
        self,
        interaction: discord.Interaction,
        user: discord.Member | None = None,
        reason: str | None = None,
    ) -> None:
        """
        Warns a member and kicks them automatically on the third warning.

        @param {discord.Interaction} interaction - The interaction.
        @param {discord.Member|None} user - The member to warn.
        @param {str|None} reason - Optional reason.
        @returns {None} Returns nothing.
        """
        # User missing
        if user is None:
            # Ephemeral error
            await interaction.response.send_message(
                MISSING_USER_MESSAGE, ephemeral=True
            )
            # Stop
            return

        # Need a guild and a Member invoker
        if interaction.guild is None or not isinstance(
            interaction.user, discord.Member
        ):
            # Ephemeral
            await interaction.response.send_message(
                "❌ This command can only be used by moderators inside a server.",
                ephemeral=True,
            )

            # Stop
            return

        # Permission check
        if not self._is_moderator(interaction.user):
            # Ephemeral
            await interaction.response.send_message(
                "❌ Only moderators and above can use `/warn`.",
                ephemeral=True,
            )

            # Stop
            return

        # Hierarchy and bot perms
        validation_error = self._validate_target(interaction, interaction.user, user)

        # Any string is a hard stop
        if validation_error:
            # Show the specific error
            await interaction.response.send_message(validation_error, ephemeral=True)

            # Stop
            return

        # Cap length, strip junk
        sanitized_reason = sanitize_text(
            reason or self.DEFAULT_REASON,
            max_length=500,
        )

        # Safe for embeds
        display_reason = escape_markdown(sanitized_reason)

        # String ids for the DB
        guild_id = str(interaction.guild.id)

        # Target id
        user_id = str(user.id)

        # Defer; DB + kick can exceed 3s
        await interaction.response.defer()

        # Active cycle only
        active_warnings = await get_active_warnings(self.bot.db, guild_id, user_id)

        # How many already
        warning_count = len(active_warnings)

        # Already at max: don't insert another row
        if warning_count >= self.MAX_WARNINGS:
            # Treat as strike three
            warning_number = self.MAX_WARNINGS

        # Insert a new warning
        else:
            # Persist
            warning_entry = await create_warning_entry(
                db=self.bot.db,
                guild_id=guild_id,
                user_id=user_id,
                username=user.display_name,
                moderator_id=str(interaction.user.id),
                moderator_name=interaction.user.display_name,
                reason=sanitized_reason or None,
            )

            # Number from the row
            warning_number = warning_entry["warning_number"]

        # Kick if we hit the cap
        should_kick = warning_number >= self.MAX_WARNINGS

        # Build the card
        embed = self._build_warning_embed(
            member=user,
            moderator=interaction.user,
            reason=display_reason,
            warning_number=warning_number,
            kicked=should_kick,
        )

        # DM first; kick would make this harder
        await self._try_notify_member(user, embed)

        # Role on if staying, off if kicking
        role_note = await self._sync_warned_role(
            guild=interaction.guild,
            member=user,
            should_have_role=not should_kick,
        )

        # The door
        if should_kick:
            # Attempt kick
            try:
                # Audit reason
                await user.kick(reason="User has been warned too many times.")

            # Role too low or missing perm
            except discord.Forbidden:
                # Ephemeral followup
                await interaction.followup.send(
                    "❌ I could not kick that member. Please check my role position and permissions.",
                    ephemeral=True,
                )

                # Don't clear warnings if kick failed
                return

            # Other Discord errors
            except discord.HTTPException as exc:
                # Log
                logger.error("Failed to kick warned member %s: %s", user, exc)

                # Ephemeral
                await interaction.followup.send(
                    "❌ Discord rejected the kick request. Please try again.",
                    ephemeral=True,
                )

                # Keep the cycle
                return

            # Kick succeeded: reset active warnings
            await clear_active_warnings(self.bot.db, guild_id, user_id)

        # Role note or None as content
        followup_message = role_note or None

        # Followup with the embed
        await interaction.followup.send(content=followup_message, embed=embed)

    # Define /unwarn
    @app_commands.command(
        name="unwarn",
        description="Remove a member’s active warnings, or wipe the warning database.",
    )
    # Servers only
    @app_commands.guild_only()
    # UI hint
    @app_commands.default_permissions(moderate_members=True)
    # Parameter help
    @app_commands.describe(
        user="Required. The member whose warnings should be removed",
        clear_all="If true, delete every warning in the database (all members)",
    )
    # Show the option as "all"
    @app_commands.rename(clear_all="all")
    # Define the handler
    async def unwarn_command(
        self,
        interaction: discord.Interaction,
        user: discord.Member | None = None,
        clear_all: bool = False,
    ) -> None:
        """
        Removes one member's active warnings, or every warning row if all=True.

        @param {discord.Interaction} interaction - The interaction.
        @param {discord.Member|None} user - The member.
        @param {bool} clear_all - If True, delete every warning.
        @returns {None} Returns nothing.
        """
        # User missing
        if user is None:
            # Ephemeral
            await interaction.response.send_message(
                MISSING_USER_MESSAGE, ephemeral=True
            )
            # Stop
            return

        # Guild check
        if interaction.guild is None or not isinstance(
            interaction.user, discord.Member
        ):
            # Ephemeral
            await interaction.response.send_message(
                "❌ This command can only be used by moderators inside a server.",
                ephemeral=True,
            )
            # Stop
            return

        # Permission check
        if not self._is_moderator(interaction.user):
            # Ephemeral
            await interaction.response.send_message(
                "❌ Only moderators and above can use `/unwarn`.",
                ephemeral=True,
            )
            # Stop
            return

        # Wipe everything
        if clear_all:
            # Delete all rows
            deleted_count = await clear_all_warnings(self.bot.db)
            # Remove the warned role from the given user
            role_note = await self._sync_warned_role(
                guild=interaction.guild,
                member=user,
                should_have_role=False,
            )
            # Reply
            await interaction.response.send_message(
                f"✅ Cleared {deleted_count} warning(s) from the database."
                + (f" {role_note}" if role_note else ""),
                ephemeral=True,
            )
            # Stop
            return

        # IDs
        guild_id = str(interaction.guild.id)
        # User id
        user_id = str(user.id)

        # Active warnings
        active_warnings = await get_active_warnings(self.bot.db, guild_id, user_id)
        # Count
        cleared_count = len(active_warnings)
        # Nothing to remove
        if cleared_count == 0:
            # Inform
            await interaction.response.send_message(
                f"ℹ️ {user.mention} has no active warnings to remove.",
                ephemeral=True,
            )
            # Stop
            return
        # Archive them
        await clear_active_warnings(self.bot.db, guild_id, user_id)

        # Remove the warned role
        role_note = await self._sync_warned_role(
            guild=interaction.guild,
            member=user,
            should_have_role=False,
        )
        # Reply
        await interaction.response.send_message(
            f"✅ Removed {cleared_count} active warning(s) for {user.mention}."
            + (f" {role_note}" if role_note else ""),
            ephemeral=True,
        )


# Define the setup function
async def setup(bot: commands.Bot) -> None:
    """
    Adds the WarnCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(WarnCog(bot))
