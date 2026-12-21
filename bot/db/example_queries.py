#!/usr/bin/env python3
"""
bot.db.example_queries - example SQLite queries for the greetings table

WHAT THIS FILE DOES:
  Shows how to keep SQL out of your cogs: one async function per query, using core.database.Database.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. Template queries for the greetings table.
  - CAN:  Add your own query functions here or in a new file in bot/db/.
  - CAN:  Always use ? placeholders for values (never f-strings) to avoid SQL injection.

AVAILABLE VARIABLES / EXPORTS:
  await save_greeting(db, user_id, username) -> int   - returns the new row ID
  await count_greetings(db) -> int

EXAMPLE:
  from bot.db.example_queries import count_greetings
  total = await count_greetings(self.bot.db)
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

# Grab the database wrapper from the core for the type hint
from core.database import Database


# Define a function that saves a greeting
async def save_greeting(db: Database, user_id: int, username: str) -> int:
    """
    Saves a greeting in the greetings table.

    @param {Database} db - The bot's database (self.bot.db).
    @param {int} user_id - The Discord ID of the user.
    @param {str} username - The name of the user.
    @returns {int} The ID of the newly saved row.
    @raises {RuntimeError} If the SQL statement fails (e.g. the table is missing).
    """
    # Insert the greeting, using "?" placeholders to prevent SQL injection
    return await db.execute(
        "INSERT INTO greetings (user_id, username) VALUES (?, ?)", (user_id, username)
    )


# Define a function that counts all greetings
async def count_greetings(db: Database) -> int:
    """
    Counts how many greetings are stored.

    @param {Database} db - The bot's database (self.bot.db).
    @returns {int} The number of stored greetings.
    @raises {RuntimeError} If the SQL query fails (e.g. the table is missing).
    """
    # Query the number of rows
    row = await db.fetchone("SELECT COUNT(*) AS total FROM greetings")
    # Return the count (or 0 if nothing came back)
    return int(row["total"]) if row is not None else 0
