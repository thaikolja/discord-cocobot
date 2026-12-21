# Contributing to cocobot

Thanks for working on the Thailand Discord bot. v4.0.0 runs from `main.py` on the cocostarter layout. Issues and merge requests go to [gitlab.com/thailand-discord/bots/cocobot](https://gitlab.com/thailand-discord/bots/cocobot).

## Table of Contents

- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Code Style](#code-style)
- [Commits](#commits)
- [Changelog](#changelog)
- [Tests](#tests)
- [What stays out of Git](#what-stays-out-of-git)
- [Merge Requests](#merge-requests)

## Getting Started

- Python 3.10 or newer
- A Discord application with the bot token, Server Members Intent, and Message Content Intent
- API keys only for the commands you exercise

```bash
git clone https://gitlab.com/thailand-discord/bots/cocobot.git
cd cocobot
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Fill in `DISCORD_TOKEN` and `DISCORD_GUILD_ID`. `DISCORD_BOT_TOKEN` and `DISCORD_SERVER_ID` still work.

## Development Setup

```bash
pytest tests -q
python3 main.py
```

`make test` runs the same tests through unittest. `make run` starts the bot.

The database file is `data/cocobot.db`. Do not point a checkout at a database in the repository root.

## Code Style

Line length is 88. Format and lint with the tools CI runs:

```bash
ruff format .
ruff check .
flake8 .
```

Match the surrounding file. Cogs live in `bot/cogs/`. A file whose name starts with `_` is not loaded. Features talk to SQLite through `self.bot.db` and to HTTP through `self.bot.api`.

User-facing errors stay ephemeral. Do not put tokens, API keys, or exception text from providers into Discord messages.

## Commits

Subjects follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):

```
<type>[optional scope][optional !]: <description>
```

Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`, `ci`, `build`, `revert`.

```bash
git commit -m "feat(weather): add unit toggle for imperial temperatures"
```

Examples:

```
feat(leave): announce members with a waving-hand prefix
fix(summarize): stop pinging the invoker after a successful summary
docs(changelog): record v4.0.0 as Conventional Commits with commit links
```

A breaking change uses `!` after the type or scope and a `BREAKING CHANGE:` footer.

## Changelog

`CHANGELOG.md` is part of the release. Under the version heading, list each commit:

```
* <conventional subject> [<shortsha>](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/<fullsha>)
```

The hash is the link text. Do not wrap that label in backticks. Do not attribute a line to a GitLab username.

There is no `Unreleased` section. A version heading, the version in `core/__init__.py` and `pyproject.toml`, and `README.md` move together.

## Tests

Add or update tests in `tests/` for behavior you change. The suite must pass with nothing skipped:

```bash
pytest tests -q
flake8 .
ruff format --check .
ruff check .
```

Tests use temporary databases. Do not point them at `data/cocobot.db`.

## What stays out of Git

- `.env`
- `data/cocobot.db` and its `-wal` / `-shm` files
- `logs/`
- Virtualenvs

`data/.gitignore` keeps the folder and ignores everything else in it.

## Merge Requests

Open the merge request against `main`. GitLab runs ruff, then pytest. A merge to `main` SSHs to production and runs `deploy.sh`.

`deploy.sh` calls `scripts/deploy-as-docker.sh`. That script will not stop the running containers when `.env` still points only at PostgreSQL. Export `warning_entries` and `visa_reminders`, set `DATABASE_PATH`, and remove that URL before the deploy.

Do not rebase published commits, and do not move or delete an existing tag.

## License

MIT. By contributing, you agree your changes are released under the license in `LICENSE`.
