#!/usr/bin/env python3
"""
core.logger - logging to the console, logs/bot.log, and one file per run

WHAT THIS FILE DOES:
  Sets up the central logger 'cocobot'. INFO lines are gray on the console.
  The rotating file logs/bot.log (5 MB x 3 backups) keeps the same marks.
  Each run also creates logs/YYYY-MM-DD_HH-MM-SS_<6 hex characters>.log.
  Files in logs/ keep warnings and errors only. The console still shows INFO.
  The run file is plain text: no color and no marks. Each line adds the process,
  the thread, and the source location, and a header records when the run started.
  A filter replaces configured secrets with '***' if they ever get logged.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing. main.py calls setup_logger() for you.
  - CAN:  Get a logger in your own file: `logger = logging.getLogger("cocobot.my_module")`.
  - CAN:  Change the log level with LOG_LEVEL in .env (DEBUG, INFO, WARNING, ERROR).

AVAILABLE VARIABLES / EXPORTS:
  setup_logger(level='INFO')  - returns the central logger
  SecretRedactionFilter       - the logging filter that hides secrets
  LOG_DIR                     - the logs/ folder

EXAMPLE:
  import logging
  logger = logging.getLogger("cocobot.cogs.weather")
  logger.info("Weather cog started")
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

# Grab Python's logging module
import logging

# Grab os so we can read the configured secrets and the process id
import os

# Grab platform so the run file can record the interpreter
import platform

# Grab re to strip terminal color codes from the run file
import re

# Grab secrets for the random 6-character suffix on each run file
import secrets

# Grab traceback to clean secrets out of logged exception tracebacks
import traceback

# Grab datetime so each run file is named with the current date and time
from datetime import datetime

# Grab RotatingFileHandler so the log file doesn't grow forever
from logging.handlers import RotatingFileHandler

# Grab Path to work with file paths cleanly
from pathlib import Path

# Remember the project's root folder (one level above core/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Remember the folder where log files go
LOG_DIR = PROJECT_ROOT / "logs"

# Define the uniform format for console and logs/bot.log. The mark sits in front of the logger name.
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(mark)s %(name)s | %(message)s"

# Run files keep the same time and level, then add process, thread, and source.
RUN_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | pid=%(process)d | %(threadName)s | %(name)s | %(filename)s:%(lineno)d | %(funcName)s | %(message)s"

# Terminal color sequences that must not land in the run file
_ANSI = re.compile(r"\x1b\[[0-9;]*m")

# The console success block. The run file records the same fact in one sentence.
_BANNER_MARK = "cocobot is online. Every cog loaded."

# Gray for the whole INFO line, then reset so the next line is normal
INFO_GRAY = "\033[90m"
INFO_RESET = "\033[0m"


# Put ✅ or ❌ in front of the logger name before the line is formatted
def apply_level_mark(record: logging.LogRecord) -> None:
    """
    Sets record.mark from the level: ✅ for INFO, ❌ for ERROR and above.

    @param {logging.LogRecord} record - The log record about to be formatted.
    @returns {None} Returns nothing.
    """
    # Failures
    if record.levelno >= logging.ERROR:
        # Error and critical
        record.mark = "❌"
    # Ordinary startup and status lines
    elif record.levelno == logging.INFO:
        # Success
        record.mark = "✅"
    # Warnings and debug stay unmarked
    else:
        # Keep a placeholder so the format string always has the field
        record.mark = " "


# Shared formatter that fills in the level mark
class LevelMarkFormatter(logging.Formatter):
    """
    Formats log lines with ✅ or ❌ immediately before the logger name.
    """

    # Define the method logging calls to turn a record into text
    def format(self, record: logging.LogRecord) -> str:
        """
        Sets the level mark, then formats the line.

        @param {logging.LogRecord} record - The log record.
        @returns {str} The formatted line.
        """
        # Choose ✅ or ❌ before the name is written
        apply_level_mark(record)
        # Format with LOG_FORMAT
        return super().format(record)


# Color an entire INFO line gray. Other levels stay the terminal default.
class InfoGrayFormatter(LevelMarkFormatter):
    """
    Formats log lines, paints INFO lines gray, and marks INFO with ✅ and errors with ❌.
    """

    # Define the method logging calls to turn a record into text
    def format(self, record: logging.LogRecord) -> str:
        """
        Formats one log record. INFO lines are wrapped in gray.

        @param {logging.LogRecord} record - The log record.
        @returns {str} The formatted line.
        """
        # Format the line, including the mark in front of the logger name
        text = super().format(record)
        # Paint only INFO, so warnings and errors stay easy to see
        if record.levelno == logging.INFO:
            # Wrap the entire line
            return f"{INFO_GRAY}{text}{INFO_RESET}"
        # Leave every other level uncolored
        return text


# Format one line for the per-run file: no color, no marks, more fields
class SterileFormatter(logging.Formatter):
    """
    Formats a run-file line without color or ✅ / ❌, and flattens the success banner.
    """

    # Define the method logging calls to turn a record into text
    def format(self, record: logging.LogRecord) -> str:
        """
        Formats a copy of the record so the console handlers keep their own text.

        @param {logging.LogRecord} record - The log record.
        @returns {str} The plain line.
        """
        # Copy first. Changing this record would also change the console line.
        plain = logging.makeLogRecord(record.__dict__)
        # Drop color codes, then the success art
        message = _ANSI.sub("", plain.getMessage())
        # The banner is one fact. Say it once, without the block letters.
        if _BANNER_MARK in message or "██████" in message:
            # Name the checks that had to pass before the banner is printed
            message = "Startup complete. Every cog loaded. Slash commands synced. Configured guild is connected."
        # Marks belong to the console format, not to this file
        message = message.replace("✅", "").replace("❌", "")
        # Store the cleaned message with its arguments already applied
        plain.msg = message
        plain.args = None
        # Format with RUN_LOG_FORMAT
        return super().format(plain)


# Build the per-run file name: date, time, then 6 random hex characters
def run_log_name(moment: datetime | None = None) -> str:
    """
    Builds logs/<date>_<time>_<6 hex>.log for this run.

    @param {datetime | None} moment - Clock time to use. Defaults to now.
    @returns {str} The file name, not a full path.
    """
    # Use the given time, or the clock at the call
    when = moment or datetime.now()
    # 3 bytes of hex is 6 characters
    return f"{when.strftime('%Y-%m-%d_%H-%M-%S')}_{secrets.token_hex(3)}.log"


# Write the facts the short console line does not show
def write_run_header(path: Path, moment: datetime) -> None:
    """
    Writes a plain header at the top of a new run file.

    @param {Path} path - The run file to create.
    @param {datetime} moment - When this run's file was opened.
    @returns {None} Returns nothing.
    """
    # One field per line. No marks and no color.
    lines = [
        f"started_at: {moment.isoformat(timespec='seconds')}",
        f"pid: {os.getpid()}",
        f"python: {platform.python_version()}",
        f"implementation: {platform.python_implementation()}",
        f"platform: {platform.platform()}",
        "minimum_level: WARNING",
        "",
    ]
    # Create the file. The handler below appends log lines after this.
    path.write_text("\n".join(lines), encoding="utf-8")


# List the environment variables whose values must never show up in logs
SECRET_ENV_VARS = (
    "DISCORD_TOKEN",
    "DISCORD_BOT_TOKEN",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "DEEPSEEK_API_KEY",
    "CUSTOM_LLM_API_KEY",
    "GROQ_API_KEY",
    "WEATHERAPI_API_KEY",
    "LOCALTIME_API_KEY",
    "CURRENCYAPI_API_KEY",
    "ACQIN_API_KEY",
)


# Define a logging filter that hides secrets in log messages
class SecretRedactionFilter(logging.Filter):
    """
    Replaces configured secret values with '***' in every log record.
    """

    # Define the method that logging calls for every record
    def filter(self, record: logging.LogRecord) -> bool:
        """
        Redacts secrets in the log record and always lets it through.

        @param {logging.LogRecord} record - The log record about to be written.
        @returns {bool} Always True, so the record is still logged (just cleaned).
        """
        # Turn the message (with its arguments filled in) into plain text
        message = record.getMessage()
        # Go through all secret environment variables
        for name in SECRET_ENV_VARS:
            # Read the secret value, if one is set
            secret = os.getenv(name, "").strip()
            # Only redact real-looking secrets, so short or empty values don't mangle normal text
            if len(secret) >= 8 and secret in message:
                # Replace the secret with stars
                message = message.replace(secret, "***")
        # Store the cleaned message
        record.msg = message
        # Drop the arguments, because they are already filled in
        record.args = None
        # Check whether this record includes an exception traceback
        if record.exc_info and not record.exc_text:
            # Turn the traceback into text
            record.exc_text = "".join(
                traceback.format_exception(*record.exc_info)
            ).rstrip()
        # Check whether there is traceback text to clean
        if record.exc_text:
            # Go through all secret environment variables again
            for name in SECRET_ENV_VARS:
                # Read the secret value, if one is set
                secret = os.getenv(name, "").strip()
                # Only redact real-looking secrets
                if len(secret) >= 8:
                    # Replace the secret inside the traceback
                    record.exc_text = record.exc_text.replace(secret, "***")
        # Always keep the record
        return True


# Define the function that sets up logging
def setup_logger(level: str = "INFO") -> logging.Logger:
    """
    Sets up logging for the console, logs/bot.log, and one sterile file for this run.

    @param {str} level - Desired log level, e.g. "DEBUG", "INFO", "WARNING" or "ERROR".
    @returns {logging.Logger} The central logger of the bot.
    """
    # Get the central logger of the bot
    logger = logging.getLogger("cocobot")

    # Check whether logging was already set up, so nothing gets logged twice
    if logger.handlers:
        # Just return the already configured logger
        return logger

    # Turn the log level into the matching numeric value (unknown = INFO)
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    # Set the log level on the logger
    logger.setLevel(numeric_level)

    # Make sure child loggers' records reach this logger
    logger.propagate = False

    # Plain formatter for the log file (no color codes, still has ✅ / ❌)
    formatter = LevelMarkFormatter(LOG_FORMAT)
    # Same layout on the console, with INFO lines in gray
    console_formatter = InfoGrayFormatter(LOG_FORMAT)

    # Create the filter that hides secrets
    redactor = SecretRedactionFilter()

    # Create a handler that writes to the console
    console_handler = logging.StreamHandler()
    # Give the console handler the gray INFO format
    console_handler.setFormatter(console_formatter)
    # Attach the secret filter to the console handler
    console_handler.addFilter(redactor)
    # Attach the console handler to the logger
    logger.addHandler(console_handler)

    # Try to set up the log file; fall back to console-only if the folder isn't writable
    try:
        # Create the logs/ folder if it doesn't exist yet
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        # Create a handler that writes to logs/bot.log and starts a new file at 5 MB
        file_handler = RotatingFileHandler(
            LOG_DIR / "bot.log", maxBytes=5_000_000, backupCount=3, encoding="utf-8"
        )
        # Give the file handler our format
        file_handler.setFormatter(formatter)
        # logs/ keeps warnings and errors. INFO stays on the console.
        file_handler.setLevel(logging.WARNING)
        # Attach the secret filter to the file handler
        file_handler.addFilter(redactor)
        # Attach the file handler to the logger
        logger.addHandler(file_handler)
        # One new file for this process. The name is the date, the time, and 6 hex characters.
        started = datetime.now().astimezone()
        run_path = LOG_DIR / run_log_name(started)
        # Record interpreter and process facts before the first log line
        write_run_header(run_path, started)
        # Append later lines. This file is not rotated; the next run opens its own file.
        run_handler = logging.FileHandler(run_path, encoding="utf-8")
        # Same floor as logs/bot.log
        run_handler.setLevel(logging.WARNING)
        # No color and no ✅ / ❌. Each line names the process, thread, and source.
        run_handler.setFormatter(SterileFormatter(RUN_LOG_FORMAT))
        # Hide secrets here too
        run_handler.addFilter(redactor)
        # Attach the run file to the logger
        logger.addHandler(run_handler)
    # Catch permission or path problems with the logs folder
    except OSError as error:
        # Warn on the console; the bot can still run without a log file
        logger.warning(
            "Could not write to %s (%s). Logging to the console only. Check folder permissions.",
            LOG_DIR,
            error,
        )

    # Return the fully configured logger
    return logger
