#!/usr/bin/env python3
"""
core.config - reads and checks all settings from .env

WHAT THIS FILE DOES:
  Reads environment variables (loaded from .env by main.py), checks the
  required ones and returns them as a single Config object.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set DISCORD_TOKEN and DISCORD_GUILD_ID in .env. Without them the bot stops with a clear error.
  - CAN:  Add your own setting: add a field to Config and read it in from_env() with _get_str/_get_int/_get_float.
  - CAN:  Add the matching variable to .env.example so others know about it.

AVAILABLE VARIABLES / EXPORTS:
  Config.from_env()        - builds the Config, raises ValueError with hints on errors
  config.discord_token     - [REQUIRED] bot token (masked in repr)
  config.discord_guild_id  - [REQUIRED] server ID for instant slash command sync
  config.log_level         - [OPTIONAL] default INFO
  config.database_path     - [OPTIONAL] default data/cocobot.db
  config.llm_provider      - [OPTIONAL] '', 'google', 'deepseek' or 'custom'
  config.google_api_key / config.google_model
  config.deepseek_api_key / config.deepseek_model
  config.custom_llm_base_url / config.custom_llm_api_key / config.custom_llm_model
  config.api_timeout       - [OPTIONAL] default 15.0 seconds
  PROJECT_ROOT             - absolute path of the project folder
  COCOBOT_VERSION          - "4.0.0" (shown in the @cocobot info card)
  config.weatherapi_api_key / config.localtime_api_key / config.currencyapi_api_key / config.acqin_api_key
  config.groq_api_key / config.groq_model
  config.summary_provider / config.summary_model
  config.warned_role_id, config.leave_public_announcements, config.leave_log_channel_id
  config.cache_enabled, config.cache_bypass_privileged, config.redis_url
  config.get(name, default) - any extra .env value

BACKWARD-COMPATIBLE ALIASES (from cocobot v3.x):
  DISCORD_BOT_TOKEN -> DISCORD_TOKEN, DISCORD_SERVER_ID -> DISCORD_GUILD_ID,
  GEMINI_API_KEY -> GOOGLE_API_KEY, GEMINI_MODEL -> GOOGLE_MODEL,
  DATABASE_URL=sqlite:///file.db -> DATABASE_PATH
  A postgres:// or postgresql:// DATABASE_URL is refused when DATABASE_PATH is empty.

EXAMPLE:
  from core.config import Config
  config = Config.from_env()
  print(config)   # secrets are shown as '***'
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

# Grab os so we can read environment variables
import os

# Grab dataclass so we can bundle the settings neatly
from dataclasses import dataclass

# Grab Path to work with file paths cleanly
from pathlib import Path

# Grab the version from the core package so it lives in one place
from core import __version__

# Remember the project's root folder (one level above core/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Remember placeholder values from .env.example that mean "not filled in yet"
PLACEHOLDERS = {"your-bot-token", "dein-bot-token", "changeme", "xxx"}

# Remember placeholder values from .env.example that mean "not filled in yet"
# The cocobot version shown to users (e.g. in the @cocobot info card)
COCOBOT_VERSION = __version__

# The default channel for professional leave logs (#logs on the Thailand Discord)
DEFAULT_LEAVE_LOG_CHANNEL_ID = 1513856672966246410

# Remember placeholder values {"your-bot-token", "dein-bot-token", "changeme", "xxx"}

# Remember the fields that contain secrets and must never be printed
SECRET_FIELDS = (
    "discord_token",
    "google_api_key",
    "deepseek_api_key",
    "custom_llm_api_key",
    "groq_api_key",
    "weatherapi_api_key",
    "localtime_api_key",
    "currencyapi_api_key",
    "acqin_api_key",
    "redis_url",
)


# Define a small helper that gets a text value from the environment
def _get_str(name: str, default: str = "") -> str:
    """
    Reads an environment variable as text and strips surrounding whitespace and quotes.

    @param {str} name - Name of the environment variable.
    @param {str} default - Value used when the variable is missing or empty.
    @returns {str} The value of the variable or the default value.
    """
    # Read the value, falling back to the default if the variable doesn't exist
    value = os.getenv(name, default).strip()
    # Remove accidental surrounding quotes, e.g. DISCORD_TOKEN="abc"
    value = value.strip('"').strip("'")
    # Return the cleaned value, or the default if nothing is left
    return value or default


# Define a small helper that gets a whole number from the environment
def _get_int(name: str, default: int | None = None) -> int:
    """
    Reads an environment variable as an integer.

    @param {str} name - Name of the environment variable.
    @param {int|None} default - Value used when the variable is missing.
    @returns {int} The parsed number.
    @raises {ValueError} If the variable is missing (and there is no default) or is not a number.
    """
    # Read the text value of the variable
    raw = _get_str(name)
    # Check whether nothing was entered
    if not raw:
        # Check whether there is a default value
        if default is None:
            # Report that the required guild ID is missing, with instructions
            raise ValueError(
                f"{name} is missing. Open .env and set {name}=<your server ID>. To find it: enable Developer Mode in Discord (User Settings -> Advanced), then right-click your server -> Copy Server ID."
            )
        # Return the default value
        return default
    # Try to turn the text into a number
    try:
        # Return the converted number
        return int(raw)
    # Catch the case where the value is not a valid number
    except ValueError as error:
        # Explain clearly which variable is wrong and what it should look like
        raise ValueError(
            f"{name} must be a number (the server ID, e.g. 123456789012345678), but is {raw!r}. Check {name} in your .env file."
        ) from error


# Define a small helper that gets a decimal number from the environment
def _get_float(name: str, default: float) -> float:
    """
    Reads an environment variable as a float.

    @param {str} name - Name of the environment variable.
    @param {float} default - Value used when the variable is missing.
    @returns {float} The parsed float.
    @raises {ValueError} If the entered value is not a number.
    """
    # Read the text value of the variable
    raw = _get_str(name)
    # Check whether nothing was entered
    if not raw:
        # Just return the default value then
        return default
    # Try to turn the text into a float
    try:
        # Return the converted float
        return float(raw)
    # Catch the case where the value is not a valid number
    except ValueError as error:
        # Explain clearly which variable is wrong
        raise ValueError(
            f"{name} must be a number like 15.0, but is {raw!r}. Check {name} in your .env file."
        ) from error


# Define a helper that reads a variable, falling back to an older name from cocobot v3.x
def _get_alias(name: str, alias: str, default: str = "") -> str:
    """
    Reads an environment variable, or its backward-compatible alias if the first one is empty.

    @param {str} name - The current variable name, e.g. "DISCORD_TOKEN".
    @param {str} alias - The older variable name, e.g. "DISCORD_BOT_TOKEN".
    @param {str} default - Value used when both are missing.
    @returns {str} The value of the first variable that is set, otherwise the default.
    """
    # Prefer the current name
    value = _get_str(name)
    # Fall back to the old name if the current one is empty
    return value or _get_str(alias, default)


# Define a helper that reads a yes/no variable
def _get_bool(name: str, default: bool) -> bool:
    """
    Reads an environment variable as a boolean (true/1/yes/on/enabled are True, case-insensitive).

    @param {str} name - Name of the environment variable.
    @param {bool} default - Value used when the variable is missing or empty.
    @returns {bool} The parsed boolean.
    """
    # Read the text value
    raw = _get_str(name).lower()
    # Use the default if nothing was entered
    if not raw:
        # Return the default
        return default
    # Treat the usual truthy spellings as True. "enabled" is the old .env wording.
    return raw in {"true", "1", "yes", "on", "enabled"}


# Define a helper that turns an old DATABASE_URL into a file path
def _database_path_from_env() -> Path:
    """
    Finds the SQLite database path: DATABASE_PATH, otherwise an old sqlite:/// DATABASE_URL, otherwise data/cocobot.db.

    A postgres:// or postgresql:// DATABASE_URL is refused when DATABASE_PATH is empty,
    so a deploy cannot throw away the Postgres warning history and start on an empty file.

    @returns {Path} The absolute database path.
    @raises {ValueError} If DATABASE_URL names PostgreSQL and DATABASE_PATH is empty.
        The message does not include the URL.
    """
    # Read the current setting
    raw = _get_str("DATABASE_PATH")
    # If it is empty, look at the old DATABASE_URL used by cocobot v3.x
    if not raw:
        # Read the old URL
        url = _get_str("DATABASE_URL")
        # Only SQLite URLs can be used as a path
        if url.startswith("sqlite:///"):
            # Strip the sqlite:/// prefix to get the file path
            raw = url[len("sqlite:///") :]
        # Postgres is the production database before v4. Do not pretend it is SQLite.
        elif url.startswith("postgres://") or url.startswith("postgresql://"):
            # Stop before an empty data/cocobot.db replaces the warning history
            raise ValueError(
                "DATABASE_URL points at PostgreSQL, and DATABASE_PATH is empty. "
                "cocobot 4.0.0 stores warnings and visa reminders in SQLite. "
                "Export warning_entries and visa_reminders, set DATABASE_PATH "
                "(default data/cocobot.db), and remove the PostgreSQL DATABASE_URL."
            )
    # Use the default if nothing usable was found
    path = Path(raw or "data/cocobot.db")
    # Make relative paths relative to the project folder
    if not path.is_absolute():
        # Join with the project root
        path = PROJECT_ROOT / path
    # Return the path
    return path


# Turn the class into a dataclass so we can list the fields easily
@dataclass
# Define the Config class that holds all settings of the bot
class Config:
    """
    All settings of the bot in one place.

    Built with Config.from_env() from the environment variables (.env).
    Printing a Config never shows secrets; they are replaced with '***'.
    """

    # Store the Discord bot token [REQUIRED]
    discord_token: str
    # Store the server ID where slash commands get synced immediately [REQUIRED]
    discord_guild_id: int
    # Store the log level, e.g. INFO or DEBUG [OPTIONAL]
    log_level: str
    # Store the path to the SQLite database [OPTIONAL]
    database_path: Path
    # Store which LLM provider is used ("" = none) [OPTIONAL]
    llm_provider: str
    # Store the API key for Google Gemini [OPTIONAL]
    google_api_key: str
    # Store the model name for Google Gemini [OPTIONAL]
    google_model: str
    # Store the API key for DeepSeek [OPTIONAL]
    deepseek_api_key: str
    # Store the model name for DeepSeek [OPTIONAL]
    deepseek_model: str
    # Store the base URL for a custom OpenAI-compatible API [OPTIONAL]
    custom_llm_base_url: str
    # Store the API key for the custom OpenAI-compatible API [OPTIONAL]
    custom_llm_api_key: str
    # Store the model name for the custom OpenAI-compatible API [OPTIONAL]
    custom_llm_model: str
    # Store the timeout for REST API requests in seconds [OPTIONAL]
    api_timeout: float
    # Store the WeatherAPI key used by /weather [OPTIONAL]
    weatherapi_api_key: str = ""
    # Store the ipgeolocation key used by /time [OPTIONAL]
    localtime_api_key: str = ""
    # Store the currencyapi key used by /exchangerate [OPTIONAL]
    currencyapi_api_key: str = ""
    # Store the WAQI token used by /pollution [OPTIONAL]
    acqin_api_key: str = ""
    # Store the Groq API key [OPTIONAL]
    groq_api_key: str = ""
    # Store the Groq model [OPTIONAL]
    groq_model: str = "openai/gpt-oss-120b"
    # Store which provider /summarize uses: deepseek, gemini/google or groq [OPTIONAL]
    summary_provider: str = "deepseek"
    # Store the optional summary model override [OPTIONAL]
    summary_model: str = ""
    # Store the role given to warned members (0 = disabled) [OPTIONAL]
    warned_role_id: int = 0
    # Store whether fun leave lines are posted publicly [OPTIONAL]
    leave_public_announcements: bool = False
    # Store the channel for professional leave logs [OPTIONAL]
    leave_log_channel_id: int = DEFAULT_LEAVE_LOG_CHANNEL_ID
    # Store whether the API cache is enabled [OPTIONAL]
    cache_enabled: bool = True
    # Store whether owners/admins/moderators bypass the cache [OPTIONAL]
    cache_bypass_privileged: bool = True
    # Store the Redis URL. Empty keeps the SQLite cache [OPTIONAL]
    redis_url: str = ""

    # Define a helper that reads any other .env value
    @staticmethod
    def get(name: str, default: str = "") -> str:
        """
        Reads any environment variable that has no dedicated Config field.

        @param {str} name - Name of the environment variable.
        @param {str} default - Value used when it is missing.
        @returns {str} The value or the default.
        """
        # Delegate to the text helper
        return _get_str(name, default)

    # Override how the Config is displayed as text
    def __repr__(self) -> str:
        """
        Shows the Config as text, with every secret replaced by '***'.

        @returns {str} A safe text representation like Config(discord_token='***', ...).
        """
        # Collect the text pieces for each field
        parts = []
        # Go through all fields of the dataclass
        for name in self.__dataclass_fields__:
            # Read the value of this field
            value = getattr(self, name)
            # Check whether this field is a secret and actually has a value
            if name in SECRET_FIELDS and value:
                # Hide the secret
                value = "***"
            # Add "name=value" to the list
            parts.append(f"{name}={value!r}")
        # Join everything into one readable string
        return f"Config({', '.join(parts)})"

    # Tell Python that the next method belongs to the class, not to an instance
    @classmethod
    # Define the method that builds the Config from the environment variables
    def from_env(cls) -> Config:
        """
        Creates a Config from the environment variables and checks the required values.

        @returns {Config} The fully filled and validated configuration.
        @raises {ValueError} If DISCORD_TOKEN or DISCORD_GUILD_ID is missing, still a placeholder or invalid,
            or if API_TIMEOUT is not a number. The message says which variable to fix in .env.
        """
        # Read the Discord token, accepting the old DISCORD_BOT_TOKEN name as a fallback
        token = _get_alias("DISCORD_TOKEN", "DISCORD_BOT_TOKEN")
        # Check whether the token is missing or still the placeholder from .env.example
        if not token or token.lower() in PLACEHOLDERS:
            # Report that the token is missing, with instructions
            raise ValueError(
                "DISCORD_TOKEN is missing (or still the placeholder). Open .env and set DISCORD_TOKEN=<your bot token>. You get the token in the Discord Developer Portal: https://discord.com/developers/applications -> your app -> Bot -> Reset Token."
            )

        # If only the old DISCORD_SERVER_ID is set, copy it to DISCORD_GUILD_ID so the checks below work unchanged
        if not _get_str("DISCORD_GUILD_ID") and _get_str("DISCORD_SERVER_ID"):
            # Use the old name
            os.environ["DISCORD_GUILD_ID"] = _get_str("DISCORD_SERVER_ID")
        # Read the server ID as an integer
        guild_id = _get_int("DISCORD_GUILD_ID")

        # Find the database path (DATABASE_PATH, old sqlite DATABASE_URL, or data/cocobot.db)
        db_path = _database_path_from_env()

        # Build the Config object with all values and return it
        return cls(
            # Set the Discord token
            discord_token=token,
            # Set the server ID
            discord_guild_id=guild_id,
            # Set the log level in uppercase
            log_level=_get_str("LOG_LEVEL", "INFO").upper(),
            # Set the database path
            database_path=db_path,
            # Set the LLM provider in lowercase
            llm_provider=_get_str("LLM_PROVIDER").lower(),
            # Set the Google API key, accepting the old GEMINI_API_KEY name
            google_api_key=_get_alias("GOOGLE_API_KEY", "GEMINI_API_KEY"),
            # Set the Google model, accepting the old GEMINI_MODEL name
            google_model=_get_alias("GOOGLE_MODEL", "GEMINI_MODEL", "gemini-2.5-flash"),
            # Set the DeepSeek API key
            deepseek_api_key=_get_str("DEEPSEEK_API_KEY"),
            # Set the DeepSeek model
            deepseek_model=_get_str("DEEPSEEK_MODEL", "deepseek-chat"),
            # Set the base URL of the custom LLM API
            custom_llm_base_url=_get_str("CUSTOM_LLM_BASE_URL"),
            # Set the API key of the custom LLM API
            custom_llm_api_key=_get_str("CUSTOM_LLM_API_KEY"),
            # Set the model of the custom LLM API
            custom_llm_model=_get_str("CUSTOM_LLM_MODEL"),
            # Set the API timeout
            api_timeout=_get_float("API_TIMEOUT", 15.0),
            # Set the WeatherAPI key
            weatherapi_api_key=_get_str("WEATHERAPI_API_KEY"),
            # Set the local time key
            localtime_api_key=_get_str("LOCALTIME_API_KEY"),
            # Set the currency API key
            currencyapi_api_key=_get_str("CURRENCYAPI_API_KEY"),
            # Set the WAQI token
            acqin_api_key=_get_str("ACQIN_API_KEY"),
            # Set the Groq key
            groq_api_key=_get_str("GROQ_API_KEY"),
            # Set the Groq model
            groq_model=_get_str("GROQ_MODEL", "openai/gpt-oss-120b"),
            # Set the summarize provider
            summary_provider=_get_str("SUMMARY_PROVIDER", "deepseek").lower(),
            # Set the optional summarize model override
            summary_model=_get_str("SUMMARY_MODEL"),
            # Set the warned role id (invalid values disable it)
            warned_role_id=_get_int("WARNED_ROLE_ID", 0)
            if _get_str("WARNED_ROLE_ID", "0").lstrip("-").isdigit()
            else 0,
            # Set whether public leave announcements are on (only the word "true" enables them, like v3.9.0)
            leave_public_announcements=_get_str(
                "LEAVE_PUBLIC_ANNOUNCEMENTS", "False"
            ).lower()
            == "true",
            # Set the leave log channel (invalid values fall back to the default)
            leave_log_channel_id=int(_get_str("LEAVE_LOG_CHANNEL_ID"))
            if _get_str("LEAVE_LOG_CHANNEL_ID").isdigit()
            else DEFAULT_LEAVE_LOG_CHANNEL_ID,
            # Set whether the cache is enabled
            cache_enabled=_get_bool("CACHE_ENABLED", True),
            # Set whether privileged users bypass the cache
            cache_bypass_privileged=_get_bool("CACHE_BYPASS_PRIVILEGED", True),
            # Empty keeps SQLite. Docker Compose sets redis://redis:6379/0.
            redis_url=_get_str("REDIS_URL"),
        )
