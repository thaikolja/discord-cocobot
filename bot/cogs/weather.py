#!/usr/bin/env python3
"""
bot.cogs.weather - /weather: current weather with a °C / °F toggle button

WHAT THIS FILE DOES:
  Adds /weather [location] [units]. If no location is given, the channel decides (e.g. #pattaya),
  otherwise Bangkok. units offers "Civilized Units (°C)" (metric, default) and "Freedom Units (°F)" (imperial).
  Replies with a blue embed (temperature, feels like, humidity, icon) and a button that switches units.
  Results are cached for 10 minutes in SQLite; server owners, admins and moderators skip the cache.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Set WEATHERAPI_API_KEY in .env.
  - CAN:  Map more channels to cities in bot/utils/locations.py.

AVAILABLE VARIABLES / EXPORTS:
  WeatherView                - the toggle button view
  WeatherCog(bot)            - the cog
  WeatherCog.weather_command - the /weather command
  CACHE_TTL_SECONDS          - 600
  setup(bot)                 - registers the cog

EXAMPLE:
  In Discord, type: /weather location: Phuket units: Freedom Units (°F)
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

# Grab JSON for cached data
import json

# Grab logging
import logging

# Grab uuid for unique button IDs
import uuid

# Grab discord
import discord

# Grab app_commands
from discord import app_commands

# Grab commands
from discord.ext import commands

# Grab the weather service
from bot.services.weather import fetch_weather

# Grab channel location resolver and URL sanitiser
from bot.utils.locations import resolve_channel_location, sanitize_url

# Grab the shared error prefix
from bot.utils.messages import ERROR_MESSAGE

# Grab the privileged cache bypass rule
from bot.utils.permissions import is_cache_privileged

# Stretch short panels to Discord's full embed width
from core.embeds import use_full_width

# Get a logger
logger = logging.getLogger(__name__)

# Cache duration for weather results (10 minutes, like v3.9.0)
CACHE_TTL_SECONDS = 600


# Define a small helper that gets weather data from cache or API
async def _get_weather_data(
    cog: WeatherCog, cache_key: str, url: str, bypass: bool
) -> tuple[dict | None, str | None, int | None]:
    """
    Returns weather data from the SQLite cache or WeatherAPI.

    @param {WeatherCog} cog - The weather cog (gives access to bot.api and bot.cache).
    @param {str} cache_key - The cache key.
    @param {str} url - Not used directly; kept for clarity.
    @param {bool} bypass - True to skip the cache.
    @returns {tuple} (data or None, error kind or None, HTTP status or None).
        error kind is None, "timeout", "network", "json" or "http".
    """
    # Read the cache unless bypassed
    cached_data = None if bypass else await cog.bot.cache.get(cache_key)
    # Use cached data if present
    if cached_data:
        # Return the parsed cache
        return json.loads(cached_data), None, 200
    # Call WeatherAPI through the service (the URL is built by the caller and stored in cog via closure)
    result = await fetch_weather(cog.bot.api, cog.bot.config.weatherapi_api_key, url)
    # Network problems
    if result.error in ("timeout", "network"):
        # Report the error kind
        return None, result.error, None
    # HTTP errors
    if result.status is None or result.status >= 400:
        # Report HTTP error with status
        return None, "http", result.status
    # Broken JSON
    if result.error == "json" or not isinstance(result.data, dict):
        # Report JSON error
        return None, "json", result.status
    # Cache the response for 10 minutes
    await cog.bot.cache.set(cache_key, json.dumps(result.data), CACHE_TTL_SECONDS)
    # Return the data
    return result.data, None, result.status


# Define the toggle button view
class WeatherView(discord.ui.View):
    """
    View with a button that toggles the weather embed between °C and °F.
    """

    # Define the constructor
    def __init__(
        self, location: str, initial_units: str, weather_cog: WeatherCog
    ) -> None:
        """
        Creates the toggle view.

        @param {str} location - The location used for API requests.
        @param {str} initial_units - "metric" or "imperial".
        @param {WeatherCog} weather_cog - The weather cog.
        """
        # Initialize with no timeout for persistent button functionality
        super().__init__(timeout=None)

        # Store the last interaction object for reference
        self._last_interaction = None

        # Store the location string for API requests
        self.location = location

        # Store the current units system (metric/imperial)
        self.current_units = initial_units

        # Store reference to the weather cog for API access
        self.weather_cog = weather_cog

        # Determine the appropriate label for the toggle button
        label_next = (
            "Freedom Units (°F)"
            if self.current_units == "metric"
            else "Civilized Units (°C)"
        )

        # Create a unique custom_id for the button for this specific view instance
        self.button_custom_id = f"toggle_weather_units_{uuid.uuid4()}"

        # Create a button for toggling temperature units
        self.toggle_button = discord.ui.Button(
            label=f"Show in {label_next}",
            style=discord.ButtonStyle.primary,
            custom_id=self.button_custom_id,
        )

        # Assign the callback function for button clicks
        self.toggle_button.callback = self.on_toggle_units

        # Add the button to the view
        self.add_item(self.toggle_button)

    # Define the interaction check
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """
        Stores the interaction and allows it to proceed.

        @param {discord.Interaction} interaction - The button interaction.
        @returns {bool} Always True.
        """
        # Store the interaction object for later reference
        self._last_interaction = interaction

        # Allow the interaction to proceed
        return True

    # Define the button callback
    async def on_toggle_units(self, interaction: discord.Interaction) -> None:
        """
        Toggles between metric and imperial units and updates the weather embed.

        @param {discord.Interaction} interaction - The button interaction.
        @returns {None} Returns nothing.
        """
        # Acknowledge the interaction without immediate visible response
        await interaction.response.defer()

        # Switch between metric and imperial units
        target_units = "imperial" if self.current_units == "metric" else "metric"

        # Set the appropriate temperature unit symbol
        unit_symbol = "°F" if target_units == "imperial" else "°C"

        # Determine which API keys to use based on units
        temp_key = "temp_f" if target_units == "imperial" else "temp_c"

        # Determine which feels-like key to use based on units
        feels_key = "feelslike_f" if target_units == "imperial" else "feelslike_c"

        # Sanitize the location string for the API request
        sanitized = sanitize_url(self.location)

        # Build the cache key
        cache_key = f"weather:{sanitized}:{target_units}"

        # Bypass the cache for privileged users if configured
        user_is_privileged = is_cache_privileged(
            interaction, self.weather_cog.bot.config.cache_bypass_privileged
        )

        # Try to update the message
        try:
            # Get data from cache or API
            data, error, status = await _get_weather_data(
                self.weather_cog, cache_key, sanitized, user_is_privileged
            )

            # HTTP errors
            if error == "http":
                # Log HTTP errors from the API
                logger.error("HTTP error %s on toggle: %s", status, self.location)

                # Create default error message
                msg = f"{ERROR_MESSAGE} Weather API error ({status}) while toggling."

                # Override with more specific message for common errors
                if status == 400:
                    # Invalid location
                    msg = f"{ERROR_MESSAGE} Invalid location '{self.location}'."

                # Send error message to the user
                return await interaction.followup.send(msg, ephemeral=True)

            # Other failures
            if error is not None:
                # Log unexpected errors
                logger.error(
                    "Error toggling weather units for %s: %s", self.location, error
                )

                # Send generic error message to the user
                return await interaction.followup.send(
                    f"{ERROR_MESSAGE} {error}", ephemeral=True
                )

            # Check for required data sections
            if not data.get("location") or not data.get("current"):
                # Log error for debugging purposes
                logger.error("Incomplete weather data on toggle: %r", data)

                # Send error message to the user
                return await interaction.followup.send(
                    f"{ERROR_MESSAGE} Incomplete data while toggling.", ephemeral=True
                )

            # Extract location data from response
            loc = data["location"]

            # Extract current weather data from response
            cur = data["current"]

            # Extract condition data with empty fallback
            cond = cur.get("condition", {})

            # Extract city name with fallback
            city = loc.get("name", "Unknown")

            # Extract country name with fallback
            country = loc.get("country", "Unknown")

            # Extract temperature value
            temp = cur.get(temp_key)

            # Extract feels-like temperature value
            feels = cur.get(feels_key)

            # Extract humidity value
            humidity = cur.get("humidity")

            # Extract weather condition text with fallback
            cond_text = cond.get("text", "unknown").lower()

            # Extract weather icon URL
            icon = cond.get("icon")

            # Format the full icon URL if available
            icon_url = f"https:{icon}" if icon else None

            # Ensure all required weather metrics are present
            if temp is None or feels is None or humidity is None:
                # Log the error for debugging
                logger.error("Missing metrics on toggle: %r", cur)

                # Send error message to the user
                return await interaction.followup.send(
                    f"{ERROR_MESSAGE} Failed to parse key metrics while toggling.",
                    ephemeral=True,
                )

            # Create a new Discord embed for weather information
            embed = discord.Embed(
                title=f"Weather in {city}, {country}",
                description=f"Currently **{cond_text}**.",
                color=discord.Color.blue(),
            )

            # Add the weather icon if available
            if icon_url:
                # Set thumbnail
                embed.set_thumbnail(url=icon_url)

            # Add temperature field to the embed
            embed.add_field(
                name="Temperature", value=f"`{temp}{unit_symbol}`", inline=True
            )

            # Add feels-like temperature field
            embed.add_field(
                name="Feels Like", value=f"`{feels}{unit_symbol}`", inline=True
            )

            # Add humidity percentage field
            embed.add_field(name="Humidity", value=f"`{humidity}%`", inline=True)

            # Add units information to embed footer
            embed.set_footer(text=f"Units: {target_units.capitalize()}")

            # Add current timestamp to the embed
            embed.timestamp = discord.utils.utcnow()

            # Short copy would otherwise shrink the panel
            use_full_width(embed)

            # Update the current units state
            self.current_units = target_units

            # Update button label for next toggle
            next_label = (
                "Freedom Units (°F)"
                if self.current_units == "metric"
                else "Civilized Units (°C)"
            )

            # Change the button text to reflect new toggle option
            self.toggle_button.label = f"Show in {next_label}"

            # Update the original message with new embed and view
            await interaction.message.edit(embed=embed, view=self)

            # Return None to indicate success
            return None

        # Catch unexpected errors
        except Exception as e:
            # Log unexpected errors
            logger.exception(
                "Unexpected error toggling weather units for %s", self.location
            )

            # Send generic error message to the user
            return await interaction.followup.send(
                f"{ERROR_MESSAGE} {e}", ephemeral=True
            )


# Define the weather cog
class WeatherCog(commands.Cog):
    """
    Cog with /weather.
    """

    # Define the constructor
    def __init__(self, bot: commands.Bot) -> None:
        """
        Remembers the bot.

        @param {commands.Bot} bot - The bot instance.
        """
        # Store reference to the bot
        self.bot = bot

        # Initialize list to track persistent views
        self.persistent_views = []

    # Define the /weather command
    @app_commands.command(
        name="weather", description="Get the current weather for a location"
    )
    # Describe the options
    @app_commands.describe(
        location="The location you want the weather for (defaults to the channel's city, or Bangkok)",
        units="Unit system: Metric (°C) or Imperial (°F).",
    )
    # Define the unit choices
    @app_commands.choices(
        units=[
            app_commands.Choice(name="Civilized Units (°C)", value="metric"),
            app_commands.Choice(name="Freedom Units (°F)", value="imperial"),
        ]
    )
    # Define the handler
    async def weather_command(
        self,
        interaction: discord.Interaction,
        location: str | None = None,
        units: app_commands.Choice[str] = None,
    ) -> None:
        """
        Replies with the current weather embed and toggle button.

        @param {discord.Interaction} interaction - The slash command interaction.
        @param {str|None} location - Location, or None to infer from the channel.
        @param {Choice|None} units - metric or imperial (default metric).
        @returns {None} Returns nothing.
        """
        # Defer response to allow time for API call
        await interaction.response.defer(ephemeral=False)

        # Infer the location from the channel if omitted
        if location is None:
            # Resolve it
            location = resolve_channel_location(interaction)

        # Use metric units by default if not specified
        units_val = units.value if units else "metric"

        # Select temperature symbol based on units
        symbol = "°C" if units_val == "metric" else "°F"

        # Select temperature key based on units
        temp_k = "temp_c" if units_val == "metric" else "temp_f"

        # Select feels-like key based on units
        feels_k = "feelslike_c" if units_val == "metric" else "feelslike_f"

        # Sanitize location for API request
        sanitized = sanitize_url(location)

        # Build the cache key
        cache_key = f"weather:{sanitized}:{units_val}"

        # Bypass the cache for privileged users if configured
        user_is_privileged = is_cache_privileged(
            interaction, self.bot.config.cache_bypass_privileged
        )

        # Try to fetch and show the weather
        try:
            # Get data from cache or API
            data, error, status = await _get_weather_data(
                self, cache_key, sanitized, user_is_privileged
            )

            # Invalid JSON
            if error == "json":
                # Log JSON parsing errors
                logger.error("JSON decode error for %s", location)

                # Send error message to user
                return await interaction.followup.send(
                    f"{ERROR_MESSAGE} Received invalid data from the weather service."
                )

            # HTTP errors
            if error == "http":
                # Log HTTP errors
                logger.error("HTTP error %s for %s", status, location)

                # Create default error message
                msg = f"{ERROR_MESSAGE} Weather API error ({status})."

                # Override with more specific messages for common errors
                if status == 401:
                    # Bad key
                    msg = f"{ERROR_MESSAGE} Invalid API key."
                # Unknown location
                elif status == 400:
                    # Bad location
                    msg = f"{ERROR_MESSAGE} Invalid location '{location}'."

                # Send error message to user
                return await interaction.followup.send(msg)

            # Network errors
            if error == "network":
                # Log network/client errors
                logger.error("HTTP client error for %s", location)

                # Send network error message to user
                return await interaction.followup.send(
                    f"{ERROR_MESSAGE} Network issue contacting weather service."
                )

            # Timeouts
            if error == "timeout":
                # Log timeout errors
                logger.error("Timeout for %s", location)

                # Send timeout error message to user
                return await interaction.followup.send(
                    f"{ERROR_MESSAGE} The weather service timed out."
                )

            # Check for required data sections
            if not data.get("location") or not data.get("current"):
                # Log error for debugging
                logger.error("Incomplete data for %s: %r", location, data)

                # Send error message to user
                return await interaction.followup.send(
                    f"{ERROR_MESSAGE} Incomplete data received."
                )

            # Extract location data
            loc = data["location"]

            # Extract current weather data
            cur = data["current"]

            # Extract condition data with empty fallback
            cond = cur.get("condition", {})

            # Extract city name with fallback
            city = loc.get("name", "Unknown City")

            # Extract country name with fallback
            country = loc.get("country", "Unknown Country")

            # Extract temperature value
            temp = cur.get(temp_k)

            # Extract feels-like temperature value
            feels = cur.get(feels_k)

            # Extract humidity value
            humidity = cur.get("humidity")

            # Extract weather condition text with fallback
            cond_text = cond.get("text", "unknown").lower()

            # Extract weather icon URL
            icon = cond.get("icon")

            # Format the full icon URL if available
            icon_url = f"https:{icon}" if icon else None

            # Ensure all required weather metrics are present
            if temp is None or feels is None or humidity is None:
                # Log the error for debugging
                logger.error("Missing metrics for %s: %r", location, cur)

                # Send error message to user
                return await interaction.followup.send(
                    f"{ERROR_MESSAGE} Failed to parse essential weather details."
                )

            # Create a new Discord embed for weather information
            embed = discord.Embed(
                title=f"Weather in {city}, {country}",
                description=f"Currently **{cond_text}**.",
                color=discord.Color.blue(),
            )

            # Add the weather icon if available
            if icon_url:
                # Set thumbnail
                embed.set_thumbnail(url=icon_url)

            # Add temperature field to the embed
            embed.add_field(name="Temperature", value=f"`{temp}{symbol}`", inline=True)

            # Add feels-like temperature field
            embed.add_field(name="Feels Like", value=f"`{feels}{symbol}`", inline=True)

            # Add humidity percentage field
            embed.add_field(name="Humidity", value=f"`{humidity}%`", inline=True)

            # Add units information to embed footer
            embed.set_footer(text=f"Units: {units_val.capitalize()}")

            # Add current timestamp to the embed
            embed.timestamp = discord.utils.utcnow()

            # Short copy would otherwise shrink the panel
            use_full_width(embed)

            # Create the weather view with toggle button
            view = WeatherView(location, units_val, self)

            # Store the view for persistence
            self.persistent_views.append(view)

            # Register view with the bot for persistent functionality
            self.bot.add_view(view)

            # Send the response with embed and view
            await interaction.followup.send(embed=embed, view=view)

            # Return None to indicate success
            return None

        # Catch unexpected errors
        except Exception as e:
            # Log unexpected errors
            logger.exception("Unexpected error for %s", location)

            # Send generic error message to user
            return await interaction.followup.send(f"{ERROR_MESSAGE} {e}")


# Define the setup function
async def setup(bot: commands.Bot) -> None:
    """
    Adds the WeatherCog to the bot.

    @param {commands.Bot} bot - The bot instance.
    @returns {None} Returns nothing.
    """
    # Add the cog
    await bot.add_cog(WeatherCog(bot))
