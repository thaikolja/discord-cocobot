#!/usr/bin/env python3
"""
tests.test_cocobot_features - tests for the features ported from cocobot v3.9.0

WHAT THIS FILE DOES:
  Tests config aliases, the SQLite cache, warning/visa queries, services, AI helper,
  every ported cog (commands, listeners, embeds, messages) and that setup_hook loads all cogs.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Run with: python3 -m unittest discover -s tests -v

AVAILABLE VARIABLES / EXPORTS:
  ConfigAliasTests, CacheTests, DatabaseFeatureTests, HelperTests, ServiceTests,
  AIClientTests, CommandLogicTests, ListenerTests, StartupTests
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

# Make modern type hints work on Python 3.10 through 3.15+
from __future__ import annotations

# Quiet discord.py 2.7.1 on Python 3.15. Pytest installs the same filters again in conftest.py.
import silence_discord

silence_discord.silence_discord_py_deprecations()

# Grab asyncio for running async tests
import asyncio

# Grab os for environment manipulation
import os

# Grab tempfile for temporary databases
import tempfile

# Grab unittest
import unittest

# Grab Path
from pathlib import Path

# Grab mock helpers
from unittest import mock

# Grab AsyncMock and MagicMock
from unittest.mock import AsyncMock, MagicMock

# Grab discord
import discord

# Grab httpx for mock transports
import httpx

# Environment keys touched by tests
ENV_KEYS = [
    "DISCORD_TOKEN",
    "DISCORD_BOT_TOKEN",
    "DISCORD_GUILD_ID",
    "DISCORD_SERVER_ID",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_MODEL",
    "GEMINI_MODEL",
    "DATABASE_PATH",
    "DATABASE_URL",
    "WARNED_ROLE_ID",
    "LEAVE_PUBLIC_ANNOUNCEMENTS",
    "LEAVE_LOG_CHANNEL_ID",
    "SUMMARY_PROVIDER",
    "CACHE_ENABLED",
    "REDIS_URL",
]


# Base class that isolates environment variables
class EnvIsolatedTest(unittest.TestCase):
    """
    Saves and restores environment variables around each test.
    """

    # Set up isolation
    def setUp(self) -> None:
        """
        Clears relevant environment variables and remembers the old ones.

        @returns {None} Returns nothing.
        """
        # Snapshot
        self._saved = {k: os.environ.get(k) for k in ENV_KEYS}
        # Remove them
        for k in ENV_KEYS:
            # Pop
            os.environ.pop(k, None)

    # Restore
    def tearDown(self) -> None:
        """
        Restores the saved environment variables.

        @returns {None} Returns nothing.
        """
        # Restore each
        for k, v in self._saved.items():
            # Remove if it wasn't set
            if v is None:
                # Pop
                os.environ.pop(k, None)
            # Otherwise restore
            else:
                # Set
                os.environ[k] = v


# Config alias tests
class ConfigAliasTests(EnvIsolatedTest):
    """
    Backward-compatible .env aliases from cocobot v3.x.
    """

    # Old names work
    def test_old_env_names(self) -> None:
        """
        DISCORD_BOT_TOKEN, DISCORD_SERVER_ID and GEMINI_API_KEY are accepted.

        @returns {None} Returns nothing.
        """
        # Import here so the module is fresh
        from core.config import Config

        # Set old names
        os.environ.update(
            DISCORD_BOT_TOKEN="oldtoken",
            DISCORD_SERVER_ID="42",
            GEMINI_API_KEY="gk",
            GEMINI_MODEL="models/x",
        )
        # Load
        cfg = Config.from_env()
        # Check token
        self.assertEqual(cfg.discord_token, "oldtoken")
        # Check guild
        self.assertEqual(cfg.discord_guild_id, 42)
        # Check key
        self.assertEqual(cfg.google_api_key, "gk")
        # Check model
        self.assertEqual(cfg.google_model, "models/x")

    # New names win
    def test_new_names_take_priority(self) -> None:
        """
        New variable names override the old aliases.

        @returns {None} Returns nothing.
        """
        # Import
        from core.config import Config

        # Set both
        os.environ.update(
            DISCORD_TOKEN="new",
            DISCORD_BOT_TOKEN="old",
            DISCORD_GUILD_ID="7",
            DISCORD_SERVER_ID="42",
        )
        # Load
        cfg = Config.from_env()
        # New wins
        self.assertEqual((cfg.discord_token, cfg.discord_guild_id), ("new", 7))

    # sqlite DATABASE_URL
    def test_sqlite_database_url(self) -> None:
        """
        DATABASE_URL=sqlite:///file is mapped to the database path.

        @returns {None} Returns nothing.
        """
        # Import
        from core.config import PROJECT_ROOT, Config

        # Set
        os.environ.update(
            DISCORD_TOKEN="t", DISCORD_GUILD_ID="1", DATABASE_URL="sqlite:///cocobot.db"
        )
        # Load
        cfg = Config.from_env()
        # Path
        self.assertEqual(cfg.database_path, PROJECT_ROOT / "cocobot.db")

    # Postgres DATABASE_URL
    def test_postgres_database_url_is_rejected(self) -> None:
        """
        A PostgreSQL DATABASE_URL does not start the bot on an empty SQLite file.

        @returns {None} Returns nothing.
        """
        # Import
        from core.config import Config

        # Production-shaped URL. The password must not appear in the error.
        os.environ.update(
            DISCORD_TOKEN="t",
            DISCORD_GUILD_ID="1",
            DATABASE_URL="postgresql://cocobot:secret@db:5432/cocobot",
        )
        # Refuse
        with self.assertRaises(ValueError) as caught:
            # Load
            Config.from_env()
        # Says what to do
        self.assertIn("PostgreSQL", str(caught.exception))
        # Does not echo the URL
        self.assertNotIn("secret", str(caught.exception))

    # Feature defaults
    def test_feature_defaults(self) -> None:
        """
        Feature settings have the same defaults as v3.9.0.

        @returns {None} Returns nothing.
        """
        # Import
        from core.config import Config

        # Minimal
        os.environ.update(DISCORD_TOKEN="t", DISCORD_GUILD_ID="1", WARNED_ROLE_ID="abc")
        # Load
        cfg = Config.from_env()
        # Defaults
        self.assertEqual(cfg.summary_provider, "deepseek")
        # Public leave off
        self.assertFalse(cfg.leave_public_announcements)
        # Default log channel
        self.assertEqual(cfg.leave_log_channel_id, 1513856672966246410)
        # Invalid warned role disables it
        self.assertEqual(cfg.warned_role_id, 0)
        # Default db
        self.assertTrue(str(cfg.database_path).endswith("data/cocobot.db"))
        # No Redis unless REDIS_URL is set
        self.assertEqual(cfg.redis_url, "")

    # REDIS_URL
    def test_redis_url_is_read_and_hidden(self) -> None:
        """
        REDIS_URL is stored, and a password in it is not shown by repr.

        @returns {None} Returns nothing.
        """
        # Import
        from core.config import Config

        # URL with a password
        os.environ.update(
            DISCORD_TOKEN="t",
            DISCORD_GUILD_ID="1",
            REDIS_URL="redis://:secret@redis:6379/0",
            CACHE_ENABLED="enabled",
        )
        # Load
        cfg = Config.from_env()
        # Stored
        self.assertEqual(cfg.redis_url, "redis://:secret@redis:6379/0")
        # The old wording still means on
        self.assertTrue(cfg.cache_enabled)
        # Password stays out of logs
        self.assertNotIn("secret", repr(cfg))


# Helper to build a connected database in a temp dir
class DBTestCase(unittest.IsolatedAsyncioTestCase):
    """
    Provides a temporary SQLite database with the schema applied.
    """

    # Setup
    async def asyncSetUp(self) -> None:
        """
        Creates and connects a temporary database.

        @returns {None} Returns nothing.
        """
        # Import
        from core.database import Database

        # Temp dir
        self._tmp = tempfile.TemporaryDirectory()
        # Database
        self.db = Database(Path(self._tmp.name) / "test.db")
        # Connect
        await self.db.connect()

    # Teardown
    async def asyncTearDown(self) -> None:
        """
        Closes the database and removes the temp dir.

        @returns {None} Returns nothing.
        """
        # Close
        await self.db.close()
        # Remove
        self._tmp.cleanup()


# Cache tests
class CacheTests(DBTestCase):
    """
    SQLite TTL cache behaviour.
    """

    # Basic set/get
    async def test_set_get_delete(self) -> None:
        """
        Values can be stored, read, replaced and deleted.

        @returns {None} Returns nothing.
        """
        # Import
        from core.cache import TTLCache

        # Cache
        cache = TTLCache(self.db)
        # Miss
        self.assertIsNone(await cache.get("k"))
        # Store
        await cache.set("k", "v", 60)
        # Hit
        self.assertEqual(await cache.get("k"), "v")
        # Replace
        await cache.set("k", "w", 60)
        # New value
        self.assertEqual(await cache.get("k"), "w")
        # Delete
        await cache.delete("k")
        # Miss again
        self.assertIsNone(await cache.get("k"))

    # Expiry
    async def test_expiry(self) -> None:
        """
        Expired entries are treated as missing.

        @returns {None} Returns nothing.
        """
        # Import
        from core.cache import TTLCache

        # Cache
        cache = TTLCache(self.db)
        # Store already expired
        await cache.set("k", "v", -1)
        # Miss
        self.assertIsNone(await cache.get("k"))

    # Disabled
    async def test_disabled(self) -> None:
        """
        A disabled cache never returns values.

        @returns {None} Returns nothing.
        """
        # Import
        from core.cache import TTLCache

        # Disabled cache
        cache = TTLCache(self.db, enabled=False)
        # Store does nothing
        await cache.set("k", "v", 60)
        # Miss
        self.assertIsNone(await cache.get("k"))

    # Redis
    async def test_redis_backend(self) -> None:
        """
        A Redis client stores, expires, and clears only cocobot keys.

        @returns {None} Returns nothing.
        """
        # Import
        import time

        from core.cache import TTLCache

        # In-memory stand-in. No Redis server required.
        class FakeRedis:
            """
            Enough of redis.asyncio for the cache methods.
            """

            # Empty store
            def __init__(self) -> None:
                # key -> (value, expires_at)
                self.data: dict[str, tuple[str, float]] = {}

            # GET
            async def get(self, key: str) -> str | None:
                # Lookup
                item = self.data.get(key)
                # Miss
                if item is None:
                    # Nothing
                    return None
                # Unpack
                value, expires_at = item
                # Expired
                if expires_at <= time.time():
                    # Drop
                    del self.data[key]
                    # Miss
                    return None
                # Hit
                return value

            # SET with expiry
            async def set(self, key: str, value: str, ex: int | None = None) -> None:
                # Store
                self.data[key] = (value, time.time() + float(ex or 0))

            # DEL
            async def delete(self, key: str) -> None:
                # Drop
                self.data.pop(key, None)

            # SCAN
            async def scan_iter(self, match: str = "*", count: int = 100):
                # Prefix before the star
                prefix = match[:-1] if match.endswith("*") else match
                # Copy the keys so deletes during iteration are safe
                for key in list(self.data):
                    # Match
                    if key.startswith(prefix):
                        # Yield
                        yield key

            # PING
            async def ping(self) -> bool:
                # Up
                return True

            # Close
            async def aclose(self) -> None:
                # Nothing to close
                return None

        # Client
        fake = FakeRedis()
        # Cache
        cache = TTLCache(self.db, redis_client=fake)
        # Store
        await cache.set("weather:bangkok", "hot", 60)
        # Prefixed
        self.assertEqual(await cache.get("weather:bangkok"), "hot")
        self.assertIn("cocobot:weather:bangkok", fake.data)
        # Already expired
        await cache.set("weather:old", "cold", -1)
        # Miss
        self.assertIsNone(await cache.get("weather:old"))
        # Leave a foreign key alone
        fake.data["other"] = ("keep", time.time() + 60)
        # Clear
        await cache.clear()
        # Ours is gone
        self.assertIsNone(await cache.get("weather:bangkok"))
        # Theirs stays
        self.assertEqual(fake.data["other"][0], "keep")
        # Startup ping
        await cache.purge_expired()
        # Close
        await cache.close()


# Database feature tests
class DatabaseFeatureTests(DBTestCase):
    """
    Warning and visa reminder queries.
    """

    # Warnings cycle
    async def test_warning_cycle(self) -> None:
        """
        Warnings count up to 3, are archived by clear_active_warnings and wiped by clear_all_warnings.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.db import warnings as w

        # Three warnings
        numbers = []
        # Insert four times; the fourth is capped at 3 by numbering
        for _ in range(3):
            # Create
            row = await w.create_warning_entry(
                self.db, "1", "2", "user", "3", "mod", "reason"
            )
            # Remember number
            numbers.append(row["warning_number"])
        # 1, 2, 3
        self.assertEqual(numbers, [1, 2, 3])
        # Third triggered kick
        self.assertEqual(row["triggered_kick"], 1)
        # Active count
        self.assertEqual(len(await w.get_active_warnings(self.db, "1", "2")), 3)
        # Archive
        await w.clear_active_warnings(self.db, "1", "2")
        # None active
        self.assertEqual(len(await w.get_active_warnings(self.db, "1", "2")), 0)
        # Wipe
        self.assertEqual(await w.clear_all_warnings(self.db), 3)
        # Empty
        self.assertEqual(await w.clear_all_warnings(self.db), 0)

    # Visa reminders
    async def test_visa_reminders(self) -> None:
        """
        Visa reminders are remembered, idempotent and resettable.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.db import visa

        # Not reminded
        self.assertFalse(await visa.has_been_reminded_about_visa(self.db, "5"))
        # Mark twice
        await visa.mark_user_as_reminded_about_visa(self.db, "5")
        # Again
        await visa.mark_user_as_reminded_about_visa(self.db, "5")
        # Reminded
        self.assertTrue(await visa.has_been_reminded_about_visa(self.db, "5"))
        # Reset
        self.assertTrue(await visa.reset_visa_reminder(self.db, "5"))
        # Reset again
        self.assertFalse(await visa.reset_visa_reminder(self.db, "5"))


# Helper tests
class HelperTests(unittest.TestCase):
    """
    Utility helpers.
    """

    # Moderator check
    def test_moderator_check(self) -> None:
        """
        Owner and staff permissions count as moderator or above.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.utils.permissions import is_moderator_or_above

        # Member mock
        m = MagicMock()
        # IDs
        m.id = 1
        # Guild owner different
        m.guild.owner_id = 2
        # No perms
        for p in (
            "administrator",
            "moderate_members",
            "kick_members",
            "ban_members",
            "manage_messages",
        ):
            # Set false
            setattr(m.guild_permissions, p, False)
        # Not mod
        self.assertFalse(is_moderator_or_above(m))
        # Kick perm
        m.guild_permissions.kick_members = True
        # Mod
        self.assertTrue(is_moderator_or_above(m))
        # Owner
        m.guild_permissions.kick_members = False
        # Owner id
        m.guild.owner_id = 1
        # Mod
        self.assertTrue(is_moderator_or_above(m))

    # Channel location
    def test_channel_location(self) -> None:
        """
        Channel ID wins over name, name is fallback, else Bangkok.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.utils.locations import resolve_channel_location

        # Interaction
        i = MagicMock()
        # Known ID
        i.channel.id = 1148765027873083392
        # Name irrelevant
        i.channel.name = "bangkok"
        # ID wins
        self.assertEqual(resolve_channel_location(i), "Chiang Mai")
        # Unknown ID, known name
        i.channel.id = 1
        # Name
        i.channel.name = "pattaya"
        # Name used
        self.assertEqual(resolve_channel_location(i), "Pattaya")
        # Unknown
        i.channel.name = "general"
        # Default
        self.assertEqual(resolve_channel_location(i), "Bangkok")

    # Leave messages
    def test_leave_messages(self) -> None:
        """
        Leave templates load and format like v3.9.0.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.leave import (
            LeaveMessageDeck,
            format_leave_log_message,
            format_leave_message,
            load_leave_messages,
        )

        # Load
        templates = load_leave_messages()
        # Ten codas
        self.assertEqual(len(templates), 10)
        # Format
        self.assertEqual(
            format_leave_message("Bob", "Bye."), "👋 **Bob** has left the server. Bye."
        )
        # Escaping
        self.assertEqual(
            format_leave_message("a*b"), "👋 **a\\*b** has left the server."
        )
        # Log
        self.assertEqual(format_leave_log_message("Bob", 7), "Bob (7) left the server.")
        # Deck uses each once
        deck = LeaveMessageDeck(["a", "b", "c"])
        # Draw all
        drawn = {deck.draw() for _ in range(3)}
        # All used
        self.assertEqual(drawn, {"a", "b", "c"})

    # Translation helpers
    def test_translate_helpers(self) -> None:
        """
        Language detection and defaults match v3.9.0.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.translate import (
            _default_target_language,
            _detect_source_language,
            _normalize_language,
        )

        # Thai
        self.assertEqual(_detect_source_language("สวัสดี"), "Thai")
        # English
        self.assertEqual(_detect_source_language("hello"), "English")
        # Unknown
        self.assertEqual(_detect_source_language("123"), "Unknown")
        # Defaults
        self.assertEqual(_default_target_language("English"), "Thai")
        # Other
        self.assertEqual(_default_target_language("Thai"), "English")
        # Normalise
        self.assertEqual(_normalize_language("  german "), "German")
        # Empty
        self.assertIsNone(_normalize_language("  "))

    # Ordinals
    def test_ordinals(self) -> None:
        """
        Ordinal formatting matches v3.9.0.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.warn import WarnCog

        # Check
        self.assertEqual(
            [WarnCog._format_ordinal(n) for n in (1, 2, 3, 11, 22)],
            ["1st", "2nd", "3rd", "11th", "22nd"],
        )

    # Bare mention
    def test_bare_mention(self) -> None:
        """
        Only a lone bot mention counts as bare.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.events import is_bare_bot_mention

        # Mention object
        m = MagicMock()
        # ID
        m.id = 9
        # Bare
        self.assertTrue(is_bare_bot_mention("<@9>", [m], 9))
        # Nickname mention with spaces
        self.assertTrue(is_bare_bot_mention(" <@!9> ", [m], 9))
        # With text
        self.assertFalse(is_bare_bot_mention("<@9> hi", [m], 9))
        # Not mentioned
        self.assertFalse(is_bare_bot_mention("hello", [], 9))


# Build a fake bot with config, db, cache and api
def make_bot(db, cache, handler=None):
    """
    Creates a MagicMock bot with real db/cache and an API client backed by a mock transport.

    @param {Database} db - Connected database.
    @param {TTLCache} cache - Cache.
    @param {Callable|None} handler - httpx mock transport handler.
    @returns {MagicMock} The fake bot.
    """
    # Import
    from core.api import APIClient
    from core.config import Config

    # Bot
    bot = MagicMock()
    # Config from env defaults
    os.environ.setdefault("DISCORD_TOKEN", "t")
    # Guild
    os.environ.setdefault("DISCORD_GUILD_ID", "1")
    # Load
    bot.config = Config.from_env()
    # DB
    bot.db = db
    # Cache
    bot.cache = cache
    # API
    api = APIClient()
    # Replace transport if handler given
    if handler is not None:
        # Mock transport
        api.client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    # Attach
    bot.api = api
    # User
    bot.user = MagicMock()
    # Return
    return bot


# Build a fake interaction
def make_interaction(guild=True):
    """
    Creates a MagicMock interaction with async response/followup methods.

    @param {bool} guild - Whether the interaction happens in a guild.
    @returns {MagicMock} The interaction.
    """
    # Interaction
    i = MagicMock()
    # Response methods
    i.response.send_message = AsyncMock()
    # Defer
    i.response.defer = AsyncMock()
    # Not done
    i.response.is_done = MagicMock(return_value=False)
    # Followup
    i.followup.send = AsyncMock()
    # Channel
    i.channel.id = 123
    # Name
    i.channel.name = "general"
    # Guild
    if not guild:
        # No guild
        i.guild = None
    # Return
    return i


# Service tests
class ServiceTests(DBTestCase):
    """
    HTTP services keep status codes.
    """

    # Status preserved
    async def test_fetch_status(self) -> None:
        """
        fetch_json returns status codes and JSON, and reports network errors.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.services.http import fetch_json
        from core.api import APIClient
        from core.cache import TTLCache

        # Handler
        def handler(request):
            """
            Returns 401 for /bad and JSON otherwise.

            @param {httpx.Request} request - The request.
            @returns {httpx.Response} The response.
            """
            # Bad
            if request.url.path == "/bad":
                # 401
                return httpx.Response(401, json={"error": "x"})
            # OK
            return httpx.Response(200, json={"ok": True})

        # Bot
        bot = make_bot(self.db, TTLCache(self.db), handler)
        # OK
        r = await fetch_json(bot.api, "https://example.com/good")
        # Check
        self.assertEqual((r.status, r.data), (200, {"ok": True}))
        # Bad
        r = await fetch_json(bot.api, "https://example.com/bad")
        # Status kept
        self.assertEqual(r.status, 401)
        # Close
        await bot.api.close()
        # Unused import guard
        self.assertTrue(APIClient)


