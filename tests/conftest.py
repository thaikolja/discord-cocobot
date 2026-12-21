"""Re-apply discord.py warning filters inside pytest.

Pytest turns DeprecationWarning back on around each test, after the test
module has already imported. The filters have to be installed again here.
Unittest does not load this file; the test modules call silence_discord.
"""

import unittest

import silence_discord

# IsolatedAsyncioTestCase runs with debug=True, which warns at 100ms.
# A test that builds an HTTP client can take longer than that.
_SLOW_TEST_SECONDS = 1.0
_original_setup_runner = unittest.IsolatedAsyncioTestCase._setupAsyncioRunner


def _setup_asyncio_runner(self) -> None:
    """Start the test loop and raise the slow-callback threshold."""
    _original_setup_runner(self)
    self._asyncioRunner.get_loop().slow_callback_duration = _SLOW_TEST_SECONDS


unittest.IsolatedAsyncioTestCase._setupAsyncioRunner = _setup_asyncio_runner


def pytest_runtest_setup(item) -> None:
    silence_discord.silence_discord_py_deprecations()
