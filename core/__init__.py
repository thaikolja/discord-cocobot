#!/usr/bin/env python3
"""
core - internal foundation of cocobot

WHAT THIS FILE DOES:
  Marks core/ as a Python package and holds the template version.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. core/ usually stays unchanged when you build a new bot.
  - CAN:  Import helpers from core in your own code, e.g. `from core.embeds import success_embed`.

AVAILABLE VARIABLES / EXPORTS:
  __version__        - version of the starter template
  core.config        - Config (reads .env)
  core.logger        - setup_logger() with secret redaction
  core.client        - CocoBot
  core.database      - Database (SQLite)
  core.api           - APIClient (REST)
  core.embeds        - info/success/warning/error_embed()
  core.llm           - get_llm() (Google, DeepSeek, Custom)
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

# Keep the version of the starter template in one central place
__version__ = "4.0.0"