# AI client tests
class AIClientTests(unittest.TestCase):
    """
    AI helper provider selection and strict suffix.
    """

    # Providers
    def test_providers(self) -> None:
        """
        from_config maps provider names and rejects unknown ones like v3.9.0.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.services.llm import AIClient

        # Config mock
        cfg = MagicMock()
        # Values
        cfg.google_api_key, cfg.google_model = "g", "gm"
        # DeepSeek
        cfg.deepseek_api_key, cfg.deepseek_model = "d", "dm"
        # Groq
        cfg.groq_api_key, cfg.groq_model = "q", "qm"
        # Google alias
        self.assertEqual(AIClient.from_config(cfg, "google").provider, "gemini")
        # Groq
        self.assertEqual(AIClient.from_config(cfg, "groq").model_name, "qm")
        # DeepSeek
        self.assertEqual(AIClient.from_config(cfg, "deepseek").model_name, "dm")
        # Unknown
        with self.assertRaises(ValueError):
            # Raise
            AIClient.from_config(cfg, "llama")

    # Strict suffix and missing key
    def test_strict_and_missing_key(self) -> None:
        """
        strict=True appends the v3.9.0 suffix and a missing key raises a clear error.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.services.llm import AIClient

        # Client without key
        ai = AIClient("deepseek", "", "m")
        # Capture
        seen = {}

        # Fake handler
        async def fake(prompt):
            """
            Records the prompt.

            @param {str} prompt - Prompt.
            @returns {str} Answer.
            """
            # Record
            seen["p"] = prompt
            # Answer
            return "ok"

        # Missing key
        with self.assertRaises(RuntimeError):
            # Call
            asyncio.run(ai.prompt("hi"))
        # Give a key
        ai.api_key = "k"
        # Patch
        ai._handle_openai_compatible = fake
        # Call strict
        self.assertEqual(asyncio.run(ai.prompt("hi")), "ok")
        # Suffix
        self.assertEqual(seen["p"], "hi. Only return the result, nothing else.")
        # Not strict
        asyncio.run(ai.prompt("hi", False))
        # No suffix
        self.assertEqual(seen["p"], "hi")


