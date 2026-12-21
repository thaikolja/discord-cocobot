#!/usr/bin/env python3
"""
core.cache - TTL cache for API responses

WHAT THIS FILE DOES:
  Stores text values (usually JSON) under a key with an expiry time.
  When REDIS_URL is set, the values live in Redis and Redis expires them.
  When REDIS_URL is empty, they live in the SQLite table cache_entries.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. CocoBot creates bot.cache and the table comes from bot/db/schema.sql.
  - CAN:  Cache API answers: await bot.cache.set("weather:bangkok:metric", json, 600)
  - CAN:  Read them back: data = await bot.cache.get("weather:bangkok:metric")  # None if missing/expired
  - CAN:  Delete one key with await bot.cache.delete(key) or everything with await bot.cache.clear().
  - CAN:  Set CACHE_ENABLED=false in .env to switch the cache off (get() then always returns None).

AVAILABLE VARIABLES / EXPORTS:
  TTLCache(db, enabled=True, redis_url="")  - the cache, attached as bot.cache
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

# Grab the async Redis client. Used only when REDIS_URL is set.
from redis.asyncio import Redis

# Grab the error type so a down Redis is a cache miss, not a crashed command
from redis.exceptions import RedisError

# Get a logger for this module
logger = logging.getLogger("cocobot.cache")


# Define the SQLite based TTL cache
class TTLCache:
    """
    A tiny key/value cache with expiry.

    Redis is used when redis_url is set. Otherwise values live in the SQLite table cache_entries.
    Cache failures are logged and treated as a cache miss, so a broken cache never breaks a command.
    """

    # Define the constructor
    def __init__(
        self,
        db: Database,
        enabled: bool = True,
        redis_url: str = "",
        redis_client: Redis | None = None,
    ) -> None:
        """
        Remembers the database, whether caching is enabled, and the optional Redis client.

        @param {Database} db - The connected SQLite database (bot.db). Used when redis_url is empty.
        @param {bool} enabled - If False, get() always returns None and set() does nothing.
        @param {str} redis_url - Redis URL. Empty keeps the SQLite cache.
        @param {Redis|None} redis_client - An already built client. Tests pass a fake here.
        """
        # Store the database
        self.db = db
        # Store whether the cache is switched on
        self.enabled = enabled
        # Store the URL so logs can say Redis is configured without printing a password
        self.redis_url = redis_url
        # Use the injected client, or open one from the URL
        if redis_client is not None:
            # Test double or a client the caller already owns
            self._redis = redis_client
        elif redis_url:
            # decode_responses so get() returns str, matching the SQLite cache
            self._redis = Redis.from_url(redis_url, decode_responses=True)
        else:
            # No Redis. The SQLite methods below are the cache.
            self._redis = None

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
        # Redis owns expiry itself
        if self._redis is not None:
            # Read the prefixed key
            return await self._redis_get(key)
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
        # Redis owns expiry itself
        if self._redis is not None:
            # Write the prefixed key
            await self._redis_set(key, value, ttl_seconds)
            # Done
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
        # Redis path
        if self._redis is not None:
            # Remove the prefixed key
            await self._redis_delete(key)
            # Done
            return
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
        # Redis path. Only cocobot keys, so a shared database is not wiped.
        if self._redis is not None:
            # Delete every prefixed key
            await self._redis_clear()
            # Done
            return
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
        Deletes SQLite rows whose expiry time has passed (called once on startup).

        Redis expires its own keys. This method only checks that Redis answers.

        @returns {None} Returns nothing.
        """
        # Redis does not need a table sweep
        if self._redis is not None:
            # Confirm the server is up. A failure is logged and commands still run.
            try:
                # PING
                await self._redis.ping()
                # Say which cache is active. The URL can contain a password, so do not print it.
                logger.info("API cache is Redis")
            # A down Redis must not stop startup
            except (RedisError, OSError) as error:
                # Log it
                logger.warning(
                    "Redis cache ping failed: %s. Commands still run; cached API calls miss until Redis answers.",
                    error,
                )
            # Nothing to delete here
            return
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

    # Define the Redis key prefix
    def _redis_key(self, key: str) -> str:
        """
        Prefixes a cache key so clear() cannot delete unrelated Redis keys.

        @param {str} key - The cache key used by a cog.
        @returns {str} The key stored in Redis.
        """
        # One namespace for this bot
        return f"cocobot:{key}"

    # Define a Redis read
    async def _redis_get(self, key: str) -> str | None:
        """
        Reads one key from Redis.

        @param {str} key - The cache key.
        @returns {str|None} The stored text, or None on a miss or a Redis error.
        """
        # Try the server
        try:
            # GET
            value = await self._redis.get(self._redis_key(key))
        # A down Redis is a miss
        except (RedisError, OSError) as error:
            # Log it
            logger.warning("Redis read failed for %r: %s.", key, error)
            # Miss
            return None
        # Missing key
        if value is None:
            # Miss
            return None
        # decode_responses already returns str
        return str(value)

    # Define a Redis write
    async def _redis_set(self, key: str, value: str, ttl_seconds: int) -> None:
        """
        Stores one key in Redis with a TTL. A non-positive TTL deletes the key.

        @param {str} key - The cache key.
        @param {str} value - The text to store.
        @param {int} ttl_seconds - Lifetime in seconds.
        @returns {None} Returns nothing.
        """
        # The name in Redis
        name = self._redis_key(key)
        # Try the server
        try:
            # An already-expired write must not linger
            if ttl_seconds <= 0:
                # Drop it
                await self._redis.delete(name)
                # Done
                return
            # SET with expiry. setex rejects a zero TTL.
            await self._redis.set(name, value, ex=int(ttl_seconds))
        # Caching is only an optimisation
        except (RedisError, OSError) as error:
            # Log it
            logger.warning("Redis write failed for %r: %s.", key, error)

    # Define a Redis delete
    async def _redis_delete(self, key: str) -> None:
        """
        Removes one key from Redis.

        @param {str} key - The cache key.
        @returns {None} Returns nothing.
        """
        # Try the server
        try:
            # DEL
            await self._redis.delete(self._redis_key(key))
        # Log and continue
        except (RedisError, OSError) as error:
            # Log it
            logger.warning("Redis delete failed for %r: %s.", key, error)

    # Define a Redis clear of this bot's keys
    async def _redis_clear(self) -> None:
        """
        Removes every cocobot:* key. Other keys in the same database stay.

        @returns {None} Returns nothing.
        """
        # Try the server
        try:
            # SCAN so a large cache does not block Redis
            async for name in self._redis.scan_iter(match="cocobot:*", count=100):
                # Delete one key
                await self._redis.delete(name)
        # Log and continue
        except (RedisError, OSError) as error:
            # Log it
            logger.warning("Redis clear failed: %s.", error)

    # Define closing the Redis connection
    async def close(self) -> None:
        """
        Closes the Redis client. SQLite is closed with the database.

        @returns {None} Returns nothing.
        """
        # Nothing to close
        if self._redis is None:
            # Done
            return
        # Try to close
        try:
            # redis-py 5 uses aclose
            await self._redis.aclose()
        # Log and continue
        except (RedisError, OSError, AttributeError) as error:
            # Log it
            logger.warning("Error while closing Redis: %s.", error)
