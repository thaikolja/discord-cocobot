"""Silence two discord.py 2.7.1 deprecations on Python 3.15.

discord.py still calls asyncio.iscoroutinefunction and passes count to
re.sub positionally. 2.7.1 is the newest release, so the calls stay in
site-packages. Drop this module when a discord.py release stops doing that.
"""

import logging
import warnings

# One filter object, so repeated calls do not stack.
_VOICE_LOG_FILTER = None


class _DropOptionalVoiceLog(logging.Filter):
    """Hide discord.py's optional voice-library notices. This bot does not use voice."""

    def filter(self, record: logging.LogRecord) -> bool:
        return "voice will NOT be supported" not in record.getMessage()


def silence_discord_py_deprecations() -> None:
    """Ignore those two warnings when they come from discord.py."""
    global _VOICE_LOG_FILTER
    if _VOICE_LOG_FILTER is None:
        _VOICE_LOG_FILTER = _DropOptionalVoiceLog()
        logging.getLogger("discord.client").addFilter(_VOICE_LOG_FILTER)
    warnings.filterwarnings(
        "ignore",
        message=r"'asyncio\.iscoroutinefunction' is deprecated",
        category=DeprecationWarning,
        module=r"discord(\.|$)",
    )
    warnings.filterwarnings(
        "ignore",
        message=r"'count' is passed as positional argument",
        category=DeprecationWarning,
        module=r"discord(\.|$)",
    )