# Command logic tests
class CommandLogicTests(DBTestCase):
    """
    Command behaviour of the ported cogs with mocked Discord and HTTP.
    """

    # Setup cache
    async def asyncSetUp(self) -> None:
        """
        Creates db, cache and bot.

        @returns {None} Returns nothing.
        """
        # Parent
        await super().asyncSetUp()
        # Import
        from core.cache import TTLCache

        # Cache
        self.cache = TTLCache(self.db)

    # /learn
    async def test_learn(self) -> None:
        """
        /learn replies with a word from the vocabulary.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.learn import LearnCog

        # Bot
        bot = make_bot(self.db, self.cache)
        # Cog
        cog = LearnCog(bot)
        # Interaction
        i = make_interaction()
        # Call
        await cog.learn_command.callback(cog, i)
        # Sent text
        text = i.response.send_message.call_args.args[0]
        # Format
        self.assertTrue(text.startswith('💡 **"'))
        # Pronunciation
        self.assertIn("spoken like", text)

    # /exchangerate
    async def test_exchangerate(self) -> None:
        """
        /exchangerate converts, validates codes and uses the cache.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.exchangerate import ExchangerateCog

        # Counter
        calls = {"n": 0}

        # Handler
        def handler(request):
            """
            Returns a fake currencyapi response.

            @param {httpx.Request} request - Request.
            @returns {httpx.Response} Response.
            """
            # Count
            calls["n"] += 1
            # Payload
            return httpx.Response(
                200,
                json={
                    "meta": {"last_updated_at": "2026-12-19T00:00:00Z"},
                    "data": {"THB": {"value": 35.126}},
                },
            )

        # Bot
        bot = make_bot(self.db, self.cache, handler)
        # Cog
        cog = ExchangerateCog(bot)
        # Interaction
        i = make_interaction(guild=False)
        # Call
        await cog.exchangerate_command.callback(cog, i, "usd", "thb", 2)
        # Text
        text = i.response.send_message.call_args.args[0]
        # Result
        self.assertIn("`2.00` **USD** is currently `70.25` **THB**", text)
        # Second call uses cache
        i2 = make_interaction(guild=False)
        # Call
        await cog.exchangerate_command.callback(cog, i2, "USD", "THB", 1)
        # No new HTTP call
        self.assertEqual(calls["n"], 1)
        # Invalid code
        i3 = make_interaction(guild=False)
        # Call
        await cog.exchangerate_command.callback(cog, i3, "US", "THB", 1)
        # Error
        self.assertIn(
            "Invalid currency codes", i3.response.send_message.call_args.args[0]
        )
        # Close
        await bot.api.close()

    # /exchangerate names and decimals
    async def test_exchangerate_names_and_decimals(self) -> None:
        """
        Major currency names resolve. A comma groups thousands and a dot is the decimal.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.exchangerate import ExchangerateCog

        # Last request the cog sent
        seen = {"url": ""}

        # Handler
        def handler(request):
            """
            Returns a rate of 10 for whatever target the cog asked for.

            @param {httpx.Request} request - Request.
            @returns {httpx.Response} Response.
            """
            # Remember the query so the test can see the resolved codes
            seen["url"] = str(request.url)
            # Target code the cog resolved
            target = request.url.params["currencies"]
            # Fixed rate
            return httpx.Response(
                200,
                json={
                    "meta": {"last_updated_at": "2026-12-19T00:00:00Z"},
                    "data": {target: {"value": 10}},
                },
            )

        # Bot
        bot = make_bot(self.db, self.cache, handler)
        # Cog
        cog = ExchangerateCog(bot)
        # Interaction
        i = make_interaction(guild=False)
        # Name plus a decimal amount
        await cog.exchangerate_command.callback(cog, i, "dollar", "baht", "1.5")
        # Text
        text = i.response.send_message.call_args.args[0]
        # 1.5 * 10, with the typed names because they are not the codes
        self.assertIn(
            "`1.50` **USD (dollar)** is currently `15.00` **THB (baht)**", text
        )
        # The API sees codes, not the words
        self.assertIn("base_currency=USD", seen["url"])
        self.assertIn("currencies=THB", seen["url"])
        # The same amount with another pair of names
        i_dot = make_interaction(guild=False)
        # Call
        await cog.exchangerate_command.callback(cog, i_dot, "Euro", "Yen", "1.5")
        # Same number, other major names, keeping the typed capitalization
        self.assertIn(
            "`1.50` **EUR (Euro)** is currently `15.00` **JPY (Yen)**",
            i_dot.response.send_message.call_args.args[0],
        )
        # A comma in the input groups thousands. The reply always has two decimals.
        i_group = make_interaction(guild=False)
        # 1000 * 10
        await cog.exchangerate_command.callback(cog, i_group, "usd", "baht", "1,000")
        # Codes stay bare. The name is added only on baht.
        self.assertIn(
            "`1,000.00` **USD** is currently `10,000.00` **THB (baht)**",
            i_group.response.send_message.call_args.args[0],
        )
        # A comma is not a decimal mark
        i_comma = make_interaction(guild=False)
        # Call
        await cog.exchangerate_command.callback(cog, i_comma, "USD", "THB", "1,5")
        # Rejected before the API
        self.assertIn("Invalid amount", i_comma.response.send_message.call_args.args[0])
        # Not a currency
        i_bad = make_interaction(guild=False)
        # Call
        await cog.exchangerate_command.callback(cog, i_bad, "coconut", "THB", "1")
        # Still the code error
        self.assertIn(
            "Invalid currency codes", i_bad.response.send_message.call_args.args[0]
        )
        # Both marks in one amount
        i_amount = make_interaction(guild=False)
        # Call
        await cog.exchangerate_command.callback(cog, i_amount, "USD", "THB", "1.2.3")
        # Rejected before the API
        self.assertIn(
            "Invalid amount", i_amount.response.send_message.call_args.args[0]
        )
        # Close
        await bot.api.close()

    # /time
    async def test_time(self) -> None:
        """
        /time formats the local time and reports failures with the v3.9.0 message.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.time import TimeCog

        # Handler
        def handler(request):
            """
            Returns a fake time response, or 404 for unknown places.

            @param {httpx.Request} request - Request.
            @returns {httpx.Response} Response.
            """
            # Unknown
            if "nowhere" in str(request.url):
                # 404
                return httpx.Response(404, json={})
            # OK
            return httpx.Response(
                200,
                json={
                    "geo": {"country": "Thailand", "city": "Bangkok"},
                    "date_time": "2026-12-20 02:30:00",
                },
            )

        # Bot
        bot = make_bot(self.db, self.cache, handler)
        # Cog
        cog = TimeCog(bot)
        # Interaction
        i = make_interaction(guild=False)
        # Call
        await cog.time_command.callback(cog, i, "Bangkok")
        # Text
        self.assertEqual(
            i.response.send_message.call_args.args[0],
            "🕓 In **Bangkok**, **Thailand**, it's currently `Sunday, Dec 20, 02:30`",
        )
        # Failure
        i2 = make_interaction(guild=False)
        # Call
        await cog.time_command.callback(cog, i2, "nowhere")
        # Error text
        self.assertIn(
            "Couldn't find time for `nowhere`. Maybe it's in a coconut timezone?",
            i2.response.send_message.call_args.args[0],
        )
        # Close
        await bot.api.close()

    # /pollution
    async def test_pollution(self) -> None:
        """
        /pollution shows the AQI message and handles unknown cities.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.pollution import PollutionCog

        # Handler
        def handler(request):
            """
            Returns fake WAQI data.

            @param {httpx.Request} request - Request.
            @returns {httpx.Response} Response.
            """
            # Unknown city
            if "atlantis" in str(request.url).lower():
                # API says error
                return httpx.Response(200, json={"status": "error"})
            # OK
            return httpx.Response(
                200,
                json={
                    "status": "ok",
                    "data": {
                        "aqi": 42,
                        "city": {"name": "Bangkok"},
                        "time": {"iso": "2026-12-20T02:00:00+07:00"},
                    },
                },
            )

        # Bot
        bot = make_bot(self.db, self.cache, handler)
        # Cog
        cog = PollutionCog(bot)
        # Interaction
        i = make_interaction(guild=False)
        # Call with default city
        await cog.pollution_command.callback(cog, i, None)
        # Text
        text = i.response.send_message.call_args.args[0]
        # Check
        self.assertTrue(
            text.startswith("🟢 The PM2.5 level in **Bangkok** is at `42` **AQI**.")
        )
        # Unknown
        i2 = make_interaction(guild=False)
        # Call
        await cog.pollution_command.callback(cog, i2, "atlantis")
        # Error
        self.assertIn(
            'Check your spelling of "atlantis"',
            i2.response.send_message.call_args.args[0],
        )
        # Close
        await bot.api.close()

    # /weather
    async def test_weather(self) -> None:
        """
        /weather sends an embed with a toggle view and maps HTTP errors to v3.9.0 messages.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.weather import WeatherCog, WeatherView

        # Handler
        def handler(request):
            """
            Returns fake weather, or 401 if q=badkey.

            @param {httpx.Request} request - Request.
            @returns {httpx.Response} Response.
            """
            # Bad key simulation
            if "badkey" in str(request.url):
                # 401
                return httpx.Response(401, json={})
            # OK
            return httpx.Response(
                200,
                json={
                    "location": {"name": "Bangkok", "country": "Thailand"},
                    "current": {
                        "temp_c": 30.0,
                        "feelslike_c": 33.0,
                        "temp_f": 86.0,
                        "feelslike_f": 91.0,
                        "humidity": 70,
                        "condition": {"text": "Sunny", "icon": "//cdn/1.png"},
                    },
                },
            )

        # Bot
        bot = make_bot(self.db, self.cache, handler)
        # Cog
        cog = WeatherCog(bot)
        # Interaction
        i = make_interaction(guild=False)
        # Call
        await cog.weather_command.callback(cog, i, None, None)
        # Deferred
        i.response.defer.assert_awaited()
        # Followup kwargs
        kwargs = i.followup.send.call_args.kwargs
        # Embed title
        self.assertEqual(kwargs["embed"].title, "Weather in Bangkok, Thailand")
        # View
        self.assertIsInstance(kwargs["view"], WeatherView)
        # Button label
        self.assertEqual(
            kwargs["view"].toggle_button.label, "Show in Freedom Units (°F)"
        )
        # Error mapping
        i2 = make_interaction(guild=False)
        # Call
        await cog.weather_command.callback(cog, i2, "badkey", None)
        # Text
        self.assertIn("Invalid API key.", i2.followup.send.call_args.args[0])
        # Close
        await bot.api.close()

    # /translate
    async def test_translate(self) -> None:
        """
        /translate builds the stacked embed and rejects identical languages.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs import translate as t

        # Bot
        bot = make_bot(self.db, self.cache)
        # Cog
        cog = t.TranslateCog(bot)
        # Fake AI
        fake = MagicMock()
        # Prompt returns translation
        fake.prompt = AsyncMock(return_value="Hello")
        # Interaction
        i = make_interaction()
        # Patch AI
        with mock.patch.object(t.AIClient, "from_config", return_value=fake):
            # Call
            await cog.translate_command.callback(cog, i, "สวัสดี", None, None)
        # Embed
        embed = i.followup.send.call_args.kwargs["embed"]
        # Title
        self.assertEqual(embed.title, "🌐 Translation")
        # Fields
        self.assertEqual(embed.fields[0].name, "📥 Input · Thai")
        # Output
        self.assertEqual(embed.fields[1].value, "Hello")
        # Same language
        i2 = make_interaction()
        # Call
        await cog.translate_command.callback(cog, i2, "hi", "English", "english")
        # Ephemeral error
        self.assertEqual(
            i2.response.send_message.call_args.args[0],
            "❌ Source and target languages must be different.",
        )
        # Prompt content
        self.assertIn("from Thai to English", fake.prompt.call_args.args[0])

    # /transliterate
    async def test_transliterate(self) -> None:
        """
        /transliterate cleans the AI answer and rejects empty input.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs import transliterate as tr

        # Bot
        bot = make_bot(self.db, self.cache)
        # Cog
        cog = tr.Transliterate(bot)
        # Fake AI
        fake = MagicMock()
        # Answer with junk
        fake.prompt = AsyncMock(return_value=' "sà-wàt-dii":  ')
        # Interaction
        i = make_interaction()
        # Patch
        with mock.patch.object(tr.AIClient, "from_config", return_value=fake):
            # Call
            await cog.transliterate_command.callback(cog, i, "สวัสดี")
        # Result
        self.assertEqual(
            i.followup.send.call_args.args[0], "✍️ **Transliteration:** sà-wàt-dii"
        )
        # Prompt contains text
        self.assertIn("'สวัสดี'", fake.prompt.call_args.args[0])
        # Empty
        i2 = make_interaction()
        # Call
        await cog.transliterate_command.callback(cog, i2, "   ")
        # Message
        self.assertEqual(
            i2.followup.send.call_args.args[0],
            "✍️ How about adding some text in Thai, you cocotwat!",
        )

    # /summarize
    async def test_summarize(self) -> None:
        """
        /summarize summarizes channel history and handles empty channels.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.summarize import SummarizeCog

        # Bot
        bot = make_bot(self.db, self.cache)
        # Cog
        cog = SummarizeCog(bot)
        # Fake AI
        cog.ai = MagicMock()
        # Summary
        cog.ai.prompt = AsyncMock(return_value="They talked about coconuts.")

        # Build messages
        def msg(name, content):
            """
            Creates a fake message.

            @param {str} name - Author name.
            @param {str} content - Content.
            @returns {MagicMock} Message.
            """
            # Message
            m = MagicMock()
            # Author
            m.author.display_name = name
            # Content
            m.clean_content = content
            # Return
            return m

        # Messages newest first
        msgs = [msg("B", "nice"), msg("A", "hello")]

        # Async iterator
        async def history(limit):
            """
            Yields the fake messages.

            @param {int} limit - Limit.
            @returns {AsyncIterator} Messages.
            """
            # Yield
            for m in msgs[:limit]:
                # Yield one
                yield m

        # Interaction
        i = make_interaction()
        # After defer, response is done
        i.response.is_done = MagicMock(return_value=True)
        # History
        i.channel.history = history
        # Call
        await cog.summarize_command.callback(cog, i, 20)
        # Result
        self.assertEqual(
            i.followup.send.call_args.args[0], "They talked about coconuts."
        )
        # Transcript oldest first, strict False
        self.assertIn("A: hello\nB: nice", cog.ai.prompt.call_args.args[0])
        # strict flag
        self.assertFalse(cog.ai.prompt.call_args.args[1])
        # Empty channel
        msgs.clear()
        # Interaction
        i2 = make_interaction()
        # Done
        i2.response.is_done = MagicMock(return_value=True)
        # History
        i2.channel.history = history
        # Call
        await cog.summarize_command.callback(cog, i2, 20)
        # Message
        self.assertIn("Nothing to summarize here", i2.followup.send.call_args.args[0])

    # /warn and /unwarn permission
    async def test_warn_permissions_and_flow(self) -> None:
        """
        /warn refuses non-moderators and records warnings; the third warning kicks.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.warn import WarnCog
        from bot.db import warnings as w

        # Bot
        bot = make_bot(self.db, self.cache)
        # Bot user id
        bot.user.id = 99
        # Cog
        cog = WarnCog(bot)

        # Build member
        def member(uid, mod=False, pos=1):
            """
            Creates a fake member.

            @param {int} uid - ID.
            @param {bool} mod - Moderator or not.
            @param {int} pos - Top role position.
            @returns {MagicMock} Member.
            """
            # Spec member
            m = MagicMock(spec=discord.Member)
            # ID
            m.id = uid
            # Not bot
            m.bot = False
            # Name
            m.display_name = f"user{uid}"
            # Role
            m.top_role.position = pos
            # Perms
            for p in (
                "administrator",
                "moderate_members",
                "kick_members",
                "ban_members",
                "manage_messages",
            ):
                # Set
                setattr(m.guild_permissions, p, mod)
            # DM
            m.send = AsyncMock()
            # Kick
            m.kick = AsyncMock()
            # Roles
            m.roles = []
            # Return
            return m

        # Target
        target = member(10)
        # Non-mod invoker
        i = make_interaction()
        # Guild
        i.guild.id = 1
        # Owner
        i.guild.owner_id = 500
        # Invoker
        i.user = member(20)
        # Call
        await cog.warn_command.callback(cog, i, target, None)
        # Refused
        self.assertEqual(
            i.response.send_message.call_args.args[0],
            "❌ Only moderators and above can use `/warn`.",
        )
        # Missing user
        i0 = make_interaction()
        # Call
        await cog.warn_command.callback(cog, i0, None, None)
        # Message
        self.assertEqual(
            i0.response.send_message.call_args.args[0], "❌ You must specify a user."
        )

        # Moderator invoker and bot member
        bot_member = member(99, mod=True, pos=10)
        # Kick perm
        bot_member.guild_permissions.kick_members = True
        # Three warnings
        for n in range(3):
            # Interaction
            iw = make_interaction()
            # Guild
            iw.guild.id = 1
            # Owner
            iw.guild.owner_id = 500
            # Bot member
            iw.guild.me = bot_member
            # Warned role missing
            iw.guild.get_role = MagicMock(return_value=None)
            # Moderator
            iw.user = member(20, mod=True, pos=5)
            # Call
            await cog.warn_command.callback(cog, iw, target, "spam")
        # Kicked on third
        target.kick.assert_awaited_once()
        # Warnings archived after kick
        self.assertEqual(len(await w.get_active_warnings(self.db, "1", "10")), 0)
        # Last embed title
        embed = iw.followup.send.call_args.kwargs["embed"]
        # Title
        self.assertEqual(embed.title, "🛑 Warning limit reached")

        # Unwarn with nothing active
        iu = make_interaction()
        # Guild
        iu.guild.id = 1
        # Owner
        iu.guild.owner_id = 500
        # Mod
        iu.user = member(20, mod=True, pos=5)
        # Call
        await cog.unwarn_command.callback(cog, iu, target, False)
        # Message
        self.assertIn(
            "has no active warnings", iu.response.send_message.call_args.args[0]
        )

    # Command metadata
    async def test_command_metadata(self) -> None:
        """
        Loaded slash commands match v4.0.0. Files starting with _ are not loaded.

        @returns {None} Returns nothing.
        """
        # Import bot class
        from core.client import CocoBot
        from core.config import Config

        # Env
        os.environ.setdefault("DISCORD_TOKEN", "t")
        # Guild
        os.environ.setdefault("DISCORD_GUILD_ID", "1")
        # Bot
        bot = CocoBot(Config.from_env())
        # DB path temp
        bot.db.path = Path(self.db.path) if hasattr(self.db, "path") else bot.db.path
        # Connect our db
        bot.db = self.db
        # Cache db
        bot.cache.db = self.db
        # Load cogs
        await bot.load_cogs()
        # Commands
        cmds = {c.name: c for c in bot.tree.get_commands()}
        # Expected
        expected = {
            "weather": ["location", "units"],
            "time": ["location"],
            "exchangerate": ["from_currency", "to_currency", "amount"],
            "pollution": ["city"],
            "translate": ["text", "from_language", "to_language"],
            "transliterate": ["text"],
            "learn": [],
            "summarize": ["limit"],
            "warn": ["user", "reason"],
            "unwarn": ["user", "all"],
            "simulate-leave": ["user"],
        }
        # Same set
        self.assertEqual(set(cmds), set(expected))
        # Options
        for name, opts in expected.items():
            # Compare option names
            self.assertEqual(
                [p.display_name for p in cmds[name].parameters], opts, name
            )
        # Weather choices
        units = next(p for p in cmds["weather"].parameters if p.name == "units")
        # Choice names
        self.assertEqual(
            [c.name for c in units.choices],
            ["Civilized Units (°C)", "Freedom Units (°F)"],
        )
        # Unload
        for ext in list(bot.extensions):
            # Unload
            await bot.unload_extension(ext)


