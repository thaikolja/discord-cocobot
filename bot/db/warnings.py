#!/usr/bin/env python3
"""
bot.db.warnings - SQLite queries for the moderator warning system (/warn, /unwarn)

WHAT THIS FILE DOES:
  Stores and reads warnings in the warning_entries table, exactly like the
  SQLAlchemy DatabaseManager of cocobot v3.9.0 did: warnings are counted per
  server and member, cleared warnings are archived (is_active = 0), and
  "/unwarn ... all:True" deletes every row.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. The table is created from bot/db/schema.sql.
  - CAN:  Use these functions in your own moderation cogs.
  - CAN:  Add more queries, e.g. a warning history per member.

AVAILABLE VARIABLES / EXPORTS:
  await get_active_warnings(db, guild_id, user_id) -> list[sqlite3.Row]
  await create_warning_entry(db, guild_id, user_id, username, moderator_id, moderator_name, reason) -> sqlite3.Row
  await clear_active_warnings(db, guild_id, user_id)
  await clear_all_warnings(db) -> int

EXAMPLE:
  active = await get_active_warnings(self.bot.db, str(guild.id), str(member.id))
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

# Grab sqlite3 for the row type hint
import sqlite3

# Grab the database wrapper type
from core.database import Database

# The maximum number of active warnings before a kick (kept in sync with WarnCog.MAX_WARNINGS)
MAX_WARNINGS = 3


# Define reading the active warnings of a member
async def get_active_warnings(
    db: Database, guild_id: str, user_id: str
) -> list[sqlite3.Row]:
    """
    Returns the active warnings for a user in a guild, oldest first.

    @param {Database} db - The connected database (bot.db).
    @param {str} guild_id - The server ID as text.
    @param {str} user_id - The member ID as text.
    @returns {list<sqlite3.Row>} The active warning rows.
    """
    # Query active warnings ordered like v3.9.0 (created_at, then id)
    return await db.fetchall(
        "SELECT * FROM warning_entries WHERE guild_id = ? AND user_id = ? AND is_active = 1 "
        "ORDER BY created_at ASC, id ASC",
        (str(guild_id), str(user_id)),
    )


# Define creating a warning
async def create_warning_entry(
    db: Database,
    guild_id: str,
    user_id: str,
    username: str,
    moderator_id: str,
    moderator_name: str,
    reason: str | None,
) -> sqlite3.Row:
    """
    Creates a warning entry and assigns its warning number in the active cycle.

    @param {Database} db - The connected database.
    @param {str} guild_id - The server ID as text.
    @param {str} user_id - The warned member ID as text.
    @param {str} username - Display name of the warned member.
    @param {str} moderator_id - ID of the moderator as text.
    @param {str} moderator_name - Display name of the moderator.
    @param {str|None} reason - The warning reason.
    @returns {sqlite3.Row} The newly inserted warning row (with warning_number).
    """
    # Count the currently active warnings
    active_warnings = await get_active_warnings(db, guild_id, user_id)
    # The new number is one more, capped at 3
    warning_number = min(len(active_warnings) + 1, MAX_WARNINGS)
    # Insert the warning
    row_id = await db.execute(
        "INSERT INTO warning_entries (guild_id, user_id, username, moderator_id, moderator_name, reason, "
        "warning_number, triggered_kick, is_active) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)",
        (
            str(guild_id),
            str(user_id),
            username,
            str(moderator_id),
            moderator_name,
            reason,
            warning_number,
            1 if warning_number >= MAX_WARNINGS else 0,
        ),
    )
    # Read the inserted row back
    row = await db.fetchone("SELECT * FROM warning_entries WHERE id = ?", (row_id,))
    # Return it
    return row


# Define archiving a member's active warnings
async def clear_active_warnings(db: Database, guild_id: str, user_id: str) -> None:
    """
    Archives (deactivates) the active warnings of a user, e.g. after a kick or /unwarn.

    @param {Database} db - The connected database.
    @param {str} guild_id - The server ID as text.
    @param {str} user_id - The member ID as text.
    @returns {None} Returns nothing.
    """
    # Mark all active warnings of this member as inactive (history stays)
    await db.execute(
        "UPDATE warning_entries SET is_active = 0 WHERE guild_id = ? AND user_id = ? AND is_active = 1",
        (str(guild_id), str(user_id)),
    )


# Define wiping the whole warning table
async def clear_all_warnings(db: Database) -> int:
    """
    Deletes every warning row in the database and returns how many rows were removed.

    @param {Database} db - The connected database.
    @returns {int} The number of deleted rows.
    """
    # Count the rows first, because execute() returns the last inserted id, not the row count
    row = await db.fetchone("SELECT COUNT(*) AS n FROM warning_entries")
    # Remember the count
    deleted = int(row["n"]) if row is not None else 0
    # Delete every warning
    await db.execute("DELETE FROM warning_entries")
    # Return how many were removed
    return deleted
