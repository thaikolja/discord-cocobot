#!/usr/bin/env python3
"""
core.cache - SQLite TTL cache for API responses (replaces the Redis/DB cache of older bots)

WHAT THIS FILE DOES:
  Stores text values (usually JSON) under a key with an expiry time in the SQLite
  table cache_entries. Entries that are older than their TTL are treated as missing.
  No Redis server is needed.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. CocoBot creates bot.cache and the table comes from bot/db/schema.sql.
  - CAN:  Cache API answers: await bot.cache.set("weather:bangkok:metric", json, 600)
  - CAN:  Read them back: data = await bot.cache.get("weather:bangkok:metric")  # None if missing/expired
  - CAN:  Delete one key with await bot.cache.delete(key) or everything with await bot.cache.clear().
  - CAN:  Set CACHE_ENABLED=false in .env to switch the cache off (get() then always returns None).

AVAILABLE VARIABLES / EXPORTS:
  TTLCache(db, enabled=True)   - the cache, attached as bot.cache
  await cache.get(key)        - str | None
  await cache.set(key, value, ttl_seconds=600)
  await cache.delete(key)
  await cache.clear()
  await cache.purge_expired() - removes expired rows

EXAMPLE:
  cached = await self.bot.cache.get("time:bangkok")
  if cached is None:
      cached = json.dumps(await fetch_time())
      await self.bot.cache.set("time:bangkok", cached, 600)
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

# Grab logging to report cache problems without crashing the bot
import logging

# Grab time to compute expiry timestamps
import time

# Grab the SQLite wrapper for the type hint
from core.database import Database

# Get a logger for this module
logger = logging.getLogger("cocobot.cache")


# Define the SQLite based TTL cache
class TTLCache:
    """
    A tiny key/value cache with expiry, stored in the SQLite table cache_entries.

    Cache failures are logged and treated as a cache miss, so a broken cache never breaks a command.
    """

    # Define the constructor
    def __init__(self, db: Database, enabled: bool = True) -> None:
        """
        Remembers the database and whether caching is enabled.

        @param {Database} db - The connected SQLite database (bot.db).
        @param {bool} enabled - If False, get() always returns None and set() does nothing.
        """
        # Store the database
        self.db = db
        # Store whether the cache is switched on
        self.enabled = enabled

    # Define reading a cached value
    async def get(self, key: str) -> str | None:
        """
        Returns the cached value for a key, or None if it is missing, expired or the cache is disabled.

        @param {str} key - The cache key, e.g. "weather:bangkok:metric".
        @returns {str|None} The stored text, or None.
        """
        # If the cache is off, pretend nothing is cached
        if not self.enabled:
            # Return a miss
            return None
        # Try to read the row from SQLite
        try:
            # Look up the key
            row = await self.db.fetchone(
                "SELECT value, expires_at FROM cache_entries WHERE cache_key = ?",
                (key,),
            )
        # Catch database problems and treat them as a miss
        except RuntimeError as error:
            # Log the problem with a hint
            logger.warning(
                "Cache read failed for %r: %s. Check the cache_entries table in bot/db/schema.sql.",
                key,
                error,
            )
            # Return a miss
            return None
        # If there is no row, it's a miss
        if row is None:
            # Return a miss
            return None
        # If the row has expired, delete it and report a miss
        if float(row["expires_at"]) <= time.time():
            # Remove the stale row
            await self.delete(key)
            # Return a miss
            return None
        # Return the stored value
        return str(row["value"])

    # Define writing a cached value
    async def set(self, key: str, value: str, ttl_seconds: int = 600) -> None:
        """
        Stores a value under a key for ttl_seconds seconds, replacing any older value.

        @param {str} key - The cache key.
        @param {str} value - The text to store (e.g. a JSON string).
        @param {int} ttl_seconds - How long the value stays valid (default 600 = 10 minutes).
        @returns {None} Returns nothing.
        """
        # If the cache is off, don't store anything
        if not self.enabled:
            # Nothing to do
            return
        # Compute the moment when the entry expires
        expires_at = time.time() + ttl_seconds
        # Try to insert or replace the row
        try:
            # Upsert the cache entry
            await self.db.execute(
                "INSERT INTO cache_entries (cache_key, value, expires_at) VALUES (?, ?, ?) "
                "ON CONFLICT(cache_key) DO UPDATE SET value = excluded.value, expires_at = excluded.expires_at",
                (key, value, expires_at),
            )
        # Catch database problems; caching is only an optimisation
        except RuntimeError as error:
            # Log the problem
            logger.warning(
                "Cache write failed for %r: %s. Check the cache_entries table in bot/db/schema.sql.",
                key,
                error,
            )

    # Define deleting one key
    async def delete(self, key: str) -> None:
        """
        Removes one key from the cache.

        @param {str} key - The cache key to remove.
        @returns {None} Returns nothing.
        """
        # Try to delete the row
        try:
            # Delete the key
            await self.db.execute(
                "DELETE FROM cache_entries WHERE cache_key = ?", (key,)
            )
        # Catch database problems
        except RuntimeError as error:
            # Log the problem
            logger.warning("Cache delete failed for %r: %s.", key, error)

    # Define clearing the whole cache
    async def clear(self) -> None:
        """
        Removes every cached value.

        @returns {None} Returns nothing.
        """
        # Try to empty the table
        try:
            # Delete all rows
            await self.db.execute("DELETE FROM cache_entries")
        # Catch database problems
        except RuntimeError as error:
            # Log the problem
            logger.warning("Cache clear failed: %s.", error)

    # Define removing expired rows
    async def purge_expired(self) -> None:
        """
        Deletes all rows whose expiry time has passed (called once on startup).

        @returns {None} Returns nothing.
        """
        # Try to delete expired rows
        try:
            # Delete rows that expired before now
            await self.db.execute(
                "DELETE FROM cache_entries WHERE expires_at <= ?", (time.time(),)
            )
        # Catch database problems
        except RuntimeError as error:
            # Log the problem
            logger.warning(
                "Cache cleanup failed: %s. Check the cache_entries table in bot/db/schema.sql.",
                error,
            )