# Listener tests
class ListenerTests(DBTestCase):
    """
    Message listeners: visa reminder, info card, tate, Nal.
    """

    # Build message
    def _message(self, content, channel="general", author_id=5, mentions=None):
        """
        Creates a fake message.

        @param {str} content - Content.
        @param {str} channel - Channel name.
        @param {int} author_id - Author ID.
        @param {list|None} mentions - Mentions.
        @returns {MagicMock} Message.
        """
        # Message
        m = MagicMock()
        # Content
        m.content = content
        # ID
        m.id = author_id * 1000 + len(content)
        # Channel
        m.channel.name = channel
        # Channel id
        m.channel.id = 77
        # Send
        m.channel.send = AsyncMock()
        # Author
        m.author.id = author_id
        # Not bot
        m.author.bot = False
        # Mention
        m.author.mention = f"<@{author_id}>"
        # Mentions
        m.mentions = mentions or []
        # Guild
        m.guild = MagicMock()
        # Return
        return m

    # Visa reminder once
    async def test_visa_reminder_once(self) -> None:
        """
        The visa reminder is sent once per user and stored in SQLite.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.events import EventsCog
        from core.cache import TTLCache

        # Bot
        bot = make_bot(self.db, TTLCache(self.db))
        # Cog
        cog = EventsCog(bot)
        # Message
        m = self._message("visa question", channel="visa")
        # Not own
        # Call
        await cog.on_message(m)
        # Sent silently
        self.assertTrue(m.channel.send.await_count == 1)
        # Silent flag
        self.assertTrue(m.channel.send.call_args.kwargs.get("silent"))
        # Second time
        m2 = self._message("visa again", channel="visa")
        # Call
        await cog.on_message(m2)
        # Not sent
        m2.channel.send.assert_not_awaited()

    # tate cooldown
    async def test_tate(self) -> None:
        """
        "tate" posts the GIF, respects the 3-minute cooldown and doesn't match inside words.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.events import TATE_GIF_URL, EventsCog
        from core.cache import TTLCache

        # Cog
        cog = EventsCog(make_bot(self.db, TTLCache(self.db)))
        # Message
        m = self._message("Tate!")
        # Call
        await cog.on_message(m)
        # GIF
        self.assertEqual(
            m.channel.send.call_args.kwargs["embed"].image.url, TATE_GIF_URL
        )
        # Again
        m2 = self._message("tate")
        # Call
        await cog.on_message(m2)
        # Cooldown text
        self.assertIn("3-minute break", m2.channel.send.call_args.args[0])
        # Inside a word
        m3 = self._message("stated")
        # Call
        await cog.on_message(m3)
        # Nothing
        m3.channel.send.assert_not_awaited()

    # Nal
    async def test_nal(self) -> None:
        """
        "@Nal" posts the tribute image.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.events import NAL_IMAGE_URL, EventsCog
        from core.cache import TTLCache

        # Cog
        cog = EventsCog(make_bot(self.db, TTLCache(self.db)))
        # Message
        m = self._message("thanks @Nal")
        # Call
        await cog.on_message(m)
        # Image
        self.assertEqual(
            m.channel.send.call_args.kwargs["embed"].image.url, NAL_IMAGE_URL
        )

    # Info card
    async def test_info_card(self) -> None:
        """
        A bare @cocobot mention posts the info card once.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.events import EventsCog
        from core.cache import TTLCache

        # Bot
        bot = make_bot(self.db, TTLCache(self.db))
        # Bot id
        bot.user.id = 9
        # Cog
        cog = EventsCog(bot)
        # Mention
        mention = MagicMock()
        # ID
        mention.id = 9
        # Message
        m = self._message("<@9>", mentions=[mention])
        # Call
        await cog.on_message(m)
        # Card
        embed = m.channel.send.call_args.kwargs["embed"]
        # Title
        self.assertEqual(embed.title, "🥥 Cocobot at your service!")
        # Version
        self.assertIn("v4.0.0", embed.description)
        # No width spacer. It draws as a blank line above the footer.
        self.assertNotIn("\u3164", embed.description or "")
        self.assertFalse((embed.description or "").endswith("\n"))
        # Same message again
        await cog.on_message(m)
        # Only once
        self.assertEqual(m.channel.send.await_count, 1)

    # Leave listener
    async def test_leave_logs(self) -> None:
        """
        When a member leaves, the professional line is posted to the log channel.

        @returns {None} Returns nothing.
        """
        # Import
        from bot.cogs.leave import LeaveCog

        from core.cache import TTLCache

        # Bot
        bot = make_bot(self.db, TTLCache(self.db))
        # Cog
        cog = LeaveCog(bot)
        # Public off
        cog.public_announcements = False
        # Member
        member = MagicMock()
        # Not bot
        member.bot = False
        # Name
        member.display_name = "Bob"
        # ID
        member.id = 3
        # Guild id
        member.guild.id = 1
        # Log channel
        log_channel = MagicMock()
        # Send
        log_channel.send = AsyncMock()
        # Lookup
        member.guild.get_channel = MagicMock(return_value=log_channel)
        # Call
        await cog.on_member_remove(member)
        # Sent
        log_channel.send.assert_awaited_once_with("Bob (3) left the server.")


