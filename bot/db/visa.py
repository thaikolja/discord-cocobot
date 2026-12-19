#!/usr/bin/env python3
"""
bot.db.visa - SQLite queries for the #visa nationality reminder

WHAT THIS FILE DOES:
  Remembers which users already got the friendly "mention your nationality" reminder
  in the #visa channel, so each user only gets it once (table visa_reminders).

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. The table is created from bot/db/schema.sql.
  - CAN:  Reset a user's reminder with await reset_visa_reminder(db, user_id).

AVAILABLE VARIABLES / EXPORTS:
  await has_been_reminded_about_visa(db, user_discord_id) -> bool
  await mark_user_as_reminded_about_visa(db, user_discord_id)
  await reset_visa_reminder(db, user_id) -> bool

EXAMPLE:
  if not await has_been_reminded_about_visa(self.bot.db, str(message.author.id)):
      ...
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

# Grab the database wrapper type
from core.database import Database


# Define checking whether a user was reminded
async def has_been_reminded_about_visa(db: Database, user_discord_id: str) -> bool:
    """
    Checks if a user has been reminded about mentioning nationality in the visa channel.

    @param {Database} db - The connected database.
    @param {str} user_discord_id - The user's Discord ID as text.
    @returns {bool} True if a reminder row exists.
    """
    # Look for a row for this user
    row = await db.fetchone(
        "SELECT 1 FROM visa_reminders WHERE user_discord_id = ?",
        (str(user_discord_id),),
    )
    # A row means the user was already reminded
    return row is not None


# Define marking a user as reminded
async def mark_user_as_reminded_about_visa(db: Database, user_discord_id: str) -> None:
    """
    Marks a user as reminded about mentioning nationality in the visa channel.

    @param {Database} db - The connected database.
    @param {str} user_discord_id - The user's Discord ID as text.
    @returns {None} Returns nothing.
    """
    # Insert the reminder, ignoring duplicates
    await db.execute(
        "INSERT OR IGNORE INTO visa_reminders (user_discord_id, reminded_at) VALUES (?, datetime('now'))",
        (str(user_discord_id),),
    )


# Define resetting a user's reminder (same as Cocobot.reset_visa_reminder_for_user in v3.9.0)
async def reset_visa_reminder(db: Database, user_id: str) -> bool:
    """
    Deletes the visa reminder of a user so they can be reminded again.

    @param {Database} db - The connected database.
    @param {str} user_id - The user's Discord ID as text.
    @returns {bool} True if a reminder was deleted, False if there was none.
    """
    # Check whether a reminder exists
    if not await has_been_reminded_about_visa(db, user_id):
        # Nothing to reset
        return False
    # Delete the reminder
    await db.execute(
        "DELETE FROM visa_reminders WHERE user_discord_id = ?", (str(user_id),)
    )
    # Report that it was deleted
    return True
