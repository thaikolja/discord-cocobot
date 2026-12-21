#!/usr/bin/env python3
"""
bot.utils.messages - user-facing text constants shared by cocobot features

WHAT THIS FILE DOES:
  Keeps the standard cocobot error prefix in one place so every command shows the
  same coconut error text as cocobot v3.9.0.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Import ERROR_MESSAGE and put it in front of your own error texts.
  - CAN:  Change the text here if the bot's error style should change everywhere.

AVAILABLE VARIABLES / EXPORTS:
  ERROR_MESSAGE - "🥥 Oops, something's cracked, and it's **not** the coconut!"

EXAMPLE:
  await interaction.response.send_message(f"{ERROR_MESSAGE} Invalid currency codes.")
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

# The standard error prefix used by cocobot v3.9.0 in user-facing error messages
ERROR_MESSAGE: str = "🥥 Oops, something's cracked, and it's **not** the coconut!"