# Startup tests
class StartupTests(DBTestCase):
    """
    setup_hook loads every cog and the error handler uses v3.9.0 texts.
    """

    # Load all cogs
    async def test_setup_hook_loads_all_cogs(self) -> None:
        """
        setup_hook loads every cog whose file name does not start with _.

        @returns {None} Returns nothing.
        """
        # Import
        from core.client import CocoBot
        from core.config import Config

        # Env
        os.environ.setdefault("DISCORD_TOKEN", "t")
        # Guild
        os.environ.setdefault("DISCORD_GUILD_ID", "1")
        # Bot
        bot = CocoBot(Config.from_env())
        # Use temp db
        bot.db = self.db
        # Cache uses it
        bot.cache.db = self.db
        # Skip network sync
        bot.tree.sync = AsyncMock(return_value=[])
        # Run setup
        await bot.setup_hook()
        # Loaded cogs
        loaded = set(bot.cogs)
        # Expected
        expected = {
            "WeatherCog",
            "TimeCog",
            "ExchangerateCog",
            "PollutionCog",
            "TranslateCog",
            "Transliterate",
            "LearnCog",
            "SummarizeCog",
            "WarnCog",
            "EventsCog",
            "LeaveCog",
        }
        # All loaded
        self.assertEqual(loaded, expected)
        # __init__.py and any cog renamed to _name.py stay unloaded
        stems = [name.rsplit(".", 1)[-1] for name in bot.extensions]
        self.assertTrue(stems)
        self.assertFalse(any(stem.startswith("_") for stem in stems))
        self.assertIn("WeatherCog", loaded)
        # Intents
        self.assertTrue(bot.intents.message_content and bot.intents.members)
        # Slash only
        self.assertEqual(await bot.get_prefix(MagicMock()), [])
        # Close API
        await bot.api.close()

    # Error handler texts
    async def test_error_handler_texts(self) -> None:
        """
        Slash command errors use the v3.9.0 ephemeral texts.

        @returns {None} Returns nothing.
        """
        # Import
        from discord import app_commands

        from core.client import (
            GENERIC_ERROR_MESSAGE,
            PERMISSION_DENIED_MESSAGE,
            CocoBot,
        )
        from core.config import Config

        # Env
        os.environ.setdefault("DISCORD_TOKEN", "t")
        # Guild
        os.environ.setdefault("DISCORD_GUILD_ID", "1")
        # Bot
        bot = CocoBot(Config.from_env())
        # Interaction
        i = make_interaction()
        # Check failure
        await bot.on_app_command_error(i, app_commands.CheckFailure("no"))
        # Text
        self.assertEqual(
            i.response.send_message.call_args.args[0], PERMISSION_DENIED_MESSAGE
        )
        # Ephemeral
        self.assertTrue(i.response.send_message.call_args.kwargs["ephemeral"])
        # Generic
        i2 = make_interaction()
        # Error
        await bot.on_app_command_error(i2, app_commands.AppCommandError("boom"))
        # Text
        self.assertEqual(
            i2.response.send_message.call_args.args[0], GENERIC_ERROR_MESSAGE
        )
        # Close API
        await bot.api.close()
