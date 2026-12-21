# Cocobot Discord Bot - AI Agent Instructions

## Project Overview

cocobot is the Thailand Discord community bot. **v4.0.0** is the cocostarter rewrite. Slash commands only. There are no prefix commands.

State is one SQLite file at `data/cocobot.db`. Postgres and SQLAlchemy are not part of this tree. API cache uses Redis when `REDIS_URL` is set, and SQLite otherwise. Docker Compose sets `redis://redis:6379/0`.

Version strings live in `core/__init__.py` (`__version__`), `pyproject.toml`, and the @cocobot info card. A version bump updates those, `CHANGELOG.md`, `README.md`, and the version assertions in `tests/`.

## Tech Stack

- Python 3.10 through 3.15. The Docker image is Python 3.12.
- discord.py 2.4+ slash commands.
- Config: `core/config.py`, loaded from `.env` by `main.py`.
- Persistence: `aiosqlite` and `bot/db/schema.sql`.
- HTTP: `httpx` in `core/api.py`.
- AI: Gemini for `/translate` and `/transliterate`. `/summarize` uses `SUMMARY_PROVIDER` (default `deepseek`): DeepSeek, Groq, Gemini, or a custom OpenAI-compatible endpoint.

## Project Structure

| Path | What it is |
| --- | --- |
| `main.py` | Process entry. `cocobot` points here after `pip install .` |
| `core/` | Config, logging, bot class, SQLite, cache, REST client, LLM adapters |
| `bot/cogs/` | One feature per file. Loaded automatically. A name starting with `_` is skipped |
| `bot/services/` | Weather, time, exchange, pollution, and the AI helper |
| `bot/db/` | `schema.sql`, warning queries, visa queries |
| `bot/prompts/` | Translate, transliterate, and summarize prompts |
| `bot/assets/data/` | `thai-words.json`, `messages.json` |
| `bot/utils/` | Locations, permissions, text, time formatting |
| `data/` | Runtime SQLite file. Git keeps the folder and ignores its contents |
| `scripts/deploy-as-docker.sh` | Production deploy. `deploy.sh` calls it |
| `scripts/docker-entrypoint.py` | Starts as root, gives `/app/data` and `/app/logs` to `appuser` without following symlinks, drops to `appuser`, then execs the bot |
| `scripts/build_howto.py` | Rebuilds the static how-to site |
| `logs/` | Runtime logs. Git keeps the folder and ignores the files |

Do not recreate `cogs/`, `config/`, `utils/`, or `assets/` at the repository root. Those were the v3 layout.

## Environment

Copy `.env.example` to `.env`. Required names:

- `DISCORD_TOKEN` (`DISCORD_BOT_TOKEN` still works)
- `DISCORD_GUILD_ID` (`DISCORD_SERVER_ID` still works)

`DATABASE_PATH` defaults to `data/cocobot.db`. A `sqlite:///...` `DATABASE_URL` is still accepted. A `postgres://` or `postgresql://` `DATABASE_URL` stops startup when `DATABASE_PATH` is empty.

Never commit `.env`, `data/cocobot.db`, or log files.

## Commands

| Command / trigger | Module |
| --- | --- |
| `/weather`, `/time`, `/exchangerate`, `/pollution` | matching cog, 10-minute cache |
| `/translate`, `/transliterate` | Gemini via `GOOGLE_API_KEY` (`GEMINI_API_KEY` still works) |
| `/summarize` | `SUMMARY_PROVIDER`, default `deepseek` |
| `/learn` | `bot/cogs/learn.py` |
| `/warn`, `/unwarn` | `bot/cogs/warn.py`. Staff only. Third warning kicks |
| `/hello` | `bot/cogs/hello.py` |
| `/simulate-leave` | `bot/cogs/leave.py`. Staff only. Removes nobody |
| Member leaves | Professional line in `LEAVE_LOG_CHANNEL_ID`. Fun line only when `LEAVE_PUBLIC_ANNOUNCEMENTS=true` |
| `#visa`, `tate`, `@Nal`, bare `@cocobot` | `bot/cogs/events.py` |

## Checks

```bash
pytest tests -q
flake8 .
ruff format --check .
ruff check .
```

`make test` runs unittest discovery. New tests go in `tests/` and must not skip.

GitLab CI uses `python:3.15-slim`. It runs `ruff format --check`, `ruff check`, then `pytest tests -q`. `flake8 .` is local.

## Deployment

GitLab CI deploys `main` over SSH. The host script is `deploy.sh`, which runs `scripts/deploy-as-docker.sh`. That script resets the checkout to `origin/main`, keeps the untracked `.env`, and starts the bot and Redis containers.

The image does not set `USER`. Compose mounts `./data` and `./logs`, sets `REDIS_URL=redis://redis:6379/0`, and waits until Redis answers PING. `scripts/docker-entrypoint.py` starts as root, gives those two mounts to `appuser` without following symlinks, drops to `appuser`, and execs the bot. Root-owned host mounts stay writable that way.

If `.env` still has a PostgreSQL `DATABASE_URL` and no `DATABASE_PATH`, the script exits before `docker compose down`. Export `warning_entries` and `visa_reminders` first.

Do not rebase, squash, or force-push published history. Do not move or delete an existing release tag.

## Changelog

`CHANGELOG.md` lists each release as Conventional Commits. A line with a commit links the short hash, with no backticks around the link label:

```
* feat(scope): description [abc1234](https://gitlab.com/thailand-discord/bots/cocobot/-/commit/<fullsha>)
```

## License

MIT. Copyright (c) 2024-2027 Kolja Nolte.
