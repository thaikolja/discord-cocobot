#!/usr/bin/env python3
"""
core.client - the bot class CocoBot

WHAT THIS FILE DOES:
  Connects everything: config, SQLite (bot.db), REST client (bot.api), LLM (bot.llm).
  Loads every cog in bot/cogs/ automatically, syncs slash commands to the server
  from DISCORD_GUILD_ID, and handles slash command errors with friendly embeds.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. main.py creates CocoBot(config) and runs it.
  - CAN:  Change intents in __init__ if your bot needs message content or members.
          (cocobot enables members + message content, needed by the message and leave listeners.)
  - CAN:  Add global event handlers here (e.g. on_member_join), or better as cogs in bot/cogs/.
  - CAN:  Adjust the error messages in on_app_command_error.

AVAILABLE VARIABLES / EXPORTS:
  CocoBot(config)          - the bot
  bot.config, bot.db, bot.cache (Redis when REDIS_URL is set, otherwise SQLite), bot.api, bot.llm (or None)
  await bot.load_cogs()    - loads bot/cogs/*.py (skips files starting with _)
  bot.setup_hook()         - DB connect, cog loading, guild command sync
  bot.on_ready()
  bot.on_app_command_error(interaction, error)
  bot.close()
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

# Grab asyncio to schedule a clean shutdown when SIGTERM arrives (e.g. docker stop, systemctl stop)
import asyncio

# Grab the logging module to record bot events
import logging

# Grab signal to listen for SIGTERM
import signal

# Grab Path to find the cogs folder
from pathlib import Path

# Grab discord.py
import discord

# Grab app_commands for the slash command error types
from discord import app_commands

# Grab the commands extension of discord.py for the bot class
from discord.ext import commands

# Grab the REST API client
from core.api import APIClient

# Grab the TTL cache. Redis when REDIS_URL is set, otherwise SQLite.
from core.cache import TTLCache

# Grab the Config class
from core.config import Config

# Grab the SQLite wrapper
from core.database import Database

# Grab the factory that picks the LLM provider
from core.llm import get_llm

# Get the central logger of the bot
logger = logging.getLogger("cocobot.client")

# Printed once when every cog loaded, commands synced, and the configured server is connected
SUCCESS_BANNER = """

███████╗██╗   ██╗ ██████╗ ██████╗███████╗███████╗███████╗
██╔════╝██║   ██║██╔════╝██╔════╝██╔════╝██╔════╝██╔════╝
███████╗██║   ██║██║     ██║     █████╗  ███████╗███████╗
╚════██║██║   ██║██║     ██║     ██╔══╝  ╚════██║╚════██║
███████║╚██████╔╝╚██████╗╚██████╗███████╗███████║███████║
╚══════╝ ╚═════╝  ╚═════╝ ╚═════╝╚══════╝╚══════╝╚══════╝

        cocobot is online. Every cog loaded.
