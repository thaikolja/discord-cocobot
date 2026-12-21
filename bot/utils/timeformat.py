#!/usr/bin/env python3
"""
bot.utils.timeformat - human-readable "x minutes ago" text (drop-in for humanize.naturaltime)

WHAT THIS FILE DOES:
  Reproduces the English output of humanize.naturaltime() used by /exchangerate and
  /pollution in cocobot v3.9.0, without adding the humanize dependency.

WHAT YOU MUST / CAN DO HERE:
  - MUST: Nothing.
  - CAN:  Call naturaltime(datetime) or naturaltime(seconds) to get text like "5 minutes ago".

AVAILABLE VARIABLES / EXPORTS:
  naturaltime(value, future=False) -> str

EXAMPLE:
  naturaltime(300)   # "5 minutes ago"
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

# Grab datetime types
import datetime as dt


# Define the same unit rounding humanize uses
def _naturaldelta(delta: dt.timedelta) -> str:
    """
    Turns a timedelta into text like "a minute" or "3 hours", matching humanize.naturaldelta.

    @param {datetime.timedelta} delta - The time difference (sign is ignored).
    @returns {str} The human-readable duration.
    """
    # Drop the sign, humanize uses the absolute difference
    delta = abs(delta)
    # Full years
    years = delta.days // 365
    # Days left after the full years
    days = delta.days % 365
    # Those days expressed as months (30.5 days each), rounded
    num_months = round(days / 30.5)

    # Less than one day
    if years == 0 and days < 1:
        # Zero seconds is "a moment"
        if delta.seconds == 0:
            # A moment
            return "a moment"

        # Exactly one second
        if delta.seconds == 1:
            # A second
            return "a second"

        # Under a minute
        if delta.seconds < 60:
            # Show seconds
            return f"{delta.seconds} seconds"

        # Under an hour
        if 60 <= delta.seconds < 3600:
            # Round to the nearest minute
            minutes = round(delta.seconds / 60)
            # One minute
            if minutes == 1:
                # A minute
                return "a minute"

            # Rounded up to a full hour
            if minutes == 60:
                # An hour
                return "an hour"

            # Show minutes
            return f"{minutes} minutes"

        # One hour or more (still under a day)
        if 3600 <= delta.seconds:
            # Round to the nearest hour
            hours = round(delta.seconds / 3600)
            # One hour
            if hours == 1:
                # An hour
                return "an hour"

            # Rounded up to a full day
            if hours == 24:
                # A day
                return "a day"

            # Show hours
            return f"{hours} hours"

    # Less than a year
    elif years == 0:
        # Exactly one day
        if days == 1:
            # A day
            return "a day"

        # Less than half a month
        if num_months == 0:
            # Show days
            return f"{days} days"

        # About one month
        if num_months == 1:
            # A month
            return "a month"

        # Rounded up to a full year
        if num_months == 12:
            # A year
            return "a year"

        # Show months
        return f"{num_months} months"

    # Between one and two years
    elif years == 1:
        # Exactly one year
        if num_months == 0 and days == 0:
            # A year
            return "a year"

        # One year plus some days (less than half a month)
        if num_months == 0:
            # Show year and days
            return f"1 year, {days} day" + ("" if days == 1 else "s")

        # One year and one month
        if num_months == 1:
            # Year and month
            return "1 year, 1 month"

        # Rounds up to two years
        if num_months == 12:
            # Two years
            return "2 years"

        # One year plus months
        return f"1 year, {num_months} months"

    # Two years or more
    years = round(delta.days / 365)
    # Show years
    return f"{years} years"


# Define naturaltime
def naturaltime(value: dt.datetime | dt.timedelta | float, future: bool = False) -> str:
    """
    Returns text like "5 minutes ago", "an hour ago" or "now", matching humanize.naturaltime (English).

    @param {datetime|timedelta|float|int} value - A datetime (compared to local now), a timedelta, or seconds.
    @param {bool} future - For numbers/timedeltas: True to say "from now" instead of "ago".
    @returns {str} The human-readable relative time.
    """
    # Current local time, like humanize
    now = dt.datetime.now()
    # Datetimes decide past/future themselves
    if isinstance(value, dt.datetime):
        # Make aware datetimes naive in local time
        if value.tzinfo is not None:
            # Convert to local naive time
            value = value.astimezone().replace(tzinfo=None)
        # Future if after now
        future = value > now
        # Difference
        delta = value - now
    # Timedeltas decide past/future themselves
    elif isinstance(value, dt.timedelta):
        # humanize treats a positive timedelta as time in the past
        future = value.total_seconds() < 0
        # Use the timedelta directly
        delta = value
    # Numbers are seconds
    else:
        # humanize rounds plain numbers to whole seconds first
        delta = dt.timedelta(seconds=round(float(value)))
    # Get the duration text
    text = _naturaldelta(delta)
    # "a moment" becomes "now"
    if text == "a moment":
        # Now
        return "now"
    # Add the tense
    return f"{text} from now" if future else f"{text} ago"
