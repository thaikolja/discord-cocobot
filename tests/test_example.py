#!/usr/bin/env python3
"""
tests.test_example - example unit tests

WHAT THIS FILE DOES:
  Tests load_prompt(), get_llm() without a provider, the SQLite database, the embeds,
  secret masking in Config.__repr__ and the actionable configuration error messages.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. Run with `python3 -m unittest discover -s tests -v` or `make test`.
  - CAN:  Add your own tests here or in new files named test_*.py in tests/.

AVAILABLE VARIABLES / EXPORTS:
  HelperTests, EmbedTests, ConfigTests  - synchronous tests
  DatabaseTests                         - async database tests
  make_config(database_path)            - helper that builds a test Config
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

# Quiet discord.py 2.7.1 on Python 3.15. Pytest installs the same filters again in conftest.py.
import silence_discord

silence_discord.silence_discord_py_deprecations()

# Grab sys to add the project folder to the search path
# Grab os to temporarily change environment variables in config tests
import os
import sys

# Grab tempfile to create a temporary database for the tests
import tempfile

# Grab unittest, Python's built-in test framework
import unittest

# Grab Path to work with file paths cleanly
from pathlib import Path

# Grab mock to set environment variables only for the duration of a test
from unittest import mock

# Grab discord to compare embed colors
import discord

# Remember the project's root folder (one level above tests/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Add the project folder to the search path so core and bot can be imported
sys.path.insert(0, str(PROJECT_ROOT))

# Grab the package to check the version
# Grab httpx to fake HTTP responses
import httpx

import core

# Grab the example queries
from bot.db.example_queries import count_greetings, save_greeting

# Grab the example helper function
from bot.utils.example_helpers import load_prompt

# Grab the REST API client and its User-Agent
from core.api import USER_AGENT, APIClient

# Grab the bot class
from core.client import CocoBot

# Grab the Config class
from core.config import Config

# Grab the database wrapper
from core.database import Database

# Grab the embed helpers
from core.embeds import (
    FULL_WIDTH_LINE,
    error_embed,
    info_embed,
    success_embed,
    warning_embed,
)

# Grab the LLM factory
from core.llm import get_llm


# Define a helper that builds a Config without an LLM
def make_config(database_path: Path, llm_provider: str = "") -> Config:
    """
    Builds a Config for tests, without any real credentials.

    @param {Path} database_path - Path to the test database.
    @param {str} llm_provider - LLM provider to set ("" = none).
    @returns {Config} A Config with the given LLM provider.
    """
    # Return a Config with test values
    return Config(
        # Set a fake token
        discord_token="test-token",
        # Set a fake server ID
        discord_guild_id=123,
        # Set the log level
        log_level="INFO",
        # Set the database path
        database_path=database_path,
        # Set the LLM provider
        llm_provider=llm_provider,
        # Leave the Google key empty
        google_api_key="",
        # Set the Google model
        google_model="gemini-2.5-flash",
        # Leave the DeepSeek key empty
        deepseek_api_key="",
        # Set the DeepSeek model
        deepseek_model="deepseek-chat",
        # Leave the custom URL empty
        custom_llm_base_url="",
        # Leave the custom key empty
        custom_llm_api_key="",
        # Leave the custom model empty
        custom_llm_model="",
        # Set the API timeout
        api_timeout=15.0,
    )


# Define tests for the helper functions
class HelperTests(unittest.TestCase):
    """
    Tests for load_prompt() and get_llm().
    """

    # Define a test for load_prompt()
    def test_load_prompt(self) -> None:
        """
        Checks that the example prompt is loaded, is not empty and contains no guide lines.

        @returns {None} Returns nothing.
        """
        # Load the example prompt
        prompt = load_prompt("_example.txt")
        # Check that the prompt contains text
        self.assertTrue(len(prompt) > 0)
        # Check that no guide comment lines ended up in the prompt
        self.assertFalse(
            any(line.lstrip().startswith("#") for line in prompt.splitlines())
        )

    # Define a test for a missing prompt file
    def test_load_prompt_missing(self) -> None:
        """
        Checks that a missing prompt file raises a FileNotFoundError that names the folder.

        @returns {None} Returns nothing.
        """
        # Expect a FileNotFoundError mentioning bot/prompts
        with self.assertRaisesRegex(FileNotFoundError, "bot/prompts"):
            # Try to load a file that doesn't exist
            load_prompt("does-not-exist.txt")

    # Define a test for get_llm() without a provider
    def test_get_llm_disabled(self) -> None:
        """
        Checks that get_llm() returns None when LLM_PROVIDER is empty.

        @returns {None} Returns nothing.
        """
        # Build a Config without an LLM
        config = make_config(PROJECT_ROOT / "data" / "test.db")
        # Check that no LLM is created
        self.assertIsNone(get_llm(config))

    # Define a test for missing LLM keys
    def test_get_llm_missing_key_message(self) -> None:
        """
        Checks that a missing LLM key raises a ValueError naming the exact .env variable.

        @returns {None} Returns nothing.
        """
        # Check Google without a key
        with self.assertRaisesRegex(ValueError, "GOOGLE_API_KEY"):
            # Try to create the Google LLM
            get_llm(make_config(PROJECT_ROOT / "data" / "test.db", "google"))
        # Check DeepSeek without a key
        with self.assertRaisesRegex(ValueError, "DEEPSEEK_API_KEY"):
            # Try to create the DeepSeek LLM
            get_llm(make_config(PROJECT_ROOT / "data" / "test.db", "deepseek"))
        # Check an unknown provider name
        with self.assertRaisesRegex(ValueError, "Unknown LLM_PROVIDER"):
            # Try to create an LLM with a typo in the provider
            get_llm(make_config(PROJECT_ROOT / "data" / "test.db", "googel"))


# Define tests for the configuration
class ConfigTests(unittest.TestCase):
    """
    Tests for Config: secret masking and actionable error messages.
    """

    # Define a test for secret masking
    def test_repr_masks_secrets(self) -> None:
        """
        Checks that printing a Config never shows tokens or API keys.

        @returns {None} Returns nothing.
        """
        # Build a Config with a fake token
        config = make_config(PROJECT_ROOT / "data" / "test.db")
        # Put fake secrets into the config
        config.google_api_key = "google-secret-123"
        # Turn the config into text
        text = repr(config)
        # Check that the token is hidden
        self.assertNotIn("test-token", text)
        # Check that the API key is hidden
        self.assertNotIn("google-secret-123", text)
        # Check that secrets are shown as stars
        self.assertIn("discord_token='***'", text)

    # Define a test for a missing token
    def test_missing_token_message(self) -> None:
        """
        Checks that a missing DISCORD_TOKEN gives an error pointing to .env and the Developer Portal.

        @returns {None} Returns nothing.
        """
        # Use an environment without DISCORD_TOKEN and expect an error that names the portal
        with (
            mock.patch.dict(os.environ, {"DISCORD_GUILD_ID": "123"}, clear=True),
            self.assertRaisesRegex(ValueError, "DISCORD_TOKEN.*discord.com/developers"),
        ):
            # Try to load the config
            Config.from_env()

    # Define a test for the placeholder token
    def test_placeholder_token_message(self) -> None:
        """
        Checks that the placeholder token from .env.example is treated as missing.

        @returns {None} Returns nothing.
        """
        # Use an environment where the token is still the placeholder
        with (
            mock.patch.dict(
                os.environ,
                {"DISCORD_TOKEN": "your-bot-token", "DISCORD_GUILD_ID": "123"},
                clear=True,
            ),
            self.assertRaisesRegex(ValueError, "DISCORD_TOKEN"),
        ):
            # Try to load the config
            Config.from_env()

    # Define a test for a bad guild ID
    def test_invalid_guild_id_message(self) -> None:
        """
        Checks that a non-numeric or missing DISCORD_GUILD_ID gives an error pointing to .env.

        @returns {None} Returns nothing.
        """
        # Use an environment with a guild ID that is not a number
        with (
            mock.patch.dict(
                os.environ,
                {"DISCORD_TOKEN": "abc", "DISCORD_GUILD_ID": "my-server"},
                clear=True,
            ),
            self.assertRaisesRegex(ValueError, r"DISCORD_GUILD_ID.*\.env"),
        ):
            # Try to load the config
            Config.from_env()
        # Use an environment without a guild ID
        with (
            mock.patch.dict(os.environ, {"DISCORD_TOKEN": "abc"}, clear=True),
            self.assertRaisesRegex(ValueError, "DISCORD_GUILD_ID.*Copy Server ID"),
        ):
            # Try to load the config
            Config.from_env()

    # Define a test for valid values
    def test_valid_config(self) -> None:
        """
        Checks that valid required values load, with defaults for optional ones.

        @returns {None} Returns nothing.
        """
        # Use an environment with only the required values
        with mock.patch.dict(
            os.environ, {"DISCORD_TOKEN": "abc", "DISCORD_GUILD_ID": "456"}, clear=True
        ):
            # Load the config
            config = Config.from_env()
        # Check the guild ID
        self.assertEqual(config.discord_guild_id, 456)
        # Check the default log level
        self.assertEqual(config.log_level, "INFO")
        # Check that no LLM is configured by default
        self.assertEqual(config.llm_provider, "")


# Define tests for the log secret redaction
class LoggerTests(unittest.TestCase):
    """
    Tests for SecretRedactionFilter.
    """

    # Define a test for redaction
    def test_secret_is_redacted(self) -> None:
        """
        Checks that a configured secret is replaced with *** in log messages.

        @returns {None} Returns nothing.
        """
        # Grab the filter class
        from core.logger import SecretRedactionFilter

        # Pretend a token is configured
        with mock.patch.dict(os.environ, {"DISCORD_TOKEN": "supersecrettoken"}):
            # Create a log record that accidentally contains the token
            record = logging_record("token is supersecrettoken!")
            # Run the filter
            SecretRedactionFilter().filter(record)
        # Check that the secret is gone
        self.assertNotIn("supersecrettoken", record.getMessage())
        # Check that it was replaced by stars
        self.assertIn("***", record.getMessage())

    # Define a test for the console color
    def test_info_line_is_gray(self) -> None:
        """
        Checks that an INFO line is gray end to end, and an error line is not.

        @returns {None} Returns nothing.
        """
        # Grab the console formatter
        # Import logging for the level constants
        import logging

        from core.logger import LOG_FORMAT, InfoGrayFormatter

        # Build the console formatter
        formatter = InfoGrayFormatter(LOG_FORMAT)
        # Build an INFO record like the summarize startup line
        info = logging.LogRecord(
            "cocobot.cogs.summarize",
            logging.INFO,
            __file__,
            1,
            "Summarize: gemini-3.5-flash-lite ✅",
            None,
            None,
        )
        # Format it
        text = formatter.format(info)
        # The whole line is gray, then the color resets
        self.assertTrue(text.startswith("\033[90m"))
        self.assertTrue(text.endswith("\033[0m"))
        # ✅ sits in front of the logger name, not at the end of the message
        self.assertIn(
            "| ✅ cocobot.cogs.summarize | Summarize: gemini-3.5-flash-lite", text
        )
        # Build an error record
        error = logging.LogRecord(
            "cocobot.client", logging.ERROR, __file__, 1, "weather boom", None, None
        )
        # Format it
        error_text = formatter.format(error)
        # Errors stay uncolored so they are not lost in the gray
        self.assertNotIn("\033[", error_text)
        # ❌ sits in the same place as ✅
        self.assertIn("| ❌ cocobot.client | weather boom", error_text)

    # Define a test for the per-run file name
    def test_run_log_name_has_date_time_and_hash(self) -> None:
        """
        Checks that a run file is the date, the time, and 6 hex characters.

        @returns {None} Returns nothing.
        """
        # Grab the name helper and a fixed clock time
        from datetime import datetime

        from core.logger import run_log_name

        # Build a name from a known moment
        name = run_log_name(datetime(2026, 12, 3, 15, 4, 5))
        # Date, time, underscore, 6 hex characters, then .log
        self.assertRegex(name, r"^2026-12-03_15-04-05_[0-9a-f]{6}\.log$")
        # A second call gets its own hash
        self.assertNotEqual(name, run_log_name(datetime(2026, 12, 3, 15, 4, 5)))

    # Define a test for the plain run-file line
    def test_run_line_is_sterile_and_detailed(self) -> None:
        """
        Checks that a run-file line has no color or marks, and names the source.

        @returns {None} Returns nothing.
        """
        # Grab logging and the run-file formatter
        import logging

        from core.logger import RUN_LOG_FORMAT, SterileFormatter

        # Build the formatter the run file uses
        formatter = SterileFormatter(RUN_LOG_FORMAT)
        # Build an INFO record. The message still has a trailing mark, as older lines did.
        info = logging.LogRecord(
            "cocobot.cogs.summarize",
            logging.INFO,
            __file__,
            12,
            "Summarize: gemini-3.5-flash-lite ✅",
            None,
            None,
            func="cog_load",
        )
        # Format it
        text = formatter.format(info)
        # No color and no marks
        self.assertNotIn("\033[", text)
        self.assertNotIn("✅", text)
        self.assertNotIn("❌", text)
        # More than the console line: process, source file, and function
        self.assertIn("pid=", text)
        self.assertIn("test_example.py:12", text)
        self.assertIn("cog_load", text)
        self.assertIn("Summarize: gemini-3.5-flash-lite", text)
        # The success art becomes one sentence
        banner = logging.LogRecord(
            "cocobot.client",
            logging.INFO,
            __file__,
            1,
            "cocobot is online. Every cog loaded.",
            None,
            None,
        )
        # Format the banner
        banner_text = formatter.format(banner)
        # The block fact is still there, as a sentence
        self.assertIn(
            "Startup complete. Every cog loaded. Slash commands synced. Configured guild is connected.",
            banner_text,
        )
        self.assertNotIn("██████", banner_text)

    # Define a test that a setup call creates the run file
    def test_setup_writes_one_run_file(self) -> None:
        """
        Checks that setup_logger creates one run file with a header and a plain line.

        @returns {None} Returns nothing.
        """
        # Grab tempfile, pathlib, and logging
        import logging
        import tempfile
        from pathlib import Path

        from core.logger import setup_logger

        # Use a throwaway folder so the test does not write the project logs
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch("core.logger.LOG_DIR", Path(tmp)),
        ):
            # Start from a logger with no handlers
            bot_logger = logging.getLogger("cocobot")
            # Close anything a previous test left open
            for handler in list(bot_logger.handlers):
                # Close the stream, then detach it
                handler.close()
                bot_logger.removeHandler(handler)
            try:
                # Pretend a token is configured and then log it
                with mock.patch.dict(os.environ, {"DISCORD_TOKEN": "supersecrettoken"}):
                    # Configure console, bot.log, and the run file
                    ready = setup_logger("INFO")
                    # INFO stays on the console and out of logs/
                    ready.info("startup note")
                    # Warnings are written, and secrets in them are redacted
                    ready.warning("token is supersecrettoken")
                    # Push the line to disk
                    for handler in ready.handlers:
                        handler.flush()
                # Find the run file. bot.log is the rotating log and is separate.
                run_files = [
                    path for path in Path(tmp).glob("*.log") if path.name != "bot.log"
                ]
                # Exactly one file for this setup
                self.assertEqual(len(run_files), 1)
                # The name is the date, the time, and 6 hex characters
                self.assertRegex(
                    run_files[0].name,
                    r"^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}_[0-9a-f]{6}\.log$",
                )
                # Read it
                text = run_files[0].read_text(encoding="utf-8")
                # Header facts the console line does not show
                self.assertIn("started_at:", text)
                self.assertIn("pid:", text)
                self.assertIn("python:", text)
                self.assertIn("platform:", text)
                self.assertIn("minimum_level: WARNING", text)
                # INFO never reaches the run file or the rotating log
                self.assertNotIn("startup note", text)
                bot_log = Path(tmp) / "bot.log"
                self.assertNotIn("startup note", bot_log.read_text(encoding="utf-8"))
                # The secret is gone, and so are marks and color
                self.assertNotIn("supersecrettoken", text)
                self.assertIn("***", text)
                self.assertNotIn("✅", text)
                self.assertNotIn("❌", text)
                self.assertNotIn("\033[", text)
                # The line names this test
                self.assertIn("test_setup_writes_one_run_file", text)
            finally:
                # Close the files before the temp folder is removed
                for handler in list(bot_logger.handlers):
                    handler.close()
                    bot_logger.removeHandler(handler)


# Define a tiny helper that builds a log record
def logging_record(message: str) -> logging.LogRecord:
    """
    Creates a simple INFO log record with the given message.

    @param {str} message - The log message.
    @returns {logging.LogRecord} The new record.
    """
    # Import logging here so the helper is self-contained
    import logging

    # Build and return the record
    return logging.LogRecord("test", logging.INFO, __file__, 1, message, None, None)


# Grab logging so the type hint above resolves at runtime if evaluated
import logging


# Define tests for the embed helpers
class EmbedTests(unittest.TestCase):
    """
    Tests for core.embeds.
    """

    # Define a test for the embed colors
    def test_embed_colors(self) -> None:
        """
        Checks that each embed helper uses its own color.

        @returns {None} Returns nothing.
        """
        # Check the info embed is blurple
        self.assertEqual(info_embed("Info").color, discord.Color.blurple())
        # Check the success embed is green
        self.assertEqual(success_embed("Success").color, discord.Color.green())
        # Check the warning embed is gold
        self.assertEqual(warning_embed("Warning").color, discord.Color.gold())
        # Check the error embed is red
        self.assertEqual(error_embed().color, discord.Color.red())

    # Define a test for title, description and timestamp
    def test_embed_content(self) -> None:
        """
        Checks title, description, default error title and that a timestamp is set.

        @returns {None} Returns nothing.
        """
        # Build a success embed with a title and description
        embed = success_embed("Hello!", "Nice to see you.")
        # Check the title
        self.assertEqual(embed.title, "Hello!")
        # The real text stays, then a wide spacer so Discord opens the full panel
        self.assertTrue(embed.description.startswith("Nice to see you.\n"))
        self.assertIn(FULL_WIDTH_LINE, embed.description)
        # Check that a timestamp was set
        self.assertIsNotNone(embed.timestamp)
        # Check the default title of the error embed
        self.assertEqual(error_embed().title, "Something went wrong")
        # A title-only panel still carries the spacer
        self.assertEqual(info_embed("Only title").description, FULL_WIDTH_LINE)


# Define tests for the database
class DatabaseTests(unittest.IsolatedAsyncioTestCase):
    """
    Tests for the SQLite database using a temporary file.
    """

    # Define the test for saving and counting
    async def test_save_and_count_greetings(self) -> None:
        """
        Checks that the schema is loaded and greetings can be saved and counted.

        @returns {None} Returns nothing.
        """
        # Create a temporary folder that gets deleted automatically afterwards
        with tempfile.TemporaryDirectory() as tmp:
            # Create the database inside the temporary folder
            db = Database(Path(tmp) / "test.db")
            # Connect the database and load the schema
            await db.connect()
            # Check that there are no greetings at first
            self.assertEqual(await count_greetings(db), 0)
            # Save one greeting
            await save_greeting(db, 42, "kolja")
            # Check that there is now exactly one greeting
            self.assertEqual(await count_greetings(db), 1)
            # Close the database again
            await db.close()

    # Define a test for SQL errors
    async def test_sql_error_message(self) -> None:
        """
        Checks that a failing query raises a RuntimeError that shows the statement.

        @returns {None} Returns nothing.
        """
        # Create a temporary folder that gets deleted automatically afterwards
        with tempfile.TemporaryDirectory() as tmp:
            # Create and connect the database
            db = Database(Path(tmp) / "test.db")
            # Open it
            await db.connect()
            # Expect a clear error mentioning the missing table
            with self.assertRaisesRegex(RuntimeError, "no_such_table"):
                # Query a table that doesn't exist
                await db.fetchone("SELECT * FROM no_such_table")
            # Close the database
            await db.close()


# Define tests for the version numbers
class VersionTests(unittest.TestCase):
    """
    Tests that the version is 4.0.0 everywhere.
    """

    # Define a test for core.__version__
    def test_version(self) -> None:
        """
        Checks core.__version__, the API User-Agent and pyproject.toml all say 4.0.0.

        @returns {None} Returns nothing.
        """
        # Check the package version
        self.assertEqual(core.__version__, "4.0.0")
        # Check the User-Agent
        self.assertEqual(USER_AGENT, "cocobot/4.0.0")
        # Read pyproject.toml
        pyproject = (PROJECT_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        # Check the project version
        self.assertIn('version = "4.0.0"', pyproject)


# Define tests for the production hardening of the database
class DatabaseHardeningTests(unittest.IsolatedAsyncioTestCase):
    """
    Tests for SQLite pragmas, idempotent close and schema error recovery.
    """

    # Define a test for the pragmas
    async def test_pragmas(self) -> None:
        """
        Checks WAL mode, foreign keys, busy timeout and synchronous mode.

        @returns {None} Returns nothing.
        """
        # Create a temporary folder that gets deleted automatically afterwards
        with tempfile.TemporaryDirectory() as tmp:
            # Create and open the database
            db = Database(Path(tmp) / "test.db")
            # Connect
            await db.connect()
            # Check WAL mode
            self.assertEqual((await db.fetchone("PRAGMA journal_mode"))[0], "wal")
            # Check foreign keys are on
            self.assertEqual((await db.fetchone("PRAGMA foreign_keys"))[0], 1)
            # Check the busy timeout is 5 seconds
            self.assertEqual((await db.fetchone("PRAGMA busy_timeout"))[0], 5000)
            # Check synchronous mode is NORMAL (1)
            self.assertEqual((await db.fetchone("PRAGMA synchronous"))[0], 1)
            # Close the database
            await db.close()

    # Define a test for closing twice
    async def test_close_is_idempotent(self) -> None:
        """
        Checks that closing a database twice, or before connecting, does not raise.

        @returns {None} Returns nothing.
        """
        # Create a temporary folder that gets deleted automatically afterwards
        with tempfile.TemporaryDirectory() as tmp:
            # Create the database without connecting
            db = Database(Path(tmp) / "test.db")
            # Close before connecting
            await db.close()
            # Connect
            await db.connect()
            # Close once
            await db.close()
            # Close again
            await db.close()
            # Check the connection is gone
            self.assertIsNone(db.connection)

    # Define a test for a broken schema
    async def test_bad_schema_closes_connection(self) -> None:
        """
        Checks that a broken schema.sql raises a clear RuntimeError and leaves no open connection.

        @returns {None} Returns nothing.
        """
        # Grab the database module to point it at a temporary schema
        import core.database as database_module

        # Create a temporary folder that gets deleted automatically afterwards
        with tempfile.TemporaryDirectory() as tmp:
            # Write a broken schema
            bad_schema = Path(tmp) / "schema.sql"
            # Save invalid SQL
            bad_schema.write_text("CREATE TABLE broken (", encoding="utf-8")
            # Remember the real schema path
            original = database_module.SCHEMA_PATH
            # Point the module at the broken schema
            database_module.SCHEMA_PATH = bad_schema
            # Always restore the real schema path
            try:
                # Create the database
                db = Database(Path(tmp) / "test.db")
                # Expect a clear error naming schema.sql
                with self.assertRaisesRegex(RuntimeError, "schema.sql"):
                    # Try to connect
                    await db.connect()
                # Check the broken connection was discarded
                self.assertIsNone(db.connection)
            # Restore the real schema path
            finally:
                # Put the original path back
                database_module.SCHEMA_PATH = original


# Define tests for the REST API client
class APIClientTests(unittest.IsolatedAsyncioTestCase):
    """
    Tests for User-Agent, broken JSON, URL redaction and idempotent close.
    """

    # Define a helper that plugs fake responses into a client
    def make_client(self, handler) -> APIClient:
        """
        Creates an APIClient whose HTTP requests are answered by the given handler.

        @param {Callable} handler - Function that receives a request and returns an httpx.Response.
        @returns {APIClient} The client with a fake transport.
        """
        # Create the client
        api = APIClient()
        # Replace its transport with a fake one
        api.client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), headers={"User-Agent": USER_AGENT}
        )
        # Return the client
        return api

    # Define a test for the User-Agent header
    async def test_user_agent(self) -> None:
        """
        Checks that requests send the cocobot User-Agent.

        @returns {None} Returns nothing.
        """
        # Remember the User-Agent the fake server saw
        seen = {}

        # Define the fake server
        def handler(request: httpx.Request) -> httpx.Response:
            """
            Records the User-Agent and returns JSON.

            @param {httpx.Request} request - The outgoing request.
            @returns {httpx.Response} A JSON response.
            """
            # Store the header
            seen["ua"] = request.headers.get("user-agent")
            # Answer with JSON
            return httpx.Response(200, json={"ok": True})

        # Create the client
        api = self.make_client(handler)
        # Make a request
        data = await api.get("https://example.com/api")
        # Check the response
        self.assertEqual(data, {"ok": True})
        # Check the User-Agent
        self.assertEqual(seen["ua"], "cocobot/4.0.0")
        # Close the client
        await api.close()

    # Define a test for broken JSON
    async def test_broken_json_raises(self) -> None:
        """
        Checks that a response labelled JSON with an invalid body raises RuntimeError.

        @returns {None} Returns nothing.
        """

        # Define the fake server that returns broken JSON
        def handler(request: httpx.Request) -> httpx.Response:
            """
            Returns invalid JSON with a JSON content type.

            @param {httpx.Request} request - The outgoing request.
            @returns {httpx.Response} A broken JSON response.
            """
            # Answer with broken JSON
            return httpx.Response(
                200, content=b"{not json", headers={"content-type": "application/json"}
            )

        # Create the client
        api = self.make_client(handler)
        # Expect a RuntimeError mentioning JSON
        with self.assertRaisesRegex(RuntimeError, "not valid JSON"):
            # Make the request
            await api.get("https://example.com/api")
        # Close the client
        await api.close()

    # Define a test for plain text responses
    async def test_text_response(self) -> None:
        """
        Checks that non-JSON responses are returned as text.

        @returns {None} Returns nothing.
        """

        # Define the fake server that returns text
        def handler(request: httpx.Request) -> httpx.Response:
            """
            Returns plain text.

            @param {httpx.Request} request - The outgoing request.
            @returns {httpx.Response} A text response.
            """
            # Answer with text
            return httpx.Response(
                200, text="hello", headers={"content-type": "text/plain"}
            )

        # Create the client
        api = self.make_client(handler)
        # Check the text is returned
        self.assertEqual(await api.get("https://example.com/"), "hello")
        # Close the client
        await api.close()

    # Define a test for closing twice and using the client afterwards
    async def test_close_is_idempotent(self) -> None:
        """
        Checks that close() can be called twice and a request after closing returns None.

        @returns {None} Returns nothing.
        """
        # Create a client
        api = APIClient()
        # Close once
        await api.close()
        # Close again
        await api.close()
        # Check a request after closing fails softly
        self.assertIsNone(await api.get("https://example.com/"))

    # Define a test for URL redaction
    def test_safe_url(self) -> None:
        """
        Checks that query strings and credentials are removed from logged URLs.

        @returns {None} Returns nothing.
        """
        # Grab the helper
        from core.api import _safe_url

        # Check query string and user info are gone
        self.assertEqual(
            _safe_url("https://user:pw@example.com/v1/data?api_key=secret#x"),
            "https://example.com/v1/data",
        )


# Define tests for resilient shutdown
class ShutdownTests(unittest.IsolatedAsyncioTestCase):
    """
    Tests that CocoBot.close() keeps cleaning up even if one step fails.
    """

    # Define the test
    async def test_close_continues_after_failure(self) -> None:
        """
        Checks that the database is still closed when closing the API client fails.

        @returns {None} Returns nothing.
        """
        # Create a temporary folder that gets deleted automatically afterwards
        with tempfile.TemporaryDirectory() as tmp:
            # Build the bot with a test config
            bot = CocoBot(make_config(Path(tmp) / "test.db"))
            # Connect the database
            await bot.db.connect()

            # Define a failing API close
            async def broken_close() -> None:
                """
                Pretends closing the API client fails.

                @returns {None} Never returns normally.
                @raises {RuntimeError} Always.
                """
                # Fail
                raise RuntimeError("api close failed")

            # Make the API client fail on close
            bot.api.close = broken_close
            # Close the bot; it must not raise
            await bot.close()
            # Check the database was still closed
            self.assertIsNone(bot.db.connection)


# Define tests for LLM empty answers
class LLMTests(unittest.IsolatedAsyncioTestCase):
    """
    Tests that empty LLM answers raise a clear RuntimeError.
    """

    # Define a test for DeepSeek
    async def test_deepseek_empty_answer(self) -> None:
        """
        Checks that an empty DeepSeek answer raises RuntimeError.

        @returns {None} Returns nothing.
        """
        # Load the adapter
        from core.llm.deepseek import DeepSeekLLM

        # Create it with a fake key
        llm = DeepSeekLLM("fake-key-123", "deepseek-chat")

        # Define a fake message with empty content
        message = type("M", (), {"content": ""})()
        # Define a fake response
        response = type("R", (), {"choices": [type("C", (), {"message": message})()]})()

        # Define a fake create() that returns the empty response
        async def fake_create(**kwargs):
            """
            Returns the fake empty response.

            @returns {object} The fake response.
            """
            # Return it
            return response

        # Replace the real API call
        llm.client.chat.completions.create = fake_create
        # Expect a RuntimeError about the empty answer
        with self.assertRaisesRegex(RuntimeError, "empty answer"):
            # Ask something
            await llm.ask("hi")
        # Close the client
        await llm.client.close()

    # Define a test for request failures
    async def test_deepseek_failure_raises(self) -> None:
        """
        Checks that a failed DeepSeek request raises RuntimeError with a hint.

        @returns {None} Returns nothing.
        """
        # Load the adapter
        from core.llm.deepseek import DeepSeekLLM

        # Create it with a fake key
        llm = DeepSeekLLM("fake-key-123", "deepseek-chat")

        # Define a fake create() that fails
        async def fake_create(**kwargs):
            """
            Pretends the API call failed.

            @returns {object} Never returns.
            @raises {ConnectionError} Always.
            """
            # Fail
            raise ConnectionError("offline")

        # Replace the real API call
        llm.client.chat.completions.create = fake_create
        # Expect a RuntimeError mentioning the key to check
        with self.assertRaisesRegex(RuntimeError, "DEEPSEEK_API_KEY"):
            # Ask something
            await llm.ask("hi")
        # Close the client
        await llm.client.close()


# Define tests for traceback redaction and prompt file names
class ExtraSafetyTests(unittest.TestCase):
    """
    Tests that secrets are removed from logged tracebacks and prompt names can't escape bot/prompts/.
    """

    # Define a test for traceback redaction
    def test_traceback_redacted(self) -> None:
        """
        Checks that a secret inside an exception traceback is replaced with ***.

        @returns {None} Returns nothing.
        """
        # Grab the filter
        from core.logger import SecretRedactionFilter

        # Pretend a token is configured
        with mock.patch.dict(os.environ, {"DISCORD_TOKEN": "supersecrettoken"}):
            # Create an exception that contains the token
            try:
                # Raise it
                raise ValueError("bad token supersecrettoken")
            # Catch it to get the traceback info
            except ValueError:
                # Store the exception info
                info = sys.exc_info()
            # Build a log record with the exception
            record = logging.LogRecord(
                "test", logging.ERROR, __file__, 1, "failed", None, info
            )
            # Format it the way a handler would
            formatter = logging.Formatter("%(message)s")
            # Run the filter
            SecretRedactionFilter().filter(record)
            # Format the record
            output = formatter.format(record)
        # Check the secret is gone
        self.assertNotIn("supersecrettoken", output)
        # Check the traceback is still there
        self.assertIn("ValueError", output)

    # Define a test for prompt path traversal
    def test_prompt_name_must_be_plain(self) -> None:
        """
        Checks that load_prompt rejects names with folders or "..".

        @returns {None} Returns nothing.
        """
        # Expect a ValueError
        with self.assertRaises(ValueError):
            # Try to escape the prompts folder
            load_prompt("../db/schema.sql")


# Check whether the tests were started directly
if __name__ == "__main__":
    # Run all tests in this file
    unittest.main()
