#!/usr/bin/env python3
"""
core.database - async SQLite wrapper (aiosqlite)

WHAT THIS FILE DOES:
  Opens the SQLite database from DATABASE_PATH, turns on WAL mode and
  foreign keys, and runs bot/db/schema.sql automatically on startup.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. CocoBot creates and connects self.db for you.
  - CAN:  Use self.bot.db in cogs: execute(), fetchone(), fetchall().
  - CAN:  Put your tables in bot/db/schema.sql and your queries in bot/db/.

AVAILABLE VARIABLES / EXPORTS:
  Database(path)                  - wrapper object (bot.db)
  await db.connect()              - open DB, apply schema
  await db.execute(sql, params)   - INSERT/UPDATE/DELETE, returns last row ID
  await db.fetchone(sql, params)  - one row (sqlite3.Row) or None
  await db.fetchall(sql, params)  - list of rows
  await db.close()                - close the connection
  SCHEMA_PATH                     - bot/db/schema.sql

EXAMPLE:
  row = await self.bot.db.fetchone("SELECT COUNT(*) AS total FROM greetings")
  print(row["total"])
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

# Grab the logging module to record database events
import logging

# Grab sqlite3 to recognise SQL errors and to use the Row type for results
import sqlite3

# Grab Iterable for the type hint of the parameters
from collections.abc import Iterable

# Grab Path to work with file paths cleanly
from pathlib import Path

# Grab Any for type hints where the type doesn't matter
from typing import Any

# Grab aiosqlite, the async library for SQLite
import aiosqlite

# Get the central logger of the bot
logger = logging.getLogger("cocobot.database")

# Remember the project's root folder (one level above core/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Remember where the bot's schema lives
SCHEMA_PATH = PROJECT_ROOT / "bot" / "db" / "schema.sql"


# Define the database class that manages one SQLite connection
class Database:
    """
    Small async wrapper around a SQLite database.

    Example:
        await db.execute("INSERT INTO greetings (user_id, username) VALUES (?, ?)", (1, "Kolja"))
        row = await db.fetchone("SELECT COUNT(*) AS total FROM greetings")
    """

    # Define the constructor that takes the path to the database
    def __init__(self, path: str | Path) -> None:
        """
        Remembers the path to the database but doesn't connect yet.

        @param {str|Path} path - Path to the SQLite file, e.g. "data/cocobot.db".
        """
        # Store the path as a Path object
        self.path = Path(path)
        # Remember that there is no connection yet
        self.connection: aiosqlite.Connection | None = None

    # Define the method that opens and prepares the database
    async def connect(self) -> None:
        """
        Opens the database, enables WAL mode, foreign keys, a 5 second busy timeout and
        NORMAL synchronous mode, and runs bot/db/schema.sql.

        @returns {None} Returns nothing.
        @raises {RuntimeError} If the database folder/file is not writable or schema.sql has a SQL error.
            The message says where to look and how to fix it.
        """
        # Check whether a connection already exists
        if self.connection is not None:
            # Nothing more to do then
            return

        # Try to create the folder and open the database file
        try:
            # Create the folder for the database if it doesn't exist yet
            self.path.parent.mkdir(parents=True, exist_ok=True)
            # Connect to the SQLite file (it gets created if needed)
            self.connection = await aiosqlite.connect(self.path)
            # Tell SQLite that results should be accessible like dictionaries
            self.connection.row_factory = sqlite3.Row
            # Turn on WAL mode, which handles concurrent reads and writes better
            await self.connection.execute("PRAGMA journal_mode=WAL;")
            # Turn on foreign key checks
            await self.connection.execute("PRAGMA foreign_keys=ON;")
            # Wait up to 5 seconds if another command is writing, instead of failing with "database is locked"
            await self.connection.execute("PRAGMA busy_timeout=5000;")
            # Use NORMAL sync mode: safe with WAL and faster than FULL
            await self.connection.execute("PRAGMA synchronous=NORMAL;")
        # Catch permission problems and other file system errors
        except (OSError, sqlite3.Error) as error:
            # Close a half-open connection so a later connect() can try again
            await self._discard_connection()
            # Stop with a clear message pointing to DATABASE_PATH and folder permissions
            raise RuntimeError(
                f"Could not open the SQLite database at {self.path}: {error}. Check DATABASE_PATH in .env and make sure the folder is writable (in Docker: ./data must be writable by the container user)."
            ) from error
        # Log that the database is open
        logger.info("SQLite database opened: %s", self.path)

        # Check whether there is a schema file
        if SCHEMA_PATH.is_file():
            # Read the whole schema as text
            schema = SCHEMA_PATH.read_text(encoding="utf-8")
            # Try to apply the schema
            try:
                # Run all SQL statements from the schema
                await self.connection.executescript(schema)
                # Save the changes permanently
                await self.connection.commit()
            # Catch SQL mistakes in the schema file
            except sqlite3.Error as error:
                # Close the connection so the bot doesn't keep a half-initialized database around
                await self._discard_connection()
                # Stop with a clear message naming the schema file
                raise RuntimeError(
                    f"Error in {SCHEMA_PATH}: {error}. Check the SQL in bot/db/schema.sql (missing commas, typos, wrong table names)."
                ) from error
            # Log that the schema was loaded
            logger.info("Database schema loaded: %s", SCHEMA_PATH)

    # Define a small helper that drops a broken connection
    async def _discard_connection(self) -> None:
        """
        Closes and forgets the connection after a failed connect(), ignoring close errors.

        @returns {None} Returns nothing.
        """
        # Check whether a connection was opened at all
        if self.connection is not None:
            # Try to close it, but don't let a close error hide the original problem
            try:
                # Close the broken connection
                await self.connection.close()
            # Ignore errors while closing
            except (sqlite3.Error, OSError) as error:
                # The original connect error matters more than this close error
                logger.debug(
                    "Ignoring error while discarding a broken SQLite connection: %s",
                    error,
                )
            # Forget the connection
            self.connection = None

    # Define a small helper that returns the open connection
    def _require_connection(self) -> aiosqlite.Connection:
        """
        Returns the open connection or raises an error if there is none.

        @returns {aiosqlite.Connection} The open database connection.
        @raises {RuntimeError} If connect() has not been called yet.
        """
        # Check whether there is no connection yet
        if self.connection is None:
            # Report that the database isn't connected
            raise RuntimeError(
                "The database is not connected. Call await db.connect() first (CocoBot does this in setup_hook)."
            )
        # Return the open connection
        return self.connection

    # Define the method for writing statements (INSERT, UPDATE, DELETE, CREATE)
    async def execute(self, query: str, params: Iterable[Any] = ()) -> int:
        """
        Runs a writing SQL statement and saves the change.

        @param {str} query - The SQL statement, using "?" placeholders.
        @param {Iterable} params - The values for the placeholders.
        @returns {int} The ID of the last inserted row (lastrowid).
        @raises {RuntimeError} If the database is not connected, or the SQL statement failed
            (the message includes the statement so you can find it).
        """
        # Get the open connection
        connection = self._require_connection()
        # Try to run the statement
        try:
            # Run the SQL statement with the parameters
            cursor = await connection.execute(query, tuple(params))
            # Save the change permanently
            await connection.commit()
        # Catch SQL mistakes like unknown tables or wrong column counts
        except sqlite3.Error as error:
            # Raise a clear error that shows the failing statement
            raise RuntimeError(
                f"SQLite error: {error}. Check this statement: {query!r} (does the table exist in bot/db/schema.sql? Do the ? placeholders match the parameters?)"
            ) from error
        # Remember the ID of the last inserted row
        last_id = cursor.lastrowid or 0
        # Close the cursor again
        await cursor.close()
        # Return the ID
        return last_id

    # Define the method that reads exactly one row
    async def fetchone(
        self, query: str, params: Iterable[Any] = ()
    ) -> sqlite3.Row | None:
        """
        Reads exactly one row from the database.

        @param {str} query - The SELECT query, using "?" placeholders.
        @param {Iterable} params - The values for the placeholders.
        @returns {sqlite3.Row|None} The found row, or None if there is none.
        @raises {RuntimeError} If the database is not connected, or the SQL query failed.
        """
        # Get the open connection
        connection = self._require_connection()
        # Try to run the query
        try:
            # Run the query with the parameters
            cursor = await connection.execute(query, tuple(params))
        # Catch SQL mistakes
        except sqlite3.Error as error:
            # Raise a clear error that shows the failing query
            raise RuntimeError(
                f"SQLite error: {error}. Check this query: {query!r} (does the table exist in bot/db/schema.sql?)"
            ) from error
        # Fetch the first result row
        row = await cursor.fetchone()
        # Close the cursor again
        await cursor.close()
        # Return the row (or None)
        return row

    # Define the method that reads all matching rows
    async def fetchall(
        self, query: str, params: Iterable[Any] = ()
    ) -> list[sqlite3.Row]:
        """
        Reads all matching rows from the database.

        @param {str} query - The SELECT query, using "?" placeholders.
        @param {Iterable} params - The values for the placeholders.
        @returns {list<sqlite3.Row>} A list of all found rows.
        @raises {RuntimeError} If the database is not connected, or the SQL query failed.
        """
        # Get the open connection
        connection = self._require_connection()
        # Try to run the query
        try:
            # Run the query with the parameters
            cursor = await connection.execute(query, tuple(params))
        # Catch SQL mistakes
        except sqlite3.Error as error:
            # Raise a clear error that shows the failing query
            raise RuntimeError(
                f"SQLite error: {error}. Check this query: {query!r} (does the table exist in bot/db/schema.sql?)"
            ) from error
        # Fetch all result rows
        rows = await cursor.fetchall()
        # Close the cursor again
        await cursor.close()
        # Return the list of rows
        return list(rows)

    # Define the method that cleanly closes the database
    async def close(self) -> None:
        """
        Closes the database connection if one is open. Safe to call more than once,
        and never raises, so shutdown always continues.

        @returns {None} Returns nothing.
        """
        # Check whether a connection is open at all
        if self.connection is None:
            # Nothing to close
            return
        # Try to close the connection
        try:
            # Close the connection
            await self.connection.close()
            # Log that the database was closed
            logger.info("SQLite database closed.")
        # Catch errors while closing
        except (sqlite3.Error, OSError) as error:
            # Log the problem but don't crash the shutdown
            logger.warning("Error while closing the SQLite database: %s", error)
        # Remember that there is no connection anymore, even if closing failed
        self.connection = None
