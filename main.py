#!/usr/bin/env python3
"""
cocobot - entry point of the bot

WHAT THIS FILE DOES:
  Loads the .env file, reads the configuration, sets up logging,
  creates the bot and runs it with DISCORD_TOKEN.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Create a .env file (copy .env.example) and set DISCORD_TOKEN and DISCORD_GUILD_ID.
  - CAN:  Start the bot with `python3 main.py`, `cocobot`, `make run` or Docker.
  - CAN:  Leave this file unchanged; add features as cogs in bot/cogs/ instead.

AVAILABLE VARIABLES / EXPORTS:
  main()  - starts the bot; also the `cocobot` command after `pip install -e .`

EXAMPLE:
  cp .env.example .env   # fill in the [REQUIRED] values
  python3 main.py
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

# Grab the logging module so we can report startup errors nicely
import logging

# Grab sys so we can exit the program with an error code if something goes wrong
import sys

# Grab discord.py so we can recognise login and intents errors
import discord

# Grab load_dotenv so the values from the .env file get loaded
from dotenv import load_dotenv

# Grab the bot class from the internal core
from core.client import CocoBot

# Grab the Config class that reads and checks all .env values
from core.config import Config

# Grab the function that sets up logging for the console and the log file
from core.logger import setup_logger


# Define a small helper that prints a clean error message with hints
def fail(problem: str, hints: list[str]) -> None:
    """
    Prints a human-readable error with hints on where to look, then exits with code 1.

    @param {str} problem - What went wrong, in one sentence.
    @param {list<str>} hints - Suggestions on where to look or how to fix it.
    @returns {None} Never returns; exits the program with code 1.
    """
    # Print what happened
    print(f"\n[cocobot] ERROR: {problem}", file=sys.stderr)
    # Print a heading for the hints
    print("What to check:", file=sys.stderr)
    # Go through all hints
    for hint in hints:
        # Print each hint as a bullet point
        print(f"  - {hint}", file=sys.stderr)
    # Exit the program with error code 1
    sys.exit(1)


# Define the main function that boots up the whole bot
def main() -> None:
    """
    Loads the configuration, sets up logging and starts the bot.

    @returns {None} Returns nothing; runs until the bot is stopped.
    """
    # Load the environment variables from the .env file (if there is one)
    load_dotenv()

    # Get a logger for this file
    logger = logging.getLogger("cocobot")

    # Try to load the configuration and catch missing or invalid values
    try:
        # Read all settings from the environment variables
        config: Config = Config.from_env()
    # React if a required value is missing or invalid
    except ValueError as error:
        # Show the configuration problem with hints
        fail(
            str(error),
            [
                "Open your .env file (copy it from .env.example if it doesn't exist).",
                "Fix the variable named in the error message above.",
            ],
        )

    # Set up logging with the configured log level (also turns on secret redaction)
    # noinspection unbound-local-variable
    setup_logger(config.log_level)

    # Try to build and start the bot
    try:
        # Build the bot with the loaded configuration
        bot = CocoBot(config)
        # Run the bot; log_handler=None leaves our own logging untouched
        bot.run(config.discord_token, log_handler=None)
    # Catch the case where Discord rejects the token
    except discord.LoginFailure:
        # Explain that the token is invalid and where to get a new one
        fail(
            "Invalid DISCORD_TOKEN.",
            [
                "Check DISCORD_TOKEN in your .env file (no quotes, no spaces).",
                "Regenerate the token in the Discord Developer Portal: https://discord.com/developers/applications -> your app -> Bot -> Reset Token.",
            ],
        )
    # Catch the case where privileged intents are not enabled
    except discord.PrivilegedIntentsRequired:
        # Explain where to enable the intents
        fail(
            "Discord requires privileged intents that are not enabled.",
            [
                "Open the Discord Developer Portal -> your app -> Bot -> Privileged Gateway Intents.",
                "Enable the intents your bot uses, or remove them from core/client.py.",
            ],
        )
    # Catch configuration problems found while building the bot (e.g. missing LLM key)
    except ValueError as error:
        # Show the problem, which already names the .env variable to fix
        fail(
            str(error),
            [
                "Open your .env file and fix the variable named above.",
                "Leave LLM_PROVIDER empty to run without an LLM.",
            ],
        )
    # Catch a missing optional package (e.g. google-genai or openai for the chosen LLM)
    except ImportError as error:
        # Explain how to install it
        fail(
            str(error),
            [
                "Install the dependencies again: pip install -r requirements.txt (or pip install -e .)."
            ],
        )
    # Catch startup problems with clear messages, e.g. the database can't be opened or schema.sql is invalid
    except RuntimeError as error:
        # Show the message, which already says where to look
        fail(
            str(error),
            [
                "Fix the problem described above, then start the bot again.",
                "See logs/bot.log for details.",
            ],
        )
    # Catch problems like no internet connection or blocked ports
    except OSError as error:
        # Explain that the connection to Discord failed
        fail(
            f"Could not connect to Discord: {error}",
            [
                "Check your internet connection, firewall or proxy.",
                "Check https://discordstatus.com for Discord outages.",
                "See logs/bot.log for details.",
            ],
        )
    # Let Ctrl+C and sys.exit() pass through normally
    except (KeyboardInterrupt, SystemExit):
        # Re-raise so the program stops the normal way
        raise
    # Catch anything else that goes wrong at startup
    except (
        discord.DiscordException,
        TypeError,
        AttributeError,
        LookupError,
        KeyError,
    ) as error:
        # Write the full traceback to the log file
        logger.exception("The bot could not be started")
        # Explain where to look
        fail(
            f"The bot could not be started: {error}",
            [
                "Look at the traceback in logs/bot.log.",
                "If you changed core/ or bot/, check the file named in the traceback.",
                "Docs: https://docs.yanawa.io/cocostarter",
            ],
        )


# Check whether this file was started directly (and not imported)
if __name__ == "__main__":
    # Call the main function
    main()