"""

# Remember the project's root folder (one level above core/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Remember the folder where the bot's cogs live
COGS_DIR = PROJECT_ROOT / "bot" / "cogs"

# The exact permission error text cocobot v3.9.0 sent (ephemeral)
PERMISSION_DENIED_MESSAGE = "❌ You don't have permission to use this command."

# The exact generic error text cocobot v3.9.0 sent (ephemeral)
GENERIC_ERROR_MESSAGE = (
    "🥥 Oops, something's cracked, and it's **not** the coconut! The "
    "developers have been notified. Just kidding, nobody cares."
)


# Define a command prefix function that never returns a prefix
def no_prefix(_bot: commands.Bot, _message: discord.Message) -> list[str]:
    """
    Slash-only bot: never treats a text message as a prefix command.

    @param {commands.Bot} _bot - The bot (unused).
    @param {discord.Message} _message - The message (unused).
    @returns {list<str>} Always an empty list, so no prefix command is ever parsed.
    """
    # Return no prefixes at all
    return []


# Define the bot class that inherits from commands.Bot
class CocoBot(commands.Bot):
    """
    The central bot.

    Makes these available everywhere:
        bot.config  - the settings
        bot.db      - the SQLite database
        bot.api     - the REST API client
        bot.cache   - the TTL cache (Redis when config.redis_url is set)
        bot.llm     - the LLM (or None if none is configured)
    """

    # Define the constructor
    def __init__(self, config: Config) -> None:
        """
        Creates the bot and attaches the config, database, API client, LLM and error handler.

        @param {Config} config - The loaded configuration.
        @raises {ValueError} If LLM_PROVIDER is unknown or its required settings are missing.
        """
        # Get Discord's default intents
        intents = discord.Intents.default()
        # Enable member events (needed for leave announcements)
        intents.members = True
        # Enable reading message content (needed for the visa reminder, tate and @Nal listeners)
        intents.message_content = True
        # Call the constructor of commands.Bot; cocobot is slash-only, so no prefix is ever parsed and there is no !help
        super().__init__(command_prefix=no_prefix, help_command=None, intents=intents)
        # Store the configuration
        self.config = config
        # Create the database (it gets connected in setup_hook)
        self.db = Database(config.database_path)
        # Redis when REDIS_URL is set. Otherwise the SQLite table cache_entries.
        self.cache = TTLCache(
            self.db, enabled=config.cache_enabled, redis_url=config.redis_url
        )
        # Create the REST API client with the configured timeout
        self.api = APIClient(timeout=config.api_timeout)
        # Create the LLM, or get None if none is configured
        self.llm = get_llm(config)
        # Hook our global error handler into the slash command tree
        self.tree.on_error = self.on_app_command_error
        # Startup stays quiet about the big banner until every step succeeds
        self._cog_load_failed = False
        self._commands_synced = False
        self._success_banner_shown = False

    # Define the method that loads all cogs from bot/cogs/
    async def load_cogs(self) -> None:
        """
        Automatically loads every .py file in bot/cogs/ (except files starting with "_").

        A cog that fails to load is logged with ❌ in front of the logger name; the other cogs still load.

        @returns {None} Returns nothing.
        """
        # Check whether the cogs folder exists at all
        if not COGS_DIR.is_dir():
            # This startup cannot be called a success
            self._cog_load_failed = True
            # Warn, but keep running; the bot just has no commands
            logger.warning(
                "Cogs folder %s does not exist. Create bot/cogs/ and put your cogs there.",
                COGS_DIR,
            )
            # Nothing to load
            return
        # Go through all Python files in the cogs folder in sorted order
        for path in sorted(COGS_DIR.glob("*.py")):
            # Skip files that start with an underscore (e.g. __init__.py)
            if path.name.startswith("_"):
                # Jump to the next file
                continue
            # Build the module name, e.g. "bot.cogs.weather"
            extension = f"bot.cogs.{path.stem}"
            # Try to load the cog
            try:
                # Load the cog into the bot
                await self.load_extension(extension)
                # Log the short cog name. ✅ is added in front of the logger name.
                logger.info("%s", path.stem)
            # Catch loading errors so one broken cog doesn't stop everything
            except commands.ExtensionError as error:
                # Remember the failure so the success banner stays off
                self._cog_load_failed = True
                # ❌ is added in front of the logger name
                logger.error("%s %s", path.stem, str(error).splitlines()[0])

    # Override setup_hook, which discord.py calls before connecting
    async def setup_hook(self) -> None:
        """
        Called by discord.py on startup: connects the database,
        loads all cogs and syncs the slash commands to the server right away.

        @returns {None} Returns nothing.
        @raises {RuntimeError} If the database cannot be opened or schema.sql is invalid.
        """
        # Connect the SQLite database and apply the schema
        await self.db.connect()
        # Load all cogs from bot/cogs/
        await self.load_cogs()
        # Remove expired cache rows so the cache table doesn't grow forever
        await self.cache.purge_expired()

        # Build an object for the server from the .env
        guild = discord.Object(id=self.config.discord_guild_id)
        # Copy all global slash commands to this server
        self.tree.copy_global_to(guild=guild)
        # Try to sync the commands on the server
        try:
            # Sync only on this server, so the commands show up immediately
            synced = await self.tree.sync(guild=guild)
            # Commands reached Discord, so this part of startup succeeded
            self._commands_synced = True
            # Log how many commands were synced
            logger.info("Loaded %d slash command(s)", len(synced))
        # Catch the case where the bot has no access to that server
        except discord.Forbidden as error:
            # Log a hint about inviting the bot with the right scopes
            logger.error(
                "Could not sync slash commands to guild %d: %s. Is the bot invited to this server with the 'bot' and 'applications.commands' scopes? Check DISCORD_GUILD_ID in .env.",
                guild.id,
                error,
            )
        # Catch the case where the server ID doesn't exist
        except discord.NotFound as error:
            # Log a hint about the guild ID
            logger.error(
                "Could not sync slash commands: guild %d was not found (%s). Check DISCORD_GUILD_ID in .env (right-click the server -> Copy Server ID).",
                guild.id,
                error,
            )
        # Catch other HTTP errors
        except discord.HTTPException as error:
            # Log the error
            logger.error(
                "Could not sync slash commands to guild %d: %s. Check DISCORD_GUILD_ID in .env and the command definitions in bot/cogs/.",
                guild.id,
                error,
            )
        # Catch temporary network problems
        except OSError as error:
            # Log the error; the bot keeps running and commands may sync on the next restart
            logger.error(
                "Could not sync slash commands to guild %d because of a network problem: %s. Check your internet connection and restart the bot.",
                guild.id,
                error,
            )

        # Listen for SIGTERM so "docker stop" and "systemctl stop" shut the bot down cleanly
        self._install_sigterm_handler()

    # Define the method that installs the SIGTERM handler
    def _install_sigterm_handler(self) -> None:
        """
        Makes SIGTERM (sent by Docker and systemd when stopping) close the bot cleanly.

        @returns {None} Returns nothing.
        """
        # Get the running event loop
        loop = asyncio.get_running_loop()
        # Try to register the handler (not supported on every platform, e.g. Windows)
        try:
            # When SIGTERM arrives, close the bot in the background
            loop.add_signal_handler(
                signal.SIGTERM,
                lambda: asyncio.create_task(self._shutdown_from_signal()),
            )
        # Catch platforms where signal handlers on the loop aren't available
        except (NotImplementedError, RuntimeError):
            # Log that we fall back to the default behaviour
            logger.debug("SIGTERM handler not supported on this platform.")

    # Define what happens when SIGTERM arrives
    async def _shutdown_from_signal(self) -> None:
        """
        Closes the bot after SIGTERM so the database and HTTP client are closed cleanly.

        @returns {None} Returns nothing.
        """
        # Log that a stop was requested
        logger.info("Received SIGTERM, shutting down.")
        # Close everything through our resilient close()
        await self.close()

    # Override on_ready, which is called once the bot is online
    async def on_ready(self) -> None:
        """
        Called as soon as the bot is connected to Discord.

        @returns {None} Returns nothing.
        """
        # on_ready can run again after a reconnect, so never let a logging problem crash the bot
        try:
            # Log that the bot is online
            logger.info("Bot is online as %s", self.user)
            # Log how many servers the bot is connected to
            logger.info("Connected to %d guild(s).", len(self.guilds))
            # Check whether the configured server is one of them
            on_guild = self.get_guild(self.config.discord_guild_id) is not None
            if not on_guild:
                # Warn that slash commands may not show up
                logger.warning(
                    "The bot is not on the server with ID %d. Check DISCORD_GUILD_ID in .env, or invite the bot to that server.",
                    self.config.discord_guild_id,
                )
            # One banner, and only when cogs, command sync, and the server all succeeded
            elif (
                self._commands_synced
                and not self._cog_load_failed
                and not self._success_banner_shown
            ):
                # Do not print it again after a reconnect
                self._success_banner_shown = True
                # The whole block is one INFO record, so the console paints it gray
                logger.info("%s", SUCCESS_BANNER)
        # Catch anything unexpected in this status output
        except (
            discord.DiscordException,
            OSError,
            RuntimeError,
            TypeError,
            AttributeError,
        ) as error:
            # Log it and keep the bot running
            logger.warning("Could not log ready status: %s", error)

    # Define the global error handler for all slash commands
    async def on_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        """
        Handles errors from slash commands: logs them and replies with a clean ephemeral embed
        instead of Discord's "The application did not respond".

        @param {discord.Interaction} interaction - The slash command interaction that failed.
        @param {app_commands.AppCommandError} error - The error that was raised.
        @returns {None} Returns nothing.
        """
        # Find out which command failed (or "?" if unknown)
        command_name = (
            interaction.command.qualified_name if interaction.command else "?"
        )

        # Permission and check failures get the v3.9.0 permission text
        if isinstance(error, app_commands.CheckFailure):
            # Log the denied command
            logger.warning(
                "Permission denied for /%s by %s: %s",
                command_name,
                interaction.user,
                error,
            )
            # Use the permission message
            message = PERMISSION_DENIED_MESSAGE
        # Everything else gets the v3.9.0 generic coconut error text
        else:
            # Log the full traceback so the bug can be found later
            logger.error(
                "Error in app command /%s. Look at the traceback below and check the cog in bot/cogs/ that defines this command.",
                command_name,
                exc_info=error,
            )
            # Use the generic message
            message = GENERIC_ERROR_MESSAGE

        # Try to send the message to the user, visible only to them
        try:
            # Check whether we already replied to this interaction
            if interaction.response.is_done():
                # Send the error as a follow-up message
                await interaction.followup.send(message, ephemeral=True)
            # Otherwise we can still use the normal response
            else:
                # Send the error as the first response
                await interaction.response.send_message(message, ephemeral=True)
        # Catch the case where even sending the error message fails
        except (
            discord.HTTPException,
            discord.InteractionResponded,
            discord.NotFound,
        ) as send_error:
            # Log that the error message couldn't be delivered
            logger.warning("Could not send error message to Discord: %s", send_error)

    # Override close so everything gets closed cleanly on shutdown
    async def close(self) -> None:
        """
        Closes the API client and the database, then the Discord connection.
        If one step fails, the others still run and the error is logged.

        @returns {None} Returns nothing.
        """
        # Try to close the REST API client
        try:
            # Close the REST API client
            await self.api.close()
        # Catch errors while closing the API client
        except (OSError, RuntimeError) as error:
            # Log them and continue with the other cleanup steps
            logger.warning("Error while closing the API client: %s", error)
        # Try to close Redis. SQLite has nothing to close here.
        try:
            # Close the cache client
            await self.cache.close()
        # Catch errors while closing Redis
        except (OSError, RuntimeError) as error:
            # Log them and continue
            logger.warning("Error while closing the cache: %s", error)
        # Try to close the database
        try:
            # Close the database
            await self.db.close()
        # Catch errors while closing the database
        except (OSError, RuntimeError) as error:
            # Log them and continue
            logger.warning("Error while closing the database: %s", error)
        # Try to close the Discord connection
        try:
            # Call the normal shutdown of discord.py
            await super().close()
        # Catch errors while closing Discord
        except (discord.DiscordException, OSError, RuntimeError) as error:
            # Log them; there is nothing left to clean up
            logger.warning("Error while closing the Discord connection: %s", error)
