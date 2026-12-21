#!/usr/bin/env python3
"""
Give the mounted data and log folders to appuser, then start the bot as that user.

Host folders mounted on /app/data and /app/logs replace the directories created
in the image. Those mounts are often owned by root, and appuser cannot create
cocobot.db or bot.log there. This process starts as root, fixes those two
folders, then drops to appuser. The bot command replaces this process so
SIGTERM still reaches it.
"""

from __future__ import annotations

import os
import pwd
import sys


def _give_to_appuser(path: str, uid: int, gid: int) -> None:
    """
    Creates a folder and gives it, and everything already in it, to appuser.

    Symlinks are not followed, so a link inside the mount cannot change
    ownership of a file outside it.

    @param {str} path - Absolute folder path.
    @param {int} uid - appuser user id.
    @param {int} gid - appuser group id.
    @returns {None} Returns nothing.
    """
    # The mount may not exist yet on a fresh volume
    os.makedirs(path, exist_ok=True)
    # Own the folder itself
    os.chown(path, uid, gid, follow_symlinks=False)
    # Own existing database and log files too
    for root, dirs, files in os.walk(path, followlinks=False):
        # Skip the directory we just chowned
        for name in dirs:
            # Directory inside the mount
            os.chown(os.path.join(root, name), uid, gid, follow_symlinks=False)
        for name in files:
            # File or symlink inside the mount
            os.chown(os.path.join(root, name), uid, gid, follow_symlinks=False)


def main() -> None:
    """
    Fixes ownership when running as root, then replaces this process with the bot.

    @returns {None} Does not return. exec replaces the process.
    """
    # Docker passes the CMD as arguments
    if len(sys.argv) < 2:
        # Nothing to run
        sys.exit("docker-entrypoint: missing command")
    # Only root can change ownership of a root-owned mount
    if os.geteuid() == 0:
        # The account created in the Dockerfile
        user = pwd.getpwnam("appuser")
        # The two folders Compose mounts from the host
        for path in ("/app/data", "/app/logs"):
            # Make them writable by the bot
            _give_to_appuser(path, user.pw_uid, user.pw_gid)
        # Drop the group first, then the extra groups, then the user
        os.setgid(user.pw_gid)
        os.initgroups(user.pw_name, user.pw_gid)
        os.setuid(user.pw_uid)
    # Replace this process. Signals go to the bot, not to a parent shell.
    os.execvp(sys.argv[1], sys.argv[1:])


if __name__ == "__main__":
    main()
